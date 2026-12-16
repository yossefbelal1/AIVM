#!/usr/bin/env python3
"""Open-Source Speech Denoise & Broadcast Prep Pre-Pass (noisereduce + ffmpeg).

Uses installed OSS `noisereduce` inside isolated `.venv_rea` (spectral gating,
CPU-friendly, zero GPU VRAM) + ffmpeg high-pass & subtle clarity shaping to clean
cafe/AC/room noise from raw voice/dialogue before mixing.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
VENV_PY = ROOT / ".venv_rea" / "Scripts" / "python.exe"


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def clean_audio(
    input_media: Path,
    out_wav: Path,
    prop_decrease: float = 0.78,
    stationary: bool = True,
) -> dict:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    raw_wav = out_wav.with_suffix(".raw_extract.wav")
    den_wav = out_wav.with_suffix(".nr.wav")

    # 1. Extract mono/stereo 48kHz PCM WAV with high-pass (>85Hz) to kill AC/table rumble
    r1 = run([
        "ffmpeg", "-y", "-i", str(input_media),
        "-vn", "-af", "highpass=f=85,lowpass=f=14500",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(raw_wav),
    ])
    if r1.returncode != 0:
        raise RuntimeError(f"Audio extract failed: {r1.stderr[-400:]}")

    # 2. Run OSS noisereduce inside .venv_rea
    py = str(VENV_PY if VENV_PY.exists() else Path(sys.executable))
    nr_code = f"""
import soundfile as sf, noisereduce as nr, numpy as np
data, sr = sf.read({str(raw_wav)!r}, dtype="float32")
if data.ndim == 2:
    reduced = np.stack([
        nr.reduce_noise(y=data[:, ch], sr=sr, stationary={stationary!r}, prop_decrease={prop_decrease!r})
        for ch in range(data.shape[1])
    ], axis=1)
else:
    reduced = nr.reduce_noise(y=data, sr=sr, stationary={stationary!r}, prop_decrease={prop_decrease!r})
sf.write({str(den_wav)!r}, np.clip(reduced, -0.99, 0.99), sr, subtype="PCM_16")
"""
    r2 = run([py, "-c", nr_code])
    if r2.returncode != 0:
        raise RuntimeError(f"noisereduce failed: {r2.stderr[-400:]}")

    # 3. Gentle broadcast presence + loudnorm prep -> final clean wav
    r3 = run([
        "ffmpeg", "-y", "-i", str(den_wav),
        "-af", "equalizer=f=3200:width_type=o:width=1.5:g=2.0,acompressor=threshold=-20dB:ratio=2.5:attack=10:release=120",
        "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        str(out_wav),
    ])
    if r3.returncode != 0:
        raise RuntimeError(f"EQ/comp stage failed: {r3.stderr[-400:]}")

    raw_wav.unlink(missing_ok=True)
    den_wav.unlink(missing_ok=True)
    return {"ok": True, "output_wav": str(out_wav), "prop_decrease": prop_decrease}


def main() -> int:
    ap = argparse.ArgumentParser(description="Clean cafe/room noise from speech using OSS noisereduce.")
    ap.add_argument("--input", required=True, type=Path, help="Input video or audio file")
    ap.add_argument("--output", required=True, type=Path, help="Cleaned output WAV path")
    ap.add_argument("--strength", type=float, default=0.78, help="Noise reduction strength 0.0-1.0 (default 0.78)")
    args = ap.parse_args()
    res = clean_audio(args.input, args.output, prop_decrease=args.strength)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
