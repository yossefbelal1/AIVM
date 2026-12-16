# Pacing & Retention Architecture Laws (09_AI_Editor / Director Brain)

1. **0.5s–1.0s Visual Hook Discipline:**
   - First frame must break scroll with immediate scale/subject contrast, motivated motion, or isolated hero silhouette — never static empty fade-ins from black (`>= 120ms`).
2. **Hard Cut Budget (`40%–60%` Rule):**
   - Heavy transition density must stay `<= 60%` of cuts. At least `40%–60%` of cuts are disciplined **Hard Beat Cuts** or **Action Match Cuts** so the edit breathes and transitions keep impact.
3. **Snappy Transition Timing (`180ms–350ms`):**
   - Optical leaks, directional warps, whip spins, and portal wipes must resolve inside `180–350ms` using aggressive ease-out / cubic-bezier velocity (`P1=[0.22,1.0], P2=[0.36,1.0]`).
4. **White Flash & Glitch Guardrails:**
   - Flash accents (`rpMicroFlash2F`) strictly capped at `<= 2–3 frames` (`<= 100ms`). No sustained blown-out white frames.
   - Glitch accents restrained (`<= 30%–35%` amplitude) and restricted to `CYBER_TECH_RESTRAINED` or beat-drop punctuation.
5. **Anti-Repetition Memory:**
   - Never apply the same transition ID back-to-back on consecutive cuts.
   - Never reuse the identical `style_pack` across consecutive reels (`transition_usage_history.json`).
6. **Zero Dated FX Hard Ban:**
   - Strictly forbidden: circle wipes (`rpIrisMatchCut`, `circle`, `circleopen`), star/heart wipes, page curls, cubes, mosaics, pinwheels, bowties, clock/box wipes.
