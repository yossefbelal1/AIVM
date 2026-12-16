# How this video was made: pin_001_ce66401e.mp4

**How it was made**: Mixed production: live action or AI, to confirm 70% + 3D render 25% + still image + pan/zoom 6%

- 0:47 · vertical 9:16 · 27 shots, 1.8s each on average
- Confidence 56%, based on: tool measurements
- ⚠️ **Nobody has looked at the picture yet**: live action / AI / 3D / code render come from pixel statistics only and are often wrong across the board after platform transcoding. Turn on a VLM or have an agent review the shots before remaking from this report
- ⚠️ 28 points are uncertain, see “Open questions”

![storyboard](storyboard.jpg)

# Part one · Breakdown: how this video is built

## Production pipeline at a glance

| Stage | What this video uses | Remake approach |
|---|---|---|
| **Base picture** | AI-generated video 17 shots (70%), 3D render 8 shots (25%), still image + pan/zoom 2 shots (6%) | AI in 7 generations; a single image held or moved |
| **Packaging** | Stickers / GIFs: animated sticker / GIF ×1; SFX hits on: cut ×5; 1 persistent layers (unchanged across cuts: lay each on once for its span, not per shot): animated sticker / GIF 28.4–31.2s | export `packaging/timeline.json` for timeline alignment |
| **Sound** | voice（TTS voice-over）, 3 distinct effects (9 hits) | voice: TTS voice-over; effects: add from a library at the listed times |

## Content and structure

- The whole video's content was not analysed this time (needs AI image reading); subtitle text is under “Packaging layer”

- No narrative line this time (what each shot is doing in the story needs AI image reading); the “Picture” column of the shot list is a start

## Shot list

| # | Frame | Time | Picture | Camera | Made with |
|---|---|---|---|---|---|
| 1 | ![#1](shots/shot_001_first.jpg) | 0:00.0 · 0.7s | — | smooth move | AI-generated video |
| 2 | ![#2](shots/shot_002_first.jpg) | 0:00.7 · 1.1s | — | smooth move | 3D render |
| 3 | ![#3](shots/shot_003_first.jpg) | 0:01.8 · 1.2s | — | whole-frame zoom / pan | still image + pan/zoom |
| 4 | ![#4](shots/shot_004_first.jpg) | 0:03.0 · 1.3s | — | smooth move | AI-generated video |
| 5 | ![#5](shots/shot_005_first.jpg) | 0:04.2 · 1.4s | — | smooth move | 3D render |
| 6 | ![#6](shots/shot_006_first.jpg) | 0:05.6 · 1.1s | — | smooth move | AI-generated video |
| 7 | ![#7](shots/shot_007_first.jpg) | 0:06.7 · 0.7s | — | smooth move | AI-generated video |
| 8 | ![#8](shots/shot_008_first.jpg) | 0:07.4 · 1.9s | — | smooth move | AI-generated video |
| 9 | ![#9](shots/shot_009_first.jpg) | 0:09.3 · 2.2s | — | smooth move | AI-generated video |
| 10 | ![#10](shots/shot_010_first.jpg) | 0:11.5 · 1.3s | — | smooth move | AI-generated video |
| 11 | ![#11](shots/shot_011_first.jpg) | 0:12.9 · 1.4s | — | smooth move | still image + pan/zoom |
| 12 | ![#12](shots/shot_012_first.jpg) | 0:14.3 · 5.9s | — | smooth move | AI-generated video |
| 13 | ![#13](shots/shot_013_first.jpg) | 0:20.2 · 1.5s | — | smooth move | 3D render |
| 14 | ![#14](shots/shot_014_first.jpg) | 0:21.7 · 1.3s | — | smooth move | 3D render |
| 15 | ![#15](shots/shot_015_first.jpg) | 0:23.0 · 1.5s | — | smooth move | 3D render |
| 16 | ![#16](shots/shot_016_first.jpg) | 0:24.4 · 1.2s | — | smooth move | 3D render |
| 17 | ![#17](shots/shot_017_first.jpg) | 0:25.6 · 1.4s | — | smooth move | AI-generated video |
| 18 | ![#18](shots/shot_018_first.jpg) | 0:27.0 · 1.2s | — | smooth move | AI-generated video |
| 19 | ![#19](shots/shot_019_first.jpg) | 0:28.3 · 1.5s | — | smooth move | AI-generated video |
| 20 | ![#20](shots/shot_020_first.jpg) | 0:29.8 · 1.5s | — | smooth move | AI-generated video |
| 21 | ![#21](shots/shot_021_first.jpg) | 0:31.3 · 1.6s | — | smooth move | AI-generated video |
| 22 | ![#22](shots/shot_022_first.jpg) | 0:32.9 · 2.3s | — | smooth move | 3D render |
| 23 | ![#23](shots/shot_023_first.jpg) | 0:35.2 · 4.3s | — | smooth move | AI-generated video |
| 24 | ![#24](shots/shot_024_first.jpg) | 0:39.4 · 1.4s | — | smooth move | AI-generated video |
| 25 | ![#25](shots/shot_025_first.jpg) | 0:40.8 · 1.6s | — | smooth move | 3D render |
| 26 | ![#26](shots/shot_026_first.jpg) | 0:42.4 · 2.9s | — | smooth move | AI-generated video |
| 27 | ![#27](shots/shot_027_first.jpg) | 0:45.3 · 2.2s | — | smooth move | AI-generated video |

## Cast, scenes and props

- No cast extracted this time (needs AI image reading); shots where the face detector saw a face (person or character): #18, #21

## Packaging layer (subtitles / styled text / stickers / sound-effect hits)

- Stickers / GIFs: animated sticker / GIF ×1
- SFX hits on: cut ×5
- 1 persistent layers (unchanged across cuts: lay each on once for its span, not per shot): animated sticker / GIF 28.4–31.2s

**Stickers / GIFs / picture-in-picture**

| Time | Kind | Position | Motion | Confidence | Crop |
|---|---|---|---|---|---|
| 28.40–31.20s | animated sticker / GIF | x30% y3% w20% h9% | animated | medium (unchanged across a cut) | ![sticker_01](packaging/sticker_01.jpg) |

- Remake: find matching stickers and GIFs in an asset library

## Sound

**Voice**

- Source: TTS voice-over
- Remake: TTS voice-over: CapCut text-to-speech or another TTS tool, with a similar voice and pace

**Sound effects** (9 hits, 3 distinct sounds)

| Sound | Listen | Type | Times used | At | On screen |
|---|---|---|---|---|---|
| F1 | [listen](sfx/sfx_01.wav) | other | 6 | 0.1s, 1.8s, 3.0s, 4.2s, 5.4s, 7.7s | cut |
| F2 | [listen](sfx/sfx_02.wav) | other | 2 | 6.5s, 35.2s | cut |
| F3 | [listen](sfx/sfx_03.wav) | other | 1 | 13.4s | — |

- Remake: play each sound, find a similar one in your editor's library and place it at the times under “At”

**Listen to the tracks**

- voice: [stems/vocals.wav](stems/vocals.wav)

<details class="ref"><summary>Sound measurements and evidence</summary>

![audio](audio.png)

- Loudness -16.3 dBFS, peak -2.8 dBFS
- sound runs across cuts, laid in post as one bed (background changes 4.5dB at cuts vs 4.1dB within shots)
- Voice on 87% of the duration, pitch about 154.2Hz
- Voice source: TTS voice-over (TTS voice-over 64%, human recording 27%, native dialogue from the AI video model 9%)
  - Voice and background sound run across cuts: the voice-over was laid on separately in post (TTS or a human voice-over)

</details>

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-video review, look at each shot and merge with apply-review; otherwise configure a VLM: set GEMINI_API_KEY to use Gemini directly; for another multimodal model (GPT-4o, Doubao, Qwen-VL...), set REA_VLM_BASE_URL, REA_VLM_API_KEY and REA_VLM_MODEL. Then rerun with --vlm): live action / AI / 3D is decided by signal forensics alone; configure a multimodal model and rerun with --vlm, or have an agent review the frames
- Shot #1 (0.0–0.7s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #2 (0.7–1.8s): 3D render at only 37% confidence, runner-up live action
- Shot #3 (1.8–3.0s): photo / image: real material or generated, to confirm
- Shot #4 (3.0–4.2s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #5 (4.2–5.6s): 3D render at only 54% confidence, runner-up AI-generated video
- Shot #6 (5.6–6.7s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #7 (6.7–7.4s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with little sensor noise; live footage downloaded from a platform or re-compressed looks the same, needs an image reader
- Shot #8 (7.4–9.3s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #9 (9.3–11.5s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #10 (11.5–12.9s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #11 (12.9–14.3s): photo / image: real material or generated, to confirm
- Shot #12 (14.3–20.2s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #14 (21.7–23.0s): 3D render at only 54% confidence, runner-up AI-generated video
- Shot #15 (23.0–24.4s): 3D render at only 52% confidence, runner-up AI-generated video
- Shot #16 (24.4–25.6s): 3D render at only 44% confidence, runner-up AI-generated video
- Shot #17 (25.6–27.0s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #18 (27.0–28.3s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #19 (28.3–29.8s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #20 (29.8–31.3s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #21 (31.3–32.9s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #22 (32.9–35.2s): 3D render at only 49% confidence, runner-up AI-generated video
- Shot #23 (35.2–39.4s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #24 (39.4–40.8s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #25 (40.8–42.4s): 3D render at only 45% confidence, runner-up AI-generated video
- Shot #26 (42.4–45.3s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Shot #27 (45.3–47.5s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- No AI listened to the soundtrack: real voice versus TTS is inferred from the waveform; the effects were found on the separated effects track and their types are estimated from the sound. Play the stems and each effect under “Sound” to check

# Part two · Remake plan

Planned for **MiniMax H3 / H3 Max**: ≤15 s per call, several shots per call, takes reference video (3 clips, ≤15 s in all), ≤9 reference images, first / last frame, native sound. Name another model and the split, lengths and prompts are redone for it.

## Remake it yourself: do it in this order

Copy the method and the rhythm, not the pictures: keep what each part does and fill it with your own content and material.

This is a AI story short. Do the steps in this order; the detail for each is in the matching subsection below.

1. **Write the content**: one picture of your own for each of the 27 shots in the shot list
2. **Fill in the prompts**: this run had no image reading, so the shot descriptions in the units are empty; have the agent read the shots first
3. **Generate**: 7 calls (45 s), several shots each. Each shot gets one source frame for composition (subtitles erased, in `remake/refs/`), the swapped-in people, animals and products get reference images, and the prompt lists the shots in order
4. **Adapt the prompts to your model**: each unit's draft is already laid out in MiniMax H3 / H3 Max's shot, tag and audio format; refine it against the model's prompt guide before generating, or have the agent rewrite it against the guide
5. **Stills with moves**: swap in your images; the agent moves them the way the original does
6. **Voice**: the original is TTS voice-over; record it yourself or use TTS
7. **Edit**: follow the order and lengths in the shot list; the original has 27 shots at 1.8s each; 3 transitions under “Edit”
8. **Subtitles and styled text**: timing and style under “Packaging layer”
9. **Sound effects**: 9; place similar ones from a library at the times under “Sound”
10. **Put it together and compare**: hand the shots you made to the agent; it places them on the original timeline, keeps the original where yours are missing, and renders a side-by-side comparison with the original

### AI generation

**7 generations, 45 s in total**

> ⚠️ G1, G2, G3, G4, G5, G6, G7: the prompts are the tool's drafts, already in MiniMax H3 / H3 Max's layout. Check them against the model's conventions and good prompts for similar shots, then put the finals into `remake/prompts.json` and have the agent check the format.

- **How it is generated**: multi-shot from key frames

| Part | Shots | Time | Length | Prepare |
|---|---|---|---|---|
| G1 | #1, #2, #4, #5 | 0.0–1.8s, 3.0–5.6s | generate 5s, trim to 4.4s | reference images |
| G2 | #6–#9 | 5.6–11.5s | 5.9s | reference images |
| G3 | #10, #12 | 11.5–12.9s, 14.3–20.2s | generate 8s, trim to 7.3s | reference images |
| G4 | #13–#15 | 20.2–24.4s | generate 5s, trim to 4.2s | reference images |
| G5 | #16–#19 | 24.4–29.8s | generate 6s, trim to 5.3s | reference images |
| G6 | #20–#23 | 29.8–39.4s | 9.7s | reference images |
| G7 | #24–#27 | 39.4–47.5s | generate 9s, trim to 8.1s | reference images |

<details class="ref"><summary>Why it is split this way</summary>

- Grouping: consecutive shots share a call where they fit, ≤10s per call, ≤4 shots; a long stretch is cut at a scene change first
- Inputs: the model also takes reference video, but key frames are used here: one key frame per shot fixes composition and look, swapped-in things get their own images
- Audio: the model can generate action sound effects and ambience along with the picture; voice-over is better done as separate TTS and mixed in, so copy and timing stay editable
- Packaging: the sticker on the generated shots is post-production packaging: keep it out of the prompts (erased from source references) and lay it back on from the packaging timeline after generation

</details>

<details><summary>Frames to make first (25)</summary>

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
| #10 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_010_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot010.png` |
| #12 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_012_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot012.png` |
| #13 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_013_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot013.png` |
| #14 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_014_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot014.png` |
| #15 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_015_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot015.png` |
| #16 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_016_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot016.png` |
| #17 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_017_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot017.png` |
| #18 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_018_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot018.png` |
| #19 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_019_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot019.png` |
| #20 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_020_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot020.png` |
| #21 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_021_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot021.png` |
| #22 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_022_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot022.png` |
| #23 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_023_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot023.png` |
| #24 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_024_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot024.png` |
| #25 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_025_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot025.png` |
| #26 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_026_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot026.png` |
| #27 | first frame | text-to-image (or low-denoise I2I from source frame) | `shots/shot_027_first.jpg` (source first frame: composition and style reference) | `remake/redrawn/shot027.png` |

- **#1 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pan / track
- **#2 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper middle of the frame, camera push-in
- **#4 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#5 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject centred in frame, camera pull-out
- **#6 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pull-out
- **#7 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#8 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper middle of the frame, camera push-in
- **#9 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#10 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#12 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper middle of the frame, camera push-in
- **#13 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#14 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. full shot, subject centred in frame, camera push-in
- **#15 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the right of the frame, camera push-in
- **#16 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper middle of the frame, camera pull-out
- **#17 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#18 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera push-in
- **#19 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper right of the frame, camera pan / track
- **#20 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper left of the frame, camera push-in
- **#21 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the lower right of the frame, camera pan / track
- **#22 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. close-up, subject centred in frame, camera pull-out
- **#23 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pull-out
- **#24 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the right of the frame, camera push-in
- **#25 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject in the right of the frame, camera pull-out
- **#26 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium close-up, subject centred in frame, camera pan / track
- **#27 first frame (text-to-image (or low-denoise I2I from source frame))**
  - Image prompt: Vertical 9:16. medium shot, subject in the upper middle of the frame, camera push-in

</details>

<details><summary>G1 · shots #1, #2, #4, #5 · 4.4s</summary>

- reference images: source frames of shots #1, #2, #4, #5 (subtitles erased)

- these shots are separated by inserts in the cut: generate them together and put the inserts back in the edit

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:00.660, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:01.760, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:03.020, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G2 · shots #6–#9 · 5.9s</summary>

- reference images: source frames of shots #6, #7, #8, #9 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.120, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:01.820, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:03.740, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G3 · shots #10, #12 · 7.3s</summary>

- reference images: source frames of shots #10, #12 (subtitles erased)

- these shots are separated by inserts in the cut: generate them together and put the inserts back in the edit

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.320, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G4 · shots #13–#15 · 4.2s</summary>

- reference images: source frames of shots #13, #14, #15 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.460, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:02.740, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G5 · shots #16–#19 · 5.3s</summary>

- reference images: source frames of shots #16, #17, #18, #19 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.160, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:02.600, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:03.820, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G6 · shots #20–#23 · 9.7s</summary>

- reference images: source frames of shots #20, #21, #22, #23 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.500, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:03.120, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:05.400, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
overall_soundscape: Only the natural sounds of the actions on screen.
non_diegetic_music: N/A
```

</details>

<details><summary>G7 · shots #24–#27 · 8.1s</summary>

- reference images: source frames of shots #24, #25, #26, #27 (subtitles erased)

Draft prompt (in MiniMax H3 / H3 Max's layout; check it and put the final into remake/prompts.json before generating):

```text
integrated_multimodal_description: Generate the shots below in order in one go, hard cuts between them; each shot takes composition, size and camera from its source frame image. Vertical 9:16; night / low-light ambient, no dedicated fill, soft light, cool tones, background clearly blurred.
[Shot 1] (no description: write one in the image review) (composition: <Picture 1>)
[Shot 2] At 00:01.400, the camera cuts to: (no description: write one in the image review) (composition: <Picture 2>)
[Shot 3] At 00:02.960, the camera cuts to: (no description: write one in the image review) (composition: <Picture 3>)
[Shot 4] At 00:05.880, the camera cuts to: (no description: write one in the image review) (composition: <Picture 4>)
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

### Local rebuild

- #3 still image + pan/zoom 1.2s; #11 still image + pan/zoom 1.4s: one image + the measured zoom / pan parameters, rendered straight from ffmpeg

### Edit

- Cut in the order and lengths of the shot list
- Rhythm: 1.8s per shot; transitions cut×23, flash cut×2, wipe×1

**Transitions**

| Time | Into shot | Transition |
|---|---|---|
| 14.3–14.4s | #12 | flash cut, a few frames |
| 39.3–39.5s | #24 | wipe, downwards, 0.2s |
| 42.4–42.6s | #26 | flash cut, 0.2s |

## Appendix

### Shot by shot

Each shot has two parts: what is visible on screen, and how the tools infer it was made (with the basis); remake prompts last. Folded by default.

<details class="ref"><summary>#1 00:00.000–00:00.660 · AI-generated video + code / editor overlays (static graphics)</summary>

![shot_001](shots/shot_001.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pan / track; key light frame right, three-quarter front; soft light (wide lit-to-shadow ramp); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 65%, 3D render 18%, live action 6% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.30, 105 colours, 4% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.82) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#2 00:00.660–00:01.760 · 3D render</summary>

![shot_002](shots/shot_002.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 37%, live action 23%, AI-generated video 21% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Native 50fps with almost no duplicate frames: generators usually output 24/30fps, native high-frame-rate footage is mostly phone / camera captured

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#3 00:01.760–00:02.980 · still image + pan/zoom</summary>

![shot_003](shots/shot_003.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: still image + pan/zoom 86%, AI-generated video 9%, screen recording / screenshot 1% (deterministic)
- Still source: unknown
- Material: to confirm; real or not, to confirm: photo / image
- Basis (tool measurements, not necessarily visible to the eye):
  - Whole frame moves as one rigid transform (100% inliers, 0.05px residual, no local motion) → pan/zoom on a still image: zoom -2.6%/s, pan 15px/s
  - Photographic texture: noise σ=0.38, 98 colours, 3% flat blocks
  - Native 50fps with almost no duplicate frames: generators usually output 24/30fps, native high-frame-rate footage is mostly phone / camera captured

- Remake: Still-image move: one image + the measured zoom / pan parameters, reproduced exactly with local ffmpeg

</details>

<details class="ref"><summary>#4 00:02.980–00:04.240 · AI-generated video</summary>

![shot_004](shots/shot_004.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frame left, three-quarter front; soft light (wide lit-to-shadow ramp); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 44%, 3D render 39%, code / template render 8% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.14) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#5 00:04.240–00:05.600 · 3D render</summary>

![shot_005](shots/shot_005.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera pull-out; key light frame right, three-quarter front; medium-soft; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 54%, AI-generated video 26%, code / template render 13% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 35% flat colour blocks, 95% of pixels use only 74 colours, 29% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.22) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#6 00:05.600–00:06.720 · AI-generated video</summary>

![shot_006](shots/shot_006.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pull-out; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 45%, 3D render 37%, code / template render 8% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.58) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#7 00:06.720–00:07.420 · AI-generated video</summary>

![shot_007](shots/shot_007.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frame right, three-quarter front; medium-soft; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 41%, live action 33%, 3D render 14% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with little sensor noise; live footage downloaded from a platform or re-compressed looks the same, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.29, 82 colours, 4% flat blocks
  - Native 50fps with almost no duplicate frames: generators usually output 24/30fps, native high-frame-rate footage is mostly phone / camera captured

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#8 00:07.420–00:09.340 · AI-generated video</summary>

![shot_008](shots/shot_008.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera push-in; key light frame left, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 55%, 3D render 27%, code / template render 7% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.18, 96 colours, 19% flat blocks
  - Per-frame sharpness oscillates periodically (period 2 frames, correlation 0.10) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#9 00:09.340–00:11.540 · AI-generated video</summary>

![shot_009](shots/shot_009.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frame left (side light); soft light (wide lit-to-shadow ramp); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 60%, 3D render 18%, live action 10% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.20, 90 colours, 12% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.67) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#10 00:11.540–00:12.860 · AI-generated video</summary>

![shot_010](shots/shot_010.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frame left, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 46%, 3D render 27%, live action 14% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.29, 61 colours, 7% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.43) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#11 00:12.860–00:14.300 · still image + pan/zoom</summary>

![shot_011](shots/shot_011.jpg)

**Visible on screen** (check against the frames)
- No image description (no VLM or agent image review in this run)

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: still image + pan/zoom 72%, AI-generated video 17%, screen recording / screenshot 4% (deterministic)
- Still source: unknown
- Material: to confirm; real or not, to confirm: photo / image
- Basis (tool measurements, not necessarily visible to the eye):
  - Whole frame moves as one rigid transform (97% inliers, 0.23px residual, no local motion) → pan/zoom on a still image: zoom -8.4%/s, pan 33px/s
  - Native 50fps with almost no duplicate frames: generators usually output 24/30fps, native high-frame-rate footage is mostly phone / camera captured

- Remake: Still-image move: one image + the measured zoom / pan parameters, reproduced exactly with local ffmpeg

</details>

<details class="ref"><summary>#12 00:14.300–00:20.240 · AI-generated video</summary>

![shot_012](shots/shot_012.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera push-in; key light frame right, three-quarter front; soft light (wide lit-to-shadow ramp); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 62%, live action 17%, 3D render 11% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.23, 126 colours, 11% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.28) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#13 00:20.240–00:21.700 · 3D render</summary>

![shot_013](shots/shot_013.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frame right, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 63%, AI-generated video 18%, code / template render 12% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Rendered texture: 32% flat colour blocks, 95% of pixels use only 35 colours, 15% axis-aligned edges
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.66) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#14 00:21.700–00:22.980 · 3D render</summary>

![shot_014](shots/shot_014.jpg)

**Visible on screen** (check against the frames)
- Framing / light: full shot; centred; camera push-in; key light frame left, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 54%, AI-generated video 23%, code / template render 11% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.15) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#15 00:22.980–00:24.440 · 3D render</summary>

![shot_015](shots/shot_015.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; right of centre; camera push-in; key light frame left, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 52%, AI-generated video 29%, code / template render 11% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.06) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#16 00:24.440–00:25.600 · 3D render</summary>

![shot_016](shots/shot_016.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera pull-out; key light frame left, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 43%, AI-generated video 33%, code / template render 14% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.71) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#17 00:25.600–00:27.040 · AI-generated video</summary>

![shot_017](shots/shot_017.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 45%, 3D render 36%, code / template render 7% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.44) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#18 00:27.040–00:28.260 · AI-generated video</summary>

![shot_018](shots/shot_018.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 49%, 3D render 27%, AI avatar (talking head) 7% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.16, 123 colours, 19% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.57) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#19 00:28.260–00:29.780 · AI-generated video + code / editor overlays (animated sticker / GIF)</summary>

![shot_019](shots/shot_019.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; right of centre; camera pan / track; key light frame left, three-quarter front; hard light (sharp shadow edge); warm tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 44%, live action 29%, 3D render 17% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.74, 82 colours, 8% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.80) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#20 00:29.780–00:31.280 · AI-generated video + code / editor overlays (animated sticker / GIF)</summary>

![shot_020](shots/shot_020.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; left of centre; camera push-in; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 46%, 3D render 36%, code / template render 7% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.61) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#21 00:31.280–00:32.900 · AI-generated video</summary>

![shot_021](shots/shot_021.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; right of centre; camera pan / track; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 75%, AI avatar (talking head) 10%, live action 5% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Low-light shot: 65% of the frame is near-black but grainy (not a solid fill), flat blocks cover only 3% of the lit part, and there is a face: the flat blocks / small palette come from crushed shadows, not counted as rendered texture
  - Photographic texture: noise σ=0.10, 82 colours, 36% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.35) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#22 00:32.900–00:35.180 · 3D render</summary>

![shot_022](shots/shot_022.jpg)

**Visible on screen** (check against the frames)
- Framing / light: close-up; centred; camera pull-out; key light frame right, three-quarter front; hard light (sharp shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 49%, AI-generated video 30%, code / template render 10% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.27) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#23 00:35.180–00:39.440 · AI-generated video</summary>

![shot_023](shots/shot_023.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pull-out; key light frame right, three-quarter front; medium-soft; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 59%, live action 23%, 3D render 9% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.35, 99 colours, 4% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.37) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#24 00:39.440–00:40.840 · AI-generated video</summary>

![shot_024](shots/shot_024.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; right of centre; camera push-in; key light frame left (side light); soft light (wide lit-to-shadow ramp); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 56%, 3D render 26%, code / template render 6% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.18, 139 colours, 21% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.52) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#25 00:40.840–00:42.400 · 3D render</summary>

![shot_025](shots/shot_025.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; right of centre; camera pull-out; key light frame left, three-quarter front; medium-soft; cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: 3D render 45%, AI-generated video 33%, code / template render 10% (deterministic)
- Material: rendered by the creator
- Basis (tool measurements, not necessarily visible to the eye):
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.38) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: 3D render: a video model gives an approximation (see the generation units); for precise multiple angles, model in 3D and render in Blender

</details>

<details class="ref"><summary>#26 00:42.400–00:45.320 · AI-generated video</summary>

![shot_026](shots/shot_026.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium close-up; centred; camera pan / track; key light frontal (from the camera side; both sides of the subject about equally bright); soft light (almost no lit / shadow edge); cool tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 63%, live action 18%, 3D render 9% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.36, 95 colours, 2% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.16) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

<details class="ref"><summary>#27 00:45.320–00:47.520 · AI-generated video</summary>

![shot_027](shots/shot_027.jpg)

**Visible on screen** (check against the frames)
- Framing / light: medium shot; centred; camera push-in; key light frame left, three-quarter front; soft light (wide lit-to-shadow ramp); neutral tone

**How it was made, as inferred by the tools** (inferred, not seen)
- Inference: AI-generated video 61%, 3D render 22%, live action 6% (deterministic)
- ⚠️ To confirm: AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image reader
- Material: AI-generated
- Basis (tool measurements, not necessarily visible to the eye):
  - Photographic texture: noise σ=0.17, 166 colours, 18% flat blocks
  - Per-frame sharpness oscillates periodically (period 6 frames, correlation 0.17) with no duplicate frames: frame interpolation / rate conversion, or just the rhythm of a re-encode (transcodes whose platform tags were stripped show it too); not enough on its own to call AI

- Remake: Source is AI-generated: remake it with a video model; which shots share a call and what it is fed (the source clip, keyframes or first / last frames) depend on the chosen model, see the generation units in the remake plan

</details>

### Metadata clues

- Encoder: `Lavf62.12.100`

### Notes

- Deterministic forensics is reliable on motion, whole-frame pan/zoom, rendered texture and 24→30 fps conversion; telling live action from AI from 3D needs image reading (a VLM or an AI assistant's review), and a look at the frames yourself.
- Platform transcoding usually strips metadata; missing metadata proves nothing.
- The full data is in `breakdown.json`; the package for models starts at `VIDEO.md`.

---

Made with [REA-VIDEO](https://github.com/JuneYaooo/rea-video) · https://github.com/JuneYaooo/rea-video
