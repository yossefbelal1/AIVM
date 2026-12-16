---
name: auto-reel-system
description: Official Agency OS v1.0 multi-brand Reel & Story production system (6 Markdown-brain employees #1-#6 + Human Sign-Off Gate + _SharedStudioCore v5.0 Featherweight execution + --agency-mix cinema sound).
---

# Auto Reel System — `Agency OS v1.0`

استخدم هذا الدليل عند كل طلب إنتاج فيديو أو ريلز أو ستوري جديد لأي عميل (سيارات، كافيهات، بلايستيشن، عروض، أو شرح 3D).
الدستور التفصيلي الكامل موجود في: [`09_AI_Editor/agency/AGENCY_OS.md`](../../09_AI_Editor/agency/AGENCY_OS.md).

---

## القاعدة المعمارية الحاكمة
1. **الموظفون `#1–#6` هم أصحاب القرار (`100% Markdown` حُر — صفر قوالب JSON إبداعية).**
2. **`unified_director.py` مجمّد برمجياً (`AGENCY_OS_FREEZE`):** ممنوع الاعتماد عليه في اختيار اللقطات أو الأغاني أو الانتقالات؛ سكريبتات `08_Templates/` و`_SharedStudioCore` هي عضلات تنفيذية للموظف #5 فقط.
3. **العزل الصارم للعملاء (`Strict Client Isolation`):** اقرأ ملفات العميل الحالي فقط (`CONSTRAINTS.md`, `00_Brand/brand_config.json`, `store_info.json`).

---

## تسلسل التشغيل الإلزامي (`Stages 1 ➔ 6`)

1. **Stage 1 — الموظف #1 (`01_strategist_psychologist`):**
   - يراجع `CONSTRAINTS.md` و`09_AI_Editor/agency/AGENCY_LOG.md` ويصدر `01_strategy_memo.md`.
2. **Stage 2 — الموظف #2 (`02_creative_director_copywriter`):**
   - يولّد `3` زوايا مختلفة، يضبط ميزانية الكلام (`2.2–2.6` كلمة/ث)، يحصر الريل في ركيزتين بصريتين بحد أقصى، ويصدر `02_creative_treatment.md`.
3. **Stage 3 — الموظف #3 (`03_film_director`):**
   - يفحص `ASSET_INTELLIGENCE.json` و`CREATIVE_MATCH_GRAPH.json`، يطبّق `70/20/10` و`Scale Breathing` وأمان آخر `25%`، يرفع `[ASSET GAP]` بصدق عند نقص أي لقطة، ويصدر `03_director_shotlist.md` منتهيةً ببوابة الـ 6 سطور.
4. **🛑 Human Sign-Off Gate:**
   - اعرض بوابة الـ 6 سطور + ترشيحات الأغاني الـ 3 على المستخدم قبل أي رندر/GPU (إلا لو طلب المستخدم صراحةً `نفّذ على طول / auto-approve`).
5. **Stage 4 — الموظف #4 (`04_music_sound_designer`):**
   - يفحص `01_Assets/audio_library/APPROVED_REAL_SONGS/` ثم `UNIFIED_AUDIO_CATALOG.json` ومكتبة الـ `491` صوت حقيقية (مع حظر `sfx_pro_transitions/` والـ `Drum Loops`) ويصدر `04_sound_design_sheet.md` (توزيع `Bare Beat` + ذروات `Hero Foley` + تطبيع مرجعي + ختام `<= 0.2s` صمت).
6. **Stage 5 — الموظف #5 (`05_lead_editor_finishing`):**
   - ينفّذ `Pre-Flight Check`، يكتب `05_edit_execution_plan.md`، يشغّل `visual_fx.py` / `RIFE` / `EffectCraft` متسلسلاً تحت `resource_governor.py` (`BELOW_NORMAL`, `540p Proxy`, `< 4GB VRAM`)، يدمج الصوت عبر `mix_auto_video.py --agency-mix`, يفحص بـ `check_constraints.py check-media --agency-mix --require-audio-log`, ويخرج `Contact Sheet`.
7. **Stage 6 — الموظف #6 (`06_executive_qc_critic`):**
   - يفحص الـ `Contact Sheet` والمكس بالعين والأذن ويصدر `06_executive_qc_report.md`:
     - **`VETO ➔ [RETURN TO #X]`** لإعادة التعديل الموضعي فقط (بحد أقصى دورتان).
     - **`APPROVE`** ➔ تحديث `09_AI_Editor/agency/AGENCY_LOG.md` وتسليم العمل نهائياً.
