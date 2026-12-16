# AI Creative Studio — Agency OS v2.0 (`Composable Experts`)

**نظام التشغيل الرسمي والوحيد في هذه المساحة هو [`agency/AGENCY_OS.md`](agency/AGENCY_OS.md) بنظام `AI Creative Director` + `6 Composable Experts`.**

> **تنبيه معماري:** تم تجميد اتخاذ القرار التلقائي في `reverse_engine/unified_director.py` (`AGENCY_OS_FREEZE`). جميع سكريبتات `08_Templates/` و`_SharedStudioCore` أدوات تنفيذية تحت أمر `#5` ومراقبة `resource_governor.py`.

---

## الفلسفة التشغيلية
1. **`AI Creative Director` يقود القرار الإبداعي:** يختار الشكل المناسب للمشروع (Reel, Story, Carousel, Static Post, `Native-Audio Sync`, Video Without SFX) ويستدعي من الخبراء الـ `6` من يحتاجهم فقط بالترتيب الأنسب — **بدون فرض Pipeline جامد أو قوالب مكررة أو عدد لقطات/موسيقى إجبارية**.
2. **الـ Playbooks والمراجع معرفة اختيارية:** المكتبات في `agency/*/library/` أدوات تفكير مساعدة قابلة للدمج وليست قوالب مقيدة للإبداع.
3. **الثوابت الهندسية غير قابلة للتنازل:**
   - **العزل الصارم للعملاء:** ملفات العميل الحالي فقط (`CONSTRAINTS.md`, `store_info.json`, `00_Brand/`).
   - **سلامة الصوت والملفات:** حظر `sfx_pro_transitions/` والـ `Drum Loops`، دعم `--agency-mix` مع `0 SFX` وحتى `--native-audio-sync` و`Silent Video` المعلن صراحةً، مع منع الادعاء بسماع ملف موسيقي دون تحليل قياسي أو موافقة المستخدم.
   - **حدود الهاردوير (`4GB VRAM / 16GB RAM`):** `BELOW_NORMAL_PRIORITY_CLASS` وتشغيل GPU متسلسل.
4. **البوابتان الإلزاميتان:**
   - **🛑 قبل الرندر:** موافقة المستخدم الصريحة على الخطة قبل استهلاك GPU (ما لم يُطلب `AUTO` صراحةً).
   - **🛡️ بعد الرندر:** مراجعة مستقلة من `#6` (`Executive QC Critic` + صلاحية `VETO`) تحكم بناءً على **هدف المشروع الفعلي وجودة النتيجة** وليس على قالب ريلز ثابت.
