#!/usr/bin/env python3
"""Build 3x 10-second vertical Story videos (1080x1920 @ 30fps) for RP Cafe & Gaming.

Features:
- Real categorized clean footage from 02_Raw_Footage/ (indexed in Media_Catalog).
- Box-free Arabic RTL typography (FB-006) rendered via Playwright Chromium with local fonts + RP logo.
- Unified warm/crimson-friendly grade + subtle anti-banding grain.
- Passed through mix_auto_video.py for distinct CC0 music + cut-synced SFX + -15 LUFS QA.
- Generates 5-frame contact sheets for visual pixel inspection.
"""

from __future__ import annotations

import base64
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
RAW = ROOT / "02_Raw_Footage"
FONTS = ROOT / "00_Brand" / "fonts"
LOGO_WHITE = ROOT / "00_Brand" / "logo" / "logo_white_transparent.png"
OUT_DIR = ROOT / "04_Rendered" / "stories"
TMP_DIR = OUT_DIR / "_tmp"
MIXER = ROOT / "08_Templates" / "mix_auto_video.py"

STORIES = [
    {
        "slug": "RP_Story_01_NightDrift",
        "mood": "gaming",
        "hook": "جربت تسوق ٣ شاشات في RP؟",
        "sub": "صوّت: دريفت 🏁 ولا فيفا ⚽؟",
        "footer": "RP. · دمياط الجديدة · شغالين 24 ساعة",
        "clips": [
            (RAW / "IMG_9570.MOV", 0.0, 3.2),
            (RAW / "rp_reels" / "CybeCc8tS-Q.mp4", 2.0, 3.6),
            (RAW / "IMG_9678.MOV", 0.0, 3.2),
        ],
    },
    {
        "slug": "RP_Story_02_BaristaEspresso",
        "mood": "cafe",
        "hook": "القهوة اللي بتفوّقك قبل الماتش",
        "sub": "اسبريسو طازة + حلويات لحد الصبح",
        "footer": "RP. · شارع البشبيشي · فوق الشبكي",
        "clips": [
            (RAW / "rp_reels" / "DULsOJQjPXA.mp4", 2.0, 3.4),
            (RAW / "rp_reels" / "DTjUbDXDDLD.mp4", 3.0, 3.4),
            (RAW / "IMG_9634.MOV", 0.0, 3.2),
        ],
    },
    {
        "slug": "RP_Story_03_VIPHangout",
        "mood": "urban",
        "hook": "غرفتك الخاصة مع الشلة.. 24 ساعة",
        "sub": "PS5 · Xbox · شاشات كبيرة · خصوصية كاملة",
        "footer": "احجز في الـ DM · 0572068362",
        "clips": [
            (RAW / "IMG_9682.MOV", 0.0, 3.2),
            (RAW / "IMG_9590.MOV", 0.2, 3.6),
            (RAW / "IMG_9554.MOV", 0.0, 3.2),
        ],
    },
]


def b64_file(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def render_overlay_png(story: dict, out_png: Path) -> None:
    font_bold = b64_file(FONTS / "IBMPlexSansArabic-Bold.ttf")
    font_med = b64_file(FONTS / "IBMPlexSansArabic-Medium.ttf")
    font_display = b64_file(FONTS / "Lalezar-Regular.ttf")
    logo_b64 = b64_file(LOGO_WHITE)

    html = f"""<!doctype html>
<html lang="ar" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
  @font-face {{
    font-family: 'PlexBold';
    src: url(data:font/ttf;base64,{font_bold}) format('truetype');
  }}
  @font-face {{
    font-family: 'PlexMed';
    src: url(data:font/ttf;base64,{font_med}) format('truetype');
  }}
  @font-face {{
    font-family: 'Lalezar';
    src: url(data:font/ttf;base64,{font_display}) format('truetype');
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px;
    height: 1920px;
    background: transparent;
    overflow: hidden;
    font-family: 'PlexBold', sans-serif;
    color: #FFFFFF;
  }}
  .top-grad {{
    position: absolute;
    top: 0; left: 0; right: 0; height: 560px;
    background: linear-gradient(180deg, rgba(17,9,11,0.78) 0%, rgba(17,9,11,0.35) 55%, rgba(17,9,11,0) 100%);
  }}
  .bot-grad {{
    position: absolute;
    bottom: 0; left: 0; right: 0; height: 640px;
    background: linear-gradient(0deg, rgba(17,9,11,0.85) 0%, rgba(17,9,11,0.42) 55%, rgba(17,9,11,0) 100%);
  }}
  .top-zone {{
    position: absolute;
    top: 185px;
    left: 72px;
    right: 72px;
    text-align: center;
  }}
  .brand-row {{
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 16px;
    margin-bottom: 24px;
  }}
  .brand-row img {{
    height: 44px;
    filter: drop-shadow(0 4px 12px rgba(0,0,0,0.65));
  }}
  .brand-tag {{
    font-family: 'PlexMed', sans-serif;
    font-size: 24px;
    letter-spacing: 2px;
    color: #F5EDE4;
    text-shadow: 0 3px 12px rgba(0,0,0,0.8);
  }}
  .hook {{
    font-family: 'Lalezar', 'PlexBold', sans-serif;
    font-size: 74px;
    line-height: 1.18;
    color: #FFFFFF;
    text-shadow: 0 6px 24px rgba(0,0,0,0.88), 0 2px 6px rgba(80,28,32,0.75);
  }}
  .bot-zone {{
    position: absolute;
    bottom: 290px;
    left: 72px;
    right: 72px;
    text-align: center;
  }}
  .hairline {{
    width: 240px;
    height: 2px;
    margin: 0 auto 22px auto;
    background: linear-gradient(90deg, rgba(255,255,255,0), rgba(245,237,228,0.8), rgba(255,255,255,0));
  }}
  .sub {{
    font-family: 'PlexBold', sans-serif;
    font-size: 40px;
    line-height: 1.35;
    color: #F5EDE4;
    text-shadow: 0 4px 18px rgba(0,0,0,0.9);
    margin-bottom: 18px;
  }}
  .footer {{
    font-family: 'PlexMed', sans-serif;
    font-size: 28px;
    color: rgba(245,237,228,0.92);
    text-shadow: 0 3px 14px rgba(0,0,0,0.9);
  }}
</style>
</head>
<body>
  <div class="top-grad"></div>
  <div class="bot-grad"></div>
  <div class="top-zone">
    <div class="brand-row">
      <img src="data:image/png;base64,{logo_b64}" alt="RP" />
      <span class="brand-tag">RELAX &amp; PLAY · 24/7</span>
    </div>
    <div class="hook">{story['hook']}</div>
  </div>
  <div class="bot-zone">
    <div class="hairline"></div>
    <div class="sub">{story['sub']}</div>
    <div class="footer">{story['footer']}</div>
  </div>
</body>
</html>"""
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        page.set_content(html, wait_until="load")
        page.wait_for_timeout(150)
        page.screenshot(path=str(out_png), omit_background=True)
        browser.close()


def make_contact_sheet(video_path: Path, out_sheet: Path) -> None:
    thumbs: list[Image.Image] = []
    for idx, ts in enumerate([0.8, 3.4, 5.2, 7.2, 9.2], start=1):
        fp = TMP_DIR / f"{video_path.stem}_f{idx}.jpg"
        run(["ffmpeg", "-y", "-ss", str(ts), "-i", str(video_path), "-frames:v", "1", "-q:v", "2", str(fp)])
        with Image.open(fp) as im:
            thumbs.append(im.convert("RGB").resize((324, 576)))
    sheet = Image.new("RGB", (324 * 5, 576), (17, 9, 11))
    for i, im in enumerate(thumbs):
        sheet.paste(im, (i * 324, 0))
    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_sheet, quality=92)


def build_story(story: dict) -> dict:
    slug = story["slug"]
    overlay_png = TMP_DIR / f"{slug}_overlay.png"
    render_overlay_png(story, overlay_png)

    # Build silent 10.0s composited video
    visual_mp4 = TMP_DIR / f"{slug}_visual.mp4"
    inputs: list[str] = []
    filter_parts: list[str] = []
    for i, (clip_path, start_s, dur_s) in enumerate(story["clips"]):
        if not clip_path.exists():
            raise FileNotFoundError(f"Missing clip: {clip_path}")
        inputs.extend(["-ss", str(start_s), "-t", str(dur_s), "-i", str(clip_path)])
        filter_parts.append(
            f"[{i}:v]scale=1080:1920:force_original_aspect_ratio=increase,"
            f"crop=1080:1920,setsar=1,fps=30,format=yuv420p[v{i}]"
        )
    overlay_idx = len(story["clips"])
    inputs.extend(["-loop", "1", "-t", "10.0", "-i", str(overlay_png)])
    concat_in = "".join(f"[v{i}]" for i in range(len(story["clips"])))
    filter_parts.append(f"{concat_in}concat=n={len(story['clips'])}:v=1:a=0[base]")
    filter_parts.append(
        "[base]eq=contrast=1.05:saturation=1.06:brightness=-0.02,"
        "noise=alls=5:allf=t+u[graded]"
    )
    filter_parts.append(f"[graded][{overlay_idx}:v]overlay=0:0:shortest=1[outv]")

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filter_parts),
        "-map", "[outv]",
        "-t", "10.0",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(visual_mp4),
    ]
    r_vis = run(cmd)
    if r_vis.returncode != 0:
        raise RuntimeError(f"Visual render failed for {slug}: {r_vis.stderr[-600:]}")

    # Mix fresh CC0 music + synced SFX via mix_auto_video.py
    final_mp4 = OUT_DIR / f"{slug}.mp4"
    r_mix = run([
        sys.executable, str(MIXER),
        "--video", str(visual_mp4),
        "--silent-source",
        "--mood", story["mood"],
        "--cc0-only",
        "--output", str(final_mp4),
    ])
    if r_mix.returncode != 0:
        raise RuntimeError(f"Audio mix failed for {slug}: {r_mix.stdout}\n{r_mix.stderr}")

    # Verify ffprobe + ebur128
    pr = run([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=codec_type,width,height,r_frame_rate",
        "-of", "json", str(final_mp4),
    ])
    eb = run(["ffmpeg", "-hide_banner", "-i", str(final_mp4), "-af", "ebur128=framelog=quiet", "-f", "null", "-"])
    sheet_path = OUT_DIR / "_sheets" / f"{slug}_sheet.jpg"
    make_contact_sheet(final_mp4, sheet_path)

    return {
        "slug": slug,
        "output": str(final_mp4),
        "sheet": str(sheet_path),
        "ffprobe": json.loads(pr.stdout),
        "mix_stdout": r_mix.stdout.strip().splitlines()[-8:],
        "ebur128_tail": [l.strip() for l in eb.stderr.splitlines() if ("I:" in l or "Peak:" in l)][-4:],
    }


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)
    results = [build_story(s) for s in STORIES]
    print(json.dumps(results, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
