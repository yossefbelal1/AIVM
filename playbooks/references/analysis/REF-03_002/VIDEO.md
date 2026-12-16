---
videomd: 1
name: pin-002-d900a9fe
description: '“pin_002_d900a9fe”. Made with (inferred): 3D render 65%, AI-generated video 35%'
source:
  file: pin_002_d900a9fe.mp4
  sha256: d900a9fe6ae5ebbf29e7ed009d9d7ccddb0a4ec8f631ff0b01e99e04d53bcde1
  duration: 15.1
  size: 720x1280
  fps: 30.0
  aspect: '9:16'
shots: 5
lang: en
made_mix:
  cg_3d: 0.6534
  ai_video: 0.3466
confidence: 0.529
readers:
- tools
open_questions: 8
generator:
  name: rea-video
  version: 0.1.0
---

# pin_002_d900a9fe.mp4

**Verdict** (inferred): Mixed production: 3D render 65% + AI-generated video 35% (35% of the duration lacks evidence for live action vs AI, to confirm); audio: music 101.3BPM (to confirm, leaning stock library music)
**Made with** (inferred, by duration): 3D render 65%, AI-generated video 35%
**Remake**: 3 3D render shots + 2 AI video shots → 2 generation units, 2 MiniMax H3 / H3 Max calls

## Next steps

- No VLM ran: if you can see images, review first: `rea-video review <this dir>` → fill `review_answers.json` → `rea-video apply-review <this dir>`
- Remake: Capsule Cinema does the generation, assembly and checks. `rea-video remake <this dir>` hands over to it, does what can be done automatically and keeps the original elsewhere; `remake/status.md` says per shot what is left. Add incoming clips to `remake/mine.json` and run it again
- AI shots: prompts are in the generation units of `video/remake.md`; for automatic generation use Capsule Cinema: `scripts/remake_reference.py prepare <this dir>`, then `run <jobs.json> --dry-run` (paid: ask the user first)

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-vi…
- Shot #1 (0.0–3.1s): 3D render at only 50% confidence, runner-up AI-generated video
- Shot #2 (3.1–6.1s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- Shot #3 (6.1–8.3s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- Shot #4 (8.3–12.1s): 3D render at only 57% confidence, runner-up AI-generated video
- Shot #5 (12.1–15.1s): 3D render at only 58% confidence, runner-up AI-generated video
- No AI listened to the soundtrack: real voice versus TTS is inferred from the waveform; the effects were found on the separated effects track and their types are…
- music source to confirm: most likely stock library music (63%); how to check is under “Sound”

## Map

Read this page first; for detail, open only the file you need. Each line is `path | ~tokens | what is in it · when to read it`; paths are relative to this directory.

```videomd-map
video/timeline.md | 397 | Timeline: one line per shot · what a stretch says, which shots need review, how a shot was made
video/content.md | 75 | Content and structure · what it says, the narrative line, structure, the script
video/cast.md | 32 | Cast, scenes and props · reference images for characters, first-frame prompts
video/sound.md | 394 | Sound · voice, music, sound effects, beats and sources
video/rhythm.md | 263 | Rhythm and key frames · when cuts and transitions happen, shot lengths, the change curve, key frames of each shot
video/remake.md | 1597 | Remake plan · generation units, shoots, code builds, real material to collect, acting and emotion
video/shots/*.md | 478 | Per-shot detail, tokens per file on average · checking one shot: what is seen, the inference and its basis, prompts, frames
breakdown.json | 16002 | Full raw data · for programs; a model rarely needs it
shots/ | - | contact sheet, first and last frame of each shot · checking by eye
storyboard.jpg | - | storyboard of the whole video · the whole video at a glance
stems/ | - | voice, music and effects stems · listening, remaking the sound
audio.png | - | waveform and beat chart · seeing the rhythm
```

## How to read

- One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
- `story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
- Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).
- What is “seen” can be checked against the frames; what is “inferred” is the tools' and image readers' judgement, with the basis in each shot file. When they disagree, trust the frames.
