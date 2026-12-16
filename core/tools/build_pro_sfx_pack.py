#!/usr/bin/env python3
"""v7.0 Studio SFX Pack Builder (`01_Assets/audio_library/sfx_pro_transitions/`).

Generates 15 punchy, clean 48kHz Stereo transition SFX (normalized to -1.0 dBFS peak)
derived cleanly from verified CC0 `wyzowl-sfx-kit` sources + precision DSP shaping so
every Whoosh, Swoosh, Sub Drop, Riser, Shutter Snap & Strobe Hit cuts through a modern mix.
"""

from __future__ import annotations

import json
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

import sys
_HERE = Path(__file__).absolute().parent
_TDIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
_RE_DIR = _TDIR / "reverse_engine"
if str(_RE_DIR) not in sys.path:
    sys.path.insert(0, str(_RE_DIR))
from paths import resolve_project_root  # noqa: E402

ROOT = resolve_project_root(__file__)
LIB_DIR = ROOT / "01_Assets" / "audio_library"
WYZ_DIR = LIB_DIR / "wyzowl-sfx-kit" / "sounds"
OUT_DIR = LIB_DIR / "sfx_pro_transitions"
SR = 48000


def _read_wav_48k_stereo(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        ch = wf.getnchannels()
        sr = wf.getframerate()
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    arr = raw.reshape(-1, ch)
    if ch == 1:
        arr = np.repeat(arr, 2, axis=1)
    elif ch > 2:
        arr = arr[:, :2]
    if sr != SR:
        new_n = max(1, int(round(len(arr) * (SR / float(sr)))))
        x_old = np.linspace(0.0, 1.0, len(arr))
        x_new = np.linspace(0.0, 1.0, new_n)
        arr = np.column_stack([np.interp(x_new, x_old, arr[:, 0]), np.interp(x_new, x_old, arr[:, 1])])
    return arr.astype(np.float32)


def _write_wav_48k_stereo(path: Path, arr: np.ndarray, peak_db: float = -1.0) -> float:
    path.parent.mkdir(parents=True, exist_ok=True)
    arr = np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)
    arr = np.tanh(arr * 1.15)
    pk = float(np.max(np.abs(arr))) if len(arr) else 1.0
    target_lin = 10.0 ** (peak_db / 20.0)
    if pk > 1e-6:
        arr = arr * (target_lin / pk)
    f_n = min(len(arr) // 4, int(0.006 * SR))
    if f_n > 4:
        arr[:f_n] *= np.linspace(0.0, 1.0, f_n, dtype=np.float32)[:, None]
        arr[-f_n:] *= np.linspace(1.0, 0.0, f_n, dtype=np.float32)[:, None]
    pcm = np.clip(arr * 32767.0, -32767, 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    return round(len(arr) / float(SR), 3)


def _hp(arr: np.ndarray, hz: float) -> np.ndarray:
    sos = butter(2, hz, btype="highpass", fs=SR, output="sos")
    return sosfilt(sos, arr, axis=0).astype(np.float32)


def _bp(arr: np.ndarray, lo: float, hi: float) -> np.ndarray:
    sos = butter(2, [lo, hi], btype="bandpass", fs=SR, output="sos")
    return sosfilt(sos, arr, axis=0).astype(np.float32)


def _fit_len(arr: np.ndarray, dur_s: float) -> np.ndarray:
    n = int(round(dur_s * SR))
    if len(arr) >= n:
        return arr[:n].copy()
    out = np.zeros((n, 2), dtype=np.float32)
    out[: len(arr)] = arr
    return out


def _synth_sub_dive(dur_s: float, f0: float, f1: float) -> np.ndarray:
    t = np.linspace(0.0, dur_s, int(round(dur_s * SR)), dtype=np.float32)
    freq = f0 * ((f1 / f0) ** (t / max(0.05, dur_s)))
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 4.5) * np.minimum(1.0, t / 0.008)
    s = np.sin(phase) * env
    return np.column_stack([s, s]).astype(np.float32)


def _synth_air_noise_sweep(dur_s: float, reverse: bool = False, bright: bool = False) -> np.ndarray:
    rng = np.random.default_rng(42 if not bright else 99)
    n = int(round(dur_s * SR))
    noise = rng.normal(0.0, 0.4, (n, 2)).astype(np.float32)
    noise[:, 1] = np.roll(noise[:, 1], 18)
    filtered = _bp(noise, 450.0 if not bright else 1100.0, 6500.0 if not bright else 11000.0)
    x = np.linspace(0.0, 1.0, n, dtype=np.float32)
    env = (np.maximum(0.0, x) ** 2.6) if reverse else (np.maximum(0.0, np.sin(np.pi * x)) ** 1.35)
    return (filtered * env[:, None]).astype(np.float32)


def build_pack() -> list[dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    w_fast = _read_wav_48k_stereo(WYZ_DIR / "whooshes" / "whoosh-fast-soft.wav")
    w_med = _read_wav_48k_stereo(WYZ_DIR / "whooshes" / "whoosh-medium-soft.wav")
    w_rev = _read_wav_48k_stereo(WYZ_DIR / "reverse-whooshes" / "reverse-whoosh-short-strong.wav")
    sw_soft = _read_wav_48k_stereo(WYZ_DIR / "swishes-and-zips" / "swish-soft.wav")
    zip_out = _read_wav_48k_stereo(WYZ_DIR / "swishes-and-zips" / "zip-out-soft.wav")
    b_drop = _read_wav_48k_stereo(WYZ_DIR / "booms-and-bass" / "boom-drop-soft.wav")
    b_hit = _read_wav_48k_stereo(WYZ_DIR / "booms-and-bass" / "boom-hit-soft.wav")
    imp_firm = _read_wav_48k_stereo(WYZ_DIR / "impacts" / "impact-heavy-firm.wav")
    imp_med = _read_wav_48k_stereo(WYZ_DIR / "impacts" / "impact-medium-soft.wav")
    riser = _read_wav_48k_stereo(WYZ_DIR / "risers-and-fallers" / "riser-1s-soft.wav")
    pop_m = _read_wav_48k_stereo(WYZ_DIR / "pops" / "pop-medium-in.wav")
    clk_m = _read_wav_48k_stereo(WYZ_DIR / "interface" / "click-tap-medium.wav")

    specs = [
        ("pro_fast_whip_whoosh_01.wav", "whoosh", 0.11, _hp(_fit_len(w_fast, 0.24) * 0.8 + _synth_air_noise_sweep(0.24) * 0.55, 95.0)),
        ("pro_fast_whip_whoosh_02.wav", "whoosh", 0.12, _hp(_fit_len(w_med, 0.28) * 0.85 + _synth_air_noise_sweep(0.28, bright=True) * 0.45, 90.0)),
        ("pro_fast_whip_whoosh_03.wav", "whoosh", 0.10, _hp(_fit_len(w_rev[-int(0.22 * SR):], 0.22) * 0.75 + _synth_air_noise_sweep(0.22) * 0.60, 100.0)),
        ("pro_metallic_swoosh_01.wav", "swish", 0.10, _hp(_fit_len(sw_soft, 0.24) * 0.85 + _bp(_synth_air_noise_sweep(0.24, bright=True), 1800.0, 9500.0) * 0.65, 110.0)),
        ("pro_metallic_swoosh_02.wav", "swish", 0.11, _hp(_fit_len(zip_out, 0.26) * 0.85 + _synth_air_noise_sweep(0.26, bright=True) * 0.50, 110.0)),
        ("pro_metallic_swoosh_03.wav", "swish", 0.09, _hp(_fit_len(sw_soft, 0.21) * 0.70 + _fit_len(clk_m, 0.21) * 0.45 + _synth_air_noise_sweep(0.21, bright=True) * 0.55, 120.0)),
        ("pro_deep_sub_drop_01.wav", "boom", 0.02, _fit_len(b_drop, 0.52) * 0.65 + _synth_sub_dive(0.52, 92.0, 32.0) * 0.90 + _fit_len(imp_firm, 0.52) * 0.35),
        ("pro_deep_sub_drop_02.wav", "boom", 0.02, _fit_len(b_hit, 0.46) * 0.70 + _synth_sub_dive(0.46, 85.0, 36.0) * 0.85),
        ("pro_bass_thump_impact_01.wav", "boom", 0.02, _fit_len(imp_firm, 0.28) * 0.85 + _synth_sub_dive(0.28, 105.0, 42.0) * 0.75 + _fit_len(clk_m, 0.28) * 0.35),
        ("pro_bass_thump_impact_02.wav", "boom", 0.02, _fit_len(imp_med, 0.25) * 0.80 + _synth_sub_dive(0.25, 110.0, 46.0) * 0.70 + _fit_len(pop_m, 0.25) * 0.40),
        ("pro_tight_riser_01.wav", "riser", 0.48, _hp(_fit_len(riser[-int(0.50 * SR):], 0.50) * 0.80 + _synth_air_noise_sweep(0.50, reverse=True, bright=True) * 0.65, 110.0)),
        ("pro_tight_riser_02.wav", "riser", 0.58, _hp(_fit_len(w_rev, 0.60) * 0.75 + _synth_air_noise_sweep(0.60, reverse=True) * 0.75, 100.0)),
        ("pro_camera_shutter_snap_01.wav", "pop", 0.015, _hp(_fit_len(clk_m, 0.18) * 0.85 + _fit_len(pop_m, 0.18) * 0.55 + _synth_air_noise_sweep(0.18, bright=True) * 0.35, 140.0)),
        ("pro_camera_shutter_snap_02.wav", "pop", 0.015, _hp(_fit_len(pop_m, 0.16) * 0.80 + _bp(_fit_len(imp_med, 0.16), 900.0, 7500.0) * 0.65, 120.0)),
        ("pro_strobe_flash_hit_01.wav", "glitch", 0.02, _fit_len(imp_firm, 0.22) * 0.60 + _bp(_synth_air_noise_sweep(0.22, bright=True), 2200.0, 12000.0) * 0.75 + _synth_sub_dive(0.22, 120.0, 48.0) * 0.55),
    ]

    manifest = []
    for fname, cat, sync_at, audio in specs:
        fp = OUT_DIR / fname
        dur = _write_wav_48k_stereo(fp, audio, peak_db=-1.0)
        manifest.append({
            "rel_path": f"sfx_pro_transitions/{fname}",
            "abs_path": str(fp).replace("\\", "/"),
            "category": cat,
            "duration_ms": int(round(dur * 1000.0)),
            "sync_at_s": sync_at,
            "license": "CC0-1.0 (Derived from Wyzowl SFX Kit)",
            "url": "https://github.com/wyzowl/sfx-kit",
        })
    (OUT_DIR / "sfx_pro_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return manifest


def main() -> int:
    res = build_pack()
    print(json.dumps({"ok": True, "count": len(res), "dir": str(OUT_DIR)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
