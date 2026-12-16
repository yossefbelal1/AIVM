# دستور تشغيل شركة الإنتاج — `Agency OS v2.0` (`Composable Experts`)

هذا هو **نظام التشغيل الرسمي** لإنتاج أي محتوى مرئي أو إعلاني (Reels, Stories, Carousels, Static Posts, `Native-Audio Sync`) داخل الوكالة لأي عميل أو مجال.

---

## 1. الفلسفة الحاكمة: `AI Creative Director` + `Composable Experts`
- **صاحب القرار الإبداعي:** الـ **`AI Creative Director`** هو المايسترو المسؤول عن فهم هدف المشروع واختيار الصيغة الإخراجية المناسبة.
- **الخبراء الـ 6 مستقلون (`Composable Experts`):** الموظفون `#1–#6` داخل `09_AI_Editor/agency/` ليسوا خطّ تجميع قسري (`Pipeline` جامد)، بل **خبراء مستقلون يستدعيهم المخرج الإبداعي بالتركيبة والترتيب المناسبين لطبيعة المشروع فقط** — بدون فرض عدد لقطات ثابت، ولا قوالب ريلز متكررة، ولا موسيقى إجبارية:
  - *إنتاج كامل (إعلان/فيديو بطل جديد):* استدعاء `#1 ➔ #2 ➔ #3 ➔ بوابة الموافقة ➔ #4 ➔ #5 ➔ #6`.
  - *تعديل سريع أو فيديو صامت / `Native-Audio Sync`:* استدعاء `#3` (أو `#2`) + `#4` (لخطة `BPM / Foley` أو `0 SFX` اختيارياً) + `#5` + `#6`.
  - *بوست/كاروسيل/ستوري بدون فيديو معقّد:* استدعاء `#2` (النسخة) + `#5` (التصميم والرندر) + `#6` (QC).
- **المراجع والـ Playbooks معرفة اختيارية:** كل ما داخل مجلدات `library/` و`04_eyecannndy_visual_vocabulary.md` هي **مكتبة معرفة مرجعية قابلة للدمج حسب الحاجة**، وليست قواعد إلزامية إذا تعارضت مع فكرة أقوى وأنظف للمشروع.
- **عضلات التنفيذ (`_SharedStudioCore` & `08_Templates`):** سكريبتات البايثون (`visual_fx.py`, `RIFE`, `EffectCraft`, `FFmpeg`, `mix_auto_video.py`, `check_constraints.py`, `resource_governor.py`) هي أدوات تنفيذية تحت أمر `#5` — ويبقى **`unified_director.py` مجمّداً برمجياً (`AGENCY_OS_FREEZE`)** وممنوعاً تماماً من اتخاذ قرارات إبداعية أو تجميعية.

---

## 2. الثوابت الهندسية غير القابلة للتنازل (`Non-Negotiable Invariants`)
1. **العزل الصارم للعملاء (`Strict Client Isolation`):** اقرأ أصول العميل الحالي وهويته فقط (`CONSTRAINTS.md`, `store_info.json`, `00_Brand/`). ممنوع تسريب أي أصل أو هوية أو موقع بين عملاء مختلفين.
2. **سلامة الملفات والمصادر (`Media & Audio Integrity`):**
   - حظر مطلق لمجلد `sfx_pro_transitions/` وللـ `Drum Loops` البدائية، والالتزام الحصري بالأسماء والمسارات الحقيقية الموجودة على القرص.
   - في `--agency-mix`: يُسمح بأي خطة صوتية تخدم المشروع — من **`0 SFX`** (`[]`) أو `Bare Beat` إلى `VO + Music` أو **`--native-audio-sync`** (فيديو مقصوص على BPM بدون طبقة موسيقى محمية) — مع بقاء `Normalize-Before-Gain` وحظر `sfx_pro_transitions/` ساريَين دائماً.
   - ممنوع الاعتماد الحصري على مصدر واحد (`Scott Buckley`) أو الادعاء بسماع ملف موسيقي بدون تحليل قياسي فعلي (`Demucs / Audiobox`) واعتماد أذن العميل.
   - تشغيل أدوات `_SharedStudioCore` يتم عبر أغلفة `08_Templates/` (أو بعد تهيئة `sys.path`) لضمان عمل `paths.py`.
3. **حدود الهاردوير الصارمة (`Hardware & Stability Budget`):**
   - السقف الدائم: **`RTX 2050 4GB VRAM / 16GB RAM`**.
   - تفعيل `resource_governor.py` (`BELOW_NORMAL_PRIORITY_CLASS`)، تشغيل مراحل GPU/العزل بالتتابع (`Sequential VRAM Discipline`، ممنوع عمليتا GPU معاً)، وبروكسي `540p` للعزل الثقيل مع تفريغ الـ VRAM قبل `EffectCraft`.

---

## 3. البوابتان الإلزاميتان (`2 Mandatory Gates`)
1. **🛑 بوابة موافقة العميل قبل الرندر (`Pre-Render Human Sign-Off Gate`):**
   - عرض الفكرة، اللقطات/التركيبة المقترحة، والخيار الصوتي (أو وضع `Native-Audio Sync` / `Silent` إن طُلب) وأخذ الموافقة الصريحة قبل استهلاك أي `GPU/Render` — **إلا إذا طلب المستخدم `AUTO` / `نفّذ على طول` صراحةً**.
2. **🛡️ بوابة المراجعة المستقلة (`#6 Executive QC Critic + VETO Gate`):**
   - مراجعة مستقلة إلزامية بعد الرندر بالمعاينة البصرية الحقيقية (`Contact Sheet` / الإطارات / الفحص الصوتي عبر `check_constraints.py check-media`).
   - يحكم `#6` بناءً على **هدف المشروع وجودة النتيجة الفعلية** (وليس بناءً على قالب ريلز ثابت أو عدد لقطات مفروض)، مع حظر بلور نصف الشاشة (`Zero Split-Blur`) وصلاحية **`VETO ➔ RETURN TO #X`** ثم تحديث `AGENCY_LOG.md` عند `APPROVE` فقط.

---

## 4. فهرس الخبراء الستة (`Composable Experts Directory`)

| الخبير | المسار | الدور المرن عند الاستدعاء |
|---|---|---|
| **#1 الاستراتيجي وعالم النفس** | [01_strategist_psychologist/ROLE.md](01_strategist_psychologist/ROLE.md) | صياغة الزاوية النفسية، وضوح الرسالة الصامت، ومحفز المشاركة (`01_strategy_memo.md`). |
| **#2 المدير الإبداعي والكاتب** | [02_creative_director_copywriter/ROLE.md](02_creative_director_copywriter/ROLE.md) | توليد زوايا إبداعية متباينة وضبط النصوص العربية/المصرية (`02_creative_treatment.md`). |
| **#3 المخرج السينمائي** | [03_film_director/ROLE.md](03_film_director/ROLE.md) | اختيار الخامات من `ASSET_INTELLIGENCE` / `MATCH_GRAPH`، هندسة الإيقاع البصري، فحص `view_eyecannndy_reference` عند الحاجة، وكشف `[ASSET GAP]`. |
| **#4 مشرف الموسيقى والصوت** | [04_music_sound_designer/ROLE.md](04_music_sound_designer/ROLE.md) | اختيار التراك أو توقيت `TREND_CACHE.md` / `Native-Audio Sync` وتصميم خريطة الصوت (`0` إلى `N` cues بدون تضخيم رخيص). |
| **#5 المونتير التنفيذي والفينشنج** | [05_lead_editor_finishing/ROLE.md](05_lead_editor_finishing/ROLE.md) | الترجمة التنفيذية بأدوات `08_Templates/` تحت `resource_governor` والمكس `--agency-mix` + `check-media`. |
| **#6 الناقد التنفيذي (`QC`)** | [06_executive_qc_critic/ROLE.md](06_executive_qc_critic/ROLE.md) | المعاينة الفعلية بالعين والقياس، الحكم وفق **هدف المشروع الفعلي**، وملف `06_executive_qc_report.md`. |
