#!/usr/bin/env python3
"""Layer 2/3 Director Critic (`director_critic.py`).

Enforces `DIRECTOR_RUBRIC.json` BEFORE final export:
- FAILS immediately if any banned dated FX appears (iris/circle/star/heart/pagecurl/cube/mosaic/etc.).
- FAILS on unmotivated camera direction clash (e.g. `pan_right` exiting into `slide_left` wipe).
- FAILS on consecutive duplicate heavy transitions or transition overcrowding (>60% heavy wipes).
- FAILS in `--strict` mode if consecutive reels repeat the exact same `style_pack`, or if white flash >3 frames / glitch >35%.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any

from paths import resolve_project_root

DEFAULT_RUBRIC = resolve_project_root(__file__) / "09_AI_Editor" / "director_brain" / "DIRECTOR_RUBRIC.json"


def critique_sequence(
    plan: dict[str, Any],
    rubric_path: Path | None = None,
    history_path: Path | None = None,
    strict: bool = False,
    require_sfx_lock: bool | None = None,
) -> dict[str, Any]:
    rubric = json.loads((rubric_path or DEFAULT_RUBRIC).read_text(encoding="utf-8-sig"))
    banned = {b.lower() for b in (rubric.get("hard_ban_list") or [])}
    limits = rubric.get("limits") or {}

    cuts = plan.get("cuts") or []
    violations: list[dict[str, Any]] = []
    warnings: list[dict[str, Any]] = []

    heavy_count = 0
    prev_heavy_id: str | None = None
    prev_sfx_rel: str | None = None
    sfx_lock_active = bool(
        require_sfx_lock
        if require_sfx_lock is not None
        else (str(plan.get("schema_version", "")) >= "6.0" or plan.get("require_sfx_lock"))
    )
    hist_recent_sfx: set[str] = set()
    hist_data: dict[str, Any] = {}
    if history_path and history_path.exists():
        try:
            hist_data = json.loads(history_path.read_text(encoding="utf-8-sig"))
            for r in (hist_data.get("runs") or [])[-2:]:
                for s_rel in (r.get("sfx_files") or []):
                    hist_recent_sfx.add(str(s_rel).replace("\\", "/"))
        except Exception:
            hist_data = {}

    opposite_tokens = {
        "pan_right": ("left", "pan_left"),
        "pan_left": ("right", "pan_right"),
        "tilt_up": ("down", "tilt_down"),
        "tilt_down": ("up", "tilt_up"),
        "zoom_in": ("zoom_out", "pullout", "pull_out"),
        "zoom_out": ("zoom_in", "pullin", "pull_in"),
    }

    for idx, c in enumerate(cuts, 1):
        tid = str(c.get("transition_id") or c.get("module") or "rpHardCutClean")
        tid_l = tid.lower()
        exit_m = str(c.get("exit_motion", "static")).lower()
        entry_m = str(c.get("entry_motion", "static")).lower()
        dur_ms = int(c.get("duration_ms", 0) or 0)
        glitch_int = float(c.get("glitch_intensity", 0.0) or 0.0)
        flash_frames = int(c.get("flash_frames", 0) or 0)

        # 1. Hard Ban check
        if any(b in tid_l or b == tid_l for b in banned):
            violations.append({"cut": idx, "rule": "HARD_BAN_DATED_FX", "transition_id": tid, "detail": f"'{tid}' is permanently banned by DIRECTOR_RUBRIC."})

        # 2. Flash duration & glitch intensity limits
        if flash_frames > int(limits.get("max_white_flash_frames", 3)):
            violations.append({"cut": idx, "rule": "EXCESSIVE_WHITE_FLASH", "transition_id": tid, "detail": f"flash_frames={flash_frames} exceeds max 3 frames"})
        if glitch_int > float(limits.get("max_glitch_intensity", 0.35)):
            violations.append({"cut": idx, "rule": "EXCESSIVE_GLITCH", "transition_id": tid, "detail": f"glitch_intensity={glitch_int} exceeds 0.35 cap"})

        # 3. Direction clash check
        bad_toks = opposite_tokens.get(exit_m, ())
        declared_dir = str(c.get("wipe_direction", "")).lower()
        if any(bt in tid_l or bt in declared_dir for bt in bad_toks):
            violations.append({
                "cut": idx, "rule": "UNMOTIVATED_DIRECTION_CLASH",
                "transition_id": tid,
                "detail": f"Shot exits with '{exit_m}' but transition moves '{declared_dir or tid}'",
            })

        is_heavy = tid_l not in ("rphardcutclean", "fx.transition.hard_cut_beat", "hard_cut", "none", "")
        if is_heavy:
            heavy_count += 1
            if limits.get("forbid_consecutive_identical_transition", True) and prev_heavy_id and tid == prev_heavy_id:
                violations.append({
                    "cut": idx, "rule": "CONSECUTIVE_DUPLICATE_TRANSITION",
                    "transition_id": tid, "detail": f"'{tid}' repeated back-to-back on cuts {idx-1} & {idx}",
                })
            prev_heavy_id = tid
            if dur_ms > 550 and "bento" not in tid_l and "speed" not in tid_l:
                warnings.append({"cut": idx, "rule": "SLOW_TRANSITION_DURATION", "detail": f"dur_ms={dur_ms} > 550ms"})

            if sfx_lock_active:
                psfx = c.get("paired_sfx")
                if not isinstance(psfx, dict) or not psfx.get("rel_path"):
                    violations.append({
                        "cut": idx, "rule": "TRANSITION_MISSING_PAIRED_SFX",
                        "transition_id": tid, "detail": f"Heavy transition '{tid}' lacks required paired_sfx.",
                    })
                else:
                    s_rel = str(psfx["rel_path"]).replace("\\", "/")
                    off_ms = abs(float(psfx.get("offset_ms", 0.0) or 0.0))
                    if off_ms > 25.0:
                        violations.append({
                            "cut": idx, "rule": "SFX_SYNC_DRIFT",
                            "transition_id": tid, "detail": f"paired_sfx offset_ms={off_ms} > 25ms",
                        })
                    if any(w in s_rel.lower() for w in ("whoosh", "swish", "swipe")) and int(psfx.get("highpass_hz", 0) or 0) < 80:
                        violations.append({
                            "cut": idx, "rule": "WHOOSH_MISSING_80HZ_HPF",
                            "transition_id": tid, "detail": f"Whoosh '{s_rel}' missing highpass_hz >= 80",
                        })
                    if prev_sfx_rel and s_rel == prev_sfx_rel:
                        violations.append({
                            "cut": idx, "rule": "CONSECUTIVE_DUPLICATE_SFX",
                            "transition_id": tid, "detail": f"SFX '{s_rel}' repeated consecutively on cut {idx}",
                        })
                    if "writing-chalk" in s_rel.lower():
                        violations.append({
                            "cut": idx, "rule": "INAUDIBLE_WHISPER_SFX_BANNED",
                            "transition_id": tid, "detail": f"Whisper SFX '{s_rel}' is banned for heavy transitions",
                        })
                    if s_rel in hist_recent_sfx:
                        warnings.append({
                            "cut": idx, "rule": "RECENT_HISTORY_SFX_OVERLAP",
                            "detail": f"SFX '{s_rel}' appeared in last 2 productions",
                        })
                    prev_sfx_rel = s_rel
        else:
            prev_heavy_id = None

    total_cuts = max(1, len(cuts))
    heavy_ratio = round(heavy_count / float(total_cuts), 3)
    max_heavy = float(limits.get("max_heavy_transition_ratio", 0.60))
    if heavy_ratio > max_heavy:
        violations.append({
            "cut": "GLOBAL", "rule": "TRANSITION_OVERCROWDING",
            "detail": f"heavy_ratio={heavy_ratio:.2f} exceeds limit {max_heavy:.2f} (need 40-60% Hard Cuts)",
        })

    # Zero-Repeat Diversity checks across PRODUCTION_HISTORY.json
    pack = plan.get("style_pack")
    if hist_data:
        runs = hist_data.get("runs") or []
        recent_packs = hist_data.get("recent_style_packs") or [r.get("style_pack") for r in runs if r.get("style_pack")]
        if pack and recent_packs and recent_packs[-1] == pack:
            msg = {"cut": "GLOBAL", "rule": "STYLE_PACK_REPEATED", "detail": f"Style pack '{pack}' repeated consecutively across reels"}
            (violations if strict else warnings).append(msg)
        if sfx_lock_active and runs:
            last_arch = runs[-1].get("pacing_archetype")
            if plan.get("pacing_archetype") and last_arch == plan.get("pacing_archetype"):
                violations.append({"cut": "GLOBAL", "rule": "PACING_ARCHETYPE_REPEATED", "detail": f"Archetype '{last_arch}' repeated consecutively"})
            recent_hooks = {r.get("opening_hook_id") for r in runs[-5:] if r.get("opening_hook_id")}
            if plan.get("opening_hook_id") and plan.get("opening_hook_id") in recent_hooks:
                violations.append({"cut": "GLOBAL", "rule": "HOOK_COOLDOWN_VIOLATION", "detail": f"Hook '{plan.get('opening_hook_id')}' used within last 5 reels"})
            recent_songs = {r.get("song_id") for r in runs[-10:] if r.get("song_id")}
            if plan.get("song_id") and plan.get("song_id") in recent_songs:
                violations.append({"cut": "GLOBAL", "rule": "SONG_COOLDOWN_VIOLATION", "detail": f"Song '{plan.get('song_id')}' used within last 10 reels"})

    status = "PASS" if (len(violations) == 0 and (not strict or len(warnings) == 0)) else "FAIL"
    return {
        "schema_version": "3.0",
        "status": status,
        "strict": strict,
        "total_cuts": len(cuts),
        "heavy_transitions": heavy_count,
        "heavy_ratio": heavy_ratio,
        "hard_cut_ratio": round(1.0 - heavy_ratio, 3),
        "violation_count": len(violations),
        "warning_count": len(warnings),
        "violations": violations,
        "warnings": warnings,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Director Critic Gate (v3.0).")
    ap.add_argument("--plan", required=True, type=Path)
    ap.add_argument("--rubric", type=Path, default=None)
    ap.add_argument("--history", type=Path, default=None)
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    rep = critique_sequence(plan, args.rubric, args.history, args.strict)
    print(json.dumps(rep, indent=2, ensure_ascii=False))
    return 0 if rep["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
