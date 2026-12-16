---
videomd: 1
part: timeline
shots: 2
tokens: 244
---

# Timeline

One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
`story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).

```videomd-timeline
#01 0.0-0.1 | camera static | made~ static hold 56% · runner-up code / template render 36% | material~ to confirm; real or not, to confirm: pho… | remake static frame | flag low confidence
#02 0.1-5.8 | camera static (subject moves) | made~ AI-generated video 39% · runner-up 3D render 33% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
```
