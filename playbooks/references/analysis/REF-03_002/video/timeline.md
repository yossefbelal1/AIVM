---
videomd: 1
part: timeline
shots: 5
tokens: 383
---

# Timeline

One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
`story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).

```videomd-timeline
#01 0.0-3.1 | camera smooth move | made~ 3D render 50% · runner-up AI-generated video 28% | material~ rendered by the creator | remake AI generation / 3D render · G1 | flag low confidence
#02 3.1-6.1 | camera smooth move | made~ AI-generated video 55% · runner-up live action 22% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#03 6.1-8.3 | camera smooth move | made~ AI-generated video 40% · runner-up 3D render 34% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#04 8.3-12.1 | camera smooth move | made~ 3D render 57% · runner-up AI-generated video 18% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
#05 12.1-15.1 | camera smooth move | made~ 3D render 58% · runner-up AI-generated video 15% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
```
