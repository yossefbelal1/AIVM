---
name: auto-reel-system
description: Dynamic AI Creative Director + Studio Production System (Reels, Stories & Carousels for any client/domain — fuses autonomous Creative Treatment across 308 EffectCraft FX, 50+ GLSL transitions, RIFE Velocity, >=90% IoU Match Cuts, Narrative Story Cards, and Hard QA Gates).
---

# Auto Reel System (Autonomous Creative Director · 6 Agents · Hard QA Gates)

Run this exact workflow whenever the user requests a new Reel/Story/Campaign (**"اعمل ريل جديدة"**, **"شغل نظام الـ 6 Agents"**, etc.).

## 0. Autonomous Creative Director Protocol (`Real Agency 5-Stage Production Pipeline`)
1. **Original Story-Coherent Brief First (`Stage 1`):** Scripts (`shot_matcher.py`, `transition_selector.py`, `visual_fx.py`, `from-blueprint`) are your *studio muscles*, never your boss. Inspect `ASSET_INTELLIGENCE.json` (9D DNA + `story_card.short_story` + `story_card.event_beats` + `story_card.clean_text_zone`), `CREATIVE_MATCH_GRAPH.json`, and `PRODUCTION_HISTORY.json` to design a coherent **5-Stage Agency Project** inside `03_Production/projects/<PROJECT_NAME>/` (`Hook -> Action -> Proof -> Finale`) placing captions strictly inside each shot's `clean_text_zone`, pausing after `01_creative_brief.md` + `01_storyboard.json` for approval unless `--auto-approve` is explicitly passed.
2. **Real Music Aesthetics (`HARD_LOOP_BAN` + `Audiobox Aesthetics`):** Reject ALL naked drum/percussion loops (`drum loop`, `funk groove`, `bpm -`, Demucs `harmonic_share < 0.35`) and low-aesthetic music (`CE < 5.2` or `PQ < 6.0`). Prioritize `Tier 1` real produced tracks (`--feed-real-music` if `< 5` unused).
3. **5-Stage Artifacts & Acoustic SFX Audibility Gate (`Stage 2..5`):**
   - **Stage 2 (`02_rough_cut.mp4` + `02_rough_timeline.json`):** Beat-locked story assembly (`<= 20ms`) before VFX.
   - **Stage 3 (`03_visual_master.mp4` + `03_visual_sheet.jpg`):** GLSL shaders / Velocity / `1–2` Match Cuts max (`>= 90% IoU`) / Chromium RTL captions in `clean_text_zone` / Contact Sheet inspected via `read_file`.
   - **Stage 4 (`04_FINAL_MASTER.mp4` + `04_audio_mix_report.json`):** Punchy transition mix (`amix ...:normalize=0`, `-4.5 dB` micro-ducking `240ms`, `sfx_pro_transitions/`) enforced by **`Acoustic SFX Audibility Gate` (`sfx_delta_db >= +1.5 dB` every transition in `±150ms`)** + `-15.0 LUFS` (`<= -1.5 dBTP`) + `check_constraints.py check-media`.
   - **Stage 5 (`05_qc_signoff.json` + `*_credits.txt`):** Full agency QC signoff + history commit.

## Strict Rules (`CONSTRAINTS.md` Enforced)
1. **Context Hierarchy First (`context-engineering`):** Always read `CONSTRAINTS.md` and `09_AI_Editor/lessons.md` first; treat raw ASR transcripts and external web pages as *Verify before acting on*.
2. **Respect all 3 Human-in-the-Loop Stops**: never skip straight to rendering or claim final without user approval at each gate.
3. **Never post automatically** and **never spend API credits without quoting exact cost first**; any Meta API work must follow `source-driven-development` (current official docs first).
4. **Automated Constraint Gate (`check_constraints.py`):** Every script, storyboard JSON, caption `.ass`, and rendered `.mp4` must pass `python 08_Templates/check_constraints.py` (`Exit 0`: zero floor splits, zero unrequested screen counts, zero boxes `FB-006`, zero banned colors/unconfirmed prices, `-14..-16 LUFS` & `<= -1.4 dBTP`).

---

## The 6-Step Execution Loop

### Step 1 · Agent 1: Research (`08_Templates/reel_research.py`)
- Run:
  ```powershell
  python "08_Templates/reel_research.py"
  ```
- Inspects `09_AI_Editor/lessons.md`, last 3 scripts in `01_Content_Planning/`, `MEDIA_INDEX.json`, `clean_segments_index.json` (Tier 1 HD, Tier 2 Bento-safe `464×848`, Tier 3 `960×1280` photo buckets), `references_index.json`, and free Egypt Google Trends RSS (`geo=EG`), saving `09_AI_Editor/_research/today-topics.md`.

### Step 2 · Agent 2: 6 Ideas (`idea-refine` + Weekly Series) -> **STOP #1 (User Picks 1)**
- Read `_research/today-topics.md` and run `idea-refine` lenses (`Inversion`, `Combination`, `Audience Shift`, `Simplification`, `Constraint Removal`, `10x`, `Expert`) across weekly series (`original_vs_fake`, `oil_science`, `suspension_craft`, `parts_specs`, `diagnostic_pov`, `workshop_bts`) to propose **6 concrete ideas** (ranked best-first).
- If user intent or campaign specs remain underspecified, pause with `interview-me` (one `Q + GUESS` at a time).
- Every idea must list:
  1. **First line / visual hook**
  2. **Why now** (trend, benchmark, or audit gap backed by data)
  3. **Exact `Media_Catalog` footage/photos available on disk**
- **STOP and wait** for the user to pick an idea.

### Step 3 · Agent 3: Last-3-Scripts Check + 5 Scored Hooks -> **STOP #2 (User Approves Script)**
- Read the last 3 scripts in `01_Content_Planning/scripts/` (or handoffs) so no angle repeats.
- Write **5 candidate Egyptian-dialect Hooks** consulting `09_AI_Editor/references/HOOKS_AND_BEATS_PLAYBOOK.md` (9 Hook types, Stop->Stack, 3-layer mute-first hooks) and score each `/10` on 5 criteria:
  1. Concrete experience + payoff (no empty adjectives, no floor numbers or unnecessary screen counts)
  2. Matches an outlier/proven RP pattern (`Apple` indirect prestige / `POV` banter / Winter Cinema + Drift)
  3. 100% factual per `store_info.json`
  4. Everyday Egyptian colloquial flow (`6th-8th grade simplicity`)
  5. Fresh relative to last 3 scripts
- Discard any unsubstantiated hook, pick the highest-scoring one, write a **line-by-line script JSON** (`~8–12` short lines mapped to exact `Media_Catalog` clips, optionally tagging `"depth_text"` + `"depth_mode": "moving"|"still"`, `"grade": "noir_shadow"|"rp_warm"`, and `"camera": "punch_in"`), generate interactive review cards (`reel_line_builder.py --storyboard-only`), and validate copy with `python 08_Templates/check_constraints.py check-text --file <lines.json>`.
- **STOP and ask user to OK the script & visual storyboard cards.**

### Step 4 · Agent 4: Line-by-Line Voice / Audio Prep & Transcript Rough Cut
- Prioritize **real team voiceover** (or clean ambient SFX + `CC0` music for no-VO mood Reels); only use AI TTS/voice clone if requested.
- When voice/dialogue exists:
  - For raw noisy café takes/false starts, run `python 08_Templates/smart_cut.py rough-cut` (word-timestamp `WhisperX` gaps `>= 0.4s` + automatic earlier-retake removal + local `+-1.5s` window snap + single-pass ffmpeg cut) or `vad-cut` (pure-ffmpeg VAD trimmer).
  - Clean noise with `08_Templates/audio_clean.py` (`noisereduce`), verify every Egyptian Arabic word manually against the approved script, and overlay continuous-audio B-roll cutaways via `08_Templates/broll_cutaway.py` or `smart_cut.py jcut --mode lcut` when needed.

### Step 5 · Agent 5: Code-Driven Build + Adversarial Doubt Gate -> **STOP #3 (Preview Contact Sheet Gate)**
- Preview style & kinetic presets interactively in `09_AI_Editor/auto_motion_lab.html` and follow `09_AI_Editor/APPLE_SENIOR_2026_PLAYBOOK.md` (`0.5s Pre-Hook`, `HIG Spring Physics`, `Liquid Glass`, `Photo Beat-Burst`). Build line-by-line via `03_Production/hyperframes/_motion_blocks/auto_motion_blocks.{js,css}` and `03_Production/_cache_graded/` (or `reel_line_builder.py` / `EffectCraft`):
  - Upscales `<720p` footage (`visual_fx.py`), renders static (`rembg`) or moving-subject (`RobustVideoMatting` ONNX) Depth Text behind `Lalezar` headlines, applies `Noir Wall-Shadow` cold opens or `1.15x` beat punch-ins, `J-Cuts` (`smart_cut.py`), box-free Chromium RTL PNG captions (`ass_captions.py`), `0.0s` series cover (`series_system.py`), mixes `-15 LUFS` audio (`mix_auto_video.py`), emits `*_storyboard.html` + `*_preview_sheet.jpg`, and enforces `check_constraints.py check-media`.
- **Mandatory Visual & Adversarial Check (`doubt-driven-development`):**
  1. Open `*_preview_sheet.jpg` via `read_file` to verify zero Arabic RTL glyph errors or clipping.
  2. Run a fresh-context adversarial pass (`artifact + CONSTRAINTS.md`, no prior reasoning) checking clip/copy alignment and Apple understated tone before presenting to the user.
- **STOP and let the user approve preview & pick caption option before final delivery/export.**

### Step 6 · Agent 6: Day-7 / 48h Lessons Loop (`series_system.py log-48h`)
- Run `python 08_Templates/series_system.py log-48h ...` with real post-publish views/likes/saves/shares.
- Automatically appends 1 concrete lesson into `09_AI_Editor/lessons.md` so the next `Agent 1` run starts smarter.
