---
videomd: 1
part: timeline
shots: 13
tokens: 824
---

# Timeline

One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
`story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).

```videomd-timeline
#01 0.0-1.6 | camera smooth move | overlay graphic | made~ live action 66% · runner-up AI-generated video 21% | material~ the user's real material: live footage | remake reshoot · S1
#02 1.6-2.7 | camera smooth move | transition flash 0.2s | made~ live action 58% · runner-up AI-generated video 28% | material~ the user's real material (own footage or… | remake reshoot · S1 | flag low confidence
#03 2.7-4.0 | camera smooth move | transition wipe 0.2s | overlay graphic | made~ AI-generated video 37% · runner-up live action 32% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#04 4.0-5.1 | camera smooth move | transition wipe 0.2s | overlay graphic | made~ AI-generated video 52% · runner-up live action 33% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#05 5.1-6.0 | camera smooth move | transition blur 0.2s | overlay graphic | made~ AI-generated video 52% · runner-up live action 37% | material~ AI-generated | remake AI generation · G1 | flag low confidence,to confirm
#06 6.0-7.1 | camera smooth move | overlay graphic | made~ 3D render 39% · runner-up AI-generated video 37% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
#07 7.1-7.8 | camera smooth move | transition wipe 0.1s | overlay graphic | made~ AI-generated video 47% · runner-up live action 33% | material~ AI-generated | remake AI generation · G2 | flag low confidence,to confirm
#08 7.8-9.4 | camera smooth move | overlay graphic | made~ AI-generated video 54% · runner-up live action 21% | material~ AI-generated | remake AI generation · G2 | flag low confidence,to confirm
#09 9.4-10.7 | camera smooth move | transition whip pan 0.2s | made~ AI-generated video 60% · runner-up live action 25% | material~ AI-generated | remake AI generation · G3 | flag low confidence,to confirm
#10 10.7-11.7 | camera smooth move | transition wipe 0.2s | overlay graphic | made~ AI-generated video 34% · runner-up 3D render 29% | material~ AI-generated | remake AI generation · G3 | flag low confidence,to confirm
#11 11.7-12.1 | camera smooth move | overlay graphic | made~ AI-generated video 56% · runner-up 3D render 17% | material~ AI-generated | remake AI generation · G3 | flag low confidence,to confirm
#12 12.1-12.8 | camera smooth move | overlay graphic | made~ AI-generated video 49% · runner-up 3D render 19% | material~ AI-generated | remake AI generation · G3 | flag low confidence,to confirm
#13 12.8-15.0 | camera static | made~ code / template render 66% · runner-up 3D render 22% | material~ rendered by the creator | remake code render · Part 1
```
