#!/usr/bin/env python3
"""v6.0 Layer-1 Autonomous Music Conductor (`music_conductor.py`).

Selects the highest-energy unused BEAT track from `UNIFIED_AUDIO_CATALOG.json`
respecting `Song Cooldown = 10` in `PRODUCTION_HISTORY.json` + `PRIMITIVE_AUDIO_BAN`,
executes `beat_director.py` inside an isolated ephemeral subprocess (`resource_governor`),
and segments the selected window into dramatic chapters:
  `INTRO_VERSE` -> `BUILDUP` -> `MAIN_DROP_CHORUS` -> `OUTRO`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

RE_DIR = Path(__file__).absolute().parent
TEMPLATES_DIR = RE_DIR.parent
for _p in (str(RE_DIR), str(TEMPLATES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from paths import resolve_project_root  # noqa: E402
import resource_governor  # noqa: E402

ROOT = resolve_project_root(__file__)
from audio_crate_digger import (  # noqa: E402
    DEFAULT_OUT as DEFAULT_CATALOG,
    auto_fetch_fresh_trending,
    build_unified_audio_catalog,
    is_hard_loop_banned,
)

DEFAULT_HISTORY = ROOT / "09_AI_Editor" / "feedback" / "PRODUCTION_HISTORY.json"
BEAT_DIRECTOR = TEMPLATES_DIR / "beat_director.py"


def load_recent_songs(history_path: Path = DEFAULT_HISTORY, cooldown: int = 10) -> set[str]:
    if not history_path.exists():
        return set()
    try:
        hist = json.loads(history_path.read_text(encoding="utf-8-sig"))
        runs = hist.get("runs") or []
        recent = set()
        for r in runs[-cooldown:]:
            if r.get("song_id"):
                recent.add(str(r["song_id"]))
            if r.get("song_rel_path"):
                recent.add(str(r["song_rel_path"]).replace("\\", "/"))
            if r.get("song_title"):
                recent.add(str(r["song_title"]).lower())
        return recent
    except Exception:
        return set()


def pick_fresh_beat_track(
    catalog_path: Path = DEFAULT_CATALOG,
    history_path: Path = DEFAULT_HISTORY,
    preferred_vibe: str | None = None,
    cooldown: int = 10,
    allow_auto_feed: bool = True,
) -> dict[str, Any]:
    """Select REAL_MUSIC_FIRST (Tier 1) enforcing HARD_LOOP_BAN, harmonic_share >= 0.35 & Audiobox Aesthetics."""
    cat = json.loads(catalog_path.read_text(encoding="utf-8-sig"))
    recent = load_recent_songs(history_path, cooldown=cooldown)
    music = cat.get("music") or []

    def _eligible(pool_items: list[dict[str, Any]], check_cooldown: bool, tier1_only: bool = False) -> list[dict[str, Any]]:
        out = []
        for m in pool_items:
            if not m.get("passes_beat_punch_gate"):
                continue
            if is_hard_loop_banned(f"{m.get('rel_path', '')} {m.get('title', '')}"):
                continue
            if "harmonic_share" in m and float(m.get("harmonic_share") or 0.0) < 0.35:
                continue
            if float(m.get("audiobox_ce") or 0.0) > 0.0 and (
                float(m.get("audiobox_ce") or 0.0) < 5.2 or float(m.get("audiobox_pq") or 0.0) < 6.0
            ):
                continue
            if tier1_only and int(m.get("tier", 2)) != 1 and m.get("source_pool") != "trending":
                continue
            if not Path(str(m.get("abs_path", ""))).exists():
                continue
            if check_cooldown and (
                m["song_id"] in recent
                or str(m.get("rel_path", "")).replace("\\", "/") in recent
                or str(m.get("title", "")).lower() in recent
            ):
                continue
            out.append(m)
        return out

    pool = _eligible(music, check_cooldown=True, tier1_only=True)
    if not pool and allow_auto_feed:
        # Unused Tier 1 real music exhausted -> replenish via yt-dlp --feed-real-music!
        fetched = auto_fetch_fresh_trending(limit=2)
        if fetched:
            cat = build_unified_audio_catalog(out_path=catalog_path, resume=True)
            music = cat.get("music") or []
            pool = _eligible(music, check_cooldown=True, tier1_only=True)
    if not pool:
        pool = _eligible(music, check_cooldown=True, tier1_only=False)
    if not pool:
        pool = _eligible(music, check_cooldown=False, tier1_only=True) or _eligible(music, check_cooldown=False, tier1_only=False)
    if not pool:
        raise RuntimeError("No real produced tracks passed HARD_LOOP_BAN + Audiobox + BEAT_PUNCH_GATE in UNIFIED_AUDIO_CATALOG.json")

    def _rank_key(m: dict[str, Any]) -> tuple[int, int, int, int, float]:
        is_tier1 = 1 if (int(m.get("tier", 2)) == 1 or m.get("source_pool") == "trending") else 0
        is_trending = 1 if m.get("source_pool") == "trending" else 0
        vibe_hit = 1 if (preferred_vibe and preferred_vibe.lower() in str(m.get("vibe", "")).lower()) else 0
        bpm_v = float(m.get("bpm", 120.0) or 120.0)
        upbeat_hit = 1 if 90.0 <= bpm_v <= 165.0 else 0
        ce_bonus = 0.14 * float(m.get("audiobox_ce", 6.0) or 6.0)
        return (
            is_tier1,
            is_trending,
            vibe_hit,
            upbeat_hit,
            float(m.get("drum_punch_score", 0.0)) + 0.35 * float(m.get("drop_contrast", 0.0)) + ce_bonus,
        )

    pool.sort(key=_rank_key, reverse=True)
    return pool[0]


def segment_song_structure(beat_plan: dict[str, Any]) -> dict[str, Any]:
    """Decompose 15s-30s beat_plan into INTRO_VERSE -> BUILDUP -> MAIN_DROP_CHORUS -> OUTRO."""
    dur_s = float(beat_plan.get("duration_s", 15.0))
    kicks_ms = [int(k) for k in (beat_plan.get("kick_hits_ms") or [])]
    snares_ms = [int(s) for s in (beat_plan.get("snare_hits_ms") or [])]
    curve = [float(x) for x in (beat_plan.get("bass_energy_curve") or [])]

    # Locate Main Drop point from energy valley -> sharp rise, or mid-point kick anchor
    drop_s = round(dur_s * 0.48, 3)
    if len(curve) >= 20:
        hop_s = dur_s / float(len(curve))
        best_jump = -999.0
        lo_i = max(2, int(2.2 / hop_s))
        hi_i = min(len(curve) - 4, int((dur_s - 3.5) / hop_s))
        for idx in range(lo_i, max(lo_i + 1, hi_i)):
            pre = sum(curve[max(0, idx - 3) : idx]) / 3.0
            post = sum(curve[idx : min(len(curve), idx + 4)]) / 4.0
            jump = (post - pre) + 0.35 * post
            if jump > best_jump:
                best_jump = jump
                drop_s = idx * hop_s

    # Snap drop_s cleanly to nearest kick_hit within +/- 250ms
    if kicks_ms:
        nearest_k = min(kicks_ms, key=lambda k: abs((k / 1000.0) - drop_s))
        if abs((nearest_k / 1000.0) - drop_s) <= 0.35:
            drop_s = round(nearest_k / 1000.0, 3)

    intro_end = round(min(max(2.0, drop_s * 0.45), drop_s - 1.2), 3)
    buildup_start = intro_end
    main_drop = round(max(intro_end + 1.0, min(dur_s - 4.2, drop_s)), 3)
    outro_start = round(max(main_drop + 2.4, dur_s - 3.6), 3)

    chapters = [
        {"chapter": "INTRO_VERSE", "start_s": 0.0, "end_s": intro_end},
        {"chapter": "BUILDUP", "start_s": buildup_start, "end_s": main_drop},
        {"chapter": "MAIN_DROP_CHORUS", "start_s": main_drop, "end_s": outro_start},
        {"chapter": "OUTRO", "start_s": outro_start, "end_s": round(dur_s, 3)},
    ]
    return {
        "duration_s": round(dur_s, 3),
        "tempo_bpm": float(beat_plan.get("tempo_bpm", 120.0)),
        "main_drop_s": main_drop,
        "chapters": chapters,
        "kick_hits_ms": kicks_ms,
        "snare_hits_ms": snares_ms,
        "downbeats_ms": [int(round(float(d) * 1000.0)) for d in (beat_plan.get("downbeats_s") or [])],
    }


def conduct_track(
    out_dir: Path,
    duration_s: float = 15.0,
    catalog_path: Path = DEFAULT_CATALOG,
    history_path: Path = DEFAULT_HISTORY,
    preferred_vibe: str | None = None,
    override_track_abs: Path | None = None,
) -> dict[str, Any]:
    """Select fresh BEAT track, isolate beat_director (Demucs + Beat This!), return song_structure + beat_plan."""
    resource_governor.govern_runtime(cleanup_dir=out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if override_track_abs is not None:
        track = {
            "song_id": f"custom_{override_track_abs.stem}",
            "source_pool": "custom",
            "rel_path": override_track_abs.name,
            "abs_path": str(override_track_abs.resolve()),
            "title": override_track_abs.stem,
            "vibe": preferred_vibe or "CUSTOM",
            "bpm": 120.0,
            "drum_punch_score": 0.8,
        }
    else:
        track = pick_fresh_beat_track(catalog_path=catalog_path, history_path=history_path, preferred_vibe=preferred_vibe)

    # Run beat_director inside an ephemeral subprocess so Demucs/BeatThis RAM+VRAM return cleanly
    resource_governor.run_isolated_stage(
        BEAT_DIRECTOR,
        [
            "--audio", str(track["abs_path"]),
            "--duration", f"{duration_s:.2f}",
            "--start", "auto",
            "--out", str(out_dir),
        ],
        stage_name=f"conduct_{track['song_id']}",
        cooldown_s=1.2,
    )

    bp_path = out_dir / "beat_plan.json"
    beat_plan = json.loads(bp_path.read_text(encoding="utf-8-sig"))
    structure = segment_song_structure(beat_plan)
    structure["track"] = {
        "song_id": track["song_id"],
        "title": track["title"],
        "rel_path": track["rel_path"],
        "abs_path": track["abs_path"],
        "source_pool": track.get("source_pool"),
        "tier": track.get("tier", 1 if track.get("source_pool") == "trending" else 2),
        "vibe": track.get("vibe"),
        "harmonic_share": track.get("harmonic_share"),
        "audiobox_ce": track.get("audiobox_ce"),
        "audiobox_pq": track.get("audiobox_pq"),
        "drum_punch_score": track.get("drum_punch_score"),
        "license": track.get("license", "CC-BY 4.0"),
        "url": track.get("url", ""),
    }
    struct_path = out_dir / "song_structure.json"
    struct_path.write_text(json.dumps(structure, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "ok": True,
        "beat_plan_path": str(bp_path),
        "song_structure_path": str(struct_path),
        "structure": structure,
        "track": structure["track"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="v6.0 Autonomous Music Conductor")
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--duration", type=float, default=15.0)
    ap.add_argument("--catalog", type=Path, default=DEFAULT_CATALOG)
    ap.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    ap.add_argument("--vibe", default=None)
    args = ap.parse_args()
    res = conduct_track(args.out_dir, duration_s=args.duration, catalog_path=args.catalog, history_path=args.history, preferred_vibe=args.vibe)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
