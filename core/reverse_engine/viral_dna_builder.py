#!/usr/bin/env python3
"""Layer 1 Viral DNA Playbook Builder (`VIRAL_DNA_PLAYBOOK.json`).

100% project-agnostic: reads analyzed `universal_blueprint.json` + `telemetry.json`
folders (e.g., 10 IG Reels / TikTok viral videos across Batch 1 + Batch 2), cross-checks
against engine coverage (e.g., `effectcraft.json`) and `GLOBAL_EFFECTS_LIBRARY.json`,
and distills hard quantitative viral rules into `VIRAL_DNA_PLAYBOOK.json`:
  - Top 10 Hooks (`0.0s–1.5s` visual + audio + text mechanisms)
  - Winning Pacing Curves (first-3s ASL vs body ASL, pattern interrupts, BPM tiers)
  - Rewatch & DM Share Triggers (loops, silence drops, rapid callouts/flash cutouts)
  - Prioritized `NEW_MODULE_NEEDED` Gap Map across the dataset
  - Per-video summary table
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REVERSE_DIR = Path(__file__).absolute().parent
TEMPLATES_DIR = REVERSE_DIR.parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

from reverse_engine.paths import resolve_library_root, resolve_workspace  # noqa: E402


def _safe_load(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception:
        return {}


def build_viral_dna_playbook(
    analysis_dirs: list[Path],
    output_path: Path,
    engine_path: Path | None = None,
    global_lib_path: Path | None = None,
) -> dict[str, Any]:
    engine_cfg = _safe_load(engine_path) if engine_path else {}
    engine_map = engine_cfg.get("effect_map") or {}
    global_lib = _safe_load(global_lib_path) if global_lib_path else {}

    top_hooks: list[dict[str, Any]] = []
    source_summary: list[dict[str, Any]] = []
    first3s_asls: list[float] = []
    body_asls: list[float] = []
    all_bpms: list[float] = []
    pi_intervals: list[float] = []
    sync_disciplines: Counter[str] = Counter()

    loop_videos: list[str] = []
    silence_drop_videos: list[str] = []
    rapid_fx_videos: list[str] = []
    silent_caption_videos: list[str] = []

    effect_freq: Counter[str] = Counter()
    missing_freq: Counter[str] = Counter()
    missing_refs: defaultdict[str, list[str]] = defaultdict(list)

    for adir in sorted(analysis_dirs):
        bp = _safe_load(adir / "universal_blueprint.json")
        tel = _safe_load(adir / "telemetry.json")
        if not bp:
            continue

        ref_id = adir.name
        meta = bp.get("meta") or {}
        dna = bp.get("global_style_dna") or {}
        hook_bp = dna.get("hook_blueprint") or {}
        audio_eng = dna.get("audio_engineering") or {}
        typo = dna.get("typography_system") or {}
        timeline = bp.get("shot_by_shot_timeline") or []

        dur_sec = float(meta.get("duration_sec") or 0.0)
        bpm = float(meta.get("detected_bpm") or 0.0)
        avg_shot = float(meta.get("avg_shot_duration_sec") or 0.0)
        if bpm > 0:
            all_bpms.append(bpm)

        # First 3s vs body shot cadence
        f3_durs: list[float] = []
        bd_durs: list[float] = []
        hook_fx: list[str] = []
        hook_audio: list[str] = []
        for sh in timeline:
            st_ms = float(sh.get("start_ms") or 0.0)
            en_ms = float(sh.get("end_ms") or 0.0)
            sdur = max(0.05, (en_ms - st_ms) / 1000.0)
            if st_ms < 3000.0:
                f3_durs.append(sdur)
            else:
                bd_durs.append(sdur)
            if st_ms < 1500.0:
                hook_fx.extend(sh.get("canonical_effects") or [])
                tr_cid = ((sh.get("transition_out") or {}).get("canonical_effect_id"))
                if tr_cid:
                    hook_fx.append(tr_cid)
                for ae in (sh.get("audio_events_in_shot") or []):
                    if ae.get("sound_type"):
                        hook_audio.append(str(ae["sound_type"]))

        f3_asl = round(sum(f3_durs) / len(f3_durs), 2) if f3_durs else avg_shot
        bd_asl = round(sum(bd_durs) / len(bd_durs), 2) if bd_durs else avg_shot
        first3s_asls.append(f3_asl)
        body_asls.append(bd_asl)

        pi = float(hook_bp.get("pattern_interrupt_every_sec") or avg_shot or 0.0)
        if pi > 0:
            pi_intervals.append(pi)
        sync_d = str(audio_eng.get("sync_discipline") or "beat_locked")
        sync_disciplines[sync_d] += 1

        # Rewatch & share triggers
        if hook_bp.get("seamless_loop_used"):
            loop_videos.append(ref_id)
        if audio_eng.get("silence_drops_ms"):
            silence_drop_videos.append(ref_id)
        if typo.get("has_text"):
            silent_caption_videos.append(ref_id)

        # Effects & gaps
        vid_cids: list[str] = []
        for eff in (bp.get("reusable_effects_catalog") or []):
            cid = str(eff.get("canonical_effect_id") or "")
            if not cid:
                continue
            vid_cids.append(cid)
            effect_freq[cid] += 1
            if cid in ("fx.hook.flash_reveal", "fx.cv.subject_roto", "fx.cv.object_callout_track", "fx.transition.object_anchored_match_cut", "fx.time.speed_ramp"):
                if ref_id not in rapid_fx_videos:
                    rapid_fx_videos.append(ref_id)
            mapped = engine_map.get(cid)
            if engine_map and (not mapped or str(mapped.get("status", "")).upper() == "NEW_MODULE_NEEDED"):
                missing_freq[cid] += 1
                if ref_id not in missing_refs[cid]:
                    missing_refs[cid].append(ref_id)

        first_shot_ms = float(hook_bp.get("first_shot_duration_ms") or (timeline[0]["end_ms"] - timeline[0]["start_ms"] if timeline else 1000.0))
        hook_mech = str(hook_bp.get("first_second_mechanism") or (" ".join(dict.fromkeys(hook_fx)) if hook_fx else "visual_motion_open"))
        top_hooks.append({
            "ref_id": ref_id,
            "first_shot_sec": round(first_shot_ms / 1000.0, 2),
            "first_second_mechanism": hook_mech,
            "hook_visual_effects": list(dict.fromkeys(hook_fx)),
            "hook_audio_cues": list(dict.fromkeys(hook_audio)),
            "caption_or_text_style": str(typo.get("caption_style") or ("none_detected" if not typo.get("has_text") else "kinetic_overlay")),
            "first_3s_cuts": len(f3_durs),
        })

        source_summary.append({
            "ref_id": ref_id,
            "duration_sec": round(dur_sec, 2),
            "detected_bpm": round(bpm, 1),
            "shot_count": len(timeline),
            "first_3s_asl_sec": f3_asl,
            "body_asl_sec": bd_asl,
            "archetype": meta.get("overall_genre_archetype", ""),
            "hook_mechanism": hook_mech,
            "top_techniques": vid_cids[:8],
            "beat_drops_count": len(audio_eng.get("beat_drops_ms") or (tel.get("audio_telemetry") or {}).get("drop_times_ms") or []),
            "silence_drops_count": len(audio_eng.get("silence_drops_ms") or []),
        })

    # Rank Top Hooks by hook intensity (short opening + rich FX/audio cues)
    top_hooks.sort(key=lambda h: (h["first_3s_cuts"] + len(h["hook_visual_effects"]) + len(h["hook_audio_cues"]), -h["first_shot_sec"]), reverse=True)

    n = len(source_summary)
    playbook: dict[str, Any] = {
        "schema_version": "1.0",
        "project_agnostic": True,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "videos_analyzed": n,
        "global_effects_total": len((global_lib.get("effects") or {})),
        "top_10_hooks": top_hooks[:10],
        "winning_pacing_curves": {
            "avg_first_3s_shot_dur_sec": round(sum(first3s_asls) / n, 2) if n else 0.0,
            "avg_body_shot_dur_sec": round(sum(body_asls) / n, 2) if n else 0.0,
            "first_3s_acceleration_ratio": round((sum(body_asls) / n) / max(0.1, sum(first3s_asls) / n), 2) if n else 1.0,
            "pattern_interrupt_avg_sec": round(sum(pi_intervals) / len(pi_intervals), 2) if pi_intervals else 0.0,
            "bpm_min": round(min(all_bpms), 1) if all_bpms else 0.0,
            "bpm_median": round(sorted(all_bpms)[len(all_bpms) // 2], 1) if all_bpms else 0.0,
            "bpm_max": round(max(all_bpms), 1) if all_bpms else 0.0,
            "sync_discipline_distribution": dict(sync_disciplines),
        },
        "rewatch_and_share_triggers": {
            "seamless_loop_count": len(loop_videos),
            "seamless_loop_refs": loop_videos,
            "silence_drop_count": len(silence_drop_videos),
            "silence_drop_refs": silence_drop_videos,
            "high_density_fx_rewatch_count": len(rapid_fx_videos),
            "high_density_fx_refs": rapid_fx_videos,
            "silent_view_caption_count": len(silent_caption_videos),
            "silent_view_caption_refs": silent_caption_videos,
        },
        "most_frequent_techniques": [{"canonical_effect_id": k, "count": v} for k, v in effect_freq.most_common(25)],
        "new_module_needed_priority": [
            {
                "canonical_effect_id": cid,
                "frequency": cnt,
                "seen_in_refs": missing_refs[cid],
                "priority": "P0_HIGH" if cnt >= 3 else ("P1_MEDIUM" if cnt == 2 else "P2_LOW"),
            }
            for cid, cnt in missing_freq.most_common()
        ],
        "source_videos_summary": source_summary,
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(playbook, indent=2, ensure_ascii=False), encoding="utf-8")
    return playbook


def main() -> int:
    ap = argparse.ArgumentParser(description="Build VIRAL_DNA_PLAYBOOK.json from analyzed viral videos.")
    ap.add_argument("--prefix", default="VIRAL", help="Analysis folder prefix to include (default: VIRAL; empty=all)")
    ap.add_argument("--ids", nargs="*", default=[], help="Explicit analysis folder IDs to include")
    ap.add_argument("--analysis-dir", type=Path, default=None, help="Override analysis root directory")
    ap.add_argument("--engine", type=Path, default=REVERSE_DIR / "engines" / "effectcraft.json", help="Engine config to audit NEW_MODULE_NEEDED")
    ap.add_argument("--output", type=Path, default=None, help="Output JSON path (default: 09_AI_Editor/director_brain/VIRAL_DNA_PLAYBOOK.json)")
    ap.add_argument("--workspace", type=Path, default=None, help="Workspace root override")
    args = ap.parse_args()

    ws = resolve_workspace(args.workspace)
    ref_root = resolve_library_root(None, ws)
    analysis_root = args.analysis_dir or (ref_root / "analysis")
    global_lib = ref_root / "GLOBAL_EFFECTS_LIBRARY.json"
    out_path = args.output or (ws / "09_AI_Editor" / "director_brain" / "VIRAL_DNA_PLAYBOOK.json")

    dirs: list[Path] = []
    if args.ids:
        dirs = [analysis_root / i for i in args.ids if (analysis_root / i / "universal_blueprint.json").exists()]
    elif analysis_root.exists():
        for d in sorted(analysis_root.iterdir()):
            if not d.is_dir():
                continue
            if args.prefix and not d.name.startswith(args.prefix):
                continue
            if (d / "universal_blueprint.json").exists():
                dirs.append(d)

    playbook = build_viral_dna_playbook(
        analysis_dirs=dirs,
        output_path=out_path,
        engine_path=args.engine,
        global_lib_path=global_lib if global_lib.exists() else None,
    )
    print(json.dumps({
        "output": str(out_path).replace("\\", "/"),
        "videos_analyzed": playbook["videos_analyzed"],
        "global_effects_total": playbook["global_effects_total"],
        "new_modules_needed": len(playbook["new_module_needed_priority"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
