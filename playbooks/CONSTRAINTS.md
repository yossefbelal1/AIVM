# Constraints & Context Contract (`CONSTRAINTS.md`)

> **Rule for every agent:** Read this contract alongside [lessons.md](file:///d:/Dev%20WORK/المهندس%20اكسبريس/09_AI_Editor/lessons.md) before writing scripts, captions, visuals, or renders. **Never lower a threshold or silence a check to pass.**

---

## 1. Context Hierarchy & Trust Levels (`context-engineering`)
Load only what the active step needs:

| Tier | Files | Trust Level | Who Loads It |
|---|---|---|---|
| **1. Rules & Memory** | `CONSTRAINTS.md`, `09_AI_Editor/lessons.md`, `00_Brand/brand_guidelines.md`, `00_Brand/Creative_Bible.md` | **Trusted** (Canonical) | Always before any creative step |
| **2. Canonical Business Facts** | `00_Brand/store_info.json`, `00_Brand/brand_config.json` | **Trusted** (Verify pending items marked `TBD`/`unconfirmed`) | Agent 2, Agent 3, QA |
| **3. Per-Task Assets & Research** | `09_AI_Editor/_research/today-topics.md`, `01_Assets/Media_Catalog/00_Index/MEDIA_INDEX.json`, `01_Content_Planning/scripts/` | **Trusted locally** (Trends/external posts = contextual only) | Agent 1, Agent 2, Agent 3 |
| **4. Unverified / External** | `WhisperX` raw Arabic transcripts (`speech_ar.json`), third-party scraped metrics | **Verify before acting on** | Agent 4 (human/script match) |

---

## 2. The Floor (Always Enforced — Blocking `Exit Code 1`)
1. **No Empty Cliché Hype (Apple Indirect Precision):** Avoid cheap boast phrases (`أحسن محل قطع غيار في مصر`, `أجمد مكان`, `أرخص سعر في السوق`). Show engineering precision, verified OEM/genuine parts, calm suspension diagnostics, and engine protection instead.
2. **Zero Boxes Around Captions / Labels (`FB-006`):** Never use rectangular boxes, pill backgrounds, or `.ass` `BorderStyle=3`. Always use box-free `Chromium RTL PNG` overlays (`ass_captions.py`) or direct depth-behind-subject typography (`Text Behind` with crisp `1px` edge, zero halo `FB-001`). For multi-spec layouts (viscosity, part number, car model), use `1–2px #FFFFFF @ 25%` hairlines or **2026 Liquid Glass** cards (`ec.blur.gaussian` + thin translucent white border) only when layout-justified.
3. **BiDi & Font Discipline (`FB-002`):** Always render mixed Arabic+English/numbers (`زيت 5W-30 التخليقي`) via `Chromium RTL PNG` (`dir="rtl"` + `dir="ltr"` spans for codes/viscosity). Never split Arabic characters. Pair `Lalezar` (behind-subject headlines) with `IBM Plex Sans Arabic` / `Alexandria Bold`.
4. **No Pure Black `#000000` & Approved Brand Palette Only:** Never use pure `#000000` (causes H.264 banding). Use approved **المهندس إكسبريس** palette extracted from the storefront sign (`#121417` Obsidian / `#2B2E33` Anthracite Gunmetal / `#E83E1E` Express Orange-Red / `#F59E0B` Motor Oil Amber / `#FFFFFF` White).
5. **Zero Secrets & Zero Invented Prices/Specs:** Never include API tokens, unconfirmed EGP prices, or unverified OEM part numbers/viscosity specs not confirmed in `00_Brand/store_info.json`.
6. **Zero Unlicensed / Unlogged Audio (`FB-003`):** Every rendered mix with music/SFX must exclude `unverified_quarantine` (`openverse_beats/`, `materialfoundry-sfx/`) and write per-video `*_audio_sources.json` + `*_credits.txt`.
7. **Default Real BEAT Music & `PRIMITIVE_AUDIO_BAN` (`v6.0`):** `--music-mode free` (backed by `UNIFIED_AUDIO_CATALOG.json` & `BEAT_PUNCH_GATE`) is the default. Primitive/robotic/dated audio loops (`Drums Funk Groove`, `Arcade Ambience`, `Electronic Loop 1`, `Some Game Music`, `Weird Minimal Techno`) are strictly banned (`Exit Code 1`).
8. **100% Transition-to-SFX Lock & Zero-Repeat Diversity (`v6.0`):** Every non-Hard-Cut transition requires a matched `paired_sfx` (`offset <= 20ms`, HPF `80Hz` on whooshes, zero consecutive duplicate `.wav`) verified by `director_critic.py`, and every new production rotates across `09_AI_Editor/feedback/PRODUCTION_HISTORY.json` (`Song Cooldown = 10`, `Hook/Clip Cooldown = 5`, `5 Pacing Archetypes`).

---

## 3. Enforced With Numbers (`check_constraints.py`)

| Dimension | Rule | Checked By | Blocking |
|---|---|---|---|
| **Copy / Brand Hygiene** | 0 forbidden phrases, 0 banned hex colors, 0 box styles, 0 secrets | `python 08_Templates/check_constraints.py check-text <file>` | Yes (`exit 1`) |
| **Brand Consistency** | `00_Brand/*.md` + `09_AI_Editor/lessons.md` clean of contradictory tokens | `python 08_Templates/check_constraints.py audit-brand` | Yes (`exit 1`) |
| **Storyboard Line Hygiene** | `lines.json` has valid existing clip paths + clean Arabic text | `reel_line_builder.py` (pre-render auto-gate) | Yes (`exit 1`) |
| **Video Specs (`9:16` / `4:5` / `16:9`)** | `1080x1920` (or `1080x1350` / `1920x1080`), `fps=30`, `yuv420p` | `python 08_Templates/check_constraints.py check-media <mp4>` | Yes (`exit 1`) |
| **Loudness (`EBU R128`)** | Integrated loudness `-16.5 <= I <= -13.5 LUFS` (target `-14..-16`) | `python 08_Templates/check_constraints.py check-media <mp4>` | Yes (`exit 1`) |
| **True Peak (`dBTP`)** | `True Peak <= -1.4 dBTP` (target `<= -1.5 dBTP`) | `python 08_Templates/check_constraints.py check-media <mp4>` | Yes (`exit 1`) |
