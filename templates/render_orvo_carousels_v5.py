#!/usr/bin/env python3
"""Render 4 complete ORVO-adapted 4:5 Instagram Carousels (16 PNG slides @ 1080x1350)
using Zero-Blur Gemini AI-Edited RP photos + sharp Real-ESRGAN plates in RP.'s 2-color identity.
"""
from __future__ import annotations

import base64
import pathlib
import subprocess
import sys
from typing import Callable

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(r"d:\Dev WORK\المهندس اكسبريس")
TEMPLATES_DIR = ROOT / "08_Templates"
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

import asset_enhancer  # noqa: E402

OUT_ROOT = ROOT / "04_Rendered" / "carousels_v5"
GEM_DIR = OUT_ROOT / "_gemini_enhanced"
SHARP_DIR = OUT_ROOT / "_sharp_inputs"
ENH_DIR = OUT_ROOT / "_enhanced_inputs"
SHARP_DIR.mkdir(parents=True, exist_ok=True)

GRAIN_SVG = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' width='240' height='240'>"
    "<filter id='n'><feTurbulence type='fractalNoise' baseFrequency='0.82' numOctaves='3' stitchTiles='stitch'/></filter>"
    "<rect width='240' height='240' filter='url(%23n)' opacity='0.04'/></svg>"
)


def data_uri(path: pathlib.Path, mime: str | None = None) -> str:
    if mime is None:
        ext = path.suffix.lower()
        mime = "image/png" if ext == ".png" else "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


def fonts_css() -> str:
    fdir = ROOT / "00_Brand" / "fonts"
    return f"""
    @font-face {{ font-family: 'Alexandria'; src: url('{fdir.joinpath("Alexandria.ttf").as_uri()}'); font-weight: 100 900; }}
    @font-face {{ font-family: 'Cairo'; src: url('{fdir.joinpath("Cairo.ttf").as_uri()}'); font-weight: 200 900; }}
    @font-face {{ font-family: 'Lalezar'; src: url('{fdir.joinpath("Lalezar-Regular.ttf").as_uri()}'); }}
    @font-face {{ font-family: 'IBM'; src: url('{fdir.joinpath("IBMPlexSansArabic-Bold.ttf").as_uri()}'); font-weight: 700; }}
    @font-face {{ font-family: 'IBMReg'; src: url('{fdir.joinpath("IBMPlexSansArabic-Regular.ttf").as_uri()}'); font-weight: 400; }}
    """


def ltr(text: str) -> str:
    return f'<span style="direction:ltr;unicode-bidi:isolate;display:inline-block;">{text}</span>'


def prepare_crisp_assets() -> dict[str, pathlib.Path]:
    """Use crisp Gemini AI-retouched images first + zero-blur Real-ESRGAN for remaining frames."""
    out: dict[str, pathlib.Path] = {
        # Gemini AI-edited architectural & editorial hero photos (zero blur, luxury relit)
        "portal_pro": GEM_DIR / "portal_arch_pro.jpg",
        "booths_pro": GEM_DIR / "cafe_booths_pro.jpg",
        "coffee_pov_pro": GEM_DIR / "coffee_day_cup_pro.jpg",
        "lava_studio_pro": GEM_DIR / "lava_cake_studio_pro.jpg",
        "ps5_pro": GEM_DIR / "ps5_arena_pro.jpg",
        "xbox_pro": GEM_DIR / "xbox_lounge_pro.jpg",
        "croissant_pro": GEM_DIR / "croissant_coffee_pro.jpg",
        "vip_pro": GEM_DIR / "vip_lounge_pro.jpg",
        # Clean cutouts & logos
        "cup_fg": ROOT / "03_Production/hyperframes/pro_02_winter_cafe_split/assets/cup_fg.png",
        "seat_fg": ROOT / "03_Production/hyperframes/pro_01_drift_portal/assets/seat_fg.png",
        "logo_w": ROOT / "00_Brand/logo/logo_white_transparent.png",
    }

    # Reuse existing sharp ESRGAN output if present
    cached_ps = ENH_DIR / "c1_ps_goal_sharp_esrgan.png"
    if cached_ps.exists():
        out["ps_goal_sharp"] = cached_ps

    sharp_jobs: list[tuple[str, pathlib.Path]] = [
        ("ps_goal_sharp", ROOT / "03_Production/post_assets/01_ps_celebration_goal.png"),
        ("dual_rigs_sharp", ROOT / "03_Production/post_assets/15_drift_dual_rigs.png"),
        ("drift_3scr_sharp", ROOT / "03_Production/post_assets/13_drift_3screen_rig.png"),
        ("cockpit_sharp", ROOT / "03_Production/post_assets/14_drift_cockpit_dash.png"),
        ("laptop_sharp", ROOT / "03_Production/post_assets/07_cafe_laptop_latte.png"),
        ("bar_wall_sharp", ROOT / "02_Raw_Footage/photo_10_2026-12-02_00-26-12.jpg"),
        ("cozy_cups_sharp", ROOT / "03_Production/post_assets/11_dessert_rp_cups_table.png"),
        ("espresso_sharp", ROOT / "03_Production/post_assets/09_espresso_crystal_drop.png"),
        ("table_spread_sharp", ROOT / "02_Raw_Footage/photo_28_2026-12-02_00-26-13.jpg"),
        ("guys_ctrl_sharp", ROOT / "03_Production/post_assets/03_ps_guys_controllers.png"),
    ]

    for key, src in sharp_jobs:
        if key in out and out[key].exists():
            continue
        dst = SHARP_DIR / f"{key}.png"
        if not (dst.exists() and dst.stat().st_size > 10_000):
            print(f"[SHARP-ESRGAN] {key} <- {src.name}")
            asset_enhancer.esrgan_upscale_image(src, dst, scale=2)
        out[key] = dst

    for k, p in out.items():
        if not p.exists():
            raise FileNotFoundError(f"Missing required asset '{k}': {p}")
    return out


def base_doc(body: str, extra_css: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head><meta charset="utf-8"><style>
{fonts_css()}
* {{ margin: 0; padding: 0; box-sizing: border-box; }}
body {{
  width: 1080px; height: 1350px; overflow: hidden;
  background: #11090B; color: #FFFFFF; position: relative;
  font-family: 'Alexandria', 'Cairo', sans-serif;
}}
.grain {{
  position: absolute; inset: 0; background: url("{GRAIN_SVG}");
  mix-blend-mode: overlay; pointer-events: none; z-index: 40;
}}
.top-header {{
  position: absolute; top: 56px; left: 68px; right: 68px;
  display: flex; align-items: center; justify-content: space-between;
  direction: ltr; z-index: 35;
}}
.top-header img.logo {{
  width: 82px; height: auto;
  filter: drop-shadow(0 6px 18px rgba(0,0,0,0.65));
}}
.slide-counter {{
  font-family: 'Alexandria', sans-serif; font-weight: 700;
  font-size: 19px; letter-spacing: 3.5px; color: #F3F5F8; opacity: 0.92;
  text-shadow: 0 2px 12px rgba(0,0,0,0.75);
}}
.slide-counter span {{ color: #B43443; }}
.hairline {{ width: 132px; height: 3px; background: #9E2A38; }}
{extra_css}
</style></head>
<body>
  {body}
  <div class="grain"></div>
</body></html>"""


def render_carousel_1(a: dict[str, pathlib.Path]) -> list[tuple[str, str]]:
    """C1_Manifesto_RelaxPlay — ORVO Origin Manifesto & R+P Identity."""
    logo = data_uri(a["logo_w"])
    p_portal = data_uri(a["portal_pro"])
    p_booths = data_uri(a["booths_pro"])
    p_dual = data_uri(a["dual_rigs_sharp"])
    p_goal = data_uri(a["ps_goal_sharp"])
    p_bar = data_uri(a["bar_wall_sharp"])

    s1 = base_doc(
        f"""
        <div class="bg-soft"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>01</span> / 04 · SWIPE →</div>
        </div>
        <div class="inset-frame">
          <img src="{p_portal}" alt="RP Portal" />
          <div class="frame-scrim"></div>
          <div class="frame-tag">NEW DAMIETTA · OPEN 24/7</div>
        </div>
        <div class="copy">
          <div class="kicker">FOUR EXPERIENCES · ONE PLACE</div>
          <div class="hero">{ltr('R')} للروقان <span class="dot">·</span> {ltr('P')} للتحدي</div>
          <div class="sub">مكان واحد… بتدخل منه لأربع عوالم على مزاجك.</div>
        </div>
        """,
        """
        .bg-soft { position:absolute; inset:0; background:radial-gradient(circle at 50% 35%, #2A0E12 0%, #11090B 74%); }
        .inset-frame {
          position:absolute; left:84px; right:84px; top:164px; height:760px;
          border:3px solid #9E2A38; background:#160D0F; overflow:hidden;
          box-shadow: 0 36px 80px rgba(0,0,0,0.75);
        }
        .inset-frame img { width:100%; height:100%; object-fit:cover; object-position:center 42%; }
        .frame-scrim {
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.0) 58%, rgba(17,9,11,0.72) 100%);
        }
        .frame-tag {
          position:absolute; left:28px; bottom:24px; font-family:'Alexandria',sans-serif;
          font-weight:700; font-size:17px; letter-spacing:3.5px; color:#F3F5F8; opacity:0.9; direction:ltr;
        }
        .copy { position:absolute; left:84px; right:84px; bottom:84px; text-align:right; z-index:20; }
        .kicker {
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:4.5px; color:#B43443; direction:ltr; display:inline-block; margin-bottom:14px;
        }
        .hero { font-family:'Cairo',sans-serif; font-weight:900; font-size:74px; line-height:1.18; color:#FFFFFF; margin-bottom:16px; }
        .hero .dot { color:#B43443; }
        .sub { font-family:'IBMReg',sans-serif; font-size:32px; color:#F3F5F8; opacity:0.88; line-height:1.45; }
        """,
    )

    s2 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="ghost-letter">R</div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>02</span> / 04 · R IS FOR RELAX</div>
        </div>
        <div class="copy">
          <div class="en-sub">COFFEE · FOCUS · LOUNGE</div>
          <div class="hero">أول حرف… يعني روقانك.</div>
          <div class="hairline" style="margin:22px 0 22px auto;"></div>
          <div class="triad">قهوة تظبّطك<span>.</span> قعدة تريحك<span>.</span><br>ومكان يبعدك عن الدوشة<span>.</span></div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_booths}') center 48%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0.0) 32%, rgba(17,9,11,0.0) 54%, rgba(17,9,11,0.90) 80%, #11090B 100%);
        }}
        .ghost-letter {{
          position:absolute; left:52px; bottom:330px; font-family:'Alexandria',sans-serif;
          font-weight:900; font-size:360px; line-height:0.8; color:#B43443; opacity:0.22; z-index:5; pointer-events:none;
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:84px; text-align:right; z-index:20; }}
        .en-sub {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px; letter-spacing:5px;
          color:#B43443; direction:ltr; display:inline-block; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:66px; line-height:1.22; color:#FFFFFF; }}
        .triad {{ font-family:'IBM',sans-serif; font-size:36px; line-height:1.52; color:#F3F5F8; }}
        .triad span {{ color:#B43443; }}
        """,
    )

    s3 = base_doc(
        f"""
        <div class="top-photo"></div>
        <div class="bot-photo"></div>
        <div class="seam"></div>
        <div class="center-mark">{ltr('P · PLAY')}</div>
        <div class="top-scrim"></div>
        <div class="bot-scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>03</span> / 04 · P IS FOR PLAY</div>
        </div>
        <div class="copy">
          <div class="hero">وتاني حرف… يولّع تحديك.</div>
          <div class="triad">ماتش مع صحابك<span>…</span> وتجربة قيادة افتراضية على أصولها<span>.</span></div>
        </div>
        """,
        f"""
        .top-photo {{
          position:absolute; left:0; right:0; top:0; height:640px;
          background:url('{p_dual}') center 46%/cover no-repeat;
        }}
        .bot-photo {{
          position:absolute; left:0; right:0; bottom:0; height:710px;
          background:url('{p_goal}') center 74%/cover no-repeat;
        }}
        .seam {{ position:absolute; left:0; right:0; top:638px; height:3px; background:#9E2A38; z-index:12; }}
        .center-mark {{
          position:absolute; right:72px; top:576px; padding-right:16px;
          border-right:4px solid #B43443; font-family:'Alexandria',sans-serif;
          font-weight:800; font-size:22px; letter-spacing:4px; color:#FFFFFF; z-index:18;
          text-shadow:0 4px 18px rgba(0,0,0,0.9);
        }}
        .top-scrim {{
          position:absolute; left:0; right:0; top:0; height:220px;
          background:linear-gradient(180deg, rgba(17,9,11,0.72) 0%, rgba(17,9,11,0) 100%); z-index:10;
        }}
        .bot-scrim {{
          position:absolute; left:0; right:0; bottom:0; height:360px;
          background:linear-gradient(180deg, rgba(17,9,11,0) 0%, rgba(17,9,11,0.92) 64%, #11090B 100%); z-index:10;
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:78px; text-align:right; z-index:22; }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:62px; line-height:1.22; color:#FFFFFF; margin-bottom:12px; }}
        .triad {{ font-family:'IBM',sans-serif; font-size:34px; line-height:1.48; color:#F3F5F8; }}
        .triad span {{ color:#B43443; }}
        """,
    )

    s4 = base_doc(
        f"""
        <div class="bg-photo"></div>
        <div class="tint"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>04</span> / 04 · THE CLUB</div>
        </div>
        <div class="center-stack">
          <div class="big-24">{ltr('24 / 7')}</div>
          <div class="headline">مكان واحد… بمليون مود</div>
          <div class="hairline" style="margin:28px auto;"></div>
          <div class="rhyme">اللي يدخل {ltr('RP.')} الصبح يشتغل…<br>يرجعلها بالليل يلعب ويفصل.</div>
        </div>
        <div class="footer">دمياط الجديدة · شارع البشبيشي · فوق مطعم الشبكي · {ltr('01554000312')}</div>
        """,
        f"""
        .bg-photo {{ position:absolute; inset:0; background:url('{p_bar}') center/cover no-repeat; opacity:0.24; }}
        .tint {{
          position:absolute; inset:0;
          background:radial-gradient(circle at 50% 42%, rgba(80,28,32,0.72) 0%, rgba(17,9,11,0.90) 72%, #11090B 100%);
        }}
        .center-stack {{
          position:absolute; left:76px; right:76px; top:50%; transform:translateY(-48%);
          text-align:center; z-index:20;
        }}
        .big-24 {{
          font-family:'Alexandria',sans-serif; font-weight:900; font-size:164px; line-height:0.95;
          letter-spacing:-4px; color:#FFFFFF; margin-bottom:18px;
        }}
        .headline {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:66px; color:#FFFFFF; line-height:1.2; }}
        .rhyme {{ font-family:'IBM',sans-serif; font-size:34px; line-height:1.6; color:#F3F5F8; }}
        .footer {{
          position:absolute; left:68px; right:68px; bottom:74px; text-align:center;
          font-family:'IBMReg',sans-serif; font-size:23px; color:#F3F5F8; opacity:0.88; z-index:20;
        }}
        """,
    )
    return [("01_cover.png", s1), ("02_relax.png", s2), ("03_play.png", s3), ("04_closing.png", s4)]


def render_carousel_2(a: dict[str, pathlib.Path]) -> list[tuple[str, str]]:
    """C2_WinterOrder_Guide — Zero pasted cutouts, zero tilted snapshots; Green-Arrow standard across all 4 slides."""
    logo = data_uri(a["logo_w"])
    p_cozy_cups = data_uri(a["cozy_cups_sharp"])
    p_espresso = data_uri(a["espresso_sharp"])
    p_lava_studio = data_uri(a["lava_studio_pro"])
    p_spread = data_uri(a["table_spread_sharp"])

    s1 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>01</span> / 04 · GUIDE →</div>
        </div>
        <div class="copy">
          <div class="kicker">WHAT TO ORDER AT RP.</div>
          <div class="hero">تطلب إيه في شتا {ltr('RP.')}؟</div>
          <div class="hairline" style="margin:20px 0 16px auto;"></div>
          <div class="sub">من أول فنجان يظبّط يومك… لآخر حتة شوكولاتة تكمّل قعدتك.</div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_cozy_cups}') center 58%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0) 28%, rgba(17,9,11,0) 56%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:80px; text-align:right; z-index:20; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:5px; color:#B43443; direction:ltr; display:inline-block; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:64px; line-height:1.2; color:#FFFFFF; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:30px; line-height:1.45; color:#F3F5F8; opacity:0.92; }}
        """,
    )

    s2 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>02</span> / 04 · MORNING PICK</div>
        </div>
        <div class="hero-top">{ltr('ESPRESSO')}</div>
        <div class="copy">
          <div class="kicker">{ltr('HOT POUR · WINTER MOOD')}</div>
          <div class="hero">سخونة في الكوب… وروقان على مزاجك</div>
          <div class="sub">اسبريسو مظبوط<span>.</span> فوم دافي<span>.</span> وتركيز يكمل معاك اليوم<span>.</span></div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_espresso}') center 44%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.58) 0%, rgba(17,9,11,0) 30%, rgba(17,9,11,0) 60%, rgba(17,9,11,0.94) 82%, #11090B 100%);
        }}
        .hero-top {{
          position:absolute; left:68px; right:68px; top:136px; text-align:center;
          font-family:'Alexandria',sans-serif; font-weight:900; font-size:112px; line-height:0.92;
          letter-spacing:4px; color:#FFFFFF; opacity:0.94; z-index:12;
          text-shadow:0 10px 30px rgba(17,9,11,0.65);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:78px; text-align:center; z-index:22; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:800; font-size:22px;
          letter-spacing:5px; color:#B43443; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:52px; color:#FFFFFF; margin-bottom:10px; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:29px; color:#F3F5F8; opacity:0.92; }}
        .sub span {{ color:#B43443; }}
        """,
    )

    s3 = base_doc(
        f"""
        <div class="studio-photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>03</span> / 04 · SWEET CRAVING</div>
        </div>
        <div class="behind-word">تيرامود</div>
        <div class="copy">
          <div class="kicker">{ltr('MOLTEN & TIRAMOOD')}</div>
          <div class="hero">حلو الشتا عندنا ليه طعم تاني</div>
          <div class="sub">تيراميسو ناعم… مولتن دافي… وقهوة معمولة على الهادي.</div>
        </div>
        """,
        f"""
        .studio-photo {{
          position:absolute; inset:0; background:url('{p_lava_studio}') center 56%/cover no-repeat;
        }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.38) 0%, rgba(17,9,11,0) 28%, rgba(17,9,11,0) 64%, rgba(17,9,11,0.94) 84%, #11090B 100%);
        }}
        .behind-word {{
          position:absolute; left:0; right:0; top:140px; text-align:center;
          font-family:'Lalezar',sans-serif; font-size:210px; line-height:0.9;
          color:#F3F5F8; opacity:0.96; z-index:8;
          text-shadow:0 12px 34px rgba(17,9,11,0.65);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:74px; text-align:center; z-index:20; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:900; font-size:34px;
          letter-spacing:4px; color:#B43443; margin-bottom:8px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:54px; color:#FFFFFF; margin-bottom:10px; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:29px; color:#F3F5F8; opacity:0.92; }}
        """,
    )

    s4 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>04</span> / 04 · OPEN 24 HOURS</div>
        </div>
        <div class="copy">
          <div class="en-tag">{ltr('WINTER SEASON · RP.')}</div>
          <div class="hero">برد الشتا محتاج قعدة دافية</div>
          <div class="hairline" style="margin:20px 0 18px auto;"></div>
          <div class="sub">كوبايتك مستنياك 24 ساعة في دمياط الجديدة · شارع البشبيشي · {ltr('01554000312')}</div>
        </div>
        """,
        f"""
        .photo {{
          position:absolute; inset:0; background:url('{p_spread}') center 74%/cover no-repeat;
        }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0) 30%, rgba(17,9,11,0) 54%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:80px; text-align:right; z-index:20; }}
        .en-tag {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:21px;
          letter-spacing:4.5px; color:#B43443; margin-bottom:12px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:66px; line-height:1.2; color:#FFFFFF; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:28px; line-height:1.5; color:#F3F5F8; opacity:0.9; }}
        """,
    )
    return [("01_cover.png", s1), ("02_espresso.png", s2), ("03_tiramood.png", s3), ("04_winter_cta.png", s4)]


def render_carousel_3(a: dict[str, pathlib.Path]) -> list[tuple[str, str]]:
    """C3_DriftBeforeMatch — Sharp Hardware + Gemini AI Relit PS5 & Xbox Lounges."""
    logo = data_uri(a["logo_w"])
    p_drift_bg = data_uri(a["drift_3scr_sharp"])
    p_seat_fg = data_uri(a["seat_fg"])
    p_cockpit = data_uri(a["cockpit_sharp"])
    p_ps5 = data_uri(a["ps5_pro"])
    p_guys = data_uri(a["guys_ctrl_sharp"])

    s1 = base_doc(
        f"""
        <div class="bg-photo"></div>
        <div class="glow"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>01</span> / 04 · DRIFTMOOD →</div>
        </div>
        <div class="behind-drift">دريـفـت</div>
        <div class="bot-scrim"></div>
        <div class="copy">
          <div class="kicker">{ltr('BEFORE THE MATCH · 01 / 04')}</div>
          <div class="hero">سخّن إيدك الأول… قبل ما تدخل الماتش</div>
        </div>
        """,
        f"""
        .bg-photo {{ position:absolute; inset:0; background:url('{p_drift_bg}') center/cover no-repeat; }}
        .glow {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0.0) 35%, rgba(17,9,11,0.0) 60%, rgba(17,9,11,0.92) 85%, #11090B 100%);
        }}
        .behind-drift {{
          position:absolute; left:0; right:0; top:136px; text-align:center;
          font-family:'Lalezar',sans-serif; font-size:230px; line-height:0.88;
          color:#FFFFFF; opacity:0.96; z-index:6;
          text-shadow:0 12px 36px rgba(17,9,11,0.78);
        }}
        .bot-scrim {{
          position:absolute; left:0; right:0; bottom:0; height:380px;
          background:linear-gradient(180deg, rgba(17,9,11,0) 0%, rgba(17,9,11,0.94) 68%, #11090B 100%); z-index:15;
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:84px; text-align:right; z-index:22; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:21px;
          letter-spacing:4px; color:#B43443; margin-bottom:12px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:64px; line-height:1.2; color:#FFFFFF; }}
        """,
    )

    s2 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="step-num">01</div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>02</span> / 04 · STEP ONE</div>
        </div>
        <div class="copy">
          <div class="kicker">VIRTUAL RACING EXPERIENCE</div>
          <div class="hero">اركب الكوكبيت وافصل عن الواقع</div>
          <div class="hairline" style="margin:18px 0 18px auto;"></div>
          <div class="sub">دركسيون وتجربة قيادة افتراضية تعيشك جو السباق من أول ثانية.</div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_cockpit}') center/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0) 32%, rgba(17,9,11,0) 56%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .step-num {{
          position:absolute; right:64px; top:146px; font-family:'Alexandria',sans-serif;
          font-weight:900; font-size:186px; line-height:0.85; color:#FFFFFF; opacity:0.20; z-index:8;
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:82px; text-align:right; z-index:20; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:4.5px; color:#B43443; direction:ltr; display:inline-block; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:60px; line-height:1.2; color:#FFFFFF; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:32px; line-height:1.48; color:#F3F5F8; }}
        """,
    )

    s3 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="step-num">02</div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>03</span> / 04 · STEP TWO</div>
        </div>
        <div class="copy">
          <div class="kicker">CONSOLE ARENA · RP.</div>
          <div class="hero">وبعد السباق… افتح التحدي</div>
          <div class="hairline" style="margin:18px 0 18px auto;"></div>
          <div class="sub">ماتش {ltr('PS5')} مع صحابك بطعم تاني لما تبدأ بأدرينالين السباق.</div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_ps5}') center 42%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0) 32%, rgba(17,9,11,0) 58%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .step-num {{
          position:absolute; right:64px; top:146px; font-family:'Alexandria',sans-serif;
          font-weight:900; font-size:186px; line-height:0.85; color:#FFFFFF; opacity:0.20; z-index:8;
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:82px; text-align:right; z-index:20; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:4.5px; color:#B43443; direction:ltr; display:inline-block; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:62px; line-height:1.2; color:#FFFFFF; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:32px; line-height:1.48; color:#F3F5F8; }}
        """,
    )

    s4 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>04</span> / 04 · ALL NIGHT</div>
        </div>
        <div class="copy">
          <div class="en-tag">{ltr('READY TO PLAY · 24 / 7')}</div>
          <div class="hero">من السباق للتحدي…<br>الليلة في {ltr('RP.')} ما بتخلصش.</div>
          <div class="hairline" style="margin:20px 0 18px auto;"></div>
          <div class="sub">دمياط الجديدة · شارع البشبيشي · {ltr('01554000312')}</div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_guys}') center 20%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.52) 0%, rgba(17,9,11,0) 28%, rgba(17,9,11,0) 56%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:80px; text-align:right; z-index:20; }}
        .en-tag {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:21px;
          letter-spacing:4.5px; color:#B43443; margin-bottom:12px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:60px; line-height:1.25; color:#FFFFFF; }}
        .sub {{ font-family:'IBMReg',sans-serif; font-size:26px; color:#F3F5F8; opacity:0.88; }}
        """,
    )
    return [("01_cover.png", s1), ("02_cockpit.png", s2), ("03_ps5.png", s3), ("04_night_cta.png", s4)]


def render_carousel_4(a: dict[str, pathlib.Path]) -> list[tuple[str, str]]:
    """C4_WhyRP_SplitDayNight — ORVO Split-Screen + Gemini AI Retouched Interior & Food."""
    logo = data_uri(a["logo_w"])
    p_morn = data_uri(a["laptop_sharp"])
    p_night = data_uri(a["drift_3scr_sharp"])
    p_crois = data_uri(a["croissant_pro"])
    p_vip = data_uri(a["vip_pro"])
    p_arch = data_uri(a["portal_pro"])

    s1 = base_doc(
        f"""
        <div class="half-right"></div>
        <div class="half-left"></div>
        <div class="split-line"></div>
        <div class="top-scrim"></div>
        <div class="bot-scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>01</span> / 04 · 24/7 CLUB →</div>
        </div>
        <div class="label-right">MORNING · FOCUS</div>
        <div class="label-left">NIGHT · ADRENALINE</div>
        <div class="copy">
          <div class="kicker">WHY PEOPLE COME TO RP.</div>
          <div class="hero">ليه بتيجي الصبح؟<br><span>وليه بتسهر بالليل؟</span></div>
        </div>
        """,
        f"""
        .half-right {{
          position:absolute; right:0; top:0; bottom:0; width:540px;
          background:url('{p_morn}') center/cover no-repeat;
        }}
        .half-left {{
          position:absolute; left:0; top:0; bottom:0; width:540px;
          background:url('{p_night}') center/cover no-repeat;
        }}
        .split-line {{ position:absolute; left:538px; top:0; bottom:0; width:4px; background:#FFFFFF; opacity:0.88; z-index:12; }}
        .top-scrim {{
          position:absolute; left:0; right:0; top:0; height:220px;
          background:linear-gradient(180deg, rgba(17,9,11,0.75) 0%, rgba(17,9,11,0) 100%); z-index:10;
        }}
        .bot-scrim {{
          position:absolute; left:0; right:0; bottom:0; height:420px;
          background:linear-gradient(180deg, rgba(17,9,11,0) 0%, rgba(17,9,11,0.94) 60%, #11090B 100%); z-index:14;
        }}
        .label-right {{
          position:absolute; right:48px; top:162px; font-family:'Alexandria',sans-serif;
          font-weight:800; font-size:19px; letter-spacing:3.5px; color:#FFFFFF;
          text-shadow:0 4px 16px rgba(0,0,0,0.85); z-index:18; direction:ltr;
        }}
        .label-left {{
          position:absolute; left:48px; top:162px; font-family:'Alexandria',sans-serif;
          font-weight:800; font-size:19px; letter-spacing:3.5px; color:#B43443;
          text-shadow:0 4px 16px rgba(0,0,0,0.9); z-index:18; direction:ltr;
        }}
        .copy {{ position:absolute; left:68px; right:68px; bottom:84px; text-align:center; z-index:22; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:5px; color:#B43443; direction:ltr; margin-bottom:12px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:68px; line-height:1.25; color:#FFFFFF; }}
        .hero span {{ color:#F3F5F8; opacity:0.9; }}
        """,
    )

    s2 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>02</span> / 04 · MORNING FOCUS</div>
        </div>
        <div class="copy">
          <div class="kicker">01 · YOUR MORNING DESK</div>
          <div class="hero">فطار رايق وقهوة تفوقك قبل زحمة اليوم</div>
          <div class="hairline" style="margin:20px 0 18px auto;"></div>
          <div class="triad">لابتوبك قدامك<span>.</span> قهوتك جنبك<span>.</span> وتركيزك في السما<span>.</span></div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_crois}') center 45%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.48) 0%, rgba(17,9,11,0) 30%, rgba(17,9,11,0) 56%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:82px; text-align:right; z-index:20; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:4px; color:#B43443; direction:ltr; display:inline-block; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:58px; line-height:1.24; color:#FFFFFF; }}
        .triad {{ font-family:'IBM',sans-serif; font-size:32px; color:#F3F5F8; }}
        .triad span {{ color:#B43443; }}
        """,
    )

    s3 = base_doc(
        f"""
        <div class="photo"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>03</span> / 04 · PRIVATE LOUNGE</div>
        </div>
        <div class="copy">
          <div class="kicker">02 · YOUR PRIVATE CORNER</div>
          <div class="hero">قعدتك الخاصة… بعيد عن أي دوشة</div>
          <div class="hairline" style="margin:20px 0 18px auto;"></div>
          <div class="sub">ركن مريح ليك ولصحابك… شاي أو قهوة أو ماتش ع السريع.</div>
        </div>
        """,
        f"""
        .photo {{ position:absolute; inset:0; background:url('{p_vip}') center 48%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.48) 0%, rgba(17,9,11,0) 30%, rgba(17,9,11,0) 56%, rgba(17,9,11,0.94) 80%, #11090B 100%);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:82px; text-align:right; z-index:20; }}
        .kicker {{
          font-family:'Alexandria',sans-serif; font-weight:700; font-size:20px;
          letter-spacing:4px; color:#B43443; direction:ltr; display:inline-block; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:62px; line-height:1.22; color:#FFFFFF; }}
        .sub {{ font-family:'IBM',sans-serif; font-size:32px; color:#F3F5F8; line-height:1.48; }}
        """,
    )

    s4 = base_doc(
        f"""
        <div class="bg-arch"></div>
        <div class="scrim"></div>
        <div class="top-header">
          <img class="logo" src="{logo}" alt="RP." />
          <div class="slide-counter"><span>04</span> / 04 · NEVER CLOSING</div>
        </div>
        <div class="copy">
          <div class="en-hero">{ltr('OPEN 24 / 7')}</div>
          <div class="hero">نهار هادي لشغلك…<br>وليل يولّع تحديك</div>
          <div class="hairline" style="margin:22px 0 18px auto;"></div>
          <div class="meta">دمياط الجديدة · شارع البشبيشي · فوق مطعم الشبكي · {ltr('01554000312')}</div>
        </div>
        """,
        f"""
        .bg-arch {{ position:absolute; inset:0; background:url('{p_arch}') center 42%/cover no-repeat; }}
        .scrim {{
          position:absolute; inset:0;
          background:linear-gradient(180deg, rgba(17,9,11,0.48) 0%, rgba(17,9,11,0) 30%, rgba(17,9,11,0) 56%, rgba(17,9,11,0.95) 80%, #11090B 100%);
        }}
        .copy {{ position:absolute; left:72px; right:72px; bottom:82px; text-align:right; z-index:20; }}
        .en-hero {{
          font-family:'Alexandria',sans-serif; font-weight:900; font-size:48px;
          letter-spacing:4px; color:#B43443; margin-bottom:10px;
        }}
        .hero {{ font-family:'Cairo',sans-serif; font-weight:900; font-size:66px; line-height:1.22; color:#FFFFFF; }}
        .meta {{ font-family:'IBMReg',sans-serif; font-size:25px; color:#F3F5F8; opacity:0.88; }}
        """,
    )
    return [("01_split_cover.png", s1), ("02_morning_work.png", s2), ("03_private_lounge.png", s3), ("04_night_manifesto.png", s4)]


def stitch_sheet(slide_paths: list[pathlib.Path], out_jpg: pathlib.Path) -> None:
    inputs: list[str] = []
    for p in slide_paths:
        inputs.extend(["-i", str(p)])
    cmd = [
        "ffmpeg",
        "-y",
        *inputs,
        "-filter_complex",
        "[0:v]scale=480:600[a];[1:v]scale=480:600[b];[2:v]scale=480:600[c];[3:v]scale=480:600[d];[a][b][c][d]hstack=inputs=4",
        "-q:v",
        "2",
        str(out_jpg),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> None:
    assets = prepare_crisp_assets()

    carousels: list[tuple[str, Callable[[dict[str, pathlib.Path]], list[tuple[str, str]]]]] = [
        ("C1_Manifesto_RelaxPlay", render_carousel_1),
        ("C2_WinterOrder_Guide", render_carousel_2),
        ("C3_DriftBeforeMatch", render_carousel_3),
        ("C4_WhyRP_SplitDayNight", render_carousel_4),
    ]

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1350}, device_scale_factor=1)

        for cname, builder in carousels:
            cdir = OUT_ROOT / cname
            cdir.mkdir(parents=True, exist_ok=True)
            slides = builder(assets)
            slide_paths: list[pathlib.Path] = []
            for fname, html in slides:
                html_path = cdir / f"{pathlib.Path(fname).stem}.html"
                png_path = cdir / fname
                html_path.write_text(html, encoding="utf-8")
                page.set_content(html, wait_until="load")
                page.evaluate("() => document.fonts.ready")
                page.wait_for_timeout(120)
                page.screenshot(path=str(png_path), type="png")
                slide_paths.append(png_path)
                print(f"[RENDERED] {cname}/{fname}")

            sheet_path = OUT_ROOT / f"sheet_{cname}.jpg"
            stitch_sheet(slide_paths, sheet_path)
            print(f"[SHEET] {sheet_path.name}")

        browser.close()


if __name__ == "__main__":
    main()
