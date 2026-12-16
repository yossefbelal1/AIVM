# AIVM — AI Video Marketing & Agency Studio

منظومة إنتاج فيديو وإعلانات متكاملة (`Reels + Posts + Stories`) مبنية على فصل صارم بين **عقل الوكالة البشري (`100% Markdown Agency OS`)** وبين **عضلات التنفيذ (`Python + EffectCraft + Visual FX + RIFE + FFmpeg`)**، ومصممة للعمل بكفاءة وأمان على أجهزة `4GB VRAM`.

![AIVM Studio Editorial Posts Preview](previews/posts_showcase.jpg)

---

## هيكل المستودع (`Repository Architecture`)

```text
AIVM/
├── README.md                          # نظرة عامة وخريطة المشروع
├── CHANGELOG.md                       # سجل التحديثات والترقيات الهندسية للمراجعة أولاً بأول
├── .gitignore                         # عزل الخامات الثقيلة والموديلات والملفات الحساسة
├── core/                              # المحرك المشترك متعدد العملاء (_SharedStudioCore)
│   ├── tools/                         # أدوات الصوت، البصريات، والتحقق الصارم من القيود
│   ├── reverse_engine/                # محرك التحليل، مطابقة الخامات، والالتزام بالعتاد v5.0
│   └── skills/
├── agency/                            # شركة الإنتاج الذكية (100% Markdown — صفر قوالب JSON جامدة)
│   ├── AGENCY_OS.md                   # الدستور التنفيذي الكامل لشركة الإنتاج (6 مراحل وبوابات حسم)
│   ├── AGENCY_LOG.md                  # ذاكرة التنوع لمنع تكرار الأفكار والأغاني والأصول
│   ├── 01_strategist_psychologist/    # الموظف #1: الاستراتيجي وعالم النفس الإعلاني
│   ├── 02_creative_director_copywriter/ # الموظف #2: المدير الإبداعي وكاتب السيناريو
│   ├── 03_film_director/              # الموظف #3: المخرج السينمائي وبوابة [ASSET GAP]
│   ├── 04_music_sound_designer/       # الموظف #4: مشرف الموسيقى ومهندس الصوت السينمائي
│   ├── 05_lead_editor_finishing/      # الموظف #5: المونتير التنفيذي ومهندس الفينشنج
│   └── 06_executive_qc_critic/        # الموظف #6: الناقد التنفيذي (فحص الجودة والفيتو المستهدف)
├── playbooks/                         # الدساتير والقواعد والـ Motion Presets المرجعية
├── templates/                         # سكريبتات التجميع والتصدير (Playwright / EffectCraft / RIFE)
├── skills/                            # المهارات المتخصصة (مثل rea-video)
├── clients/                           # إعدادات وخطط المشاريع الخفيفة للعملاء (Markdown فقط بدون خامات)
└── scripts/
    └── sync_from_workspace.py         # مزامنة آمنة من بيئة العمل وفحص الأسرار والكود قبل الرفع
```

---

## المكونات الرئيسية

1. **نظام شركة الإنتاج (`agency/`) — `Agency OS v1.0` (`6` أدوار متخصصة):**
   - فصل كامل بين التفكير الاستراتيجي/الإبداعي (`Markdown` حر) وبين أدوات التنفيذ.
   - بوابات نزاهة صارمة مثل `[ASSET GAP]`، `Human Sign-Off Gate` بعد المرحلة #3، `Client Isolation`، وبوابة الفيتو المستهدف في `#6 Executive QC Critic`.
2. **محرك الرؤية والمونتاج الخفيف (`core/tools/` & `core/reverse_engine/`):**
   - `resource_governor.py`: تشغيل منضبط (`BELOW_NORMAL_PRIORITY_CLASS`، سقف `3` خيوط، ومعالجة `540p Proxy`) لتفادي تجمد النظام والالتزام بميزانية `4GB VRAM`.
   - `visual_fx.py`: عزل الأجسام بالاسم (`YOLOE + BiRefNet-Tiny`), `Object-Anchored Match Cut >= 90% IoU`, `Flash Cutout`, و`RIFE 4x` Velocity.
   - `creative_match_graph.py` & `asset_intelligence.py`: فهرسة لقطات الفيديو والصور وقراءة قصصها الفيزيائية وزوايا النص الآمنة (`clean_text_zone`).
3. **هندسة الصوت السينمائي (`--agency-mix` في `mix_auto_video.py` و`check_constraints.py`):**
   - تنفيذ حرفي لمستويات مهندس الصوت (`Micro-SFX` عند `-18..-22 dB`, `Hero Foley` عند `-8..-12 dB`، قبول `Bare Beat Hard Cuts`، حظر برمجي للأصوات المصنّعة `sfx_pro_transitions/` والـ `Drum Loops`) مع التحقق من `-14..-16 LUFS` و`True Peak <= -1.4 dBTP`.
4. **بوابة الجودة (`check_constraints.py`):**
   - فحص آلي للنصوص (`check-text`)، تناسق الهوية (`audit-brand`)، ومواصفات الفيديو والصوت (`check-media`).

---

## كيفية مزامنة ومراجعة التحديثات محلياً

```bash
# 1. مزامنة التعديلات من بيئة العمل وفحص الكود والأسرار تلقائياً
python scripts/sync_from_workspace.py

# 2. مراجعة الفروقات قبل الرفع
git status
git diff --stat

# 3. رفع التحديث بعد المراجعة
git add .
git commit -m "chore: sync latest engine and agency updates"
git push origin main
```

> **ملاحظة:** لا يتضمن هذا المستودع ملفات الفيديو الخام أو الموديلات الثقيلة (`.onnx`, `.pt`, `.mp4`, `.wav`) أو أي مفاتيح API؛ كل الأسرار محجوبة عبر `.gitignore`.
