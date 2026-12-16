---
videomd: 1
name: auto-comingsoon-15s
description: '“AUTO_ComingSoon_15s”. Made with (inferred): AI-generated video 60%, live action 18%, code / template render 15%, 3D render 7%'
source:
  file: AUTO_ComingSoon_15s.mp4
  sha256: 97ff718ddddca3e1c25741cda6e13147656ae78e174044df423e4e1eaa94f5ea
  duration: 15.0
  size: 1080x1920
  fps: 30.0
  aspect: '9:16'
shots: 13
lang: en
made_mix:
  ai_video: 0.6
  live_action: 0.1823
  code_render: 0.1467
  cg_3d: 0.0711
confidence: 0.531
readers:
- tools
open_questions: 14
generator:
  name: rea-video
  version: 0.1.0
---

# AUTO_ComingSoon_15s.mp4

**Verdict** (inferred): Mixed production: live action or AI, to confirm 60% + live action 18% + code / template render 15% + 3D render 7%; overlays: static graphics (composited in code / an editor); real material used: live footage (1.6s), live footage (own footage or a film / drama clip, confirm by looking) (1.2s); audio: music 123.0BPM (to confirm, leaning stock library music)
**Made with** (inferred, by duration): AI-generated video 60%, live action 18%, code / template render 15%, 3D render 7%
**Remake**: 9 AI video shots + 1 3D render shot → 3 generation units, 3 MiniMax H3 / H3 Max calls; live action 2 shots → 1 scene, 2 camera setups; code render / screen capture 1 shot → 1 code project
**Real material to collect**: 2 shots (18% of the duration), list in `video/remake.md`

## Next steps

- No VLM ran: if you can see images, review first: `rea-video review <this dir>` → fill `review_answers.json` → `rea-video apply-review <this dir>`
- Remake: Capsule Cinema does the generation, assembly and checks. `rea-video remake <this dir>` hands over to it, does what can be done automatically and keeps the original elsewhere; `remake/status.md` says per shot what is left. Add incoming clips to `remake/mine.json` and run it again
- Code-rendered shots are best rebuilt in code by a strong coding model (such as Claude Opus 5.5 or later, or the Gemini 4 series), optionally on HyperFrames or Remotion, from the rhythm and key frames in `video/rhythm.md`; `rea-video code-remake <this dir>` only makes a quick draft for particles / data-visualisation pictures
- AI shots: prompts are in the generation units of `video/remake.md`; for automatic generation use Capsule Cinema: `scripts/remake_reference.py prepare <this dir>`, then `run <jobs.json> --dry-run` (paid: ask the user first)

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-vi…
- Shot #2 (1.6–2.7s): live action at only 58% confidence, runner-up AI-generated video
- Shot #3 (2.7–4.0s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with …
- Shot #4 (4.0–5.1s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with …
- Shot #5 (5.1–6.0s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with …
- Shot #6 (6.0–7.1s): 3D render at only 39% confidence, runner-up AI-generated video
- Shot #7 (7.1–7.8s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with …
- Shot #8 (7.8–9.4s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- 6 more, see the `flag` lines in `video/timeline.md`

## Map

Read this page first; for detail, open only the file you need. Each line is `path | ~tokens | what is in it · when to read it`; paths are relative to this directory.

```videomd-map
video/timeline.md | 838 | Timeline: one line per shot · what a stretch says, which shots need review, how a shot was made
video/content.md | 87 | Content and structure · what it says, the narrative line, structure, the script
video/cast.md | 32 | Cast, scenes and props · reference images for characters, first-frame prompts
video/sound.md | 367 | Sound · voice, music, sound effects, beats and sources
video/rhythm.md | 369 | Rhythm and key frames · when cuts and transitions happen, shot lengths, the change curve, key frames of each shot
video/look.md | 666 | Camera, lighting and editing · for filmed shots: framing, camera, lighting, kit
video/remake.md | 3392 | Remake plan · generation units, shoots, code builds, real material to collect, acting and emotion
video/shots/*.md | 461 | Per-shot detail, tokens per file on average · checking one shot: what is seen, the inference and its basis, prompts, frames
breakdown.json | 35426 | Full raw data · for programs; a model rarely needs it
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
