#!/usr/bin/env python3
"""Batch-populate a diverse, commercially verified audio library via fetch_licensed_audio.py."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_licensed_audio as fla  # noqa: E402

MUSIC_BATCHES = [
    # (query, genre_folder, limit, min_sec, max_sec)
    ("lofi chillhop beat", "01_Lofi_Cafe_Chill", 6, 15.0, 180.0),
    ("jazzhop piano coffee", "01_Lofi_Cafe_Chill", 5, 15.0, 180.0),
    ("synthwave cyber gaming", "02_Gaming_Synthwave_Racing", 6, 15.0, 180.0),
    ("electronic arcade beat", "02_Gaming_Synthwave_Racing", 5, 15.0, 180.0),
    ("minimal electronic ambient", "03_Modern_Minimal_AppleStyle", 6, 15.0, 180.0),
    ("acoustic chill guitar", "04_Acoustic_Indie_Lounge", 5, 15.0, 180.0),
    ("hip hop beat instrumental", "05_HipHop_Urban_Groove", 6, 15.0, 180.0),
    ("upbeat funk groove", "06_Upbeat_Promo_Funk", 5, 15.0, 180.0),
    ("cinematic ambient epic", "07_Cinematic_Reveals", 5, 15.0, 180.0),
]

SFX_BATCHES = [
    ("coffee espresso machine pour", "01_Cafe_Espresso_Foley", 6, 0.5, 18.0),
    ("arcade video game controller", "02_Gaming_Arcade_Controller", 6, 0.2, 12.0),
    ("mechanical keyboard switch", "03_Tech_UI_Keyboard", 6, 0.1, 8.0),
    ("smooth whoosh transition", "04_Transitions_Risers", 6, 0.2, 6.0),
    ("bass drop sub impact", "04_Transitions_Risers", 5, 0.2, 8.0),
]


def main() -> int:
    reg = fla.load_registry()
    total_music = 0
    total_sfx = 0

    for query, genre, limit, min_s, max_s in MUSIC_BATCHES:
        print(f"\n--- Fetching MUSIC [{genre}] query='{query}' ---")
        added = fla.fetch_openverse(
            reg, query=query, media_type="music", genre=genre,
            limit=limit, min_sec=min_s, max_sec=max_s, allow_cc_by=True
        )
        total_music += len(added)
        fla.save_registry(reg)

    for query, genre, limit, min_s, max_s in SFX_BATCHES:
        print(f"\n--- Fetching SFX [{genre}] query='{query}' ---")
        added = fla.fetch_openverse(
            reg, query=query, media_type="sfx", genre=genre,
            limit=limit, min_sec=min_s, max_sec=max_s, allow_cc_by=True
        )
        total_sfx += len(added)
        fla.save_registry(reg)

    print(
        f"\nDONE BATCH EXPANSION: +{total_music} music, +{total_sfx} sfx | "
        f"Registry totals: music={len(reg['music'])}, sfx={len(reg['sfx'])}, quarantined={len(reg['unverified_quarantine'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
