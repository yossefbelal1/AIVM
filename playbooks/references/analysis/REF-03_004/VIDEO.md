---
videomd: 1
name: pin-004-08ec950b
description: '“pin_004_08ec950b”. Made with (inferred): 3D render 76%, code / template render 17%, AI-generated video 7%'
source:
  file: pin_004_08ec950b.mp4
  sha256: 08ec950b52dfdbc1dedbbd4813bd017e566f32e0be9a9634fbae69d369c52c2b
  duration: 45.467
  size: 720x1280
  fps: 30.0
  aspect: '9:16'
shots: 11
lang: en
made_mix:
  cg_3d: 0.7632
  code_render: 0.1657
  ai_video: 0.0711
confidence: 0.714
readers:
- tools
open_questions: 6
generator:
  name: rea-video
  version: 0.1.0
---

# pin_004_08ec950b.mp4

**Verdict** (inferred): Mixed production: 3D render 76% + code / template render 17% + AI-generated video 7%; overlays: static graphics (composited in code / an editor); audio: voice + music 178.2BPM (to confirm, leaning stock library music)
**Made with** (inferred, by duration): 3D render 76%, code / template render 17%, AI-generated video 7%
**Remake**: 2 AI video shots + 7 3D render shots → 4 generation units, 4 MiniMax H3 / H3 Max calls; code render / screen capture 2 shots → 1 code project (2 parts)

## Next steps

- No VLM ran: if you can see images, review first: `rea-video review <this dir>` → fill `review_answers.json` → `rea-video apply-review <this dir>`
- Remake: Capsule Cinema does the generation, assembly and checks. `rea-video remake <this dir>` hands over to it, does what can be done automatically and keeps the original elsewhere; `remake/status.md` says per shot what is left. Add incoming clips to `remake/mine.json` and run it again
- Code-rendered shots are best rebuilt in code by a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series), optionally on HyperFrames or Remotion, from the rhythm and key frames in `video/rhythm.md`; `rea-video code-remake <this dir>` only makes a quick draft for particles / data-visualisation pictures
- AI shots: prompts are in the generation units of `video/remake.md`; for automatic generation use Capsule Cinema: `scripts/remake_reference.py prepare <this dir>`, then `run <jobs.json> --dry-run` (paid: ask the user first)

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-vi…
- Shot #2 (3.5–6.4s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- Shot #3 (6.4–6.8s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with …
- Shot #9 (32.6–34.3s): 3D render at only 46% confidence, runner-up AI-generated video
- No AI listened to the soundtrack: real voice versus TTS is inferred from the waveform; the effects were found on the separated effects track and their types are…
- music source to confirm: most likely stock library music (52%); how to check is under “Sound”

## Map

Read this page first; for detail, open only the file you need. Each line is `path | ~tokens | what is in it · when to read it`; paths are relative to this directory.

```videomd-map
video/timeline.md | 701 | Timeline: one line per shot · what a stretch says, which shots need review, how a shot was made
video/content.md | 87 | Content and structure · what it says, the narrative line, structure, the script
video/cast.md | 32 | Cast, scenes and props · reference images for characters, first-frame prompts
video/sound.md | 548 | Sound · voice, music, sound effects, beats and sources
video/rhythm.md | 596 | Rhythm and key frames · when cuts and transitions happen, shot lengths, the change curve, key frames of each shot
video/remake.md | 3923 | Remake plan · generation units, shoots, code builds, real material to collect, acting and emotion
video/shots/*.md | 509 | Per-shot detail, tokens per file on average · checking one shot: what is seen, the inference and its basis, prompts, frames
breakdown.json | 35034 | Full raw data · for programs; a model rarely needs it
shots/ | - | contact sheet, first and last frame of each shot · checking by eye
storyboard.jpg | - | storyboard of the whole video · the whole video at a glance
stems/ | - | voice, music and effects stems · listening, remaking the sound
frames/ | - | picture scenes: full-size frames, the drawn layer cut out and sampled, measurements · remaking rendered pictures
audio.png | - | waveform and beat chart · seeing the rhythm
```

## How to read

- One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
- `story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
- Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).
- What is “seen” can be checked against the frames; what is “inferred” is the tools' and image readers' judgement, with the basis in each shot file. When they disagree, trust the frames.
