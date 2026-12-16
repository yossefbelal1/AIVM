# Motion Graphics & Local AI Tools Router (`RP Cafe & Gaming`)

> مكيّف من كتالوج [matt-j-penny/motion-graphics](https://github.com/matt-j-penny/motion-graphics) + تحليل الفيديوهين (`o0ZI-6_mWhM` و`zFlbP6Joh2k`) + فحص الهاردوير الفعلي للجهاز (`NVIDIA GeForce RTX 2050 · 4 GB VRAM`).

---

## 1. الأدوات المثبّتة والجاهزة محلياً (`$0` / مدمجة في المنظومة)

| الأداة / السكربت | الدور الأفضل | جاهزية الجهاز الحالي |
|---|---|---|
| **`HyperFrames` (`hyperframes` skill)** | **الافتراضي للموشن 2D:** تايتلز، Bento بدون بوكسات (خطوط دقيقة)، كروت سينمائية، تحويل مقاطع مرجعية إلى HTML/MP4 | متثبت كـ Skill جاهز |
| **`reel_line_builder.py` + `ass_captions.py`** | ريندر سطر بسطر، كابشن Chromium RTL (`FB-006`)، غلاف `0.0s`، عدسات `Noir Shadow` و`Punch-In` | جاهز ومُختبر |
| **`RobustVideoMatting` (`RVM` MobileNetV3 ONNX)** | **عزل الفيديو المتحرك (`14.28 MB`):** وضع نص `Lalezar` خلف البريستا أو سائق الـ Drift أثناء الحركة بدون Green Screen | جاهز عبر `onnxruntime 1.23.2` داخل `.venv_rea` |
| **`rembg` (`visual_fx.py cutout`)** | عزل الصور والفريمات الثابتة بدقة عالية لـ Depth Text | مثبّت (`rembg 2.0.69`) |
| **`WhisperX` + `smart_cut.py rough-cut`** | تفريغ بتوقيت الكلمة + إزالة الصمت والـ Bad Takes + الاحتفاظ بآخر محاولة سليمة | مثبّت (`whisperx` + `ffmpeg`) |
| **`broll_cutaway.py` + `storyboard_viewer.py`** | تركيب لقطات B-Roll فوق صوت مستمر + لوحة مراجعة بصرية RTL (`Accept / Revise / New Idea`) | مدمج في `08_Templates/` |
| **`EffectCraft` + `Remotion`** | تتبع الكاميرا ثلاثي الأبعاد (`cameras`, `dolly`), مشاريع `.ecproj`، ومؤثرات الـ Glitch/Blur الدقيقة | مثبّت |

---

## 2. أسلوب `Noir Wall-Shadow` المستوحى من `o0ZI-6_mWhM` (للمشاهد الافتتاحية)
- **المفهوم:** أبيض وأسود عالي التباين + تدرج ظل جانبي/قطري يحاكي ظل الحائط (`wall shadow`) في أول `1.5–2.5` ثانية (`"grade": "noir_shadow"` في `reel_line_builder.py`)، متبوعاً بدخول مفاجئ للّون العنابي الدافئ `#501C20` عند نقطة التحوّل (`Coffee Pour` / `Drift`).
- **متى نستخدمه؟** لقطات الهوك الافتتاحية (`Pattern Interrupt`) أو إعلانات الـ Hardware والـ Drift — وليس لكامل مدة ريل الكافيه الدافئ.

---

## 3. مراجع خارجية وتوصية الهاردوير الصادقة (`RTX 2050 4 GB VRAM`)
* **مناسبة وخفيفة على جهازك عند الحاجة:**
  * `lemo-opuscar` (`66` ستايل تايتلز) · `Three.js + Postprocessing` (مشاهد WebGL) · `pixelfx` (مؤثرات ريترو للألعاب) · `librosa` (كشف الإيقاع الموسيقي).
  * `matt-j-penny/yt-motion-graphic-cloner`: إضافة Chrome تحوّل أي مقطع يوتيوب إلى قالب `HyperFrames` قابل للتعديل (بدون تكاليف إضافية عبر وكيل التطوير).
* **تحذير مهم بخصوص الموديلات الثقيلة في فيديو `10 Github Repos`:**
  * `ACE-Step-1.5` (توليد موسيقى محلي) و`MMAudio` (توليد SFX من الفيديو) يحتاجان غالباً **`8–16+ GB VRAM`** للأداء السلس؛ على كرت `RTX 2050 (4 GB VRAM)` سيكونان ثقيلين أو بطيئين جداً على الـ CPU. الأفضل الاعتماد على مكتبتنا `01_Assets/audio_library` (`967` ملف) + `openverse-sfx` + `GEMINI_API_KEY` عند الرغبة في التوليد السحابي.
  * `openscreen`: مفيد فقط لتسجيل شاشات المنيو/الكمبيوتر. `gaze-correction-cam`: مفيد فقط لقراءة التليبرومبتر، ولا داعي له مع التصوير العفوي الطبيعي.
