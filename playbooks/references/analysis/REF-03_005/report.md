# How this video was made: pin_005_22a410c9.mp4

**How it was made**: code / template render 100%

- 0:08 · vertical 9:16 · 1 shots, 9.0s each on average
- Confidence 56%, based on: tool measurements
- ⚠️ **Nobody has looked at the picture yet**: live action / AI / 3D / code render come from pixel statistics only and are often wrong across the board after platform transcoding. Turn on a VLM or have an agent review the shots before remaking from this report
- ⚠️ 5 points are uncertain, see “Open questions”

![storyboard](storyboard.jpg)

# Part one · Breakdown: how this video is built

## Production pipeline at a glance

| Stage | What this video uses | Remake approach |
|---|---|---|
| **Base picture** | code / template render 1 shot (100%) | screen recording / motion graphics in code |
| **Packaging** | no overlaid subtitles, styled text or stickers | none needed |
| **Sound** | voice, music (140 BPM, to confirm), 1 sound effects | music: find a track with the same tempo and mood; effects: add from a library at the listed times |

## Content and structure

- The whole video's content was not analysed this time (needs AI image reading)

- No narrative line this time (what each shot is doing in the story needs AI image reading); the “Picture” column of the shot list is a start

## Shot list

| # | Frame | Time | Picture | Camera |
|---|---|---|---|---|
| 1 | ![#1](shots/shot_001_first.jpg) | 0:00.0 · 9.0s | — | static (subject moves) |

## Cast, scenes and props

- No cast extracted this time (needs AI image reading)

## Sound

**Voice**

- female-leaning
- Source: to confirm
- Remake: capsule-cinema DoubaoTTSTool / UniversalTTSTool (or a MiniMax cloned voice); use duration-controlled TTS when it must fit the original time window; follow each line's delivery in the script, add tone tags only on the lines where the emotion turns, and write lines the way they are spoken (pauses, fillers), not as written copy

**Music**

- Tempo: 140 BPM; F major; ending: cut off hard
- Source: to confirm
- Remake: The original track leans stock library music: search a library by BPM / mood / key for a similar track, or generate a royalty-free track in a similar style with AI

**Sound effects** (1)

| Sound | Listen | Type | Times used | At | On screen |
|---|---|---|---|---|---|
| F1 | [listen](sfx/sfx_01.wav) | ding | 1 | 0.9s | — |

- Remake: play each sound, find a similar one in your editor's library and place it at the times under “At”

**Listen to the tracks**

- voice: [stems/vocals.wav](stems/vocals.wav)
- music: [stems/music.wav](stems/music.wav)

<details class="ref"><summary>Sound measurements and evidence</summary>

![audio](audio.png)

- Loudness -18.0 dBFS, peak -1.7 dBFS
- Voice on 61% of the duration, pitch about 344.5Hz
- Voice source: to confirm (TTS voice-over 43%, human recording 43%, native dialogue from the AI video model 14%)
- tempo may also be 69.8/279.3 BPM; music on 83% of the duration (0.5–7.99s)
- Music source: to confirm (stock library music 63%, well-known song 23%, AI-generated music 13%)
  - The music is a bed under the picture: in a regular video the bed usually comes from a stock library (prior)
  - The voice is speech / narration, not singing (sustained-pitch ratio 0.00): a regular "voice-over + music bed" video
  - The music is hard-cut at the end (still at full level when the video stops): typical of a trimmed existing track
  - Nothing about this track beyond the format prior and weak cues like the ending (no source heard, no platform music tag): source to confirm; an AI-generated bed cannot be told from a library bed here
  - How to confirm: Check the music tag on the original Douyin / Xiaohongshu / TikTok post: a song title → existing track; "original sound - @creator" → uploaded by the creator (for music videos, usually an AI song)
  - How to confirm: Run it through Shazam / ACRCloud or another song-ID service: a hit means an existing song

</details>

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-video review, look at each shot and merge with apply-review; otherwise configure a VLM: set GEMINI_API_KEY to use Gemini directly; for another multimodal model (GPT-4o, Doubao, Qwen-VL...), set REA_VLM_BASE_URL, REA_VLM_API_KEY and REA_VLM_MODEL. Then rerun with --vlm): live action / AI / 3D is decided by signal forensics alone; configure a multimodal model and rerun with --vlm, or have an agent review the frames
- Shot #1 (0.0–9.0s): code / template render at only 56% confidence, runner-up 3D render
- No AI listened to the soundtrack: real voice versus TTS is inferred from the waveform; the effects were found on the separated effects track and their types are estimated from the sound. Play the stems and each effect under “Sound” to check
- music source to confirm: most likely stock library music (63%); how to check is under “Sound”
- voice source to confirm: most likely TTS voice-over (43%); how to check is under “Sound”

# Part two · Remake plan

## Remake it yourself: do it in this order

Copy the method and the rhythm, not the pictures: keep what each part does and fill it with your own content and material.

This is a motion-graphics explainer. Do the steps in this order; the detail for each is in the matching subsection below.

1. **Write the content**: the original is one take, described in the shot list; write your own
2. **Voice**: where the original voice comes from is to confirm; record it yourself or use TTS
3. **Motion graphics**: have the agent make an editable first version and change the text and pictures on top of it rather than starting from scratch; the first version is only a start, where it differs from the original is under “Code build”
4. **Music**: find a track at the same tempo and mood (source: to confirm, about 140 BPM, F major)
5. **Sound effects**: 1; place similar ones from a library at the times under “Sound”
6. **Put it together and compare**: hand the shots you made to the agent; it places them on the original timeline, keeps the original where yours are missing, and renders a side-by-side comparison with the original

### Code build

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

<details class="ref"><summary>Motion #1 0.0–9.0s · 1 events</summary>

![#1 0.0–9.0s](shots/shot_001_strip.jpg)

- Ground #000002; other main colours #1b1a1c #5c5652 #797371 #3c3834; drawn layer #a2a0a1 #7f7875 #514d4d #ece8e7
Element crops (numbers match the motion list below; L = the continuously moving layer mid-shot and at the end, S = elements that never move), full-size files in `shots/`:

![#1 0.0–9.0s](shots/shot_001_elements.jpg)

- S1. never moves: shape / text block · x 73%–84%, y 88%–92% · #cbc9cc · [crop](shots/shot_001_st_01.jpg)
- S2. never moves: shape / text block · x 5%–72%, y 89%–96% · #fffdff · [crop](shots/shot_001_st_02.jpg)
- [crop L1](shots/shot_001_ly_01.jpg) [crop L2](shots/shot_001_ly_02.jpg) · Continuous layer: 20% of the frame moves through the whole shot (x 0%–84%, y 0%–65%), e.g. drifting gradients, particle flow, breathing glow
1. 7.67–8.93s · middle (x 36%–53%, y 62%–70%) · appears, slides rightward, ease-in-out · #bab8bb · [crop](shots/shot_001_el_01.jpg)

</details>

### Edit

- Cut in the order and lengths of the shot list
- Rhythm: 9.0s per shot

## Appendix

### Shot by shot

Each shot has two parts: what is visible on screen, and how the tools infer it was made (with the basis); remake prompts last. Folded by default.

<details class="ref"><summary>#1 00:00.000–00:08.967 · code / template render</summary>

![shot_001](shots/shot_001.jpg)

**Visible on screen** (check against the frames)
- Motion beats within the shot: 0.67s

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: code / template render 56%, 3D render 23%, AI-generated video 12% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - The picture is saturated glow on a dark ground with almost no material texture (8% fine-texture pixels; footage, AI and 3D renders keep fabric / skin / noise texture): vector / gradient graphics drawn by code
  - Rendered texture: 70% flat colour blocks, 95% of pixels use only 34 colours, 29% axis-aligned edges

- Remake: Code render: have a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series) rebuild it in code from the rhythm, key frames and layout, optionally on an HTML video framework such as HyperFrames or Remotion; 100% controllable, no video model needed

</details>

### Metadata clues

- Encoder: `Lavf61.1.100`

### Notes

- Deterministic forensics is reliable on motion, whole-frame pan/zoom, rendered texture and 24→30 fps conversion; telling live action from AI from 3D needs image reading (a VLM or an AI assistant's review), and a look at the frames yourself.
- Platform transcoding usually strips metadata; missing metadata proves nothing.
- The full data is in `breakdown.json`; the package for models starts at `VIDEO.md`.

---

Made with [REA-VIDEO](https://github.com/JuneYaooo/rea-video) · https://github.com/JuneYaooo/rea-video
