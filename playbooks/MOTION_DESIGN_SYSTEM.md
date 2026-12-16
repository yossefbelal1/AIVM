# RP Motion Design System (EffectCraft Curve & Advanced FX Standards)

Never leave keyframes on raw `linear` unless animating continuous mechanical movement. Apple-grade elegance comes from **rapid departure + long feather-soft deceleration**.

---

## 1. Approved EffectCraft Keyframe Curves

| Curve Name | Mathematical Shape | EffectCraft Settings | Use Case |
|---|---|---|---|
| **Apple Glide Out (Default UI/Text)** | Rapid start, silky zero-slam landing | Out of key 0: `speed: 0, influence: 22%`; Into key 1: `speed: 0, influence: 88%` (`bezier`) | `IBM Plex Sans Arabic` Blur+Opacity reveals, `RP.` logo settle, Bento card entrances |
| **Apple Breath Push (Camera / Footage)** | Smooth continuous drift | `easyEase` (`influence: 45%–55%`) across `scale 240 -> 252` | B-roll slow push-ins, atmospheric wide reveals |
| **Whisper Dip (Fade / Dissolve)** | Non-linear perceptual fade | Opacity `0 -> 100` over `0.35s–0.50s` with `inInfluence: 84%` | Editorial cross-dissolves, dark `#11090B` scrim fades |
| **Restrained Micro-Pop (Specs/HUD Only)** | Tiny settle `96% -> 101% -> 100%` | Duration `0.26s` + `Motion Blur` + `easyEase` | 3D tracked HUD gauges & PS5 icon callouts |

---

## 2. Signature EffectCraft Production Techniques

### A. Text Behind Object (`3-Layer Sandwich`)
- Stack order: `Shot_BG` -> `Hero_Text` (`IBM Plex Sans Arabic Bold` / `Lalezar`, negative tracking + soft ambient `Drop Shadow` matching room light) -> `Shot_FG` (locked with `Luma Track Matte` from high-precision `SAM` or EffectCraft `ec.matte.rotobrush` + `ec.matte.refinesoft`).
- Keep identical camera scale/position keyframes across `Shot_BG`, `Shot_FG`, and `Shot_Matte`.

### B. UI & HUD 3D Camera Tracking (`ec.perspective.cameratracker`)
- Use EffectCraft's native **`ec.perspective.cameratracker`** (`track.camera` -> `camera.analyze` -> `camera.createFromSolve` / `track.motion`) to anchor glowing PS5 glyphs (`Triangle/Circle/Cross/Square`), simulator speedometer, or energy/boost bars directly into **3D world space** beside players or screens (no fake flat float when camera pans).

### C. Beat-Synced Glitch Edit (`ec.vr.digitalglitch` + `ec.vr.chromaticaberrations`)
- Reserved strictly for **High-Energy Hardware/Victory Cuts**: apply `2–4 frame` short bursts of `ec.vr.digitalglitch` + subtle `ec.vr.chromaticaberrations` right on `scipy.signal.find_peaks` beat transients, paired with dualshock rumble / tight digital snap SFX. Never leave Glitch active across long dialogue frames.

### D. Screen Zoom Transition (`Portal Cut`)
- Zoom continuously (`scale` exponential curve + `Motion Blur`) from a closeup of the player's PS5 controller/action **directly into the glowing TV screen bezel**, bridging seamlessly across a `4–6 frame` match-cut out from a second TV screen in the VIP room or cafe lounge.

### E. True Word-by-Word Apple Kinetic Typography (`Text Animator` — Verified Paths)
Never animate connected Arabic strings character-by-character (`basedOn: 0`). Use EffectCraft's native **Text Animator** cascade per word:
1. Apply `layer.addTextAnimator {properties: ["position", "opacity", "blur"]}` on `IBM Plex Sans Arabic Bold` (`#FFFFFF` / `#F3F5F8` / `#B43443`).
2. Set Animator base values:
   - `text/animators/animator/properties/position`: `[0, 75, 0]` (`+60..100px` rise from below)
   - `text/animators/animator/properties/opacity`: `0.0`
   - `text/animators/animator/properties/blur`: `[25, 25]`
3. Set Range Selector Advanced (`Words` RTL-safe + `Ramp Up`):
   - `text/animators/animator/selectors/rangeSelector/advanced/basedOn`: **`2`** (`Words`)
   - `text/animators/animator/selectors/rangeSelector/advanced/shape`: **`1`** (`Ramp Up`)
   - `text/animators/animator/selectors/rangeSelector/advanced/easeLow`: **`88.0`**
   - `text/animators/animator/selectors/rangeSelector/advanced/easeHigh`: **`10.0`**
4. Animate `text/animators/animator/selectors/rangeSelector/offset` from **`-100.0`** to **`+100.0`** over `~25 frames` (`0.83s`).

### F. True Backdrop Frosted Glassmorphism (`Masked Adjustment Layer`)
1. `layer.newAdjustment {name: "glass_bg"}` directly beneath card text layers and above footage.
2. `mask.new {vertices: [[x0,y0],[x1,y0],[x1,y1],[x0,y1]], closed: true}` + `mask.setRoundness {mask: 1, roundness: 38}`.
3. Apply `ec.blur.gaussian` (`effects/#1/blurriness = 35.0`, `effects/#1/repeatEdge = true`) + subtle lift via `ec.color.exposure` (`master/exposure = +0.15`).
4. Stack matching empty-fill `layer.newShape {kind: "rounded", fillOpacity: 0, stroke: "#FFFFFF", strokeOpacity: 30, strokeWidth: 1.5}` (`roundness: 38`) cleanly on top for the luminous glass edge highlight.

### G. PlayStation-Grade Text Highlight (`Glow + Light Sweep`)
- Add `ec.stylize.glow` (subtle radius `18`, low intensity `0.35`, `#B43443` or crisp white) + `ec.generate.cclightsweep` animated diagonally across `t0..t0+0.6s` for sleek metallic PlayStation-style title reflections.

### H. Native Roto Brush Tuning (`ec.matte.rotobrush`)
- When isolating foreground subjects natively in EffectCraft: set `rotoBrushMatte/feather` = `6.0`, `rotoBrushMatte/shiftEdge` = `-15.0`, and `refineEdgeMatte/decontaminateEdgeColors` = `true`.
