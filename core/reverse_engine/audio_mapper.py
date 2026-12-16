#!/usr/bin/env python3
"""Layer 2 Audio Blueprint Mapper (`universal_blueprint.json` -> `sfx_plan.json`).

Translates abstract audio/transition cues (`fx.audio.*`, `fx.transition.*`, `drop_times_ms`,
`silence_drops_ms`) into concrete, non-repeating licensed SFX cues + FFmpeg shaping windows
(`lowpass_windows`, `silence_windows`) consumed by `mix_auto_video.py --sfx-plan`.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_sfx_pools(audio_lib_dir: Path) -> tuple[dict[str, list[dict[str, Any]]], dict[str, float]]:
    """Load verified SFX from audio_sources.json + Wyzowl sync.at offsets."""
    sources_p = audio_lib_dir / "audio_sources.json"
    wyz_p = audio_lib_dir / "wyzowl-sfx-kit" / "sounds.json"

    sync_map: dict[str, float] = {}
    if wyz_p.exists():
        wdata = json.loads(wyz_p.read_text(encoding="utf-8"))
        for s in wdata.get("sounds", []):
            sync_map[f"wyzowl-sfx-kit/{s['file']}"] = float((s.get("sync") or {}).get("at", 0.0))

    pools: dict[str, list[dict[str, Any]]] = {
        "whoosh": [],
        "swish": [],
        "pop": [],
        "riser": [],
        "boom": [],
        "click": [],
        "glitch": [],
    }
    if sources_p.exists():
        reg = json.loads(sources_p.read_text(encoding="utf-8"))
        for rel, meta in (reg.get("sfx") or {}).items():
            if not isinstance(meta, dict):
                continue
            if meta.get("status") == "quarantined":
                continue
            cat = str(meta.get("category", "")).lower()
            tags = " ".join(meta.get("tags", [])).lower()
            hay = f"{rel.lower()} {cat} {tags}"
            entry = {
                "rel_path": rel,
                "sync_at": sync_map.get(rel, 0.0),
                "license": meta.get("license", "CC0-1.0"),
                "url": meta.get("original_asset_page") or "https://github.com/wyzowl/sfx-kit",
            }
            if "riser" in hay:
                pools["riser"].append(entry)
            elif "boom" in hay or "sub" in hay or "impact" in hay:
                pools["boom"].append(entry)
            elif "swish" in hay or "zip" in hay:
                pools["swish"].append(entry)
            elif "whoosh" in hay:
                pools["whoosh"].append(entry)
            elif "pop" in hay and "celebration" not in hay:
                pools["pop"].append(entry)
            elif "glitch" in hay or "digital" in hay or "electric" in hay:
                pools["glitch"].append(entry)
            elif "click" in hay or "interface" in hay or "ui" in hay:
                pools["click"].append(entry)

    # Prefer verified Wyzowl sync_at entries first for tight cut alignment
    for k in pools:
        pools[k].sort(key=lambda x: (0 if "wyzowl-sfx-kit" in x["rel_path"] else 1, x["rel_path"]))
    return pools, sync_map


def build_sfx_plan(
    blueprint: dict[str, Any],
    telemetry: dict[str, Any],
    audio_lib_dir: Path,
    out_path: Path | None = None,
    beat_plan: dict[str, Any] | None = None,
) -> dict[str, Any]:
    pools, _ = _load_sfx_pools(audio_lib_dir)
    dur_s = float((blueprint.get("meta") or {}).get("duration_sec", 15.0))
    aud = telemetry.get("audio_telemetry") or {}
    drops_ms = list(aud.get("drop_times_ms") or [])
    if beat_plan and (beat_plan.get("structure") or {}).get("main_drop_ms"):
        md = int(beat_plan["structure"]["main_drop_ms"])
        if md not in drops_ms:
            drops_ms.insert(0, md)
    sil_ms = aud.get("silence_drops_ms") or []

    last_picked: str = ""
    used_counts: dict[str, int] = {}

    def _pick(pool_name: str, fallback_pool: str = "whoosh") -> dict[str, Any]:
        nonlocal last_picked
        cands = pools.get(pool_name) or pools.get(fallback_pool) or []
        if not cands:
            return {"rel_path": "wyzowl-sfx-kit/sounds/whooshes/whoosh-medium-soft.wav", "sync_at": 0.15, "license": "CC0-1.0", "url": "https://github.com/wyzowl/sfx-kit"}
        non_last = [c for c in cands if c["rel_path"] != last_picked] or cands
        chosen = min(non_last, key=lambda c: (used_counts.get(c["rel_path"], 0), c["rel_path"]))
        last_picked = chosen["rel_path"]
        used_counts[last_picked] = used_counts.get(last_picked, 0) + 1
        return chosen

    cues: list[dict[str, Any]] = []

    def _emit_3layer_transition(hit_s: float, role_prefix: str, heavy: bool = True) -> None:
        # Layer 1: Anticipation (-450ms) with high-pass 80Hz so sub-bass stays uncluttered
        if hit_s >= 0.45:
            ris = _pick("riser", "whoosh")
            cues.append({**ris, "target_s": round(hit_s - 0.04, 3), "gain": 0.28 if heavy else 0.20, "highpass_hz": 80, "layer_role": "anticipation", "role": f"{role_prefix} anticipation"})
        # Layer 2: Impact (±10ms locked) -> punchy whoosh (HPF 80Hz) + Sub-Bass Boom when heavy
        wh = _pick("whoosh" if heavy else "swish", "whoosh")
        cues.append({**wh, "target_s": round(hit_s, 3), "gain": 0.34 if heavy else 0.28, "highpass_hz": 80, "layer_role": "impact", "role": f"{role_prefix} impact"})
        if heavy:
            bm = _pick("boom")
            cues.append({**bm, "target_s": round(hit_s, 3), "gain": 0.34, "layer_role": "impact_sub", "role": f"{role_prefix} sub-bass"})
        # Layer 3: Tail (+140ms) -> subtle tactile air/click settling into new shot
        if hit_s + 0.16 < dur_s:
            tl = _pick("click" if heavy else "swish", "pop")
            cues.append({**tl, "target_s": round(hit_s + 0.14, 3), "gain": 0.16, "highpass_hz": 100, "layer_role": "tail", "role": f"{role_prefix} tail"})

    # Opening subtle entry hit
    open_hit = _pick("boom")
    cues.append({**open_hit, "target_s": 0.035, "gain": 0.28, "layer_role": "impact_sub", "role": "Opening hook hit"})

    timeline = blueprint.get("shot_by_shot_timeline") or []
    for idx, sh in enumerate(timeline):
        end_s = round(float(sh["end_ms"]) / 1000.0, 3)
        if end_s >= dur_s - 0.5:
            continue
        tr_cid = (sh.get("transition_out") or {}).get("canonical_effect_id", "fx.transition.hard_cut_beat")
        effs = set(sh.get("canonical_effects") or [])

        if tr_cid in ("fx.transition.flash_cutout_strobe", "fx.transition.object_anchored_match_cut", "fx.transition.zoom_through"):
            _emit_3layer_transition(end_s, f"Hero cut {tr_cid.split('.')[-1]} @ {end_s:.2f}s", heavy=True)
        elif tr_cid == "fx.transition.whip_pan_blur":
            _emit_3layer_transition(end_s, f"Whip-pan @ {end_s:.2f}s", heavy=False)
        elif tr_cid == "fx.transition.iris_match":
            sfx = _pick("pop", "whoosh")
            cues.append({**sfx, "target_s": round(end_s + 0.02, 3), "gain": 0.34, "highpass_hz": 80, "layer_role": "impact", "role": f"Iris match reveal @ {end_s:.2f}s"})
        elif tr_cid == "fx.hook.flash_reveal" or "fx.hook.flash_reveal" in effs:
            _emit_3layer_transition(end_s, f"Hook flash @ {end_s:.2f}s", heavy=True)
        else:
            sfx = _pick(["whoosh", "swish", "pop", "click"][idx % 4])
            cues.append({**sfx, "target_s": round(end_s + 0.02, 3), "gain": 0.30, "highpass_hz": 80, "layer_role": "impact", "role": f"Beat cut @ {end_s:.2f}s"})

        if "fx.color.beat_glitch" in effs:
            gl = _pick("glitch", "click")
            st_s = round(float(sh["start_ms"]) / 1000.0, 3)
            cues.append({**gl, "target_s": st_s, "gain": 0.28, "highpass_hz": 120, "layer_role": "impact", "role": f"Chromatic glitch hit @ {st_s:.2f}s"})

    # Drop impacts + Pre-Drop Lowpass Windows
    catalog_ids = {e.get("canonical_effect_id") for e in blueprint.get("reusable_effects_catalog", [])}
    want_lowpass = ("fx.audio.pre_drop_lowpass" in catalog_ids) or ("fx.audio.lowpass_riser_drop" in catalog_ids)
    lowpass_windows: list[dict[str, Any]] = []
    if want_lowpass:
        for d_ms in drops_ms:
            ds = round(float(d_ms) / 1000.0, 3)
            if 1.0 <= ds <= dur_s - 0.8:
                lowpass_windows.append({"start_s": round(max(0.0, ds - 0.55), 3), "end_s": ds, "cutoff_hz": 450})
                bm = _pick("boom")
                cues.append({**bm, "target_s": ds, "gain": 0.32, "layer_role": "impact_sub", "role": f"Post-lowpass drop impact @ {ds:.2f}s"})

    # Silence drop windows (180ms pre-drop mute)
    silence_windows: list[dict[str, Any]] = []
    if "fx.audio.silence_drop" in catalog_ids and sil_ms:
        for s_ms in sil_ms[:3]:
            ss = round(float(s_ms) / 1000.0, 3)
            if 0.4 <= ss <= dur_s - 0.6:
                silence_windows.append({"start_s": ss, "end_s": round(ss + 0.18, 3)})
                bm = _pick("boom")
                cues.append({**bm, "target_s": round(ss + 0.18, 3), "gain": 0.32, "layer_role": "impact_sub", "role": f"Post-silence impact @ {ss+0.18:.2f}s"})

    if dur_s >= 3.0:
        end_hit = _pick("boom")
        cues.append({**end_hit, "target_s": round(max(0.2, dur_s - 0.45), 3), "gain": 0.24, "layer_role": "tail", "role": "Closing button-end hit"})

    plan = {
        "schema_version": "4.0",
        "duration_s": round(dur_s, 3),
        "target_lufs": -15.0,
        "lufs_range": [-15.5, -14.2],
        "max_true_peak_dbtp": -1.5,
        "cue_count": len(cues),
        "cues": cues,
        "lowpass_windows": lowpass_windows,
        "silence_windows": silence_windows,
    }
    if out_path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
    return plan
