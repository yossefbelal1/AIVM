#!/usr/bin/env python3
"""Layer 1 Telemetry Extractor (Single Source of Truth + RANSAC Camera Motion + Librosa Audio).

100% project-agnostic and engine-agnostic:
- Authoritative shot boundaries come from `rea-video decompose` (fallback to FFmpeg `scdet` only if unavailable).
- Audio BPM, beat drops, silence drops, LUFS, and per-shot energy come from `librosa` + FFmpeg `ebur128`.
- Camera vs. Subject motion is separated via OpenCV Lucas-Kanade + `cv2.findHomography(..., cv2.RANSAC)`
  so moving foreground objects do NOT trigger false camera pan/zoom hallucinations.
- Generates `telemetry.json` + `dense_shots_sheet.jpg` (start / mid / end frames per shot).
"""

from __future__ import annotations

import json
import math
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

import cv2
import librosa
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def resolve_rea_exe(project_root: Path | None = None) -> Path | None:
    import os
    env_p = os.environ.get("REA_VIDEO_EXE")
    if env_p and Path(env_p).exists():
        return Path(env_p)
    which = shutil.which("rea-video")
    if which:
        return Path(which)
    if project_root:
        c = project_root / ".venv_rea" / "Scripts" / "rea-video.exe"
        if c.exists():
            return c
    return None


def run_utf8(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def probe_video_meta(video_path: Path) -> dict[str, Any]:
    r = run_utf8([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height,r_frame_rate:stream_side_data=rotation",
        "-of", "json", str(video_path),
    ])
    data = json.loads(r.stdout or "{}")
    dur = float((data.get("format") or {}).get("duration") or 0.0)
    vs = next((s for s in (data.get("streams") or []) if s.get("codec_type") == "video"), {})
    aus = [s for s in (data.get("streams") or []) if s.get("codec_type") == "audio"]
    w, h = int(vs.get("width") or 0), int(vs.get("height") or 0)
    rot = 0
    for sd in vs.get("side_data_list") or []:
        if "rotation" in sd:
            rot = int(sd["rotation"])
    if abs(rot) in (90, 270):
        w, h = h, w
    fps_s = vs.get("r_frame_rate") or "30/1"
    try:
        num, den = fps_s.split("/")
        fps = round(float(num) / float(den), 2)
    except Exception:
        fps = 30.0
    ar = "9:16" if h > w * 1.4 else ("16:9" if w > h * 1.4 else ("4:5" if h > w * 1.05 else "1:1"))
    return {
        "duration_sec": round(dur, 3),
        "width": w,
        "height": h,
        "fps": fps,
        "aspect_ratio": ar,
        "has_audio": len(aus) > 0,
    }


def _fallback_scdet_shots(video_path: Path, dur_s: float) -> list[dict[str, Any]]:
    r = run_utf8(["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", "scdet=threshold=8:sc_pass=0", "-f", "null", "-"])
    cuts = [0.0]
    for line in r.stderr.splitlines():
        m = re.search(r"lavfi\.scd\.time:\s*([\d.]+)", line)
        if m:
            t = float(m.group(1))
            if 0.25 < t < dur_s - 0.25 and (t - cuts[-1]) >= 0.35:
                cuts.append(t)
    cuts.append(dur_s)
    shots = []
    for i in range(len(cuts) - 1):
        shots.append({
            "shot_id": i + 1,
            "start_ms": int(round(cuts[i] * 1000)),
            "end_ms": int(round(cuts[i + 1] * 1000)),
            "source": "scdet_fallback",
        })
    return shots


def run_rea_decompose(video_path: Path, out_dir: Path, project_root: Path | None = None) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Run `rea-video decompose` as Single Source of Truth for shot boundaries."""
    out_dir.mkdir(parents=True, exist_ok=True)
    bd_path = out_dir / "breakdown.json"
    rea_exe = resolve_rea_exe(project_root)

    rea_info: dict[str, Any] = {"rea_exe": str(rea_exe) if rea_exe else None, "status": "not_run"}
    if rea_exe and not bd_path.exists():
        dec = run_utf8([
            str(rea_exe), "decompose", str(video_path),
            "-o", str(out_dir),
            "--no-vlm", "--no-asr", "--no-speakers", "--lang", "en",
        ])
        rea_info["returncode"] = dec.returncode
        rea_info["status"] = "ok" if dec.returncode == 0 else "failed"
        if dec.returncode == 0:
            run_utf8([str(rea_exe), "review", str(out_dir)])
    elif bd_path.exists():
        rea_info["status"] = "cached"

    shots: list[dict[str, Any]] = []
    if bd_path.exists():
        bd = json.loads(bd_path.read_text(encoding="utf-8-sig"))
        raw_shots = bd.get("shots") or bd.get("timeline") or []
        for idx, sh in enumerate(raw_shots, 1):
            st = float(sh.get("start", sh.get("start_s", 0.0)))
            en = float(sh.get("end", sh.get("end_s", st + float(sh.get("duration", 0.0)))))
            if en > st:
                shots.append({
                    "shot_id": idx,
                    "start_ms": int(round(st * 1000)),
                    "end_ms": int(round(en * 1000)),
                    "rea_label": sh.get("label") or sh.get("source_type"),
                    "rea_transition": sh.get("transition"),
                    "source": "rea_video",
                })
        rea_info["rea_audio_bpm"] = (bd.get("audio") or {}).get("bpm")
    return shots, rea_info


def extract_audio_telemetry(video_path: Path, dur_s: float, has_audio: bool, shots: list[dict[str, Any]]) -> dict[str, Any]:
    if not has_audio or dur_s <= 0.2:
        return {
            "detected_bpm": 0,
            "loudness_lufs": None,
            "beat_times_ms": [],
            "drop_times_ms": [],
            "silence_drops_ms": [],
            "per_shot_energy": {},
        }

    eb = run_utf8(["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "ebur128=framelog=quiet", "-f", "null", "-"])
    lufs_matches = re.findall(r"I:\s*([-\d.]+)\s*LUFS", eb.stderr)
    lufs = float(lufs_matches[-1]) if lufs_matches else None

    with tempfile.TemporaryDirectory() as td:
        wav_p = Path(td) / "audio.wav"
        run_utf8(["ffmpeg", "-y", "-v", "error", "-i", str(video_path), "-ar", "22050", "-ac", "1", "-c:a", "pcm_s16le", str(wav_p)])
        if not wav_p.exists() or wav_p.stat().st_size < 1000:
            return {"detected_bpm": 0, "loudness_lufs": lufs, "beat_times_ms": [], "drop_times_ms": [], "silence_drops_ms": [], "per_shot_energy": {}}

        y, sr = librosa.load(str(wav_p), sr=22050, mono=True)
        tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, start_bpm=120.0)
        bpm_val = float(np.asarray(tempo).reshape(-1)[0]) if np.asarray(tempo).size else 0.0
        beat_times_ms = [int(round(t * 1000)) for t in librosa.frames_to_time(beat_frames, sr=sr)]

        onset_env = librosa.onset.onset_strength(y=y, sr=sr)
        onset_times = librosa.times_like(onset_env, sr=sr)
        rms = librosa.feature.rms(y=y)[0]
        rms_times = librosa.times_like(rms, sr=sr)

        # Beat drops: strong onset peaks above 80th percentile separated by >= 1.5s
        drops_ms: list[int] = []
        if len(onset_env) > 4:
            thresh = float(np.percentile(onset_env, 82))
            for idx in range(1, len(onset_env) - 1):
                if onset_env[idx] >= thresh and onset_env[idx] >= onset_env[idx - 1] and onset_env[idx] >= onset_env[idx + 1]:
                    tms = int(round(float(onset_times[idx]) * 1000))
                    if not drops_ms or (tms - drops_ms[-1]) >= 1500:
                        drops_ms.append(tms)

        # Silence drops: quiet dips (< 15% of median RMS for >= 120ms) right before high energy
        silence_drops_ms: list[int] = []
        if len(rms) > 8:
            med = float(np.median(rms)) or 1e-5
            quiet = rms < (med * 0.18)
            in_q = False
            q_start = 0.0
            for idx, is_q in enumerate(quiet):
                t_cur = float(rms_times[idx])
                if is_q and not in_q:
                    in_q = True
                    q_start = t_cur
                elif not is_q and in_q:
                    in_q = False
                    if 0.12 <= (t_cur - q_start) <= 0.65 and q_start > 0.2:
                        silence_drops_ms.append(int(round(q_start * 1000)))

        per_shot: dict[int, float] = {}
        for sh in shots:
            s0, s1 = sh["start_ms"] / 1000.0, sh["end_ms"] / 1000.0
            mask = (rms_times >= s0) & (rms_times <= s1)
            per_shot[sh["shot_id"]] = round(float(rms[mask].mean()) / max(float(rms.max()), 1e-6), 3) if mask.any() else 0.0

        return {
            "detected_bpm": round(bpm_val, 1),
            "loudness_lufs": lufs,
            "beat_times_ms": beat_times_ms[:64],
            "drop_times_ms": drops_ms[:12],
            "silence_drops_ms": silence_drops_ms[:8],
            "per_shot_energy": per_shot,
        }


def _dominant_hex_palette(bgr_frames: list[np.ndarray], k: int = 5) -> list[str]:
    if not bgr_frames:
        return []
    samples = []
    for f in bgr_frames:
        small = cv2.resize(f, (48, 48))
        samples.append(small.reshape(-1, 3))
    pts = np.vstack(samples).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0)
    _, labels, centers = cv2.kmeans(pts, min(k, len(pts)), None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten())
    order = np.argsort(-counts)
    hexes = []
    for idx in order:
        b, g, r = [int(round(v)) for v in centers[idx]]
        hexes.append(f"#{r:02X}{g:02X}{b:02X}")
    return hexes


def extract_ransac_motion_and_frames(
    video_path: Path,
    shots: list[dict[str, Any]],
    out_sheet: Path,
    micro_fx_sheet: Path | None = None,
) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
    """Compute RANSAC Homography camera motion, Speed-Ramp motion curve, Peak-Burst micro_fx_sheet & dense_shots_sheet."""
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return shots, [], {"micro_fx_sheet": None, "luma_peaks_ms": [], "speed_ramp_shots": []}

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    all_sample_bgr: list[np.ndarray] = []
    sheet_rows: list[tuple[dict[str, Any], list[np.ndarray]]] = []
    burst_rows: list[tuple[str, list[np.ndarray]]] = []
    luma_peaks_ms: list[int] = []
    speed_ramp_shots: list[int] = []

    for sh in shots:
        f_start = max(0, int(round((sh["start_ms"] / 1000.0) * fps)) + 1)
        f_end = min(max(f_start + 1, total_frames - 1), int(round((sh["end_ms"] / 1000.0) * fps)) - 1)
        n_samples = min(12, max(4, (f_end - f_start) // 3 + 1))
        idxs = sorted(set(int(round(x)) for x in np.linspace(f_start, f_end, n_samples)))

        frames_bgr: list[np.ndarray] = []
        frames_gray: list[np.ndarray] = []
        frame_lumas: list[float] = []
        for fi in idxs:
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ok, frm = cap.read()
            if ok and frm is not None:
                frames_bgr.append(frm)
                small = cv2.resize(frm, (320, int(320 * frm.shape[0] / max(1, frm.shape[1]))))
                g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
                frames_gray.append(g)
                frame_lumas.append(float(g.mean()))

        # Representative start, mid, end frames for dense visual sheet
        rep_frames = []
        if frames_bgr:
            rep_frames = [frames_bgr[0], frames_bgr[len(frames_bgr) // 2], frames_bgr[-1]]
            all_sample_bgr.append(frames_bgr[len(frames_bgr) // 2])

        # RANSAC Homography + Motion Speed Curve between consecutive pairs in the shot
        dx_list, dy_list, scale_list, inlier_ratios, fg_energies, pair_speeds, pair_times_ms = [], [], [], [], [], [], []
        for i in range(len(frames_gray) - 1):
            g0, g1 = frames_gray[i], frames_gray[i + 1]
            dt_frames = max(1, idxs[i + 1] - idxs[i])
            h_img, w_img = g0.shape
            pts0 = cv2.goodFeaturesToTrack(g0, maxCorners=120, qualityLevel=0.02, minDistance=12)
            if pts0 is None or len(pts0) < 8:
                continue
            pts1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts0, None, winSize=(15, 15), maxLevel=2)
            if pts1 is None or st is None:
                continue
            good0 = pts0[st.flatten() == 1]
            good1 = pts1[st.flatten() == 1]
            if len(good0) < 8:
                continue

            H, mask = cv2.findHomography(good0, good1, cv2.RANSAC, 4.0)
            if H is None or mask is None:
                continue
            inliers = mask.flatten().astype(bool)
            inlier_ratio = float(inliers.mean())
            inlier_ratios.append(inlier_ratio)

            # Global background affine decomposition
            dx_norm = float(H[0, 2]) / max(w_img, 1)
            dy_norm = float(H[1, 2]) / max(h_img, 1)
            det2 = float(H[0, 0] * H[1, 1] - H[0, 1] * H[1, 0])
            sc_delta = math.sqrt(max(0.05, abs(det2))) - 1.0
            dx_list.append(dx_norm)
            dy_list.append(dy_norm)
            scale_list.append(sc_delta)

            # Subject/foreground residual motion + normalized per-frame total motion speed
            proj = cv2.perspectiveTransform(good0.reshape(-1, 1, 2), H).reshape(-1, 2)
            res = np.linalg.norm(good1.reshape(-1, 2) - proj, axis=1)
            fg_energies.append(float(np.percentile(res, 85)))
            disp = np.linalg.norm(good1.reshape(-1, 2) - good0.reshape(-1, 2), axis=1)
            pair_speeds.append(float(np.percentile(disp, 75)) / dt_frames)
            pair_times_ms.append(int(round((idxs[i + 1] / fps) * 1000)))

        cum_dx = float(sum(dx_list)) if dx_list else 0.0
        cum_dy = float(sum(dy_list)) if dy_list else 0.0
        cum_sc = float(sum(scale_list)) if scale_list else 0.0
        avg_inlier = float(np.mean(inlier_ratios)) if inlier_ratios else 1.0
        fg_energy = float(np.mean(fg_energies)) if fg_energies else 0.0
        jitter = float(np.std(dx_list) + np.std(dy_list)) if len(dx_list) >= 2 else 0.0

        # Motion Speed Curve across thirds of the shot (detects real Speed Ramps mathematically)
        speed_thirds = [0.0, 0.0, 0.0]
        speed_peak_ratio = 1.0
        has_speed_ramp = False
        peak_ms = (sh["start_ms"] + sh["end_ms"]) // 2
        if len(pair_speeds) >= 3:
            chunks = np.array_split(np.asarray(pair_speeds, dtype=np.float32), 3)
            speed_thirds = [round(float(c.mean()), 2) if len(c) else 0.0 for c in chunks]
            med_sp = max(0.35, float(np.median(pair_speeds)))
            max_idx = int(np.argmax(pair_speeds))
            speed_peak_ratio = round(float(pair_speeds[max_idx]) / med_sp, 2)
            has_speed_ramp = bool(speed_peak_ratio >= 1.85 and max(pair_speeds) >= 2.6)
            if has_speed_ramp:
                speed_ramp_shots.append(sh["shot_id"])
            peak_ms = pair_times_ms[max_idx] if max_idx < len(pair_times_ms) else peak_ms

        # Luminance spike detection (Flash / Halation / Glow burst)
        luma_spike_ratio = 1.0
        if len(frame_lumas) >= 3:
            med_l = max(8.0, float(np.median(frame_lumas)))
            l_idx = int(np.argmax(frame_lumas))
            luma_spike_ratio = round(float(frame_lumas[l_idx]) / med_l, 2)
            if luma_spike_ratio >= 1.25:
                l_ms = int(round((idxs[l_idx] / fps) * 1000))
                luma_peaks_ms.append(l_ms)
                if not has_speed_ramp:
                    peak_ms = l_ms

        # Conservative RANSAC classification (never hallucinates pan from moving foreground!)
        cam_class = "static"
        if avg_inlier >= 0.55:
            if abs(cum_sc) > 0.045 and abs(cum_sc) > max(abs(cum_dx), abs(cum_dy)) * 0.6:
                cam_class = "push_in" if cum_sc > 0 else "pull_out"
            elif abs(cum_dx) > 0.06:
                cam_class = "pan_right" if cum_dx < 0 else "pan_left"
            elif abs(cum_dy) > 0.06:
                cam_class = "tilt_down" if cum_dy < 0 else "tilt_up"
            elif jitter > 0.018:
                cam_class = "handheld_shake"
        elif fg_energy > 4.5:
            cam_class = "static_active_subject"

        # Color & luma stats
        luma, sat = 128.0, 64.0
        if rep_frames:
            hsv = cv2.cvtColor(rep_frames[1], cv2.COLOR_BGR2HSV)
            luma = float(hsv[:, :, 2].mean())
            sat = float(hsv[:, :, 1].mean())

        sh["camera_telemetry"] = {
            "homography_motion_class": cam_class,
            "bg_dx_norm": round(cum_dx, 4),
            "bg_dy_norm": round(cum_dy, 4),
            "bg_scale_delta": round(cum_sc, 4),
            "homography_inlier_ratio": round(avg_inlier, 3),
            "fg_motion_energy": round(fg_energy, 2),
            "motion_speed_curve": {
                "thirds_px_per_frame": speed_thirds,
                "speed_peak_ratio": speed_peak_ratio,
                "has_speed_ramp": has_speed_ramp,
            },
            "luma_spike_ratio": luma_spike_ratio,
            "peak_timestamp_ms": peak_ms,
            "mean_luma": round(luma, 1),
            "mean_saturation": round(sat, 1),
            "is_monochrome": sat < 18.0,
        }
        sheet_rows.append((sh, rep_frames))

        # Event-Driven Peak-Burst Extraction (6 frames @ ~8fps around motion/luma peak)
        if micro_fx_sheet is not None and (has_speed_ramp or luma_spike_ratio >= 1.25 or fg_energy >= 15.0) and len(burst_rows) < 10:
            center_f = int(round((peak_ms / 1000.0) * fps))
            half_win = max(6, int(round(0.38 * fps)))
            b_start = max(f_start, center_f - half_win)
            b_end = min(f_end, center_f + half_win)
            b_idxs = sorted(set(int(round(x)) for x in np.linspace(b_start, b_end, 6)))
            b_frames = []
            for bi in b_idxs:
                cap.set(cv2.CAP_PROP_POS_FRAMES, bi)
                ok_b, frm_b = cap.read()
                if ok_b and frm_b is not None:
                    b_frames.append(frm_b)
            if b_frames:
                label = f"Burst Shot {sh['shot_id']:02d} @ {peak_ms}ms | sp_ratio={speed_peak_ratio} | luma_spike={luma_spike_ratio} | fg={round(fg_energy,1)}"
                burst_rows.append((label, b_frames))

    cap.release()
    global_palette = _dominant_hex_palette(all_sample_bgr, k=5)

    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 16)
    except Exception:
        font = ImageFont.load_default()

    # Render dense_shots_sheet.jpg: 3 frames (start | mid | end) per shot row
    if sheet_rows:
        tw, th, hdr = 240, 340, 32
        cols = 3
        rows = len(sheet_rows)
        canvas = Image.new("RGB", (cols * tw + 40, rows * (th + hdr + 12) + 20), (18, 20, 23))
        draw = ImageDraw.Draw(canvas)
        for r_idx, (sh, rep_frames) in enumerate(sheet_rows):
            y0 = 10 + r_idx * (th + hdr + 12)
            ct = sh.get("camera_telemetry", {})
            header_txt = (
                f"Shot {sh['shot_id']:02d} [{sh['start_ms']}->{sh['end_ms']}ms] | "
                f"cam={ct.get('homography_motion_class')} | scale={ct.get('bg_scale_delta')} | "
                f"fg={ct.get('fg_motion_energy')} | sp_peak={ct['motion_speed_curve']['speed_peak_ratio']}"
            )
            draw.text((16, y0 + 4), header_txt, fill=(245, 190, 90), font=font)
            for c_idx, frm in enumerate(rep_frames[:3]):
                rgb = cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)
                im = Image.fromarray(rgb)
                im.thumbnail((tw - 8, th - 8))
                x0 = 16 + c_idx * tw + (tw - im.width) // 2
                canvas.paste(im, (x0, y0 + hdr + (th - im.height) // 2))
        out_sheet.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_sheet, quality=88)

    # Render micro_fx_sheet.jpg: 6-frame Peak-Burst strips (~8fps around spikes)
    micro_sheet_out = None
    if micro_fx_sheet is not None and burst_rows:
        tw, th, hdr = 180, 280, 30
        cols = 6
        rows = len(burst_rows)
        canvas = Image.new("RGB", (cols * tw + 30, rows * (th + hdr + 10) + 20), (14, 16, 20))
        draw = ImageDraw.Draw(canvas)
        for r_idx, (label, b_frames) in enumerate(burst_rows):
            y0 = 10 + r_idx * (th + hdr + 10)
            draw.text((14, y0 + 4), label, fill=(100, 230, 255), font=font)
            for c_idx, frm in enumerate(b_frames[:6]):
                rgb = cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)
                im = Image.fromarray(rgb)
                im.thumbnail((tw - 6, th - 6))
                x0 = 14 + c_idx * tw + (tw - im.width) // 2
                canvas.paste(im, (x0, y0 + hdr + (th - im.height) // 2))
        micro_fx_sheet.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(micro_fx_sheet, quality=88)
        micro_sheet_out = str(micro_fx_sheet)

    return shots, global_palette, {
        "micro_fx_sheet": micro_sheet_out,
        "luma_peaks_ms": luma_peaks_ms,
        "speed_ramp_shots": speed_ramp_shots,
    }


def extract_full_telemetry(
    video_path: Path,
    out_dir: Path,
    project_root: Path | None = None,
    use_rea: bool = True,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    meta = probe_video_meta(video_path)
    shots, rea_info = run_rea_decompose(video_path, out_dir, project_root=project_root) if use_rea else ([], {"status": "skipped_roundtrip"})

    if not shots:
        shots = _fallback_scdet_shots(video_path, meta["duration_sec"])
        boundary_source = "scdet_fallback"
    else:
        boundary_source = "rea_video"

    audio_tel = extract_audio_telemetry(video_path, meta["duration_sec"], meta["has_audio"], shots)
    dense_sheet = out_dir / "dense_shots_sheet.jpg"
    micro_sheet = out_dir / "micro_fx_sheet.jpg"
    shots, palette, fx_peaks = extract_ransac_motion_and_frames(video_path, shots, dense_sheet, micro_fx_sheet=micro_sheet)

    avg_shot = round(meta["duration_sec"] / max(1, len(shots)), 3)
    telemetry = {
        "schema_version": "2.6",
        "video_path": str(video_path),
        "timing_source_of_truth": boundary_source,
        "timing_confidence": "telemetry_locked",
        "meta": {
            **meta,
            "shot_count": len(shots),
            "avg_shot_duration_sec": avg_shot,
            "detected_bpm": audio_tel["detected_bpm"] or rea_info.get("rea_audio_bpm") or 0,
            "loudness_lufs": audio_tel["loudness_lufs"],
        },
        "dominant_hex_palette": palette,
        "audio_telemetry": audio_tel,
        "event_sampling": fx_peaks,
        "rea_info": rea_info,
        "shots": shots,
        "dense_shots_sheet": str(dense_sheet) if dense_sheet.exists() else None,
        "micro_fx_sheet": fx_peaks.get("micro_fx_sheet"),
    }
    (out_dir / "telemetry.json").write_text(json.dumps(telemetry, indent=2, ensure_ascii=False), encoding="utf-8")
    return telemetry
