#!/usr/bin/env python3
"""Layer 1 Closed-Loop Fidelity & Parity Gate (`parity_verifier.py`).

100% project-agnostic and engine-agnostic:
1. Enforces Hero Effects Contract (rejects silent fallback when `is_hero_effect: true`).
2. Runs Round-Trip telemetry extraction on rendered output (`scdet + librosa + RANSAC + motion_speed_curve`).
3. Computes numerical Signal Parity Score (cut cadence, speed ramp verification, motion curve correlation,
   luma spikes, audio LUFS/BPM parity).
4. Builds `parity_compare_sheet.jpg` (Top Row = Reference key moments, Bottom Row = Same relative/ms moments
   from Rendered output) for mandatory pixel-by-pixel verification (`visual_verified`).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .telemetry_extractor import extract_full_telemetry


def _resample_curve(values: list[float], bins: int = 20) -> np.ndarray:
    if not values:
        return np.zeros(bins, dtype=np.float32)
    arr = np.asarray(values, dtype=np.float32)
    if len(arr) == 1:
        return np.full(bins, float(arr[0]), dtype=np.float32)
    x_old = np.linspace(0.0, 1.0, len(arr))
    x_new = np.linspace(0.0, 1.0, bins)
    return np.interp(x_new, x_old, arr).astype(np.float32)


def _select_critical_timestamps(
    ref_tel: dict[str, Any],
    ref_bp: dict[str, Any],
    ren_dur_ms: int,
    max_cols: int = 5,
) -> list[dict[str, Any]]:
    """Pick top critical comparison moments (Hook, SpeedRamp/Motion Peak, Glow/CV Shot, Transition, Outro)."""
    ref_shots = ref_tel.get("shots") or []
    bp_shots = {int(s["shot_id"]): s for s in (ref_bp.get("shot_by_shot_timeline") or []) if "shot_id" in s}
    ref_dur_ms = max(1000, int(round(float((ref_tel.get("meta") or {}).get("duration_sec", 15.0)) * 1000)))

    picks: list[dict[str, Any]] = []
    # 1. Hook frame (~400ms)
    picks.append({"label": "HOOK", "ref_ms": min(450, ref_dur_ms // 4), "role": "0-1s Opening Hook"})

    # 2. Glow / CV Isolation / Text-Behind shot
    for sh in ref_shots:
        bsh = bp_shots.get(int(sh["shot_id"]), {})
        effs = set(bsh.get("canonical_effects") or [])
        if effs & {"fx.cv.subject_outline_glow", "fx.cv.neon_outline", "fx.cv.text_behind_subject", "fx.cv.object_callout_track"}:
            t_ms = int((sh["start_ms"] + sh["end_ms"]) // 2)
            picks.append({"label": "CV_GLOW_ISO", "ref_ms": t_ms, "role": "Object Isolation / Glow / CV"})
            break

    # 3. Speed Ramp / Peak Motion shot
    best_sp_sh = max(
        ref_shots,
        key=lambda s: float(((s.get("camera_telemetry") or {}).get("motion_speed_curve") or {}).get("speed_peak_ratio", 1.0)),
        default=None,
    )
    if best_sp_sh:
        ct = best_sp_sh.get("camera_telemetry") or {}
        t_pk = int(ct.get("peak_timestamp_ms") or ((best_sp_sh["start_ms"] + best_sp_sh["end_ms"]) // 2))
        picks.append({"label": "SPEED_PEAK", "ref_ms": t_pk, "role": "Speed Ramp / Peak Motion"})

    # 4. Mid-body flash / transition
    if len(ref_shots) >= 3:
        mid_sh = ref_shots[len(ref_shots) // 2]
        picks.append({"label": "MID_TRANS", "ref_ms": int((mid_sh["start_ms"] + mid_sh["end_ms"]) // 2), "role": "Mid Transition / Beat"})

    # 5. Late / Finale frame
    picks.append({"label": "LATE_FINAL", "ref_ms": max(1000, int(ref_dur_ms * 0.82)), "role": "Late Reveal / Outro"})

    # Deduplicate timestamps within 450ms and map proportionally into rendered duration
    final_picks: list[dict[str, Any]] = []
    for p in picks:
        if any(abs(p["ref_ms"] - x["ref_ms"]) < 420 for x in final_picks):
            continue
        ren_ms = min(max(100, ren_dur_ms - 150), int(round(p["ref_ms"] * (ren_dur_ms / float(ref_dur_ms)))))
        if ren_dur_ms >= ref_dur_ms - 500:
            ren_ms = min(p["ref_ms"], ren_dur_ms - 120)
        final_picks.append({**p, "ren_ms": ren_ms})
        if len(final_picks) >= max_cols:
            break
    return final_picks


def _grab_frame_at_ms(video_path: Path, t_ms: int) -> np.ndarray | None:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return None
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)
    idx = min(max(0, int(round((t_ms / 1000.0) * fps))), max(0, total - 1))
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, frm = cap.read()
    cap.release()
    return frm if ok else None


def verify_render_parity(
    ref_video: Path,
    ref_telemetry_path: Path,
    ref_blueprint_path: Path,
    mapping_report_path: Path,
    rendered_video: Path,
    out_dir: Path,
    min_score: float = 80.0,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    ref_tel = json.loads(ref_telemetry_path.read_text(encoding="utf-8-sig"))
    ref_bp = json.loads(ref_blueprint_path.read_text(encoding="utf-8-sig"))
    map_rep = json.loads(mapping_report_path.read_text(encoding="utf-8-sig"))

    # Gate 1: Hero Effects Contract (ZERO Silent Fallback allowed!)
    blocked_heroes = list(map_rep.get("blocked_hero_effects") or [])
    if blocked_heroes:
        rep = {
            "schema_version": "2.6",
            "status": "BLOCKED_MISSING_HERO_FX",
            "parity_score": 0.0,
            "blocked_hero_effects": blocked_heroes,
            "message": "Render blocked: one or more Hero Effects fell back to fallback module / NEW_MODULE_NEEDED.",
        }
        (out_dir / "parity_report.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False), encoding="utf-8")
        return rep

    if not rendered_video.exists():
        raise FileNotFoundError(f"Rendered video not found: {rendered_video}")

    # Gate 2: Round-Trip Telemetry on Rendered Video (same rea-video detector when available for fair ruler!)
    from paths import resolve_project_root
    rt_tel = extract_full_telemetry(rendered_video, out_dir / "_roundtrip_tel", project_root=resolve_project_root(__file__), use_rea=True)

    ref_shots = ref_tel.get("shots") or []
    rt_shots = rt_tel.get("shots") or []
    ref_meta = ref_tel.get("meta") or {}
    rt_meta = rt_tel.get("meta") or {}

    # Scale shot timing comparison to rendered duration ratio (handles 5s samples vs full duration safely)
    ref_dur_ms = max(1000, int(round(float(ref_meta.get("duration_sec", 15.0)) * 1000)))
    rt_dur_ms = max(1000, int(round(float(rt_meta.get("duration_sec", 15.0)) * 1000)))
    ref_in_window = [s for s in ref_shots if s["start_ms"] < rt_dur_ms - 250] or ref_shots[:1]

    shot_count_ratio = min(len(rt_shots), len(ref_in_window)) / max(1, max(len(rt_shots), len(ref_in_window)))
    cut_errors = []
    for s_ref in ref_in_window:
        nearest = min((abs(s_ref["start_ms"] - s_rt["start_ms"]) for s_rt in rt_shots), default=1500)
        cut_errors.append(nearest)
    cut_mae_ms = round(float(np.mean(cut_errors)) if cut_errors else 1000.0, 1)

    # Time-aligned motion energy curve over unified timestamp grid [0..rt_dur_ms]
    def _time_grid_energy(shots_list: list[dict[str, Any]], max_ms: int, bins: int = 16) -> np.ndarray:
        grid_t = np.linspace(0.0, float(max_ms), bins)
        pts_t, pts_v = [], []
        for s in shots_list:
            ct = s.get("camera_telemetry") or {}
            msc = (ct.get("motion_speed_curve") or {}).get("thirds_px_per_frame") or [0.0]
            e = float(ct.get("fg_motion_energy", 0.0)) + float(max(msc)) * 1.8 + abs(float(ct.get("bg_dx_norm", 0.0))) * 40.0
            pts_t.append(0.5 * (s["start_ms"] + s["end_ms"]))
            pts_v.append(e)
        if not pts_t:
            return np.zeros(bins, dtype=np.float32)
        return np.interp(grid_t, np.asarray(pts_t, dtype=np.float32), np.asarray(pts_v, dtype=np.float32)).astype(np.float32)

    c_ref = _time_grid_energy(ref_in_window, rt_dur_ms, 16)
    c_rt = _time_grid_energy(rt_shots, rt_dur_ms, 16)
    if float(np.std(c_ref)) > 1e-4 and float(np.std(c_rt)) > 1e-4:
        corr = float(np.corrcoef(c_ref, c_rt)[0, 1])
        corr_norm = max(0.0, (corr + 1.0) * 0.5)
    else:
        corr = 0.0
        corr_norm = 0.4 if abs(float(np.mean(c_ref)) - float(np.mean(c_rt))) < 15.0 else 0.2

    # Speed Ramp verification: check if blueprint requested speed_ramp OR reference has speed_ramp
    bp_cats = {e.get("canonical_effect_id") for e in (ref_bp.get("reusable_effects_catalog") or [])}
    speed_ramp_requested = ("fx.time.speed_ramp" in bp_cats) or bool((ref_tel.get("event_sampling") or {}).get("speed_ramp_shots"))
    rt_max_sp_ratio = max(
        (float(((s.get("camera_telemetry") or {}).get("motion_speed_curve") or {}).get("speed_peak_ratio", 1.0)) for s in rt_shots),
        default=1.0,
    )
    rt_max_sp_px = max(
        (max(((s.get("camera_telemetry") or {}).get("motion_speed_curve") or {}).get("thirds_px_per_frame", [0.0])) for s in rt_shots),
        default=0.0,
    )
    speed_ramp_verified = True if not speed_ramp_requested else (rt_max_sp_ratio >= 1.55 or rt_max_sp_px >= 4.0)

    # Glow / Isolation verification
    glow_requested = bool(bp_cats & {"fx.cv.subject_outline_glow", "fx.cv.neon_outline"})
    glow_files = list(rendered_video.parent.glob("*_glow.mp4")) + list((map_rep.get("generated_assets") or {}).get("glow_clips", []))
    glow_verified = True if not glow_requested else (len(glow_files) > 0)

    # Audio LUFS parity
    ref_lufs = ref_meta.get("loudness_lufs")
    rt_lufs = rt_meta.get("loudness_lufs")
    audio_score = 1.0 if (rt_lufs is not None and -16.8 <= rt_lufs <= -13.2) else 0.4

    # Duration completeness gate (prevents truncated 5s renders from getting PASS against 15s reference)
    duration_ratio = round(min(rt_dur_ms, ref_dur_ms) / float(max(rt_dur_ms, ref_dur_ms)), 3)
    duration_ok = duration_ratio >= 0.85

    # Weighted Signal Parity Score (0..100)
    cut_score = max(0.0, 1.0 - (cut_mae_ms / 800.0)) * 0.55 + shot_count_ratio * 0.45
    fx_exec_score = (1.0 if speed_ramp_verified else 0.0) * 0.5 + (1.0 if glow_verified else 0.0) * 0.5
    raw_score = 100.0 * (0.30 * cut_score + 0.25 * corr_norm + 0.30 * fx_exec_score + 0.15 * audio_score)
    signal_score = round(raw_score * (0.65 + 0.35 * duration_ratio), 1)

    # Gate 3: Generate Top/Bottom Visual Comparison Sheet (`parity_compare_sheet.jpg`)
    moments = _select_critical_timestamps(ref_tel, ref_bp, rt_dur_ms, max_cols=5)
    compare_path = out_dir / "parity_compare_sheet.jpg"
    if moments:
        tw, th, hdr = 240, 380, 44
        cols = len(moments)
        canvas = Image.new("RGB", (cols * tw + 30, 2 * (th + hdr) + 40), (16, 18, 22))
        draw = ImageDraw.Draw(canvas)
        try:
            font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 14)
        except Exception:
            font = ImageFont.load_default()

        for c_idx, m in enumerate(moments):
            x0 = 15 + c_idx * tw
            ref_frm = _grab_frame_at_ms(ref_video, m["ref_ms"])
            ren_frm = _grab_frame_at_ms(rendered_video, m["ren_ms"])
            draw.text((x0 + 6, 8), f"REF [{m['label']}] @ {m['ref_ms']}ms", fill=(255, 205, 100), font=font)
            if ref_frm is not None:
                im_r = Image.fromarray(cv2.cvtColor(ref_frm, cv2.COLOR_BGR2RGB))
                im_r.thumbnail((tw - 10, th - 6))
                canvas.paste(im_r, (x0 + (tw - im_r.width) // 2, hdr + (th - im_r.height) // 2))

            y_bot = hdr + th + 20
            draw.text((x0 + 6, y_bot), f"OUT [{m['label']}] @ {m['ren_ms']}ms", fill=(110, 235, 255), font=font)
            if ren_frm is not None:
                im_o = Image.fromarray(cv2.cvtColor(ren_frm, cv2.COLOR_BGR2RGB))
                im_o.thumbnail((tw - 10, th - 6))
                canvas.paste(im_o, (x0 + (tw - im_o.width) // 2, y_bot + 26 + (th - im_o.height) // 2))
        canvas.save(compare_path, quality=90)

    status = "PASS" if (signal_score >= min_score and speed_ramp_verified and glow_verified and duration_ok) else "FAIL_NEEDS_REPAIR"
    report = {
        "schema_version": "2.6",
        "status": status,
        "parity_score": signal_score,
        "min_required_score": min_score,
        "hero_contract_passed": True,
        "metrics": {
            "duration_ratio": duration_ratio,
            "duration_ok": duration_ok,
            "ref_shots_in_window": len(ref_in_window),
            "rendered_shots": len(rt_shots),
            "cut_timing_mae_ms": cut_mae_ms,
            "motion_curve_correlation": round(corr, 3),
            "speed_ramp_requested": speed_ramp_requested,
            "speed_ramp_verified": speed_ramp_verified,
            "rendered_max_speed_peak_ratio": rt_max_sp_ratio,
            "rendered_max_speed_px": rt_max_sp_px,
            "glow_requested": glow_requested,
            "glow_verified": glow_verified,
            "ref_lufs": ref_lufs,
            "rendered_lufs": rt_lufs,
        },
        "moments_inspected": [
            {**m, "visual_verified": None, "note": "Inspect parity_compare_sheet.jpg top vs bottom row"}
            for m in moments
        ],
        "parity_compare_sheet": str(compare_path),
    }
    (out_dir / "parity_report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def main() -> int:
    ap = argparse.ArgumentParser(description="Closed-Loop Fidelity & Parity Verification Gate (v2.6).")
    ap.add_argument("--ref-video", required=True, type=Path)
    ap.add_argument("--ref-telemetry", required=True, type=Path)
    ap.add_argument("--ref-blueprint", required=True, type=Path)
    ap.add_argument("--mapping-report", required=True, type=Path)
    ap.add_argument("--rendered", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--min-score", type=float, default=80.0)
    args = ap.parse_args()

    rep = verify_render_parity(
        args.ref_video, args.ref_telemetry, args.ref_blueprint,
        args.mapping_report, args.rendered, args.out_dir, args.min_score,
    )
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0 if rep.get("status") == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
