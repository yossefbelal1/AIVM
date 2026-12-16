# Senior Creative & Motion Engineering Playbook (2026 Edition)

> Synthesized from Apple Human Interface Guidelines (Spring Physics & Continuity), Apple Commercial & Keynote Pacing Craft, 2026 Short-Form Retention & Psychoacoustics Research, GSAP v3 / HyperFrames Engineering Docs, and Modular Motion Library Workflows.

---

## 1. Algorithmic Reality & Retention Engineering (Reels / TikTok 2026)

1. **Primary Ranking Hierarchy (`Adam Mosseri / Reels Insights`):**
   - **Sends per Reach (DM Shares):** Highest catalyst for non-follower reach. Craft moments viewers want to tag/DM to a friend (`POV`, relatable co-op chaos, dual-vibe surprises).
   - **Average Watch Time & Completion / Replays (`>100%` curve):** Short loops (`14–16s`), clean rhythmic momentum, and no mid-video dips.
   - **3-Second Skip Rate Ceiling:** High skips before `3.0s` immediately choke distribution.
2. **The 0.5s Pre-Hook + Hook Stack:**
   - Start `0.00s–0.50s` with an attention-interrupt micro-trigger (isolated close-mic Foley drop, inverted noir -> crimson flash, or peak outcome frame) BEFORE slower context builds.
   - Combine **Visual Trigger** (movement / contrast) + **Audio Trigger** (`J-Cut` 0.3–0.5s ahead of visual) + **Outcome/Place Context** inside the first `1.8s`.

---

## 2. Apple Commercial Craft & HIG Motion Physics

1. **Blink-and-Absorb Tempo Shifting:**
   - Alternate rapid `10–18 frame` kinetic prep rhythms (barista tamp, gearshift, molten cut, DualSense click) with **controlled luxury stillness** (macro cream swirl or architectural bar pan).
2. **Physics Curves (Zero Raw Linear UI Motion):**
   - **Apple Glide Out (`expo.out` / CSS `cubic-bezier(0.22, 1, 0.36, 1)`):** Fast decisive departure + feather-soft deceleration for UI panels, typography, and `RP.` brand settle.
   - **HIG Spring (`response ~0.45–0.55`, `dampingFraction ~0.82` / GSAP `back.out(1.45)`):** Micro-elements overshoot by `1–2%` and settle crisply without cartoonish bouncing.
   - **Apple Breath Push (`none` continuous slow scale `1.00 -> 1.08`):** Reserved exclusively for B-roll camera motion so footage feels stabilized on a motorized slider.
3. **2026 Tactile Materiality (`Liquid Glass` & `Organic Grain`):**
   - **Liquid Glass:** Translucent `#501C20` / `#11090B` glass panels (`backdrop-filter: blur(22px) saturate(140%)`) with crisp `1.5px` white specular edge (`rgba(255,255,255,0.24)`) — replacing flat generic black pill bars.
   - **Anti-Banding Grain:** Maintain `2.5%–4%` subtle monochromatic film grain on dark burgundy surfaces (`#11090B`) so mobile H.264 compression stays velvet-smooth.
4. **Arabic Kinetic Typography (`Blur + Rise`, Zero Character Splitting):**
   - Never break ligatures with per-character splitting on Arabic. Animate **whole word/phrase blocks** (`Blur 18px -> 0px`, `Y +26px -> 0px`, `Scale 0.96 -> 1.0`) or mask behind moving subjects using `RVM` WebGL2 alpha mattes (`3-Layer Depth Sandwich`).

---

## 3. Psychoacoustics & Editing Syntax

1. **Audio-Taste Synesthesia (F&B + Gaming Dual-World):**
   - High-frequency crisp Foley (ice clink, espresso hiss, pastry snap, mechanical switch click) pairs with bright/iced drinks and tactical shots.
   - Low-frequency sub-bass hits (`50–80Hz`) add physical weight under molten chocolate cuts, racing simulator wheel turns, and drop-cuts.
2. **J-Cuts & L-Cuts (`smart_cut.py`):**
   - **J-Cut (`0.22s–0.45s` audio lead):** Next scene's Foley/speech starts before the visual cut to pull attention forward across cuts.
   - **L-Cut (`0.35s–0.85s` audio bridge):** Previous clip's room tone or sentence bridges softly across visual transition so viewers never feel a hard stop.
3. **Silence-as-Punctuation & VAD Auto-Trim:**
   - When handling spoken A-roll (`smart_cut.py vad-cut` / `rough-cut`), trim dead air `>= 0.35s` and drop early false starts/retakes automatically before layering motion blocks.

---

## 4. 2026 Asset Utilization Strategy (RP Cafe & Gaming Archive)

To unlock **100% of RP's 198 raw visual files** without quality regression:
1. **Tier 1 (`1080×1920` & `720×1280` Clean HD Slices):** Full-screen ready, pre-graded into `03_Production/_cache_graded/hd_1080x1920/` — including unlocked clean segments inside `DbTvEakM7mb.mp4`, `Da-00gdsEON.mp4`, and `DUdV8APDKFM.mp4`.
2. **Tier 2 (`464×848` Clean Raw `.MOV`/`.mp4`, `35` files):** **Bento / Split / Polaroid Safe-Slot Rule** — cached at `360×640` in `_cache_graded/bento_360x640/`. Allowed ONLY inside containers `<= 460px` wide (3-column Bento Shutters, multi-card collage, picture-in-picture frames) so street exterior, RP staircase, Xbox Series S, mango shake, and birthday VIP footage appear crisp with zero soft upscaling.
3. **Tier 3 (`960×1280` Photos, `117` files):** High-res photography for **Photo Beat-Burst Strobes** (fast `0.25s–0.45s` rhythmic card stacks) and **2.5D Ken Burns Parallax** (RP takeaway cups in car, Red Velvet, Tiramisu + QR stand, Croissants, Eclairs, Birthday setups).

---

## 5. Modular Workflow (`Style Lab -> Motion Blocks -> Local Cache -> Manual Publish`)

1. **Selection Over Guesswork:** Preview aesthetic variants (Surface Grain/Glow, Liquid Glass vs Bare Type, Transitions) inside [auto_motion_lab.html](file:///d:/Dev%20WORK/المهندس%20اكسبريس/09_AI_Editor/auto_motion_lab.html) before committing to a full render.
2. **Reusable Motion Blocks:** Compose HyperFrames timelines via `03_Production/hyperframes/_motion_blocks/auto_motion_blocks.{js,css}` (`hookPreFlash`, `irisMatchCut`, `whipPanSlide`, `rackFocusIn`, `bentoShutters3`, `dualSplitH`, `photoBeatBurst`, `finaleBrandLock`).
3. **Pre-Graded Cache Speedup:** Reuse normalized `30fps -g 30` clips from `_cache_graded/` instead of re-encoding from scratch each run.
4. **Human Publishing Discipline:** Export locally + verify via contact sheet & EBU R128 (`-14.5..-16 LUFS`, `<= -1.4 dBTP`) + copy-ready trending music credits; **never auto-post via bots** to avoid algorithmic throttling.
