#!/usr/bin/env python3
"""Layer 2 Motivated Transition Selector (`transition_selector.py`).

Plug-and-play ready for `v3.5` Asset Intelligence: selects the best-justified
transition for `(clip_A_meta, clip_B_meta, audio_event, active_style_pack,
transition_usage_history)` instead of random or fixed-order cuts.
Enforces:
- 40-60% Hard Cut rhythm discipline when energy/motion do not warrant heavy FX.
- Camera-direction vector continuity (never reverses pan_right -> slide_left).
- Photo-safe restraint (Ken Burns / optical leaks / Luma fades / cutouts on stills).
- Anti-repetition history (`transition_usage_history.json`).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from paths import resolve_project_root

_ROOT = resolve_project_root(__file__)
DEFAULT_CATALOG = _ROOT / "09_AI_Editor" / "director_brain" / "GLOBAL_TRANSITIONS_CATALOG.json"
DEFAULT_RUBRIC = _ROOT / "09_AI_Editor" / "director_brain" / "DIRECTOR_RUBRIC.json"


def _load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _extract_tokens(val: Any) -> set[str]:
    """Recursively collect normalized lowercase tokens from v4.6 metadata dicts/lists/strings."""
    out: set[str] = set()
    if isinstance(val, str):
        tok = val.strip().lower()
        if tok and tok not in ("none", "unknown", "n/a"):
            out.add(tok)
    elif isinstance(val, dict):
        for v in val.values():
            out.update(_extract_tokens(v))
    elif isinstance(val, (list, tuple, set)):
        for v in val:
            out.update(_extract_tokens(v))
    return out


def _extract_dominant_shape(clip: dict[str, Any], which: str) -> str:
    geom = clip.get(f"geometry_{which}")
    if geom is None:
        geom = clip.get("geometry")
    if isinstance(geom, str):
        s = geom.strip().lower()
        return "" if s in ("", "none", "unknown", "n/a") else s
    if isinstance(geom, dict):
        for k in ("dominant_shape", "shape", "primary_shape"):
            v = geom.get(k)
            if v is not None:
                s = str(v).strip().lower()
                if s and s not in ("none", "unknown", "n/a"):
                    return s
    return ""


def choose_style_pack(preferred_pack: str | None, history_path: Path | None = None, catalog_path: Path | None = None) -> str:
    cat = _load_json(catalog_path or DEFAULT_CATALOG, {}) or {}
    packs = list((cat.get("style_packs") or {}).keys()) or [
        "KINETIC_AUTO", "LUXURY_OPTICAL", "AI_CUTOUT_PORTAL",
        "EDITORIAL_CLEAN", "CYBER_TECH_RESTRAINED", "VELOCITY_HYPER",
    ]
    hist = _load_json(history_path, {"recent_style_packs": [], "recent_transitions": []}) if history_path else {"recent_style_packs": []}
    last_pack = (hist.get("recent_style_packs") or [None])[-1]
    if preferred_pack and preferred_pack != last_pack and preferred_pack in packs:
        return preferred_pack
    for p in packs:
        if p != last_pack:
            return p
    return packs[0]


def select_motivated_transition(
    clip_a: dict[str, Any],
    clip_b: dict[str, Any],
    audio_event: str = "beat",
    active_style_pack: str = "KINETIC_AUTO",
    recent_transitions: list[str] | None = None,
    hard_cut_ratio_so_far: float = 0.5,
    catalog_path: Path | None = None,
    rubric_path: Path | None = None,
) -> dict[str, Any]:
    """Choose the highest-scoring visually motivated transition (or `rpHardCutClean`)."""
    cat = _load_json(catalog_path or DEFAULT_CATALOG, {}) or {}
    rubric = _load_json(rubric_path or DEFAULT_RUBRIC, {}) or {}
    banned = set(rubric.get("hard_ban_list") or [])
    items = cat.get("transitions") or []

    type_a = str(clip_a.get("media_type", "video")).lower()
    type_b = str(clip_b.get("media_type", "video")).lower()
    compat_key = f"{type_a}_to_{type_b}"

    exit_m = str(clip_a.get("exit_motion", "static")).lower()
    entry_m = str(clip_b.get("entry_motion", "static")).lower()
    energy = str(clip_a.get("energy", "medium")).lower()
    ae = str(audio_event or "beat").lower()
    last_tr = (recent_transitions or [None])[-1]

    # v3.5 Object Intelligence: find shared high-conf objects between end of A and start of B
    def _obj_grp(lbl: str) -> str:
        l = str(lbl).lower().strip()
        if l in ("tire", "car wheel", "wheel"): return "car_wheel"
        if l in ("oil bottle", "bottle"): return "bottle"
        if l in ("engine", "engine bay"): return "engine"
        return l

    ex_objs = [o for o in (clip_a.get("exit_objects") or []) if o.get("conf", 0) >= 0.20 and 0.025 <= o.get("area_ratio", 0) <= 0.85]
    en_objs = [o for o in (clip_b.get("entry_objects") or []) if o.get("conf", 0) >= 0.20 and 0.025 <= o.get("area_ratio", 0) <= 0.85]
    shared_labels = [
        oa["label"] for oa in ex_objs for ob in en_objs if _obj_grp(oa.get("label", "")) == _obj_grp(ob.get("label", ""))
    ]
    shared_object = shared_labels[0] if shared_labels else None

    # v4.6 9D Creative Intelligence (optional metadata — safe when omitted)
    creative_edge = (
        (clip_b.get("creative_edge") if isinstance(clip_b.get("creative_edge"), dict) else None)
        or (clip_a.get("creative_edge") if isinstance(clip_a.get("creative_edge"), dict) else None)
    )
    explicit_axis = str(
        (creative_edge or {}).get("axis")
        or clip_b.get("creative_match_axis")
        or clip_a.get("creative_match_axis")
        or ""
    ).upper().strip()

    shape_a = _extract_dominant_shape(clip_a, "exit")
    shape_b = _extract_dominant_shape(clip_b, "entry")
    is_geometric_match = bool(
        explicit_axis == "CROSS_OBJECT_SHAPE_MATCH"
        or (shape_a and shape_b and shape_a == shape_b)
    )

    pa_tokens = _extract_tokens(clip_a.get("motion_physics"))
    pb_tokens = _extract_tokens(clip_b.get("motion_physics"))
    has_rot_a = any(t in ("rotational_cw", "rotational_ccw") for t in pa_tokens)
    has_rot_b = any(t in ("rotational_cw", "rotational_ccw") for t in pb_tokens)
    is_rotational_match = bool(
        (has_rot_a and has_rot_b)
        or (has_rot_a and not pb_tokens)
        or (has_rot_b and not pa_tokens)
    )
    has_vflow_a = "vertical_flow_down" in pa_tokens
    has_vflow_b = "vertical_flow_down" in pb_tokens
    is_vertical_flow_match = bool(
        (has_vflow_a and has_vflow_b)
        or (has_vflow_a and not pb_tokens)
        or (has_vflow_b and not pa_tokens)
    )
    is_physics_match = bool(
        explicit_axis == "ACTION_PHYSICS_MATCH" or is_rotational_match or is_vertical_flow_match
    )

    la_tokens = _extract_tokens(clip_a.get("lighting_and_time"))
    lb_tokens = _extract_tokens(clip_b.get("lighting_and_time"))
    is_light_bridge = bool(
        explicit_axis == "LIGHT_AND_TIME_BRIDGE"
        or ("high_key_bright" in la_tokens and "low_key_moody" in lb_tokens)
        or ("low_key_moody" in la_tokens and "high_key_bright" in lb_tokens)
        or ("outdoor" in la_tokens and "indoor" in lb_tokens)
        or ("indoor" in la_tokens and "outdoor" in lb_tokens)
    )
    is_silhouette_match = bool(explicit_axis == "SILHOUETTE_DINOV2_MATCH")

    cin_a = clip_a.get("cinematography") if isinstance(clip_a.get("cinematography"), dict) else {}
    cin_b = clip_b.get("cinematography") if isinstance(clip_b.get("cinematography"), dict) else {}
    angle_a = str(cin_a.get("camera_angle") or "").lower().strip()
    angle_b = str(cin_b.get("camera_angle") or "").lower().strip()

    if is_geometric_match:
        creative_axis: str | None = "CROSS_OBJECT_SHAPE_MATCH"
    elif is_physics_match:
        creative_axis = "ACTION_PHYSICS_MATCH"
    elif is_silhouette_match:
        creative_axis = "SILHOUETTE_DINOV2_MATCH"
    elif is_light_bridge:
        creative_axis = "LIGHT_AND_TIME_BRIDGE"
    elif explicit_axis:
        creative_axis = explicit_axis
    else:
        creative_axis = None

    has_creative_match = creative_axis is not None

    # Enforce 40%-60% Hard Cut rhythm on routine low/medium cuts without drop, shared object, or creative match
    if ae in ("none", "routine") and exit_m == "static" and not shared_object and not has_creative_match and type_b != "photo" and hard_cut_ratio_so_far < 0.45:
        return {
            "transition_id": "rpHardCutClean",
            "level": "B_EC_NATIVE",
            "engine": "effectcraft",
            "duration_ms": 0,
            "sfx_family": "click",
            "style_pack": active_style_pack,
            "creative_axis": None,
            "motivation_reason": "Preserve 40%-60% disciplined Hard Cut rhythm between static shots without beat drop",
            "direction_match": True,
        }

    # Explicit clash directions to forbid
    opposite_dir = {
        "pan_right": ("left", "pan_left"),
        "pan_left": ("right", "pan_right"),
        "tilt_up": ("down", "tilt_down"),
        "tilt_down": ("up", "tilt_up"),
        "zoom_in": ("zoom_out", "pull_out"),
        "zoom_out": ("zoom_in", "pull_in"),
    }
    bad_tokens = opposite_dir.get(exit_m, ())

    scored: list[tuple[float, dict[str, Any], str]] = []
    for tr in items:
        tid = tr["id"]
        if tid in banned or tid == "rpHardCutClean":
            continue
        if tid == last_tr:
            continue
        if tr.get("requires_shared_object") and not shared_object and not is_geometric_match:
            continue
        if compat_key not in (tr.get("media_compatibility") or []):
            continue

        sup_exit = [x.lower() for x in (tr.get("supported_exit_motion") or ["any"])]
        sup_entry = [x.lower() for x in (tr.get("supported_entry_motion") or ["any"])]
        tid_l = tid.lower()
        # Reject opposite-vector clash
        if any(bt in tid_l for bt in bad_tokens):
            continue

        creative_motion_override = (
            (is_geometric_match and tid in ("CrossZoom", "Morph", "ObjectAnchoredMatchCut"))
            or (is_rotational_match and tid in ("WhipSpin", "CrossZoom", "DirectionalWarp"))
            or (is_vertical_flow_match and tid in ("DirectionalWipe", "CrossWarp", "Directional", "DirectionalEased"))
            or (is_light_bridge and (tid in ("FilmBurn", "Overexposure") or "luma" in tid_l))
            or (is_silhouette_match and tid in ("Morph", "CrossZoom", "cutout-reveal"))
        )
        if ("any" not in sup_exit) and (exit_m not in sup_exit):
            # Allow fallback only if static -> photo or general optical, or creative 9D match
            if not ((tr.get("style_pack") == "LUXURY_OPTICAL" and type_b == "photo") or creative_motion_override):
                continue

        score = 0.0
        reasons: list[str] = []

        if tr.get("requires_shared_object") and shared_object:
            score += 9.5
            reasons.append(f"shared_object={shared_object}")

        # v4.6 Creative Match boosts
        if is_geometric_match and tid in ("CrossZoom", "Morph", "ObjectAnchoredMatchCut"):
            score += 11.5
            reasons.append(f"cross_object_shape={shape_a or 'graph'}")
        if is_rotational_match and tid in ("WhipSpin", "CrossZoom", "DirectionalWarp"):
            score += 12.0
            reasons.append("motion_physics=rotational")
        elif is_rotational_match and tid in ("rpWhipSpin90", "TangentMotionBlur"):
            score += 5.0
            reasons.append("motion_physics=rotational_alt")
        if is_vertical_flow_match and tid in ("DirectionalWipe", "CrossWarp"):
            score += 12.5
            reasons.append("motion_physics=vertical_flow_down")
        elif is_vertical_flow_match and tid in ("Directional", "DirectionalEased"):
            score += 5.0
            reasons.append("motion_physics=vertical_flow_dir")
        if is_light_bridge and (tid in ("FilmBurn", "Overexposure") or "luma" in tid_l):
            score += 9.5
            reasons.append("light_and_time_bridge")
        if is_silhouette_match and tid in ("Morph", "CrossZoom", "cutout-reveal"):
            score += 8.0
            reasons.append("silhouette_dinov2_match")
        if creative_edge and creative_edge.get("suggested_transition") == tid:
            score += 1.5
            reasons.append("creative_edge_hint")

        # Strong camera vector alignment
        if exit_m in sup_exit:
            score += 4.5
            reasons.append(f"exit={exit_m}")
        if entry_m in sup_entry:
            score += 2.0
            reasons.append(f"entry={entry_m}")
        if angle_a and angle_b and angle_a == angle_b:
            score += 0.4

        # Beat drop / peak energy alignment
        tr_band = str(tr.get("energy_band", "medium")).lower()
        if ae in ("beat_drop", "drop", "impact"):
            if tr_band in ("beat_drop", "high"):
                score += 4.0
                reasons.append(f"audio={ae}")
        elif ae in ("swell", "riser"):
            if tr_band in ("medium", "high") or tr.get("sfx_family") == "light_swell":
                score += 3.0
                reasons.append("audio=swell")
        elif tr_band == energy:
            score += 2.0

        # Active style pack coherence
        if tr.get("style_pack") == active_style_pack:
            score += 3.2
            reasons.append(f"pack={active_style_pack}")

        # Photo-entry protection bonus for gentle optical/cutout/Z-depth moves
        if type_b == "photo" and tr_band in ("low", "medium"):
            score += 2.5
            reasons.append("photo_safe_restraint")

        # Diversity bonus if unused recently
        if recent_transitions and tid not in recent_transitions[-6:]:
            score += 1.2

        scored.append((score, tr, ", ".join(reasons) or "general compatibility"))

    if not scored:
        return {
            "transition_id": "rpHardCutClean",
            "level": "B_EC_NATIVE",
            "engine": "effectcraft",
            "duration_ms": 0,
            "sfx_family": "whoosh",
            "style_pack": active_style_pack,
            "creative_axis": None,
            "motivation_reason": "Clean Hard Cut fallback preserving continuity (no compatible directional wipe)",
            "direction_match": True,
        }

    scored.sort(key=lambda x: -x[0])
    _, best, reason_str = scored[0]
    dur_rng = best.get("duration_ms_range") or [220, 300]
    dur_ms = int(round(0.5 * (dur_rng[0] + dur_rng[1])))
    return {
        "transition_id": best["id"],
        "level": best["level"],
        "engine": best["engine"],
        "module": best["module"],
        "duration_ms": dur_ms,
        "sfx_family": best.get("sfx_family", "whoosh"),
        "style_pack": best.get("style_pack"),
        "matched_object_prompt": shared_object if best.get("requires_shared_object") else None,
        "creative_axis": creative_axis,
        "score": round(scored[0][0], 2),
        "motivation_reason": reason_str,
        "direction_match": True,
    }


def record_usage(history_path: Path, style_pack: str, transition_ids: list[str]) -> None:
    hist = _load_json(history_path, {"recent_style_packs": [], "recent_transitions": []})
    hist.setdefault("recent_style_packs", []).append(style_pack)
    hist["recent_style_packs"] = hist["recent_style_packs"][-20:]
    hist.setdefault("recent_transitions", []).extend(transition_ids)
    hist["recent_transitions"] = hist["recent_transitions"][-50:]
    history_path.parent.mkdir(parents=True, exist_ok=True)
    history_path.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Motivated Transition Selector CLI (v3.0).")
    ap.add_argument("--scenario-json", type=Path, help="Optional JSON list of {clip_a, clip_b, audio_event} steps")
    ap.add_argument("--style-pack", default="KINETIC_AUTO")
    args = ap.parse_args()
    if args.scenario_json and args.scenario_json.exists():
        steps = json.loads(args.scenario_json.read_text(encoding="utf-8-sig"))
        used: list[str] = []
        out = []
        for idx, st in enumerate(steps):
            hc_ratio = sum(1 for u in used if u == "rpHardCutClean") / max(1, len(used))
            pick = select_motivated_transition(
                st["clip_a"], st["clip_b"], st.get("audio_event", "beat"),
                st.get("style_pack", args.style_pack), used, hc_ratio,
            )
            used.append(pick["transition_id"])
            out.append({"step": idx + 1, **pick})
        print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
