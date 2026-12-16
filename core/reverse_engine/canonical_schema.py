"""Canonical 8-Layer Video Effects Taxonomy & Project-Agnostic Analysis Prompt.

100% project-agnostic and engine-agnostic: zero brand names, zero domain assumptions,
zero EffectCraft/Remotion/FFmpeg function names inside the canonical layer.
"""

from __future__ import annotations

CANONICAL_EFFECTS: dict[str, dict[str, str]] = {
    # 1. Hooks & Narrative Architecture
    "fx.hook.flash_reveal": {"category": "HOOK", "default_path": "CODE_READY", "desc": "Rapid exposure/brightness pop in the first 0.5-1.5s to interrupt scroll."},
    "fx.hook.noir_to_color": {"category": "HOOK", "default_path": "CODE_READY", "desc": "Desaturated/monochrome opening snapping into full color on the first beat."},
    "fx.hook.pre_hook_micro_cut": {"category": "HOOK", "default_path": "CODE_READY", "desc": "0.3-0.7s teaser peak-outcome frame before the main sequence."},
    "fx.hook.seamless_loop": {"category": "HOOK", "default_path": "SHOOT_REQUIRED", "desc": "Ending visual/audio motion matches opening frame for seamless replay."},

    # 2. Cinematography & Camera Motion
    "fx.camera.breath_push": {"category": "CAMERA", "default_path": "CODE_READY", "desc": "Smooth continuous slow digital scale push-in (1.00 -> 1.08) simulating motorized slider."},
    "fx.camera.punch_in_zoom": {"category": "CAMERA", "default_path": "CODE_READY", "desc": "Instantaneous scale punch-in (e.g. 1.0 -> 1.15) locked to beat or emphasis word."},
    "fx.camera.rack_focus": {"category": "CAMERA", "default_path": "CODE_READY", "desc": "Out-of-focus blur settling sharply onto subject (real or Gaussian blur rack)."},
    "fx.camera.physical_dolly": {"category": "CAMERA", "default_path": "SHOOT_REQUIRED", "desc": "Real 3D camera push-in or pull-out recorded on set."},
    "fx.camera.physical_orbit": {"category": "CAMERA", "default_path": "SHOOT_REQUIRED", "desc": "Arcing camera orbit around subject on set."},
    "fx.camera.handheld_energy": {"category": "CAMERA", "default_path": "SHOOT_REQUIRED", "desc": "Organic handheld micro-movement conveying documentary immediacy."},

    # 3. Editing & Match-Cut Mechanics
    "fx.transition.hard_cut_beat": {"category": "MATCH_CUT", "default_path": "CODE_READY", "desc": "Clean frame-accurate cut locked directly onto audio beat/transient."},
    "fx.transition.whip_pan_blur": {"category": "MATCH_CUT", "default_path": "CODE_READY", "desc": "Directional motion-blur lateral slide bridging two shots."},
    "fx.transition.iris_match": {"category": "MATCH_CUT", "default_path": "CODE_READY", "desc": "Circular alpha matte expanding from center or focal geometry."},
    "fx.transition.zoom_through": {"category": "MATCH_CUT", "default_path": "CODE_READY", "desc": "Aggressive scale-in on Shot N matching scale-out on Shot N+1."},
    "fx.transition.match_cut_shape": {"category": "MATCH_CUT", "default_path": "SHOOT_REQUIRED", "desc": "Geometric silhouette/object alignment between Shot N and Shot N+1."},
    "fx.transition.match_cut_action": {"category": "MATCH_CUT", "default_path": "SHOOT_REQUIRED", "desc": "Continuous physical action or liquid/motion trajectory across cut."},
    "fx.transition.match_cut_color": {"category": "MATCH_CUT", "default_path": "SHOOT_REQUIRED", "desc": "Dominant hue or light flash continuity bridging two scenes."},
    "fx.transition.object_mask_wipe": {"category": "MATCH_CUT", "default_path": "AI_CV_REQUIRED", "desc": "Foreground object passes across frame to wipe into next scene."},
    "fx.transition.object_anchored_match_cut": {"category": "MATCH_CUT", "default_path": "AI_CV_REQUIRED", "desc": "YOLOE + BiRefNet-Tiny isolates and aligns a shared hero object across Cut A->B while swapping background cleanly."},
    "fx.transition.flash_cutout_strobe": {"category": "MATCH_CUT", "default_path": "AI_CV_REQUIRED", "desc": "Flash Cutout Transition: solid glowing white silhouette strobe of incoming BiRefNet cutout + Invert flash + punch-in scale."},

    # 4. Time & Post-VFX
    "fx.time.speed_ramp": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Variable time-remap curve (e.g. fast 2.4x -> slow 0.5x) with motion blur."},
    "fx.time.velocity_beat_pulse": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "RIFE 4x silky velocity curve: fast 3.2x -> slow 0.25x on Kick -> burst 2.6x out."},
    "fx.time.velocity_pump_zoom_shake": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Beat-locked scale pulse (1.00->1.12->1.00), bass micro-jolt, and directional blur on every Kick."},
    "fx.time.velocity_ghost_freeze": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "3-frame freeze hold on Snare hit with translucent scaling echo trail before whip exit."},
    "fx.time.velocity_whip_ramp_chain": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Connected 2-clip velocity curve: Fast-Out 3.5x -> Kick Cut -> Fast-In 3.5x -> RIFE 0.35x."},
    "fx.time.freeze_frame": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Frame hold freezing peak action for callout or beat emphasis."},
    "fx.time.reverse_clip": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Reversed playback for impossible catch/reassembly illusion."},
    "fx.time.posterize_chop": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Reduced frame rate (e.g. 12fps) for stylized stop-motion texture."},
    "fx.vfx.impact_shake": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Short decaying camera shake triggered by bass hit or impact."},
    "fx.vfx.echo_trail": {"category": "SPEED_VFX", "default_path": "CODE_READY", "desc": "Motion ghosting/echo trail behind fast moving subject."},
    "fx.vfx.practical_overlay": {"category": "COLOR_TEXTURE", "default_path": "CODE_READY", "desc": "Screen/Add/Alpha ActionVFX practical overlay (sparks, shockwave, smoke, flare) synced to drop/YOLOE anchor."},

    # 5. Subject & Object Intelligence (AI CV / Masking / Tracking)
    "fx.cv.subject_roto": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "Foreground subject segmentation/cutout isolating subject from background."},
    "fx.cv.text_behind_subject": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "3-layer depth sandwich placing large typography behind a moving/still foreground subject."},
    "fx.cv.object_callout_track": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "2D/3D point-tracked label, line, or arrow pinned to a moving object."},
    "fx.cv.neon_outline": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "Glowing contour stroke tracing a segmented object/person."},
    "fx.cv.subject_outline_glow": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "Dilated RVM alpha contour glow tracing segmented moving subject/product."},
    "fx.cv.selective_color": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "Desaturated background while keeping segmented hero object in full color."},
    "fx.cv.magnifier_loupe": {"category": "CV_MASKING", "default_path": "CODE_READY", "desc": "Circular zoomed-in inset magnifying fine product/texture detail."},
    "fx.cv.bg_blur_replace": {"category": "CV_MASKING", "default_path": "AI_CV_REQUIRED", "desc": "Shallow depth-of-field blur or replacement applied behind segmented subject."},

    # 6. Kinetic Typography & UI/HUD
    "fx.text.kinetic_blur_rise": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Whole-word/phrase reveal combining vertical glide, opacity, and Gaussian blur-to-sharp."},
    "fx.text.word_sync_captions": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Beat/speech-timed dynamic captions with keyword color highlight, zero boxes."},
    "fx.text.word_pop_overshoot": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Spring overshoot scale pop on hero word."},
    "fx.ui.glass_card": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Translucent frosted glass badge/card with thin specular rim and light sweep."},
    "fx.ui.split_horizontal": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Full-width horizontal multi-row split stack with thin hairline dividers."},
    "fx.ui.split_vertical": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Multi-column vertical shutter split (for wide/collage assets only)."},
    "fx.ui.photo_beat_burst": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Rhythmic beat-synced stack of bright elevated photo cards over darkened backdrop."},
    "fx.ui.hud_spec_overlay": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Minimal technical telemetry/spec lines and corner crosshairs."},
    "fx.ui.finale_brand_lock": {"category": "TYPOGRAPHY_HUD", "default_path": "CODE_READY", "desc": "Clean darkened outro lockup with logo, hairline rule, CTA, and contact details."},

    # 7. Color, Lighting & Texture
    "fx.color.film_grain": {"category": "COLOR_TEXTURE", "default_path": "CODE_READY", "desc": "2-4% monochromatic film grain preventing H.264 banding on dark gradients."},
    "fx.color.halation_glow": {"category": "COLOR_TEXTURE", "default_path": "CODE_READY", "desc": "Warm highlight bloom/glow around bright specular edges."},
    "fx.color.beat_glitch": {"category": "COLOR_TEXTURE", "default_path": "CODE_READY", "desc": "3-frame digital glitch + RGB chromatic aberration hit synced to beat."},
    "fx.color.vignette_grade": {"category": "COLOR_TEXTURE", "default_path": "CODE_READY", "desc": "Global adjustment-layer contrast curve and subtle edge vignette."},
    "fx.color.light_leak": {"category": "COLOR_TEXTURE", "default_path": "CODE_READY", "desc": "Warm optical light flare/leak sweeping across transition."},

    # 8. Sound Design & Audio Engineering
    "fx.audio.beat_locked_mix": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "3-layer normalized mix (-15 LUFS, <=-1.5 dBTP) with cuts locked to beat drops."},
    "fx.audio.j_l_cut_bridge": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "0.2-0.5s audio lead (J-Cut) or tail bridge (L-Cut) smoothing scene cuts."},
    "fx.audio.lowpass_riser_drop": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "Muffled low-pass buildup + riser sweeping open into full-spectrum drop."},
    "fx.audio.pre_drop_lowpass": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "FFmpeg 450Hz lowpass underwater filter applied 0.4-0.75s before drop impact."},
    "fx.audio.silence_drop": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "150-400ms pre-reveal audio mute creating tension before impact."},
    "fx.audio.sidechain_duck": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "Dynamic music ducking under speech with smooth gap swells and 2100Hz dip."},
    "fx.audio.foley_amplified": {"category": "SOUND_DESIGN", "default_path": "CODE_READY", "desc": "Close-mic tactile Foley SFX aligned to physical gestures and cuts."},
}

HERO_EFFECT_IDS: set[str] = {
    "fx.cv.subject_outline_glow",
    "fx.cv.neon_outline",
    "fx.cv.text_behind_subject",
    "fx.cv.object_callout_track",
    "fx.cv.magnifier_loupe",
    "fx.time.speed_ramp",
    "fx.time.velocity_beat_pulse",
    "fx.time.velocity_pump_zoom_shake",
    "fx.time.velocity_ghost_freeze",
    "fx.time.velocity_whip_ramp_chain",
    "fx.vfx.practical_overlay",
    "fx.transition.object_mask_wipe",
    "fx.transition.object_anchored_match_cut",
    "fx.transition.flash_cutout_strobe",
    "fx.transition.iris_match",
    "fx.transition.whip_pan_blur",
    "fx.ui.hud_spec_overlay",
    "fx.ui.photo_beat_burst",
    "fx.hook.flash_reveal",
    "fx.color.halation_glow",
}

UNIVERSAL_ANALYSIS_PROMPT = """# ROLE & OBJECTIVE
You are a Senior Film Director, Lead VFX Compositor, Sound Designer, and Motion-Graphics Pipeline Architect.
Your job is NOT to write vague summaries. Your job is to reverse-engineer a reference video into a deterministic, machine-executable, 100% PROJECT-AGNOSTIC `universal_blueprint.json` using ONLY canonical effect IDs from our 8-layer taxonomy.

# INPUTS YOU RECEIVE
1. `telemetry.json`: Pre-computed authoritative shot boundaries (ms), BPM, beat drops, silence drops, Homography/RANSAC camera motion metrics, dominant hex palette, and audio energy curve.
   *CRITICAL RULE:* Trust `telemetry.json` timestamps (`timing_confidence: "telemetry_locked"`). Never invent contradictory timestamps.
2. `dense_shots_sheet.jpg` (and individual `shots/shot_XXX.jpg`): Visual start/mid/end frames for every shot.
3. `VIDEO.md` & `audio.png` from `rea-video`.

# STRICT ANTI-HALLUCINATION RULES
- ONLY report effects, masks, cuts, and audio cues directly observable in the frames or telemetry. Never invent effects to inflate counts.
- Separate **Real Camera Motion** (`physical_dolly`, `handheld_energy`, `physical_orbit`) from **Digital Post Motion** (`breath_push`, `punch_in_zoom`) using the Homography `inlier_ratio` and visual frame evidence.
- Stay 100% **Project-Agnostic** and **Engine-Agnostic**: do NOT mention any client/brand names or renderer function names (`rp*`, etc.). Use ONLY canonical IDs (`fx.*`).
- Classify every effect's `execution_path`:
  - `"CODE_READY"` -> Deterministic post/motion/audio effect.
  - `"AI_CV_REQUIRED"` -> Requires segmentation/tracking (`RVM`, `SAM2`, `Depth`, `OpticalFlow`).
  - `"SHOOT_REQUIRED"` -> Must be captured physically during filming.

# REQUIRED 8-LAYER ANALYSIS CHECKLIST
1. Narrative & Retention Architecture (0-1s hook, pattern interrupt interval, loop seam)
2. Cinematography & Blocking (shot size, angle, real camera move, lens/DoF)
3. Editing & Match-Cut Mechanics (cadence, beat-cuts, shape/action/color/audio match cuts, wipes, whip-pans)
4. Time & Post-VFX (speed ramps, freeze frames, reverse, posterize, impact shake, trails)
5. Subject & Object Intelligence (roto, text-behind-subject, tracked callouts, neon outline, selective color, loupe)
6. Kinetic Typography & UI/HUD (sync style, animation curve, HUD/specs, split rows/cols, photo burst)
7. Color, Lighting & Texture (hex palette, lighting signature, grain, halation, glitch, vignette)
8. Sound Design & Audio Engineering (sync offset, J/L cuts, SFX taxonomy, amplified Foley, lowpass/silence drops, ducking)

# OUTPUT FORMAT
Return ONLY one valid JSON object matching the `universal_blueprint.json` schema with:
`meta`, `global_style_dna`, `shot_by_shot_timeline` (every shot using canonical `fx.*` IDs), `reusable_effects_catalog` (each entry containing `canonical_effect_id`, `category`, `execution_path`, `parameters`, and `generic_recreation_recipe`), and `production_requirements` (`code_ready_effects`, `cv_models_needed`, `physical_shoot_requirements`).
"""
