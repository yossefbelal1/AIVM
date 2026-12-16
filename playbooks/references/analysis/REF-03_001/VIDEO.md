---
videomd: 1
name: pin-001-ce66401e
description: '“pin_001_ce66401e”. Made with (inferred): AI-generated video 70%, 3D render 25%, still image + pan/zoom 6%'
source:
  file: pin_001_ce66401e.mp4
  sha256: ce66401ec2a402e94e4d49139b5536bd7c342d628cbaff46a2f2d1d42040bde4
  duration: 47.52
  size: 720x1280
  fps: 50.0
  aspect: '9:16'
shots: 27
lang: en
made_mix:
  ai_video: 0.6987
  cg_3d: 0.2454
  still_motion: 0.056
confidence: 0.559
readers:
- tools
open_questions: 28
generator:
  name: rea-video
  version: 0.1.0
---

# pin_001_ce66401e.mp4

**Verdict** (inferred): Mixed production: live action or AI, to confirm 70% + 3D render 25% + still image + pan/zoom 6%; overlays: animated sticker / GIF, static graphics (composited in code / an editor); audio: voice + 9 sound effects; packaging: stickers / GIFs ×1
**Made with** (inferred, by duration): AI-generated video 70%, 3D render 25%, still image + pan/zoom 6%
**Remake**: 17 AI video shots + 8 3D render shots → 7 generation units, 7 MiniMax H3 / H3 Max calls; still-image move / static frame 2 shots → rebuilt locally

## Next steps

- No VLM ran: if you can see images, review first: `rea-video review <this dir>` → fill `review_answers.json` → `rea-video apply-review <this dir>`
- Remake: Capsule Cinema does the generation, assembly and checks. `rea-video remake <this dir>` hands over to it, does what can be done automatically and keeps the original elsewhere; `remake/status.md` says per shot what is left. Add incoming clips to `remake/mine.json` and run it again
- AI shots: prompts are in the generation units of `video/remake.md`; for automatic generation use Capsule Cinema: `scripts/remake_reference.py prepare <this dir>`, then `run <jobs.json> --dry-run` (paid: ask the user first)

## Open questions

- The VLM did not run (No VLM; live action / AI / 3D are told apart from pixel statistics only, so confidence is limited. An agent that can see images: run rea-vi…
- Shot #1 (0.0–0.7s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- Shot #2 (0.7–1.8s): 3D render at only 37% confidence, runner-up live action
- Shot #3 (1.8–3.0s): photo / image: real material or generated, to confirm
- Shot #4 (3.0–4.2s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- Shot #5 (4.2–5.6s): 3D render at only 54% confidence, runner-up AI-generated video
- Shot #6 (5.6–6.7s): AI or live action, to confirm: only a sharpness rhythm, no duplicate frames (re-encodes leave it too) and no AIGC label, needs an image read…
- Shot #7 (6.7–7.4s): AI or live action, to confirm: no 24fps-source duplicate frames and no AIGC / generator label, so the AI call rests on a clean picture with …
- 20 more, see the `flag` lines in `video/timeline.md`

## Map

Read this page first; for detail, open only the file you need. Each line is `path | ~tokens | what is in it · when to read it`; paths are relative to this directory.

```videomd-map
video/timeline.md | 1431 | Timeline: one line per shot · what a stretch says, which shots need review, how a shot was made
video/content.md | 87 | Content and structure · what it says, the narrative line, structure, the script
video/cast.md | 50 | Cast, scenes and props · reference images for characters, first-frame prompts
video/sound.md | 299 | Sound · voice, music, sound effects, beats and sources
video/rhythm.md | 1076 | Rhythm and key frames · when cuts and transitions happen, shot lengths, the change curve, key frames of each shot
video/packaging.md | 163 | Packaging · subtitles, styled text, stickers, picture-in-picture: timing and style
video/remake.md | 5102 | Remake plan · generation units, shoots, code builds, real material to collect, acting and emotion
video/shots/*.md | 481 | Per-shot detail, tokens per file on average · checking one shot: what is seen, the inference and its basis, prompts, frames
breakdown.json | 71327 | Full raw data · for programs; a model rarely needs it
shots/ | - | contact sheet, first and last frame of each shot · checking by eye
storyboard.jpg | - | storyboard of the whole video · the whole video at a glance
stems/ | - | voice, music and effects stems · listening, remaking the sound
sfx/ | - | a clip of each sound effect · finding matching effects
packaging/ | - | subtitle files, packaging timeline, sticker frames · remaking subtitles and packaging
audio.png | - | waveform and beat chart · seeing the rhythm
```

## How to read

- One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
- `story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
- Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).
- What is “seen” can be checked against the frames; what is “inferred” is the tools' and image readers' judgement, with the basis in each shot file. When they disagree, trust the frames.
