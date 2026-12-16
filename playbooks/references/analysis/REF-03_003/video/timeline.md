---
videomd: 1
part: timeline
shots: 20
tokens: 1153
---

# Timeline

One shot per line: `#<n> start-end (s) | key value | …`. A key ending in `~` is the tools' inference; keys without it are visible on screen or measured directly.
`story` job in the story and the point · `seen` what is on screen · `act` acting (emotion, strength, face) · `camera` camera move · `overlay` overlays · `made~` how it was made (inferred) · `material~` where the material came from (inferred) · `remake` remake route · `flag` needs a second look
Full detail for a shot is in `video/shots/<n>.md` (e.g. `video/shots/07.md`).

```videomd-timeline
#01 0.0-0.8 | camera smooth move | made~ 3D render 62% · runner-up code / template render 24% | material~ rendered by the creator | remake AI generation / 3D render · G1
#02 0.8-1.6 | camera smooth move | made~ 3D render 40% · runner-up AI-generated video 38% | material~ rendered by the creator | remake AI generation / 3D render · G1 | flag low confidence
#03 1.6-2.2 | camera smooth move | made~ code / template render 42% · runner-up 3D render 36% | material~ rendered by the creator | remake code render · Part 1 | flag low confidence
#04 2.2-3.3 | camera smooth move | transition slide 0.2s | made~ 3D render 57% · runner-up code / template render 22% | material~ rendered by the creator | remake AI generation / 3D render · G1 | flag low confidence
#05 3.3-4.9 | camera smooth move | made~ 3D render 60% · runner-up code / template render 19% | material~ rendered by the creator | remake AI generation / 3D render · G1 | flag low confidence
#06 4.9-5.3 | camera smooth move | overlay graphic | made~ 3D render 57% · runner-up code / template render 21% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
#07 5.3-6.3 | camera smooth move | transition slide 0.2s | made~ 3D render 49% · runner-up AI-generated video 32% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
#08 6.3-7.3 | camera smooth move | transition slide 0.2s | made~ 3D render 57% · runner-up AI-generated video 24% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
#09 7.3-9.0 | camera smooth move | transition whip pan 0.3s | made~ 3D render 50% · runner-up AI-generated video 20% | material~ rendered by the creator | remake AI generation / 3D render · G2 | flag low confidence
#10 9.0-9.8 | camera whole-frame zoom / pan | transition zoom 0.2s | made~ still image + pan/zoom 74% · runner-up AI-generated video 15% | material~ rendered by the creator | remake local ffmpeg move
#11 9.8-11.3 | camera smooth move | transition slide 0.2s | made~ 3D render 61% · runner-up code / template render 18% | material~ rendered by the creator | remake AI generation / 3D render · G3
#12 11.3-13.2 | camera smooth move | made~ 3D render 71% · runner-up code / template render 23% | material~ rendered by the creator | remake AI generation / 3D render · G3
#13 13.2-15.3 | camera smooth move | transition fade through 0.4s | made~ code / template render 87% · runner-up screen recording / screenshot 4% | material~ rendered by the creator | remake code render · Part 2
#14 15.3-22.8 | camera smooth move | transition blur 1.2s | made~ still image + pan/zoom 61% · runner-up screen recording / screenshot 19% | material~ rendered by the creator | remake local ffmpeg move
#15 22.8-23.7 | camera smooth move | made~ 3D render 64% · runner-up code / template render 18% | material~ rendered by the creator | remake AI generation / 3D render · G3
#16 23.7-25.9 | camera smooth move | made~ 3D render 68% · runner-up code / template render 14% | material~ rendered by the creator | remake AI generation / 3D render · G3
#17 25.9-26.9 | camera whole-frame zoom / pan | transition blur 0.3s | made~ still image + pan/zoom 74% · runner-up AI-generated video 15% | material~ rendered by the creator | remake local ffmpeg move
#18 26.9-30.7 | camera smooth move | made~ 3D render 62% · runner-up code / template render 17% | material~ rendered by the creator | remake AI generation / 3D render · G4
#19 30.7-34.6 | camera smooth move | transition fade through 0.8s | overlay graphic | made~ 3D render 55% · runner-up code / template render 19% | material~ rendered by the creator | remake AI generation / 3D render · G4 | flag low confidence
#20 34.6-36.2 | camera smooth move | transition zoom | overlay graphic | made~ 3D render 60% · runner-up code / template render 20% | material~ rendered by the creator | remake AI generation / 3D render · G4
```
