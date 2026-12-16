#!/usr/bin/env python3
"""Render 5x Pro Editorial Posts (1080x1350, 4:5) for RP Cafe & Gaming.

Design principles (Top-50 Global/Arab benchmark + IG/FB Audit + FB-006):
- Real venue & product photography (zero AI neon clutter).
- Unified brand palette: #501C20 Burgundy, #11090B Charcoal, #F5EDE4 Warm Cream, #FFFFFF.
- Box-free Arabic RTL typography (Lalezar + IBM Plex Sans Arabic) with subtle hairlines & gradients.
- Canonical NAP & 24/7 hours from 00_Brand/store_info.json.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
RAW = ROOT / "02_Raw_Footage"
FONTS = ROOT / "00_Brand" / "fonts"
LOGO_WHITE = ROOT / "00_Brand" / "logo" / "logo_white_transparent.png"
OUT_DIR = ROOT / "04_Rendered" / "posts"


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


POSTS = [
    {
        "filename": "RP_Post_01_DriftSimulator.jpg",
        "photo": RAW / "photo_22_2026-12-02_00-26-13.jpg",
        "eyebrow": "SIMULATION EXPERIENCE · تجربة القيادة",
        "title": "دريفت بـ 3 شاشات حقيقية",
        "subtitle": "دريكسيون وبدالات وفتيس سباق حقيقي — اختبر سواقتك مع صحابك في أي وقت.",
        "stats": ["3 شاشات عرض", "دريكسيون احترافي", "شغالين 24 ساعة"],
        "footer": "RP Cafe & Gaming · دمياط الجديدة · احجز دورك في الـ DM",
        "layout": "bottom_hero",
    },
    {
        "filename": "RP_Post_02_VIP_PS5_Nights.jpg",
        "photo": RAW / "photo_23_2026-12-02_00-26-13.jpg",
        "eyebrow": "PRIVATE VIP ROOMS · غرف خاصة",
        "title": "ليالي البلايستيشن على أصولها",
        "subtitle": "غرف VIP مكيفة بخصوصية كاملة، شاشات كبيرة، وأحدث ألعاب PS5 و Xbox.",
        "stats": ["PS5 & Xbox", "غرف شِلَل خاصة", "خدمة كافيه للغرفة"],
        "footer": "للحجز: 0572068362 · 01554000312 · DM مفتوح",
        "layout": "top_bottom_split",
    },
    {
        "filename": "RP_Post_03_Espresso_CafeVibes.jpg",
        "photo": RAW / "photo_18_2026-12-02_00-25-53.jpg",
        "eyebrow": "BARISTA CRAFT · كافيه الدور الأول",
        "title": "قهوتك المظبوطة.. قبل كل ماتش",
        "subtitle": "اسبريسو وكابتشينو ومشروبات باردة بتتعمل طازة، سواء قاعد في الكافيه أو جوه الجيمينج.",
        "stats": ["قهوة مختصة", "مشروبات باردة", "هدوء وأجواء رايقة"],
        "footer": "RP. · شارع البشبيشي - فوق مطعم الشبكي",
        "layout": "burgundy_editorial",
    },
    {
        "filename": "RP_Post_04_Desserts_LateNight.jpg",
        "photo": RAW / "photo_28_2026-12-02_00-26-13.jpg",
        "eyebrow": "LATE NIGHT CRAVINGS · حلويات السهرة",
        "title": "السهرة ما تكملش من غير التحلية",
        "subtitle": "مولتن كيك، تيراميسو، وآيس كوفي — مع قعدة هادية أو غرفة أفلام Netflix لحد الصبح.",
        "stats": ["مولتن كيك & تيراميسو", "مشروبات مانجو وآيس", "غرفة Netflix وأفلام"],
        "footer": "شغالين 24/7 · دمياط الجديدة · @rpcafe.eg",
        "layout": "bottom_hero",
    },
    {
        "filename": "RP_Post_05_Open24h_Location.jpg",
        "photo": RAW / "photo_1_2026-12-02_00-26-12.jpg",
        "eyebrow": "OFFICIAL GUIDE · احفظ البوست",
        "title": "مفتوحين 24 ساعة في دمياط الجديدة",
        "subtitle": "دورين مجهزين بالكامل: كافيه هادي، غرف PS5/Xbox، سيميولاتور دريفت، وغرفة أفلام وأعياد ميلاد.",
        "stats": ["شارع البشبيشي - فوق الشبكي", "0572068362 / 01554000312", "متاحين 24 ساعة يومياً"],
        "footer": "ابعتلنا DM لحجز غرفتك أو عيد ميلادك قبل الزحمة",
        "layout": "anchor_guide",
    },
]


def build_html(post: dict, fonts: dict[str, str], logo_b64: str) -> str:
    photo_b64 = b64(post["photo"])
    layout = post["layout"]

    if layout == "top_bottom_split":
        grad = "linear-gradient(180deg, rgba(17,9,11,0.88) 0%, rgba(17,9,11,0.18) 38%, rgba(17,9,11,0.18) 62%, rgba(17,9,11,0.92) 100%)"
        title_pos = "top: 155px; bottom: auto;"
        meta_pos = "bottom: 66px;"
    elif layout == "burgundy_editorial":
        grad = "linear-gradient(180deg, rgba(80,28,32,0.55) 0%, rgba(17,9,11,0.12) 42%, rgba(80,28,32,0.88) 80%, rgba(17,9,11,0.95) 100%)"
        title_pos = "bottom: 245px;"
        meta_pos = "bottom: 64px;"
    elif layout == "anchor_guide":
        grad = "linear-gradient(180deg, rgba(17,9,11,0.72) 0%, rgba(17,9,11,0.32) 40%, rgba(17,9,11,0.92) 72%, rgba(17,9,11,0.97) 100%)"
        title_pos = "bottom: 270px;"
        meta_pos = "bottom: 64px;"
    else:
        grad = "linear-gradient(180deg, rgba(17,9,11,0.58) 0%, rgba(17,9,11,0.10) 40%, rgba(17,9,11,0.86) 76%, rgba(17,9,11,0.96) 100%)"
        title_pos = "bottom: 255px;"
        meta_pos = "bottom: 64px;"

    stats_html = "".join(f'<div class="stat-item">{s}</div>' for s in post["stats"])

    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{ font-family: 'PlexBold'; src: url(data:font/ttf;base64,{fonts['bold']}) format('truetype'); }}
  @font-face {{ font-family: 'PlexMed'; src: url(data:font/ttf;base64,{fonts['med']}) format('truetype'); }}
  @font-face {{ font-family: 'PlexReg'; src: url(data:font/ttf;base64,{fonts['reg']}) format('truetype'); }}
  @font-face {{ font-family: 'Lalezar'; src: url(data:font/ttf;base64,{fonts['lalezar']}) format('truetype'); }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1350px; overflow: hidden;
    font-family: 'PlexBold', sans-serif; color: #FFFFFF; background: #11090B;
  }}
  .bg {{
    position: absolute; inset: 0;
    width: 1080px; height: 1350px;
    object-fit: cover;
    filter: contrast(1.06) saturate(1.05);
  }}
  .scrim {{
    position: absolute; inset: 0;
    background: {grad};
  }}
  .header {{
    position: absolute; top: 54px; left: 64px; right: 64px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .logo {{ height: 48px; filter: drop-shadow(0 4px 12px rgba(0,0,0,0.7)); }}
  .eyebrow {{
    font-family: 'PlexMed', sans-serif;
    font-size: 21px;
    letter-spacing: 1.5px;
    color: #F5EDE4;
    border-bottom: 2px solid #B43443;
    padding-bottom: 6px;
    text-shadow: 0 2px 10px rgba(0,0,0,0.8);
  }}
  .title-block {{
    position: absolute; left: 64px; right: 64px;
    {title_pos}
  }}
  .accent-bar {{
    width: 72px; height: 5px; background: #B43443; margin-bottom: 18px;
  }}
  h1 {{
    font-family: 'Lalezar', 'PlexBold', sans-serif;
    font-size: 74px;
    line-height: 1.12;
    color: #FFFFFF;
    text-shadow: 0 6px 26px rgba(0,0,0,0.9);
    margin-bottom: 14px;
  }}
  .subtitle {{
    font-family: 'PlexMed', sans-serif;
    font-size: 30px;
    line-height: 1.45;
    color: #F5EDE4;
    text-shadow: 0 3px 14px rgba(0,0,0,0.92);
    max-width: 920px;
  }}
  .meta-block {{
    position: absolute; left: 64px; right: 64px;
    {meta_pos}
  }}
  .hairline {{
    width: 100%; height: 1px;
    background: rgba(245,237,228,0.32);
    margin-bottom: 22px;
  }}
  .stats {{
    display: flex; align-items: center; justify-content: space-between;
    gap: 20px;
    margin-bottom: 22px;
  }}
  .stat-item {{
    font-family: 'PlexBold', sans-serif;
    font-size: 24px;
    color: #FFFFFF;
    padding-right: 14px;
    border-right: 3px solid #B43443;
    text-shadow: 0 2px 10px rgba(0,0,0,0.9);
  }}
  .footer {{
    font-family: 'PlexReg', sans-serif;
    font-size: 22px;
    color: rgba(245,237,228,0.88);
    text-shadow: 0 2px 10px rgba(0,0,0,0.9);
  }}
</style>
</head>
<body>
  <img class="bg" src="data:image/jpeg;base64,{photo_b64}" alt="" />
  <div class="scrim"></div>
  <div class="header">
    <img class="logo" src="data:image/png;base64,{logo_b64}" alt="RP" />
    <div class="eyebrow">{post['eyebrow']}</div>
  </div>
  <div class="title-block">
    <div class="accent-bar"></div>
    <h1>{post['title']}</h1>
    <div class="subtitle">{post['subtitle']}</div>
  </div>
  <div class="meta-block">
    <div class="hairline"></div>
    <div class="stats">{stats_html}</div>
    <div class="footer">{post['footer']}</div>
  </div>
</body>
</html>"""


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fonts = {
        "bold": b64(FONTS / "IBMPlexSansArabic-Bold.ttf"),
        "med": b64(FONTS / "IBMPlexSansArabic-Medium.ttf"),
        "reg": b64(FONTS / "IBMPlexSansArabic-Regular.ttf"),
        "lalezar": b64(FONTS / "Lalezar-Regular.ttf"),
    }
    logo_b64 = b64(LOGO_WHITE)

    outputs = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1350})
        for post in POSTS:
            if not post["photo"].exists():
                raise FileNotFoundError(f"Missing photo: {post['photo']}")
            html = build_html(post, fonts, logo_b64)
            page.set_content(html, wait_until="load")
            page.wait_for_timeout(150)
            out_path = OUT_DIR / post["filename"]
            page.screenshot(path=str(out_path), type="jpeg", quality=94)
            outputs.append(str(out_path))
        browser.close()

    print(json.dumps({"rendered_posts": outputs}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
