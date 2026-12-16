# سجل التحديثات والترقيات (`CHANGELOG.md`)

مرجع زمني مرتب لمراجعة تطور منظومة **AIVM** خطوة بخطوة:

---

## `[2026-12-17 — v2.0]` — `Agency OS v2.0` (`Composable Experts`) + إصلاحات الصوت (`0 SFX` / `Native-Audio Sync` / `Zero Double-Ducking`) + أدوات البحث الذكي + إتمام `AGENCY_01_FIRST_REEL`
- **ترقية معمارية إلى `Composable Experts` ([`AGENCY_OS.md`](agency/AGENCY_OS.md), [`AGENT_ROLE.md`](playbooks/AGENT_ROLE.md), [`SKILL.md`](skills/auto-reel-system/SKILL.md)):**
  - `AI Creative Director` يقود القرار الإبداعي ويستدعي من الخبراء الـ `6` من يحتاجه المشروع وبالترتيب المناسب بدون Pipeline قسري أو قوالب مكررة.
  - الإبقاء الصارم على الثوابت الهندسية (عزل العملاء، `4GB VRAM / 16GB RAM`، تجميد `unified_director.py`، حظر `sfx_pro_transitions/` وبلور نصف الشاشة `Zero Split-Blur`) والبوابتين الإلزاميتين (موافقة العميل قبل الرندر + مراجعة الناقد `#6` المستقلة).
- **ترقية محرك الصوت وبوابة التحقق ([`core/tools/mix_auto_video.py`](core/tools/mix_auto_video.py), [`core/tools/check_constraints.py`](core/tools/check_constraints.py)):**
  - دعم **`0 SFX`** (`[]` أو بدون `--sfx-plan`) في `--agency-mix` بدون تحميل `Wyzowl sounds.json`.
  - إضافة وضع **`--native-audio-sync`** (فيديو متقطع على `BPM` + طبقة `VO/Foley` أو صامت + بطاقة المزامنة `*_POSTING_SYNC_CARD.txt` لصفر حقوق ملكية داخل التطبيق) ووضع **`--silent-video`** مع بوابة `--allow-silent` المقيدة بالسجل.
  - إصلاح جذري لمشكلة الدفن المزدوج (`Zero Double-Ducking`) للموسيقى تحت الفويس أوفر وإضافة معامل **`--music-bed-db`** وتوثيق القاعدة في [`04_agency_cinema_audio_mix.md`](agency/05_lead_editor_finishing/library/04_agency_cinema_audio_mix.md).
- **أدوات البحث البصري والموسيقي الخفيفة (`0 VRAM`):**
  - إضافة [`core/tools/view_eyecannndy_reference.py`](core/tools/view_eyecannndy_reference.py) لاستخراج فريمات متتابعة من مراجع `GIF/WebP/MP4` المتحركة عند الحاجة.
  - إضافة [`core/tools/update_trend_cache.py`](core/tools/update_trend_cache.py) لتوليد كاش ترندات أسبوعي (`TREND_CACHE.md` — صلاحية `7` أيام من `Kworb Egypt` + فصل تراكات `Native-Audio Sync` عن المكتبة المرخصة بدون احتكار فنان واحد).
- **إصلاحات المحرك وإتمام المشاريع (`visual_fx.py`, `AGENCY_01_FIRST_REEL`, `build_10_agency_posts.py`):**
  - إصلاح `visual_fx.py` (`--help` وكتابة مسارات UTF-8 العربية في `cutout_subject`).
  - إتمام وإضافة تقارير [`AGENCY_01_FIRST_REEL`](clients/almohandes_express/projects/AGENCY_01_FIRST_REEL/06_executive_qc_report.md) (`#4`، `#5`، `#6 QC APPROVE`، وسجل العقبات `FRICTION_LOG.md`) مع تحويل الخاتمة إلى `Full-Frame Rack Focus`.
  - ترقية `Post_04_WinterSuspension_Spotlight.png` (الكيا سيلتوس `ج ي ل | ٨٢٦٥` داخل صالة المهندس إكسبريس الحقيقية + عبوة `9963 SILICONE SPRAY` + صياغة عربية مصحّحة).

---

## `[2026-12-16 — v1.0]` — اكتمال `Agency OS v1.0` (#6 الناقد + إصلاح `--agency-mix` + خطة المشروع الأول `AGENCY_01_FIRST_REEL`)
- **اكتمال شركة الإنتاج (`agency/`):**
  - إضافة الموظف #6 ([`06_executive_qc_critic/`](agency/06_executive_qc_critic/ROLE.md)) والدستور التنفيذي الموحد ([`AGENCY_OS.md`](agency/AGENCY_OS.md)) بـ `6` مراحل متكاملة وبوابة الفيتو المستهدف (`Targeted Veto Routing`).
  - تجميد القرار العشوائي في `unified_director.py` لصالح العقل الإخراجي البشري (`Agency OS`).
- **إصلاح `Double Attenuation` في `--agency-mix`:**
  - تحديث [`core/tools/mix_auto_video.py`](core/tools/mix_auto_video.py) لعمل `Peak Normalize` مرجعي (`-1.0 dBFS`) للـ `SFX` الحقيقية قبل خفض المستوى مقارنة بالموسيقى (`Hero Foley -7.5..-10 dB` و`Micro-SFX -10.5..-14 dB`)، ومنع الصمت الميت أطول من `0.2s` في الختام.
- **إطلاق خطة المشروع الحقيقي الأول (`AGENCY_01_FIRST_REEL`) للمراجعة:**
  - إضافة ملفات `#1` و`#2` و`#3` وترشيحات الموسيقى الـ `3` من `#4` في [`clients/almohandes_express/projects/AGENCY_01_FIRST_REEL/`](clients/almohandes_express/projects/AGENCY_01_FIRST_REEL/03_director_shotlist.md) متوقفة عند بوابة موافقة العميل قبل الرندر.

---

## `[2026-12-16]` — Agency OS (المراحل #1–#5) + حزمة البوستات الاستوديو + دمج `--agency-mix`
- **تأسيس شركة الإنتاج الذكية (`agency/`):**
  - بناء الموظف #1 ([`01_strategist_psychologist/`](agency/01_strategist_psychologist/ROLE.md)) — مع قاعدة `Controlled High-Energy`، وضوح الصامت `Sound-Off Clarity`، ومحفزات المشاركة.
  - بناء وتحديث الموظف #2 ([`02_creative_director_copywriter/`](agency/02_creative_director_copywriter/ROLE.md)) — العزل الصارم للعملاء `Strict Client Isolation`، ميزانية النطق `2.2–2.6` كلمة/ثانية، ومنع التكديس (`Max 2 Pillars`).
  - بناء وتحديث الموظف #3 ([`03_film_director/`](agency/03_film_director/ROLE.md)) — قاعدة `70/20/10`، دافع القطع `Cut Motivation`، بروتوكول الأمانة `[ASSET GAP]`، منع الافتتاحية الغامضة، `Scale Breathing`، أمان آخر `25%`، وقاموس `Eyecannndy`.
  - بناء وتحديث الموظف #4 ([`04_music_sound_designer/`](agency/04_music_sound_designer/ROLE.md)) — حظر `sfx_pro_transitions/` والـ `Drum Loops`، هرمية الهمس السينمائي (`-18..-22 dB` و`Bare Beat`), توقيت `Hero Foley` بعد `Speed Ramp`، وختام الـ `Breakdown` النظيف.
  - بناء الموظف #5 ([`05_lead_editor_finishing/`](agency/05_lead_editor_finishing/ROLE.md)) — ترجمة الخطط الحرة إلى `EffectCraft / visual_fx / RIFE / FFmpeg` تحت حارس الموارد.
- **تحرير الصوت السينمائي في القلب المشترك:**
  - إضافة وضع `--agency-mix` و`--music-start` و`--audio-only-dur` في [`core/tools/mix_auto_video.py`](core/tools/mix_auto_video.py) و[`core/tools/check_constraints.py`](core/tools/check_constraints.py) مع حظر برمجي صارم لـ `sfx_pro_transitions/`.
- **توليد 10 بوستات تحريرية بترقية استوديو:**
  - إضافة [`templates/build_10_agency_posts.py`](templates/build_10_agency_posts.py) لإنتاج `5` بوستات `Coming Soon` بالعروض المؤكدة + `5` بوستات تقنية وهندسية بالاعتماد على صور استوديو مُحسّنة.

---

## `[v5.0 – v7.0]` — المعمارية الخفيفة (`Featherweight Studio`) والقلب المشترك (`_SharedStudioCore`)
- **عزل وحماية الهاردوير (`v5.0`):** بناء [`core/reverse_engine/resource_governor.py`](core/reverse_engine/resource_governor.py) لمنع تجمد النظام (`BELOW_NORMAL_PRIORITY_CLASS` + سقف `3` خيوط + `540p Proxy` + `Ephemeral Subprocess`).
- **توحيد القلب المشترك:** فصل الأدوات الأساسية ومحرك الهندسة العكسية في `_SharedStudioCore` وربطه بالمشروعات عبر Junctions لضمان تحديث موحّد عبر كل العملاء.
- **مكتبة البحث والتوافق الصوتي (`v6.0 – v7.0`):** بناء `audio_crate_digger.py` و`music_conductor.py` وبوابات التحقق الرقمي (`LUFS`, `True Peak`, حظر الحلقات البدائية).

---

## `[v3.5 – v4.6]` — الرؤية المفتوحة (`YOLOE + BiRefNet-Tiny`) ورسم الـ Match Graph
- بناء `asset_intelligence.py` لفهرسة `100%` من الأصول مع `story_card`, `event_beats`, و`clean_text_zone`.
- بناء `creative_match_graph.py` للربط الهندسي والدلالي عبر `5` محاور (`CROSS_OBJECT_SHAPE_MATCH`, `ACTION_PHYSICS`, `SILHOUETTE_DINOV2`, `LIGHT_AND_TIME_BRIDGE`, `OBJECT_ANCHORED`).
- إضافة `object-anchored-match-cut` (`>= 90% IoU Gate`), `flash-cutout`, و`RIFE 4x velocity` داخل [`core/tools/visual_fx.py`](core/tools/visual_fx.py).

---

## `[v1.0 – v3.0]` — التأسيس والهندسة العكسية للمراجع وبوابات القيود
- إقرار `CONSTRAINTS.md` و`check_constraints.py` وبنية `Chromium RTL PNG` لمعالجة النصوص العربية و`BiDi`.
- بناء منظومة تحليل الفيديوهات المرجعية (`reverse_engine/` + `ec_template_factory.py` + بوابات التطابق `parity_verifier.py`).
