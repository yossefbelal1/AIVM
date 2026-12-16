---
name: auto-reel-system
description: Official Agency OS v2.0 Composable Experts production system (AI Creative Director + 6 modular Markdown experts + 2 mandatory gates + _SharedStudioCore Featherweight execution + --agency-mix & --native-audio-sync).
---

# Auto Reel System — `Agency OS v2.0` (`Composable Experts`)

استخدم هذا الدليل عند إنتاج أو تعديل أي محتوى مرئي (Reels, Stories, Posts, Carousels, `Native-Audio Sync`) لأي عميل.
الدستور التفصيلي الكامل في: [`09_AI_Editor/agency/AGENCY_OS.md`](../../09_AI_Editor/agency/AGENCY_OS.md).

---

## 1. المبدأ الحاكم: `Composable Experts`
1. **الـ `AI Creative Director` يقود القرار الإبداعي** ويستدعي من الخبراء الستة (`#1–#6` داخل `09_AI_Editor/agency/`) من يحتاجهم المشروع بالترتيب الأنسب — **بلا Pipeline قسري، وبلا فرض نمط واحد أو عدد لقطات أو موسيقى إجبارية**.
2. **الـ Playbooks والمراجع اختيارية وقابلة للدمج:** كل ملفات `library/` تُستشار عند الحاجة دون تقييد الحل الإبداعي.
3. **`unified_director.py` مجمّد برمجياً (`AGENCY_OS_FREEZE`):** سكريبتات `08_Templates/` و`_SharedStudioCore` عضلات تنفيذية بيد `#5` فقط.
4. **أدوات البحث المرئية والموسيقية الخفيفة (عند الحاجة فقط):**
   - **الحركة البصرية (`Eyecannndy`):** استخدم `08_Templates/view_eyecannndy_reference.py` لاستخراج فريمات متسلسلة من ملفات `GIF/WebP/MP4` لمعاينة الحركة فعلياً قبل إخراجها (اختياري، وليس إجبارياً لكل ستوري).
   - **الترند الموسيقي (`TREND_CACHE.md`):** اقرأ ملف الكاش الأسبوعي بدلاً من السكرابينج الحي قبل كل فيديو، مع فصل واضح بين تراكات `Native-Audio Sync` التجارية وبين المكتبة المجانية المرخّصة — وممنوع الاعتماد الحصري على `Scott Buckley` أو الادعاء بسماع ملف صوتي بدون تحليل قياسي (`Demucs/Audiobox`) وأذن العميل.

---

## 2. الثوابت الهندسية (`Hard Invariants`)
- **عزل العملاء:** اقرأ أصول وهوية العميل الحالي فقط (`CONSTRAINTS.md`, `00_Brand/`, `store_info.json`).
- **حدود الهاردوير (`4GB VRAM / 16GB RAM`):** `resource_governor.py` (`BELOW_NORMAL`), تشغيل GPU متسلسل، وبروكسي `540p` للعزل قبل `EffectCraft`.
- **مرونة الصوت وصرامة الفحص:**
  - `mix_auto_video.py --agency-mix` يدعم **`0 SFX`** (`[]` أو بدون خطة SFX)، و`Voice Only`، و`Music Only`، و`Music + Voice`، و`Music + Voice + SFX`، و**`--native-audio-sync`** (فيديو متقطع على BPM الأغنية الترند + طبقة `VO / Foley` فقط للتركيب داخل TikTok/IG)، و`Silent Video` المعلن صراحةً (`--allow-silent`).
  - يستمر الحظر المطلق على `sfx_pro_transitions/` والـ `Drum Loops` والبلور النصفي (`Zero Split-Blur`).

---

## 3. البوابتان الإلزاميتان (`Mandatory Gates`)
1. **🛑 بوابة ما قبل الرندر:** موافقة المستخدم على الخطة قبل استهلاك GPU (تُتجاوز فقط عند طلب **`AUTO`** صراحةً).
2. **🛡️ بوابة ما بعد الرندر (`#6 Executive QC Critic`):** فحص مستقل بالعين والقياسات يحكم على **هدف المشروع وجودة النتيجة الفعلية** (مش قالب ريلز ثابت) مع صلاحية `VETO ➔ RETURN TO #X` واعتماد `AGENCY_LOG.md` عند `APPROVE` فقط.
