#!/usr/bin/env python3
"""EffectCraft 2026 Production Factory & rea-video Reference-to-EffectCraft Converter.

Commands:
- build-template: Compile JSX template (+ rp_apple_motion.jsx v2.0) into .ecproj, export .ectemplate,
  and optionally render via GPU + mix audio + contact sheet.
- from-rea: Convert any `rea-video` breakdown.json (shots/rhythm/audio) directly into an editable
  EffectCraft 2026 JSX script mapped onto RP's clean cache (`clean_segments_index.json`).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RE_DIR = Path(__file__).resolve().parent / "reverse_engine"
if str(RE_DIR) not in sys.path:
    sys.path.insert(0, str(RE_DIR))
import resource_governor  # noqa: E402

EC_CLI = Path(r"C:\Program Files\ArtCraft\EffectCraft\effectcraft-cli.exe")
EC_LIB = ROOT / "09_AI_Editor" / "presets" / "auto_apple_motion.jsx"
EC_DIR = ROOT / "03_Production" / "effectcraft"
CLEAN_INDEX = ROOT / "01_Assets" / "Media_Catalog" / "00_Index" / "clean_segments_index.json"
TRENDING_SOURCES = ROOT / "03_Production" / "audio" / "trending" / "trending_sources.json"
MIX_TOOL = ROOT / "08_Templates" / "mix_auto_video.py"
CONSTRAINTS_TOOL = ROOT / "08_Templates" / "check_constraints.py"
BRAND_CONFIG = ROOT / "00_Brand" / "brand_config.json"

TEMPLATES = {
    "tpl_01": {
        "comp": "AUTO_2026_TPL_01_OriginalVsFakeBento",
        "jsx": EC_DIR / "AUTO_2026_TPL_01_OriginalVsFakeBento.jsx",
        "ecproj": EC_DIR / "AUTO_2026_TPL_01_OriginalVsFakeBento.ecproj",
        "ectemplate": EC_DIR / "AUTO_2026_TPL_01_OriginalVsFakeBento.ectemplate",
        "beat_plan": ROOT / "03_Production" / "beats" / "trend_afro_house" / "beat_plan.json",
        "out_mp4": ROOT / "04_Rendered" / "reels" / "AUTO_EC_TPL_01_OriginalVsFakeBento.mp4",
    },
    "tpl_02": {
        "comp": "AUTO_2026_TPL_02_OilPourMatchSuspension",
        "jsx": EC_DIR / "AUTO_2026_TPL_02_OilPourMatchSuspension.jsx",
        "ecproj": EC_DIR / "AUTO_2026_TPL_02_OilPourMatchSuspension.ecproj",
        "ectemplate": EC_DIR / "AUTO_2026_TPL_02_OilPourMatchSuspension.ectemplate",
        "beat_plan": ROOT / "03_Production" / "beats" / "trend_montagem_phonk" / "beat_plan.json",
        "out_mp4": ROOT / "04_Rendered" / "reels" / "AUTO_EC_TPL_02_OilPourMatchSuspension.mp4",
    },
    "tpl_03": {
        "comp": "AUTO_2026_TPL_03_PartsPhotoBurstSpecs",
        "jsx": EC_DIR / "AUTO_2026_TPL_03_PartsPhotoBurstSpecs.jsx",
        "ecproj": EC_DIR / "AUTO_2026_TPL_03_PartsPhotoBurstSpecs.ecproj",
        "ectemplate": EC_DIR / "AUTO_2026_TPL_03_PartsPhotoBurstSpecs.ectemplate",
        "beat_plan": ROOT / "03_Production" / "beats" / "trend_afro_house" / "beat_plan.json",
        "out_mp4": ROOT / "04_Rendered" / "reels" / "AUTO_EC_TPL_03_PartsPhotoBurstSpecs.mp4",
    },
}


def _run(cmd: list[str], stdin_text: str | None = None, cooldown_s: float = 0.0) -> subprocess.CompletedProcess[str]:
    return resource_governor.run_governed_subprocess(cmd, cooldown_s=cooldown_s, input_text=stdin_text)


def _enrich_trending_credits(out_mp4: Path, beat_plan_path: Path) -> None:
    """Append trending Audius track metadata to *_credits.txt when mixing from a trending beat plan."""
    credits_path = out_mp4.parent / f"{out_mp4.stem}_credits.txt"
    if not credits_path.exists() or not TRENDING_SOURCES.exists():
        return
    txt = credits_path.read_text(encoding="utf-8")
    if "TRENDING MUSIC UPLOAD CREDITS" in txt:
        return
    sources = json.loads(TRENDING_SOURCES.read_text(encoding="utf-8-sig"))
    bp_audio = ""
    if beat_plan_path.exists():
        bp = json.loads(beat_plan_path.read_text(encoding="utf-8-sig"))
        bp_audio = str(bp.get("audio_file") or bp.get("source_audio") or bp.get("track") or "")
    matched = next((s for s in sources if s["file"] in txt or s["file"] in bp_audio), None)
    if not matched:
        return
    block = "\n".join([
        "",
        "--- TRENDING MUSIC UPLOAD CREDITS (Copy-Paste for Caption) ---",
        f"Track: {matched['title']}",
        f"Artist: {matched['artist']}",
        f"Genre: {matched['genre']}",
        f"Source URL: {matched['url']}",
        f"Suggested Credit Line: Music: {matched['title']} — {matched['artist']}",
    ])
    credits_path.write_text(txt.rstrip() + "\n" + block + "\n", encoding="utf-8")


def compile_and_render(tpl_key: str, do_render: bool = False, do_export_template: bool = True) -> dict:
    resource_governor.govern_runtime()
    cfg = TEMPLATES[tpl_key]
    if not EC_CLI.exists():
        raise FileNotFoundError(f"effectcraft-cli.exe not found at {EC_CLI}")
    if not EC_LIB.exists() or not cfg["jsx"].exists():
        raise FileNotFoundError(f"Missing JSX files for {tpl_key}")

    bundled = EC_DIR / f"_bundled_{cfg['jsx'].name}"
    bundled.write_text(
        EC_LIB.read_text(encoding="utf-8") + "\n\n" + cfg["jsx"].read_text(encoding="utf-8"),
        encoding="utf-8",
    )

    r_build = _run([str(EC_CLI), "--empty", "script", str(bundled), "--save-as", str(cfg["ecproj"])])
    bundled.unlink(missing_ok=True)
    if r_build.returncode != 0:
        raise RuntimeError(f"EffectCraft build failed:\n{r_build.stdout}\n{r_build.stderr}")

    res = {"ok": True, "template": tpl_key, "ecproj": str(cfg["ecproj"])}

    if do_export_template:
        comp_name = cfg["comp"]
        eg_steps = [
            {"command": "essential.setPrimary", "params": {"comp": comp_name}},
            {"command": "essential.setName", "params": {"comp": comp_name, "name": comp_name}},
            {"command": "essential.addProperty", "params": {"comp": comp_name, "layer": "Finale_Brand", "path": "Text.Source Text", "name": "Outro Title"}},
            {"command": "essential.addProperty", "params": {"comp": comp_name, "layer": "Finale_Handle", "path": "Text.Source Text", "name": "Outro Handle"}},
            {"command": "essential.addProperty", "params": {"comp": comp_name, "layer": "Finale_Loc", "path": "Text.Source Text", "name": "Outro Location"}},
            {"command": "essential.addMedia", "params": {"layer": "Finale_RP_Logo", "name": "Outro Logo"}},
            {"command": "essential.exportTemplate", "params": {
                "comp": comp_name,
                "path": str(cfg["ectemplate"]).replace("\\", "/"),
                "name": comp_name,
            }},
        ]
        r_tpl = _run(
            [str(EC_CLI), "--project", str(cfg["ecproj"]), "--save", "run", "--commands", "-"],
            stdin_text=json.dumps(eg_steps),
        )
        res["template_saved"] = (r_tpl.returncode == 0)
        if r_tpl.returncode == 0 and cfg["ectemplate"].exists():
            res["ectemplate"] = str(cfg["ectemplate"])
            res["ectemplate_bytes"] = cfg["ectemplate"].stat().st_size
        else:
            res["template_error"] = (r_tpl.stderr or r_tpl.stdout).strip()

    if do_render:
        raw_mp4 = cfg["out_mp4"].parent / "_raw" / f"{cfg['out_mp4'].stem}_ec_raw.mp4"
        raw_mp4.parent.mkdir(parents=True, exist_ok=True)
        r_ren = _run([
            str(EC_CLI), "--project", str(cfg["ecproj"]), "--gpu",
            "render", "--format", "h264", "--fps", "30", "--bitrate", "10000", "--audio", "off",
            "--out", str(raw_mp4),
        ], cooldown_s=1.2)
        if r_ren.returncode != 0:
            raise RuntimeError(f"EffectCraft render failed:\n{r_ren.stdout}\n{r_ren.stderr}")

        r_mix = _run([
            sys.executable, str(MIX_TOOL),
            "--video", str(raw_mp4), "--silent-source",
            "--beat-plan", str(cfg["beat_plan"]), "--cc0-only",
            "--output", str(cfg["out_mp4"]),
        ])
        if r_mix.returncode != 0:
            raise RuntimeError(f"Audio mix failed:\n{r_mix.stdout}\n{r_mix.stderr}")

        _enrich_trending_credits(cfg["out_mp4"], cfg["beat_plan"])

        r_chk = _run([
            sys.executable, str(CONSTRAINTS_TOOL),
            "check-media", "--video", str(cfg["out_mp4"]), "--require-audio-log",
        ])
        res["rendered_mp4"] = str(cfg["out_mp4"])
        res["media_check"] = json.loads(r_chk.stdout) if r_chk.returncode == 0 else r_chk.stdout

    return res


def convert_rea_breakdown_to_jsx(breakdown_path: Path, out_jsx: Path, max_dur: float = 15.0) -> dict:
    """Port a `rea-video` breakdown.json into an EffectCraft 2026 JSX build script mapped to the project's clean cache."""
    data = json.loads(breakdown_path.read_text(encoding="utf-8-sig"))
    idx = json.loads(CLEAN_INDEX.read_text(encoding="utf-8"))
    hd_pool = [x["cached_path"].replace("\\", "/") for x in idx.get("tier1_hd_clean_slices", []) if x.get("cached_path")]
    if not hd_pool:
        raise ValueError(f"No tier1_hd_clean_slices found in {CLEAN_INDEX}. Run build_clean_cache.py first.")

    brand_name = "المهندس إكسبريس"
    handle = "@almohandes.express"
    subtitle = "قطع غيار أصلية · زيوت · عفشة"
    if BRAND_CONFIG.exists():
        bcfg = json.loads(BRAND_CONFIG.read_text(encoding="utf-8-sig"))
        brand_name = bcfg.get("brand_name", brand_name)
        handle = bcfg.get("handle", handle)
        subtitle = bcfg.get("subtitle_default", subtitle)

    logo_posix = (ROOT / "00_Brand" / "logo" / "logo_white_transparent.png").as_posix()
    shots = data.get("shots") or data.get("timeline") or []
    lines = [
        f"// Auto-generated from rea-video breakdown: {breakdown_path.name}",
        "(function () {",
        f'  var COMP_W = 1080, COMP_H = 1920, DUR = {min(max_dur, 18.0):.2f}, FPS = 30;',
        f'  var LOGO = "{logo_posix}";',
        f'  var comp = app.project.items.addComp("REA_{out_jsx.stem}", COMP_W, COMP_H, 1, DUR, FPS);',
        "  comp.bgColor = AUTO_PALETTE.DARK; comp.motionBlur = true;",
        "  var cache = {}; function imp(p){ if(!cache[p]) cache[p]=app.project.importFile(new ImportOptions(File(p))); return cache[p]; }",
    ]
    cur_t = 0.0
    ported = 0
    for i, sh in enumerate(shots):
        sdur = float(sh.get("duration") or (float(sh.get("end", cur_t + 1.5)) - float(sh.get("start", cur_t))))
        sdur = max(0.5, min(2.6, sdur))
        if cur_t >= max_dur - 2.2:
            break
        end_t = min(max_dur - 2.1, cur_t + sdur)
        clip = hd_pool[i % len(hd_pool)]
        lines.append(f'  var sh_{i} = rpAddClip(comp, imp, "REA_Shot_{i}", "{clip}", {cur_t:.3f}, {end_t + 0.04:.3f}, 0.0, false);')
        if i == 0:
            lines.append(f"  rpHookNoirPreFlash(sh_{i}, 0.0, {min(end_t, 1.2):.3f}, -90);")
        elif i % 3 == 1:
            lines.append(f"  rpIrisMatchCut(comp, sh_{i}, {cur_t:.3f}, 0.28, [540, 960]);")
        elif i % 3 == 2:
            lines.append(f"  rpBeatGlitchHit(sh_{i}, {cur_t:.3f}, 3);")
        cur_t = end_t
        ported += 1

    lines.append(f'  rpBuildFinaleBrandLock(comp, imp, "{hd_pool[-1]}", LOGO, {cur_t:.3f}, DUR, "{brand_name}", "{handle}", "{subtitle}");')
    lines.append("  rpAddGlobalGrade(comp, DUR); app.project.activeItem = comp; return \"REA_EC_BUILT\";")
    lines.append("})();")

    out_jsx.parent.mkdir(parents=True, exist_ok=True)
    out_jsx.write_text("\n".join(lines), encoding="utf-8")
    return {"ok": True, "out_jsx": str(out_jsx), "shots_ported": ported}


def convert_blueprint_to_jsx(
    blueprint_path: Path,
    profile_path: Path,
    engine_path: Path,
    out_jsx: Path,
    report_out: Path | None = None,
    max_dur: float = 15.0,
    telemetry_path: Path | None = None,
    sfx_plan_out: Path | None = None,
    allow_fallback: bool = False,
    run_critic: bool = False,
    strict_critic: bool = False,
) -> dict:
    """Adapt a project-agnostic `universal_blueprint.json` onto `--profile` & `--engine`, emit JSX + CV Assets + SFX Plan."""
    templates_dir = Path(__file__).resolve().parent
    if str(templates_dir) not in sys.path:
        sys.path.insert(0, str(templates_dir))
    from reverse_engine.audio_mapper import build_sfx_plan
    from reverse_engine.effect_mapper import map_blueprint
    from reverse_engine.paths import resolve_workspace
    from reverse_engine.shot_matcher import match_blueprint_shots
    import visual_fx

    ws_root = resolve_workspace()
    bp = json.loads(blueprint_path.read_text(encoding="utf-8-sig"))
    profile = json.loads(profile_path.read_text(encoding="utf-8-sig"))
    engine = json.loads(engine_path.read_text(encoding="utf-8-sig"))

    tel_p = telemetry_path or (blueprint_path.parent / "telemetry.json")
    telemetry = json.loads(tel_p.read_text(encoding="utf-8-sig")) if tel_p.exists() else {}

    report = map_blueprint(bp, engine, profile)
    rep_path = report_out or out_jsx.with_suffix(".mapping_report.json")
    out_jsx.parent.mkdir(parents=True, exist_ok=True)
    if report.get("status") == "BLOCKED_MISSING_HERO_FX" and not allow_fallback:
        rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        return {
            "ok": False,
            "status": "BLOCKED_MISSING_HERO_FX",
            "engine": engine.get("engine_name"),
            "mapping_report": str(rep_path),
            "blocked_hero_effects": report.get("blocked_hero_effects", []),
            "summary": report["summary"],
        }

    idx_path = ws_root / profile.get("clean_index_path", "01_Assets/Media_Catalog/00_Index/clean_segments_index.json")
    shot_match = match_blueprint_shots(bp, idx_path, profile)
    clip_by_shot = {
        int(m["shot_id"]): str(m["matched_path"]).replace("\\", "/")
        for m in shot_match.get("matches", [])
    }

    idx = json.loads(idx_path.read_text(encoding="utf-8-sig"))
    hd_pool = [x["cached_path"].replace("\\", "/") for x in idx.get("tier1_hd_clean_slices", []) if x.get("cached_path")]
    if not hd_pool:
        raise ValueError(f"No tier1_hd_clean_slices found in {idx_path}")
    photo_pool = [
        str(p).replace("\\", "/")
        for v in (idx.get("tier3_curated_photos") or {}).values()
        for p in (v if isinstance(v, list) else [])
    ]

    sfx_out = sfx_plan_out or out_jsx.with_suffix(".sfx_plan.json")
    audio_lib_dir = ws_root / profile.get("audio_library_path", "01_Assets/audio_library")
    sfx_plan = build_sfx_plan(bp, telemetry, audio_lib_dir, out_path=sfx_out)

    logo_posix = (ws_root / profile.get("logo_full_path", "00_Brand/logo/logo_white_transparent.png")).as_posix()
    brand_name = profile.get("brand_name", "Brand")
    handle = profile.get("handle", "@brand")
    subtitle = profile.get("subtitle", "")

    dur_sec = min(max_dur, max(5.0, float(bp.get("meta", {}).get("duration_sec", max_dur))))
    timeline = report.get("mapped_timeline", [])
    has_finale = any(m["canonical_id"] == "fx.ui.finale_brand_lock" for sh in timeline for m in sh.get("shot_modules", []))
    body_limit = dur_sec - 2.2 if not has_finale else dur_sec
    is_effectcraft = "effectcraft" in str(engine.get("engine_name", "effectcraft")).lower()

    lines = [
        f"// Auto-generated from universal_blueprint: {blueprint_path.name}",
        f"// Profile: {profile.get('project_id')} | Engine: {engine.get('engine_name')} | Avg Shot Match: {shot_match['avg_shot_match_score']}",
        "(function () {",
        f"  var COMP_W = 1080, COMP_H = 1920, DUR = {dur_sec:.2f}, FPS = 30;",
        f'  var LOGO = "{logo_posix}";',
        f'  var comp = app.project.items.addComp("BP_{out_jsx.stem}", COMP_W, COMP_H, 1, DUR, FPS);',
        "  comp.bgColor = AUTO_PALETTE.DARK; comp.motionBlur = true;",
        "  var cache = {}; function imp(p){ if(!cache[p]) cache[p]=app.project.importFile(new ImportOptions(File(p))); return cache[p]; }",
    ]

    cur_t = 0.0
    ported = 0
    glow_clips_generated: list[str] = []
    tracked_callouts_generated: list[str] = []
    anchored_cuts_generated: list[str] = []
    accent_hex = profile.get("accent_hex", "#D4AF37")
    cv_cache_dir = out_jsx.resolve().parent / "_cv_assets"
    match_by_shot_id = {int(m["shot_id"]): m for m in shot_match.get("matches", [])}

    for i, sh in enumerate(timeline):
        st = max(0.0, float(sh["start_ms"]) / 1000.0)
        en = min(body_limit, float(sh["end_ms"]) / 1000.0)
        if st >= body_limit - 0.35 or en <= st + 0.15:
            continue
        clip = clip_by_shot.get(int(sh["shot_id"]), hd_pool[i % len(hd_pool)])
        is_last_shot = (i == len(timeline) - 1)
        mods = [m["module"] for m in sh.get("shot_modules", [])]
        if is_last_shot and "rpBuildFinaleBrandLock" in mods:
            lines.append(f'  rpBuildFinaleBrandLock(comp, imp, "{clip}", LOGO, {st:.3f}, {dur_sec:.3f}, "{brand_name}", "{handle}", "{subtitle}");')
            cur_t = dur_sec
            ported += 1
            break

        # Pre-process Object Isolation + Volumetric Outline Glow via IS-Net/U2Net ONNX when requested
        if is_effectcraft and any(m in ("visual_fx.outline_glow_general", "visual_fx.rvm_outline_glow") for m in mods):
            glow_out = cv_cache_dir / f"{Path(clip).stem}_{accent_hex.lstrip('#')}_glow.mp4"
            if not glow_out.exists():
                visual_fx.rvm_outline_glow(Path(clip), glow_out, glow_hex=accent_hex, thickness_px=7, engine="general")
            clip = glow_out.resolve().as_posix()
            glow_clips_generated.append(clip)

        # Special composite layouts: 3-Row Horizontal Split & Photo Beat-Burst
        if is_effectcraft and "rpHorizontalRowSlot" in mods:
            c0 = hd_pool[(i + 1) % len(hd_pool)]
            c1 = hd_pool[(i + 2) % len(hd_pool)]
            lines.append(f'  var sh_{i} = rpHorizontalRowSlot(comp, imp, "BP_Row0_{i}", "{clip}", 0, {st:.3f}, {min(dur_sec, en + 0.15):.3f}, 0.0, true, 0);')
            lines.append(f'  rpHorizontalRowSlot(comp, imp, "BP_Row1_{i}", "{c0}", 1, {st + 0.06:.3f}, {min(dur_sec, en + 0.15):.3f}, 0.0, false, 0);')
            lines.append(f'  rpHorizontalRowSlot(comp, imp, "BP_Row2_{i}", "{c1}", 2, {st + 0.12:.3f}, {min(dur_sec, en + 0.15):.3f}, 0.0, true, 0);')
        elif is_effectcraft and "rpPhotoBeatBurst" in mods and photo_pool:
            lines.append(f'  var sh_{i} = rpAddClip(comp, imp, "BP_Shot_{i}", "{clip}", {st:.3f}, {min(dur_sec, en + 0.20):.3f}, 0.0, false);')
            burst_imgs = [photo_pool[(i + k) % len(photo_pool)] for k in range(min(3, len(photo_pool)))]
            span = max(0.35, en - st)
            bt_list = [round(st + k * (span / max(1, len(burst_imgs))), 3) for k in range(len(burst_imgs))]
            lines.append(f"  rpPhotoBeatBurst(comp, imp, {json.dumps(burst_imgs)}, {json.dumps(bt_list)}, {en:.3f});")
        else:
            # Extend previous shot briefly under Iris wipes
            lines.append(f'  var sh_{i} = rpAddClip(comp, imp, "BP_Shot_{i}", "{clip}", {st:.3f}, {min(dur_sec, en + 0.30):.3f}, 0.0, false);')
        tr_mod = sh.get("transition_module", "rpHardCutClean")
        if is_effectcraft and tr_mod == "visual_fx.object_anchored_match_cut" and i > 0:
            prev_clip = clip_by_shot.get(int(timeline[i - 1]["shot_id"]), hd_pool[(i - 1) % len(hd_pool)])
            m_prev = match_by_shot_id.get(int(timeline[i - 1]["shot_id"]), {})
            m_cur = match_by_shot_id.get(int(sh["shot_id"]), {})
            ex_l = [o.get("label") for o in (m_prev.get("exit_objects") or []) if o.get("label")]
            en_l = [o.get("label") for o in (m_cur.get("entry_objects") or []) if o.get("label")]
            shared = next((lbl for lbl in ex_l if lbl in en_l), None) or (en_l[0] if en_l else "car wheel")
            cut_mp4 = cv_cache_dir / f"anchored_cut_{i - 1}_{i}.mp4"
            if not cut_mp4.exists():
                visual_fx.object_anchored_match_cut(
                    Path(prev_clip), Path(clip), cut_mp4,
                    prompt=str(shared), trans_dur_s=0.42, lead_in_s=0.0, lead_out_s=0.0,
                    rim_glow_hex=accent_hex,
                )
            anchored_cuts_generated.append(cut_mp4.resolve().as_posix())
            lines.append(f'  rpAddClip(comp, imp, "AnchoredCut_{i}", "{cut_mp4.resolve().as_posix()}", {max(0.0, st - 0.21):.3f}, {min(dur_sec, st + 0.21):.3f}, 0.0, false);')
        elif is_effectcraft and tr_mod == "visual_fx.flash_cutout_transition" and i > 0:
            prev_clip = clip_by_shot.get(int(timeline[i - 1]["shot_id"]), hd_pool[(i - 1) % len(hd_pool)])
            m_cur = match_by_shot_id.get(int(sh["shot_id"]), {})
            en_l = [o.get("label") for o in (m_cur.get("entry_objects") or []) if o.get("label")]
            prompt_str = ", ".join(en_l[:3]) if en_l else "car, tire, oil bottle, person"
            fc_mp4 = cv_cache_dir / f"flash_cutout_{i - 1}_{i}.mp4"
            if not fc_mp4.exists():
                visual_fx.flash_cutout_transition(
                    Path(prev_clip), Path(clip), fc_mp4,
                    prompt=prompt_str, lead_in_s=0.65, lead_out_s=0.45,
                )
            anchored_cuts_generated.append(fc_mp4.resolve().as_posix())
            lines.append(f'  rpAddClip(comp, imp, "FlashCutout_{i}", "{fc_mp4.resolve().as_posix()}", {max(0.0, st - 0.65):.3f}, {min(dur_sec, st + 0.45):.3f}, 0.0, false);')
        elif tr_mod == "rpIrisMatchCut" and i > 0:
            lines.append(f"  rpIrisMatchCut(comp, sh_{i}, {st:.3f}, 0.28, [540, 960]);")
        elif tr_mod == "rpWhipPanIn":
            lines.append(f"  rpWhipPanIn(sh_{i}, {st:.3f}, 860, 90);")
        elif tr_mod == "rpZoomThrough":
            lines.append(f"  rpZoomThrough(sh_{i}, {st:.3f}, 0.24, 126);")

        if is_effectcraft:
            for mod in mods:
                if mod == "rpExposureFlash":
                    lines.append(f"  rpExposureFlash(sh_{i}, {st:.3f}, 1.35, 5);")
                elif mod == "rpHalationBloomFlash":
                    lines.append(f"  rpHalationBloomFlash(sh_{i}, {max(st, en - 0.16):.3f}, 0.24);")
                elif mod == "rpAppleBreath":
                    lines.append(f"  rpAppleBreath(sh_{i}, {st:.3f}, {en:.3f}, 100, 108);")
                elif mod == "rpRackFocusIn":
                    lines.append(f"  rpRackFocusIn(sh_{i}, {st:.3f}, 0.30, 22);")
                elif mod == "rpSpeedRampClip":
                    lines.append(f"  rpSpeedRampClip(sh_{i}, {st:.3f}, {en:.3f}, 3.2, 0.35);")
                elif mod == "rpBeatGlitchHit":
                    lines.append(f"  rpBeatGlitchHit(sh_{i}, {st:.3f}, 3);")
                elif mod == "rpImpactShake":
                    lines.append(f"  rpImpactShake(sh_{i}, {st:.3f}, 16, 6);")
                elif mod == "rpMagnifierLoupe":
                    lines.append(f'  rpMagnifierLoupe(comp, sh_{i}, {st:.3f}, {en:.3f}, 540, 940, 165, 175, "{accent_hex}");')
                elif mod == "rpTrackedCallout":
                    trk_json = cv_cache_dir / f"shot_{i}_{Path(clip).stem}_track.json"
                    if not trk_json.exists():
                        trk = visual_fx.track_object_points(Path(clip), trk_json, t_start=0.0, t_end=max(0.5, en - st), max_points=14)
                    else:
                        trk = json.loads(trk_json.read_text(encoding="utf-8-sig"))
                    tracked_callouts_generated.append(str(trk_json))
                    lines.append(f'  rpTrackedCallout(comp, {json.dumps(trk.get("points", [[0.0, 540, 960]]))}, null, {st:.3f}, {en:.3f}, "{accent_hex}", 150, -130);')
                elif mod == "rpHardCutClean":
                    lines.append(f"  rpHardCutClean(sh_{i}, {st:.3f}, {en:.3f});")
        cur_t = en
        ported += 1

    if cur_t < dur_sec - 0.5:
        fallback_clip = clip_by_shot.get(int(timeline[-1]["shot_id"]), hd_pool[-1]) if timeline else hd_pool[-1]
        lines.append(f'  rpBuildFinaleBrandLock(comp, imp, "{fallback_clip}", LOGO, {cur_t:.3f}, DUR, "{brand_name}", "{handle}", "{subtitle}");')
    lines.append('  rpAddGlobalGrade(comp, DUR); app.project.activeItem = comp; return "BP_EC_BUILT";')
    lines.append("})();")

    out_jsx.parent.mkdir(parents=True, exist_ok=True)
    if is_effectcraft:
        out_jsx.write_text("\n".join(lines), encoding="utf-8")
    else:
        # Non-EffectCraft engine (e.g. FFmpeg pure): emit a descriptive FFmpeg/shell blueprint script instead of JSX
        ff_lines = [
            f"# Auto-generated for engine: {engine.get('engine_name')} | profile: {profile.get('project_id')}",
            f"# Avg Shot Match Score: {shot_match['avg_shot_match_score']}",
            f"# Matched Clips: {len(shot_match['matches'])} | SFX Cues: {len(sfx_plan.get('cues', []))}",
        ]
        for m in shot_match["matches"]:
            ff_lines.append(f"# Shot {m['shot_id']}: {m['matched_clip_id']} ({m['matched_shot_size']}, {m['matched_motion']}, score={m['match_score']}) -> {m['matched_path']}")
        out_jsx.write_text("\n".join(ff_lines), encoding="utf-8")

    report["shot_matching"] = shot_match
    report["generated_assets"] = {
        "glow_clips": glow_clips_generated,
        "tracked_callouts": tracked_callouts_generated,
        "anchored_match_cuts": anchored_cuts_generated,
    }
    cue_count = len(sfx_plan.get("cues", []))
    report["sfx_plan"] = {
        "path": str(sfx_out),
        "cue_count": cue_count,
        "lowpass_windows": len(sfx_plan.get("lowpass_windows", [])),
        "silence_windows": len(sfx_plan.get("silence_windows", [])),
    }
    rep_path = report_out or out_jsx.with_suffix(".mapping_report.json")
    if run_critic or strict_critic:
        from reverse_engine.director_critic import critique_sequence
        critic_cuts = [
            {
                "transition_id": sh.get("transition_module", "rpHardCutClean"),
                "duration_ms": 260,
                "exit_motion": ((bp.get("shot_by_shot_timeline") or [{}])[idx].get("camera") or {}).get("homography_motion_class", "static"),
            }
            for idx, sh in enumerate(timeline)
        ]
        critic_rep = critique_sequence(
            {"style_pack": profile.get("preferred_style_pack", "KINETIC_AUTO"), "cuts": critic_cuts},
            strict=strict_critic,
        )
        report["director_critic"] = critic_rep
        if critic_rep.get("status") == "FAIL":
            rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
            return {
                "ok": False,
                "status": "BLOCKED_BY_DIRECTOR_CRITIC",
                "director_critic": critic_rep,
                "mapping_report": str(rep_path),
            }
    rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "ok": True,
        "status": report.get("status", "PASS"),
        "engine": engine.get("engine_name"),
        "out_artifact": str(out_jsx),
        "sfx_plan": str(sfx_out),
        "sfx_cue_count": cue_count,
        "lowpass_windows": len(sfx_plan.get("lowpass_windows", [])),
        "silence_windows": len(sfx_plan.get("silence_windows", [])),
        "avg_shot_match_score": shot_match["avg_shot_match_score"],
        "generated_assets": report["generated_assets"],
        "mapping_report": str(rep_path),
        "silence_windows": len(sfx_plan.get("silence_windows", [])),
        "avg_shot_match_score": shot_match["avg_shot_match_score"],
        "mapping_report": str(rep_path),
        "shots_ported": ported,
        "summary": report["summary"],
        "mapped": report["mapped"],
        "new_modules_needed": report["new_modules_needed"],
        "shoot_required": report["shoot_required"],
        "profile_overrides": report["profile_overrides"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="EffectCraft 2026 Template Factory & Universal Blueprint Converter.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build")
    b.add_argument("--template", choices=list(TEMPLATES.keys()) + ["all"], required=True)
    b.add_argument("--render", action="store_true")

    fr = sub.add_parser("from-rea")
    fr.add_argument("--breakdown", required=True, type=Path)
    fr.add_argument("--out-jsx", required=True, type=Path)
    fr.add_argument("--max-dur", type=float, default=15.0)

    fb = sub.add_parser("from-blueprint")
    fb.add_argument("--blueprint", required=True, type=Path)
    fb.add_argument("--profile", required=True, type=Path)
    fb.add_argument("--engine", required=True, type=Path)
    fb.add_argument("--out-jsx", required=True, type=Path)
    fb.add_argument("--report-out", type=Path, default=None)
    fb.add_argument("--telemetry", type=Path, default=None)
    fb.add_argument("--sfx-plan-out", type=Path, default=None)
    fb.add_argument("--max-dur", type=float, default=15.0)
    fb.add_argument("--allow-fallback", action="store_true", help="Allow building even if a Hero Effect is missing")
    fb.add_argument("--critic", action="store_true", help="Run Director Critic rubric gate before returning ok")
    fb.add_argument("--strict-critic", action="store_true", help="Fail on style-pack repeats and warnings too")

    args = ap.parse_args()
    resource_governor.govern_runtime()
    if args.cmd == "build":
        keys = list(TEMPLATES.keys()) if args.template == "all" else [args.template]
        out = [compile_and_render(k, do_render=args.render) for k in keys]
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 0
    elif args.cmd == "from-rea":
        print(json.dumps(convert_rea_breakdown_to_jsx(args.breakdown, args.out_jsx, args.max_dur), indent=2, ensure_ascii=False))
        return 0
    else:
        res = convert_blueprint_to_jsx(
            args.blueprint,
            args.profile,
            args.engine,
            args.out_jsx,
            args.report_out,
            args.max_dur,
            args.telemetry,
            args.sfx_plan_out,
            args.allow_fallback,
            args.critic,
            args.strict_critic,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0 if res.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
