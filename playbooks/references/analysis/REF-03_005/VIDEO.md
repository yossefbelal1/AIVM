---
videomd: 1
name: pin-005-22a410c9
description: '“pin_005_22a410c9”. Made with (inferred): code / template render 100%'
source:
  file: pin_005_22a410c9.mp4
  sha256: 22a410c931c0db4cbeab2eeb6f206091895dd8a7a64d8493e102428c7c8b2ee5
  duration: 8.967
  size: 720x1280
  fps: 30.0
  aspect: '9:16'
shots: 1
lang: en
made_mix:
  code_render: 1.0
confidence: 0.562
readers:
- tools
open_questions: 5
generator:
  name: rea-video
  version: 0.1.0
---

# pin_005_22a410c9.mp4

**Verdict** (inferred): code / template render 100%; audio: voice + music 139.7BPM (to confirm, leaning stock library music) + 1 sound effects
**Made with** (inferred, by duration): code / template render 100%
**Remake**: code render / screen capture 1 shot → 1 code project

## Next steps

- No VLM ran: if you can see images, review first: `rea-video review <this dir>` → fill `review_answers.json` → `rea-video apply-review <this dir>`
- Remake: Capsule Cinema does the generation, assembly and checks. `rea-video remake <this dir>` hands over to it, does what can be done automatically and keeps the original elsewhere; `remake/status.md` says per shot what is left. Add incoming clips to `remake/mine.json` and run it again
- Code-rendered shots are best rebuilt in code by a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series), optionally on HyperFrames or Remotion, from the rhythm and key frames in `video/rhythm.md`; `rea-video code-remake <this dir>` only makes a quick draft for particles / data-visualisation pictures

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-vi…
- Shot #1 (0.0–9.0s): code / template render at only 56% confidence, runner-up 3D render
- No AI listened to the soundtrack: real voice versus TTS is inferred from the waveform; the effects were found on the separated effects track and their types are…
- music source to confirm: most likely stock library music (63%); how to check is under “Sound”
- voice source to confirm: most likely TTS voice-over (43%); how to check is under “Sound”

## Map

Read this page first; for detail, open only the file you need. Each line is `path | ~tokens | what is in it · when to read it`; paths are relative to this directory.

```videomd-map
video/timeline.md | 211 | Timeline: one line per shot · what a stretch says, which shots need review, how a shot was made
video/content.md | 75 | Content and structure · what it says, the narrative line, structure, the script
video/cast.md | 32 | Cast, scenes and props · reference images for characters, first-frame prompts
video/sound.md | 598 | Sound · voice, music, sound effects, beats and sources
video/rhythm.md | 123 | Rhythm and key frames · when cuts and transitions happen, shot lengths, the change curve, key frames of each shot
video/remake.md | 1336 | Remake plan · generation units, shoots, code builds, real material to collect, acting and emotion
video/shots/*.md | 532 | Per-shot detail, tokens per file on average · checking one shot: what is seen, the inference and its basis, prompts, frames
breakdown.json | 5498 | Full raw data · for programs; a model rarely needs it
shots/ | - | contact sheet, first and last frame of each shot · checking by eye
storyboard.jpg | - | storyboard of the whole video · the whole video at a glance
stems/ | - | voice, music and effects stems · listening, remaking the sound
sfx/ | - | a clip of each sound effect · finding matching effects
frames/ | - | picture scenes: full-size frames, the drawn layer cut out and sampled, measurements · remaking rendered pictures
audio.png | - | waveform and beat chart · seeing the rhythm
```

## How to read

- One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
- `story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
- Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).
- What is “seen” can be checked against the frames; what is “inferred” is the tools' and image readers' judgement, with the basis in each shot file. When they disagree, trust the frames.
