# How this video was made: pin_003_50e198c6.mp4

**How it was made**: Mixed production: 3D render 67% + still image + pan/zoom 26% + code / template render 7%

- 0:36 · vertical 9:16 · 20 shots, 1.8s each on average
- Confidence 62%, based on: tool measurements
- ⚠️ **Nobody has looked at the picture yet**: live action / AI / 3D / code render come from pixel statistics only and are often wrong across the board after platform transcoding. Turn on a VLM or have an agent review the shots before remaking from this report
- ⚠️ 11 points are uncertain, see “Open questions”

![storyboard](storyboard.jpg)

# Part one · Breakdown: how this video is built

## Production pipeline at a glance

| Stage | What this video uses | Remake approach |
|---|---|---|
| **Base picture** | 3D render 15 shots (67%), still image + pan/zoom 3 shots (26%), code / template render 2 shots (7%) | AI in 4 generations; screen recording / motion graphics in code; a single image held or moved |
| **Packaging** | SFX hits on: cut ×2 | export `packaging/timeline.json` for timeline alignment |
| **Sound** | voice（TTS voice-over）, 11 distinct effects (13 hits) | voice: TTS voice-over; effects: add from a library at the listed times |

## Content and structure

- The whole video's content was not analysed this time (needs AI image reading); subtitle text is under “Packaging layer”

- No narrative line this time (what each shot is doing in the story needs AI image reading); the “Picture” column of the shot list is a start

## Shot list

| # | Frame | Time | Picture | Camera | Made with |
|---|---|---|---|---|---|
| 1 | ![#1](shots/shot_001_first.jpg) | 0:00.0 · 0.8s | — | smooth move | 3D render |
| 2 | ![#2](shots/shot_002_first.jpg) | 0:00.8 · 0.8s | — | smooth move | 3D render |
| 3 | ![#3](shots/shot_003_first.jpg) | 0:01.6 · 0.6s | — | smooth move | code / template render |
| 4 | ![#4](shots/shot_004_first.jpg) | 0:02.2 · 1.2s | — | smooth move | 3D render |
| 5 | ![#5](shots/shot_005_first.jpg) | 0:03.3 · 1.6s | — | smooth move | 3D render |
| 6 | ![#6](shots/shot_006_first.jpg) | 0:04.9 · 0.4s | — | smooth move | 3D render |
| 7 | ![#7](shots/shot_007_first.jpg) | 0:05.3 · 1.0s | — | smooth move | 3D render |
| 8 | ![#8](shots/shot_008_first.jpg) | 0:06.3 · 1.0s | — | smooth move | 3D render |
| 9 | ![#9](shots/shot_009_first.jpg) | 0:07.3 · 1.6s | — | smooth move | 3D render |
| 10 | ![#10](shots/shot_010_first.jpg) | 0:09.0 · 0.9s | — | whole-frame zoom / pan | still image + pan/zoom |
| 11 | ![#11](shots/shot_011_first.jpg) | 0:09.8 · 1.4s | — | smooth move | 3D render |
| 12 | ![#12](shots/shot_012_first.jpg) | 0:11.3 · 1.9s | — | smooth move | 3D render |
| 13 | ![#13](shots/shot_013_first.jpg) | 0:13.2 · 2.1s | — | smooth move | code / template render |
| 14 | ![#14](shots/shot_014_first.jpg) | 0:15.3 · 7.5s | — | smooth move | still image + pan/zoom |
| 15 | ![#15](shots/shot_015_first.jpg) | 0:22.8 · 1.0s | — | smooth move | 3D render |
| 16 | ![#16](shots/shot_016_first.jpg) | 0:23.7 · 2.2s | — | smooth move | 3D render |
| 17 | ![#17](shots/shot_017_first.jpg) | 0:25.9 · 1.0s | — | whole-frame zoom / pan | still image + pan/zoom |
| 18 | ![#18](shots/shot_018_first.jpg) | 0:26.9 · 3.7s | — | smooth move | 3D render |
| 19 | ![#19](shots/shot_019_first.jpg) | 0:30.7 · 3.9s | — | smooth move | 3D render |
| 20 | ![#20](shots/shot_020_first.jpg) | 0:34.6 · 1.6s | — | smooth move | 3D render |

## Cast, scenes and props

- No cast extracted this time (needs AI image reading)

## Sound

**Voice**

- male-leaning
- Source: TTS voice-over
- Remake: TTS voice-over: CapCut text-to-speech or another TTS tool, with a similar voice and pace

**Sound effects** (13 hits, 11 distinct sounds)

| Sound | Listen | Type | Times used | At | On screen |
|---|---|---|---|---|---|
| F1 | [listen](sfx/sfx_01.wav) | ding | 3 | 0.9s, 8.5s, 15.7s | cut |
| F2 | [listen](sfx/sfx_02.wav) | ding | 1 | 4.6s | — |
| F3 | [listen](sfx/sfx_03.wav) | ding | 1 | 10.2s | — |
| F4 | [listen](sfx/sfx_04.wav) | ding | 1 | 14.0s | — |
| F5 | [listen](sfx/sfx_05.wav) | pop | 1 | 16.7s | — |
| F6 | [listen](sfx/sfx_06.wav) | ding | 1 | 18.8s | — |
| F7 | [listen](sfx/sfx_07.wav) | ding | 1 | 21.7s | — |
| F8 | [listen](sfx/sfx_08.wav) | pop | 1 | 22.7s | cut |
| F9 | [listen](sfx/sfx_09.wav) | ding | 1 | 26.6s | — |
| F10 | [listen](sfx/sfx_10.wav) | pop | 1 | 32.1s | — |
| F11 | [listen](sfx/sfx_11.wav) | pop | 1 | 33.2s | — |

- Remake: play each sound, find a similar one in your editor's library and place it at the times under “At”

**Listen to the tracks**

- voice: [stems/vocals.wav](stems/vocals.wav)

<details class="ref"><summary>Sound measurements and evidence</summary>

![audio](audio.png)

- Loudness -16.8 dBFS, peak -3.0 dBFS
- sound runs across cuts, laid in post as one bed (background changes 5.1dB at cuts vs 4.8dB within shots)
- Voice on 34% of the duration, pitch about 113.7Hz
- Voice source: TTS voice-over (TTS voice-over 64%, human recording 27%, native dialogue from the AI video model 9%)
  - Voice and background sound run across cuts: the voice-over was laid on separately in post (TTS or a human voice-over)

</details>

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-video review, look at each shot and merge with apply-review; otherwise configure a VLM: set GEMINI_API_KEY to use Gemini directly; for another multimodal model (GPT-4o, Doubao, Qwen-VL...), set REA_VLM_BASE_URL, REA_VLM_API_KEY and REA_VLM_MODEL. Then rerun with --vlm): live action / AI / 3D is decided by signal forensics alone; configure a multimodal model and rerun with --vlm, or have an agent review the frames
- Shot #2 (0.8–1.6s): 3D render at only 40% confidence, runner-up AI-generated video
- Shot #3 (1.6–2.2s): code / template render at only 42% confidence, runner-up 3D render
- Shot #4 (2.2–3.3s): 3D render at only 57% confidence, runner-up code / template render
- Shot #5 (3.3–4.9s): 3D render at only 60% confidence, runner-up code / template render
- Shot #6 (4.9–5.3s): 3D render at only 57% confidence, runner-up code / template render
- Shot #7 (5.3–6.3s): 3D render at only 49% confidence, runner-up AI-generated video
- Shot #8 (6.3–7.3s): 3D render at only 57% confidence, runner-up AI-generated video
- Shot #9 (7.3–9.0s): 3D render at only 50% confidence, runner-up AI-generated video
- Shot #19 (30.7–34.6s): 3D render at only 55% confidence, runner-up code / template render
- No AI listened to the soundtrack: real voice versus TTS is inferred from the waveform; the effects were found on the separated effects track and their types are estimated from the sound. Play the stems and each effect under “Sound” to check

# Part two · Remake plan

Planned for **MiniMax H3 / H3 Max**: ≤15 s per call, several shots per call, takes reference video (3 clips, ≤15 s in all), ≤9 reference images, first / last frame, native sound. Name another model and the split, lengths and prompts are redone for it.

## Remake it yourself: do it in this order

Copy the method and the rhythm, not the pictures: keep what each part does and fill it with your own content and material.

This is a 3D / animation. Do the steps in this order; the detail for each is in the matching subsection below. 26% of the time is a stills with pan and zoom (photo story); its steps are included.

1. **Write the content**: one picture of your own for each of the 20 shots in the shot list
2. **Fill in the prompts**: this run had no image reading, so the shot descriptions in the units are empty; have the agent read the shots first
3. **Generate**: 4 calls (24 s), several shots each. Each shot gets one source frame for composition (subtitles erased, in `remake/refs/`), the swapped-in people, animals and products get reference images, and the prompt lists the shots in order
4. **Adapt the prompts to your model**: each unit's draft is already laid out in MiniMax H3 / H3 Max's shot, tag and audio format; refine it against the model's prompt guide before generating, or have the agent rewrite it against the guide
5. **Motion graphics**: have the agent make an editable first version and change the text and pictures on top of it rather than starting from scratch; the first version is only a start, where it differs from the original is under “Code build”
6. **Stills with moves**: swap in your images; the agent moves them the way the original does
7. **Voice**: the original is TTS voice-over; record it yourself or use TTS
8. **Edit**: follow the order and lengths in the shot list; the original has 20 shots at 1.8s each; 11 transitions under “Edit”
9. **Subtitles and styled text**: timing and style under “Packaging layer”
10. **Sound effects**: 13; place similar ones from a library at the times under “Sound”
11. **Put it together and compare**: hand the shots you made to the agent; it places them on the original timeline, keeps the original where yours are missing, and renders a side-by-side comparison with the original

### AI generation

**4 generations, 24 s in total**

> ⚠️ G1, G2, G3, G4: the prompts are the tool's drafts, already in MiniMax H3 / H3 Max's layout. Check them against the model's conventions and good prompts for similar shots, then put the finals into `remake/prompts.json` and have the agent check the format.

- **How it is generated**: multi-shot from key frames

| Part | Shots | Time | Length | Prepare |
|---|---|---|---|---|
| G1 | #1, #2, #4, #5 | 0.0–1.6s, 2.2–4.9s | generate 5s, trim to 4.4s | reference images |
| G2 | #6–#9 | 4.9–9.0s | generate 5s, trim to 4.0s | reference images |
| G3 | #11, #12, #15, #16 | 9.8–13.2s, 22.8–25.9s | 6.5s | reference images |
| G4 | #18–#20 | 26.9–36.2s | generate 10s, trim to 9.2s | reference images |

<details class="ref"><summary>Why it is split this way</summary>

- Grouping: consecutive shots share a call where they fit, ≤10s per call, ≤4 shots; a long stretch is cut at a scene change first
- Inputs: the model also takes reference video, but key frames are used here: one key frame per shot fixes composition and look, swapped-in things get their own images
- Audio: the model can generate action sound effects and ambience along with the picture; voice-over is better done as separate TTS and mixed in, so copy and timing stay editable

</details>

<details><summary>Frames to make first (15)</summary>

When swapping people or products, or switching to shot-by-shot image-to-video, prepare each shot's first frame as below:

| Shot | Role | How | Reference images | Save as |
|---|---|---|---|---|
| #1 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_001_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot001.png` |
| #2 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_002_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot002.png` |
| #4 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_004_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot004.png` |
| #5 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_005_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot005.png` |
| #6 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_006_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot006.png` |
| #7 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_007_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot007.png` |
| #8 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_008_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot008.png` |
| #9 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_009_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot009.png` |
| #11 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_011_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot011.png` |
| #12 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_012_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot012.png` |
| #15 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_015_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot015.png` |
| #16 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_016_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot016.png` |
| #18 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_018_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot018.png` |
| #19 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_019_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot019.png` |
| #20 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_020_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot020.png` |

- **#1 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#2 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the left of the frame, camera push-in
- **#4 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#5 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pull-out
- **#6 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject centred in frame, camera pull-out
- **#7 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the lower middle of the frame, camera push-in
- **#8 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the lower middle of the frame, camera pan / track
- **#9 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject centred in frame, camera pan / track
- **#11 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. close-up, subject centred in frame, camera push-in
- **#12 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#15 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pan / track
- **#16 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject centred in frame, camera push-in
- **#18 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pan / track
- **#19 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject centred in frame, camera push-in
- **#20 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the upper middle of the frame

</details>

<details><summary>G1 · shots #1, #2, #4, #5 · 4.4s</summary>

- reference images: source frames of shots #1, #2, #4, #5 (subtitles erased)

- these shots are separated by inserts in the cut: generate them together and put the inserts back in the edit

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, medium-soft, neutral tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:00.767, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:01.600, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:02.767, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G2 · shots #6–#9 · 4.0s</summary>

- reference images: source frames of shots #6, #7, #8, #9 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, medium-soft, neutral tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:00.367, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:01.367, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:02.400, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G3 · shots #11, #12, #15, #16 · 6.5s</summary>

- reference images: source frames of shots #11, #12, #15, #16 (subtitles erased)

- these shots are separated by inserts in the cut: generate them together and put the inserts back in the edit

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, medium-soft, neutral tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.433, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:03.366, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:04.333, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G4 · shots #18–#20 · 9.2s</summary>

- reference images: source frames of shots #18, #19, #20 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, medium-soft, neutral tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:03.733, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:07.666, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>Prompt guides for MiniMax H3 / H3 Max</summary>

- https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_base_en.md
- https://huggingface.co/MiniMaxAI/MiniMax-H3/raw/main/docs/VIDEO_PROMPT_WRITING_GUIDE_ref_en.md
- https://platform.minimax.io/docs/api-reference/video-generation-v2-create
- https://docs.comfy.org/tutorials/video/minimax/minimax-h3-prompt-guide.md

</details>

### Code build

Have a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series) rebuild it in code as one project, optionally on an HTML video framework such as HyperFrames or Remotion: cuts, transitions and each shot's key frames from "Rhythm and key frames", layout, colours and elements from the scenes below. Text and UI are 100% controllable, changing copy is a data change.

- Part 1: shots #3 (1.6–2.2s)
- Part 2: shots #13 (13.2–15.3s)

Remake assets (all in the report folder; hand them over together with the data below to whoever writes the code, or to an LLM):
- `shots/shot_XXX_first.jpg` / `_last.jpg`: first / last frame of each shot at full size, for layout, type size and margins
- `shots/shot_XXX_strip.jpg`: key frames about every 0.5 s, to follow the animation
- `shots/shot_XXX_elements.jpg` and `_el_NN.jpg` / `_st_NN.jpg` / `_ly_NN.jpg`: full-size crop of every element once settled, numbered as in the motion timeline; redraw shapes from them, cut out icons, logos and illustrations that cannot be redrawn
- `packaging/overlays.ass`, `packaging/timeline.json`: timing, position and colour of the text

How to build the pictures (by the measured picture type):
- glow on dark: Dark ground + gradient-filled text / lines, glow from two stacked CSS drop-shadows or an SVG feGaussianBlur, brightness breathing per frame
- line art / dots: SVG paths drawn on with stroke-dashoffset, or Canvas flow lines from a noise field / dots placed on a target shape; match stroke width, colour and density from the frame

| Shot | Time | Build | Picture | Camera | Colours | On-screen text |
|---|---|---|---|---|---|---|
| #3 | 1.6–2.2s | glow on dark | (to fill from the images: what the elements form and how they move) | push in 5%/s, picture drifts left, rotates | ground #001016 · #000002 #0a151c #e2e0e3 #181f26 · drawn #e8e6e8 #cdcacc #9c9b9e #5e6066 | — |
| #13 | 13.2–15.3s | line art / dots | (to fill from the images: what the elements form and how they move) | push in 1%/s, picture drifts up | ground #fcfdff · #f0f2f3 #cccccc · drawn #1e1c1e #b9b7b6 #646264 #e0bb4f | — |

**Picture scenes** (a new scene whenever what is drawn moves or changes shape as a whole inside a shot. `frames/` holds first / middle / last full-size frames per scene, `scene_XX_layer.png` the drawn layer of the middle frame (background and text removed, alpha by how strongly it stands out), `frames/points/scene_XX.json` samples of that layer, one `x y r g b a` per row with x, y in 0–1. Place particles, trace lines or redraw shapes from these instead of guessing from a description. `track` in `frames/scenes.json` follows the layer's centre and spread over time)

| Scene | Shot | Time | Ground | Background glow | Drawn colours | Pieces | Area (x0 y0 x1 y1) | Motion |
|---|---|---|---|---|---|---|---|---|
| scene_01 | #3 | 1.6–2.2s | #001413 | #dfdfde, centre (0.21, 0.28), radius 0.26 | #e6e6e5 #b0b0b0 #666b6d | 35 | 0.01 0.11 0.72 0.49 | — |
| scene_02 | #13 | 13.2–15.3s | #ffffff | #dbdbdb, centre (0.23, 0.42), radius 0.14 | #1a1a1a #b9b8ad #5e5e5e | 41 | 0.12 0.20 0.98 0.76 | zoom in 7%/s, pans (-0.9%, -2.4%)/s |

Per-shot motion timeline (measured: positions in % of frame width / height, colours sampled once the element settles; read together with the key-frame strip)

<details class="ref"><summary>Motion #3 1.6–2.2s · 2 events</summary>

![#3 1.6–2.2s](shots/shot_003_strip.jpg)

- Ground #001016; other main colours #000002 #0a151c #e2e0e3 #181f26; drawn layer #e8e6e8 #cdcacc #9c9b9e #5e6066
Element crops (numbers match the motion list below; L = the continuously moving layer mid-shot and at the end, S = elements that never move), full-size files in `shots/`:

![#3 1.6–2.2s](shots/shot_003_elements.jpg)

- S1. never moves: shape / text block · x 80%–94%, y 35%–41% · #212329 · [crop](shots/shot_003_st_01.jpg)
- S2. never moves: shape / text block · x 96%–100%, y 43%–45% · #1d2229 · [crop](shots/shot_003_st_02.jpg)
- [crop L1](shots/shot_003_ly_01.jpg) [crop L2](shots/shot_003_ly_02.jpg) · Continuous layer: 8% of the frame moves through the whole shot (x 0%–80%, y 6%–56%), e.g. drifting gradients, particle flow, breathing glow
1. 1.67–1.73s · bottom left (x 0%–27%, y 60%–89%) · disappears, instant · #1b2128 · [crop](shots/shot_003_el_01.jpg)
2. 2.13–2.20s · bottom left (x 0%–11%, y 68%–79%) · appears, instant · #272c33 · [crop](shots/shot_003_el_02.jpg)

</details>

<details class="ref"><summary>Motion #13 13.2–15.3s (fade in) · 10 events</summary>

![#13 13.2–15.3s (fade in)](shots/shot_013_strip.jpg)

- Ground #fcfdff; other main colours #f0f2f3 #cccccc; drawn layer #1e1c1e #b9b7b6 #646264 #e0bb4f
Element crops (numbers match the motion list below; L = the continuously moving layer mid-shot and at the end, S = elements that never move), full-size files in `shots/`:

![#13 13.2–15.3s (fade in)](shots/shot_013_elements.jpg)

- [crop L1](shots/shot_013_ly_01.jpg) [crop L2](shots/shot_013_ly_02.jpg) · Continuous layer: 4% of the frame moves through the whole shot (x 9%–98%, y 19%–80%), e.g. drifting gradients, particle flow, breathing glow
1. 13.27–15.20s · top (x 7%–100%, y 12%–38%) · appears, unfolds rightward (draw-on / grow / wipe), linear · #69676a · [crop](shots/shot_013_el_01.jpg)
2. 13.87–15.13s · middle (x 7%–84%, y 39%–51%) · changes, moves rightward, ease-in · #c4c2bd · [crop](shots/shot_013_el_02.jpg)
3. 14.07–15.20s · bottom right (x 53%–100%, y 68%–79%) · appears, unfolds leftward (draw-on / grow / wipe), ease-in-out · #7f7d80 · [crop](shots/shot_013_el_03.jpg)
4. 15.00–15.20s · middle left (x 11%–38%, y 30%–36%) · appears, unfolds upward (draw-on / grow / wipe), ease-in · #2f2d30 · [crop](shots/shot_013_el_04.jpg)
5. 15.00–15.20s · middle (x 29%–84%, y 39%–45%) · changes, moves leftward, ease-in · #bab8ac · [crop](shots/shot_013_el_05.jpg)
6. 15.07–15.20s · bottom (x 38%–47%, y 68%–73%) · appears, slides upward, instant · #5d5b5e · [crop](shots/shot_013_el_06.jpg)
7. 15.07–15.20s · bottom right (x 82%–91%, y 68%–73%) · appears, slides upward, instant · #8e8c8f · [crop](shots/shot_013_el_07.jpg)
8. 15.13–15.20s · top left (x 11%–38%, y 11%–15%) · appears, instant · #6e6c6f · [crop](shots/shot_013_el_08.jpg)
9. 15.13–15.20s · top (x 62%–71%, y 20%–25%) · appears, instant · #7c7a7d · [crop](shots/shot_013_el_09.jpg)
10. 15.13–15.20s · bottom left (x 16%–24%, y 68%–71%) · appears, instant · #8a888b · [crop](shots/shot_013_el_10.jpg)

</details>

### Local rebuild

- #10 still image + pan/zoom 0.9s; #14 still image + pan/zoom 7.5s; #17 still image + pan/zoom 1.0s: one image + the measured zoom / pan parameters, rendered straight from ffmpeg

### Edit

- Cut in the order and lengths of the shot list
- Rhythm: 1.8s per shot; transitions blur transition×2, cut×8, fade×2, slide×4, whip pan×1, zoom transition×2

**Transitions**

| Time | Into shot | Transition |
|---|---|---|
| 2.1–2.2s | #4 | slide, upwards, the old picture slides away, 0.2s |
| 5.2–5.4s | #7 | slide, upwards, the old picture slides away, 0.2s |
| 6.2–6.4s | #8 | slide, rightwards, both pictures move, 0.2s |
| 7.3–7.6s | #9 | whip pan, leftwards, 0.3s |
| 8.9–9.1s | #10 | zoom transition, 0.2s |
| 9.8–9.9s | #11 | slide, leftwards, both pictures move, 0.2s |
| 13.1–13.4s | #13 | fade, through white, 0.4s |
| 15.0–16.2s | #14 | blur transition, 1.2s |
| 25.9–26.2s | #17 | blur transition, 0.3s |
| 30.3–31.1s | #19 | fade, through black, 0.8s |
| 34.6–34.6s | #20 | zoom transition |

## Appendix

### Shot by shot

Each shot has two parts: what is visible on screen, and how the tools infer it was made (with the basis); remake prompts last. Folded by default.

<details class="ref"><summary>#1 00:00.000–00:00.767 · 3D render</summary>

![shot_001](shots/shot_001.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 62%, code / template render 24%, AI-generated video 6% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 56% flat colour blocks, 95% of pixels use only 55 colours, 46% axis-aligned edges

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#2 00:00.767–00:01.600 · 3D render</summary>

![shot_002](shots/shot_002.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; left of centre; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); hard light (sharp shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 40%, AI-generated video 38%, code / template render 10% (deterministic)
- Material: rendered by the creator

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#3 00:01.600–00:02.167 · code / template render</summary>

![shot_003](shots/shot_003.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: code / template render 42%, 3D render 36%, AI-generated video 14% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - The picture is saturated glow on a dark ground with almost no material texture (10% fine-texture pixels; footage, AI and 3D renders keep fabric / skin / noise texture): vector / gradient graphics drawn by code
  - Rendered texture: 72% flat colour blocks, 95% of pixels use only 14 colours, 7% axis-aligned edges

- Remake: Code render: have a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series) rebuild it in code from the rhythm, key frames and layout, optionally on an HTML video framework such as HyperFrames or Remotion; 100% controllable, no video model needed

</details>

<details class="ref"><summary>#4 00:02.167–00:03.333 · 3D render</summary>

![shot_004](shots/shot_004.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 57%, code / template render 22%, AI-generated video 14% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 67% flat colour blocks, 95% of pixels use only 14 colours, 9% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 2 frames, correlation 0.17) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#5 00:03.333–00:04.933 · 3D render</summary>

![shot_005](shots/shot_005.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pull-out; key light frame right, three-quarter front; hard light (sharp shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 60%, code / template render 19%, AI-generated video 15% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 65% flat colour blocks, 95% of pixels use only 60 colours, 33% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.10) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#6 00:04.933–00:05.300 · 3D render + code / editor overlays (static graphics)</summary>

![shot_006](shots/shot_006.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera pull-out; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 57%, code / template render 21%, AI-generated video 14% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 59% flat colour blocks, 95% of pixels use only 73 colours, 39% axis-aligned edges

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#7 00:05.300–00:06.300 · 3D render</summary>

![shot_007](shots/shot_007.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 49%, AI-generated video 32%, code / template render 10% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 2 frames, correlation 0.31) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#8 00:06.300–00:07.333 · 3D render</summary>

![shot_008](shots/shot_008.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pan / track; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 57%, AI-generated video 24%, code / template render 12% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 46% flat colour blocks, 95% of pixels use only 75 colours, 30% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period None frames, correlation 0.00) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#9 00:07.333–00:08.967 · 3D render</summary>

![shot_009](shots/shot_009.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera pan / track; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); warm tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 50%, AI-generated video 20%, code / template render 12% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 26% flat colour blocks, 95% of pixels use only 53 colours, 21% axis-aligned edges

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#10 00:08.967–00:09.833 · still image + pan/zoom (designed / rendered graphic)</summary>

![shot_010](shots/shot_010.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: still image + pan/zoom 74%, AI-generated video 15%, screen recording / screenshot 4% (deterministic)
- Still source: graphic
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Whole frame moves as one rigid transform (99% inliers, 0.07px residual, no local motion) → pan/zoom on a still image: zoom -13.7%/s, pan 71px/s
  - Rendered texture: 23% flat colour blocks, 95% of pixels use only 54 colours, 35% axis-aligned edges

- Remake: Still-image move: one image + the measured zoom / pan parameters, reproduced exactly with local ffmpeg

</details>

<details class="ref"><summary>#11 00:09.833–00:11.267 · 3D render</summary>

![shot_011](shots/shot_011.jpg)

**Visible on screen** (check against the frames)
- Framing / light: close-up; centred; camera push-in; key light frame right, three-quarter front; soft light (wide lit-to-shadow ramp); warm tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 61%, code / template render 18%, AI-generated video 13% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 31% flat colour blocks, 95% of pixels use only 70 colours, 41% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 2 frames, correlation 0.23) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#12 00:11.267–00:13.200 · 3D render</summary>

![shot_012](shots/shot_012.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); medium-soft; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 71%, code / template render 23%, AI-generated video 1% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 61% flat colour blocks, 95% of pixels use only 21 colours, 60% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.09) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#13 00:13.200–00:15.267 · code / template render</summary>

![shot_013](shots/shot_013.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: code / template render 87%, screen recording / screenshot 4%, 3D render 3% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - On a light ground the dark part is almost all thin lines / dots (only 17% shade gently): line art, generative strokes or dot graphics, not a shaded photo or 3D surface
  - Rendered texture: 86% flat colour blocks, 95% of pixels use only 1 colours, 30% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 2 frames, correlation 0.18) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI
  - Nearly colourless frame (saturation 0.01) with only 1 colours: a flat UI / document picture, not a shaded 3D render

- Remake: Code render: have a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series) rebuild it in code from the rhythm, key frames and layout, optionally on an HTML video framework such as HyperFrames or Remotion; 100% controllable, no video model needed

</details>

<details class="ref"><summary>#14 00:15.267–00:22.767 · still image + pan/zoom (designed / rendered graphic)</summary>

![shot_014](shots/shot_014.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: still image + pan/zoom 61%, screen recording / screenshot 19%, AI-generated video 14% (deterministic)
- Still source: graphic
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Whole frame moves as one rigid transform (100% inliers, 0.05px residual, no local motion) → pan/zoom on a still image: zoom +0.1%/s, pan 25px/s
  - Rendered texture: 92% flat colour blocks, 95% of pixels use only 3 colours, 31% axis-aligned edges

- Remake: Still-image move: one image + the measured zoom / pan parameters, reproduced exactly with local ffmpeg

</details>

<details class="ref"><summary>#15 00:22.767–00:23.733 · 3D render</summary>

![shot_015](shots/shot_015.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pan / track; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 64%, code / template render 18%, AI-generated video 12% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 23% flat colour blocks, 95% of pixels use only 30 colours, 47% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 4 frames, correlation 0.58) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#16 00:23.733–00:25.933 · 3D render</summary>

![shot_016](shots/shot_016.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); medium-soft; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 68%, code / template render 14%, AI-generated video 12% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 58% flat colour blocks, 95% of pixels use only 22 colours, 28% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.18) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#17 00:25.933–00:26.933 · still image + pan/zoom (designed / rendered graphic)</summary>

![shot_017](shots/shot_017.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: still image + pan/zoom 74%, AI-generated video 15%, screen recording / screenshot 5% (deterministic)
- Still source: graphic
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Whole frame moves as one rigid transform (100% inliers, 0.14px residual, no local motion) → pan/zoom on a still image: zoom -10.8%/s, pan 93px/s
  - Rendered texture: 97% flat colour blocks, 95% of pixels use only 1 colours, 40% axis-aligned edges
  - 97% of background pixels never change frame to frame while local elements move: 2D compositing / code-driven motion graphics

- Remake: Still-image move: one image + the measured zoom / pan parameters, reproduced exactly with local ffmpeg

</details>

<details class="ref"><summary>#18 00:26.933–00:30.667 · 3D render</summary>

![shot_018](shots/shot_018.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pan / track; key light frame right, three-quarter front; hard light (sharp shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 62%, code / template render 17%, AI-generated video 14% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 64% flat colour blocks, 95% of pixels use only 55 colours, 32% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.04) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#19 00:30.667–00:34.600 · 3D render + code / editor overlays (static graphics)</summary>

![shot_019](shots/shot_019.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); medium-soft; neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 55%, code / template render 19%, AI-generated video 16% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 37% flat colour blocks, 95% of pixels use only 80 colours, 39% axis-aligned edges

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#20 00:34.600–00:36.166 · 3D render + code / editor overlays (static graphics)</summary>

![shot_020](shots/shot_020.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; key light frame right, three-quarter front; medium-soft; neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 60%, code / template render 20%, AI-generated video 11% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 31% flat colour blocks, 95% of pixels use only 52 colours, 38% axis-aligned edges

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

### Metadata clues

- Encoder: `Lavf62.12.100`

### Notes

- Deterministic forensics is reliable on motion, whole-frame pan/zoom, rendered texture and 24→30 fps conversion; telling live action from AI from 3D needs image reading (a VLM or an AI assistant's review), and a look at the frames yourself.
- Platform transcoding usually strips metadata; missing metadata proves nothing.
- The full data is in `breakdown.json`; the package for models starts at `VIDEO.md`.

---

Made with [REA-VIDEO](https://github.com/JuneYaooo/rea-video) · https://github.com/JuneYaooo/rea-video
