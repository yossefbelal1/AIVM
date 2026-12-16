# Structured Creative Preferences & Learned User Feedback

Distinguish clearly between:
- **Permanent Brand Rules** -> Locked in `00_Brand/brand_guidelines.md` & `Creative_Bible.md`.
- **Personal Creative Preferences** -> Logged below from direct user reviews (`FB-xxx`).
- **Project-Specific / Temporary Choices** -> Do not promote without explicit user confirmation.

---

### `FB-001` | Segmentation / Subject Occlusion (`Text Behind`)
- **Observation:** Surrounding a subject with heavy artificial glow or harsh feather creates an unnatural halo around hair/hands/wheel (`IMG_9625.MOV` early draft).
- **Correction:** Keep original subject untouched without artificial rim/halo lighting; use clean `SAM` / tight Luma Matte with crisp `1px` anti-aliased edge (`smoothstep` / subtle `1px` Gaussian feather) so text genuinely sits behind the subject (`barista`, `steering wheel`).
- **Scope:** Permanent Creative Rule.

### `FB-002` | Arabic Display Typography Hierarchy
- **Observation:** Small/thin fonts (`Cairo`/`Segoe` small sizes) look weak and scattered; viewer does not know where to look first.
- **Correction:** Pair heavy expressive Arabic (`Lalezar` for sculpted large behind-subject words, `Alexandria Bold/Black` for clean editorial headlines) with strong negative tracking, tight spatial grouping, and single focal zone per beat.
- **Scope:** Permanent Creative Rule.

### `FB-003` | Sonic Variety, License Safety & Beat Synchronization
- **Observation:** Reusing the same background track and same two SFX across consecutive reels feels repetitive immediately, and bare-VO or silent renders feel lifeless while unverified audio packs pose commercial/ad copyright risk.
- **Correction:** Always pull verified `CC0`/`CC BY` tracks and SFX registered in `01_Assets/audio_library/audio_sources.json` via `08_Templates/fetch_licensed_audio.py` (excluding `unverified_quarantine` like unverified `openverse_beats/` and mixed-license `materialfoundry-sfx/`), lock cuts + title reveals to beat/transient timings via `08_Templates/mix_auto_video.py`, apply dynamic `sidechaincompress` + pause swells (`-15 LUFS`, `<= -1.5 dBTP`), and emit per-video `*_audio_sources.json` + `*_credits.txt`.
- **Scope:** Permanent Creative Rule (Aligned with `SOUND_SOURCE_GUIDE.md`).

### `FB-004` | Apple-Inspired Visual Restraint & Curves (User Direct Review)
- **Observation:** Previous benchmark reels relied too heavily on crude dark rectangle pills, repetitive mechanical whip bounces, and ungraded raw clips — missing Apple-level calm sophistication and artistic taste.
- **Correction:**
  1. Replace linear keyframes with EffectCraft **`easyEaseOut` / smooth Cubic Bezier** deceleration (`85%` incoming influence).
  2. Eliminate heavy pill boxes whenever sculptural bare text + soft gradient falloff / SAM depth occlusion gives cleaner contrast — or use rounded Apple **Bento Grid** VisionOS glassmorphism cards when showing multiple specs/prices/menu items together.
  3. Animate Arabic text cleanly (`IBM Plex Sans Arabic` + Negative Tracking + **`ec.blur.gaussian` Blur-to-Sharp & Opacity reveal**, whole words only) and apply cohesive `Adjustment Layer` color grading + `2–4%` grain.
- **Scope:** Permanent Creative Preference (Active across all new reels).

### `FB-005` | Agency Competitor Outlier Research & Signature Pro FX
- **Observation:** User shared `@jayantcreates.ai` Reel (`DerGGQsFW_p` — Ootto agency workflow) plus explicit motion specs: **Competitor Outlier Research**, **UI/HUD 3D Camera Tracking**, **Beat-Synced Glitch Edits**, **Screen Zoom Transitions**, **3-Layer Text Behind Object**, **Apple Bento Grids + Glassmorphism**, and **Blur + Opacity Kinetic Typography (`IBM Plex Sans Arabic`)**.
- **Correction:** Research competitor outliers (`views / median`, hooks, pacing) via `outlier-post-finder` / `competitor-social-research` / `ig-audit` before campaign scripting, and leverage EffectCraft's native `ec.perspective.cameratracker`, `ec.vr.digitalglitch`, `layer.newShape (rounded)`, `ec.blur.gaussian`, and `IBM Plex Sans Arabic` in production.
- **Scope:** Permanent System Standard.

### `FB-006` | Zero Boxes Around Text / Open Hairline Typography
- **Observation:** User explicitly rejected enclosing text inside rectangular or pill boxes (`"وبلاش حتة الكلام ال في بوكس دي..."`) including HUD pill boxes and boxed Bento cards.
- **Correction:** Never enclose callouts, tracked labels, or captions inside filled/stroked boxes. Float `IBM Plex Sans Arabic` / `Inter` cleanly in empty/vignetted negative space or behind `SAM`-segmented foreground objects, using EffectCraft's native **`Text Animator` (`basedOn: Words`, `shape: Ramp Up`, `easeLow: 88%`, `Position +75`, `Opacity 0`, `Blur 25`)**. For multi-spec layouts, separate columns strictly with clean thin `1–2px` translucent white hairlines (`#FFFFFF @ 25%`) over softly blurred footage — **zero enclosing boxes**.
- **Scope:** Permanent Creative Rule.
