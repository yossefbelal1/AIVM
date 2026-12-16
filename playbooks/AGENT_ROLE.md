# AI Creative Studio — Agent Roles, Execution Loop & Quality Scoring

Before creating any EffectCraft project, keyframe, or render, execute the following **5 functional roles sequentially** and pass clear concrete artifacts from each stage to the next. Never jump directly to timeline editing before Stage 3 finishes.

---

## 0. Autonomous Creative Director Protocol (`Real Agency 5-Stage Production Pipeline`)

Project-agnostic directive governing Antigravity across ANY client or campaign inside `03_Production/projects/<PROJECT_NAME>/`:
1. **Intentional Story Arc Over Random Montage:** Never assemble random clips just to avoid repeats. Start Stage 1 (`01_creative_brief.md` + `01_storyboard.json`) by inspecting `ASSET_INTELLIGENCE.json` (9D metrics + `story_card.short_story` + `story_card.event_beats` + `story_card.clean_text_zone`) and `CREATIVE_MATCH_GRAPH.json`, building a coherent narrative flow (`Hook -> Action/Diagnostic -> Proof/Inventory -> Storefront Finale`), placing captions cleanly inside each shot's `clean_text_zone`, and selecting a fresh `Style Pack` distinct from `PRODUCTION_HISTORY.json`.
2. **Real Music Aesthetics (`REAL_MUSIC_FIRST` + `HARD_LOOP_BAN`):** Select ONLY Tier-1 real produced tracks from `UNIFIED_AUDIO_CATALOG.json` passing `Demucs harmonic_share >= 0.35` and `Meta Audiobox Aesthetics` (`CE >= 5.2`, `PQ >= 6.0`, `drum_punch >= 0.35`). Naked drum/percussion loops (`drum loop`, `funk groove`, `bpm -`) are permanently banned.
3. **5-Stage Agency Artifacts & Human Gate (unless `--auto-approve`):**
   - **Stage 1 (`01_creative_brief.md` + `01_storyboard.json`):** Creative Brief + Story-Coherent Beat-Locked Storyboard + Song Choice. **STOP FOR HUMAN APPROVAL** by default unless `--auto-approve` is supplied.
   - **Stage 2 (`02_rough_cut.mp4` + `02_rough_timeline.json`):** Beat-locked story rough-cut assembly verifying pacing & narrative continuity BEFORE heavy VFX.
   - **Stage 3 (`03_visual_master.mp4` + `03_visual_sheet.jpg`):** GLSL shaders / Velocity / `1–2` Match Cuts max (`>= 90% IoU`) / Chromium RTL captions in `clean_text_zone` / smooth full-frame Sign Finale + visual Contact Sheet verification via `read_file`.
   - **Stage 4 (`04_FINAL_MASTER.mp4` + `04_audio_mix_report.json`):** Punchy transition mix (`amix ...:normalize=0`, `-4.5 dB` `240ms` transition micro-ducking, `-2..-4dB` SFX presence) + **Acoustic SFX Audibility Gate** (`sfx_delta_db >= +1.5 dB` on every transition in `±150ms`) + `-15.0 LUFS` (`[-15.5, -14.2]`), `True Peak <= -1.5 dBTP` + `check_constraints.py check-media`.
   - **Stage 5 (`05_qc_signoff.json` + `*_credits.txt`):** Final QC Signoff report & history commit.

---

## 1. The Five Internal Roles

### Role 1: Creative Director
- **Reads First (Mandatory Memory & Context Hierarchy):** Load Tier 1 only (`CONSTRAINTS.md`, [lessons.md](file:///d:/Dev%20WORK/المهندس%20اكسبريس/09_AI_Editor/lessons.md), [Creative_Bible.md](file:///d:/Dev%20WORK/المهندس%20اكسبريس/00_Brand/Creative_Bible.md), [brand_guidelines.md](file:///d:/Dev%20WORK/المهندس%20اكسبريس/00_Brand/brand_guidelines.md)), plus Tier 2/3 specs only for the active task ([store_info.json](file:///d:/Dev%20WORK/المهندس%20اكسبريس/00_Brand/store_info.json), `09_AI_Editor/feedback/preferences.md`, [STORIES_CREATIVE_KNOWLEDGE.md](file:///d:/Dev%20WORK/المهندس%20اكسبريس/09_AI_Editor/references/STORIES_CREATIVE_KNOWLEDGE.md), [LEARNED_PATTERNS.md](file:///d:/Dev%20WORK/المهندس%20اكسبريس/09_AI_Editor/references/LEARNED_PATTERNS.md), and last 3 scripts in `01_Content_Planning/`). Mark raw ASR / external docs as **Verify before acting on** (`context-engineering`).
- **One-Command 6-Agent + 3-Gate Reel Workflow (`.agents/skills/rp-reel-system/SKILL.md`):**
  1. Run `python 08_Templates/reel_research.py` (`$0` scan + low-stock gaps + live Egypt Trends RSS + `idea-refine` lenses -> `09_AI_Editor/_research/today-topics.md`).
  2. Expand & score **6 ideas** across weekly series (`barista_craft`, `winter_cinema`, `drift_sim`, `quiet_work`, `vip_gaming`, `pov_staff`) using `idea-refine` (Inversion, Combination, Audience Shift, Simplification, Constraint Removal, 10x, Expert) -> **STOP #1 (user picks 1)**. If a brief is ambiguous, run `interview-me` (`1 question + GUESS` at a time).
  3. Read last 3 scripts, write & score **5 Egyptian Hooks (`/10`)**, validate copy with `python 08_Templates/check_constraints.py check-text`, write line-by-line script JSON -> **STOP #2 (user approves)**.
  4. **API Integrations (`source-driven-development`):** Always inspect current official Meta Graph API docs before writing social/audio/insights integrations.
- **Deep Video Reverse-Engineering (`rea-video` + `analyze_reference.py`):** For any reference Reel/Story/Competitor video worth cloning structurally, run `python 08_Templates/analyze_reference.py --video <path.mp4> --id <REF-ID>` (uses isolated `.venv_rea\Scripts\rea-video.exe` with `--no-vlm --no-asr --no-speakers`), inspect `storyboard.jpg`, `audio.png`, and `shots/*.jpg` visually via `read_file` to complete `review_answers.json`, run `--apply-review --id <REF-ID>`, and save `style_card.md` + `remake_blueprint.md`. If Arabic speech timing is needed, pass `--whisperx-ar` (CPU `int8`), treating `speech_ar.json` as **unverified timing evidence only** until human-reviewed.
- **Competitor Outlier Research (Ootto / ScrapeCreators Pattern):** Before writing a campaign Reel or series, run `outlier-post-finder` / `competitor-social-research` / `ig-audit` (via local `browser` + `yt-dlp` + `whisperx`, or `SCRAPECREATORS_API_KEY` if configured) across 1–3 niche competitors to identify **true statistical outliers (`views / median`)** rather than averages, extract winning **0–3s hooks, pacing, and failure patterns**, and log takeaways in `09_AI_Editor/references/competitor_outliers/`.
- **Audits Skills:** Scans all available workspace/user skills (`rea-video`, `outlier-post-finder`, `competitor-social-research`, `ig-audit`, `design-engineering`, `product-launch-motion`, `cut-silences`, `huashu-design`, `tegaki`, `animated-diagrams`, `openverse-sfx`, `effectcraft`) and selects what is genuinely needed.
- **Outputs:** `Creative Brief` (Hook, Core Emotion, Mode [`Hardware` vs `Craft`], Audience, Call-to-Action, Why a viewer watches until the end).

### Role 2: Senior Video Editor
- **Audits Categorized Assets:** Always start from [MEDIA_CATALOG.md](../01_Assets/Media_Catalog/00_Index/MEDIA_CATALOG.md) & [MEDIA_INDEX.json](../01_Assets/Media_Catalog/00_Index/MEDIA_INDEX.json) (and browse the 25 category shortcut folders in `01_Assets/Media_Catalog/`) to select clean, non-text raw footage matching the script — preferring `19_Clean_Raw_NoText_Clips/` and inspecting candidates via contact sheets / `ffprobe` (`02_Raw_Footage/`). Drop shaky, blurry, blown-out, or repetitive clips.
- **Smart Cut & Legacy Upscale Pre-Pass:** Trim dead air (`> 0.3s`) and apply `0.22s` cinematic **J-Cuts** via [smart_cut.py](../08_Templates/smart_cut.py) (`auto-editor` + `ffmpeg`); upscale any `<720p` legacy raw clips cleanly to `1080×1920` via [visual_fx.py](../08_Templates/visual_fx.py).
- **Outputs:** `Shot-by-Shot Storyboard` with exact timestamps, beat anchors, visual purpose of every second, and cut rhythm (`no filler frames`).

### Role 3: Motion Designer
- **Specifies:** Typography hierarchy, `Negative Space` % target, `SAM` / `rembg` foreground mattes (`visual_fx.py cutout`, **Text Behind Subject**), dynamic box-free `2–3` word bilingual RTL captions via [ass_captions.py](../08_Templates/ass_captions.py) (Chromium RTL PNG + `.ass` export), unified `0.0s` series cover slates (`series_system.py make-cover`), 3D camera moves (`dolly` / `scale glide`), and **exact EffectCraft easing (`easyEase` / `easyEaseOut` / `bezier`)**.
- **Rule:** If a transition or text box exists only to "add hype", delete it. Every motion must guide the eye.

### Role 4: Color & Sound Designer
- **Color Pass:** Harmonizes brightness/contrast across shots using EffectCraft Adjustment Layers + vignette + mandatory `2–4%` fine grain (H.264 anti-banding).
- **Sound Pass:** Never leave any rendered video silent or voiceover-only (unless explicitly exporting an `IG_NativeAudio_Ready` stem). Clean location noise on dialogue with [audio_clean.py](../08_Templates/audio_clean.py) (`noisereduce` in `.venv_rea`) or pass `--denoise-voice` directly into [mix_auto_video.py](../08_Templates/mix_auto_video.py), source fresh verified `CC0`/`CC BY` music and SFX via [fetch_licensed_audio.py](../08_Templates/fetch_licensed_audio.py), apply `sidechaincompress` + pause swells (`-14 to -16 LUFS`, `<= -1.5 dBTP`), and emit `*_audio_sources.json` + `*_credits.txt`.

### Role 5: Quality Control (QC) Editor
- **Mandatory Visual & Audio Feedback Loop:**
  1. Never claim success from CLI exit codes or timeline metadata; run `python 08_Templates/check_constraints.py check-media --video <out.mp4>` and `audit-brand` (Exit `0` required).
  2. Export a representative multi-frame **Contact Sheet** (`effectcraft-cli render-frame` or `ffmpeg` evenly spaced frames covering entrances, transitions, occlusion, holds, finale).
  3. Inspect the actual PNG pixels via `read_file`.
  4. **Fresh-Context Doubt Gate (`doubt-driven-development`):** Spawn an adversarial reviewer (given only artifact + `CONSTRAINTS.md`, stripped of prior reasoning) to hunt clip/copy mismatch, floor/screen/price leakage, or cheap clichés before **STOP #3** user preview.
  4. Verify full 3-layer audio richness, integrated loudness (`ffmpeg ebur128` `-14 to -16 LUFS`, `True Peak <= -1.5 dBTP`), real dynamic ducking (`>= 8 dB` speech-vs-pause difference when VO exists), clean ending fade (`< -50 dBFS`), and per-video `*_audio_sources.json` license log. Reject any silent, un-ducked, un-SFX'd, or unlicensed render.
  5. Score honestly against the rubric below. Fix defects and re-render before delivery.

---

## 2. Creative Quality Score Rubric (Target >= 85 to Deliver)

| Dimension | Weight | What Earns Full Marks | Automatic Rejection Triggers |
|---|---|---|---|
| **Creative Direction & Hook** | 15% | Instant visual hook `< 1.0s`, cohesive story arc | Weak first frame, unclear message |
| **Editing & Pacing** | 15% | Zero dead frames, clean beat/rhythm motivation | Abrupt unmotivated cuts, pacing whiplash |
| **Motion Design & Easing** | 20% | Smooth Apple-style `easyEaseOut`/`bezier` curves, Motion Blur, organic follow-through | Linear keyframes, robotic rubber bounce on calm shots, halo artifacts on mattes |
| **Typography & Arabic RTL** | 15% | High-contrast sculptural hierarchy, generous negative space, crisp ligatures | Disconnected/reversed Arabic glyphs, cramped edges, UI overlap in bottom/right `180px` |
| **Color & Brand Consistency** | 10% | Strict `#501C20`/`#11090B`/`#B43443`/`#FFFFFF`, matched clip luminance, proper logo variant | Neon blue/gold leakage, blown-out bright walls without vignette/grade |
| **Sound Design** | 10% | Fresh verified `CC0`/`CC BY` music + beat/cut-synced SFX (`sync.at`), `>= 8 dB` dynamic ducking, smooth fade tail, `*_audio_sources.json` logged | Silent/bare-VO export, no SFX or no music (unless `IG_NativeAudio_Ready`), reused track, clipping `> -1.5 dBTP`, sudden cutoff, quarantined/unlicensed audio |
| **Visual Polish & Anti-Banding** | 10% | Depth layers, soft shadow, `2–4%` anti-banding grain, subtle light shaping | H.264 gradient banding, jagged matte edges |
| **Technical Export** | 5% | Exact `1080×1920`, `30fps`, H.264 + AAC verified by `ffprobe`, editable `.ecproj` saved | Wrong AR/fps, silent track, missing source `.ecproj` |

**Delivery Gates:**
- **`< 70`:** Reject and redesign failing scenes.
- **`70–84`:** Refine typography, curves, or sound polish and re-inspect before delivery.
- **`85–92`:** Very good — inspect edge frames cleanly and present to user with QA report.
- **`93–100`:** Candidate for user approval -> promote `.ecproj` + specs to `09_AI_Editor/approved_projects/`.
- **Post-Publish 48h Loop (`series_system.py log-48h`):** Record 48h views, likes, saves, and shares into `09_AI_Editor/feedback/performance_48h.json`; winners (`>= 4%` weighted engagement or `>= 15` shares) become locked series templates in `approved_projects/`.
