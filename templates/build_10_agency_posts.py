#!/usr/bin/env python3
"""Render 10 diverse 4:5 (1080x1350) editorial posts for Al-Mohandes Express.

Studio-Grade Visual Pipeline:
- Uses 7 Nano Banana commercial studio retouched assets in 03_Production/post_assets/nano_studio/
  combined with crisp 12MP DSLR storefront & shelf photography (zero choppy cutouts, zero low-res video stills).
- Governed runtime via resource_governor (BELOW_NORMAL priority, capped threads, 0 GPU VRAM).
- 5 Coming Soon opening-offer posts (100/70/50 EGP discounts + 10 verified free services)
  + 5 engineering/brand authority & educational posts inspired by the 9 visual references.
- Zero pure #000000 (uses #121417 / #1C1F24 / #2B2E33 / #F4F2EE), zero heavy caption boxes (FB-006).
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
RE_DIR = HERE / "reverse_engine"
if str(RE_DIR) not in sys.path:
    sys.path.insert(0, str(RE_DIR))
import resource_governor  # noqa: E402

ROOT = HERE.parent
RAW_JPG = ROOT / "02_Raw_Footage" / "photos_jpg"
STILLS = ROOT / "03_Production" / "post_assets" / "extracted_stills"
NANO = ROOT / "03_Production" / "post_assets" / "nano_studio"
FONTS = ROOT / "00_Brand" / "fonts"
LOGO_WIDE = ROOT / "00_Brand" / "logo" / "logo_white_transparent.png"
LOGO_ROUND = ROOT / "00_Brand" / "logo" / "الوجو متفرغ يتحط فوق الفيديوهات علي الشمال فوق صغير..png"
OUT_DIR = ROOT / "04_Rendered" / "posts"

COPY_CHECK_FILE = OUT_DIR / "_posts_copy_audit.txt"


def _b64(path: Path) -> str:
    if not path.exists():
        raise FileNotFoundError(f"Missing required post asset: {path}")
    return base64.b64encode(path.read_bytes()).decode("ascii")


def _base_head(fonts: dict[str, str], bg: str = "#121417", fg: str = "#FFFFFF") -> str:
    return f"""
<meta charset="utf-8" />
<style>
  @font-face {{ font-family: 'Alexandria'; src: url(data:font/ttf;base64,{fonts['alexandria']}) format('truetype'); font-weight: 100 900; }}
  @font-face {{ font-family: 'PlexBold'; src: url(data:font/ttf;base64,{fonts['plex_bold']}) format('truetype'); }}
  @font-face {{ font-family: 'PlexMed'; src: url(data:font/ttf;base64,{fonts['plex_med']}) format('truetype'); }}
  @font-face {{ font-family: 'PlexReg'; src: url(data:font/ttf;base64,{fonts['plex_reg']}) format('truetype'); }}
  @font-face {{ font-family: 'Lalezar'; src: url(data:font/ttf;base64,{fonts['lalezar']}) format('truetype'); }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1350px; overflow: hidden;
    background: {bg}; color: {fg};
    font-family: 'Alexandria', 'PlexBold', sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .num {{ direction: ltr; unicode-bidi: embed; display: inline-block; }}
  .topbar {{
    position: absolute; top: 44px; left: 56px; right: 56px; z-index: 20;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .topbar-logo {{ height: 48px; filter: drop-shadow(0 4px 12px rgba(18,20,23,0.75)); }}
  .eyebrow {{
    font-family: 'PlexBold', sans-serif; font-size: 20px; letter-spacing: 0.6px;
    color: #F59E0B; border-bottom: 2px solid #E83E1E; padding-bottom: 6px;
  }}
  .footer-strip {{
    position: absolute; bottom: 42px; left: 56px; right: 56px; z-index: 20;
    border-top: 1px solid rgba(255,255,255,0.22); padding-top: 16px;
    display: flex; align-items: center; justify-content: space-between;
    font-family: 'PlexMed', sans-serif; font-size: 21px; color: #E5E7EB;
  }}
  .accent {{ color: #E83E1E; }}
  .amber {{ color: #F59E0B; }}
  .grain {{
    position: absolute; inset: 0; z-index: 50; pointer-events: none; opacity: 0.035;
    background-image: radial-gradient(rgba(255,255,255,0.7) 1px, transparent 0);
    background-size: 4px 4px;
  }}
</style>
"""


def _wrap(fonts: dict[str, str], body: str, bg: str = "#121417", fg: str = "#FFFFFF") -> str:
    return f'<!doctype html><html lang="ar" dir="rtl"><head>{_base_head(fonts, bg, fg)}</head><body>{body}<div class="grain"></div></body></html>'


def post_01_coming_soon_studio(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Luxury full-frame Nano Banana Kia Sportage studio launch poster (zero choppy cutout)."""
    body = f"""
<style>
  .hero-full {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 48%; }}
  .veil-01 {{
    position: absolute; inset: 0; z-index: 4;
    background: linear-gradient(180deg, rgba(18,20,23,0.86) 0%, rgba(18,20,23,0.16) 36%, rgba(18,20,23,0.08) 64%, rgba(18,20,23,0.94) 84%, #121417 100%);
  }}
  .headline-top {{
    position: absolute; top: 120px; left: 56px; right: 56px; text-align: center; z-index: 15;
  }}
  .giant-title {{
    font-family: 'Lalezar', sans-serif; font-size: 168px; line-height: 0.85;
    color: #FFFFFF; text-shadow: 0 14px 45px rgba(18,20,23,0.92);
  }}
  .giant-sub {{
    font-family: 'Alexandria', sans-serif; font-weight: 900; font-size: 46px;
    color: #E83E1E; margin-top: 4px; letter-spacing: 1px;
  }}
  .tagline-01 {{ font-family: 'PlexMed'; font-size: 23px; color: #E5E7EB; margin-top: 8px; }}
  .spec-row {{
    position: absolute; bottom: 112px; left: 56px; right: 56px; z-index: 18;
    display: flex; justify-content: space-between; gap: 24px;
    border-top: 1px solid rgba(255,255,255,0.25); padding-top: 18px;
  }}
  .spec-col {{ flex: 1; border-right: 3px solid #E83E1E; padding-right: 14px; }}
  .spec-k {{ font-size: 25px; font-weight: 800; color: #FFFFFF; }}
  .spec-d {{ font-family: 'PlexMed'; font-size: 19px; color: #E5E7EB; margin-top: 4px; }}
</style>
<img class="hero-full" src="data:image/jpeg;base64,{a['s01_kia']}" />
<div class="veil-01"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">COMING SOON · الافتتاح قريباً</div>
</div>
<div class="headline-top">
  <div class="giant-title">قريباً</div>
  <div class="giant-sub">إكسبريس <span class="num">24/7</span> · الافتتاح غير التقليدي</div>
  <div class="tagline-01">الزيت مش مجرد رقم مكتوب على الجركن.. عربيتك تهمنا</div>
</div>
<div class="spec-row">
  <div class="spec-col"><div class="spec-k">خصم نقدي فوري</div><div class="spec-d">حتى <span class="num">100</span> جنيه على تغيير الزيت</div></div>
  <div class="spec-col"><div class="spec-k"><span class="num">10</span> خدمات هدية مجانية</div><div class="spec-d">فحص رقمي · منظار · رش عفشة</div></div>
  <div class="spec-col"><div class="spec-k">زيوت معتمدة من التوكيل</div><div class="spec-d">حسب كتالوج عربيتك بالظبط</div></div>
</div>
<div class="footer-strip">
  <span>دمياط الجديدة · شارع القدس · خدمة <span class="num">24</span> ساعة</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_02_cash_discounts_pour(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Ref #5 macro golden oil pour studio shot + 3-tier cash discount pricing."""
    body = f"""
<style>
  .bg-img {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 46%; }}
  .scrim {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(18,20,23,0.92) 0%, rgba(18,20,23,0.18) 38%, rgba(18,20,23,0.28) 62%, rgba(18,20,23,0.96) 82%); }}
  .hero-word {{ position: absolute; top: 122px; left: 56px; right: 56px; z-index: 10; }}
  .big-red {{ font-family: 'Lalezar', sans-serif; font-size: 132px; line-height: 0.92; color: #E83E1E; text-shadow: 0 12px 35px rgba(18,20,23,0.85); }}
  .big-white {{ font-size: 52px; font-weight: 800; color: #FFFFFF; margin-top: 8px; text-shadow: 0 6px 24px rgba(18,20,23,0.9); }}
  .lead {{ font-family: 'PlexMed'; font-size: 23px; color: #E5E7EB; margin-top: 10px; max-width: 780px; }}
  .tiers {{
    position: absolute; bottom: 118px; left: 56px; right: 56px; z-index: 15;
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px;
  }}
  .tier {{
    border-top: 4px solid #E83E1E;
    background: linear-gradient(180deg, rgba(28,31,36,0.82) 0%, rgba(18,20,23,0.94) 100%);
    padding: 18px 20px; backdrop-filter: blur(8px); border-bottom: 1px solid rgba(255,255,255,0.14);
  }}
  .tier.gold {{ border-top-color: #F59E0B; }}
  .tier-amt {{ font-family: 'Alexandria', sans-serif; font-weight: 900; font-size: 64px; line-height: 1; color: #FFFFFF; }}
  .tier-amt span {{ font-size: 26px; color: #F59E0B; margin-right: 4px; }}
  .tier-km {{ font-size: 22px; font-weight: 700; color: #E5E7EB; margin-top: 8px; }}
  .tier-sub {{ font-family: 'PlexReg'; font-size: 17px; color: rgba(229,231,235,0.75); margin-top: 4px; }}
</style>
<img class="bg-img" src="data:image/jpeg;base64,{a['s02_pour']}" />
<div class="scrim"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">GRAND OPENING · عروض الافتتاح</div>
</div>
<div class="hero-word">
  <div class="big-red">خصم نقدي</div>
  <div class="big-white">من أول غيار زيت في الافتتاح</div>
  <div class="lead">قريباً في دمياط الجديدة — خصم فوري كاش فوق باقة الـ <span class="num">10</span> خدمات الهدية المجانية.</div>
</div>
<div class="tiers">
  <div class="tier gold">
    <div class="tier-amt"><span class="num">100</span><span>ج</span></div>
    <div class="tier-km">زيت <span class="num">10,000</span> كم</div>
    <div class="tier-sub">تخليقي كامل معتمد</div>
  </div>
  <div class="tier">
    <div class="tier-amt"><span class="num">70</span><span>ج</span></div>
    <div class="tier-km">زيت <span class="num">7,000</span> كم</div>
    <div class="tier-sub">أداء مستقر للمحركات</div>
  </div>
  <div class="tier">
    <div class="tier-amt"><span class="num">50</span><span>ج</span></div>
    <div class="tier-km">زيت <span class="num">5,000</span> كم</div>
    <div class="tier-sub">تغيير + فلتر مجاني</div>
  </div>
</div>
<div class="footer-strip">
  <span>Coming Soon · دمياط الجديدة · شارع القدس</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_03_ten_free_gifts(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Ref #3 studio engineer portrait on left + clean 10-gift hairline checklist."""
    gifts = [
        ("01", "تغيير زيت المحرك + فلتر الزيت مجاناً"),
        ("02", "غسيل المحرك كيماوي مخصص مجاناً"),
        ("03", "تلميع الطبلون بسائل لمعان ومرونة مجاناً"),
        ("04", "رش العفشة بالسيليكون مع التربيط مجاناً"),
        ("05", "كشف أعطال بالكمبيوتر مجاناً"),
        ("06", "كشف صلاحية زيت الفتيس بجهاز AUTOOL مجاناً"),
        ("07", "قياس رطوبة زيت الفرامل بالقلم المخصص مجاناً"),
        ("08", "فحص علبة البيئة بمنظار كاميرا بدون فك مجاناً"),
        ("09", "كشف مياه الردياتير وجميع السوائل مجاناً"),
        ("10", "ضبط وقياس ضغط الكاوتش ديجيتال مجاناً"),
    ]
    rows_html = "".join(
        f'<div class="gift-item"><span class="g-num num">{n}</span><span class="g-txt">{t}</span></div>'
        for n, t in gifts
    )
    body = f"""
<style>
  .bg-eng {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: left top; }}
  .bg-fade {{ position: absolute; inset: 0; z-index: 4; background:
    linear-gradient(180deg, rgba(18,20,23,0.68) 0%, rgba(18,20,23,0.08) 26%, rgba(18,20,23,0.88) 50%, #121417 62%); }}
  .slash-red {{
    position: absolute; top: 0; left: 0; width: 220px; height: 220px; z-index: 5;
    background: linear-gradient(135deg, rgba(232,62,30,0.45) 0%, rgba(232,62,30,0.0) 65%);
  }}
  .head-box {{ position: absolute; top: 155px; right: 56px; width: 470px; z-index: 15; }}
  .kicker {{ font-family: 'PlexBold'; font-size: 22px; color: #F59E0B; margin-bottom: 10px; }}
  .h1-main {{ font-family: 'Alexandria'; font-weight: 900; font-size: 62px; line-height: 1.08; color: #FFFFFF; }}
  .h1-main span {{ color: #E83E1E; font-family: 'Lalezar'; font-size: 86px; }}
  .h-sub {{ font-family: 'PlexMed'; font-size: 22px; color: #E5E7EB; margin-top: 14px; line-height: 1.5; }}
  .gift-grid {{
    position: absolute; top: 615px; left: 56px; right: 56px; z-index: 15;
    display: grid; grid-template-columns: 1fr 1fr; gap: 15px 34px;
    border-top: 2px solid #E83E1E; padding-top: 22px;
  }}
  .gift-item {{
    display: flex; align-items: flex-start; gap: 14px;
    border-bottom: 1px solid rgba(255,255,255,0.12); padding-bottom: 12px;
  }}
  .g-num {{ font-family: 'Alexandria'; font-weight: 900; font-size: 25px; color: #E83E1E; min-width: 38px; }}
  .g-txt {{ font-family: 'PlexBold'; font-size: 21px; line-height: 1.35; color: #FFFFFF; }}
</style>
<img class="bg-eng" src="data:image/jpeg;base64,{a['s03_eng']}" />
<div class="slash-red"></div>
<div class="bg-fade"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">OPENING PACKAGE · قريباً</div>
</div>
<div class="head-box">
  <div class="kicker">افتتاح غير تقليدي · خدمة حقيقية</div>
  <div class="h1-main"><span><span class="num">10</span> خدمات</span><br/>هدية مجانية لعربيتك</div>
  <div class="h-sub">عشان تشوف شغلنا بنفسك من أول زيارة — باقة متكاملة مجانية بمناسبة الافتتاح.</div>
</div>
<div class="gift-grid">{rows_html}</div>
<div class="footer-strip">
  <span>Coming Soon · دمياط الجديدة · شارع القدس · <span class="num">24</span> ساعة</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_04_winter_suspension(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Volumetric studio overhead spotlight on Kia Seltos + isolated 9963 silicone spray can."""
    body = f"""
<style>
  .bg-lift {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 44%; }}
  .cone {{
    position: absolute; inset: 0; z-index: 4;
    background: linear-gradient(180deg, rgba(18,20,23,0.92) 0%, rgba(18,20,23,0.48) 22%, rgba(18,20,23,0.04) 40%, rgba(18,20,23,0.06) 66%, rgba(18,20,23,0.90) 84%, #121417 100%);
  }}
  .top-center {{ position: absolute; top: 126px; left: 48px; right: 48px; text-align: center; z-index: 15; }}
  .tag-line {{ font-family: 'PlexBold'; font-size: 22px; color: #F59E0B; letter-spacing: 0.5px; margin-bottom: 10px; }}
  .hero-h {{ font-family: 'Alexandria'; font-weight: 900; font-size: 58px; line-height: 1.12; color: #FFFFFF; text-shadow: 0 8px 30px rgba(18,20,23,0.92); }}
  .hero-h span {{ color: #E83E1E; }}
  .spray-stage {{
    position: absolute; left: 56px; bottom: 252px; z-index: 14;
    width: 196px; display: flex; flex-direction: column; align-items: center;
  }}
  .spray-can {{
    width: 186px; height: auto; display: block;
    filter: drop-shadow(0 18px 26px rgba(0,0,0,0.92)) drop-shadow(0 0 18px rgba(245,158,11,0.18));
  }}
  .spray-shadow {{
    width: 132px; height: 22px; margin-top: -12px;
    background: radial-gradient(ellipse at center, rgba(0,0,0,0.88) 0%, rgba(0,0,0,0) 72%);
  }}
  .bottom-statement {{ position: absolute; bottom: 108px; left: 56px; right: 56px; text-align: center; z-index: 15; }}
  .stmt-title {{ font-size: 27px; font-weight: 800; color: #FFFFFF; margin-bottom: 10px; }}
  .stmt-desc {{ font-family: 'PlexMed'; font-size: 21px; color: #E5E7EB; max-width: 860px; margin: 0 auto; line-height: 1.48; }}
</style>
<img class="bg-lift" src="data:image/jpeg;base64,{a['s04_lift']}" />
<div class="cone"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">SUSPENSION CARE · هدية الافتتاح</div>
</div>
<div class="top-center">
  <div class="tag-line">قريباً · هدية الافتتاح لعفشة عربيتك</div>
  <div class="hero-h">تربيط + <span>رش عفشة</span><br/>اسبراي سيليكوني عازل مجاناً</div>
</div>
<div class="spray-stage">
  <img class="spray-can" src="data:image/png;base64,{a['s04_spray']}" />
  <div class="spray-shadow"></div>
</div>
<div class="bottom-statement">
  <div class="stmt-title">عزل وحماية للجلب وكاوتش العفشة من الشتاء وعوامل التشغيل</div>
  <div class="stmt-desc">معاينة العربية من أسفل على الرافعة والكشف عن أي تسريب + رش باسبراي سيليكوني عازل — هدية مجانية مع عروض الافتتاح.</div>
</div>
<div class="footer-strip">
  <span>Coming Soon · دمياط الجديدة · شارع القدس · <span class="num">24</span> ساعة</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_05_diagnostic_warning_glow(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """User favorite layout upgraded with crisp studio AUTOOL AS505 100% OK photo."""
    body = f"""
<style>
  .bg-dev {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: left center; }}
  .scrim-r {{
    position: absolute; inset: 0; z-index: 4;
    background:
      linear-gradient(90deg, rgba(18,20,23,0.04) 0%, rgba(18,20,23,0.58) 44%, rgba(18,20,23,0.92) 56%, #121417 66%),
      linear-gradient(180deg, rgba(18,20,23,0.75) 0%, transparent 22%, rgba(18,20,23,0.88) 78%, #121417 92%);
  }}
  .right-col {{ position: absolute; top: 180px; right: 56px; width: 530px; z-index: 15; }}
  .glow-icon {{ width: 108px; height: 108px; margin-bottom: 24px; filter: drop-shadow(0 0 22px rgba(232,62,30,0.85)); }}
  .h-warn {{ font-family: 'Alexandria'; font-weight: 900; font-size: 68px; line-height: 1.06; color: #FFFFFF; margin-bottom: 16px; }}
  .h-warn span {{ color: #E83E1E; }}
  .red-line {{ width: 92px; height: 4px; background: #E83E1E; margin-bottom: 18px; }}
  .sub-w {{ font-family: 'PlexMed'; font-size: 24px; line-height: 1.5; color: #E5E7EB; margin-bottom: 28px; }}
  .checks {{ list-style: none; display: flex; flex-direction: column; gap: 14px; }}
  .checks li {{ font-family: 'PlexBold'; font-size: 22px; color: #FFFFFF; padding-right: 16px; border-right: 3px solid #F59E0B; }}
  .trust-3 {{
    position: absolute; bottom: 112px; left: 56px; right: 56px; z-index: 15;
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px;
    border-top: 1px solid rgba(255,255,255,0.22); padding-top: 20px;
  }}
  .t-box {{ display: flex; align-items: center; gap: 14px; }}
  .t-svg {{ width: 40px; height: 40px; stroke: #E83E1E; fill: none; stroke-width: 2; flex-shrink: 0; }}
  .t-big {{ font-size: 22px; font-weight: 800; color: #FFFFFF; }}
  .t-sm {{ font-family: 'PlexReg'; font-size: 17px; color: #E5E7EB; }}
</style>
<img class="bg-dev" src="data:image/jpeg;base64,{a['s05_autool']}" />
<div class="scrim-r"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">FREE DIAGNOSTICS · قريباً مجاناً</div>
</div>
<div class="right-col">
  <svg class="glow-icon" viewBox="0 0 64 64" fill="none" stroke="#E83E1E" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
    <path d="M12 40v10h40V40"/>
    <path d="M22 22h20l6 10H16l6-10z"/>
    <circle cx="32" cy="14" r="4" fill="#E83E1E"/>
    <path d="M8 26l6 4M56 26l-6 4"/>
    <path d="M24 45h16"/>
  </svg>
  <div class="h-warn">لا تخمّن عطل<br/><span>عربيتك أبداً</span></div>
  <div class="red-line"></div>
  <div class="sub-w">قريباً مع عروض الافتتاح: فحص شامل بأحدث أجهزة القياس والكاميرات الرقمية مجاناً قبل أي صيانة.</div>
  <ul class="checks">
    <li>كشف أعطال بالكمبيوتر مجاناً</li>
    <li>منظار كاميرا لعلبة البيئة بدون فك مجاناً</li>
    <li>فحص زيت الفتيس بالضوء <span class="num">(AUTOOL)</span> مجاناً</li>
    <li>قياس رطوبة زيت الفرامل + السوائل مجاناً</li>
  </ul>
</div>
<div class="trust-3">
  <div class="t-box">
    <svg class="t-svg" viewBox="0 0 24 24"><path d="M12 2L3 7v6c0 5.5 3.8 10.7 9 12 5.2-1.3 9-6.5 9-12V7l-9-5z"/><path d="M9 12l2 2 4-4"/></svg>
    <div><div class="t-big">دليل رقمي أمام عينك</div><div class="t-sm">نسبة مئوية على الشاشة</div></div>
  </div>
  <div class="t-box">
    <svg class="t-svg" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 3"/></svg>
    <div><div class="t-big">خدمة <span class="num">24</span> ساعة</div><div class="t-sm">طوال الأسبوع بدون إجازة</div></div>
  </div>
  <div class="t-box">
    <svg class="t-svg" viewBox="0 0 24 24"><path d="M12 21s-6-5.3-6-10a6 6 0 1112 0c0 4.7-6 10-6 10z"/><circle cx="12" cy="11" r="2.2"/></svg>
    <div><div class="t-big">دمياط الجديدة</div><div class="t-sm">شارع القدس</div></div>
  </div>
</div>
<div class="footer-strip">
  <span>Coming Soon · عروض الافتتاح</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_06_catalog_vs_guess(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Ref #4 seamless off-white studio comparison photograph (MANNOL C5 vs oxidized beaker)."""
    body = f"""
<style>
  .studio-bg {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 46%; }}
  .top-veil {{
    position: absolute; top: 0; left: 0; right: 0; height: 390px; z-index: 4;
    background: linear-gradient(180deg, #F4F2EE 0%, rgba(244,242,238,0.92) 72%, rgba(244,242,238,0) 100%);
  }}
  .bot-veil {{
    position: absolute; bottom: 0; left: 0; right: 0; height: 420px; z-index: 4;
    background: linear-gradient(0deg, #F4F2EE 0%, #F4F2EE 68%, rgba(244,242,238,0) 100%);
  }}
  .topbar-light {{
    position: absolute; top: 44px; left: 56px; right: 56px; z-index: 20;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .eyebrow-l {{ font-family: 'PlexBold'; font-size: 20px; color: #121417; border-bottom: 2px solid #E83E1E; padding-bottom: 6px; }}
  .head-c {{ position: absolute; top: 128px; left: 56px; right: 56px; text-align: center; z-index: 15; }}
  .head-c h1 {{ font-family: 'Alexandria'; font-weight: 900; font-size: 48px; line-height: 1.30; color: #121417; }}
  .head-c h1 span {{ color: #E83E1E; }}
  .head-c p {{ font-family: 'PlexMed'; font-size: 23px; color: #2B2E33; margin-top: 10px; }}
  .divider {{
    position: absolute; top: 380px; bottom: 130px; left: 48%; width: 3px;
    background: #E83E1E; transform: translateX(-50%); z-index: 12;
  }}
  .labels-row {{
    position: absolute; bottom: 126px; left: 56px; right: 56px; z-index: 15;
    display: grid; grid-template-columns: 1fr 1fr; gap: 40px; text-align: center;
  }}
  .side-lbl {{ font-size: 30px; font-weight: 800; color: #121417; margin-bottom: 6px; }}
  .side-sub {{ font-family: 'PlexMed'; font-size: 20px; color: #2B2E33; line-height: 1.45; margin-bottom: 14px; }}
  .verdict {{ font-family: 'PlexBold'; font-size: 21px; padding: 8px 26px; border-radius: 999px; display: inline-block; }}
  .v-good {{ background: #E83E1E; color: #FFFFFF; }}
  .v-bad {{ background: #1C1F24; color: #FFFFFF; }}
  .footer-light {{
    position: absolute; bottom: 0; left: 0; right: 0; height: 90px; z-index: 20;
    background: #121417; padding: 0 56px; display: flex; align-items: center; justify-content: space-between;
    font-family: 'PlexMed'; font-size: 21px; color: #FFFFFF;
  }}
</style>
<img class="studio-bg" src="data:image/jpeg;base64,{a['s06_comp']}" />
<div class="top-veil"></div>
<div class="bot-veil"></div>
<div class="topbar-light">
  <img style="height:54px;" src="data:image/png;base64,{logos['round']}" />
  <div class="eyebrow-l">OEM SPEC · هندسة الزيوت المعتمدة</div>
</div>
<div class="head-c">
  <h1>الزيت مش مجرد رقم على الجركن..<br/><span>الزيت مواصفة فنية في كتالوج عربيتك</span></h1>
  <p>عربيات الكوري والياباني والألماني والصيني كل موديل له اعتماده ولزوجته الدقيقة.</p>
</div>
<div class="divider"></div>
<div class="labels-row">
  <div>
    <div class="side-lbl">مواصفة المصنّع المعتمدة</div>
    <div class="side-sub">مطابقة كتالوج السيارة بأحدث الاعتمادات <span class="num">0W-20 / 5W-30</span>.</div>
    <div class="verdict v-good">حماية مضمونة للمحرك</div>
  </div>
  <div>
    <div class="side-lbl">التخمين واللزوجة العشوائية</div>
    <div class="side-sub">زيت غير مطابق يترك رواسب ويُفقد المحرك كفاءته قبل ميعاده.</div>
    <div class="verdict v-bad">مغامرة غير محسوبة</div>
  </div>
</div>
<div class="footer-light">
  <span>مركز المهندس إكسبريس · م. محمد سلامة · دمياط الجديدة</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body, bg="#F4F2EE", fg="#121417")


def post_07_brake_moisture(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Nano Banana razor-sharp brake fluid LED tester studio macro."""
    body = f"""
<style>
  .bg-p {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; object-position: center 42%; }}
  .scrim-p {{
    position: absolute; inset: 0; z-index: 4;
    background: linear-gradient(180deg, rgba(18,20,23,0.92) 0%, rgba(18,20,23,0.22) 34%, rgba(18,20,23,0.22) 60%, rgba(18,20,23,0.94) 82%);
  }}
  .top-h {{ position: absolute; top: 132px; left: 56px; right: 56px; z-index: 15; }}
  .top-h h1 {{ font-family: 'Alexandria'; font-weight: 900; font-size: 64px; line-height: 1.08; color: #FFFFFF; }}
  .top-h h1 span {{ color: #E83E1E; }}
  .levels {{
    position: absolute; bottom: 118px; left: 56px; right: 56px; z-index: 15;
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px;
    border-top: 1px solid rgba(255,255,255,0.25); padding-top: 22px;
  }}
  .lv {{ border-right: 4px solid #22C55E; padding-right: 14px; }}
  .lv.warn {{ border-right-color: #F59E0B; }}
  .lv.bad {{ border-right-color: #E83E1E; }}
  .lv-pct {{ font-family: 'Lalezar'; font-size: 56px; line-height: 0.95; color: #FFFFFF; }}
  .lv-txt {{ font-family: 'PlexBold'; font-size: 21px; color: #E5E7EB; margin-top: 6px; }}
</style>
<img class="bg-p" src="data:image/jpeg;base64,{a['s07_brake']}" />
<div class="scrim-p"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">SAFETY CHECK · هندسة الأمان</div>
</div>
<div class="top-h">
  <h1>رطوبة زيت الفرامل..<br/><span>أمانك مش بيتقاس بالعين</span></h1>
</div>
<div class="levels">
  <div class="lv">
    <div class="lv-pct num">&lt; 1%</div>
    <div class="lv-txt">سليم — ثبات غليان وتوقف</div>
  </div>
  <div class="lv warn">
    <div class="lv-pct num">2%</div>
    <div class="lv-txt">بداية تشبّع — يحتاج متابعة</div>
  </div>
  <div class="lv bad">
    <div class="lv-pct num">3%+</div>
    <div class="lv-txt">خطر غليان — يجب التغيير فوراً</div>
  </div>
</div>
<div class="footer-strip">
  <span>قياس نسبة الرطوبة بالقلم المخصص مجاناً مع الافتتاح</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_08_global_oils_gallery(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Ref #9 editorial gallery triptych using crisp 12MP real shelf photography + 4 trust badges."""
    body = f"""
<style>
  .triptych {{
    position: absolute; top: 500px; left: 56px; right: 56px; height: 690px; z-index: 6;
    display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px;
  }}
  .t-col {{
    position: relative; overflow: hidden; border-top: 3px solid #E83E1E;
    background: #1C1F24;
  }}
  .t-col.mid {{ border-top-color: #F59E0B; transform: translateY(-18px); }}
  .t-col img {{ width: 100%; height: 100%; object-fit: cover; filter: contrast(1.10) brightness(0.92); }}
  .t-col::after {{
    content: ""; position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(18,20,23,0.12) 0%, rgba(18,20,23,0.0) 45%, rgba(18,20,23,0.88) 100%);
  }}
  .t-cap {{
    position: absolute; bottom: 18px; right: 16px; left: 16px; z-index: 10;
    font-family: 'Alexandria'; font-weight: 800; font-size: 22px; color: #FFFFFF;
  }}
  .hero-stack {{ position: absolute; top: 126px; left: 56px; right: 56px; z-index: 15; display: flex; flex-direction: column; gap: 22px; }}
  .title-top h1 {{ font-family: 'Alexandria'; font-weight: 900; font-size: 56px; line-height: 1.12; color: #FFFFFF; }}
  .title-top h1 span {{ color: #E83E1E; }}
  .brands-list {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 10px 26px;
    border-top: 1px solid rgba(255,255,255,0.22); padding-top: 16px;
  }}
  .b-row {{ font-family: 'PlexBold'; font-size: 21px; color: #E5E7EB; display: flex; align-items: center; gap: 10px; }}
  .b-plus {{ color: #E83E1E; font-weight: 900; font-size: 24px; }}
  .footer-bar {{
    position: absolute; bottom: 38px; left: 56px; right: 56px; z-index: 15;
    border-top: 2px solid #E83E1E; padding-top: 16px;
    display: flex; align-items: center; justify-content: space-between;
  }}
  .f-copy {{ font-size: 24px; font-weight: 800; color: #FFFFFF; }}
  .f-copy span {{ color: #E83E1E; }}
  .icons-4 {{ display: flex; gap: 16px; align-items: center; }}
  .ic-ring {{
    width: 48px; height: 48px; border-radius: 50%; border: 2px solid rgba(255,255,255,0.65);
    display: flex; align-items: center; justify-content: center;
  }}
  .ic-ring svg {{ width: 24px; height: 24px; stroke: #FFFFFF; fill: none; stroke-width: 2; }}
</style>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">AUTHORIZED BRANDS · توكيلات عالمية</div>
</div>
<div class="hero-stack">
  <div class="title-top">
    <h1>كبرى شركات الزيوت <span>العالمية المعتمدة</span><br/>من توكيلاتها تحت سقف واحد</h1>
  </div>
  <div class="brands-list">
    <div class="b-row"><span class="b-plus">+</span> MANNOL · زيوت محرك وفتيس ومياه تبريد</div>
    <div class="b-row"><span class="b-plus">+</span> BARDAHL · <span class="num">XTEC 0W-20 FE</span> تخليقي</div>
    <div class="b-row"><span class="b-plus">+</span> Mobil 1 &amp; Castrol MAGNATEC</div>
    <div class="b-row"><span class="b-plus">+</span> Shell Helix Ultra &amp; TOTAL QUARTZ</div>
  </div>
</div>
<div class="triptych">
  <div class="t-col"><img src="data:image/jpeg;base64,{a['d_mobil']}" /><div class="t-cap">Mobil 1</div></div>
  <div class="t-col mid"><img src="data:image/jpeg;base64,{a['d_mannol']}" /><div class="t-cap amber">MANNOL</div></div>
  <div class="t-col"><img src="data:image/jpeg;base64,{a['d_shell']}" /><div class="t-cap">Shell Helix</div></div>
</div>
<div class="footer-bar">
  <div class="f-copy"><span>اعتماد</span> حقيقي لكل عربية · دمياط الجديدة · <span class="amber num">01010659865</span></div>
  <div class="icons-4">
    <div class="ic-ring"><svg viewBox="0 0 24 24"><path d="M12 2l3 6 7 1-5 5 1 7-6-3-6 3 1-7-5-5 7-1z"/></svg></div>
    <div class="ic-ring"><svg viewBox="0 0 24 24"><path d="M12 2L3 7v6c0 5.5 3.8 10.7 9 12 5.2-1.3 9-6.5 9-12V7z"/></svg></div>
    <div class="ic-ring"><svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg></div>
    <div class="ic-ring"><svg viewBox="0 0 24 24"><path d="M5 12h14M12 5l7 7-7 7"/></svg></div>
  </div>
</div>
"""
    return _wrap(fonts, body)


def post_09_transmission_science(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Ref #7 dark studio spotlight over 12MP MANNOL ATF/CVT shelf + Studio AUTOOL diagnostic proof."""
    body = f"""
<style>
  .bg-atf {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; filter: contrast(1.12) brightness(0.68); }}
  .scrim-7 {{
    position: absolute; inset: 0; z-index: 4;
    background:
      radial-gradient(ellipse 460px 560px at 50% 52%, rgba(245,158,11,0.08) 0%, rgba(18,20,23,0.72) 65%, #121417 95%),
      linear-gradient(180deg, #1C1F24 0%, rgba(28,31,36,0.78) 32%, rgba(18,20,23,0.22) 56%, #121417 88%);
  }}
  .top-copy {{ position: absolute; top: 132px; left: 56px; right: 56px; z-index: 15; }}
  .top-copy h1 {{ font-family: 'Alexandria'; font-weight: 900; font-size: 62px; line-height: 1.08; color: #FFFFFF; }}
  .top-copy h1 span {{ color: #F59E0B; }}
  .top-copy p {{ font-family: 'PlexMed'; font-size: 24px; color: #E5E7EB; margin-top: 12px; max-width: 780px; line-height: 1.5; }}
  .proof-pair {{
    position: absolute; bottom: 118px; left: 56px; right: 56px; z-index: 15;
    display: grid; grid-template-columns: 1fr 1fr; gap: 22px;
  }}
  .p-card {{
    display: flex; align-items: center; gap: 18px; padding: 16px;
    background: rgba(18,20,23,0.88); border: 1px solid rgba(255,255,255,0.20);
    border-right: 4px solid #E83E1E;
  }}
  .p-card.ok {{ border-right-color: #22C55E; }}
  .p-thumb {{ width: 130px; height: 156px; object-fit: cover; border: 1px solid rgba(255,255,255,0.2); flex-shrink: 0; }}
  .p-num {{ font-family: 'Lalezar'; font-size: 52px; line-height: 0.9; color: #FFFFFF; }}
  .p-t {{ font-size: 22px; font-weight: 800; color: #FFFFFF; margin-top: 4px; }}
  .p-d {{ font-family: 'PlexReg'; font-size: 18px; color: #E5E7EB; margin-top: 4px; }}
</style>
<img class="bg-atf" src="data:image/jpeg;base64,{a['d_atf']}" />
<div class="scrim-7"></div>
<div class="topbar">
  <img class="topbar-logo" src="data:image/png;base64,{logos['wide']}" />
  <div class="eyebrow">TRANSMISSION CARE · هندسة الفتيس</div>
</div>
<div class="top-copy">
  <h1>زيت الفتيس الأوتوماتيك<br/><span>بيتحكم فيه جهاز.. مش تخمين</span></h1>
  <p>متوفر لدينا زيوت <span class="num">CVT NS-3</span> و<span class="num">ATF Dexron VI</span> المعتمدة، مع قياس نقاء وشفافية الزيت ضوئياً قبل التغيير.</p>
</div>
<div class="proof-pair">
  <div class="p-card">
    <img class="p-thumb" src="data:image/jpeg;base64,{a['autool0']}" />
    <div>
      <div class="p-num accent num">10% X</div>
      <div class="p-t">زيت فقد خصائصه</div>
      <div class="p-d">مؤشر التحذير يكشف التلف قبل ما تتأثر النقلات.</div>
    </div>
  </div>
  <div class="p-card ok">
    <img class="p-thumb" style="object-position: left center;" src="data:image/jpeg;base64,{a['s05_autool']}" />
    <div>
      <div class="p-num amber num">100% OK</div>
      <div class="p-t">نقاء وحرارة سليمة</div>
      <div class="p-d">نقرأ لك حالة الزيت قدام عينك قبل أي قرار.</div>
    </div>
  </div>
</div>
<div class="footer-strip">
  <span>دمياط الجديدة · شارع القدس · خدمة <span class="num">24</span> ساعة</span>
  <span class="amber num">01010659865</span>
</div>
"""
    return _wrap(fonts, body)


def post_10_bento_manifesto(fonts: dict[str, str], logos: dict[str, str], a: dict[str, str]) -> str:
    """Ref #1 alternating Dark/Off-White Editorial Grid with seamless Nano Banana shots (zero broken cutouts!)."""
    body = f"""
<style>
  .grid-bento {{
    position: absolute; inset: 0; display: grid;
    grid-template-columns: 1fr 1fr; grid-template-rows: 1fr 1fr;
  }}
  .tile {{ position: relative; overflow: hidden; padding: 38px 36px; display: flex; flex-direction: column; justify-content: space-between; }}
  .t-dark {{ background: #121417; color: #FFFFFF; }}
  .t-light {{ background: #F4F2EE; color: #121417; }}
  .tile-bg {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }}
  .tile-vignette {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(18,20,23,0.68) 0%, rgba(18,20,23,0.18) 48%, rgba(18,20,23,0.94) 100%); }}
  .t-idx {{ font-family: 'Alexandria'; font-weight: 800; font-size: 20px; letter-spacing: 1px; z-index: 5; opacity: 0.78; }}
  .t-h {{ font-family: 'Alexandria'; font-weight: 900; font-size: 46px; line-height: 1.08; z-index: 5; }}
  .t-p {{ font-family: 'PlexMed'; font-size: 20px; line-height: 1.45; z-index: 5; margin-top: 8px; }}
  .dots {{
    position: absolute; top: 34px; left: 34px; width: 42px; height: 42px; z-index: 5;
    background-image: radial-gradient(currentColor 2px, transparent 2px);
    background-size: 10px 10px; opacity: 0.35;
  }}
  .corner-slash {{
    position: absolute; bottom: 0; left: 0; width: 110px; height: 22px; z-index: 6;
    background: repeating-linear-gradient(-45deg, #E83E1E, #E83E1E 12px, transparent 12px, transparent 22px);
  }}
  /* Seamless studio bottle from #F4F2EE photo positioned cleanly below top headline */
  .seamless-bottle {{
    position: absolute; bottom: 0; left: 0; width: 100%; height: 50%; z-index: 2;
    object-fit: cover; object-position: center 74%;
    -webkit-mask-image: linear-gradient(180deg, transparent 0%, black 22%);
    mask-image: linear-gradient(180deg, transparent 0%, black 22%);
  }}
  .inset-photo {{
    position: absolute; top: 112px; left: 32px; width: 225px; height: 245px; z-index: 3;
    object-fit: cover; border: 2px solid #E83E1E; box-shadow: 0 12px 28px rgba(18,20,23,0.22);
  }}
  .center-badge {{
    position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%); z-index: 30;
    background: #FFFFFF; border-radius: 50%; width: 110px; height: 110px; padding: 8px;
    box-shadow: 0 12px 40px rgba(18,20,23,0.55); border: 4px solid #E83E1E;
    display: flex; align-items: center; justify-content: center;
  }}
  .center-badge img {{ width: 100%; height: 100%; object-fit: contain; }}
</style>
<div class="grid-bento">
  <div class="tile t-dark" style="padding-bottom: 64px;">
    <img class="tile-bg" style="opacity:0.65; object-position: center 42%;" src="data:image/jpeg;base64,{a['d_storefront']}" />
    <div class="tile-vignette"></div>
    <div class="dots"></div>
    <div class="t-idx num">01/04</div>
    <div style="z-index:5;">
      <div class="t-h">المكان<br/><span class="accent">الصح</span></div>
      <div class="t-p">دمياط الجديدة — شارع القدس. واجهة وتجهيز متكامل لصيانة الزيوت والعفشة.</div>
    </div>
    <div class="corner-slash"></div>
  </div>
  <div class="tile t-light" style="justify-content: flex-start; gap: 22px;">
    <img class="seamless-bottle" src="data:image/jpeg;base64,{a['s06_comp']}" />
    <div class="dots"></div>
    <div class="t-idx num">02/04</div>
    <div style="z-index:5;">
      <div class="t-h">دقة<br/><span class="accent">الكتالوج</span></div>
      <div class="t-p">ربط مواصفة المصنّع لكل سيارة كوري، ياباني، ألماني وصيني.</div>
    </div>
  </div>
  <div class="tile t-light" style="padding-top: 56px;">
    <img class="inset-photo" src="data:image/jpeg;base64,{a['s07_brake']}" />
    <div class="dots"></div>
    <div class="t-idx num">03/04</div>
    <div style="z-index:5; max-width: 245px; margin-top: 12px;">
      <div class="t-h">قياس<br/><span class="accent">قبل الإيد</span></div>
      <div class="t-p">أجهزة <span class="num">AUTOOL</span>، قلم الفرامل، ومنظار علبة البيئة.</div>
    </div>
    <div class="corner-slash"></div>
  </div>
  <div class="tile t-dark" style="padding-top: 60px;">
    <img class="tile-bg" style="opacity:0.78; object-position: center 60%;" src="data:image/jpeg;base64,{a['s01_kia']}" />
    <div class="tile-vignette"></div>
    <div class="dots"></div>
    <div class="t-idx num">04/04</div>
    <div style="z-index:5;">
      <div class="t-h">شغالين<br/><span class="amber num">24 ساعة</span></div>
      <div class="t-p">بإشراف م. محمد سلامة<br/>هاتف وواتساب: <span class="amber num">01010659865</span></div>
    </div>
  </div>
</div>
<div class="center-badge"><img src="data:image/png;base64,{logos['round']}" /></div>
"""
    return _wrap(fonts, body)


BUILDERS = [
    ("Post_01_ComingSoon_DiagonalHero.png", post_01_coming_soon_studio),
    ("Post_02_CashDiscounts_EnginePour.png", post_02_cash_discounts_pour),
    ("Post_03_TenFreeGifts_WorkshopPoster.png", post_03_ten_free_gifts),
    ("Post_04_WinterSuspension_Spotlight.png", post_04_winter_suspension),
    ("Post_05_DiagnosticSuite_WarningGlow.png", post_05_diagnostic_warning_glow),
    ("Post_06_CatalogVsGuess_SplitComparison.png", post_06_catalog_vs_guess),
    ("Post_07_BrakeMoisture_SilentDanger.png", post_07_brake_moisture),
    ("Post_08_GlobalBrands_WetFloorShelf.png", post_08_global_oils_gallery),
    ("Post_09_TransmissionScience_AUTOOL.png", post_09_transmission_science),
    ("Post_10_Manifesto_BentoGrid_24h.png", post_10_bento_manifesto),
]


def main() -> int:
    resource_governor.govern_runtime(max_threads=3)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    fonts = {
        "alexandria": _b64(FONTS / "Alexandria.ttf"),
        "plex_bold": _b64(FONTS / "IBMPlexSansArabic-Bold.ttf"),
        "plex_med": _b64(FONTS / "IBMPlexSansArabic-Medium.ttf"),
        "plex_reg": _b64(FONTS / "IBMPlexSansArabic-Regular.ttf"),
        "lalezar": _b64(FONTS / "Lalezar-Regular.ttf"),
    }
    logos = {
        "wide": _b64(LOGO_WIDE),
        "round": _b64(LOGO_ROUND),
    }
    assets = {
        "s01_kia": _b64(NANO / "studio_01_kia_hero.jpg"),
        "s02_pour": _b64(NANO / "studio_02_oil_pour.jpg"),
        "s03_eng": _b64(NANO / "studio_03_engineer_bay.jpg"),
        "s04_lift": _b64(NANO / "studio_04_seltos_real_bay.jpg"),
        "s04_spray": _b64(NANO / "studio_04_9963_spray_cutout.png"),
        "s05_autool": _b64(NANO / "studio_05_autool_hero.jpg"),
        "s06_comp": _b64(NANO / "studio_06_catalog_comparison.jpg"),
        "s07_brake": _b64(NANO / "studio_07_brake_pen.jpg"),
        "d_storefront": _b64(RAW_JPG / "IMG_4057.jpg"),
        "d_mobil": _b64(RAW_JPG / "IMG_4014.jpg"),
        "d_mannol": _b64(RAW_JPG / "IMG_4008.jpg"),
        "d_shell": _b64(RAW_JPG / "IMG_4017.jpg"),
        "d_atf": _b64(RAW_JPG / "IMG_4012.jpg"),
        "autool0": _b64(STILLS / "autool_0_settled.jpg"),
    }

    outputs: list[str] = []
    text_dump: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1350})
        for filename, fn in BUILDERS:
            html = fn(fonts, logos, assets)
            page.set_content(html, wait_until="load")
            page.wait_for_timeout(120)
            out_path = OUT_DIR / filename
            page.screenshot(path=str(out_path), type="png")
            outputs.append(str(out_path))
            txt = page.inner_text("body")
            text_dump.append(f"=== {filename} ===\n{txt}\n")
        browser.close()

    COPY_CHECK_FILE.write_text("\n".join(text_dump), encoding="utf-8")

    cols, rows = 5, 2
    tw, th = 324, 405
    sheet = Image.new("RGB", (cols * tw, rows * th), (18, 20, 23))
    for idx, p_str in enumerate(outputs):
        im = Image.open(p_str).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(im, ((idx % cols) * tw, (idx // cols) * th))
    sheet_path = OUT_DIR / "ALL_10_POSTS_CONTACT_SHEET.jpg"
    sheet.save(sheet_path, quality=92)

    print(json.dumps({"rendered_count": len(outputs), "contact_sheet": str(sheet_path), "posts": outputs}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
