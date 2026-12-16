#!/usr/bin/env python3
"""Curate & Taste-Filter Audio Library (`01_Assets/audio_library/CURATED_MUSIC_TASTE.json`).

Audits all verified tracks in `audio_sources.json`:
- Flags weird/robotic/harsh/legacy/ambience-only tracks into `avoid_for_reels`
  (including explicitly disliked tracks such as `Drums Funk Groove 3.wav`).
- Classifies clean tracks by Vibe (`AFRO_HOUSE`, `DARK_PHONK`, `ARABIC_MODERN_BEAT`,
  `CINEMATIC_EPIC`, `LUXURY_MINIMAL`) + groove/punch score for modern Reels.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import librosa
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
LIB_DIR = ROOT / "01_Assets" / "audio_library"
SOURCES_JSON = LIB_DIR / "audio_sources.json"
OUT_TASTE_JSON = LIB_DIR / "CURATED_MUSIC_TASTE.json"

EXPLICIT_AVOID_PATTERNS = [
    "drums_funk_groove_3",
    "drums funk groove 3",
    "weird_minimal_techno",
    "noisy_minimal_techno",
    "wah_wah_wah_wah",
    "arcade_ambience",
    "arcade_aroma",
    "some_game_music",
    "electronic_loop_bop_it",
    "despair",
    "metalic_drone",
    "space_ambient_music_fragment",
    "labyrinth_of_spider",
    "i_am_a_robot",
    "ambient_echo_7",
    "electronic_loop_1",
    "pretty_pluck_sound",
]


def _classify_vibe(rel_l: str, title_l: str, bpm: float, bass_ratio: float) -> str:
    txt = f"{rel_l} {title_l}"
    if any(k in txt for k in ("cinematic", "epic", "dramatic", "rise", "atmosphere", "vivaldi", "somber")):
        return "CINEMATIC_EPIC"
    if any(k in txt for k in ("phonk", "carti", "modern_rap", "gritty_bass", "dark_synthwave", "cosmic_dark")):
        return "DARK_PHONK"
    if any(k in txt for k in ("afro", "house", "funk_groove-y", "124_bpm", "122_bpm", "119_bpm", "catchy_reverb", "deep_melodic", "techno_loop")):
        return "AFRO_HOUSE"
    if any(k in txt for k in ("east_coast", "drum_loop", "urban", "hip_hop", "synthwave_alt", "minimal_electronic", "gear_infinite")):
        return "ARABIC_MODERN_BEAT" if bass_ratio >= 0.25 else "AFRO_HOUSE"
    if any(k in txt for k in ("lofi", "chill", "cafe", "piano", "acoustic", "guitar", "rhodes", "ambient_beat", "70_bpm", "80_bpm")):
        return "LUXURY_MINIMAL"
    if bpm >= 112 and bass_ratio >= 0.22:
        return "AFRO_HOUSE"
    return "LUXURY_MINIMAL"


def curate_music_library(sources_path: Path = SOURCES_JSON, out_path: Path = OUT_TASTE_JSON) -> dict[str, Any]:
    reg = json.loads(sources_path.read_text(encoding="utf-8"))
    music_map = reg.get("music") or {}

    avoid: list[dict[str, Any]] = []
    curated: list[dict[str, Any]] = []
    by_vibe: dict[str, list[str]] = {
        "AFRO_HOUSE": [],
        "DARK_PHONK": [],
        "ARABIC_MODERN_BEAT": [],
        "CINEMATIC_EPIC": [],
        "LUXURY_MINIMAL": [],
    }

    for rel, meta in sorted(music_map.items()):
        if not isinstance(meta, dict):
            continue
        title = str(meta.get("title") or Path(rel).stem)
        rel_l = rel.lower()
        title_l = title.lower()
        abs_p = Path(meta.get("abs_path") or (LIB_DIR / rel))
        dur_s = float((meta.get("analysis") or {}).get("duration_s") or 0.0)

        reason_avoid = None
        if any(pat in rel_l or pat in title_l for pat in EXPLICIT_AVOID_PATTERNS):
            reason_avoid = "flagged_robotic_or_quirky_or_dated"
        elif dur_s > 0 and dur_s < 10.0:
            reason_avoid = f"too_short ({dur_s:.1f}s)"

        bpm = float((meta.get("analysis") or {}).get("bpm") or 0.0)
        bass_ratio = 0.25
        flatness = 0.05
        taste_score = 0.72

        if abs_p.exists() and not reason_avoid:
            try:
                y, sr = librosa.load(str(abs_p), sr=22050, mono=True, duration=18.0)
                if len(y) > sr * 2:
                    if bpm <= 0:
                        t_est, _ = librosa.beat.beat_track(y=y, sr=sr)
                        bpm = float(np.atleast_1d(t_est)[0])
                    S = np.abs(librosa.stft(y, n_fft=2048)) ** 2
                    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
                    tot_e = float(S.mean()) + 1e-12
                    bass_ratio = float(S[(freqs >= 25) & (freqs < 170)].mean()) / tot_e * 0.15
                    high_ratio = float(S[freqs >= 5500].mean()) / tot_e
                    flatness = float(librosa.feature.spectral_flatness(S=np.sqrt(S) + 1e-8).mean())
                    rms = librosa.feature.rms(y=y)[0]
                    dyn = float(np.percentile(rms, 90) - np.percentile(rms, 15))
                    # Harsh high-frequency noise / flat metallic textures get penalized
                    if flatness > 0.22 or high_ratio > 0.35:
                        reason_avoid = f"harsh_or_noisy_spectrum (flatness={flatness:.3f})"
                    taste_score = round(min(1.0, max(0.2, 0.55 + min(0.25, dyn * 2.5) + min(0.20, bass_ratio * 0.4) - flatness)), 3)
            except Exception:
                pass

        if reason_avoid:
            avoid.append({
                "rel_path": rel,
                "title": title,
                "reason": reason_avoid,
            })
            continue

        vibe = _classify_vibe(rel_l, title_l, bpm, bass_ratio)
        entry = {
            "rel_path": rel,
            "title": title,
            "vibe": vibe,
            "bpm": round(bpm, 1),
            "taste_score": taste_score,
            "license": meta.get("license", "CC0"),
            "attribution_required": bool(meta.get("attribution_required", False)),
        }
        curated.append(entry)
        by_vibe[vibe].append(rel)

    curated.sort(key=lambda x: -x["taste_score"])
    out = {
        "schema_version": "4.0",
        "total_scanned": len(music_map),
        "approved_count": len(curated),
        "avoid_count": len(avoid),
        "avoid_for_reels": [a["rel_path"] for a in avoid],
        "avoid_details": avoid,
        "vibes": by_vibe,
        "approved_tracks": curated,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="Build CURATED_MUSIC_TASTE.json filtering weird/dated tracks.")
    ap.add_argument("--sources", type=Path, default=SOURCES_JSON)
    ap.add_argument("--out", type=Path, default=OUT_TASTE_JSON)
    args = ap.parse_args()
    res = curate_music_library(args.sources, args.out)
    print(json.dumps({
        "output": str(args.out),
        "total_scanned": res["total_scanned"],
        "approved_count": res["approved_count"],
        "avoid_count": res["avoid_count"],
        "vibe_counts": {k: len(v) for k, v in res["vibes"].items()},
        "top_approved": res["approved_tracks"][:8],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
