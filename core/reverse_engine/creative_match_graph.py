#!/usr/bin/env python3
"""Layer 1 Project-Agnostic Creative Match-Cut Graph Engine (`creative_match_graph.py`).

Consumes `ASSET_INTELLIGENCE.json` (and optional companion `asset_embeddings.npz`)
to build a multi-axis `CREATIVE_MATCH_GRAPH.json` (schema v4.6) covering 5 match-cut axes:
1. `CROSS_OBJECT_SHAPE_MATCH`  — Cross-object geometric match cuts (circle->circle, cylinder, rect, diagonal)
2. `ACTION_PHYSICS_MATCH`      — Non-static physical action/motion continuity
3. `SILHOUETTE_DINOV2_MATCH`   — Vectorized DINOv2 exit->entry silhouette similarity across different objects
4. `LIGHT_AND_TIME_BRIDGE`     — CIELAB DeltaE + lighting/time contrast or color harmony with eye-trace lock
5. `OBJECT_ANCHORED_AND_CAMERA`— Camera-angle-aware shared-object & camera-momentum match cuts

100% project-agnostic: zero client/brand assumptions, zero heavy ML model loading.
"""

from __future__ import annotations

import argparse
import json
import math
import re
from pathlib import Path
from typing import Any

import numpy as np

SCHEMA_VERSION = "4.6"

AXIS_NAMES = (
    "CROSS_OBJECT_SHAPE_MATCH",
    "ACTION_PHYSICS_MATCH",
    "SILHOUETTE_DINOV2_MATCH",
    "LIGHT_AND_TIME_BRIDGE",
    "OBJECT_ANCHORED_AND_CAMERA",
)

CREATIVE_AXES = (
    "CROSS_OBJECT_SHAPE_MATCH",
    "ACTION_PHYSICS_MATCH",
    "SILHOUETTE_DINOV2_MATCH",
    "LIGHT_AND_TIME_BRIDGE",
)

GENERIC_OBJECT_GROUPS = {
    "car",
    "vehicle",
    "room",
    "building",
    "scene",
    "background",
    "person",
    "human",
}

NON_NOUN_SCENE_TOKENS = {
    "ecu",
    "cu",
    "mcu",
    "ms",
    "ws",
    "static",
    "static_hold",
    "handheld",
    "pan_left",
    "pan_right",
    "tilt_up",
    "tilt_down",
    "zoom_in",
    "zoom_out",
    "push_in",
    "pull_out",
}

OBJECT_ALIAS_MAP = {
    "tire": "wheel",
    "car wheel": "wheel",
    "car_wheel": "wheel",
    "wheel": "wheel",
    "rim": "wheel",
    "alloy wheel": "wheel",
    "oil bottle": "bottle",
    "oil_bottle": "bottle",
    "bottle": "bottle",
    "container": "bottle",
    "canister": "bottle",
    "jug": "bottle",
    "engine": "engine",
    "engine bay": "engine",
    "engine_bay": "engine",
    "motor": "engine",
    "digital gauge": "gauge",
    "digital_gauge": "gauge",
    "gauge": "gauge",
    "meter": "gauge",
    "dial": "gauge",
    "storefront sign": "sign_logo",
    "storefront_sign": "sign_logo",
    "sign": "sign_logo",
    "logo": "sign_logo",
    "emblem": "sign_logo",
    "badge": "sign_logo",
    "car headlight": "headlight",
    "car_headlight": "headlight",
    "headlight": "headlight",
    "lamp": "headlight",
    "tool cabinet": "cabinet",
    "tool_cabinet": "cabinet",
    "cabinet": "cabinet",
    "shelf": "cabinet",
    "shelves": "cabinet",
    "inventory_shelves": "cabinet",
    "car lift": "lift",
    "car_lift": "lift",
    "hydraulic_lift": "lift",
    "lift": "lift",
    "mechanic hand": "hand",
    "mechanic_hand": "hand",
    "hand": "hand",
    "funnel": "funnel",
    "filter": "filter",
    "cap": "cap",
    "screen": "screen",
    "monitor": "screen",
    "box": "box",
    "package": "box",
}

NOUN_HINT_WORDS = (
    "wheel",
    "tire",
    "rim",
    "funnel",
    "cap",
    "gauge",
    "dial",
    "meter",
    "filter",
    "bottle",
    "canister",
    "logo",
    "emblem",
    "sign",
    "headlight",
    "lamp",
    "lens",
    "engine",
    "pipe",
    "exhaust",
    "cabinet",
    "shelf",
    "lift",
    "tool",
    "wrench",
    "screen",
    "box",
    "door",
    "window",
    "mirror",
    "steering",
    "pedal",
    "clock",
    "ring",
    "disc",
    "plate",
    "mug",
    "cup",
    "hand",
)

ACTIVE_MOTION_PHYSICS = {
    "rotational_cw",
    "rotational_ccw",
    "vertical_flow_down",
    "vertical_flow_up",
    "radial_expand",
    "radial_contract",
    "linear_horizontal",
    "linear_vertical",
}

PHYSICS_FX_MAP: dict[str, tuple[str, str]] = {
    "rotational_cw": ("fx.transition.whip_pan_blur", "WhipSpin"),
    "rotational_ccw": ("fx.transition.whip_pan_blur", "WhipSpin"),
    "radial_expand": ("fx.transition.zoom_through", "CrossZoom"),
    "radial_contract": ("fx.transition.zoom_through", "CrossZoom"),
    "vertical_flow_down": ("fx.transition.whip_pan_blur", "DirectionalWarp"),
    "vertical_flow_up": ("fx.transition.whip_pan_blur", "DirectionalWarp"),
    "linear_horizontal": ("fx.transition.whip_pan_blur", "DirectionalWarp"),
    "linear_vertical": ("fx.transition.whip_pan_blur", "DirectionalWarp"),
}

CAMERA_TR_MAP: dict[str, str] = {
    "zoom_in": "CrossZoom",
    "zoom_out": "SimpleZoomOut",
    "pan_right": "DirectionalWarp",
    "pan_left": "Directional",
    "tilt_up": "LensPush",
    "tilt_down": "WhipSpin",
}

LOW_ANGLE_SET = {"underbody_up", "low_angle", "worm_eye", "ground_up"}
HIGH_ANGLE_SET = {"top_down", "overhead", "bird_eye", "high_angle"}


def _canon_group(label: str) -> str:
    norm = re.sub(r"\s+", " ", str(label or "").strip().lower())
    if not norm:
        return ""
    if norm in OBJECT_ALIAS_MAP:
        return OBJECT_ALIAS_MAP[norm]
    return norm.replace(" ", "_")


def _source_key(rec: dict[str, Any]) -> str:
    sf = str(rec.get("source_file") or "").strip()
    if sf:
        return sf.lower()
    p = str(rec.get("path") or "").strip()
    if p:
        return Path(p).name.lower()
    return str(rec.get("id") or "").lower()


def _is_cross_source(a: dict[str, Any], b: dict[str, Any]) -> bool:
    sa, sb = _source_key(a), _source_key(b)
    return bool(sa and sb and sa != sb)


def _media_pair_str(a: dict[str, Any], b: dict[str, Any]) -> str:
    return f"{a.get('media_type', 'video')}_to_{b.get('media_type', 'video')}"


def _is_photo_pair(a: dict[str, Any], b: dict[str, Any]) -> bool:
    return str(a.get("media_type", "")).lower() == "photo" and str(b.get("media_type", "")).lower() == "photo"


def _parse_xy_candidate(val: Any) -> tuple[float, float] | None:
    if isinstance(val, (list, tuple)) and len(val) >= 2:
        try:
            return (float(val[0]), float(val[1]))
        except (TypeError, ValueError):
            return None
    if isinstance(val, dict):
        for kx, ky in (("cx", "cy"), ("x", "y")):
            if kx in val and ky in val:
                try:
                    return (float(val[kx]), float(val[ky]))
                except (TypeError, ValueError):
                    return None
    return None


def _get_eye_trace_xy(rec: dict[str, Any], side: str) -> tuple[float, float] | None:
    """Extract normalized (x, y) eye-trace focal point for `entry` or `exit`."""
    cin = rec.get("cinematography") or {}
    if isinstance(cin, dict):
        cin_et = _parse_xy_candidate(cin.get(f"eye_trace_{side}_xy"))
        if cin_et is not None:
            return cin_et
    direct = _parse_xy_candidate(rec.get(f"eye_trace_{side}"))
    if direct is not None:
        return direct

    et = rec.get("eye_trace")
    if isinstance(et, dict):
        for key in (f"{side}_xy", side, f"{side}_point", f"{side}_center", "xy", "center", "point"):
            cand = _parse_xy_candidate(et.get(key))
            if cand is not None:
                return cand
        if f"{side}_cx" in et and f"{side}_cy" in et:
            try:
                return (float(et[f"{side}_cx"]), float(et[f"{side}_cy"]))
            except (TypeError, ValueError):
                pass
        if "cx" in et and "cy" in et:
            try:
                return (float(et["cx"]), float(et["cy"]))
            except (TypeError, ValueError):
                pass
        if "x" in et and "y" in et:
            try:
                return (float(et["x"]), float(et["y"]))
            except (TypeError, ValueError):
                pass
    else:
        cand = _parse_xy_candidate(et)
        if cand is not None:
            return cand
    return None


def _get_focal_xy(rec: dict[str, Any], side: str) -> tuple[float, float] | None:
    """Return eye_trace (x, y) or fall back to primary geometry/object center."""
    xy = _get_eye_trace_xy(rec, side)
    if xy is not None:
        return xy

    geo = rec.get(f"geometry_{side}") or {}
    if isinstance(geo, dict):
        circles = geo.get("circles_detected") or geo.get("circles") or []
        if circles and isinstance(circles[0], dict):
            c = circles[0]
            if "cx" in c and "cy" in c:
                return (float(c["cx"]), float(c["cy"]))
        if "cx" in geo and "cy" in geo:
            return (float(geo["cx"]), float(geo["cy"]))

    objs = [
        o for o in (rec.get(f"{side}_objects") or [])
        if float(o.get("conf", 0.0)) >= 0.18 and 0.015 <= float(o.get("area_ratio", 0.0)) <= 0.90
    ]
    if objs:
        objs.sort(key=lambda o: (0 if _canon_group(o.get("label", "")) in GENERIC_OBJECT_GROUPS else 1, float(o.get("conf", 0.0))), reverse=True)
        top = objs[0]
        if "cx" in top and "cy" in top:
            return (float(top["cx"]), float(top["cy"]))
    return None


def _eye_trace_distance(a: dict[str, Any], b: dict[str, Any], strict: bool = False) -> float | None:
    pa = _get_eye_trace_xy(a, "exit") if strict else _get_focal_xy(a, "exit")
    pb = _get_eye_trace_xy(b, "entry") if strict else _get_focal_xy(b, "entry")
    if pa is None or pb is None:
        return None
    return round(math.hypot(pa[0] - pb[0], pa[1] - pb[1]), 4)


def _extract_noun_hint(rec: dict[str, Any]) -> str:
    """Extract a non-generic object noun hint from scene_tags, tag, note, or filename."""
    for st in (rec.get("scene_tags") or []):
        tok = str(st).strip().lower()
        if not tok or tok in NON_NOUN_SCENE_TOKENS:
            continue
        grp = _canon_group(tok)
        if grp and grp not in GENERIC_OBJECT_GROUPS:
            return tok

    raw = f"{rec.get('tag', '')} {rec.get('note', '')} {rec.get('source_file', '')}".lower()
    words = re.findall(r"[a-z]+", raw)
    for w in words:
        if w in NOUN_HINT_WORDS:
            return w
    return ""


def _get_dominant_object(rec: dict[str, Any], side: str) -> tuple[str, str, dict[str, Any] | None]:
    """Return `(display_label, canonical_group, box_dict_or_none)` prioritizing specific non-generic objects."""
    objs = [
        o for o in (rec.get(f"{side}_objects") or [])
        if float(o.get("conf", 0.0)) >= 0.18 and 0.015 <= float(o.get("area_ratio", 0.0)) <= 0.90
    ]
    if objs:
        ranked: list[tuple[int, float, dict[str, Any], str]] = []
        for o in objs:
            lbl = str(o.get("label") or "").strip()
            grp = _canon_group(lbl)
            if not grp:
                continue
            is_specific = 0 if grp in GENERIC_OBJECT_GROUPS else 1
            score = float(o.get("conf", 0.0)) * (0.65 + min(0.35, float(o.get("area_ratio", 0.0)) * 1.5))
            ranked.append((is_specific, score, o, grp))
        if ranked:
            ranked.sort(key=lambda x: (x[0], x[1]), reverse=True)
            is_spec, _, best_o, best_grp = ranked[0]
            if is_spec == 0:
                hint = _extract_noun_hint(rec)
                if hint:
                    h_grp = _canon_group(hint)
                    if h_grp and h_grp not in GENERIC_OBJECT_GROUPS:
                        return (hint, h_grp, best_o)
            return (str(best_o.get("label", best_grp)), best_grp, best_o)

    hint = _extract_noun_hint(rec)
    if hint:
        return (hint, _canon_group(hint), None)
    return ("", "", None)


def _aspect_from_record(rec: dict[str, Any], geo: dict[str, Any], side: str, box: dict[str, Any] | None) -> tuple[float, str, str]:
    """Return `(aspect_ratio, pose_hint, ellipse_role)` cleanly for perspective gating."""
    pe = (geo.get("primary_ellipse") or {}) if isinstance(geo, dict) else {}
    ps = ((rec.get("pose_and_silhouette") or {}).get(side) or {}) if isinstance(rec.get("pose_and_silhouette"), dict) else {}
    pose = str(ps.get("view_pose_hint") or (rec.get("cinematography") or {}).get("view_pose_hint") or "")
    role = str(pe.get("role") or "outer_rim")
    if isinstance(pe, dict) and pe.get("aspect_ratio"):
        return float(pe["aspect_ratio"]), pose, role
    if ps.get("mask_aspect_ratio"):
        return float(ps["mask_aspect_ratio"]), pose, role
    if box is not None and float(box.get("h", 0.0)) > 0.01:
        # Normalized in 1080x1920 -> multiply by 9/16 for true visual aspect ratio
        ar = (float(box["w"]) * 9.0) / max(0.01, float(box["h"]) * 16.0)
        return round(ar, 3), pose, role
    return 1.0, pose, role


def _aspect_diff_ok(ar_a: float, ar_b: float, max_diff: float = 0.15) -> tuple[bool, float]:
    diff = abs(float(ar_a) - float(ar_b))
    return (diff <= max_diff), round(diff, 3)


def _best_clean_circle(geo: dict[str, Any]) -> dict[str, Any] | None:
    """Return highest-quality clean visible circle (`r_norm >= 0.13`, `strength >= 0.56`)."""
    circles = geo.get("circles_detected") or geo.get("circles") or []
    best: dict[str, Any] | None = None
    best_rank = -1.0
    for c in circles:
        if not isinstance(c, dict):
            continue
        r_norm = float(c.get("r_norm", c.get("radius_norm", c.get("r", 0.0))) or 0.0)
        strength = float(c.get("strength", c.get("score", c.get("conf", 0.0))) or 0.0)
        if r_norm < 0.13 or strength < 0.56:
            continue
        cx = float(c.get("cx", c.get("x", 0.5)) or 0.5)
        cy = float(c.get("cy", c.get("y", 0.5)) or 0.5)
        center_bias = max(0.0, 1.0 - 0.35 * math.hypot(cx - 0.5, cy - 0.5))
        rank = strength * 0.75 + min(0.40, r_norm) * 0.40 + center_bias * 0.15
        if rank > best_rank:
            best_rank = rank
            best = {
                "cx": round(cx, 4),
                "cy": round(cy, 4),
                "r_norm": round(r_norm, 4),
                "strength": round(strength, 4),
            }
    return best


def _extract_shape_center_and_size(
    rec: dict[str, Any],
    geo: dict[str, Any],
    side: str,
    box: dict[str, Any] | None,
) -> tuple[float, float, float]:
    """Extract normalized `(cx, cy, size_norm)` for non-circle shapes."""
    cx = geo.get("cx")
    cy = geo.get("cy")
    if cx is None or cy is None:
        et = _get_eye_trace_xy(rec, side)
        if et is not None:
            cx, cy = et
        elif box is not None and "cx" in box and "cy" in box:
            cx, cy = float(box["cx"]), float(box["cy"])
        else:
            cx, cy = 0.5, 0.5

    size_norm = geo.get("scale_norm", geo.get("size_norm"))
    if size_norm is None:
        if box is not None and ("w" in box or "h" in box):
            size_norm = max(float(box.get("w", 0.25)), float(box.get("h", 0.25)), 0.05)
        else:
            size_norm = 0.35
    return (float(cx), float(cy), max(0.05, float(size_norm)))


def _angle_diff_deg(a_deg: float, b_deg: float) -> float:
    diff = abs(float(a_deg) - float(b_deg)) % 180.0
    return min(diff, 180.0 - diff)


def _get_camera_angle(rec: dict[str, Any]) -> str:
    cin = rec.get("cinematography") or {}
    ang = str((cin.get("camera_angle") if isinstance(cin, dict) else None) or rec.get("camera_angle") or "").strip().lower()
    if ang:
        return ang
    txt = f"{rec.get('tag', '')} {rec.get('note', '')}".lower()
    if "underbody" in txt:
        return "underbody_up"
    if "top_down" in txt or "top-down" in txt or "overhead" in txt:
        return "top_down"
    if "low_angle" in txt or "low angle" in txt:
        return "low_angle"
    if "high_angle" in txt or "high angle" in txt:
        return "high_angle"
    return ""


def _camera_angle_adjustment(a: dict[str, Any], b: dict[str, Any]) -> tuple[float, str]:
    ang_a = _get_camera_angle(a)
    ang_b = _get_camera_angle(b)
    if not ang_a or not ang_b:
        return (0.0, "unknown")
    if ang_a == ang_b:
        return (0.06, f"matched:{ang_a}")
    if (ang_a == "underbody_up" and ang_b == "top_down") or (ang_a == "top_down" and ang_b == "underbody_up"):
        return (-0.28, f"harsh_clash:{ang_a}->{ang_b}")
    if (ang_a in LOW_ANGLE_SET and ang_b in HIGH_ANGLE_SET) or (ang_a in HIGH_ANGLE_SET and ang_b in LOW_ANGLE_SET):
        return (-0.18, f"angle_clash:{ang_a}->{ang_b}")
    return (0.02, f"compatible:{ang_a}->{ang_b}")


def _hex_to_rgb01(hex_str: str) -> tuple[float, float, float] | None:
    s = str(hex_str or "").strip()
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", s):
        return None
    r = int(s[1:3], 16) / 255.0
    g = int(s[3:5], 16) / 255.0
    b = int(s[5:7], 16) / 255.0
    return (r, g, b)


def _srgb_to_lab(hex_str: str) -> tuple[float, float, float] | None:
    """Convert `#RRGGBB` sRGB color to CIE L*a*b* (D65 illuminant) in pure math."""
    rgb = _hex_to_rgb01(hex_str)
    if rgb is None:
        return None

    def _lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = _lin(rgb[0]), _lin(rgb[1]), _lin(rgb[2])
    x = (0.4124564 * r + 0.3575761 * g + 0.1804375 * b) / 0.95047
    y = (0.2126729 * r + 0.7151522 * g + 0.0721750 * b) / 1.00000
    z = (0.0193339 * r + 0.1191920 * g + 0.9503041 * b) / 1.08883

    def _f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)

    fx, fy, fz = _f(x), _f(y), _f(z)
    L = 116.0 * fy - 16.0
    a_val = 500.0 * (fx - fy)
    b_val = 200.0 * (fy - fz)
    return (L, a_val, b_val)


def _cielab_delta_e(hex_a: str, hex_b: str) -> float | None:
    lab_a = _srgb_to_lab(hex_a)
    lab_b = _srgb_to_lab(hex_b)
    if lab_a is None or lab_b is None:
        return None
    return math.sqrt(
        (lab_a[0] - lab_b[0]) ** 2
        + (lab_a[1] - lab_b[1]) ** 2
        + (lab_a[2] - lab_b[2]) ** 2
    )


def _infer_color_temperature(rec: dict[str, Any], primary_hex: str) -> str:
    ct = str(rec.get("color_temperature") or "").strip().lower()
    if ct:
        return ct
    lab = _srgb_to_lab(primary_hex)
    if lab is None:
        return "neutral"
    _, a_val, b_val = lab
    if b_val > 7.0 or (a_val > 8.0 and b_val > 0.0):
        return "warm"
    if b_val < -7.0:
        return "cool"
    return "neutral"


def _get_lighting_tokens(rec: dict[str, Any]) -> set[str]:
    lt = rec.get("lighting_and_time")
    tokens: set[str] = set()
    if isinstance(lt, str):
        for part in re.split(r"[\s,;/|]+", lt.lower()):
            if part:
                tokens.add(part)
    elif isinstance(lt, dict):
        for v in lt.values():
            if isinstance(v, str):
                for part in re.split(r"[\s,;/|]+", v.lower()):
                    if part:
                        tokens.add(part)
    if not tokens:
        br = float(rec.get("brightness_score", 120.0) or 120.0)
        if br >= 145.0:
            tokens.add("high_key_bright")
        elif br <= 85.0:
            tokens.add("low_key_moody")
    return tokens


def _classify_lighting_polarity(tokens: set[str], brightness: float) -> str:
    joined = " ".join(tokens)
    has_bright = any(k in joined for k in ("outdoor", "daylight", "high_key", "bright", "sunlight"))
    has_moody = any(k in joined for k in ("indoor_moody", "low_key", "moody", "night", "dark"))
    if has_bright and not has_moody:
        return "bright_day"
    if has_moody and not has_bright:
        return "moody_low"
    if brightness >= 150.0:
        return "bright_day"
    if brightness <= 85.0:
        return "moody_low"
    return "balanced"


def _extract_motion_physics(rec: dict[str, Any], side: str) -> tuple[str, float]:
    mp = rec.get("motion_physics")
    if not isinstance(mp, dict):
        return ("", 0.0)
    val = mp.get(side)
    if isinstance(val, str):
        cls_name = val.strip().lower()
        conf = float(mp.get(f"{side}_conf", mp.get("confidence", 0.75)) or 0.75)
        return (cls_name, conf)
    if isinstance(val, dict):
        cls_name = str(val.get("class") or val.get("type") or val.get("label") or "").strip().lower()
        conf = float(val.get("conf", val.get("confidence", val.get("score", 0.75))) or 0.75)
        return (cls_name, conf)
    return ("", 0.0)


def _select_diverse_edges(
    candidates: list[dict[str, Any]],
    max_edges: int,
    bucket_fn: Any = None,
) -> list[dict[str, Any]]:
    """Select top `max_edges` with per-clip and optional per-bucket diversity caps."""
    if not candidates or max_edges <= 0:
        return []
    ordered = sorted(candidates, key=lambda x: (-float(x["pair_score"]), x["clip_a"], x["clip_b"]))
    chosen: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str]] = set()
    cnt_a: dict[str, int] = {}
    cnt_b: dict[str, int] = {}
    cnt_bucket: dict[str, int] = {}

    cap_a = max(2, min(4, max_edges // 15 + 2))
    cap_b = max(2, min(4, max_edges // 15 + 2))
    cap_bucket = max(8, max_edges // 3) if bucket_fn is not None else max_edges

    # Pass 1: strict diversity
    for edge in ordered:
        pair = (edge["clip_a"], edge["clip_b"])
        if pair in seen_pairs:
            continue
        if cnt_a.get(pair[0], 0) >= cap_a or cnt_b.get(pair[1], 0) >= cap_b:
            continue
        bkey = str(bucket_fn(edge)) if bucket_fn is not None else ""
        if bucket_fn is not None and cnt_bucket.get(bkey, 0) >= cap_bucket:
            continue
        seen_pairs.add(pair)
        cnt_a[pair[0]] = cnt_a.get(pair[0], 0) + 1
        cnt_b[pair[1]] = cnt_b.get(pair[1], 0) + 1
        if bucket_fn is not None:
            cnt_bucket[bkey] = cnt_bucket.get(bkey, 0) + 1
        chosen.append(edge)
        if len(chosen) >= max_edges:
            return chosen

    # Pass 2: backfill up to max_edges while preventing single-clip domination
    relaxed_cap = cap_a + 3
    for edge in ordered:
        if len(chosen) >= max_edges:
            break
        pair = (edge["clip_a"], edge["clip_b"])
        if pair in seen_pairs:
            continue
        if cnt_a.get(pair[0], 0) >= relaxed_cap or cnt_b.get(pair[1], 0) >= relaxed_cap:
            continue
        seen_pairs.add(pair)
        cnt_a[pair[0]] = cnt_a.get(pair[0], 0) + 1
        cnt_b[pair[1]] = cnt_b.get(pair[1], 0) + 1
        chosen.append(edge)

    return chosen


def _make_edge(
    axis: str,
    match_type: str,
    a: dict[str, Any],
    b: dict[str, Any],
    pair_score: float,
    suggested_canonical_fx: str,
    suggested_transition: str,
    details: dict[str, Any],
) -> dict[str, Any]:
    return {
        "axis": axis,
        "match_type": match_type,
        "clip_a": a["id"],
        "clip_b": b["id"],
        "clip_a_path": a.get("path", ""),
        "clip_b_path": b.get("path", ""),
        "source_file_a": a.get("source_file", ""),
        "source_file_b": b.get("source_file", ""),
        "cross_source_file": _is_cross_source(a, b),
        "media_pair": _media_pair_str(a, b),
        "pair_score": round(max(0.0, min(1.0, pair_score)), 4),
        "suggested_canonical_fx": suggested_canonical_fx,
        "suggested_transition": suggested_transition,
        "details": details,
    }


def _discover_cross_object_shape_matches(
    assets: list[dict[str, Any]],
    dom_exit: list[tuple[str, str, dict[str, Any] | None]],
    dom_entry: list[tuple[str, str, dict[str, Any] | None]],
) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    n = len(assets)
    for i in range(n):
        a = assets[i]
        geo_a = a.get("geometry_exit")
        if not isinstance(geo_a, dict) or not geo_a:
            continue
        lbl_a, grp_a, box_a = dom_exit[i]
        if not grp_a:
            continue
        circ_a = _best_clean_circle(geo_a)
        shape_a = str(geo_a.get("dominant_shape") or "").strip().lower()
        sym_a = float(geo_a.get("symmetry_score", 0.0) or 0.0)

        for j in range(n):
            if i == j:
                continue
            b = assets[j]
            if _is_photo_pair(a, b) or not _is_cross_source(a, b):
                continue
            geo_b = b.get("geometry_entry")
            if not isinstance(geo_b, dict) or not geo_b:
                continue
            lbl_b, grp_b, box_b = dom_entry[j]
            if not grp_b or grp_a == grp_b:
                continue

            circ_b = _best_clean_circle(geo_b)
            shape_b = str(geo_b.get("dominant_shape") or "").strip().lower()
            sym_b = float(geo_b.get("symmetry_score", 0.0) or 0.0)
            ar_a, pose_a, role_a = _aspect_from_record(a, geo_a, "exit", box_a)
            ar_b, pose_b, role_b = _aspect_from_record(b, geo_b, "entry", box_b)
            ar_ok, ar_diff = _aspect_diff_ok(ar_a, ar_b, max_diff=0.15)
            if not ar_ok or role_a != role_b:
                continue
            if (pose_a == "front_rear" and pose_b == "side_profile") or (pose_a == "side_profile" and pose_b == "front_rear"):
                continue
            eye_dist = _eye_trace_distance(a, b, strict=False)
            vid_bonus = 0.08 if (a.get("media_type") == "video" and b.get("media_type") == "video") else 0.0
            spec_bonus = 0.06 if (grp_a not in GENERIC_OBJECT_GROUPS and grp_b not in GENERIC_OBJECT_GROUPS) else -0.08

            # Priority 1: Precision circle -> circle geometric match
            if circ_a is not None and circ_b is not None and (
                shape_a == "circle" or shape_b == "circle" or (circ_a["strength"] >= 0.50 and circ_b["strength"] >= 0.50)
            ):
                ra, rb = circ_a["r_norm"], circ_b["r_norm"]
                sc_ratio = max(ra, rb) / max(1e-4, min(ra, rb))
                if sc_ratio > 3.2:
                    continue

                dx = circ_a["cx"] - circ_b["cx"]
                dy = circ_a["cy"] - circ_b["cy"]
                center_dist = math.hypot(dx, dy)
                if center_dist > 0.45:
                    continue

                # Scale precision: 1.0-1.6 ranks highest; > 2.2 heavily penalized
                if sc_ratio <= 1.6:
                    scale_score = 1.0 - (sc_ratio - 1.0) * 0.12
                elif sc_ratio <= 2.2:
                    scale_score = 0.928 - (sc_ratio - 1.6) * 0.45
                else:
                    scale_score = max(0.0, 0.65 - (sc_ratio - 2.2) * 0.65)

                pos_score = max(0.0, 1.0 - center_dist * 1.8)
                strength_score = 0.5 * (circ_a["strength"] + circ_b["strength"])
                sym_score = 0.5 * (sym_a + sym_b)
                both_dom_circle = 0.08 if (shape_a == "circle" and shape_b == "circle") else 0.0
                eye_bonus = max(0.0, 0.08 * (1.0 - min(1.0, (eye_dist if eye_dist is not None else 0.3) / 0.25)))

                score = (
                    0.28 * scale_score
                    + 0.24 * pos_score
                    + 0.22 * strength_score
                    + 0.10 * sym_score
                    + both_dom_circle
                    + eye_bonus
                    + vid_bonus
                    + spec_bonus
                )
                if sc_ratio > 2.2:
                    score -= 0.22

                if score < 0.46:
                    continue

                edges.append(
                    _make_edge(
                        axis="CROSS_OBJECT_SHAPE_MATCH",
                        match_type="CROSS_OBJECT_SHAPE_MATCH",
                        a=a,
                        b=b,
                        pair_score=score,
                        suggested_canonical_fx="fx.transition.object_anchored_match_cut",
                        suggested_transition="CrossZoom",
                        details={
                            "shape": "circle",
                            "label_a": lbl_a,
                            "label_b": lbl_b,
                            "group_a": grp_a,
                            "group_b": grp_b,
                            "dx": round(dx, 4),
                            "dy": round(dy, 4),
                            "scale_ratio": round(sc_ratio, 3),
                            "aspect_diff": ar_diff,
                            "perspective_compat": "matched",
                            "a_circle": circ_a,
                            "b_circle": circ_b,
                            "eye_trace_dist": eye_dist,
                            "symmetry_a": round(sym_a, 3),
                            "symmetry_b": round(sym_b, 3),
                        },
                    )
                )
                continue

            # Priority 2: Other matching geometric shapes
            if shape_a in ("vertical_cylinder", "rect_frame", "diagonal_line") and shape_a == shape_b:
                angle_diff: float | None = None
                if shape_a == "diagonal_line":
                    ang_a = geo_a.get("dominant_line_angle_deg")
                    ang_b = geo_b.get("dominant_line_angle_deg")
                    if ang_a is None or ang_b is None:
                        continue
                    angle_diff = _angle_diff_deg(float(ang_a), float(ang_b))
                    if angle_diff > 12.0:
                        continue

                cxa, cya, sa = _extract_shape_center_and_size(a, geo_a, "exit", box_a)
                cxb, cyb, sb = _extract_shape_center_and_size(b, geo_b, "entry", box_b)
                dx = cxa - cxb
                dy = cya - cyb
                center_dist = math.hypot(dx, dy)
                sc_ratio = max(sa, sb) / max(1e-4, min(sa, sb))
                if sc_ratio > 2.6 or center_dist > 0.45:
                    continue

                pos_score = max(0.0, 1.0 - center_dist * 1.6)
                scale_score = max(0.0, 1.0 - max(0.0, sc_ratio - 1.0) * 0.45)
                sym_score = 0.5 * (sym_a + sym_b)
                ang_bonus = (0.10 * (1.0 - angle_diff / 12.0)) if angle_diff is not None else 0.05
                eye_bonus = max(0.0, 0.06 * (1.0 - min(1.0, (eye_dist if eye_dist is not None else 0.3) / 0.25)))

                score = (
                    0.30 * pos_score
                    + 0.25 * scale_score
                    + 0.16 * sym_score
                    + ang_bonus
                    + eye_bonus
                    + vid_bonus
                    + spec_bonus
                )
                if score < 0.44:
                    continue

                edges.append(
                    _make_edge(
                        axis="CROSS_OBJECT_SHAPE_MATCH",
                        match_type="CROSS_OBJECT_SHAPE_MATCH",
                        a=a,
                        b=b,
                        pair_score=score,
                        suggested_canonical_fx="fx.transition.object_anchored_match_cut",
                        suggested_transition="CrossZoom",
                        details={
                            "shape": shape_a,
                            "label_a": lbl_a,
                            "label_b": lbl_b,
                            "group_a": grp_a,
                            "group_b": grp_b,
                            "dx": round(dx, 4),
                            "dy": round(dy, 4),
                            "scale_ratio": round(sc_ratio, 3),
                            "a_circle": circ_a,
                            "b_circle": circ_b,
                            "angle_diff_deg": round(angle_diff, 2) if angle_diff is not None else None,
                            "eye_trace_dist": eye_dist,
                            "symmetry_a": round(sym_a, 3),
                            "symmetry_b": round(sym_b, 3),
                        },
                    )
                )
    return edges


def _discover_action_physics_matches(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    n = len(assets)
    for i in range(n):
        a = assets[i]
        phys_a, conf_a = _extract_motion_physics(a, "exit")
        if phys_a not in ACTIVE_MOTION_PHYSICS:
            continue
        for j in range(n):
            if i == j:
                continue
            b = assets[j]
            if _is_photo_pair(a, b):
                continue
            phys_b, conf_b = _extract_motion_physics(b, "entry")
            if phys_b != phys_a:
                continue

            cross_src = _is_cross_source(a, b)
            diff_src_bonus = 0.24 if cross_src else 0.0
            vid_bonus = 0.12 if (a.get("media_type") == "video" and b.get("media_type") == "video") else 0.0
            eye_dist = _eye_trace_distance(a, b, strict=False)
            eye_bonus = 0.06 * max(0.0, 1.0 - (eye_dist / 0.25)) if eye_dist is not None and eye_dist <= 0.25 else 0.0
            ang_adj, ang_note = _camera_angle_adjustment(a, b)
            conf_avg = 0.5 * (min(1.0, conf_a) + min(1.0, conf_b))

            score = 0.46 + 0.14 * conf_avg + diff_src_bonus + vid_bonus + eye_bonus + ang_adj
            if score < 0.48:
                continue

            canon_fx, tr_name = PHYSICS_FX_MAP.get(phys_a, ("fx.transition.whip_pan_blur", "DirectionalWarp"))
            edges.append(
                _make_edge(
                    axis="ACTION_PHYSICS_MATCH",
                    match_type="ACTION_PHYSICS_MATCH",
                    a=a,
                    b=b,
                    pair_score=score,
                    suggested_canonical_fx=canon_fx,
                    suggested_transition=tr_name,
                    details={
                        "physics_type": phys_a,
                        "conf_a": round(conf_a, 3),
                        "conf_b": round(conf_b, 3),
                        "eye_trace_dist": eye_dist,
                        "camera_angle_compat": ang_note,
                    },
                )
            )
    return edges


def _load_embeddings_npz(emb_path: Path) -> tuple[dict[str, int], np.ndarray, np.ndarray, str]:
    """Load `ids`, `entry_emb`, `exit_emb` cleanly with defensive L2 normalization."""
    if not emb_path.exists():
        return ({}, np.empty((0, 0), dtype=np.float32), np.empty((0, 0), dtype=np.float32), "missing_embeddings_npz")
    try:
        try:
            npz = np.load(str(emb_path), allow_pickle=False)
        except ValueError:
            npz = np.load(str(emb_path), allow_pickle=True)
    except Exception as exc:
        return ({}, np.empty((0, 0), dtype=np.float32), np.empty((0, 0), dtype=np.float32), f"load_error:{type(exc).__name__}")

    with npz:
        for req_key in ("ids", "entry_emb", "exit_emb"):
            if req_key not in npz:
                return ({}, np.empty((0, 0), dtype=np.float32), np.empty((0, 0), dtype=np.float32), f"missing_key:{req_key}")
        raw_ids = npz["ids"]
        entry_emb = np.asarray(npz["entry_emb"], dtype=np.float32)
        exit_emb = np.asarray(npz["exit_emb"], dtype=np.float32)

    if entry_emb.ndim != 2 or exit_emb.ndim != 2 or len(raw_ids) != entry_emb.shape[0] or len(raw_ids) != exit_emb.shape[0]:
        return ({}, np.empty((0, 0), dtype=np.float32), np.empty((0, 0), dtype=np.float32), "shape_mismatch")

    id_to_idx: dict[str, int] = {}
    for idx, rid in enumerate(raw_ids):
        sid = rid.decode("utf-8") if isinstance(rid, (bytes, np.bytes_)) else str(rid)
        id_to_idx[sid] = idx

    entry_norms = np.maximum(np.linalg.norm(entry_emb, axis=1, keepdims=True), 1e-8)
    exit_norms = np.maximum(np.linalg.norm(exit_emb, axis=1, keepdims=True), 1e-8)
    entry_emb = entry_emb / entry_norms
    exit_emb = exit_emb / exit_norms
    return (id_to_idx, entry_emb, exit_emb, "loaded")


def _discover_silhouette_dinov2_matches(
    assets: list[dict[str, Any]],
    embeddings_path: Path,
    dom_exit: list[tuple[str, str, dict[str, Any] | None]],
    dom_entry: list[tuple[str, str, dict[str, Any] | None]],
) -> tuple[list[dict[str, Any]], str]:
    id_to_idx, entry_all, exit_all, status = _load_embeddings_npz(embeddings_path)
    if status != "loaded":
        return ([], status)

    aligned_asset_indices: list[int] = []
    emb_indices: list[int] = []
    for idx, a in enumerate(assets):
        ei = id_to_idx.get(a["id"])
        if ei is not None:
            aligned_asset_indices.append(idx)
            emb_indices.append(ei)

    if len(aligned_asset_indices) < 2:
        return ([], "insufficient_aligned_embeddings")

    sub_exit = exit_all[emb_indices]
    sub_entry = entry_all[emb_indices]
    sim_matrix = sub_exit @ sub_entry.T

    cand_rows, cand_cols = np.where(sim_matrix >= 0.72)
    edges: list[dict[str, Any]] = []
    for r, c in zip(cand_rows.tolist(), cand_cols.tolist()):
        i = aligned_asset_indices[r]
        j = aligned_asset_indices[c]
        if i == j:
            continue
        a = assets[i]
        b = assets[j]
        if _is_photo_pair(a, b) or not _is_cross_source(a, b):
            continue

        lbl_a, grp_a, _ = dom_exit[i]
        lbl_b, grp_b, _ = dom_entry[j]
        if not grp_a or not grp_b or grp_a == grp_b:
            continue

        cos_sim = float(sim_matrix[r, c])
        eye_dist = _eye_trace_distance(a, b, strict=False)
        vid_bonus = 0.12 if (a.get("media_type") == "video" and b.get("media_type") == "video") else 0.0
        eye_bonus = 0.08 * max(0.0, 1.0 - (eye_dist / 0.25)) if eye_dist is not None and eye_dist <= 0.25 else 0.0
        spec_bonus = 0.05 if (grp_a not in GENERIC_OBJECT_GROUPS and grp_b not in GENERIC_OBJECT_GROUPS) else 0.0
        score = 0.75 * cos_sim + vid_bonus + eye_bonus + spec_bonus

        is_zoom = cos_sim >= 0.84 or ("zoom" in str(a.get("exit_motion", ""))) or ("zoom" in str(b.get("entry_motion", "")))
        canon_fx = "fx.transition.zoom_through" if is_zoom else "fx.transition.cross_dissolve"
        tr_name = "CrossZoom" if is_zoom else "CrossDissolve"

        edges.append(
            _make_edge(
                axis="SILHOUETTE_DINOV2_MATCH",
                match_type="SILHOUETTE_DINOV2_MATCH",
                a=a,
                b=b,
                pair_score=score,
                suggested_canonical_fx=canon_fx,
                suggested_transition=tr_name,
                details={
                    "cosine_sim": round(cos_sim, 4),
                    "label_a": lbl_a,
                    "label_b": lbl_b,
                    "group_a": grp_a,
                    "group_b": grp_b,
                    "eye_trace_dist": eye_dist,
                },
            )
        )
    return (edges, "loaded")


def _discover_light_and_time_bridges(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    n = len(assets)

    # Precompute light/color metadata once per asset
    meta_cache: list[tuple[str, float | None, str, str, set[str]]] = []
    for a in assets:
        hex_list = a.get("dominant_hex") or []
        phex = str(hex_list[0]) if hex_list else ""
        br = float(a.get("brightness_score", 120.0) or 120.0)
        lt_tokens = _get_lighting_tokens(a)
        polarity = _classify_lighting_polarity(lt_tokens, br)
        temp = _infer_color_temperature(a, phex)
        meta_cache.append((phex, br, polarity, temp, lt_tokens))

    for i in range(n):
        a = assets[i]
        hex_a, br_a, pol_a, temp_a, tok_a = meta_cache[i]
        if not hex_a:
            continue
        for j in range(n):
            if i == j:
                continue
            b = assets[j]
            if _is_photo_pair(a, b):
                continue
            hex_b, br_b, pol_b, temp_b, tok_b = meta_cache[j]
            if not hex_b:
                continue

            eye_dist = _eye_trace_distance(a, b, strict=False)
            if eye_dist is None or eye_dist > 0.25:
                continue

            delta_e = _cielab_delta_e(hex_a, hex_b)
            if delta_e is None:
                continue

            is_contrast_bridge = (pol_a == "bright_day" and pol_b == "moody_low") or (
                pol_a == "moody_low" and pol_b == "bright_day"
            )
            is_color_harmony = delta_e <= 14.0 and temp_a == temp_b

            if not (is_contrast_bridge or is_color_harmony):
                continue

            cross_src = _is_cross_source(a, b)
            diff_src_bonus = 0.22 if cross_src else 0.0
            vid_bonus = 0.12 if (a.get("media_type") == "video" and b.get("media_type") == "video") else 0.0
            eye_score = 1.0 - (eye_dist / 0.25)

            if is_contrast_bridge and is_color_harmony:
                bridge_mode = "contrast_and_color_harmony"
                mode_score = 0.56 + 0.12 * max(0.0, 1.0 - delta_e / 14.0)
                canon_fx = "fx.color.halation_glow"
                tr_name = "FilmBurn"
            elif is_contrast_bridge:
                bridge_mode = "lighting_time_contrast"
                br_diff = abs((br_a or 120.0) - (br_b or 120.0))
                mode_score = 0.44 + 0.14 * min(1.0, br_diff / 90.0)
                canon_fx = "fx.transition.luma_fade"
                tr_name = "luma"
            else:
                bridge_mode = "color_harmony_temp"
                mode_score = 0.42 + 0.18 * max(0.0, 1.0 - delta_e / 14.0)
                canon_fx = "fx.color.halation_glow"
                tr_name = "FilmBurn"

            score = mode_score + 0.12 * eye_score + diff_src_bonus + vid_bonus
            if score < 0.50:
                continue

            edges.append(
                _make_edge(
                    axis="LIGHT_AND_TIME_BRIDGE",
                    match_type="LIGHT_AND_TIME_BRIDGE",
                    a=a,
                    b=b,
                    pair_score=score,
                    suggested_canonical_fx=canon_fx,
                    suggested_transition=tr_name,
                    details={
                        "bridge_mode": bridge_mode,
                        "delta_e": round(delta_e, 2),
                        "hex_a": hex_a,
                        "hex_b": hex_b,
                        "color_temp_a": temp_a,
                        "color_temp_b": temp_b,
                        "polarity_a": pol_a,
                        "polarity_b": pol_b,
                        "lighting_tokens_a": sorted(tok_a),
                        "lighting_tokens_b": sorted(tok_b),
                        "eye_trace_dist": eye_dist,
                    },
                )
            )
    return edges


def _discover_object_anchored_and_camera(assets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    edges: list[dict[str, Any]] = []
    n = len(assets)
    for i in range(n):
        a = assets[i]
        ex_objs = [
            o for o in (a.get("exit_objects") or [])
            if float(o.get("conf", 0.0)) >= 0.20 and 0.025 <= float(o.get("area_ratio", 0.0)) <= 0.85
        ]
        em_a = str(a.get("exit_motion") or "static").strip().lower()

        for j in range(n):
            if i == j:
                continue
            b = assets[j]
            if _is_photo_pair(a, b):
                continue

            cross_src = _is_cross_source(a, b)
            diff_src_bonus = 0.22 if cross_src else 0.0
            vid_bonus = 0.12 if (a.get("media_type") == "video" and b.get("media_type") == "video") else 0.0
            ang_adj, ang_note = _camera_angle_adjustment(a, b)
            eye_dist = _eye_trace_distance(a, b, strict=False)
            eye_bonus = 0.05 * max(0.0, 1.0 - (eye_dist / 0.25)) if eye_dist is not None and eye_dist <= 0.25 else 0.0

            # 1. Shared same-concept object match
            en_objs = [
                o for o in (b.get("entry_objects") or [])
                if float(o.get("conf", 0.0)) >= 0.20 and 0.025 <= float(o.get("area_ratio", 0.0)) <= 0.85
            ]
            best_obj_match: dict[str, Any] | None = None
            best_obj_score = 0.0
            for oa in ex_objs:
                ar_a = (float(oa.get("w", 0.5)) * 9.0) / max(0.01, float(oa.get("h", 0.5)) * 16.0)
                for ob in en_objs:
                    ga, gb = _canon_group(oa.get("label", "")), _canon_group(ob.get("label", ""))
                    if not ga or ga != gb:
                        continue
                    ar_b = (float(ob.get("w", 0.5)) * 9.0) / max(0.01, float(ob.get("h", 0.5)) * 16.0)
                    ar_ok, ar_diff = _aspect_diff_ok(ar_a, ar_b, max_diff=0.15)
                    if not ar_ok or "clash" in ang_note:
                        continue
                    dist = math.hypot(float(oa["cx"]) - float(ob["cx"]), float(oa["cy"]) - float(ob["cy"]))
                    sc_ratio = max(float(oa["w"]), float(ob["w"]), 0.01) / max(0.01, min(float(oa["w"]), float(ob["w"])))
                    pos_score = max(0.0, 1.0 - dist * 1.35)
                    sz_score = max(0.0, 1.0 - max(0.0, sc_ratio - 1.0) * 0.4)
                    conf_score = 0.5 * (float(oa["conf"]) + float(ob["conf"]))
                    spec_bonus = 0.14 if ga not in GENERIC_OBJECT_GROUPS else 0.0
                    s = (
                        conf_score * 0.40
                        + pos_score * 0.25
                        + sz_score * 0.20
                        + diff_src_bonus
                        + vid_bonus
                        + spec_bonus
                        + ang_adj
                        + eye_bonus
                    )
                    if s > best_obj_score:
                        best_obj_score = s
                        best_obj_match = {
                            "label": oa["label"] if oa["label"] == ob["label"] else ga.replace("_", " "),
                            "group": ga,
                            "center_dist": round(dist, 3),
                            "scale_ratio": round(sc_ratio, 2),
                            "aspect_diff": ar_diff,
                            "camera_angle_compat": ang_note,
                            "eye_trace_dist": eye_dist,
                        }

            if best_obj_match is not None and best_obj_score >= 0.45:
                edges.append(
                    _make_edge(
                        axis="OBJECT_ANCHORED_AND_CAMERA",
                        match_type="OBJECT_ANCHORED",
                        a=a,
                        b=b,
                        pair_score=best_obj_score,
                        suggested_canonical_fx="fx.transition.object_anchored_match_cut",
                        suggested_transition="ObjectAnchoredMatchCut",
                        details=best_obj_match,
                    )
                )

            # 2. Non-static matching camera momentum (camera-angle aware)
            em_b = str(b.get("entry_motion") or "static").strip().lower()
            if em_a not in ("static", "handheld", "") and em_a == em_b:
                cam_score = 0.58 + diff_src_bonus + vid_bonus + ang_adj + eye_bonus
                if cam_score >= 0.45:
                    edges.append(
                        _make_edge(
                            axis="OBJECT_ANCHORED_AND_CAMERA",
                            match_type="CAMERA_MOMENTUM",
                            a=a,
                            b=b,
                            pair_score=cam_score,
                            suggested_canonical_fx="fx.transition.zoom_through" if "zoom" in em_a else "fx.transition.whip_pan_blur",
                            suggested_transition=CAMERA_TR_MAP.get(em_a, "CrossWarp"),
                            details={
                                "exit_motion": em_a,
                                "entry_motion": em_b,
                                "camera_angle_compat": ang_note,
                                "eye_trace_dist": eye_dist,
                            },
                        )
                    )
    return edges


def _build_top_creative_edges(axes_dict: dict[str, list[dict[str, Any]]], limit: int) -> list[dict[str, Any]]:
    """Merge, deduplicate by `(clip_a, clip_b)`, and rank across the 4 new creative axes."""
    best_by_pair: dict[tuple[str, str], dict[str, Any]] = {}
    axes_by_pair: dict[tuple[str, str], list[str]] = {}

    for ax in CREATIVE_AXES:
        for edge in axes_dict.get(ax, []):
            pair = (edge["clip_a"], edge["clip_b"])
            axes_by_pair.setdefault(pair, [])
            if ax not in axes_by_pair[pair]:
                axes_by_pair[pair].append(ax)
            prev = best_by_pair.get(pair)
            if prev is None or float(edge["pair_score"]) > float(prev["pair_score"]):
                best_by_pair[pair] = dict(edge)

    merged: list[dict[str, Any]] = []
    for pair, edge in best_by_pair.items():
        matched_axes = axes_by_pair[pair]
        if len(matched_axes) > 1:
            edge["pair_score"] = round(min(1.0, float(edge["pair_score"]) + 0.04 * (len(matched_axes) - 1)), 4)
        edge["matched_axes"] = matched_axes
        merged.append(edge)

    return _select_diverse_edges(merged, max_edges=limit, bucket_fn=lambda e: e["axis"])


def build_creative_match_graph(
    intel_path: Path,
    embeddings_path: Path | None = None,
    output_path: Path | None = None,
    max_per_axis: int = 60,
) -> dict[str, Any]:
    """Build `CREATIVE_MATCH_GRAPH.json` from `ASSET_INTELLIGENCE.json` and optional `asset_embeddings.npz`."""
    intel_p = Path(intel_path)
    if not intel_p.exists():
        raise FileNotFoundError(f"Asset intelligence file not found: {intel_p}")

    emb_p = Path(embeddings_path) if embeddings_path is not None else (intel_p.parent / "asset_embeddings.npz")
    out_p = Path(output_path) if output_path is not None else (intel_p.parent / "CREATIVE_MATCH_GRAPH.json")

    intel_data = json.loads(intel_p.read_text(encoding="utf-8-sig"))
    assets: list[dict[str, Any]] = [a for a in (intel_data.get("assets") or []) if isinstance(a, dict) and a.get("id")]

    dom_exit = [_get_dominant_object(a, "exit") for a in assets]
    dom_entry = [_get_dominant_object(a, "entry") for a in assets]

    raw_shape = _discover_cross_object_shape_matches(assets, dom_exit, dom_entry)
    raw_physics = _discover_action_physics_matches(assets)
    raw_dinov2, dinov2_status = _discover_silhouette_dinov2_matches(assets, emb_p, dom_exit, dom_entry)
    raw_light = _discover_light_and_time_bridges(assets)
    raw_obj_cam = _discover_object_anchored_and_camera(assets)

    axes: dict[str, list[dict[str, Any]]] = {
        "CROSS_OBJECT_SHAPE_MATCH": _select_diverse_edges(
            raw_shape, max_per_axis, bucket_fn=lambda e: (e.get("details") or {}).get("shape", "")
        ),
        "ACTION_PHYSICS_MATCH": _select_diverse_edges(
            raw_physics, max_per_axis, bucket_fn=lambda e: (e.get("details") or {}).get("physics_type", "")
        ),
        "SILHOUETTE_DINOV2_MATCH": _select_diverse_edges(
            raw_dinov2,
            max_per_axis,
            bucket_fn=lambda e: f"{(e.get('details') or {}).get('group_a', '')}->{(e.get('details') or {}).get('group_b', '')}",
        ),
        "LIGHT_AND_TIME_BRIDGE": _select_diverse_edges(
            raw_light, max_per_axis, bucket_fn=lambda e: (e.get("details") or {}).get("bridge_mode", "")
        ),
        "OBJECT_ANCHORED_AND_CAMERA": (
            _select_diverse_edges(
                [e for e in raw_obj_cam if e.get("match_type") == "OBJECT_ANCHORED"],
                max(1, max_per_axis // 2),
                bucket_fn=lambda e: (e.get("details") or {}).get("group", ""),
            )
            + _select_diverse_edges(
                [e for e in raw_obj_cam if e.get("match_type") == "CAMERA_MOMENTUM"],
                max(1, max_per_axis - max_per_axis // 2),
                bucket_fn=lambda e: (e.get("details") or {}).get("exit_motion", ""),
            )
        ),
    }

    top_creative = _build_top_creative_edges(axes, limit=max_per_axis)

    unique_clips_all: set[str] = set()
    unique_clips_per_axis: dict[str, int] = {}
    cross_file_counts: dict[str, int] = {}
    for ax in AXIS_NAMES:
        ax_edges = axes[ax]
        ax_clips: set[str] = set()
        for e in ax_edges:
            ax_clips.add(e["clip_a"])
            ax_clips.add(e["clip_b"])
            unique_clips_all.add(e["clip_a"])
            unique_clips_all.add(e["clip_b"])
        unique_clips_per_axis[ax] = len(ax_clips)
        cross_file_counts[ax] = sum(1 for e in ax_edges if e.get("cross_source_file"))

    payload: dict[str, Any] = {
        "schema_version": SCHEMA_VERSION,
        "project_id": intel_data.get("project_id", "generic"),
        "intel_path": str(intel_p).replace("\\", "/"),
        "embeddings_path": str(emb_p).replace("\\", "/") if emb_p.exists() else None,
        "total_assets": len(assets),
        "max_per_axis": max_per_axis,
        "summary": {
            "axes_counts": {ax: len(axes[ax]) for ax in AXIS_NAMES},
            "raw_candidate_counts": {
                "CROSS_OBJECT_SHAPE_MATCH": len(raw_shape),
                "ACTION_PHYSICS_MATCH": len(raw_physics),
                "SILHOUETTE_DINOV2_MATCH": len(raw_dinov2),
                "LIGHT_AND_TIME_BRIDGE": len(raw_light),
                "OBJECT_ANCHORED_AND_CAMERA": len(raw_obj_cam),
            },
            "cross_file_pair_counts": cross_file_counts,
            "unique_clips_covered": len(unique_clips_all),
            "unique_clips_covered_per_axis": unique_clips_per_axis,
            "top_creative_edges_count": len(top_creative),
            "dinov2_status": dinov2_status,
        },
        "axes": axes,
        "top_creative_edges": top_creative,
    }

    out_p.parent.mkdir(parents=True, exist_ok=True)
    out_p.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Layer-1 Project-Agnostic Creative Match-Cut Graph Engine (v4.6)"
    )
    ap.add_argument(
        "--intel",
        type=Path,
        required=True,
        help="Path to ASSET_INTELLIGENCE.json",
    )
    ap.add_argument(
        "--embeddings",
        type=Path,
        default=None,
        help="Optional path to asset_embeddings.npz (auto-detected beside --intel if omitted)",
    )
    ap.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output CREATIVE_MATCH_GRAPH.json path (beside --intel if omitted)",
    )
    ap.add_argument(
        "--max-per-axis",
        type=int,
        default=60,
        help="Maximum diverse edges exported per axis (default: 60)",
    )
    args = ap.parse_args()

    res = build_creative_match_graph(
        intel_path=args.intel,
        embeddings_path=args.embeddings,
        output_path=args.output,
        max_per_axis=args.max_per_axis,
    )
    print(json.dumps(res["summary"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
