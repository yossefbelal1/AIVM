#!/usr/bin/env python3
"""Layer 2 & 3 Effect Mapper + Mapping Report Generator.

Maps a neutral `universal_blueprint.json` onto ANY `--engine engines/<name>.json`
and ANY `--profile profiles/<name>.json`, applying profile layout/constraint replacements
and producing a deterministic Mapping Report (`MAPPED`, `NEW_MODULE_NEEDED`, `SHOOT_REQUIRED`, `FALLBACK`).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


from .canonical_schema import HERO_EFFECT_IDS


def map_blueprint(
    blueprint: dict[str, Any],
    engine_cfg: dict[str, Any],
    profile_cfg: dict[str, Any],
) -> dict[str, Any]:
    effect_map: dict[str, dict[str, Any]] = engine_cfg.get("effect_map", {})
    fallback_mod: str = engine_cfg.get("fallback_module", "rpHardCutClean")
    layout = profile_cfg.get("layout_rules", {})
    disallowed = set(layout.get("disallow_effects", []))
    replacements: dict[str, str] = layout.get("replacement_map", {})

    mapped: list[dict[str, Any]] = []
    new_modules_needed: list[dict[str, Any]] = []
    shoot_required: list[dict[str, Any]] = []
    fallbacks_used: list[dict[str, Any]] = []
    blocked_hero_effects: list[dict[str, Any]] = []
    profile_overrides: list[dict[str, Any]] = []

    def _resolve_one(cid: str, declared_path: str, recipe: str = "", is_hero: bool = False) -> dict[str, Any]:
        effective_cid = cid
        if cid in disallowed:
            if cid in replacements:
                effective_cid = replacements[cid]
                profile_overrides.append({
                    "original_id": cid,
                    "replaced_with": effective_cid,
                    "reason": f"Profile '{profile_cfg['project_id']}' layout/brand rule",
                })
            else:
                profile_overrides.append({
                    "original_id": cid,
                    "replaced_with": "SKIPPED",
                    "reason": f"Disallowed by profile '{profile_cfg['project_id']}'",
                })
                return {"canonical_id": cid, "status": "SKIPPED_BY_PROFILE", "module": None, "is_hero_effect": is_hero}

        if declared_path == "SHOOT_REQUIRED":
            rec = {"canonical_id": effective_cid, "status": "SHOOT_REQUIRED", "module": fallback_mod, "recipe": recipe, "is_hero_effect": is_hero}
            shoot_required.append(rec)
            return rec

        if effective_cid in effect_map:
            m = effect_map[effective_cid]
            rec = {
                "canonical_id": effective_cid,
                "status": "MAPPED",
                "module": m["module"],
                "path": m.get("path", declared_path),
                "support": m.get("support", "native"),
                "is_hero_effect": is_hero,
            }
            mapped.append(rec)
            return rec

        rec = {
            "canonical_id": effective_cid,
            "status": "NEW_MODULE_NEEDED",
            "module": fallback_mod,
            "fallback_applied": True,
            "is_hero_effect": is_hero,
            "recipe": recipe,
        }
        new_modules_needed.append(rec)
        fallbacks_used.append(rec)
        if is_hero:
            blocked_hero_effects.append({
                "canonical_id": effective_cid,
                "reason": "Hero effect missing in engine effect_map (Silent Fallback forbidden)",
                "recipe": recipe,
            })
        return rec

    catalog_resolved: list[dict[str, Any]] = []
    for item in blueprint.get("reusable_effects_catalog", []):
        cid = item["canonical_effect_id"]
        dpath = item.get("execution_path", "CODE_READY")
        recipe = item.get("generic_recreation_recipe", "")
        is_hero = bool(item.get("is_hero_effect", cid in HERO_EFFECT_IDS))
        catalog_resolved.append(_resolve_one(cid, dpath, recipe, is_hero=is_hero))

    mapped_timeline: list[dict[str, Any]] = []
    for sh in blueprint.get("shot_by_shot_timeline", []):
        sh_mods = []
        for cid in sh.get("canonical_effects", []):
            if cid in disallowed and cid in replacements:
                cid = replacements[cid]
            elif cid in disallowed:
                continue
            mod = effect_map.get(cid, {}).get("module", fallback_mod)
            sh_mods.append({"canonical_id": cid, "module": mod})

        tr = sh.get("transition_out", {})
        tr_cid = tr.get("canonical_effect_id", "fx.transition.hard_cut_beat")
        tr_mod = effect_map.get(tr_cid, {}).get("module", fallback_mod)
        mapped_timeline.append({
            "shot_id": sh["shot_id"],
            "start_ms": sh["start_ms"],
            "end_ms": sh["end_ms"],
            "shot_modules": sh_mods,
            "transition_module": tr_mod,
            "transition_canonical": tr_cid,
        })

    hero_status = "BLOCKED_MISSING_HERO_FX" if blocked_hero_effects else "PASS"
    return {
        "status": hero_status,
        "engine": engine_cfg.get("engine_name"),
        "profile": profile_cfg.get("project_id"),
        "summary": {
            "total_catalog_effects": len(catalog_resolved),
            "mapped_count": len(mapped),
            "new_modules_needed_count": len(new_modules_needed),
            "blocked_hero_count": len(blocked_hero_effects),
            "shoot_required_count": len(shoot_required),
            "fallbacks_used_count": len(fallbacks_used),
            "profile_overrides_count": len(profile_overrides),
        },
        "blocked_hero_effects": blocked_hero_effects,
        "mapped": mapped,
        "new_modules_needed": new_modules_needed,
        "shoot_required": shoot_required,
        "profile_overrides": profile_overrides,
        "mapped_timeline": mapped_timeline,
    }
