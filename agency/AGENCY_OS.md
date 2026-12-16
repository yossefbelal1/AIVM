# دستور تشغيل شركة الإنتاج — `Agency OS v1.0` (100% Markdown Human-Brain + Tools)

هذا هو **نظام التشغيل الرسمي والوحيد** لإنتاج أي فيديو أو ريلز أو ستوري داخل الوكالة لأي عميل أو مجال (عربيات، كافيهات، جيمنج، ستوريز عروض، أو شرح 3D).

---

## المبدأ المؤسسي الحاكم (`Brain vs Muscles`)
- **العقل الإبداعي (`100% Markdown` حُر):** التفكير الاستراتيجي، كتابة السيناريو، اختيار اللقطات وقصتها، تصميم الصوت، والنقد البصري هي مسؤولية حصرية لـ **فريق الموظفين الـ 6** داخل `09_AI_Editor/agency/`.
- **عضلات التنفيذ (`_SharedStudioCore` & `08_Templates`):** سكريبتات البايثون (`visual_fx.py`, `RIFE`, `EffectCraft`, `FFmpeg`, `mix_auto_video.py --agency-mix`, `check_constraints.py`) تنفّذ أوامر الفريق بدقة وتحت رقابة `resource_governor.py` — **وممنوع لأي سكريبت مثل `unified_director.py` أن يختار لقطات أو أغاني أو انتقالات من تلقاء نفسه** (`AGENCY_OS_FREEZE`).

---

## خط الإنتاج الإلزامي ذو الـ 6 مراحل

| المرحلة | الموظف المسؤول | المدخلات | المخرج الإلزامي (في `03_Production/projects/<PROJECT>/`) |
|---|---|---|---|
| **Stage 1** | **#1 الاستراتيجي وعالم النفس** ([ROLE.md](01_strategist_psychologist/ROLE.md)) | طلب العميل + `CONSTRAINTS.md` + `AGENCY_LOG.md` | `01_strategy_memo.md` (رسالة واحدة + طاقة محسوبة + وضوح صامت + محفز مشاركة) |
| **Stage 2** | **#2 المدير الإبداعي وكاتب السيناريو** ([ROLE.md](02_creative_director_copywriter/ROLE.md)) | `01_strategy_memo.md` + حقائق العميل الحالي فقط (`Strict Isolation`) | `02_creative_treatment.md` (`3` زوايا أولاً + ميزانية `2.2–2.6` كلمة/ث + ركيزتان كحد أقصى في `15–18s`) |
| **Stage 3** | **#3 المخرج السينمائي** ([ROLE.md](03_film_director/ROLE.md)) | `02_creative_treatment.md` + `ASSET_INTELLIGENCE.json` + `CREATIVE_MATCH_GRAPH.json` | `03_director_shotlist.md` (`70/20/10` + `Cut Motivation` + `[ASSET GAP]` إن وُجد نقص + بوابة الـ 6 سطور) |
| **🛑 GATE** | **بوابة موافقة العميل / المستخدم** | `03_director_shotlist.md` (الـ 6 سطور) + ترشيحات الأغاني الـ `3` من #4 | موافقة صريحة قبل استهلاك أي `GPU/Render` *(تُتجاوز فقط إذا طلب المستخدم صراحةً: «نفّذ على طول / auto-approve»)* |
| **Stage 4** | **#4 مشرف الموسيقى ومهندس الصوت** ([ROLE.md](04_music_sound_designer/ROLE.md)) | `03_director_shotlist.md` + `APPROVED_REAL_SONGS/` + مكتبة الـ `491` صوت الحقيقي | `04_sound_design_sheet.md` (أغنية حقيقية + `Bare Beat` + `Hero Foley` بالذروة + ختام `<= 0.2s` صمت + حظر `sfx_pro_transitions/`) |
| **Stage 5** | **#5 المونتير التنفيذي والفينشنج** ([ROLE.md](05_lead_editor_finishing/ROLE.md)) | `03_director_shotlist.md` + `04_sound_design_sheet.md` | `05_edit_execution_plan.md` + الرندر الآمن `v5.0` + المكس `--agency-mix` + `Contact Sheet` + `check-media` |
| **Stage 6** | **#6 الناقد التنفيذي (`QC`)** ([ROLE.md](06_executive_qc_critic/ROLE.md)) | كامل الملفات `01..05` + الفيديو النهائي + `Contact Sheet` + `_audio_sources.json` | `06_executive_qc_report.md` (`APPROVE` أو `VETO -> RETURN TO #X` بحد أقصى دورتي مراجعة، وتحديث `AGENCY_LOG.md` عند الاعتماد فقط) |
