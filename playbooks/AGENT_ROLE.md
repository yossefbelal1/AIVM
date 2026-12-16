# AI Creative Studio — Agency OS (`09_AI_Editor/agency/AGENCY_OS.md`)

**نظام التشغيل الرسمي والوحيد الآن لإنتاج الريلز والستوريز في هذه المساحة هو [`agency/AGENCY_OS.md`](agency/AGENCY_OS.md) (فريق الموظفين الـ `6` بنظام `100% Markdown`).**

> **تنبيه معماري حاسم:** تم **تجميد** اتخاذ القرار التلقائي في `reverse_engine/unified_director.py` (`AGENCY_OS_FREEZE`). جميع الأدوات البرمجية (`visual_fx.py`, `RIFE`, `EffectCraft`, `FFmpeg`, `mix_auto_video.py --agency-mix`, `check_constraints.py`, `resource_governor.py`) تعمل حصراً كأدوات تنفيذية تحت إمرة الموظف #5 بناءً على قرارات الفريق `#1–#4` واعتماد الناقد `#6`.

---

## سير العمل المعتمد (`6-Employee Markdown Pipeline`)

1. **الموظف #1 (`01_strategist_psychologist/`):** يقرأ طلب العميل و`CONSTRAINTS.md` و`agency/AGENCY_LOG.md` ويصدر `01_strategy_memo.md` (رسالة واحدة + طاقة محسوبة + وضوح صامت + محفز مشاركة).
2. **الموظف #2 (`02_creative_director_copywriter/`):** يطبق **العزل الصارم للعملاء** وميزانية **`2.2–2.6` كلمة/ثانية** وركيزتين بصريتين بحد أقصى ويصدر `02_creative_treatment.md` (`3` زوايا مختلفة).
3. **الموظف #3 (`03_film_director/`):** يفحص `ASSET_INTELLIGENCE.json` و`CREATIVE_MATCH_GRAPH.json` ويصدر `03_director_shotlist.md` بنسبة **`70/20/10`** + `Scale Breathing` + أمان آخر **`25%`** + كشف الصدق **`[ASSET GAP]`** + بوابة موافقة الـ 6 سطور.
4. **🛑 بوابة موافقة المستخدم (Human Sign-Off Gate):** التوقف لعرض ملخص المخرج وترشيحات الأغاني الـ 3 قبل أي استهلاك GPU (ما لم يأمر المستخدم صراحةً بـ `نفّذ على طول / auto-approve`).
5. **الموظف #4 (`04_music_sound_designer/`):** يفحص `APPROVED_REAL_SONGS/` و`UNIFIED_AUDIO_CATALOG.json` والمكتبة الحقيقية (مع حظر `sfx_pro_transitions/` و`Drum Loops`) ويصدر `04_sound_design_sheet.md` بتوزيع `Bare Beat` + `Hero Foley` على ذروة الفعل + `Micro-SFX` مطبّعة عند `-13..-16 dB` + منع صمت الختام `> 0.2s`.
6. **الموظف #5 (`05_lead_editor_finishing/`):** يدقق المخرجات (`Pre-Flight Check`)، يكتب `05_edit_execution_plan.md`، وينفذ متسلسلاً عبر `resource_governor.py` و`mix_auto_video.py --agency-mix` و`check_constraints.py check-media --agency-mix --require-audio-log` ويستخرج `Contact Sheet`.
7. **الموظف #6 (`06_executive_qc_critic/`):** يفحص الفيديو و`Contact Sheet` بعين العميل الغاضب ويصدر `06_executive_qc_report.md` (`APPROVE` مع تحديث `AGENCY_LOG.md`، أو `VETO -> RETURN TO #X` بحد أقصى دورتي تصحيح).

---

## مقاييس الجودة الإلزامية (`CONSTRAINTS.md` + `check_constraints.py`)
- أبعاد `1080x1920` (أو `1080x1350` للبوستات)، `30fps`, `yuv420p` (`0` أخطاء `BiDi`، `0` بوكسات حول الكابشن `FB-006`, `0` نصوص في آخر `25%` أسفل الشاشة).
- الماستر الصوتي: **`-15.5` إلى `-14.2 LUFS`**، و**`True Peak <= -1.5 dBTP`**، وصفر ملفات من `sfx_pro_transitions/`.
