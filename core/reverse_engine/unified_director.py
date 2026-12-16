#!/usr/bin/env python3
"""v7.0 FINAL Real Agency 5-Stage Production Pipeline (`unified_director.py`).

Operates inside `03_Production/projects/<PROJECT_NAME>/`:
- Stage 1 (`01_creative_brief.md` + `01_storyboard.json`): Intentional story arc reading
  `story_card.short_story` + `clean_text_zone`, REAL_MUSIC_FIRST (`HARD_LOOP_BAN` + Audiobox
  `CE/PQ` + Demucs `harmonic_share >= 0.35`), 100% Pro SFX Pairing (`sfx_pro_transitions/`).
  Pauses at Human Gate unless `--auto-approve` or `--resume-approved` is passed.
- Stage 2 (`02_rough_cut.mp4` + `02_rough_timeline.json`): Beat-locked rough cut before heavy VFX.
- Stage 3 (`03_visual_master.mp4` + `03_visual_sheet.jpg`): GLSL + smooth full-frame Finale blur
  + Chromium RTL captions locked inside per-shot `clean_text_zone` + 5x3 Contact Sheet.
- Stage 4 (`04_FINAL_MASTER.mp4` + `04_audio_mix_report.json`): Punchy transition mix
  (`normalize=0`, -4.5dB micro-ducking) + Acoustic SFX Audibility Gate (`sfx_delta_db >= +1.5dB`).
- Stage 5 (`05_qc_signoff.json` + `*_credits.txt`): Full QC signoff & `PRODUCTION_HISTORY.json` commit.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

RE_DIR = Path(__file__).absolute().parent
TEMPLATES_DIR = RE_DIR.parent
for _p in (str(RE_DIR), str(TEMPLATES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from paths import resolve_project_root  # noqa: E402
ROOT = resolve_project_root(__file__)

import resource_governor  # noqa: E402
import visual_fx  # noqa: E402
from director_critic import critique_sequence  # noqa: E402
from engines.gl_shader_transitions import GLTransitionEngine, cubic_bezier_ease  # noqa: E402
from music_conductor import conduct_track  # noqa: E402

W, H, FPS = 1080, 1920, 30
DEFAULT_INTEL = ROOT / "01_Assets" / "Media_Catalog" / "00_Index" / "ASSET_INTELLIGENCE.json"
DEFAULT_AUDIO_CAT = ROOT / "01_Assets" / "audio_library" / "UNIFIED_AUDIO_CATALOG.json"
DEFAULT_HISTORY = ROOT / "09_AI_Editor" / "feedback" / "PRODUCTION_HISTORY.json"
DEFAULT_BRAND_CFG = ROOT / "00_Brand" / "brand_config.json"
DEFAULT_RUBRIC = ROOT / "09_AI_Editor" / "director_brain" / "DIRECTOR_RUBRIC.json"
DEFAULT_PROJECTS_ROOT = ROOT / "03_Production" / "projects"

DOMAIN_STORY_ARCS = {
    "automotive": {
        "COLD_OPEN_DROP": [
            ("HOOK", ("car_lift", "suspension_wheel", "car_bay")),
            ("ACTION_WORKSHOP", ("car_lift", "suspension_wheel", "engine_service")),
            ("DIAGNOSTIC_PRECISION", ("device_autool", "device_brake", "device_psi")),
            ("CRAFT_SERVICE", ("device_extractor", "engine_service", "suspension_wheel")),
        ],
        "STORY_BUILD_CLIMAX": [
            ("HOOK", ("car_lift", "engine_service", "car_bay")),
            ("DIAGNOSTIC_PRECISION", ("device_autool", "device_brake", "device_psi")),
            ("CRAFT_SERVICE", ("device_extractor", "engine_service", "suspension_wheel")),
            ("ACTION_WORKSHOP", ("suspension_wheel", "car_lift", "device_psi")),
        ],
        "DUAL_MATCH_SHOWCASE": [
            ("HOOK", ("suspension_wheel", "car_lift", "car_bay")),
            ("CONTINUITY_MOTION", ("car_lift", "suspension_wheel", "device_extractor")),
            ("DIAGNOSTIC_PRECISION", ("device_autool", "device_brake", "device_psi")),
            ("CRAFT_SERVICE", ("engine_service", "device_extractor", "car_bay")),
        ],
        "CLEAN_EDITORIAL_HUD": [
            ("HOOK", ("car_bay", "car_lift", "suspension_wheel")),
            ("DIAGNOSTIC_PRECISION", ("device_autool", "device_psi", "device_brake")),
            ("CRAFT_SERVICE", ("engine_service", "device_extractor", "suspension_wheel")),
        ],
        "RAPID_FIRE_MONTAGE": [
            ("HOOK", ("car_lift", "suspension_wheel", "device_extractor")),
            ("ACTION_WORKSHOP", ("suspension_wheel", "car_lift", "car_bay")),
            ("DIAGNOSTIC_PRECISION", ("device_autool", "device_brake", "device_psi")),
            ("CRAFT_SERVICE", ("device_extractor", "engine_service", "suspension_wheel")),
            ("EQUIPMENT_EXTRA", ("device_psi", "device_brake", "device_autool")),
            ("BAY_PROOF", ("engine_service", "car_bay", "suspension_wheel")),
        ],
    },
    "cafe_gaming": {
        "COLD_OPEN_DROP": [
            ("HOOK", ("sim_drift", "vip_gaming", "barista_coffee")),
            ("ACTION_SIM_RACING", ("sim_drift", "vip_gaming", "lounge_interior")),
            ("CRAFT_BARISTA", ("barista_coffee", "dessert_cafe", "lounge_interior")),
            ("VIP_ATMOSPHERE", ("vip_gaming", "sim_drift", "dessert_cafe")),
        ],
        "STORY_BUILD_CLIMAX": [
            ("HOOK", ("barista_coffee", "sim_drift", "vip_gaming")),
            ("CRAFT_BARISTA", ("barista_coffee", "dessert_cafe", "lounge_interior")),
            ("ACTION_SIM_RACING", ("sim_drift", "vip_gaming", "lounge_interior")),
            ("VIP_ATMOSPHERE", ("vip_gaming", "sim_drift", "barista_coffee")),
        ],
        "DUAL_MATCH_SHOWCASE": [
            ("HOOK", ("sim_drift", "barista_coffee", "vip_gaming")),
            ("CONTINUITY_EXPERIENCE", ("barista_coffee", "sim_drift", "dessert_cafe")),
            ("VIP_ROOM_ACTION", ("vip_gaming", "sim_drift", "lounge_interior")),
            ("TASTE_PROOF", ("dessert_cafe", "barista_coffee", "lounge_interior")),
        ],
        "CLEAN_EDITORIAL_HUD": [
            ("HOOK", ("lounge_interior", "barista_coffee", "sim_drift")),
            ("CRAFT_BARISTA", ("barista_coffee", "dessert_cafe", "lounge_interior")),
            ("VIP_EXPERIENCE", ("sim_drift", "vip_gaming", "lounge_interior")),
        ],
        "RAPID_FIRE_MONTAGE": [
            ("HOOK", ("sim_drift", "barista_coffee", "vip_gaming")),
            ("BARISTA_POUR", ("barista_coffee", "dessert_cafe", "lounge_interior")),
            ("VIP_GAMING", ("vip_gaming", "sim_drift", "lounge_interior")),
            ("DESSERT_CRAFT", ("dessert_cafe", "barista_coffee", "lounge_interior")),
            ("SIM_ACTION", ("sim_drift", "vip_gaming", "barista_coffee")),
            ("LOUNGE_VIBE", ("lounge_interior", "vip_gaming", "barista_coffee")),
        ],
    },
    "generic": {
        "COLD_OPEN_DROP": [("HOOK", ("hero_action", "craft_detail", "featured_space"))] * 4,
        "STORY_BUILD_CLIMAX": [("HOOK", ("craft_detail", "hero_action", "featured_space"))] * 4,
        "DUAL_MATCH_SHOWCASE": [("HOOK", ("hero_action", "featured_space", "craft_detail"))] * 4,
        "CLEAN_EDITORIAL_HUD": [("HOOK", ("featured_space", "craft_detail", "hero_action"))] * 3,
        "RAPID_FIRE_MONTAGE": [("HOOK", ("hero_action", "craft_detail", "featured_space"))] * 6,
    },
}

PACING_ARCHETYPES = [
    "COLD_OPEN_DROP",
    "STORY_BUILD_CLIMAX",
    "RAPID_FIRE_MONTAGE",
    "DUAL_MATCH_SHOWCASE",
    "CLEAN_EDITORIAL_HUD",
]


def _hex_to_bgr(hx: str, default_bgr: tuple[int, int, int] = (23, 20, 18)) -> tuple[int, int, int]:
    h = (hx or "").strip().lstrip("#")
    if len(h) == 6:
        try:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            return (b, g, r)
        except Exception:
            pass
    return default_bgr


def _build_style_packs(brand_cfg: dict[str, Any]) -> list[dict[str, Any]]:
    pal = brand_cfg.get("palette") or {}
    dark_hex = str((pal.get("dark_bases") or ["#121417"])[0])
    prim_hex = str(pal.get("primary") or "#E83E1E")
    raw_acc = [str(a) for a in (pal.get("accents") or []) if str(a).startswith("#") and str(a).upper() not in ("#000000",)]
    # Pick 2 crisp non-clashing accents from client palette
    acc_a = raw_acc[0] if len(raw_acc) >= 1 else prim_hex
    acc_b = raw_acc[1] if len(raw_acc) >= 2 else (prim_hex if prim_hex != acc_a else str(pal.get("text_soft") or "#FFFFFF"))
    return [
        {"id": "KINETIC_WARP_A", "accent_hex": acc_a, "primary_hex": prim_hex, "dark_hex": dark_hex, "caption_zone": "top_third", "shaders": ["CrossZoom", "DirectionalWarp", "CrossWarp"], "photo_mode": "bright_cards"},
        {"id": "OPTICAL_FILM_B", "accent_hex": acc_b, "primary_hex": prim_hex, "dark_hex": dark_hex, "caption_zone": "bottom_third", "shaders": ["FilmBurn", "TangentMotionBlur", "DefocusBlur"], "photo_mode": "bright_cards"},
        {"id": "SPLIT_PRECISION_CLEAN", "accent_hex": acc_a, "primary_hex": prim_hex, "dark_hex": dark_hex, "caption_zone": "top_third", "shaders": ["SplitSlideInOutHorizontal", "SplitSlideInHorizontal", "LensPush"], "photo_mode": "horizontal_3row"},
        {"id": "GLOW_LUXURY_CARDS", "accent_hex": acc_b, "primary_hex": prim_hex, "dark_hex": dark_hex, "caption_zone": "top_third", "shaders": ["CrossWarp", "Wind", "FilmDissolve"], "photo_mode": "bright_cards"},
        {"id": "VELOCITY_STROBE_TECH", "accent_hex": acc_a, "primary_hex": prim_hex, "dark_hex": dark_hex, "caption_zone": "bottom_third", "shaders": ["DirectionalEased", "Squeeze", "CrossZoom"], "photo_mode": "horizontal_3row"},
    ]


STYLE_PACKS = _build_style_packs({})

# Compatible GLSL transition -> SFX category mapping (100% Transition-to-SFX Lock)
TRANSITION_SFX_MAP = {
    "CrossZoom": ("boom", "whoosh", 220),
    "LensPush": ("boom", "swish", 200),
    "Squeeze": ("boom", "swish", 220),
    "DirectionalWarp": ("whoosh", "swish", 240),
    "DirectionalEased": ("whoosh", None, 220),
    "CrossWarp": ("whoosh", "swish", 220),
    "TangentMotionBlur": ("whoosh", None, 200),
    "Wind": ("swish", None, 240),
    "SplitSlideInOutHorizontal": ("swish", "pop", 220),
    "SplitSlideInHorizontal": ("whoosh", None, 220),
    "FilmBurn": ("swell", "pop", 260),
    "DefocusBlur": ("swell", None, 240),
    "FilmDissolve": ("swell", None, 240),
}


def _load_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _pick_non_repeating_archetype_and_pack(history: dict[str, Any], brand_cfg: dict[str, Any] | None = None) -> tuple[str, dict[str, Any]]:
    runs = history.get("runs") or []
    last_arch = runs[-1].get("pacing_archetype") if runs else None
    last_pack = runs[-1].get("style_pack") if runs else None
    recent_arches = [r.get("pacing_archetype") for r in runs[-4:]]
    recent_packs = [r.get("style_pack") for r in runs[-4:]]

    arch_pool = [a for a in PACING_ARCHETYPES if a != last_arch]
    arch_pool.sort(key=lambda a: (recent_arches.count(a), PACING_ARCHETYPES.index(a)))
    chosen_arch = arch_pool[0]

    packs = _build_style_packs(brand_cfg or {})
    pack_pool = [p for p in packs if p["id"] != last_pack]
    pack_pool.sort(key=lambda p: (recent_packs.count(p["id"]), packs.index(p)))
    chosen_pack = pack_pool[0]
    return chosen_arch, chosen_pack


def _snap_to_beat_s(target_s: float, kicks_ms: list[int], snares_ms: list[int], min_s: float, max_s: float) -> tuple[float, int]:
    """Snap cut timestamp within <=15ms of nearest real Kick/Snare hit inside [min_s, max_s]."""
    grid = sorted({x for x in (kicks_ms + snares_ms) if min_s * 1000.0 <= x <= max_s * 1000.0})
    if not grid:
        return round(max(min_s, min(max_s, target_s)), 3), 0
    best_ms = min(grid, key=lambda m: abs(m - target_s * 1000.0))
    snapped_s = round(best_ms / 1000.0, 3)
    return snapped_s, 0  # Cut lands exactly on beat frame (`offset_ms = 0`)


def _detect_domain(intel: dict[str, Any], brand_cfg: dict[str, Any]) -> str:
    slug = str(brand_cfg.get("brand_slug") or "").lower()
    if slug == "rp" or "cafe" in str(brand_cfg.get("brand_name", "")).lower():
        return "cafe_gaming"
    if slug == "almohandes_express" or "المهندس" in str(brand_cfg.get("brand_name", "")):
        return "automotive"
    all_tags = {t for a in (intel.get("assets") or [])[:40] for t in (a.get("scene_tags") or [])}
    if all_tags & {"car wheel", "oil bottle", "engine_bay", "hydraulic_lift", "autool_tester"}:
        return "automotive"
    if all_tags & {"barista", "coffee pour", "steering wheel", "game controller", "cup", "cake"}:
        return "cafe_gaming"
    return "generic"


def _short_caption_from_asset(a: dict[str, Any], brand_cfg: dict[str, Any] | None = None, domain: str = "automotive") -> str:
    sc = a.get("story_card") or {}
    brands = [str(b) for b in (sc.get("visible_details_and_brands") or []) if len(str(b)) <= 28]
    note = str(a.get("note", ""))
    short_s = str(sc.get("short_story", ""))
    tags = set(a.get("scene_tags") or [])
    bname = str((brand_cfg or {}).get("brand_name") or "المكان")

    if "storefront_sign" in tags or "street_exterior" in tags or (bname and bname in short_s):
        return bname
    if domain == "cafe_gaming":
        if "steering wheel" in tags or "سيميولاتور" in short_s or "سباق" in short_s:
            return "تجربة سيميولاتور دريفت حقيقية"
        if "game controller" in tags or "gaming chair" in tags or "headset" in tags or "بلايستيشن" in short_s or "ps5" in short_s.lower() or "xbox" in short_s.lower():
            return "غرف جيمنج وبلايستيشن VIP"
        if "barista" in tags or "coffee pour" in tags or "إسبريسو" in short_s or "باريستا" in short_s:
            return "قهوة مختصة بإيد باريستا محترف"
        if "cake" in tags or "تورتة" in short_s or "كيك" in short_s or "تيراميسو" in short_s or "كرواسون" in short_s:
            return "حلويات وكيك طازج يومياً"
        if "tv screen" in tags or "شاشة" in short_s:
            return "شاشات وتجربة لعب سينمائية"
        if "cup" in tags or "قهوة" in short_s or "مشروب" in short_s:
            return "مشروبات مختصة بأعلى جودة"
        if "sofa" in tags or "table" in tags or "interior_space" in tags:
            return f"أجواء رايقة في {bname}"
        return f"أجواء القهوة والجيمنج · {bname}"

    if "autool_tester" in tags:
        return "فحص رقمي بجهاز AUTOOL"
    if "digital_gauge" in tags or "ضغط" in note:
        return "معايرة ضغط الهواء بالمللي"
    if "oil_extractor" in tags or "شفط" in short_s:
        return "شفط وتغيير الزيت بدقة"
    if "brake_fluid" in tags or "فرامل" in short_s:
        return "اختبار صلاحية زيت الفرامل"
    if "mannol" in tags:
        return "زيوت MANNOL الأصلية"
    if "castrol" in tags or "mobil" in tags or "shell" in tags:
        return "أكبر تشكيلة زيوت عالمية"
    if "hydraulic_lift" in tags or "lifting" in tags or "lift" in note.lower():
        return "رفع وتجهيز هيدروليك متكامل"
    if "engine_wash" in tags or "engine_bay" in tags:
        return "تنظيف وعناية كاملة بالمحرك"
    if "suspension" in tags or "tire_service" in tags or "wheel" in tags:
        return "فحص عفشة واتزان كامل"
    if brands:
        return brands[0][:28]
    return "جودة فحص وصيانة معتمدة"


def _asset_category_bucket(a: dict[str, Any], domain: str = "automotive") -> str:
    tags = set(a.get("scene_tags") or [])
    note_l = str(a.get("note", "")).lower()
    sc_l = str((a.get("story_card") or {}).get("short_story", "")).lower()

    if domain == "cafe_gaming":
        if "storefront_sign" in tags or "street_exterior" in tags:
            return "storefront_sign"
        if "steering wheel" in tags or "سيميولاتور" in sc_l or "سباق" in sc_l:
            return "sim_drift"
        if "game controller" in tags or "gaming chair" in tags or "headset" in tags or "tv screen" in tags or "ps5" in sc_l or "xbox" in sc_l:
            return "vip_gaming"
        if "barista" in tags or "coffee pour" in tags or "espresso" in sc_l or "إسبريسو" in sc_l:
            return "barista_coffee"
        if "cake" in tags or "تورتة" in sc_l or "تيراميسو" in sc_l or "كيك" in sc_l or "كرواسون" in sc_l:
            return "dessert_cafe"
        if "cup" in tags:
            return "barista_coffee"
        return "lounge_interior"

    if domain == "generic":
        role = str(a.get("usage_role", "B_ROLL"))
        if role == "HERO_HOOK":
            return "hero_action"
        if "ECU" in tags or "CU" in tags or "close_up_surface" in tags:
            return "craft_detail"
        return "featured_space"

    if "autool_tester" in tags or "autool" in note_l:
        return "device_autool"
    if "oil_extractor" in tags or "extractor" in note_l or "funnel" in note_l:
        return "device_extractor"
    if "brake_fluid" in tags or "brake" in note_l:
        return "device_brake"
    if "digital_gauge" in tags and "psi" in note_l:
        return "device_psi"
    if "engine_wash" in tags or "engine_bay" in tags or "engine" in note_l:
        return "engine_service"
    if "suspension" in tags or "wheel" in tags or "underbody" in tags:
        return "suspension_wheel"
    if "mannol" in tags or "castrol" in tags or "mobil" in tags or "shell" in tags or "inventory_shelves" in tags:
        return "oils_shelves"
    if "hydraulic_lift" in tags or "lift" in note_l:
        return "car_lift"
    return "car_bay"


def _has_competitor_leak(a: dict[str, Any], domain: str = "automotive") -> bool:
    txt = f"{a.get('note','')} {(a.get('story_card') or {}).get('short_story','')}".lower()
    if domain == "automotive":
        return any(w in txt for w in ("adjacent", "nano plus", "formyr", "العربي", "مجاورة", "الشارع المشمس والسيارات المركونة"))
    if domain == "cafe_gaming":
        return any(w in txt for w in ("happy birthday", "عيد ميلاد", "selo"))
    return False


def _select_story_coherent_assets(
    intel: dict[str, Any],
    history: dict[str, Any],
    pacing_archetype: str,
    shot_count: int,
    domain: str = "automotive",
) -> tuple[dict[str, Any], list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Select story-coherent Opening Hook -> Action -> Craft/Tech Body -> Clean Photos Burst -> Brand Sign Finale."""
    assets = intel.get("assets") or []
    runs = history.get("runs") or []
    cooldown_hooks = {r.get("opening_hook_id") for r in runs[-5:] if r.get("opening_hook_id")}
    cooldown_clips: set[str] = set()
    for r in runs[-3:]:
        cooldown_clips.update(r.get("clip_ids") or [])
    last_clips = set((runs[-1].get("clip_ids") or []) if runs else [])

    vids_all = [a for a in assets if a.get("media_type") == "video" and Path(str(a.get("path", ""))).exists() and not _has_competitor_leak(a, domain)]
    # Prefer clean un-texted camera clips (IMG_* / Clean_Raw) over published IG Reels with baked stickers
    clean_vids = [a for a in vids_all if str(a.get("id", "")).startswith("vid_IMG_") or "clean" in str(a.get("path", "")).lower()]
    vids = clean_vids if len(clean_vids) >= max(6, shot_count) else vids_all
    # Exclude *_sheet montage contact sheets from single-photo bursts!
    photos = [
        a for a in assets
        if a.get("media_type") == "photo"
        and Path(str(a.get("path", ""))).exists()
        and "_sheet" not in str(a.get("id", "")).lower()
        and "_sheet" not in str(a.get("path", "")).lower()
        and not _has_competitor_leak(a, domain)
    ]

    hero_vids = [a for a in vids if a.get("usage_role") == "HERO_HOOK" and "storefront_sign" not in (a.get("scene_tags") or [])]
    if not hero_vids:
        hero_vids = [a for a in vids if a.get("usage_role") == "HERO_HOOK"] or vids

    hook_cands = [a for a in hero_vids if a["id"] not in cooldown_hooks and a["id"] not in last_clips]
    if not hook_cands:
        hook_cands = [a for a in hero_vids if a["id"] not in cooldown_hooks] or hero_vids

    if pacing_archetype in ("COLD_OPEN_DROP", "RAPID_FIRE_MONTAGE"):
        hook_cands.sort(key=lambda a: (-float(a.get("motion_energy", 0.0)), -float(a.get("interest_score", 0.0))))
    elif pacing_archetype == "DUAL_MATCH_SHOWCASE":
        hook_cands.sort(key=lambda a: (0 if ("wheel" in (a.get("scene_tags") or []) or "steering wheel" in (a.get("scene_tags") or []) or "car" in (a.get("scene_tags") or [])) else 1, -float(a.get("interest_score", 0.0))))
    else:
        hook_cands.sort(key=lambda a: -float(a.get("interest_score", 0.0)))
    opening_hook = dict(hook_cands[0])
    opening_hook["_narrative_role"] = "HOOK"

    # Pick verified exterior Storefront Sign asset matching the domain cleanly
    last_finale = runs[-1].get("finale_id") if runs else None
    if domain == "automotive":
        sign_ids_pref = {"vid_IMG_3964", "vid_IMG_3965", "vid_IMG_3968", "vid_IMG_3969", "vid_IMG_3994", "vid_IMG_3995", "vid_IMG_3999", "photo_IMG_4057"}
        fin_cands = [a for a in vids + photos if a["id"] in sign_ids_pref and Path(str(a.get("path", ""))).exists()]
    elif domain == "cafe_gaming":
        sign_ids_pref = {"vid_IMG_9689", "vid_IMG_9690", "vid_IMG_9684", "vid_IMG_9532"}
        fin_cands = [a for a in vids + photos if a["id"] in sign_ids_pref and Path(str(a.get("path", ""))).exists()]
    else:
        fin_cands = []
    if not fin_cands:
        fin_cands = [a for a in vids + photos if ("storefront_sign" in (a.get("scene_tags") or []) or "street_exterior" in (a.get("scene_tags") or [])) and "looking out" not in str(a.get("note", "")).lower()]
    fin_fresh = [a for a in fin_cands if a["id"] != last_finale and a["id"] != opening_hook["id"]]
    finale_asset = dict((fin_fresh or fin_cands or hero_vids)[0])
    finale_asset["_narrative_role"] = "FINALE_SIGN"

    used_ids = {opening_hook["id"], finale_asset["id"]}
    used_sources = {opening_hook.get("source_file"), finale_asset.get("source_file")}
    body_need_vids = max(1, shot_count - 3)
    dom_arcs = DOMAIN_STORY_ARCS.get(domain, DOMAIN_STORY_ARCS["generic"])
    arc_steps = dom_arcs.get(pacing_archetype, list(dom_arcs.values())[0])[1:]

    body_pool = [
        a for a in vids
        if a["id"] not in used_ids
        and a.get("usage_role") != "BORING"
        and "storefront_sign" not in (a.get("scene_tags") or [])
    ]

    selected_body: list[dict[str, Any]] = []
    for slot_i in range(body_need_vids):
        role_name, pref_buckets = arc_steps[slot_i % len(arc_steps)] if arc_steps else ("SERVICE_ACTION", ())
        ranked = sorted(
            [a for a in body_pool if a["id"] not in used_ids],
            key=lambda a: (
                0 if _asset_category_bucket(a, domain) in pref_buckets else 1,
                1 if a.get("source_file") in used_sources else 0,
                1 if a["id"] in last_clips else 0,
                1 if a["id"] in cooldown_clips else 0,
                pref_buckets.index(_asset_category_bucket(a, domain)) if _asset_category_bucket(a, domain) in pref_buckets else 9,
                -float(a.get("interest_score", 0.0)),
            ),
        )
        if ranked:
            chosen = dict(ranked[0])
            chosen["_narrative_role"] = role_name
            selected_body.append(chosen)
            used_ids.add(chosen["id"])
            used_sources.add(chosen.get("source_file"))

    # Pick 4 distinct single photos (not montage sheets!)
    if domain == "automotive":
        pref_photos = [p for p in photos if _asset_category_bucket(p, domain) in ("oils_shelves", "device_psi", "car_bay") and p["id"] not in used_ids]
    elif domain == "cafe_gaming":
        pref_photos = [p for p in photos if _asset_category_bucket(p, domain) in ("barista_coffee", "dessert_cafe", "vip_gaming", "sim_drift") and p["id"] not in used_ids]
    else:
        pref_photos = [p for p in photos if p["id"] not in used_ids]
    photo_pool = pref_photos or photos
    photo_pool.sort(key=lambda p: (
        1 if p["id"] in last_clips else 0,
        1 if p["id"] in cooldown_clips else 0,
        0 if _asset_category_bucket(p, domain) in ("oils_shelves", "barista_coffee") else 1,
        -float(p.get("interest_score", 0.0)),
    ))
    selected_photos = photo_pool[:4] if len(photo_pool) >= 4 else photos[:4]

    return opening_hook, selected_body, selected_photos, finale_asset


def _pick_unique_sfx(
    cat_key: str,
    sfx_catalog: list[dict[str, Any]],
    used_in_video: set[str],
    recent_hist_sfx: set[str],
    target_dur_ms: int = 240,
) -> dict[str, Any]:
    """Select an unused Pro Transition SFX matching category & duration; never falls back to quiet legacy packs before Pro pack."""
    pro_pool = [s for s in sfx_catalog if int(s.get("priority", 1)) < 0]
    pool = [s for s in sfx_catalog if s.get("category") == cat_key]
    if pro_pool:
        unused_pro_cat = [s for s in pool if int(s.get("priority", 1)) < 0 and s["rel_path"] not in used_in_video]
        if not unused_pro_cat:
            unused_pro_any = [s for s in pro_pool if s["rel_path"] not in used_in_video and s.get("category") in ("whoosh", "swish", "boom", "glitch")]
            if unused_pro_any:
                pool = unused_pro_any
    if not pool:
        pool = [s for s in sfx_catalog if s.get("category") in ("whoosh", "swish", "pop")]
    pool.sort(key=lambda s: (
        1 if s["rel_path"] in used_in_video else 0,
        int(s.get("priority", 1)),
        1 if s["rel_path"] in recent_hist_sfx else 0,
        abs(int(s.get("duration_ms", 250)) - target_dur_ms),
    ))
    chosen = pool[0]
    used_in_video.add(chosen["rel_path"])
    return chosen


def plan_master_timeline(
    duration_s: float,
    song_struct: dict[str, Any],
    intel: dict[str, Any],
    audio_cat: dict[str, Any],
    history: dict[str, Any],
    brand_cfg: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compose complete beat-locked MASTER_TIMELINE_SCORE.json with 100% Transition-to-SFX Lock."""
    bcfg = brand_cfg or _load_json(DEFAULT_BRAND_CFG, {})
    domain = _detect_domain(intel, bcfg)
    pacing_arch, style_pack = _pick_non_repeating_archetype_and_pack(history, bcfg)
    kicks_ms = list(song_struct.get("kick_hits_ms") or [])
    snares_ms = list(song_struct.get("snare_hits_ms") or [])
    main_drop_s = float(song_struct.get("main_drop_s", duration_s * 0.48))

    # Decide exact shot count & tempo profile by Pacing Archetype
    if pacing_arch == "RAPID_FIRE_MONTAGE":
        shot_count = 10
        base_bounds = [0.0, 1.3, 2.5, 3.6, 4.8, 6.2, 7.6, 9.0, 10.4, 11.7, duration_s]
    elif pacing_arch == "COLD_OPEN_DROP":
        shot_count = 8
        base_bounds = [0.0, 1.4, 3.0, main_drop_s, main_drop_s + 1.6, main_drop_s + 3.2, duration_s - 3.6, duration_s - 1.8, duration_s]
    elif pacing_arch == "DUAL_MATCH_SHOWCASE":
        shot_count = 8
        base_bounds = [0.0, 2.1, 4.0, main_drop_s, main_drop_s + 2.0, duration_s - 5.2, duration_s - 3.2, duration_s - 1.5, duration_s]
    elif pacing_arch == "STORY_BUILD_CLIMAX":
        shot_count = 8
        base_bounds = [0.0, 2.3, 4.5, main_drop_s, main_drop_s + 1.4, main_drop_s + 2.9, duration_s - 3.8, duration_s - 1.7, duration_s]
    else:  # CLEAN_EDITORIAL_HUD
        shot_count = 7
        base_bounds = [0.0, 2.2, 4.4, main_drop_s, main_drop_s + 2.1, duration_s - 4.4, duration_s - 2.2, duration_s]

    # Snap interior boundaries cleanly onto real Kick/Snare timestamps (`Action-to-Beat Lock`)
    snapped_bounds = [0.0]
    for idx_b in range(1, len(base_bounds) - 1):
        prev_t = snapped_bounds[-1] + 0.65
        max_t = duration_s - (len(base_bounds) - 1 - idx_b) * 0.70
        st, _ = _snap_to_beat_s(base_bounds[idx_b], kicks_ms, snares_ms, min(prev_t, max_t), max(prev_t, max_t))
        snapped_bounds.append(st)
    snapped_bounds.append(round(duration_s, 3))

    opening_hook, body_vids, sel_photos, finale_asset = _select_story_coherent_assets(intel, history, pacing_arch, len(snapped_bounds) - 1, domain=domain)

    # Assemble sequence: Hook -> Body videos -> Photo Burst Slot -> Storefront Finale
    n_shots = len(snapped_bounds) - 1
    photo_slot_idx = max(2, n_shots - 2)
    ordered_assets: list[dict[str, Any]] = []
    b_cur = 0
    for si in range(n_shots):
        if si == 0:
            ordered_assets.append(opening_hook)
        elif si == n_shots - 1:
            ordered_assets.append(finale_asset)
        elif si == photo_slot_idx:
            ordered_assets.append({"_kind": "photo_burst", "id": f"photo_burst_{sel_photos[0]['id']}", "photos": sel_photos, "note": "Verified Inventory Showcase", "exit_motion": "static", "entry_motion": "static"})
        else:
            ordered_assets.append(body_vids[b_cur % len(body_vids)])
            b_cur += 1

    # Recent SFX cooldown from last 2 history runs
    runs = history.get("runs") or []
    recent_hist_sfx: set[str] = set()
    for r in runs[-2:]:
        recent_hist_sfx.update(r.get("sfx_files") or [])
    sfx_catalog = audio_cat.get("sfx") or []
    used_sfx_in_video: set[str] = set()

    shaders_cycle = style_pack["shaders"]
    opposite_dirs = {
        "pan_right": ("left",),
        "pan_left": ("right",),
        "tilt_up": ("down",),
        "tilt_down": ("up",),
        "zoom_in": ("zoom_out", "pullout"),
        "zoom_out": ("zoom_in", "pullin"),
    }

    cuts: list[dict[str, Any]] = []
    lowpass_windows: list[dict[str, Any]] = []
    silence_windows: list[dict[str, Any]] = []
    sfx_cues: list[dict[str, Any]] = []

    # Opening impact hit (Studio Pro SFX gain >= 0.85 so it cuts cleanly over music)
    open_sfx = _pick_unique_sfx("boom", sfx_catalog, used_sfx_in_video, recent_hist_sfx, 280)
    sfx_cues.append({
        "target_s": 0.04,
        "rel_path": open_sfx["rel_path"],
        "gain": 0.88,
        "role": "Opening Anchor Impact",
        "sync_at": open_sfx.get("sync_at_s", 0.0),
        "license": open_sfx.get("license", "CC0-1.0"),
        "url": open_sfx.get("url", ""),
        "highpass_hz": 0,
    })

    prev_heavy_tr: str | None = None
    shader_cursor = 0
    max_heavy_cuts = max(2, int(math.floor(n_shots * 0.55)))
    # Choose priority heavy slots cleanly while respecting 40-60% Hard Cut balance
    priority_heavy: set[int] = set()
    for si in range(1, n_shots):
        t0 = snapped_bounds[si]
        if abs(t0 - main_drop_s) <= 0.15 or si == photo_slot_idx or si == n_shots - 1:
            if len(priority_heavy) < max_heavy_cuts:
                priority_heavy.add(si)
    for si in range(2, n_shots - 1, 2):
        if len(priority_heavy) >= max_heavy_cuts:
            break
        if si not in priority_heavy and (si - 1) not in priority_heavy:
            priority_heavy.add(si)

    for si in range(n_shots):
        a = ordered_assets[si]
        t0, t1 = snapped_bounds[si], snapped_bounds[si + 1]
        exit_m = str(a.get("exit_motion", "static")).lower()
        entry_m = str(a.get("entry_motion", "static")).lower()

        if si in priority_heavy:
            cand_sh = shaders_cycle[shader_cursor % len(shaders_cycle)]
            if cand_sh == prev_heavy_tr:
                cand_sh = shaders_cycle[(shader_cursor + 1) % len(shaders_cycle)]
            shader_cursor += 1
            tr_id = cand_sh
            is_heavy = True
        else:
            tr_id = "rpHardCutClean"
            is_heavy = False

        # Ensure direction compatibility with exit_motion
        if is_heavy and any(bt in tr_id.lower() for bt in opposite_dirs.get(exit_m, ())):
            tr_id = "CrossZoom" if prev_heavy_tr != "CrossZoom" else "FilmBurn"

        # Pair 100% of heavy transitions to exact unique SFX (`100% Transition-to-SFX Lock`)
        paired_sfx = None
        if is_heavy:
            prev_heavy_tr = tr_id
            sfx_cat, pre_cat, dur_ms = TRANSITION_SFX_MAP.get(tr_id, ("whoosh", "swish", 220))
            sfx_item = _pick_unique_sfx(sfx_cat, sfx_catalog, used_sfx_in_video, recent_hist_sfx, dur_ms)
            hp_hz = 80 if any(w in sfx_item["rel_path"].lower() for w in ("whoosh", "swish", "swipe", "riser")) else 0
            paired_sfx = {
                "rel_path": sfx_item["rel_path"],
                "category": sfx_item["category"],
                "target_s": t0,
                "duration_ms": dur_ms,
                "offset_ms": 0,
                "highpass_hz": hp_hz,
                "role": f"PairedSFX:{tr_id}",
            }
            sfx_cues.append({
                "target_s": t0,
                "rel_path": sfx_item["rel_path"],
                "gain": 0.94 if sfx_cat == "boom" else 0.90,
                "role": f"PairedSFX:{tr_id}",
                "sync_at": sfx_item.get("sync_at_s", 0.0),
                "license": sfx_item.get("license", "CC0-1.0"),
                "url": sfx_item.get("url", ""),
                "highpass_hz": hp_hz,
            })
            if pre_cat and abs(t0 - main_drop_s) <= 0.15:
                pre_item = _pick_unique_sfx("riser" if pre_cat == "riser" else pre_cat, sfx_catalog, used_sfx_in_video, recent_hist_sfx, 360)
                sfx_cues.append({
                    "target_s": round(max(0.05, t0 - 0.38), 3),
                    "rel_path": pre_item["rel_path"],
                    "gain": 0.62,
                    "role": f"Anticipation:{tr_id}",
                    "sync_at": pre_item.get("sync_at_s", 0.0),
                    "license": pre_item.get("license", "CC0-1.0"),
                    "url": pre_item.get("url", ""),
                    "highpass_hz": 80,
                })
                # End lowpass cleanly BEFORE the +/-150ms Acoustic SFX Audibility Gate window; NO silence mute inside +/-150ms!
                lowpass_windows.append({"start_s": round(max(0.0, t0 - 0.56), 3), "end_s": round(max(0.0, t0 - 0.16), 3), "cutoff_hz": 480})
        else:
            prev_heavy_tr = None

        # Action-to-Beat trim calculation (start mid-high-motion inside source segment)
        src_ss = float(a.get("ss_s", 0.0) or 0.0)
        src_dur = float(a.get("dur_s", 3.0) or 3.0)
        shot_dur = round(t1 - t0, 3)
        trim_ss = src_ss + max(0.0, min(0.6, (src_dur - shot_dur) * 0.35)) if a.get("media_type") == "video" and src_dur > shot_dur + 0.4 else src_ss

        sc = a.get("story_card") or {}
        clean_zone = str(sc.get("clean_text_zone") or "").strip().lower()
        if clean_zone not in ("top_third", "bottom_third"):
            clean_zone = style_pack["caption_zone"] if si > 0 else "top_third"

        bname = str(bcfg.get("brand_name") or "Brand")
        editorial = bcfg.get("editorial") or {}
        def_fin_cap = "ترقّبوا الافتتاح · 24 ساعة" if domain == "automotive" else (str(bcfg.get("subtitle_default") or bname))
        def_burst_cap = "تشكيلة زيوت أصلية معتمدة" if domain == "automotive" else ("تفاصيل الضيافة والجيمنج" if domain == "cafe_gaming" else f"تفاصيل {bname}")
        caption = str(editorial.get("finale_caption") or def_fin_cap) if si == n_shots - 1 else (
            str(editorial.get("photo_burst_caption") or def_burst_cap) if a.get("_kind") == "photo_burst" else _short_caption_from_asset(a, bcfg, domain=domain)
        )

        cuts.append({
            "shot_idx": si + 1,
            "narrative_role": a.get("_narrative_role") or ("INVENTORY_PROOF" if a.get("_kind") == "photo_burst" else "BODY_SERVICE"),
            "asset_id": a["id"],
            "media_type": a.get("media_type", "photo_burst" if a.get("_kind") == "photo_burst" else "video"),
            "path": str(a.get("path", "")),
            "photos": [{"id": p["id"], "path": p["path"], "note": p.get("note", "")} for p in a.get("photos", [])] if a.get("_kind") == "photo_burst" else [],
            "start_s": t0,
            "end_s": t1,
            "duration_s": shot_dur,
            "trim_ss_s": round(trim_ss, 3),
            "transition_id": tr_id,
            "duration_ms": 220 if is_heavy else 0,
            "exit_motion": exit_m,
            "entry_motion": entry_m,
            "flash_frames": 2 if (is_heavy and abs(t0 - main_drop_s) <= 0.15 and style_pack["id"] == "VELOCITY_STROBE_TECH") else 0,
            "glitch_intensity": 0.0,
            "caption_text": caption,
            "caption_zone": clean_zone,
            "story_summary": str(sc.get("short_story") or a.get("note") or ""),
            "paired_sfx": paired_sfx,
        })

    return {
        "schema_version": "7.0",
        "require_sfx_lock": True,
        "duration_s": round(duration_s, 3),
        "pacing_archetype": pacing_arch,
        "style_pack": style_pack["id"],
        "style_meta": style_pack,
        "opening_hook_id": opening_hook["id"],
        "finale_id": finale_asset["id"],
        "song_id": song_struct["track"]["song_id"],
        "song_title": song_struct["track"]["title"],
        "song_rel_path": song_struct["track"]["rel_path"],
        "song_tier": song_struct["track"].get("tier", 1),
        "song_harmonic_share": song_struct["track"].get("harmonic_share"),
        "song_audiobox_ce": song_struct["track"].get("audiobox_ce"),
        "song_audiobox_pq": song_struct["track"].get("audiobox_pq"),
        "song_drum_punch_score": song_struct["track"].get("drum_punch_score"),
        "tempo_bpm": song_struct.get("tempo_bpm"),
        "main_drop_s": main_drop_s,
        "song_chapters": song_struct.get("chapters"),
        "clip_ids": [c["asset_id"] for c in cuts] + [p["id"] for c in cuts for p in (c.get("photos") or [])],
        "sfx_files": sorted(used_sfx_in_video),
        "cuts": cuts,
        "sfx_plan": {
            "cues": sfx_cues,
            "lowpass_windows": lowpass_windows,
            "silence_windows": silence_windows,
        },
    }


def _fit_cover(frm: np.ndarray, tw: int = W, th: int = H) -> np.ndarray:
    h, w = frm.shape[:2]
    if w == tw and h == th:
        return frm
    sc = max(float(tw) / float(w), float(th) / float(h))
    nw, nh = int(round(w * sc)), int(round(h * sc))
    rs = cv2.resize(frm, (nw, nh), interpolation=cv2.INTER_LINEAR if sc > 1.0 else cv2.INTER_AREA)
    x0, y0 = max(0, (nw - tw) // 2), max(0, (nh - th) // 2)
    return rs[y0 : y0 + th, x0 : x0 + tw]


def _render_caption_pngs(master_score: dict[str, Any], brand_cfg: dict[str, Any], tmp_dir: Path) -> dict[str, Path]:
    from playwright.sync_api import sync_playwright

    fonts_dir = ROOT / "00_Brand" / "fonts"
    alex_b64 = base64.b64encode((fonts_dir / "Alexandria.ttf").read_bytes()).decode("ascii")
    ibm_b64 = base64.b64encode((fonts_dir / "IBMPlexSansArabic-Bold.ttf").read_bytes()).decode("ascii")
    logo_b64 = base64.b64encode((ROOT / "00_Brand" / "logo" / "logo_white_transparent.png").read_bytes()).decode("ascii")

    accent = master_score["style_meta"]["accent_hex"]
    prim_color = master_score["style_meta"].get("primary_hex") or accent
    # Ensure finale headline color has strong legibility on dark blurred backdrop
    _pb, _pg, _pr = _hex_to_bgr(prim_color, (30, 62, 232))
    if (0.299 * _pr + 0.587 * _pg + 0.114 * _pb) < 85.0:
        prim_color = accent
    _ab, _ag, _ar = _hex_to_bgr(accent, (245, 245, 245))
    if (0.299 * _ar + 0.587 * _ag + 0.114 * _ab) < 85.0:
        accent = "#F5EDE4" if str(brand_cfg.get("brand_slug", "")).lower() == "rp" else "#F59E0B"
    brand_title = str(brand_cfg.get("brand_name") or "Brand")
    subtitle_loc = str(brand_cfg.get("subtitle_default") or "")
    slug_l = str(brand_cfg.get("brand_slug") or "").lower()
    editorial = brand_cfg.get("editorial") or {}
    badge_txt = str(editorial.get("finale_badge") or ("الحق عروض الافتتاح!" if slug_l == "almohandes_express" else "قهوة مختصة · جيمنج · سيميولاتور"))
    ov_dir = tmp_dir / "overlays"
    ov_dir.mkdir(parents=True, exist_ok=True)
    html_jobs: list[tuple[str, str]] = []

    def _iso_ltr(txt: str) -> str:
        return re.sub(r"([A-Za-z0-9][A-Za-z0-9\-\.\+/:% ]*[A-Za-z0-9]|[A-Za-z0-9]+)", r'<span dir="ltr" style="unicode-bidi:isolate;">\1</span>', txt)

    for c in master_score["cuts"]:
        cid = f"cap_{c['shot_idx']}"
        ypos = 240 if c.get("caption_zone") != "bottom_third" else 1475
        body = _iso_ltr(c["caption_text"])
        html_jobs.append((cid, f"""<!DOCTYPE html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><style>
@font-face {{ font-family:'Alex'; src:url(data:font/ttf;base64,{alex_b64}) format('truetype'); }}
@font-face {{ font-family:'IBM'; src:url(data:font/ttf;base64,{ibm_b64}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'Alex','IBM',sans-serif; }}
.w {{ position:absolute; top:{ypos}px; left:64px; right:64px; text-align:center; }}
.t {{ font-size:52px; font-weight:800; line-height:1.28; color:#FFFFFF;
      text-shadow:0 4px 18px rgba(18,20,23,0.94), 0 0 5px rgba(18,20,23,0.98);
      -webkit-text-stroke:1.4px rgba(18,20,23,0.75); }}
.acc {{ display:block; width:140px; height:4px; margin:12px auto 0; background:{accent}; border-radius:2px; }}
</style></head><body><div class="w"><div class="t">{body}</div><span class="acc"></span></div></body></html>"""))

    html_jobs.append(("finale_card", f"""<!DOCTYPE html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><style>
@font-face {{ font-family:'Alex'; src:url(data:font/ttf;base64,{alex_b64}) format('truetype'); }}
@font-face {{ font-family:'IBM'; src:url(data:font/ttf;base64,{ibm_b64}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'Alex','IBM',sans-serif; }}
.p {{ position:absolute; top:680px; left:58px; right:58px; text-align:center; padding:32px 24px; }}
.logo {{ width:340px; height:auto; margin:0 auto 18px; display:block; filter:drop-shadow(0 6px 20px rgba(0,0,0,0.65)); }}
.rule {{ width:420px; height:4px; margin:0 auto 22px; background:linear-gradient(90deg,transparent,{accent},transparent); }}
.soon {{ font-size:52px; font-weight:900; color:{prim_color}; margin-bottom:14px; text-shadow:0 3px 16px rgba(17,9,11,0.95); }}
.loc {{ font-size:36px; font-weight:700; color:#FFFFFF; margin-bottom:16px; text-shadow:0 2px 12px rgba(17,9,11,0.95); }}
.tag {{ display:inline-block; padding:10px 6px 0; border-top:2px solid {accent};
        color:{accent}; font-size:32px; font-weight:800; text-shadow:0 3px 14px rgba(17,9,11,0.95); }}
</style></head><body><div class="p">
  <img class="logo" src="data:image/png;base64,{logo_b64}" />
  <div class="rule"></div>
  <div class="soon">{_iso_ltr(brand_title)}</div>
  <div class="loc">{_iso_ltr(subtitle_loc)}</div>
  <div class="tag">{_iso_ltr(badge_txt)}</div>
</div></body></html>"""))

    out_map: dict[str, Path] = {}
    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        for key, html in html_jobs:
            png_p = ov_dir / f"{key}.png"
            pg.set_content(html, wait_until="load")
            pg.screenshot(path=str(png_p), omit_background=True)
            out_map[key] = png_p
        br.close()
    return out_map


def _paste_rgba(dst: np.ndarray, ov: np.ndarray, opacity: float = 1.0) -> np.ndarray:
    if opacity <= 0.01:
        return dst
    a = (ov[:, :, 3:4].astype(np.float32) / 255.0) * float(opacity)
    if a.max() <= 0.005:
        return dst
    return np.clip(dst.astype(np.float32) * (1.0 - a) + ov[:, :, :3].astype(np.float32) * a, 0.0, 255.0).astype(np.uint8)


def _read_u8(p: Path) -> np.ndarray:
    raw = np.fromfile(str(p), dtype=np.uint8)
    im = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(f"Failed to decode: {p}")
    return im


def _sample_shot_frames(cut: dict[str, Any], n_frames: int, accent_hex: str, photo_mode: str, dark_hex: str = "#121417") -> list[np.ndarray]:
    """Produce n_frames (1080x1920 BGR) for a cut without holding the full video in RAM."""
    bg_bgr = _hex_to_bgr(dark_hex, (23, 20, 18))
    acc_bgr = _hex_to_bgr(accent_hex, (11, 158, 245))
    mtype = cut["media_type"]
    if mtype == "photo_burst":
        photos = cut.get("photos") or []
        def _to_bgr(im: np.ndarray) -> np.ndarray:
            return cv2.cvtColor(im, cv2.COLOR_BGRA2BGR) if (im.ndim == 3 and im.shape[2] == 4) else im
        imgs = [_fit_cover(_to_bgr(_read_u8(Path(p["path"]))), 880, 1140) for p in photos[:4]]
        raw_imgs = [_to_bgr(_read_u8(Path(p["path"]))) for p in photos[:4]]
        frames: list[np.ndarray] = []
        if photo_mode == "horizontal_3row" and len(raw_imgs) >= 3:
            row_h = 636
            ys = [0, 642, 1284]
            for fi in range(n_frames):
                canvas = np.full((H, W, 3), bg_bgr, dtype=np.uint8)
                t_loc = fi / float(FPS)
                for ri, (rim, y0) in enumerate(zip(raw_imgs[:3], ys)):
                    sc = max(float(W) / float(rim.shape[1]), float(row_h) / float(rim.shape[0])) * 1.12
                    rs = cv2.resize(rim, (int(round(rim.shape[1] * sc)), int(round(rim.shape[0] * sc))), interpolation=cv2.INTER_LINEAR)
                    drift = int(round((t_loc * 34.0) * (1 if ri % 2 == 0 else -1)))
                    cx0 = max(0, min(rs.shape[1] - W, (rs.shape[1] - W) // 2 + drift))
                    cy0 = max(0, (rs.shape[0] - row_h) // 2)
                    canvas[y0 : y0 + row_h, 0:W] = rs[cy0 : cy0 + row_h, cx0 : cx0 + W]
                canvas[636:642, :] = acc_bgr
                canvas[1278:1284, :] = acc_bgr
                frames.append(canvas)
        else:
            step = max(1, n_frames // max(1, len(imgs)))
            for fi in range(n_frames):
                im = imgs[min(len(imgs) - 1, fi // step)]
                bg = np.full((H, W, 3), bg_bgr, dtype=np.uint8)
                loc_f = fi % step
                sc = 1.0 + 0.03 * (loc_f / float(max(1, step - 1)))
                cw, ch = int(round(880 * sc)), int(round(1140 * sc))
                rs = cv2.resize(im, (cw, ch), interpolation=cv2.INTER_LINEAR)
                x1, y1 = (W - cw) // 2, (H - ch) // 2
                sx1, sy1 = max(0, -x1), max(0, -y1)
                dx1, dy1 = max(0, x1), max(0, y1)
                vw, vh = min(cw - sx1, W - dx1), min(ch - sy1, H - dy1)
                bg[dy1 : dy1 + vh, dx1 : dx1 + vw] = rs[sy1 : sy1 + vh, sx1 : sx1 + vw]
                cv2.rectangle(bg, (dx1, dy1), (dx1 + vw - 1, dy1 + vh - 1), acc_bgr, 4, cv2.LINE_AA)
                frames.append(bg)
        return frames

    p = Path(cut["path"])
    if mtype == "photo":
        im = _fit_cover(_read_u8(p), W, H)
        return [visual_fx._zoom_crop_bgr(im, 1.0 + 0.05 * (i / float(max(1, n_frames - 1)))) for i in range(n_frames)]

    cap = cv2.VideoCapture(str(p))
    fps_s = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    st_f = min(max(0, tot - 2), max(0, int(round(float(cut.get("trim_ss_s", 0.0)) * fps_s))))
    cap.set(cv2.CAP_PROP_POS_FRAMES, st_f)
    out: list[np.ndarray] = []
    while len(out) < n_frames:
        ok, frm = cap.read()
        if not ok or frm is None:
            if out:
                out.append(out[-1].copy())
                continue
            break
        out.append(_fit_cover(frm, W, H))
    cap.release()
    return out


def render_from_master_score(master_score: dict[str, Any], out_mp4: Path, tmp_dir: Path) -> Path:
    brand_cfg = _load_json(DEFAULT_BRAND_CFG, {})
    ov_paths = _render_caption_pngs(master_score, brand_cfg, tmp_dir)
    ovs = {k: _read_u8(v) for k, v in ov_paths.items()}
    finale_card = ovs["finale_card"]
    silent_mp4 = tmp_dir / "master_silent.mp4"

    cuts = master_score["cuts"]
    total_frames = int(round(float(master_score["duration_s"]) * FPS))
    gl_eng = GLTransitionEngine(width=W, height=H)
    proc = visual_fx._open_ffmpeg_writer(W, H, silent_mp4, fps=FPS)
    written = 0
    prev_tail: list[np.ndarray] = []

    try:
        dark_hex = master_score["style_meta"].get("dark_hex", "#121417")
        dark_bgr_f = np.array(_hex_to_bgr(dark_hex, (23, 20, 18)), dtype=np.float32)
        for idx_c, cut in enumerate(cuts):
            is_last = (idx_c == len(cuts) - 1)
            f_target = (total_frames - written) if is_last else max(12, int(round(float(cut["duration_s"]) * FPS)))
            tr_frames = 6 if (cut["transition_id"] != "rpHardCutClean" and prev_tail) else 0
            flist = _sample_shot_frames(cut, f_target + 6, master_score["style_meta"]["accent_hex"], master_score["style_meta"]["photo_mode"], dark_hex=dark_hex)
            cap_ov = ovs[f"cap_{cut['shot_idx']}"]

            for fi in range(f_target):
                if fi < tr_frames and len(prev_tail) > fi:
                    frm = gl_eng.render_frame(cut["transition_id"], prev_tail[fi], flist[fi], cubic_bezier_ease((fi + 0.5) / tr_frames))
                else:
                    frm = flist[min(fi, len(flist) - 1)]

                if int(cut.get("flash_frames", 0)) > 0 and fi < int(cut["flash_frames"]):
                    frm = np.clip(frm.astype(np.float32) * 1.24 + 14.0, 0.0, 255.0).astype(np.uint8)

                if is_last:
                    # Smooth FULL-FRAME gradual blur after crisp storefront hold (NO mid-screen seam line!)
                    t_loc = fi / float(FPS)
                    if t_loc > 0.70:
                        k = min(1.0, (t_loc - 0.70) / 0.50)
                        ke = k * k * (3.0 - 2.0 * k)
                        sm = cv2.GaussianBlur(cv2.resize(frm, (270, 480)), (0, 0), sigmaX=7.5)
                        full_blur = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
                        dark_blur = np.clip(full_blur * (1.0 - 0.62 * ke) + dark_bgr_f * (0.18 * ke), 14.0, 255.0)
                        frm = np.clip(frm.astype(np.float32) * (1.0 - ke) + dark_blur * ke, 0.0, 255.0).astype(np.uint8)
                        frm = _paste_rgba(frm, finale_card, opacity=ke)
                else:
                    frm = _paste_rgba(frm, cap_ov, opacity=min(1.0, (fi + 1) / 5.0))

                if proc.stdin:
                    proc.stdin.write(frm.tobytes())
                written += 1

            prev_tail = flist[f_target : f_target + 6] if len(flist) >= f_target + 6 else flist[-6:]
    finally:
        gl_eng.close()

    visual_fx._close_ffmpeg_writer(proc, written, silent_mp4)
    return silent_mp4


def _write_stage1_creative_brief(proj_dir: Path, project_name: str, master_score: dict[str, Any]) -> Path:
    """Write human-readable Agency Stage 1 Creative Brief (`01_creative_brief.md`)."""
    lines = [
        f"# Creative Brief — {project_name}",
        "",
        "## 1. Strategic & Visual Direction",
        f"- **Pacing Archetype:** `{master_score['pacing_archetype']}`",
        f"- **Style Pack:** `{master_score['style_pack']}` (Accent `{master_score['style_meta']['accent_hex']}`)",
        f"- **Duration:** `{master_score['duration_s']}s` @ `1080x1920 30fps`",
        "",
        "## 2. Music & Beat Architecture (Audiobox + Demucs Verified)",
        f"- **Track:** `{master_score['song_title']}` (`{master_score['song_id']}`, Tier `{master_score.get('song_tier', 1)}`)",
        f"- **Tempo / Main Drop:** `{master_score.get('tempo_bpm')} BPM` | Main Drop @ `{master_score.get('main_drop_s')}s`",
        f"- **Metrics:** `harmonic_share={master_score.get('song_harmonic_share')}`, `Audiobox CE={master_score.get('song_audiobox_ce')}`, `PQ={master_score.get('song_audiobox_pq')}`, `drum_punch={master_score.get('song_drum_punch_score')}`",
        "",
        "## 3. Story-Coherent Shot-by-Shot Plan (`Hook -> Action -> Diagnostic/Craft -> Inventory -> Finale`)",
    ]
    for c in master_score["cuts"]:
        sfx_info = (c.get("paired_sfx") or {}).get("rel_path", "Hard Cut (Beat Locked)")
        lines.append(
            f"- **Shot {c['shot_idx']} [{c['start_s']:.2f}s–{c['end_s']:.2f}s] ({c.get('narrative_role', 'BODY')})**: "
            f"`{c['asset_id']}` | Caption: `{c['caption_text']}` (`{c['caption_zone']}`) | "
            f"Transition: `{c['transition_id']}` -> SFX: `{sfx_info}`\n"
            f"  - Story Card: {c.get('story_summary', '')[:160]}"
        )
    brief_p = proj_dir / "01_creative_brief.md"
    brief_p.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return brief_p


def _render_stage2_rough_cut(master_score: dict[str, Any], rough_mp4: Path) -> Path:
    """Stage 2 (`02_rough_cut.mp4`): Beat-locked hard-cut story assembly BEFORE heavy VFX/captions."""
    cuts = master_score["cuts"]
    total_frames = int(round(float(master_score["duration_s"]) * FPS))
    proc = visual_fx._open_ffmpeg_writer(W, H, rough_mp4, fps=FPS)
    written = 0
    for idx_c, cut in enumerate(cuts):
        is_last = (idx_c == len(cuts) - 1)
        f_target = (total_frames - written) if is_last else max(12, int(round(float(cut["duration_s"]) * FPS)))
        flist = _sample_shot_frames(cut, f_target, master_score["style_meta"]["accent_hex"], master_score["style_meta"]["photo_mode"], dark_hex=master_score["style_meta"].get("dark_hex", "#121417"))
        for fi in range(f_target):
            frm = flist[min(fi, len(flist) - 1)]
            if proc.stdin:
                proc.stdin.write(frm.tobytes())
            written += 1
    visual_fx._close_ffmpeg_writer(proc, written, rough_mp4)
    return rough_mp4


def produce_autonomous_reel(
    output_mp4: Path | None = None,
    duration_s: float = 15.0,
    intel_path: Path = DEFAULT_INTEL,
    audio_cat_path: Path = DEFAULT_AUDIO_CAT,
    history_path: Path = DEFAULT_HISTORY,
    vo_path: Path | None = None,
    project_name: str | None = None,
    auto_approve: bool = False,
    resume_approved: bool = False,
) -> dict[str, Any]:
    os.environ["STUDIO_PROJECT_ROOT"] = str(ROOT)
    resource_governor.govern_runtime(cleanup_dir=(output_mp4.parent if output_mp4 else DEFAULT_PROJECTS_ROOT))
    ram_start = resource_governor.probe_system_memory()
    vram_start = resource_governor.probe_gpu_vram_mb()

    pname = project_name or (output_mp4.stem if output_mp4 else f"REEL_{int(time.time())}")
    proj_dir = DEFAULT_PROJECTS_ROOT / pname
    proj_dir.mkdir(parents=True, exist_ok=True)
    final_master = proj_dir / "04_FINAL_MASTER.mp4"

    brand_cfg = _load_json(DEFAULT_BRAND_CFG, {})
    intel = _load_json(intel_path)
    audio_cat = _load_json(audio_cat_path)
    history = _load_json(history_path, {"schema_version": "7.0", "recent_style_packs": [], "runs": []})

    stage1_board = proj_dir / "01_storyboard.json"
    stage1_brief = proj_dir / "01_creative_brief.md"
    beat_dir = proj_dir / "_beat_work"
    beat_dir.mkdir(parents=True, exist_ok=True)

    # STAGE 1: Creative Brief + Storyboard (with Human Gate unless --auto-approve / --resume-approved)
    if resume_approved and stage1_board.exists() and (beat_dir / "beat_plan.json").exists():
        master_score = _load_json(stage1_board)
        cond = {
            "beat_plan_path": str(beat_dir / "beat_plan.json"),
            "song_structure_path": str(beat_dir / "song_structure.json"),
        }
    else:
        cond = conduct_track(out_dir=beat_dir, duration_s=duration_s, catalog_path=audio_cat_path, history_path=history_path)
        song_struct = cond["structure"]
        master_score = plan_master_timeline(duration_s, song_struct, intel, audio_cat, history, brand_cfg=brand_cfg)
        master_score["project_name"] = pname
        stage1_board.write_text(json.dumps(master_score, indent=2, ensure_ascii=False), encoding="utf-8")
        _write_stage1_creative_brief(proj_dir, pname, master_score)

    critic_rep = critique_sequence(master_score, rubric_path=DEFAULT_RUBRIC, history_path=history_path, strict=True, require_sfx_lock=True)
    if critic_rep["status"] != "PASS":
        raise RuntimeError(f"Director Critic BLOCKED Stage 1: {json.dumps(critic_rep, indent=2, ensure_ascii=False)}")

    if not auto_approve and not resume_approved:
        return {
            "ok": True,
            "status": "AWAITING_STAGE1_APPROVAL",
            "project_dir": str(proj_dir),
            "creative_brief": str(stage1_brief),
            "storyboard": str(stage1_board),
            "critic": critic_rep,
            "message": "Stage 1 complete. Review 01_creative_brief.md & re-run with --resume-approved (or pass --auto-approve).",
        }

    tmp_dir = Path(tempfile.mkdtemp(prefix="_tmp_udir_", dir=str(proj_dir)))
    try:
        # STAGE 2: Beat-Locked Rough Cut (Story Assembly before VFX)
        rough_mp4 = proj_dir / "02_rough_cut.mp4"
        _render_stage2_rough_cut(master_score, rough_mp4)
        rough_tl = {
            "project_name": pname,
            "duration_s": master_score["duration_s"],
            "tempo_bpm": master_score["tempo_bpm"],
            "cuts": [
                {k: c[k] for k in ("shot_idx", "narrative_role", "asset_id", "start_s", "end_s", "duration_s", "story_summary")}
                for c in master_score["cuts"]
            ],
        }
        (proj_dir / "02_rough_timeline.json").write_text(json.dumps(rough_tl, indent=2, ensure_ascii=False), encoding="utf-8")

        # STAGE 3: Visual Master (GLSL + Smooth Full-Frame Blur Finale + Chromium RTL Captions + 5x3 Contact Sheet)
        visual_master_mp4 = proj_dir / "03_visual_master.mp4"
        rendered_silent = render_from_master_score(master_score, visual_master_mp4, tmp_dir)
        shutil.copy2(str(rendered_silent), str(visual_master_mp4))
        sheet_jpg = proj_dir / "03_visual_sheet.jpg"
        resource_governor.run_governed_subprocess([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(visual_master_mp4), "-vf", "fps=1,scale=324:576,tile=5x3", "-frames:v", "1", str(sheet_jpg),
        ], cooldown_s=0.0)

        # STAGE 4: Punchy Transition Mix + Acoustic SFX Audibility Gate + check_constraints.py
        sfx_json = tmp_dir / "sfx_plan.json"
        sfx_json.write_text(json.dumps(master_score["sfx_plan"], indent=2, ensure_ascii=False), encoding="utf-8")

        mix_cmd = [
            sys.executable, str(TEMPLATES_DIR / "mix_auto_video.py"),
            "--video", str(visual_master_mp4),
            "--music-mode", "free",
            "--beat-plan", str(cond["beat_plan_path"]),
            "--sfx-plan", str(sfx_json),
            "--output", str(final_master),
        ]
        if vo_path and vo_path.exists():
            mix_cmd.extend(["--vo", str(vo_path)])
        else:
            mix_cmd.append("--silent-source")

        r_mix = resource_governor.run_governed_subprocess(mix_cmd, cooldown_s=0.8)
        if r_mix.returncode != 0:
            raise RuntimeError(f"Stage 4 mix_auto_video failed (exit {r_mix.returncode}):\n{r_mix.stdout}\n{r_mix.stderr}")
        mix_info = json.loads(r_mix.stdout)

        src_audit_file = final_master.with_name(f"{final_master.stem}_audio_sources.json")
        mix_report_path = proj_dir / "04_audio_mix_report.json"
        if src_audit_file.exists():
            shutil.copy2(str(src_audit_file), str(mix_report_path))

        r_chk = resource_governor.run_governed_subprocess([
            sys.executable, str(TEMPLATES_DIR / "check_constraints.py"),
            "check-media", "--video", str(final_master), "--require-audio-log",
        ], cooldown_s=0.3)
        if r_chk.returncode != 0:
            raise RuntimeError(f"Stage 4 check_constraints FAIL:\n{r_chk.stdout}\n{r_chk.stderr}")
        chk_info = json.loads(r_chk.stdout)

        if output_mp4 is not None and output_mp4.resolve() != final_master.resolve():
            output_mp4.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(final_master), str(output_mp4))
            shutil.copy2(str(sheet_jpg), str(output_mp4.with_name(f"{output_mp4.stem}_sheet.jpg")))
            cred_src = final_master.with_name(f"{final_master.stem}_credits.txt")
            if cred_src.exists():
                shutil.copy2(str(cred_src), str(output_mp4.with_name(f"{output_mp4.stem}_credits.txt")))

        # STAGE 5: QC Signoff + Commit History
        ram_end = resource_governor.probe_system_memory()
        vram_end = resource_governor.probe_gpu_vram_mb()
        sfx_audit = mix_info.get("sfx_audibility_audit") or {}
        deltas = [float(c["sfx_delta_db"]) for c in (sfx_audit.get("cues") or []) if c.get("enforced", True)]

        signoff = {
            "schema_version": "7.0",
            "status": "AGENCY_QC_PASS",
            "project_name": pname,
            "project_dir": str(proj_dir),
            "artifacts": {
                "stage1_brief": str(stage1_brief),
                "stage1_storyboard": str(stage1_board),
                "stage2_rough_cut": str(rough_mp4),
                "stage2_timeline": str(proj_dir / "02_rough_timeline.json"),
                "stage3_visual_master": str(visual_master_mp4),
                "stage3_contact_sheet": str(sheet_jpg),
                "stage4_final_master": str(final_master),
                "stage4_audio_mix_report": str(mix_report_path),
                "stage4_credits": str(final_master.with_name(f"{final_master.stem}_credits.txt")),
            },
            "music": {
                "song_id": master_score["song_id"],
                "title": master_score["song_title"],
                "tier": master_score.get("song_tier"),
                "tempo_bpm": master_score.get("tempo_bpm"),
                "harmonic_share": master_score.get("song_harmonic_share"),
                "audiobox_ce": master_score.get("song_audiobox_ce"),
                "audiobox_pq": master_score.get("song_audiobox_pq"),
                "drum_punch_score": master_score.get("song_drum_punch_score"),
            },
            "audio_qc": {
                "ebur128": mix_info.get("qa_ebur128"),
                "sfx_audibility_status": sfx_audit.get("status"),
                "sfx_min_delta_db": min(deltas) if deltas else None,
                "sfx_max_delta_db": max(deltas) if deltas else None,
                "constraints_ok": chk_info.get("ok"),
            },
            "v50_telemetry": {
                "ram_before_free_mb": ram_start["free_ram_mb"],
                "ram_after_free_mb": ram_end["free_ram_mb"],
                "vram_before_mb": vram_start.get("used_mb"),
                "vram_after_mb": vram_end.get("used_mb"),
            },
        }
        signoff_p = proj_dir / "05_qc_signoff.json"
        signoff_p.write_text(json.dumps(signoff, indent=2, ensure_ascii=False), encoding="utf-8")

        runs = history.setdefault("runs", [])
        runs.append({
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "project_name": pname,
            "output_mp4": str(final_master).replace("\\", "/"),
            "song_id": master_score["song_id"],
            "song_rel_path": master_score["song_rel_path"],
            "song_title": master_score["song_title"],
            "pacing_archetype": master_score["pacing_archetype"],
            "style_pack": master_score["style_pack"],
            "opening_hook_id": master_score["opening_hook_id"],
            "finale_id": master_score["finale_id"],
            "clip_ids": master_score["clip_ids"],
            "sfx_files": master_score["sfx_files"],
        })
        history.setdefault("recent_style_packs", []).append(master_score["style_pack"])
        history["recent_style_packs"] = history["recent_style_packs"][-20:]
        history_path.parent.mkdir(parents=True, exist_ok=True)
        history_path.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")

        return signoff
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
        shutil.rmtree(beat_dir, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="v7.0 Real Agency 5-Stage Production Director")
    ap.add_argument("--project-name", default=None, help="Project folder inside 03_Production/projects/<PROJECT_NAME>/")
    ap.add_argument("--output", type=Path, default=None, help="Optional extra copy target MP4")
    ap.add_argument("--duration", type=float, default=15.0)
    ap.add_argument("--vo", type=Path, default=None)
    ap.add_argument("--auto-approve", action="store_true", help="Proceed through Stage 1 Human Gate automatically")
    ap.add_argument("--resume-approved", action="store_true", help="Resume an approved Stage 1 project through Stage 5")
    ap.add_argument("--legacy-autonomous-override", action="store_true", help="Explicitly unlock frozen v7.0 autonomous decision maker (bypassed by default in Agency OS)")
    args = ap.parse_args()
    if not args.legacy_autonomous_override:
        raise SystemExit(
            "AGENCY_OS_FREEZE: unified_director.py autonomous decision-making is frozen by Agency OS "
            "(09_AI_Editor/agency/AGENCY_OS.md). Creative & editorial choices belong exclusively to Employees #1-#6."
        )
    if not args.project_name and not args.output:
        ap.error("Provide --project-name and/or --output")
    res = produce_autonomous_reel(
        output_mp4=args.output,
        duration_s=args.duration,
        vo_path=args.vo,
        project_name=args.project_name,
        auto_approve=args.auto_approve,
        resume_approved=args.resume_approved,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
