#!/usr/bin/env python3
"""Universal beat-locked, multi-layer, license-tracked audio mixer for any RP / AutoStore video.

Automatically turns silent or bare-VO renders into lively 3-layer masters:
  1. Normalized Voiceover / Source Dialogue (with silence-gap detection)
  2. Licensed CC0/CC-BY Music Bed (auto-picked by mood from audio_sources.json, zero repetition,
     beat-aligned & extended cleanly, ducked dynamically with sidechaincompress + gap swells)
  3. Cut- and Beat-Synced Motion/UI SFX from verified kits (aligned via sync.at)
Exports final MP4 + WAV master + per-project audio_sources.json + credits.txt + strict QA gate.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

_HERE = Path(__file__).absolute().parent
TEMPLATES_DIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
RE_DIR = TEMPLATES_DIR / "reverse_engine"
for _p in (str(TEMPLATES_DIR), str(RE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
from paths import resolve_project_root  # noqa: E402
import resource_governor  # noqa: E402
from audio_crate_digger import is_primitive_banned  # noqa: E402

ROOT = resolve_project_root(__file__)

LIB_DIR = ROOT / "01_Assets" / "audio_library"
SOURCES_JSON = LIB_DIR / "audio_sources.json"
TASTE_JSON = LIB_DIR / "CURATED_MUSIC_TASTE.json"
WYZOWL_DIR = LIB_DIR / "wyzowl-sfx-kit"
TRENDING_DIR = ROOT / "03_Production" / "audio" / "trending"
USAGE_HISTORY = ROOT / "09_AI_Editor" / "feedback" / "audio_usage_history.json"


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    proc = resource_governor.run_governed_subprocess(cmd, cooldown_s=0.0)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(cmd)}\n{proc.stderr}")
    return proc


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_video_duration(video_path: Path) -> float:
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(video_path)])
    return float(json.loads(r.stdout)["format"]["duration"])


def has_audio_stream(video_path: Path) -> bool:
    r = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_type", "-of", "json", str(video_path)])
    return len(json.loads(r.stdout).get("streams", [])) > 0


def detect_visual_cuts(video_path: Path, threshold: float = 6.0, min_gap_s: float = 0.85) -> list[float]:
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-vf", f"scdet=threshold={threshold}:sc_pass=0", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    raw_cuts = []
    for line in r.stderr.splitlines():
        m = re.search(r"lavfi\.scd\.score:\s*([\d.]+),\s*lavfi\.scd\.time:\s*([\d.]+)", line)
        if m:
            raw_cuts.append((float(m.group(1)), float(m.group(2))))
    selected: list[float] = []
    for _, t in raw_cuts:
        if t < 0.35:
            continue
        if not selected or (t - selected[-1]) >= min_gap_s:
            selected.append(round(t, 3))
    return selected


def detect_vo_silences(audio_path: Path, dur_s: float) -> list[tuple[float, float]]:
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(audio_path), "-af", "silencedetect=noise=-32dB:d=0.22", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    pauses: list[tuple[float, float]] = []
    cur_start: float | None = None
    for line in r.stderr.splitlines():
        ms = re.search(r"silence_start:\s*([\d.]+)", line)
        me = re.search(r"silence_end:\s*([\d.]+)", line)
        if ms:
            cur_start = float(ms.group(1))
        elif me and cur_start is not None:
            end = min(dur_s, float(me.group(1)))
            if end - cur_start >= 0.18:
                pauses.append((round(cur_start, 3), round(end, 3)))
            cur_start = None
    if cur_start is not None and dur_s - cur_start >= 0.18:
        pauses.append((round(cur_start, 3), round(dur_s, 3)))
    return pauses


def load_recent_music(limit: int = 3) -> list[str]:
    if not USAGE_HISTORY.exists():
        return []
    hist = json.loads(USAGE_HISTORY.read_text(encoding="utf-8"))
    return [h.get("music_rel_path", "") for h in hist[-limit:]]


def append_usage_history(music_rel: str, output_mp4: Path, mood: str) -> None:
    USAGE_HISTORY.parent.mkdir(parents=True, exist_ok=True)
    hist = json.loads(USAGE_HISTORY.read_text(encoding="utf-8")) if USAGE_HISTORY.exists() else []
    hist.append({
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "output": str(output_mp4),
        "mood": mood,
        "music_rel_path": music_rel,
    })
    USAGE_HISTORY.write_text(json.dumps(hist[-50:], indent=2, ensure_ascii=False), encoding="utf-8")


def pick_music(mood: str, min_dur: float, cc0_only: bool = False, override_music: str = "") -> dict:
    if not SOURCES_JSON.exists():
        raise FileNotFoundError(f"Missing audio registry {SOURCES_JSON}; run fetch_licensed_audio.py --audit-existing first.")
    reg = json.loads(SOURCES_JSON.read_text(encoding="utf-8"))
    music_map = reg.get("music", {})
    if override_music:
        for rel, m in music_map.items():
            if override_music.lower() in rel.lower() or override_music.lower() in m.get("title", "").lower():
                return m
        p = Path(override_music)
        if not p.exists() and (ROOT / override_music).exists():
            p = ROOT / override_music
        if p.exists():
            return {
                "rel_path": str(p),
                "abs_path": str(p),
                "sha256": sha256_file(p),
                "title": p.stem,
                "creator": "Custom Override",
                "license": "User-supplied",
                "attribution_required": False,
                "attribution_text": "",
                "analysis": {},
            }
        raise ValueError(f"Music '{override_music}' not found in registry or filesystem.")

    recent = set(load_recent_music(3))
    taste = json.loads(TASTE_JSON.read_text(encoding="utf-8")) if TASTE_JSON.exists() else {}
    avoid_set = set(taste.get("avoid_for_reels") or [])
    taste_scores = {t["rel_path"]: (t.get("vibe", ""), float(t.get("taste_score", 0.7))) for t in (taste.get("approved_tracks") or [])}

    mood_l = mood.lower()
    keywords = {
        "chill": ["lofi", "chill", "cafe", "melody", "ambient", "jazz", "acoustic", "warm"],
        "cafe": ["lofi", "cafe", "espresso", "jazz", "acoustic", "warm", "chill"],
        "gaming": ["gaming", "racing", "synthwave", "electronic", "cyber", "trap", "hip", "beat"],
        "ambient": ["ambient", "minimal", "apple", "soft", "pad", "chill"],
        "energy": ["hip", "trap", "electronic", "racing", "house", "upbeat", "funk", "afro"],
        "afro": ["afro", "house", "groove", "melodic"],
        "phonk": ["phonk", "carti", "rap", "gritty", "dark"],
        "arabic": ["arabic", "drum", "urban", "synthwave"],
        "urban": ["hip", "trap", "urban", "boom", "rnb"],
        "cinematic": ["cinematic", "epic", "piano", "ballad", "tension"],
    }.get(mood_l, [mood_l])

    cands = []
    for rel, m in music_map.items():
        if rel in avoid_set or is_primitive_banned(f"{rel} {m.get('title', '')}"):
            continue
        if cc0_only and m.get("attribution_required"):
            continue
        dur = m.get("analysis", {}).get("duration_s") or 0
        if dur < 12.0:
            continue
        vibe_str, t_score = taste_scores.get(rel, ("", 0.7))
        hay = " ".join([rel, m.get("title", ""), m.get("genre", ""), vibe_str] + m.get("mood_tags", [])).lower()
        hits = sum(2 for k in keywords if k in hay)
        clash = m.get("analysis", {}).get("vocal_clash_pct", 20.0)
        repeat_pen = -50.0 if rel in recent else 0.0
        len_bonus = 6.0 if dur >= min_dur else 0.0
        cc0_bonus = 2.0 if not m.get("attribution_required") else 0.0
        score = hits * 10.0 + t_score * 15.0 - clash * 1.1 + repeat_pen + len_bonus + cc0_bonus
        cands.append((score, m))
    if not cands:
        raise RuntimeError("No verified licensed music tracks matched criteria in audio_sources.json.")
    cands.sort(key=lambda x: x[0], reverse=True)
    return cands[0][1]


def align_and_extend_music(
    src_path: Path,
    dst_wav: Path,
    target_dur: float,
    first_cut_s: float | None,
    work_dir: Path,
    forced_start_s: float | None = None,
) -> None:
    raw = work_dir / "_music_raw_48k.wav"
    run(["ffmpeg", "-y", "-hide_banner", "-i", str(src_path), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(raw)])
    with wave.open(str(raw), "rb") as wf:
        sr = wf.getframerate()
        arr = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    mono = arr.reshape(-1, 2).mean(axis=1)
    src_dur = len(mono) / sr

    # Align strongest early beat peak onto first major visual cut if within +/- 0.6s
    trim_start = max(0.0, float(forced_start_s)) if forced_start_s is not None else 0.0
    if forced_start_s is None and first_cut_s and 1.2 <= first_cut_s <= 6.0:
        hop = 480
        nf = min(len(mono) // hop, int((first_cut_s + 1.2) * 100))
        env = np.sqrt(np.mean(mono[: nf * hop].reshape(nf, hop) ** 2, axis=1))
        onset = np.maximum(0.0, np.diff(env, prepend=env[0]))
        peaks, _ = find_peaks(onset, height=np.percentile(onset, 85), distance=25)
        peak_times = [float(p * 0.01) for p in peaks]
        near = [pt for pt in peak_times if 0.0 <= (pt - first_cut_s) <= 0.65]
        if near:
            trim_start = near[0] - first_cut_s

    avail = src_dur - trim_start
    if avail >= target_dur + 0.05:
        run([
            "ffmpeg", "-y", "-hide_banner", "-i", str(raw),
            "-af", f"atrim={trim_start:.4f}:{trim_start + target_dur:.4f},asetpts=PTS-STARTPTS",
            "-c:a", "pcm_s16le", str(dst_wav)
        ])
    else:
        # Clean crossfaded loop to seamlessly cover target_dur
        part_len = max(4.0, avail - 0.15)
        run([
            "ffmpeg", "-y", "-hide_banner", "-i", str(raw),
            "-af", f"atrim={trim_start:.4f}:{trim_start + part_len:.4f},asetpts=PTS-STARTPTS,aloop=loop=-1:size={int(part_len * sr)},atrim=0:{target_dur:.4f}",
            "-c:a", "pcm_s16le", str(dst_wav)
        ])


def build_pause_swell_expr(pauses: list[tuple[float, float]], dur_s: float, speech_gain: float, pause_gain: float, ramp: float = 0.075) -> str:
    if not pauses:
        return f"{pause_gain:.3f}"
    parts = []
    for s, e in pauses:
        a = max(0.0, s - ramp * 0.4)
        b = s + ramp
        c = max(b, e - ramp)
        d = min(dur_s, e + ramp * 0.4)
        delta = pause_gain - speech_gain
        parts.append(
            f"if(between(t,{a:.3f},{d:.3f}),"
            f"if(lt(t,{b:.3f}),{delta:.3f}*((t-{a:.3f})/{max(b-a,0.01):.3f}),"
            f"if(gt(t,{c:.3f}),{delta:.3f}*(({d:.3f}-t)/{max(d-c,0.01):.3f}),{delta:.3f})),0)"
        )
    return f"{speech_gain:.3f}+(" + "+".join(parts) + ")"


def two_pass_loudnorm(src_wav: Path, dst_wav: Path, target_i: float = -15.0, target_tp: float = -1.8) -> None:
    p1 = run([
        "ffmpeg", "-y", "-hide_banner", "-i", str(src_wav),
        "-af", f"loudnorm=I={target_i}:TP={target_tp}:LRA=8:print_format=json",
        "-f", "null", "-"
    ])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p1.stderr, re.S)
    if not m:
        raise RuntimeError(f"Failed loudnorm pass 1:\n{p1.stderr}")
    st = json.loads(m.group(0))
    run([
        "ffmpeg", "-y", "-hide_banner", "-i", str(src_wav),
        "-af", (
            f"loudnorm=I={target_i}:TP={target_tp}:LRA=8:linear=true:"
            f"measured_I={st['input_i']}:measured_TP={st['input_tp']}:"
            f"measured_LRA={st['input_lra']}:measured_thresh={st['input_thresh']}:"
            f"offset={st['target_offset']}"
        ),
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dst_wav)
    ])


def measure_ebur128(path: Path) -> dict:
    proc = run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"])
    out = {}
    for pat, key in [(r"I:\s*([-\d.]+)\s*LUFS", "integrated_lufs"), (r"LRA:\s*([-\d.]+)\s*LU", "lra_lu"), (r"Peak:\s*([-\d.]+)\s*dBFS", "true_peak_dbtp")]:
        matches = re.findall(pat, proc.stderr)
        if matches:
            out[key] = float(matches[-1])
    return out


def apply_music_shaping(
    mus_wav: Path,
    shaped_wav: Path,
    lowpass_windows: list[dict] | None,
    silence_windows: list[dict] | None,
) -> None:
    """Apply blueprint-driven pre-drop lowpass (450Hz) and silence_drop gating to music bed."""
    filters: list[str] = []
    for lw in (lowpass_windows or []):
        st = float(lw["start_s"])
        en = float(lw["end_s"])
        hz = int(lw.get("cutoff_hz", 450))
        if en > st:
            filters.append(f"lowpass=f={hz}:enable='between(t,{st:.3f},{en:.3f})'")
    for sw in (silence_windows or []):
        st = float(sw["start_s"])
        en = float(sw["end_s"])
        if en > st:
            filters.append(f"volume=volume=0:enable='between(t,{st:.3f},{en:.3f})'")
    if not filters:
        run(["ffmpeg", "-y", "-hide_banner", "-i", str(mus_wav), "-c:a", "pcm_s16le", str(shaped_wav)])
        return
    run(["ffmpeg", "-y", "-hide_banner", "-i", str(mus_wav), "-af", ",".join(filters), "-c:a", "pcm_s16le", str(shaped_wav)])


def validate_no_banned_synthetic_sfx(cues_or_paths: list[Any]) -> None:
    """Hard ban on code-synthesized SFX (sfx_pro_transitions/) across all agency mixes."""
    for item in cues_or_paths or []:
        rel = str(item.get("rel_path") or item.get("path") or "") if isinstance(item, dict) else str(item)
        if "sfx_pro_transitions" in rel.lower().replace("\\", "/"):
            raise ValueError(f"BANNED_SYNTHETIC_SFX: '{rel}' is from sfx_pro_transitions/ and strictly banned by Agency OS.")


def build_sfx_track(
    cuts: list[float],
    dur_s: float,
    out_sfx: Path,
    sfx_plan: dict | None = None,
    agency_mix: bool = False,
) -> list[dict]:
    if sfx_plan is not None:
        raw_plan_cues = sfx_plan.get("cues") or []
        validate_no_banned_synthetic_sfx(raw_plan_cues)
        if not raw_plan_cues:
            # 0 SFX explicitly allowed (Music Only / Voice Only / Bare Beat) without loading Wyzowl catalog
            run(["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-t", f"{dur_s:.6f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(out_sfx)])
            return []
    elif agency_mix:
        # --agency-mix without sfx_plan -> clean 0 SFX (Bare Beat) without loading Wyzowl catalog
        run(["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-t", f"{dur_s:.6f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(out_sfx)])
        return []

    smap: dict[str, Any] = {}
    wyz_json = WYZOWL_DIR / "sounds.json"

    def _get_smap() -> dict[str, Any]:
        nonlocal smap
        if not smap and wyz_json.exists():
            wdata = json.loads(wyz_json.read_text(encoding="utf-8"))
            smap = {s["file"]: s for s in wdata.get("sounds", [])}
        return smap

    if sfx_plan is not None:
        raw_plan_cues = sfx_plan.get("cues") or []
        cues: list[tuple[float, str, float, str, float, str, str, int, float | None]] = []
        for q in raw_plan_cues:
            rel_lib = str(q["rel_path"])
            src_f = LIB_DIR / rel_lib
            if not src_f.exists():
                raise FileNotFoundError(f"SFX cue missing on disk: {src_f}")
            sync_at = float(q.get("sync_at", 0.0))
            if sync_at == 0.0 and rel_lib.startswith("wyzowl-sfx-kit/"):
                wf_key = rel_lib.split("wyzowl-sfx-kit/", 1)[1]
                sync_at = float((_get_smap().get(wf_key) or {}).get("sync", {}).get("at", 0.0))
            gain_db = float(q["gain_db"]) if q.get("gain_db") is not None else None
            cues.append((
                float(q["target_s"]),
                rel_lib,
                float(q.get("gain", 0.36)),
                str(q.get("role", "Blueprint SFX")),
                sync_at,
                str(q.get("license", "CC0-1.0")),
                str(q.get("url", "https://github.com/wyzowl/sfx-kit")),
                int(q.get("highpass_hz") or (80 if any(k in rel_lib.lower() for k in ("whoosh", "swish", "riser", "swipe")) else 0)),
                gain_db,
            ))
    else:
        _get_smap()
        # Diverse tactile rotation so consecutive cuts never repeat the exact same SFX
        cut_palette = [
            ("sounds/whooshes/whoosh-medium-soft.wav", 0.38),
            ("sounds/swishes-and-zips/swish-soft.wav", 0.36),
            ("sounds/pops/pop-medium-in.wav", 0.40),
            ("sounds/whooshes/whoosh-fast-soft.wav", 0.38),
            ("sounds/interface/click-tap-medium.wav", 0.38),
            ("sounds/pops/pop-small-in.wav", 0.38),
        ]
        raw_cues: list[tuple[float, str, float, str]] = [
            (0.031, "sounds/booms-and-bass/boom-hit-soft.wav", 0.32, "Opening entry hit"),
        ]
        for idx, c in enumerate(cuts):
            if c >= dur_s - 0.6:
                continue
            if idx == 0 and c >= 1.5:
                raw_cues.append((c, "sounds/risers-and-fallers/riser-1s-soft.wav", 0.32, f"First major cut riser @ {c:.2f}s"))
                raw_cues.append((c, "sounds/booms-and-bass/boom-drop-soft.wav", 0.28, f"First major cut beat drop @ {c:.2f}s"))
            else:
                rel_sfx, gain = cut_palette[idx % len(cut_palette)]
                raw_cues.append((c, rel_sfx, gain, f"Visual cut transition @ {c:.2f}s"))
        if dur_s >= 3.0:
            raw_cues.append((max(0.2, dur_s - 0.45), "sounds/booms-and-bass/boom-hit-soft.wav", 0.28, "Clean closing button-end hit"))

        cues = []
        for target_s, rel_f, gain, role in raw_cues:
            meta = smap[rel_f]
            hp = 80 if any(k in rel_f.lower() for k in ("whoosh", "swish", "riser", "swipe")) else 0
            cues.append((
                target_s, f"wyzowl-sfx-kit/{rel_f}", gain, role,
                float(meta["sync"]["at"]), "CC0-1.0", "https://github.com/wyzowl/sfx-kit", hp, None
            ))

    cmd = ["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-t", f"{dur_s:.6f}", "-i", "anullsrc=r=48000:cl=stereo"]
    fc, labels, used = [], [], []
    for idx, (target_s, rel_lib, gain, role, sync_at, lic, url, hp_hz, gain_db) in enumerate(cues, start=1):
        start_s = max(0.0, target_s - sync_at)
        delay_ms = int(round(start_s * 1000))
        cmd += ["-i", str(LIB_DIR / rel_lib)]
        hp_filt = f",highpass=f={hp_hz}" if hp_hz > 0 else ""
        norm_peak_dbfs = None
        if agency_mix or (hp_hz >= 80 and "sfx_pro_transitions" not in rel_lib):
            try:
                _chk_wav = out_sfx.with_name(f"_hpfchk_{idx}.wav")
                _chk_af = f"highpass=f={hp_hz}" if hp_hz > 0 else "anull"
                run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(LIB_DIR / rel_lib), "-af", _chk_af, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(_chk_wav)])
                _arr_h, _ = _read_pcm16_stereo(_chk_wav)
                _chk_wav.unlink(missing_ok=True)
                _h_rms = float(np.sqrt(np.mean(_arr_h ** 2)) + 1e-9)
                _h_pk = float(np.max(np.abs(_arr_h)) + 1e-9)
                norm_peak_dbfs = float(20.0 * np.log10(_h_pk))
                if hp_hz >= 80 and "sfx_pro_transitions" not in rel_lib:
                    _raw_wav = out_sfx.with_name(f"_rawchk_{idx}.wav")
                    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(LIB_DIR / rel_lib), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(_raw_wav)])
                    _arr_r, _ = _read_pcm16_stereo(_raw_wav)
                    _raw_wav.unlink(missing_ok=True)
                    _raw_rms = float(np.sqrt(np.mean(_arr_r ** 2)) + 1e-9)
                    if 20.0 * np.log10(_raw_rms / _h_rms) > 5.0:
                        hp_filt = ",highpass=f=30"
                        _chk_wav2 = out_sfx.with_name(f"_hpfchk2_{idx}.wav")
                        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(LIB_DIR / rel_lib), "-af", "highpass=f=30", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(_chk_wav2)])
                        _arr_h2, _ = _read_pcm16_stereo(_chk_wav2)
                        _chk_wav2.unlink(missing_ok=True)
                        norm_peak_dbfs = float(20.0 * np.log10(float(np.max(np.abs(_arr_h2)) + 1e-9)))
            except Exception:
                pass
        if agency_mix:
            # Normalize-Before-Gain: reference peak to -1.0 dBFS first so quiet SFX are never double-attenuated
            target_rel_db = float(gain_db) if gain_db is not None else float(20.0 * np.log10(max(float(gain), 1e-6)))
            norm_shift_db = (-1.0 - norm_peak_dbfs) if norm_peak_dbfs is not None else 0.0
            eff_gain = float(10.0 ** ((norm_shift_db + target_rel_db) / 20.0))
            vol_expr = f"volume={eff_gain:.5f}"
        else:
            eff_gain = float(gain) if "anticipation" in str(role).lower() else max(float(gain), 0.90)
            vol_expr = f"volume={eff_gain:.3f}"
        fc.append(f"[{idx}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo{hp_filt},{vol_expr},adelay={delay_ms}|{delay_ms}[s{idx}]")
        labels.append(f"[s{idx}]")
        used.append({
            "rel_path": rel_lib,
            "target_s": target_s,
            "start_s": round(start_s, 3),
            "role": role,
            "raw_peak_dbfs": round(norm_peak_dbfs, 2) if norm_peak_dbfs is not None else None,
            "gain_db": gain_db if gain_db is not None else round(20.0 * np.log10(max(eff_gain, 1e-6)), 2),
            "license": lic,
            "collection_url": url,
        })
    fade_st = max(0.0, dur_s - 0.35)
    fc.append(f"[0:a]{''.join(labels)}amix=inputs={len(labels)+1}:duration=first:normalize=0,afade=t=out:st={fade_st:.3f}:d=0.35[sout]")
    cmd += ["-filter_complex", ";".join(fc), "-map", "[sout]", "-c:a", "pcm_s16le", str(out_sfx)]
    run(cmd)
    return used


def build_transition_duck_expr(cues: list[dict[str, Any]], base_vol: float = 0.84, duck_vol: float = 0.50, ramp: float = 0.04) -> str:
    """v7.0 Micro-ducking envelope (~-4.5 dB over ~240ms) around every non-anticipation transition SFX hit."""
    wins: list[tuple[float, float]] = []
    for q in cues or []:
        role_l = str(q.get("role", "")).lower()
        if "anticipation" in role_l:
            continue
        t0 = float(q.get("target_s", 0.0))
        if t0 < 0.08:
            continue
        wins.append((max(0.0, t0 - 0.11), t0 + 0.13))
    if not wins:
        return f"{base_vol:.3f}"
    parts: list[str] = []
    drop = base_vol - duck_vol
    for s, e in wins:
        s0, s1 = max(0.0, s - ramp), s
        e0, e1 = e, e + ramp
        parts.append(
            f"if(between(t,{s:.3f},{e:.3f}),{drop:.4f},"
            f"if(between(t,{s0:.3f},{s:.3f}),{drop:.4f}*(t-{s0:.3f})/{ramp:.3f},"
            f"if(between(t,{e0:.3f},{e1:.3f}),{drop:.4f}*({e1:.3f}-t)/{ramp:.3f},0)))"
        )
    return f"max({duck_vol:.3f},{base_vol:.3f}-(" + "+".join(parts) + "))"


def _read_pcm16_stereo(wav_path: Path) -> tuple[np.ndarray, int]:
    import wave

    with wave.open(str(wav_path), "rb") as wf:
        sr = wf.getframerate()
        ch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        arr = arr.reshape(-1, ch)[:, :2]
    else:
        arr = np.repeat(arr[:, None], 2, axis=1)
    return arr, sr


def measure_sfx_audibility_gate(
    final_mp4: Path,
    mus_raw_wav: Path | None,
    sfx_used: list[dict[str, Any]],
    dur_s: float,
    work_dir: Path,
    min_delta_db: float = 1.5,
    has_vo: bool = False,
) -> dict[str, Any]:
    """Acoustic SFX Audibility Gate: measure rendered waveform +/-150ms vs music-only stem."""
    if not sfx_used:
        return {"status": "PASS", "min_delta_db": min_delta_db, "checked_cues": 0, "failed_cues": [], "cues": []}

    final_wav = work_dir / "_audit_final_48k.wav"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(final_mp4), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(final_wav)])
    fin_st, sr = _read_pcm16_stereo(final_wav)

    mus_scaled = None
    if mus_raw_wav and mus_raw_wav.exists():
        mus_48 = work_dir / "_audit_mus_48k.wav"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mus_raw_wav), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(mus_48)])
        mus_st, _ = _read_pcm16_stereo(mus_48)
        n_common = min(len(fin_st), len(mus_st))
        fin_m = fin_st[:n_common]
        mus_m = mus_st[:n_common]

        # Calibrate un-ducked music stem to exact baseline music level in final MP4 (outside +/-350ms of SFX)
        cue_ts = [float(q.get("target_s", 0.0)) for q in sfx_used]
        bg_ratios: list[float] = []
        win_samp = int(0.15 * sr)
        for st_s in np.arange(0.30, max(0.35, dur_s - 0.90), 0.25):
            if any(abs(st_s - qt) < 0.36 for qt in cue_ts):
                continue
            i0 = int(st_s * sr)
            i1 = min(n_common, i0 + win_samp)
            if i1 - i0 < win_samp // 2:
                continue
            mr = float(np.sqrt(np.mean(mus_m[i0:i1] ** 2)))
            fr = float(np.sqrt(np.mean(fin_m[i0:i1] ** 2)))
            if mr > 1e-4 and fr > 1e-4:
                bg_ratios.append(fr / mr)
        if bg_ratios:
            scale = float(np.median(bg_ratios))
        else:
            scale = float(np.sqrt(np.mean(fin_m ** 2) + 1e-9) / max(1e-5, float(np.sqrt(np.mean(mus_m ** 2) + 1e-9))))
        if has_vo:
            scale = min(scale, 0.72)
        mus_scaled = mus_m * scale

    half_w = int(0.15 * sr)
    cue_reports: list[dict[str, Any]] = []
    failed: list[dict[str, Any]] = []
    for q in sfx_used:
        t0 = float(q.get("target_s", 0.0))
        role = str(q.get("role", "Transition"))
        is_antic = "anticipation" in role.lower()
        c_idx = int(round(t0 * sr))
        i0 = max(0, c_idx - half_w)
        i1 = min(len(fin_st), c_idx + half_w)
        if i1 <= i0:
            continue
        fin_win = fin_st[i0:i1]
        fin_rms_db = round(float(20.0 * np.log10(float(np.sqrt(np.mean(fin_win ** 2))) + 1e-9)), 2)
        fin_pk_db = round(float(20.0 * np.log10(float(np.max(np.abs(fin_win))) + 1e-9)), 2)

        if mus_scaled is not None and i1 <= len(mus_scaled):
            mus_win = mus_scaled[i0:i1]
            mus_rms_db = round(float(20.0 * np.log10(float(np.sqrt(np.mean(mus_win ** 2))) + 1e-9)), 2)
            mus_pk_db = round(float(20.0 * np.log10(float(np.max(np.abs(mus_win))) + 1e-9)), 2)
            delta_db = round(fin_rms_db - mus_rms_db, 2)
            pk_delta_db = round(fin_pk_db - mus_pk_db, 2)
        else:
            mus_rms_db = -90.0
            delta_db = round(fin_rms_db - (-32.0), 2)
            pk_delta_db = delta_db

        item = {
            "target_s": round(t0, 3),
            "role": role,
            "rel_path": q.get("rel_path", ""),
            "final_rms_db": fin_rms_db,
            "music_ref_rms_db": mus_rms_db,
            "sfx_delta_db": delta_db,
            "sfx_peak_delta_db": pk_delta_db,
            "enforced": not is_antic,
            "pass": True if is_antic else bool(delta_db >= min_delta_db),
        }
        cue_reports.append(item)
        if item["enforced"] and not item["pass"]:
            failed.append(item)

    return {
        "status": "FAIL_INAUDIBLE_SFX" if failed else "PASS",
        "min_delta_db": min_delta_db,
        "checked_cues": sum(1 for c in cue_reports if c["enforced"]),
        "failed_cues": failed,
        "cues": cue_reports,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Auto-mix licensed music + SFX + dynamic ducking for any video.")
    ap.add_argument("--video", default="", help="Input MP4 video (optional if --audio-only-dur is provided)")
    ap.add_argument("--audio-only-dur", type=float, default=0.0, help="Audio-only proof/master duration in seconds (CPU only, 0 VRAM)")
    ap.add_argument("--vo", default="", help="Optional separate VO stem (otherwise uses video audio if present)")
    ap.add_argument("--silent-source", action="store_true", help="Treat video as visuals-only (no dialogue/VO)")
    ap.add_argument("--mood", default="chill", help="Music mood (chill|cafe|gaming|ambient|energy|urban|cinematic|afro|phonk|arabic)")
    ap.add_argument("--music", default="", help="Optional override music title or path")
    ap.add_argument("--music-start", type=float, default=None, help="Explicit music start cue in seconds (overrides beat-peak offset)")
    ap.add_argument("--music-bed-db", type=float, default=0.0, help="Optional extra music bed gain offset in dB (e.g. +2.0 for louder music under VO)")
    ap.add_argument("--music-mode", default="free", choices=["free", "trending", "curated"], help="v6.0: free (Autonomous BEAT DJ default), trending, or curated")
    ap.add_argument("--trending-dir", type=Path, default=TRENDING_DIR, help="Folder of trending tracks + trending_sources.json")
    ap.add_argument("--beat-plan", default="", help="Audio-first beat_plan.json from beat_director.py (locks song_window.wav 1:1 with video frame 0)")
    ap.add_argument("--sfx-plan", default="", help="Optional sfx_plan.json from reverse_engine.audio_mapper (cues + lowpass/silence_drop windows)")
    ap.add_argument("--agency-mix", action="store_true", help="Agency OS Cinema Mix: honor exact dB cues, permit 0 SFX / Bare Beat, disable FAIL_INAUDIBLE_SFX, strictly ban sfx_pro_transitions/")
    ap.add_argument("--cc0-only", action="store_true", help="Only choose CC0 music (no CC BY attribution needed)")
    ap.add_argument("--ig-native-only", action="store_true", help="Output VO + SFX only without music bed for in-app IG/TikTok audio")
    ap.add_argument("--native-audio-sync", action="store_true", help="Native-Audio Sync mode: zero music bed in MP4 (VO/Foley only or silent) + export BPM/in-app sync card")
    ap.add_argument("--silent-video", action="store_true", help="Explicitly export silent video (0 Music, 0 Voice, 0 SFX; -an on MP4)")
    ap.add_argument("--bpm", type=float, default=None, help="Optional reference BPM for Native-Audio Sync posting card")
    ap.add_argument("--export-sfx-only", action="store_true", help="v4.0 optional: ALSO export *_PLATFORM_READY_SFX_ONLY.mp4 + *_POSTING_SYNC_CARD.txt")
    ap.add_argument("--denoise-voice", action="store_true", help="Run OSS noisereduce speech denoise pre-pass before mixing")
    ap.add_argument("--output", required=True, help="Output MP4 (or MP3/WAV in --audio-only-dur mode)")
    args = ap.parse_args()
    resource_governor.govern_runtime()

    if args.music and is_primitive_banned(args.music):
        raise ValueError(f"Music '{args.music}' is blocked by PRIMITIVE_AUDIO_BAN (CONSTRAINTS.md Rule 7).")

    audio_only_dur = float(args.audio_only_dur or 0.0)
    if not args.video and audio_only_dur <= 0.0:
        raise ValueError("Provide --video or --audio-only-dur > 0.")

    vid_in = Path(args.video) if args.video else None
    out_mp4 = Path(args.output)
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    out_wav = out_mp4.with_suffix(".wav") if out_mp4.suffix.lower() != ".wav" else out_mp4.with_name(f"{out_mp4.stem}_master.wav")
    dur_s = audio_only_dur if audio_only_dur > 0.0 else probe_video_duration(vid_in)
    sfx_plan = json.loads(Path(args.sfx_plan).read_text(encoding="utf-8-sig")) if args.sfx_plan else None
    beat_plan = json.loads(Path(args.beat_plan).read_text(encoding="utf-8")) if args.beat_plan else None
    if sfx_plan and sfx_plan.get("cues"):
        cuts = [round(float(q["target_s"]), 3) for q in sfx_plan["cues"]]
    elif beat_plan and beat_plan.get("master_shot_cuts"):
        # Align transition SFX 1 frame (+0.033s) after exact music-locked cut instants per HyperFrames sound.md
        cuts = [round(c["hit_s"] + 0.033, 3) for c in beat_plan["master_shot_cuts"] if c["hit_s"] > 0.25]
    elif vid_in is not None:
        cuts = detect_visual_cuts(vid_in)
    else:
        cuts = []

    with tempfile.TemporaryDirectory() as td:
        work = Path(td)
        vo_wav = work / "vo.wav"
        sfx_wav = work / "sfx.wav"
        mus_wav = work / "music.wav"
        bed_ducked_wav = work / "bed_ducked.wav"
        mix_pre = work / "mix_pre.wav"

        # Determine if speech/VO layer exists (unless --silent-video is set)
        has_vo = False
        if not args.silent_source and not args.silent_video:
            vo_src_wav = work / "vo_r.wav"
            if args.vo:
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(args.vo),
                    "-af", f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad=whole_dur={dur_s:.6f},atrim=0:{dur_s:.6f},highpass=f=85",
                    "-c:a", "pcm_s16le", str(vo_src_wav)
                ])
                has_vo = True
            elif vid_in is not None and has_audio_stream(vid_in):
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vid_in), "-vn",
                    "-af", f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad=whole_dur={dur_s:.6f},atrim=0:{dur_s:.6f},highpass=f=85",
                    "-c:a", "pcm_s16le", str(vo_src_wav)
                ])
                has_vo = True
            if has_vo:
                if args.denoise_voice:
                    from audio_clean import clean_audio
                    cleaned_wav = work / "vo_clean.wav"
                    clean_audio(vo_src_wav, cleaned_wav)
                    two_pass_loudnorm(cleaned_wav, vo_wav, target_i=-15.5, target_tp=-2.5)
                else:
                    two_pass_loudnorm(vo_src_wav, vo_wav, target_i=-15.5, target_tp=-2.5)

        if args.silent_video:
            run(["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-t", f"{dur_s:.6f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(sfx_wav)])
            sfx_used = []
        else:
            sfx_used = build_sfx_track(cuts, dur_s, sfx_wav, sfx_plan=sfx_plan, agency_mix=bool(args.agency_mix))
        pauses = detect_vo_silences(vo_wav, dur_s) if has_vo else []

        no_music_bed = bool(args.ig_native_only or args.native_audio_sync or args.silent_video)
        intentional_silent = bool(args.silent_video)
        foley_only_sparse = False
        mus_raw_wav = None
        music_meta = None
        ref_sync_meta = None
        if args.native_audio_sync and (beat_plan or args.music or args.bpm):
            bp_tr = (beat_plan or {}).get("_trending_meta") or {}
            ref_sync_meta = {
                "title": bp_tr.get("title") or (Path(args.music).stem if args.music else "In-App Trending Track"),
                "artist": bp_tr.get("artist", "Platform Trending Audio"),
                "url": bp_tr.get("url", ""),
                "bpm": args.bpm or (beat_plan or {}).get("tempo_bpm"),
                "viral_window": (beat_plan or {}).get("viral_window") or {"window_start_s": 0.0, "window_end_s": round(dur_s, 3)},
            }

        if not no_music_bed:
            mus_raw_wav = work / "music_unshaped.wav"
            # v6.0 Autonomous free BEAT DJ mode without explicit --beat-plan
            if args.music_mode == "free" and not beat_plan and not args.music:
                import music_conductor as _mc
                cond = _mc.conduct_track(
                    out_dir=work / "conducted_beat",
                    duration_s=dur_s,
                    preferred_vibe=args.mood if args.mood != "chill" else None,
                )
                beat_plan = json.loads(Path(cond["beat_plan_path"]).read_text(encoding="utf-8-sig"))
                beat_plan["source"] = cond["track"]["abs_path"]
                beat_plan["_trending_meta"] = {
                    "title": cond["track"]["title"],
                    "artist": cond["track"].get("source_pool", "BEAT Crate"),
                    "url": cond["track"].get("url", ""),
                }
            # v4.0 trending mode without explicit --beat-plan: auto-pick trending track & slice strongest drop window
            elif args.music_mode == "trending" and not beat_plan:
                tr_dir = args.trending_dir
                ts_json = tr_dir / "trending_sources.json"
                tr_list = json.loads(ts_json.read_text(encoding="utf-8-sig")) if ts_json.exists() else []
                chosen_tr = None
                if args.music:
                    for item in tr_list:
                        if args.music.lower() in item.get("file", "").lower() or args.music.lower() in item.get("title", "").lower():
                            chosen_tr = item
                            break
                if chosen_tr is None and tr_list:
                    chosen_tr = tr_list[0]
                src_mp3 = (tr_dir / chosen_tr["file"]) if chosen_tr else Path(args.music)
                if not src_mp3.exists():
                    cands_tr = sorted(tr_dir.glob("*.mp3")) + sorted(tr_dir.glob("*.wav"))
                    if not cands_tr:
                        raise FileNotFoundError(f"No trending audio tracks found in {tr_dir}")
                    src_mp3 = cands_tr[0]
                import sys as _sys
                _sys.path.insert(0, str(TEMPLATES_DIR))
                import beat_director as _bd
                bd_out = work / "trending_bd"
                bd_out.mkdir(parents=True, exist_ok=True)
                full_t_wav = work / "trending_full.wav"
                _bd.ensure_wav(src_mp3, full_t_wav, sr=44100)
                win = _bd.pick_viral_window(full_t_wav, dur_s)
                win_wav = bd_out / "song_window.wav"
                _bd.slice_wav(full_t_wav, win["window_start_s"], dur_s, win_wav)
                beat_plan = _bd.analyze_song_window(win_wav, fps=30, stems_dir=bd_out / "stems", use_demucs=True, beat_model="small0")
                beat_plan["source"] = str(src_mp3)
                beat_plan["viral_window"] = win
                beat_plan["song_window_wav"] = str(win_wav)
                beat_plan["_trending_meta"] = chosen_tr or {"title": src_mp3.stem, "artist": "Trending Audio", "url": ""}

            if beat_plan and beat_plan.get("song_window_wav") and Path(beat_plan["song_window_wav"]).exists():
                win_wav = Path(beat_plan["song_window_wav"])
                stems = beat_plan.get("stems") or {}
                # v4.0 Smart Vocal-Stem Ducking: keep drums+bass driving while ducking only music vocals under VO!
                if has_vo and all(k in stems and Path(stems[k]).exists() for k in ("drums", "bass", "other", "vocals")):
                    swell_v = build_pause_swell_expr(pauses, dur_s, speech_gain=0.14, pause_gain=0.45, ramp=0.07)
                    run([
                        "ffmpeg", "-y", "-hide_banner",
                        "-i", stems["drums"], "-i", stems["bass"], "-i", stems["other"], "-i", stems["vocals"],
                        "-filter_complex", (
                            f"[3:a]volume='{swell_v}':eval=frame[vox_d];"
                            "[0:a][1:a][2:a][vox_d]amix=inputs=4:duration=first:normalize=0,"
                            f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad=whole_dur={dur_s:.6f},atrim=0:{dur_s:.6f}[stem_mix]"
                        ),
                        "-map", "[stem_mix]", "-c:a", "pcm_s16le", str(mus_raw_wav),
                    ])
                else:
                    run([
                        "ffmpeg", "-y", "-hide_banner", "-i", str(win_wav),
                        "-af", f"aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad=whole_dur={dur_s:.6f},atrim=0:{dur_s:.6f}",
                        "-c:a", "pcm_s16le", str(mus_raw_wav),
                    ])
                tr_meta = beat_plan.get("_trending_meta") or {}
                if not tr_meta and (ROOT / "03_Production" / "audio" / "trending" / "trending_sources.json").exists():
                    src_name = Path(str(beat_plan.get("source", ""))).name
                    for it in json.loads((ROOT / "03_Production" / "audio" / "trending" / "trending_sources.json").read_text(encoding="utf-8-sig")):
                        if it.get("file") == src_name:
                            tr_meta = it
                            break
                music_meta = {
                    "title": tr_meta.get("title") or Path(beat_plan.get("source", str(win_wav))).name,
                    "artist": tr_meta.get("artist", "Unknown"),
                    "url": tr_meta.get("url", ""),
                    "rel_path": beat_plan.get("source", str(win_wav)),
                    "bpm": beat_plan.get("tempo_bpm"),
                    "personality": beat_plan.get("classification", {}).get("personality_id"),
                    "viral_window": beat_plan.get("viral_window"),
                    "license": "Trending Social Audio (Credit Artist)" if tr_meta else "User/Reference/Beat-First Track",
                    "attribution_required": bool(tr_meta),
                    "attribution_text": f"{tr_meta.get('title')} — {tr_meta.get('artist')} ({tr_meta.get('url')})" if tr_meta else "",
                }
            else:
                music_meta = pick_music(args.mood, dur_s, cc0_only=args.cc0_only, override_music=args.music)
                src_music = Path(music_meta["abs_path"]) if "abs_path" in music_meta else (LIB_DIR / music_meta["rel_path"])
                align_and_extend_music(src_music, mus_raw_wav, dur_s, cuts[0] if cuts else None, work, forced_start_s=args.music_start)
            apply_music_shaping(
                mus_raw_wav,
                mus_wav,
                sfx_plan.get("lowpass_windows") if sfx_plan else None,
                sfx_plan.get("silence_windows") if sfx_plan else None,
            )

            fade_bed_st = max(0.0, dur_s - 0.72)
            fade_end_st = max(0.0, dur_s - 0.15)
            # v7.0 Gain-Staging: Pre-level hot music masters (-7 LUFS Phonk/House) to ~-16.5 LUFS BEFORE mixing SFX!
            mus_eb = measure_ebur128(mus_wav)
            mus_pre_db = float(np.clip(-16.5 - float(mus_eb.get("integrated_lufs", -15.0) or -15.0), -14.0, 5.0))
            if args.agency_mix:
                hero_cues = [q for q in sfx_used if "hero" in str(q.get("role", "")).lower() or float(q.get("gain_db", -20.0)) >= -13.0]
                trans_duck = build_transition_duck_expr(hero_cues, base_vol=1.0, duck_vol=0.75, ramp=0.04)
                sfx_master_vol = "1.0"
            else:
                trans_duck = build_transition_duck_expr(sfx_used, base_vol=0.92, duck_vol=0.55, ramp=0.04)
                sfx_master_vol = "1.35" if has_vo else "1.45"
            if has_vo:
                if args.agency_mix:
                    # Single-stage musical ducking (prevents Double-Ducking burial of music under VO!)
                    # Keeps music clearly audible at ~-6..-9 dB under speech & swells cleanly in pauses.
                    swell = build_pause_swell_expr(pauses, dur_s, speech_gain=0.72, pause_gain=0.96, ramp=0.085)
                    mus_vo_pre_db = mus_pre_db + float(args.music_bed_db or 0.0)
                    fc = (
                        "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asplit=2[vo_m][vo_sc];"
                        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={mus_vo_pre_db:+.2f}dB,"
                        "highpass=f=38,equalizer=f=2100:t=q:w=1.2:g=-1.8,"
                        f"volume='{swell}':eval=frame,volume='{trans_duck}':eval=frame,"
                        f"afade=t=in:st=0:d=0.14,afade=t=out:st={fade_bed_st:.3f}:d=0.68:curve=qsin[bed_pre];"
                        "[bed_pre][vo_sc]sidechaincompress=threshold=0.065:ratio=1.9:attack=22:release=180:knee=6:makeup=1,asplit=2[bed_out][bed_m];"
                        f"[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={sfx_master_vol}[sfx_m];"
                        "[vo_m][bed_m][sfx_m]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
                        f"afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.89125:level=false[mix_out]"
                    )
                else:
                    swell = build_pause_swell_expr(pauses, dur_s, speech_gain=0.62, pause_gain=0.90, ramp=0.075)
                    mus_vo_pre_db = mus_pre_db + float(args.music_bed_db or 0.0)
                    fc = (
                        "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asplit=2[vo_m][vo_sc];"
                        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={mus_vo_pre_db:+.2f}dB,"
                        "highpass=f=38,equalizer=f=2100:t=q:w=1.2:g=-2.2,"
                        f"volume='{swell}':eval=frame,volume='{trans_duck}':eval=frame,"
                        f"afade=t=in:st=0:d=0.14,afade=t=out:st={fade_bed_st:.3f}:d=0.68:curve=qsin[bed_pre];"
                        "[bed_pre][vo_sc]sidechaincompress=threshold=0.045:ratio=2.4:attack=18:release=160:knee=5:makeup=1[bed_vo];"
                        "[2:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=1.35,asplit=2[sfx_m][sfx_sc];"
                        "[bed_vo][sfx_sc]sidechaincompress=threshold=0.015:ratio=4.0:attack=4:release=180:knee=4:makeup=1,asplit=2[bed_out][bed_m];"
                        "[vo_m][bed_m][sfx_m]amix=inputs=3:duration=first:dropout_transition=0:normalize=0,"
                        f"afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.89125:level=false[mix_out]"
                    )
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vo_wav), "-i", str(mus_wav), "-i", str(sfx_wav),
                    "-filter_complex", fc,
                    "-map", "[mix_out]", "-c:a", "pcm_s16le", str(mix_pre),
                    "-map", "[bed_out]", "-c:a", "pcm_s16le", str(bed_ducked_wav),
                ])
            else:
                if args.agency_mix:
                    fc = (
                        f"[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={mus_pre_db:+.2f}dB,"
                        f"highpass=f=32,volume='{trans_duck}':eval=frame,"
                        f"afade=t=in:st=0:d=0.12,afade=t=out:st={fade_bed_st:.3f}:d=0.68:curve=qsin[bed_m];"
                        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={sfx_master_vol}[sfx_m];"
                        "[bed_m][sfx_m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                        f"afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.89125:level=false[mix_out]"
                    )
                else:
                    # Instrumental / visuals-only video: pre-leveled -16.5 LUFS music + micro-ducking + punchy -2..-4dB relative SFX!
                    fc = (
                        f"[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume={mus_pre_db:+.2f}dB,"
                        f"highpass=f=32,volume='{trans_duck}':eval=frame,"
                        f"afade=t=in:st=0:d=0.12,afade=t=out:st={fade_bed_st:.3f}:d=0.68:curve=qsin[bed_pre];"
                        "[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,volume=1.45,asplit=2[sfx_m][sfx_sc];"
                        "[bed_pre][sfx_sc]sidechaincompress=threshold=0.015:ratio=4.0:attack=4:release=180:knee=4:makeup=1[bed_m];"
                        "[bed_m][sfx_m]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
                        f"afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.89125:level=false[mix_out]"
                    )
                run(["ffmpeg", "-y", "-hide_banner", "-i", str(mus_wav), "-i", str(sfx_wav), "-filter_complex", fc, "-map", "[mix_out]", "-c:a", "pcm_s16le", str(mix_pre)])
        elif intentional_silent or (args.native_audio_sync and not has_vo and not sfx_used):
            intentional_silent = True
            run(["ffmpeg", "-y", "-hide_banner", "-f", "lavfi", "-t", f"{dur_s:.6f}", "-i", "anullsrc=r=48000:cl=stereo", "-c:a", "pcm_s16le", str(mix_pre)])
        else:
            if not has_vo and not sfx_used:
                raise RuntimeError("--ig-native-only requires VO or SFX (or pass --native-audio-sync / --silent-video).")
            fade_end_st = max(0.0, dur_s - 0.15)
            if has_vo and sfx_used:
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vo_wav), "-i", str(sfx_wav),
                    "-filter_complex", f"[0:a][1:a]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.89125:level=false[ig_out]",
                    "-map", "[ig_out]", "-c:a", "pcm_s16le", str(mix_pre)
                ])
            elif has_vo:
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vo_wav),
                    "-af", f"afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.89125:level=false",
                    "-c:a", "pcm_s16le", str(mix_pre)
                ])
            else:
                foley_only_sparse = True
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(sfx_wav),
                    "-af", f"afade=t=out:st={fade_end_st:.3f}:d=0.15,alimiter=limit=0.7943:level=false",
                    "-c:a", "pcm_s16le", str(mix_pre)
                ])

        if intentional_silent or foley_only_sparse:
            shutil.copy2(mix_pre, out_wav)
        else:
            two_pass_loudnorm(mix_pre, out_wav, target_i=-15.0 if args.agency_mix else -14.8, target_tp=-2.6)

        def _write_final_container(src_wav: Path) -> None:
            if vid_in is None:
                if out_mp4.suffix.lower() == ".mp3":
                    run(["ffmpeg", "-y", "-hide_banner", "-i", str(src_wav), "-c:a", "libmp3lame", "-b:a", "320k", "-ar", "48000", str(out_mp4)])
                else:
                    shutil.copy2(src_wav, out_mp4)
            elif intentional_silent:
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vid_in),
                    "-map", "0:v:0", "-an", "-c:v", "copy", "-movflags", "+faststart", str(out_mp4)
                ])
            else:
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vid_in), "-i", str(src_wav),
                    "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
                    "-shortest", "-movflags", "+faststart", str(out_mp4)
                ])

        _write_final_container(out_wav)

        # Closed-loop exact LUFS [-15.5, -14.2] & True Peak <= -1.5 dBTP (skipped for intentional silent / sparse foley-only)
        if intentional_silent:
            ebur = {"integrated_lufs": None, "true_peak_dbtp": None, "intentional_silent": True}
        elif foley_only_sparse:
            ebur = measure_ebur128(out_mp4)
            if float(ebur.get("true_peak_dbtp", -99.0)) > -1.5:
                trimmed_wav = work / "out_trimmed.wav"
                run(["ffmpeg", "-y", "-hide_banner", "-i", str(out_wav), "-af", "alimiter=limit=0.7943:level=false", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(trimmed_wav)])
                shutil.move(str(trimmed_wav), str(out_wav))
                _write_final_container(out_wav)
                ebur = measure_ebur128(out_mp4)
        else:
            ebur = measure_ebur128(out_mp4)
            for _tp_pass in range(2):
                cur_lufs = float(ebur.get("integrated_lufs", -99.0))
                cur_tp = float(ebur.get("true_peak_dbtp", 0.0))
                if (-15.4 <= cur_lufs <= -14.25) and (cur_tp <= -1.55):
                    break
                trimmed_wav = work / "out_trimmed.wav"
                if cur_lufs < -15.4 and cur_tp < -1.75:
                    # Pure linear gain lift using verified True Peak headroom!
                    lift_db = float(np.clip(min((-1.70 - cur_tp), (-14.85 - cur_lufs)), 0.15, 3.0))
                    run(["ffmpeg", "-y", "-hide_banner", "-i", str(out_wav), "-af", f"volume={lift_db:+.2f}dB", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(trimmed_wav)])
                elif cur_lufs > -14.25 and cur_tp <= -1.55:
                    cut_db = float(np.clip(-14.9 - cur_lufs, -4.0, -0.1))
                    run(["ffmpeg", "-y", "-hide_banner", "-i", str(out_wav), "-af", f"volume={cut_db:+.2f}dB", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(trimmed_wav)])
                else:
                    tp_headroom = -2.6 if _tp_pass == 0 else min(-3.0, -2.5 - max(0.0, cur_tp + 1.75))
                    run(["ffmpeg", "-y", "-hide_banner", "-i", str(out_wav), "-af", f"loudnorm=I=-14.9:TP={tp_headroom:.2f}:LRA=6:linear=false", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(trimmed_wav)])
                shutil.move(str(trimmed_wav), str(out_wav))
                _write_final_container(out_wav)
                ebur = measure_ebur128(out_mp4)

        # Mandatory Acoustic SFX Audibility Gate inside workdir (bypassed in --agency-mix telemetry-only mode or silent/no-music sync)
        sfx_audit = measure_sfx_audibility_gate(
            out_mp4,
            None if no_music_bed else mus_raw_wav,
            sfx_used,
            dur_s,
            work,
            min_delta_db=1.5,
            has_vo=has_vo,
        )
        if args.native_audio_sync and not args.agency_mix:
            sfx_audit["status"] = "PASS_NATIVE_SYNC"
        if args.agency_mix:
            sfx_audit["agency_mix"] = True
            sfx_audit["status"] = "PASS_AGENCY_MIX"
            sfx_audit["failed_cues"] = []

        # Write sync card in --native-audio-sync OR --export-sfx-only
        sync_card_path = None
        if args.native_audio_sync:
            sync_card_path = out_mp4.with_name(f"{out_mp4.stem}_POSTING_SYNC_CARD.txt")
            rm = ref_sync_meta or {}
            vw = rm.get("viral_window") or {}
            sync_lines = [
                "=== PLATFORM NATIVE-AUDIO SYNC CARD (0% COPYRIGHT BED) ===",
                f"Exported Video: {out_mp4.name}",
                f"Intentional Silent: {intentional_silent}",
                f"Reference Trending Track: {rm.get('title', 'Select In-App Trending Song')}",
                f"Artist: {rm.get('artist', 'N/A')}",
                f"Source URL: {rm.get('url', 'N/A')}",
                f"Target BPM: {rm.get('bpm', args.bpm or 'N/A')}",
                f"Slice Window: {vw.get('window_start_s', 0.0)}s -> {vw.get('window_end_s', round(dur_s, 3))}s",
                f"Beat-Locked Cut Timestamps (s): {cuts}",
            ]
            sync_card_path.write_text("\n".join(sync_lines) + "\n", encoding="utf-8")

        # Optional --export-sfx-only (disabled by default): write muted-music SFX/VO version + posting sync card
        sfx_only_mp4 = None
        if args.export_sfx_only and not no_music_bed:
            sfx_only_mp4 = out_mp4.with_name(f"{out_mp4.stem}_PLATFORM_READY_SFX_ONLY.mp4")
            sfx_only_pre = work / "sfx_only_pre.wav"
            sfx_only_wav = work / "sfx_only.wav"
            if has_vo:
                run([
                    "ffmpeg", "-y", "-hide_banner", "-i", str(vo_wav), "-i", str(sfx_wav),
                    "-filter_complex", "[0:a][1:a]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.822:level=false[so]",
                    "-map", "[so]", "-c:a", "pcm_s16le", str(sfx_only_pre),
                ])
            else:
                run(["ffmpeg", "-y", "-hide_banner", "-i", str(sfx_wav), "-c:a", "pcm_s16le", str(sfx_only_pre)])
            two_pass_loudnorm(sfx_only_pre, sfx_only_wav, target_i=-15.0, target_tp=-1.8)
            run([
                "ffmpeg", "-y", "-hide_banner", "-i", str(vid_in), "-i", str(sfx_only_wav),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart", str(sfx_only_mp4),
            ])
            sync_card = out_mp4.with_name(f"{out_mp4.stem}_POSTING_SYNC_CARD.txt")
            vw = (music_meta or {}).get("viral_window") or {}
            sync_lines = [
                "=== PLATFORM POSTING & IN-APP AUDIO SYNC CARD ===",
                f"Video (SFX Only, No Music Bed): {sfx_only_mp4.name}",
                f"Reference Trending Track: {(music_meta or {}).get('title', 'N/A')}",
                f"Artist: {(music_meta or {}).get('artist', 'N/A')}",
                f"Source URL: {(music_meta or {}).get('url', 'N/A')}",
                f"Detected BPM: {(music_meta or {}).get('bpm', 'N/A')}",
                f"Slice Start in Original Song: {vw.get('window_start_s', 0.0)}s -> {vw.get('window_end_s', dur_s)}s",
                f"Cut Timestamps (s): {cuts}",
            ]
            sync_card.write_text("\n".join(sync_lines) + "\n", encoding="utf-8")

    # Mandatory Audio QA gate on final rendered MP4 (strict [-15.5, -14.2] LUFS & <= -1.5 dBTP when bed/VO exists)
    if intentional_silent:
        ebur = {"integrated_lufs": None, "true_peak_dbtp": None, "intentional_silent": True}
    elif foley_only_sparse:
        ebur = measure_ebur128(out_mp4)
        if ebur.get("true_peak_dbtp", 0.0) > -1.5:
            raise RuntimeError(f"Audio QA FAIL: clipping/true peak too hot ({ebur})")
    else:
        ebur = measure_ebur128(out_mp4)
        if not ebur or ebur.get("integrated_lufs", -99) < -15.5 or ebur.get("integrated_lufs", 0) > -14.2:
            raise RuntimeError(f"Audio QA FAIL: integrated LUFS out of target band [-15.5, -14.2] ({ebur})")
        if ebur.get("true_peak_dbtp", 0.0) > -1.5:
            raise RuntimeError(f"Audio QA FAIL: clipping/true peak too hot ({ebur})")

    # Write per-project audio_sources.json + credits.txt
    meta_dir = out_mp4.parent
    mode_name = (
        "silent_video" if args.silent_video else
        "native_audio_sync" if args.native_audio_sync else
        "agency_mix" if args.agency_mix else
        "ig_native_only" if args.ig_native_only else
        "trending" if args.music_mode == "trending" else "full_ducked_master"
    )
    proj_sources = {
        "output_video": str(out_mp4),
        "agency_mix": bool(args.agency_mix),
        "native_audio_sync": bool(args.native_audio_sync),
        "intentional_silent": bool(intentional_silent),
        "foley_only_sparse": bool(foley_only_sparse),
        "mode": mode_name,
        "duration_s": round(dur_s, 3),
        "detected_visual_cuts_s": cuts,
        "detected_vo_pauses_s": pauses,
        "qa_ebur128": ebur,
        "sfx_audibility_audit": sfx_audit,
        "music": music_meta,
        "reference_trending_audio": ref_sync_meta,
        "sfx_used": sfx_used,
    }
    (meta_dir / f"{out_mp4.stem}_audio_sources.json").write_text(json.dumps(proj_sources, indent=2, ensure_ascii=False), encoding="utf-8")

    if not args.agency_mix and not args.native_audio_sync and not intentional_silent and sfx_audit.get("status") == "FAIL_INAUDIBLE_SFX":
        print(json.dumps({"status": "FAIL_INAUDIBLE_SFX", "output_mp4": str(out_mp4), "sfx_audibility_audit": sfx_audit}, indent=2, ensure_ascii=False))
        return 2

    credits = ["Audio Credits (Mention & Licensing Record)", ""]
    if music_meta:
        credits.append(f"Music: {music_meta.get('attribution_text') or music_meta.get('title')} [{music_meta.get('license')}]")
        if music_meta.get("artist"):
            credits.append(f"Artist: {music_meta.get('artist')}")
        if music_meta.get("url"):
            credits.append(f"URL: {music_meta.get('url')}")
        if music_meta.get("attribution_required") or music_meta.get("artist"):
            credits.append(f"Copy-Paste Caption Credit: Music: {music_meta.get('title')} — {music_meta.get('artist', '')}")
    elif ref_sync_meta:
        credits.append(f"In-App Native Audio Sync Reference: {ref_sync_meta.get('title')} (BPM: {ref_sync_meta.get('bpm')}) [Not baked in MP4]")
    elif intentional_silent:
        credits.append("Silent Video Master (0 Music, 0 Voice, 0 SFX).")
    if sfx_used:
        credits.append('SFX: "SFX Kit" by Wyzowl (https://github.com/wyzowl/sfx-kit) [CC0-1.0]')
    credits_p = meta_dir / f"{out_mp4.stem}_credits.txt"
    credits_p.write_text("\n".join(credits) + "\n", encoding="utf-8")

    if music_meta and not no_music_bed:
        append_usage_history(music_meta.get("rel_path", ""), out_mp4, args.mood)

    print(json.dumps({
        "status": "QA_PASS",
        "output_mp4": str(out_mp4),
        "mode": mode_name,
        "credits_txt": str(credits_p),
        "sync_card_txt": str(sync_card_path) if sync_card_path else None,
        "sfx_only_mp4": str(sfx_only_mp4) if sfx_only_mp4 else None,
        "qa_ebur128": ebur,
        "sfx_audibility_audit": sfx_audit,
        "music": music_meta.get("title") if music_meta else None,
        "sfx_count": len(sfx_used),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
