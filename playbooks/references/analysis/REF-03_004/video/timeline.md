---
videomd: 1
part: timeline
shots: 11
tokens: 687
---

# Timeline

One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
`story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).

```videomd-timeline
#01 0.0-3.5 | camera smooth move | made~ code / template render 92% · runner-up 3D render 3% | material~ rendered by the creator | remake code render · Part 1
#02 3.5-6.4 | camera smooth move | transition wipe 0.5s | made~ AI-generated video 47% · runner-up 3D render 23% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#03 6.4-6.8 | camera smooth move | made~ AI-generated video 39% · runner-up live action 25% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#04 6.8-11.3 | camera smooth move | transition glitch 0.4s | made~ 3D render 70% · runner-up code / template render 22% | material~ rendered by the creator | remake AI generation / 3D render · G1
#05 11.3-12.3 | camera smooth move | transition wipe 0.2s | made~ 3D render 70% · runner-up code / template render 20% | material~ rendered by the creator | remake AI generation / 3D render · G1
#06 12.3-24.3 | camera smooth move | transition wipe 0.1s | overlay graphic | made~ 3D render 70% · runner-up code / template render 22% | material~ rendered by the creator | remake AI generation / 3D render · G2
#07 24.3-30.0 | camera static (subject moves) | transition wipe 0.2s | overlay graphic | made~ 3D render 71% · runner-up code / template render 22% | material~ rendered by the creator | remake AI generation / 3D render · G3
#08 30.0-32.6 | camera smooth move | made~ 3D render 70% · runner-up code / template render 23% | material~ rendered by the creator | remake AI generation / 3D render · G3
#09 32.6-34.3 | camera static | transition jump cut | overlay graphic | made~ 3D render 46% · runner-up AI-generated video 38% | material~ rendered by the creator | remake AI generation / 3D render · G4 | flag low confidence
#10 34.3-41.5 | camera smooth move | transition jump cut | made~ 3D render 71% · runner-up code / template render 15% | material~ rendered by the creator | remake AI generation / 3D render · G4
#11 41.5-45.5 | camera static | made~ code / template render 93% · runner-up 3D render 3% | material~ rendered by the creator | remake code render · Part 2
```
