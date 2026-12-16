# Apple-Inspired Design Language for RP Video

Translate Apple's hardware film craft into RP's vertical (`1080×1920`) world without copying Apple's white-table product aesthetic:

1. **Kill the Generic Pill Box — Use Sculpted Depth or Bento Grids:**
   - **Editorial / Story Shots:** Float **bare sculptural typography** (`IBM Plex Sans Arabic` / `Lalezar`) over darkened negative space or behind SAM-segmented foreground elements (`3-Layer Sandwich`: Background Clip -> Bold Sans Text with soft ambient room-tint shadow -> SAM Foreground Cutout).
   - **Feature / Menu / Spec Showcases (Apple Bento Grid Style):** Split screen into clean **rounded-corner rectangular cards** (`layer.newShape {kind: "rounded"}`) showing drink close-up, price, or console specs (`4K`, `120Hz`, `PS5 / Drift Sim`) simultaneously with harmonious grid breathing space.
   - **VisionOS Frosted Glassmorphism:** Semi-translucent dark `#160D0F` / `#501C20` fill (`65–78%` opacity) + subtle background `ec.blur.gaussian` blur + crisp thin **`1–2px` translucent white border (`#FFFFFF` at `18–28%` opacity)** — never heavy opaque black bars with harsh bottom stripes.

2. **Apple Kinetic Typography (`Blur & Opacity Reveal`):**
   - Animate **whole Arabic word/phrase clusters** (RTL-safe, zero character splitting) with **`ec.blur.gaussian` (`blurriness: 18 -> 0`) + `opacity (0 -> 100%)` + `scale (96% -> 100%)`** over `0.45–0.60s` using `88%` Ease-Out deceleration (`IBM Plex Sans Arabic` + slight negative tracking).

3. **Lighting, Vignette & Texture:**
   - Apply `ec.color.lumetri` highlight roll-off (`-18` to `-24`), soft vignette (`-0.9` to `-1.3`), and `2.5%` monochromatic film grain (`ec.noise.noise`) so dark burgundy shadows stay velvety with zero H.264 banding.

4. **Reels Safe Canvas (`1080×1920`):**
   - Safe visual center: `x ∈ [110, 930]`, `y ∈ [220, 1520]`, top-left floating `RP.` logo around `[105, 120]`, bottom `350px` clean.

5. **Finale Standard:**
   - Deep `#11090B` quiet fade-up (`0.4s` smooth ease), crisp white `RP.` mark, thin `#B43443` rule (`3px`), `RP Cafe & Gaming`, one clean location + `24h` line — hold at rest `>= 1.5s`.
