# Visual Story, Camera Continuity & Eye Trace Laws

1. **Motivated Direction Continuity (No Vector Clashes):**
   - If Shot A exits with camera `pan_right` (`dx < 0`), any wipe/slide/warp entering Shot B MUST continue rightward (`DirectionalWarp right`, `rpWarpSlide +1`). Reversing direction (`pan_right -> slide_left`) is flagged as an `Unmotivated Direction Clash` by `director_critic.py`.
   - If Shot A pushes in (`zoom_in`), pair with `CrossZoom`, `rpPullInZoom`, or `rpSpeedRampBridge` rather than lateral wipe conflict.
2. **Photo-to-Video Restraint (`Ken Burns + Light/Cutout`):**
   - Never drop raw static photos onto violent rotational/distortion wipes (`WhipSpin` / `GlitchDisplace`).
   - Animate photos smoothly via Z-depth Bento (`rpBentoZDepthRig`), gentle drift/breath, or illuminate cuts via `rpOpticalLightLeak`, `LumaWipe`, `FilmDissolve`, or `rpCutoutForegroundReveal`.
3. **Focal Eye Trace:**
   - Maintain central or rule-of-thirds focal anchor continuity across hard cuts; match `ECU -> WS` reveals with `rpPullOutSnap` or `SimpleZoomOut` so the viewer's eye locks effortlessly onto the new focal region.
4. **Edge-Safe Geometry:**
   - Rotations, slides, and lens warps MUST enforce Mirror Tile (`ADBE Tile`) + scale overscan (`>= 108%–128%`) or GLSL `_mirrorUV` wrapping so `0px` black corner artifacts appear.
5. **Typography Readability Discipline:**
   - Zero heavy caption capsules/boxes (`FB-006`). Use crisp hairline rules (`1–2px @ 25–55%` opacity), Chromium RTL PNG renders, or depth-sandwiched background type behind isolated foregrounds.
