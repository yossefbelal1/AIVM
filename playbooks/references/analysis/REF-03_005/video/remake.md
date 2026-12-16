---
videomd: 1
part: remake
tokens: 1324
---

## Remake plan

### Step by step

This is a motion-graphics explainer. Do the steps in this order; the detail for each is in the matching subsection below.

1. **Write the content**: the original is one take, described in the shot list; write your own
2. **Voice**: where the original voice comes from is to confirm; record it yourself or use TTS
3. **Motion graphics**: have the agent make an editable first version and change the text and pictures on top of it rather than starting from scratch; the first version is only a start, where it differs from the original is under “Code build”
4. **Music**: find a track at the same tempo and mood (source: to confirm, about 140 BPM, F major)
5. **Sound effects**: 1; place similar ones from a library at the times under “Sound”
6. **Put it together and compare**: hand the shots you made to the agent; it places them on the original timeline, keeps the original where yours are missing, and renders a side-by-side comparison with the original

**code render / screen capture 1 shot → 1 code project**

### Code composition

Have a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series) rebuild it in code as one project, optionally on an HTML video framework such as HyperFrames or Remotion: cuts, transitions and each shot's key frames from "Rhythm and key frames", layout, colours and elements from the scenes below. Text and UI are 100% controllable, changing copy is a data change.

- Part 1: shots #1 (0.0–9.0s)

Remake assets (all in the report folder; hand them over together with the data below to whoever writes the code, or to an LLM):
- `shots/shot_XXX_first.jpg` / `_last.jpg`: first / last frame of each shot at full size, for layout, type size and margins
- `shots/shot_XXX_strip.jpg`: key frames about every 0.5 s, to follow the animation
- `shots/shot_XXX_elements.jpg` and `_el_NN.jpg` / `_st_NN.jpg` / `_ly_NN.jpg`: full-size crop of every element once settled, numbered as in the motion timeline; redraw shapes from them, cut out icons, logos and illustrations that cannot be redrawn
- `packaging/overlays.ass`, `packaging/timeline.json`: timing, position and colour of the text

How to build the pictures (by the measured picture type):
- glow on dark: Dark ground + gradient-filled text / lines, glow from two stacked CSS drop-shadows or an SVG feGaussianBlur, brightness breathing per frame

| Shot | Time | Build | Picture | Camera | Colours | On-screen text |
|---|---|---|---|---|---|---|
| #1 | 0.0–9.0s | glow on dark | (to fill from the images: what the elements form and how they move) | static frame, elements move inside it | ground #000002 · #1b1a1c #5c5652 #797371 #3c3834 · drawn #a2a0a1 #7f7875 #514d4d #ece8e7 | — |

**Picture scenes** (a new scene whenever what is drawn moves or changes shape as a whole inside a shot. `frames/` holds first / middle / last full-size frames per scene, `scene_XX_layer.png` the drawn layer of the middle frame (background and text removed, alpha by how strongly it stands out), `frames/points/scene_XX.json` samples of that layer, one `x y r g b a` per row with x, y in 0–1. Place particles, trace lines or redraw shapes from these instead of guessing from a description. `track` in `frames/scenes.json` follows the layer's centre and spread over time)

| Scene | Shot | Time | Ground | Background glow | Drawn colours | Pieces | Area (x0 y0 x1 y1) | Motion |
|---|---|---|---|---|---|---|---|---|
| scene_01 | #1 | 0.0–3.0s | #000000 | #a9968a, centre (0.54, 0.45), radius 0.28 | #a4968c #65615e #e7e2df | 102 | 0.02 0.30 0.94 0.95 | zoom in 4%/s, pans (+1.6%, -0.6%)/s |
| scene_02 | #1 | 3.0–5.2s | #000000 | #44483f, centre (0.48, 0.39), radius 0.23 | #eeeeee #7a7b76 #4b4d45 | 85 | 0.09 0.01 0.99 0.95 | morphs in from the last scene, pans (+0.5%, -0.2%)/s |
| scene_03 | #1 | 5.2–7.2s | #000000 | #6e625a, centre (0.28, 0.23), radius 0.28 | #7d97a4 #4f4c4a #f7f7f6 | 29 | 0.11 0.10 0.81 0.95 | morphs in from the last scene |
| scene_04 | #1 | 7.2–9.0s | #000000 | #98867a, centre (0.45, 0.43), radius 0.25 | #76726d #b8aba1 #edebe9 | 69 | 0.02 0.31 0.86 0.95 | morphs in from the last scene, zoom out 3%/s, pans (+1.8%, +0.5%)/s |

Per-shot motion timeline (measured: positions in % of frame width / height, colours sampled once the element settles; read together with the key-frame strip)

**Motion #1 0.0–9.0s · 1 events**

- Ground #000002; other main colours #1b1a1c #5c5652 #797371 #3c3834; drawn layer #a2a0a1 #7f7875 #514d4d #ece8e7
Element crops (numbers match the motion list below; L = the continuously moving layer mid-shot and at the end, S = elements that never move), full-size files in `shots/`:

- S1. never moves: shape / text block · x 73%–84%, y 88%–92% · #cbc9cc · [crop](shots/shot_001_st_01.jpg)
- S2. never moves: shape / text block · x 5%–72%, y 89%–96% · #fffdff · [crop](shots/shot_001_st_02.jpg)
- [crop L1](shots/shot_001_ly_01.jpg) [crop L2](shots/shot_001_ly_02.jpg) · Continuous layer: 20% of the frame moves through the whole shot (x 0%–84%, y 0%–65%), e.g. drifting gradients, particle flow, breathing glow
1. 7.67–8.93s · middle (x 36%–53%, y 62%–70%) · appears, slides rightward, ease-in-out · #bab8bb · [crop](shots/shot_001_el_01.jpg)
