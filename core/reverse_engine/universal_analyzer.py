#!/usr/bin/env python3
"""Layer 1 Universal Analyzer & Global Effects Library Aggregator.

Builds a 100% project-agnostic & engine-agnostic `universal_blueprint.json` from
`telemetry.json` (+ optional VLM/Vision annotations), and aggregates deduplicated
reusable techniques into `GLOBAL_EFFECTS_LIBRARY.json`.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .canonical_schema import CANONICAL_EFFECTS, HERO_EFFECT_IDS


def _infer_effects_for_shot(
    sh: dict[str, Any],
    idx: int,
    total_shots: int,
    drop_times_ms: list[int],
    silence_drops_ms: list[int],
) -> tuple[list[str], str, list[dict[str, Any]]]:
    """Infer strictly telemetry-verified canonical effects for a shot (no hallucination)."""
    ct = sh.get("camera_telemetry") or {}
    cam_cls = ct.get("homography_motion_class", "static")
    st, en = sh["start_ms"], sh["end_ms"]
    dur_ms = en - st
    effects: list[str] = []
    audio_events: list[dict[str, Any]] = []

    if idx == 0:
        if ct.get("is_monochrome"):
            effects.append("fx.hook.noir_to_color")
        if dur_ms <= 900:
            effects.append("fx.hook.pre_hook_micro_cut")

    if cam_cls in ("push_in", "pull_out"):
        effects.append("fx.camera.breath_push" if ct.get("bg_scale_delta", 0) < 0.14 else "fx.camera.physical_dolly")
    elif cam_cls in ("pan_left", "pan_right") and dur_ms < 1200:
        effects.append("fx.transition.whip_pan_blur")
    elif cam_cls == "handheld_shake":
        effects.append("fx.camera.handheld_energy")

    # Speed Ramp & Luma/Flash Spike inference directly from Stage 1 telemetry curves
    msc = ct.get("motion_speed_curve") or {}
    if msc.get("has_speed_ramp"):
        effects.append("fx.time.speed_ramp")
    if float(ct.get("luma_spike_ratio", 1.0) or 1.0) >= 1.28:
        effects.append("fx.hook.flash_reveal" if idx <= 1 else "fx.color.halation_glow")

    # Check if shot end aligns with a detected audio drop or silence drop
    on_drop = any(abs(en - d) <= 140 for d in drop_times_ms)
    if on_drop:
        audio_events.append({"timestamp_ms": en, "layer": "MUSIC_BEAT", "sound_type": "beat_drop_impact", "mixing_note": "shot_boundary_locked"})
    for sd in silence_drops_ms:
        if st <= sd <= en:
            effects.append("fx.audio.silence_drop")
            audio_events.append({"timestamp_ms": sd, "layer": "SILENCE", "sound_type": "pre_reveal_silence_drop", "mixing_note": "mute_gap"})

    rea_tr = str(sh.get("rea_transition") or "").lower()
    if "iris" in rea_tr:
        tr_id = "fx.transition.iris_match"
    elif "whip" in rea_tr or "slide" in rea_tr:
        tr_id = "fx.transition.whip_pan_blur"
    elif "zoom" in rea_tr:
        tr_id = "fx.transition.zoom_through"
    else:
        tr_id = "fx.transition.hard_cut_beat"

    if idx == total_shots - 1 and dur_ms >= 1800:
        effects.append("fx.ui.finale_brand_lock")

    return list(dict.fromkeys(effects)), tr_id, audio_events


def build_universal_blueprint(
    telemetry: dict[str, Any],
    out_path: Path,
    vision_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Generate a strict, project-agnostic `universal_blueprint.json`."""
    meta = telemetry["meta"]
    aud = telemetry.get("audio_telemetry") or {}
    shots = telemetry.get("shots") or []
    drops_ms = aud.get("drop_times_ms") or []
    sil_ms = aud.get("silence_drops_ms") or []

    timeline: list[dict[str, Any]] = []
    observed_canonicals: dict[str, dict[str, Any]] = {}

    def _register(cid: str, shot_id: int, note: str = "") -> None:
        if cid not in CANONICAL_EFFECTS:
            return
        spec = CANONICAL_EFFECTS[cid]
        if cid not in observed_canonicals:
            observed_canonicals[cid] = {
                "canonical_effect_id": cid,
                "category": spec["category"],
                "execution_path": spec["default_path"],
                "is_hero_effect": cid in HERO_EFFECT_IDS,
                "observed_in_shots": [shot_id],
                "generic_recreation_recipe": note or spec["desc"],
            }
        elif shot_id not in observed_canonicals[cid]["observed_in_shots"]:
            observed_canonicals[cid]["observed_in_shots"].append(shot_id)

    for idx, sh in enumerate(shots):
        eff_ids, tr_id, a_events = _infer_effects_for_shot(sh, idx, len(shots), drops_ms, sil_ms)
        ct = sh.get("camera_telemetry") or {}
        for cid in eff_ids:
            _register(cid, sh["shot_id"])
        _register(tr_id, sh["shot_id"])

        timeline.append({
            "shot_id": sh["shot_id"],
            "start_ms": sh["start_ms"],
            "end_ms": sh["end_ms"],
            "camera": {
                "shot_size": "UNKNOWN_NEEDS_VISION",
                "angle": "UNKNOWN_NEEDS_VISION",
                "homography_motion_class": ct.get("homography_motion_class", "static"),
                "homography_inlier_ratio": ct.get("homography_inlier_ratio", 1.0),
                "fg_motion_energy": ct.get("fg_motion_energy", 0.0),
                "subject_and_action": sh.get("rea_label") or "inspect_dense_shots_sheet",
            },
            "canonical_effects": eff_ids,
            "transition_out": {
                "canonical_effect_id": tr_id,
                "execution_path": CANONICAL_EFFECTS.get(tr_id, {}).get("default_path", "CODE_READY"),
                "mechanics_explanation": "Telemetry-detected cut boundary" + (" aligned with beat drop" if any(abs(sh["end_ms"] - d) <= 140 for d in drops_ms) else ""),
            },
            "audio_events_in_shot": a_events,
        })

    if meta.get("has_audio"):
        _register("fx.audio.beat_locked_mix", 1)

    avg_s = meta.get("avg_shot_duration_sec", 0.0)
    archetype = (
        "Fast Kinetic Hook Cut" if (avg_s and avg_s < 1.3)
        else ("Balanced Commercial Pacing" if (avg_s and avg_s < 2.6) else "Calm Editorial Hold")
    )

    blueprint: dict[str, Any] = {
        "schema_version": "2.0",
        "project_agnostic": True,
        "meta": {
            "source_video": telemetry["video_path"],
            "duration_sec": meta["duration_sec"],
            "aspect_ratio": meta["aspect_ratio"],
            "detected_bpm": meta.get("detected_bpm", 0),
            "avg_shot_duration_sec": avg_s,
            "overall_genre_archetype": archetype,
            "timing_confidence": telemetry.get("timing_confidence", "telemetry_locked"),
        },
        "global_style_dna": {
            "hook_blueprint": {
                "first_shot_duration_ms": shots[0]["end_ms"] - shots[0]["start_ms"] if shots else 0,
                "pattern_interrupt_every_sec": avg_s,
                "seamless_loop_used": False,
            },
            "color_and_texture": {
                "dominant_hex_palette": telemetry.get("dominant_hex_palette", []),
                "monochrome_opening": bool(shots and (shots[0].get("camera_telemetry") or {}).get("is_monochrome")),
            },
            "audio_engineering": {
                "loudness_lufs": meta.get("loudness_lufs"),
                "beat_drops_ms": drops_ms,
                "silence_drops_ms": sil_ms,
            },
        },
        "shot_by_shot_timeline": timeline,
        "reusable_effects_catalog": list(observed_canonicals.values()),
        "production_requirements": {
            "code_ready_effects": [e["canonical_effect_id"] for e in observed_canonicals.values() if e["execution_path"] == "CODE_READY"],
            "cv_models_needed": [e["canonical_effect_id"] for e in observed_canonicals.values() if e["execution_path"] == "AI_CV_REQUIRED"],
            "physical_shoot_requirements": [e["canonical_effect_id"] for e in observed_canonicals.values() if e["execution_path"] == "SHOOT_REQUIRED"],
        },
    }

    # Merge optional VLM/human Vision annotations cleanly without overriding locked timestamps
    if vision_overrides:
        if "meta" in vision_overrides:
            for k in ("overall_genre_archetype", "recreation_difficulty"):
                if k in vision_overrides["meta"]:
                    blueprint["meta"][k] = vision_overrides["meta"][k]
        if "global_style_dna" in vision_overrides:
            for sec, vals in vision_overrides["global_style_dna"].items():
                if isinstance(vals, dict) and isinstance(blueprint["global_style_dna"].get(sec), dict):
                    blueprint["global_style_dna"][sec].update(vals)
                else:
                    blueprint["global_style_dna"][sec] = vals
        if "shot_overrides" in vision_overrides:
            by_id = {int(s["shot_id"]): s for s in vision_overrides["shot_overrides"] if "shot_id" in s}
            for sh in blueprint["shot_by_shot_timeline"]:
                ov = by_id.get(int(sh["shot_id"]))
                if not ov:
                    continue
                if "camera" in ov and isinstance(ov["camera"], dict):
                    sh["camera"].update(ov["camera"])
                if "canonical_effects" in ov:
                    merged_eff = list(dict.fromkeys(list(sh.get("canonical_effects", [])) + [c for c in ov["canonical_effects"] if c in CANONICAL_EFFECTS]))
                    sh["canonical_effects"] = merged_eff
                if "transition_out" in ov and isinstance(ov["transition_out"], dict):
                    sh["transition_out"].update(ov["transition_out"])
                if "on_screen_graphics" in ov:
                    sh["on_screen_graphics"] = ov["on_screen_graphics"]
                if "audio_events_in_shot" in ov and ov["audio_events_in_shot"]:
                    sh["audio_events_in_shot"] = ov["audio_events_in_shot"]
        if "reusable_effects_catalog" in vision_overrides:
            for ve in vision_overrides["reusable_effects_catalog"]:
                cid = ve.get("canonical_effect_id")
                if cid and cid in CANONICAL_EFFECTS:
                    observed_canonicals[cid] = ve
            blueprint["reusable_effects_catalog"] = list(observed_canonicals.values())
            blueprint["production_requirements"] = {
                "code_ready_effects": [e["canonical_effect_id"] for e in observed_canonicals.values() if e.get("execution_path") == "CODE_READY"],
                "cv_models_needed": [e["canonical_effect_id"] for e in observed_canonicals.values() if e.get("execution_path") == "AI_CV_REQUIRED"],
                "physical_shoot_requirements": [e["canonical_effect_id"] for e in observed_canonicals.values() if e.get("execution_path") == "SHOOT_REQUIRED"],
            }

    # Strict Schema Validator & Single-Source-of-Truth Enforcer
    blueprint, validation_report = validate_and_normalize_blueprint(blueprint, telemetry)
    blueprint["schema_validation"] = validation_report

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(blueprint, indent=2, ensure_ascii=False), encoding="utf-8")
    return blueprint


def validate_and_normalize_blueprint(blueprint: dict[str, Any], telemetry: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """Enforce strict canonical IDs and lock all timestamps to telemetry.json (Single Source of Truth)."""
    tel_meta = telemetry.get("meta", {})
    tel_aud = telemetry.get("audio_telemetry", {})
    tel_shots = {int(s["shot_id"]): s for s in telemetry.get("shots", [])}
    rejected_ids: list[str] = []

    # 1. Force-lock top-level timing metadata to telemetry
    blueprint.setdefault("meta", {})
    blueprint["meta"]["duration_sec"] = tel_meta.get("duration_sec", blueprint["meta"].get("duration_sec", 0.0))
    blueprint["meta"]["aspect_ratio"] = tel_meta.get("aspect_ratio", blueprint["meta"].get("aspect_ratio", "9:16"))
    blueprint["meta"]["detected_bpm"] = tel_meta.get("detected_bpm", 0)
    blueprint["meta"]["avg_shot_duration_sec"] = tel_meta.get("avg_shot_duration_sec", 0.0)
    blueprint["meta"]["timing_confidence"] = "telemetry_locked"

    aud_dna = blueprint.setdefault("global_style_dna", {}).setdefault("audio_engineering", {})
    aud_dna["beat_drops_ms"] = tel_aud.get("drop_times_ms", [])
    aud_dna["silence_drops_ms"] = tel_aud.get("silence_drops_ms", [])
    aud_dna["loudness_lufs"] = tel_meta.get("loudness_lufs")

    # 2. Force-lock shot boundaries & strip unknown canonical IDs
    valid_timeline = []
    for sh in blueprint.get("shot_by_shot_timeline", []):
        sid = int(sh.get("shot_id", 0))
        if sid in tel_shots:
            sh["start_ms"] = tel_shots[sid]["start_ms"]
            sh["end_ms"] = tel_shots[sid]["end_ms"]
        clean_effs = []
        for cid in sh.get("canonical_effects", []):
            if cid in CANONICAL_EFFECTS:
                clean_effs.append(cid)
            else:
                rejected_ids.append(f"shot_{sid}:{cid}")
        sh["canonical_effects"] = list(dict.fromkeys(clean_effs))
        tr = sh.get("transition_out", {})
        tr_cid = tr.get("canonical_effect_id", "fx.transition.hard_cut_beat")
        if tr_cid not in CANONICAL_EFFECTS:
            rejected_ids.append(f"shot_{sid}_tr:{tr_cid}")
            tr["canonical_effect_id"] = "fx.transition.hard_cut_beat"
        valid_timeline.append(sh)
    blueprint["shot_by_shot_timeline"] = valid_timeline

    # 3. Validate catalog entries & mark Hero Effects Contract
    clean_cat = []
    for item in blueprint.get("reusable_effects_catalog", []):
        cid = item.get("canonical_effect_id")
        if cid in CANONICAL_EFFECTS:
            if item.get("execution_path") not in ("CODE_READY", "AI_CV_REQUIRED", "SHOOT_REQUIRED"):
                item["execution_path"] = CANONICAL_EFFECTS[cid]["default_path"]
            item["is_hero_effect"] = bool(item.get("is_hero_effect", cid in HERO_EFFECT_IDS))
            clean_cat.append(item)
        elif cid:
            rejected_ids.append(f"catalog:{cid}")
    blueprint["reusable_effects_catalog"] = clean_cat

    report = {
        "valid": len(rejected_ids) == 0,
        "timestamps_locked": True,
        "rejected_unknown_ids": rejected_ids,
        "validated_catalog_count": len(clean_cat),
        "hero_effects_count": sum(1 for c in clean_cat if c.get("is_hero_effect")),
    }
    return blueprint, report


def export_vision_packet(telemetry: dict[str, Any], out_dir: Path) -> Path:
    """Create a compact, context-safe Stage 2 Vision packet (including micro_fx_sheet & motion curves)."""
    compact_shots = [
        {
            "shot_id": s["shot_id"],
            "start_ms": s["start_ms"],
            "end_ms": s["end_ms"],
            "cam_ransac": (s.get("camera_telemetry") or {}).get("homography_motion_class"),
            "fg_energy": (s.get("camera_telemetry") or {}).get("fg_motion_energy"),
            "motion_speed_curve": (s.get("camera_telemetry") or {}).get("motion_speed_curve"),
            "luma_spike_ratio": (s.get("camera_telemetry") or {}).get("luma_spike_ratio"),
            "peak_timestamp_ms": (s.get("camera_telemetry") or {}).get("peak_timestamp_ms"),
            "is_monochrome": (s.get("camera_telemetry") or {}).get("is_monochrome"),
        }
        for s in telemetry.get("shots", [])
    ]
    packet = {
        "schema_version": "2.6",
        "dense_shots_sheet": telemetry.get("dense_shots_sheet"),
        "micro_fx_sheet": telemetry.get("micro_fx_sheet"),
        "audio_png": str(out_dir / "audio.png") if (out_dir / "audio.png").exists() else None,
        "meta": telemetry.get("meta"),
        "dominant_hex_palette": telemetry.get("dominant_hex_palette", []),
        "beat_drops_ms": (telemetry.get("audio_telemetry") or {}).get("drop_times_ms", []),
        "silence_drops_ms": (telemetry.get("audio_telemetry") or {}).get("silence_drops_ms", []),
        "event_sampling": telemetry.get("event_sampling", {}),
        "shots": compact_shots,
        "allowed_canonical_ids": sorted(CANONICAL_EFFECTS.keys()),
        "hero_effect_ids": sorted(HERO_EFFECT_IDS),
    }
    p = out_dir / "vision_packet.json"
    p.write_text(json.dumps(packet, indent=2, ensure_ascii=False), encoding="utf-8")
    return p


def run_gemini_vision_review(telemetry: dict[str, Any], sheet_path: Path, model_name: str = "gemini-2.5-flash") -> dict[str, Any]:
    """Optional Stage 2 headless Vision API analyzer (uses GEMINI_API_KEY / GOOGLE_API_KEY if configured)."""
    import os
    from .canonical_schema import UNIVERSAL_ANALYSIS_PROMPT

    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY / GOOGLE_API_KEY not set. Use isolated subagent vision review ($0) or set an API key.")

    from google import genai
    from google.genai import types
    from PIL import Image

    client = genai.Client(api_key=api_key)
    img = Image.open(sheet_path)
    prompt = (
        UNIVERSAL_ANALYSIS_PROMPT
        + "\n\n# TELEMETRY.JSON (AUTHORITATIVE TIMESTAMPS & RANSAC CAMERA STATS)\n"
        + json.dumps({k: telemetry[k] for k in ("meta", "dominant_hex_palette", "audio_telemetry", "shots") if k in telemetry}, ensure_ascii=False)
    )
    resp = client.models.generate_content(
        model=model_name,
        contents=[prompt, img],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return json.loads(resp.text)


def update_global_effects_library(blueprint: dict[str, Any], library_path: Path, ref_id: str) -> dict[str, Any]:
    """Deduplicate and accumulate canonical effects across all analyzed videos into GLOBAL_EFFECTS_LIBRARY.json."""
    if library_path.exists():
        lib = json.loads(library_path.read_text(encoding="utf-8"))
    else:
        lib = {"schema_version": "2.0", "updated_at": "", "total_unique_effects": 0, "effects": {}}

    effects_map: dict[str, Any] = lib.get("effects", {})
    for item in blueprint.get("reusable_effects_catalog", []):
        cid = item.get("canonical_effect_id")
        if not cid:
            continue
        if cid not in effects_map:
            effects_map[cid] = {
                "canonical_effect_id": cid,
                "category": item.get("category", CANONICAL_EFFECTS.get(cid, {}).get("category", "OTHER")),
                "execution_path": item.get("execution_path", "CODE_READY"),
                "generic_recreation_recipe": item.get("generic_recreation_recipe", ""),
                "reference_sources": [ref_id],
                "occurrence_count": 1,
            }
        else:
            entry = effects_map[cid]
            if ref_id not in entry["reference_sources"]:
                entry["reference_sources"].append(ref_id)
                entry["occurrence_count"] = len(entry["reference_sources"])

    lib["updated_at"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    lib["total_unique_effects"] = len(effects_map)
    lib["effects"] = effects_map
    library_path.parent.mkdir(parents=True, exist_ok=True)
    library_path.write_text(json.dumps(lib, indent=2, ensure_ascii=False), encoding="utf-8")
    return lib
