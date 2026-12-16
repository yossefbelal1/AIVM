# خريطة الأدوات والالتزام بمعمارية `v5.0` الخفيفة (`Tools Execution & Zero-Freeze`)

## 1. ترجمة توجيهات المخرج (#3) إلى أدوات الجهاز الفعلية
لا يبتكر المونتير #5 لقطات جديدة، ولا ينادي `unified_director.py` القديم ليأخذ قرارات مكانه؛ بل يحول `03_director_shotlist.md` مباشرةً إلى أوامر تنفيذية عبر أدواتنا المثبتة:

| التوجيه الإخراجي في شوتليست #3 | الأداة التنفيذية المعتمدة في `08_Templates/` | شروط الجودة الإلزامية |
|---|---|---|
| **`Text Behind Subject`** | `visual_fx.py video-depth` (أو عزل `BiRefNet / IS-Net` + تركيب خلفي) | عزل نظيف على `540p Proxy` + خط عربي نظيف في `clean_text_zone` دون اهتزاز الحواف |
| **`Object / Shape Match Cut (>= 90% IoU)`** | `visual_fx.py object-anchored-match-cut --min-iou 0.90 --debug-overlay` | **حظر الصامت التام لأي Ghosting!** يُرفع `debug-overlay` للفحص، وإن نزل عن `90% IoU` يُرفض ويُستبدل بقطع نظيف |
| **`Flash Cutout Transition`** | `visual_fx.py flash-cutout` | إضاءة خاطفة نظيفة (`2–3` فريمات) لعنصر محوري معزول بدون إحراق الكادر |
| **`Named Object Glow`** | `visual_fx.py named-object-glow --prompt "..."` | تحديد الجسم بالاسم عبر `YOLOE` + صقله بـ `BiRefNet-Tiny` دون تطاير الوهج في الخلفية |
| **`Speed Ramp (3.0x ➔ 0.35x)`** | `visual_fx.py velocity` (عبر `RIFE` `4x` للتنعيم الحريري) أو FFmpeg/RIFE متدرج | منع تقطيع الفريمات في مرحلة التباطؤ؛ حساب التوقيت الدقيق لذروة الفعل وتسليمه لـ #4 |
| **الحركة والنصوص والتركيب النهائي** | `EffectCraft 0.26.0` (عبر `.jsx` نظيف) + `FFmpeg` للألوان والتجميع | التزام `Ease-Out / Ease-In` (صفر `Linear`) + `Motion Blur` + دقة `1080x1920`, `yuv420p`, `30fps` |

---

## 2. ضوابط الأمان والأداء الصارمة (`v5.0 Featherweight Discipline`)
- **حارس الموارد (`reverse_engine/resource_governor.py`):** كل تشغيل لسكربت بايثون أو `FFmpeg` يبدأ بـ `resource_governor.govern_runtime()`:
  - أولوية المعالج: **`BELOW_NORMAL_PRIORITY_CLASS`** لمنع تجمد الواجهة أو نظام ويندوز.
  - سقف الخيوط (`Threads`): حد أقصى **`3` ثريدز** (`DEFAULT_THREAD_CAP = 3`) للـ ONNX / OpenCV / PyTorch.
- **تكتيك الـ `540p Proxy` (`PROXY_W = 540`):** كل عمليات الكشف والعزل (`YOLOE`, `BiRefNet`, `Optical Flow`) تعمل على نسخة `540x960` ثم تعيد إسقاط الأقنعة بسلاسة على الـ `1080p`.
- **قاعدة الـ `Ephemeral Subprocess` وتسلسل الذاكرة (`< 1.0 GB` / `4GB VRAM Budget`):**
  - **ممنوع تماماً** تشغيل عمليتي GPU / ONNX / RIFE / EffectCraft ثقيلتين في نفس اللحظة.
  - تفريغ الـ GPU وتبريد الخلفية (`gpu_cooldown`) بين مرحلة العزل ومرحلة الرندر بـ `EffectCraft` مع تنظيف الملفات المؤقتة فوراً.
