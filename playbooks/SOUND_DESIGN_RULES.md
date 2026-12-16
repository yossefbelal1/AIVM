# Color & Sound Design Rules

## Color & Texture Rules
1. **Adjustment Layer Finish Pass:** Every composition must include a top `Adjustment Layer` spanning all footage shots (excluding dark Finale if separate) applying:
   - Controlled highlight roll-off (keeping daylight cafe interiors cohesive with dark gaming rooms).
   - Cool-deep shadow anchor pulling blacks toward `#11090B` (never crushing below `RGB 8, 5, 6`).
   - Selective burgundy richness (`#B43443` / `#501C20`) without neon red clipping.
2. **Mandatory Anti-Banding Grain (`2–4%`):** Add fine monochromatic noise/grain over dark gradients (`#11090B` -> `#501C20`) so `H.264` exports remain smooth.

## Sound Design Rules
1. **No Silent or Lifeless Exports (Mandatory 3-Layer Audio):** Every finished reel or promo MUST combine:
   - Dialogue / Voiceover (loudnormed `-15.5 LUFS`, `85 Hz` highpass) when present.
   - Licensed Music Bed (`CC0` or properly attributed `CC BY`, beat-aligned to the first major visual cut via `scipy.signal.find_peaks` / Beat-Locked Crossfade).
   - Synced Tactile Motion/Animation SFX (`wyzowl-sfx-kit`, `meta-open-sound`, verified `catalog_sfx/`), placed using each cue's `sync.at` offset on detected `scdet` cuts and reveal moments.
   - *Only explicit exception:* a clean `IG_NativeAudio_Ready` deliverable (`VO + Motion SFX` only) requested for attaching trending music manually inside the Instagram app.
2. **Strict Source & Licensing Compliance ([SOUND_SOURCE_GUIDE.md](../01_Assets/audio_library/SOUND_SOURCE_GUIDE.md)):**
   - Never rip copyrighted trending songs from Instagram, TikTok, YouTube, or Spotify into a locally rendered video. Use trending audio strictly as a reference for tempo (`BPM`), mood, and transition energy.
   - Fetch external music/SFX exclusively through [fetch_licensed_audio.py](../08_Templates/fetch_licensed_audio.py) (Openverse API verified `CC0`/`CC BY`, Meta Open Sound, Kenney official packs, verified Freesound pages). Reject all `NC` and `ND` licenses, exclude Mixkit music from ducked/edited masters without written permission, and never pull tracks listed in `unverified_quarantine` (`materialfoundry-sfx/`, `openverse_beats/`, unverified MP3s).
   - Record SHA-256, original asset page, license, and attribution in `01_Assets/audio_library/audio_sources.json` and per-video `*_audio_sources.json` + `*_credits.txt`.
3. **Zero Repetition Rule:** Check `feedback/audio_usage_history.json` / `feedback/preferences.md`. **Never** reuse the same music track or identical `whoosh/impact` pattern in consecutive reels.
4. **Restrained Tactile Palette (Apple & RP Lounge Standard):**
   - Prefer sub-bass warmth, crisp mechanical switches, subtle pops, soft air swells, and clean risers matched to video tempo. Avoid harsh braams or clipping hits.
5. **Mix Targets, Sidechain Ducking & Clean Tails:**
   - Process final mixes via [mix_auto_video.py](../08_Templates/mix_auto_video.py) (or equivalent FFmpeg two-pass graph):
   - Dynamic `sidechaincompress` + smooth gap swells across detected speech pauses (`ducking delta >= 8 dB` under active speech vs pauses) plus a `-2.5 to -3.0 dB` vocal pocket dip around `2100 Hz`.
   - Normalized target loudness: `-14 to -16 LUFS` integrated (`-15.0 LUFS` target), `True Peak <= -1.5 dBTP`.
   - Always finish with a smooth `>= 0.6s` `qsin` tail fade reaching `< -50 dBFS` before container EOF so exports never click or truncate abruptly.
