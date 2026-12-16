#!/usr/bin/env python3
"""
RP Cafe & Gaming (@rpcafe.eg) Brand Visual & Motion Reel Generator
Produces brand-locked assets strictly inside AutoStore/:
  - Reel Covers (1080x1920 JPEG with 1080x1080 centered grid-safe typography)
  - Editorial Feed Cards (1080x1350 JPEG) for services, polls, and promos
  - Story Cards (1080x1920 JPEG) with Instagram UI top/bottom safe zones
  - Animated Motion/Meme Reels (1080x1920 @ 30fps MP4) from beat specs + optional audio
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from PIL import Image

TEMPLATE_DIR = Path(__file__).resolve().parent
STORE_ROOT = TEMPLATE_DIR.parent
LOGO_DIR = STORE_ROOT / "00_Brand" / "logo"

COLORS = {
    "burgundy": "#501C20",
    "crimson_burgundy": "#641927",
    "charcoal": "#161415",
    "warm_cream": "#F5EDE4",
    "white": "#FFFFFF",
    "muted_crimson": "#B8262B",
    "warm_amber": "#D4943A",
    "oxblood": "#38171D",
    "taupe": "#8D7979",
}


def b64_data_uri(path: Path) -> str:
    raw = path.read_bytes()
    ext = path.suffix.lower().lstrip(".")
    mime = "image/jpeg" if ext in {"jpg", "jpeg"} else f"image/{ext or 'png'}"
    return f"data:{mime};base64,{base64.b64encode(raw).decode('ascii')}"


def render_html_to_image(html_doc: str, width: int, height: int, out_path: Path, fmt: str = "jpeg", quality: int = 95) -> Path:
    from playwright.sync_api import sync_playwright

    out_path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".html", delete=False) as tf:
        tf.write(html_doc)
        html_file = Path(tf.name)

    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                page.goto(html_file.as_uri(), wait_until="load")
                png_path = out_path.with_suffix(".tmp.png")
                page.screenshot(path=str(png_path), type="png")
            finally:
                browser.close()

        with Image.open(png_path) as im:
            rgb = im.convert("RGB")
            if fmt.lower() in {"jpg", "jpeg"}:
                rgb.save(out_path, "JPEG", quality=quality, subsampling=0, optimize=True)
            else:
                im.save(out_path, "PNG")
        png_path.unlink(missing_ok=True)
    finally:
        html_file.unlink(missing_ok=True)

    return out_path


def build_reel_cover_html(spec: dict[str, Any]) -> str:
    logo_uri = b64_data_uri(LOGO_DIR / "logo_white_transparent.png")
    bg_uri = ""
    if spec.get("bg_image"):
        bg_p = Path(spec["bg_image"])
        if bg_p.is_file():
            bg_uri = b64_data_uri(bg_p)

    tag = html.escape(spec.get("tag", "RP. CAFE & GAMING"))
    title = html.escape(spec.get("title", ""))
    subtitle = html.escape(spec.get("subtitle", ""))
    footer = html.escape(spec.get("footer", "دمياط الجديدة  •  24 ساعة  •  @rpcafe.eg"))

    bg_css = (
        f"background: linear-gradient(180deg, rgba(22,20,21,0.78) 0%, rgba(80,28,32,0.84) 50%, rgba(22,20,21,0.92) 100%), url('{bg_uri}') center/cover no-repeat;"
        if bg_uri
        else f"background: radial-gradient(circle at 50% 42%, {COLORS['crimson_burgundy']} 0%, {COLORS['burgundy']} 38%, {COLORS['charcoal']} 100%);"
    )

    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head><meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1920px; overflow: hidden;
    font-family: 'Tahoma', 'Segoe UI', 'Arial', sans-serif;
    {bg_css}
    color: {COLORS['white']};
  }}
  .frame {{
    position: relative; width: 100%; height: 100%;
    display: flex; align-items: center; justify-content: center;
  }}
  /* 1080x1080 profile grid crop safe zone */
  .safe-square {{
    width: 960px; height: 960px;
    border: 3px solid rgba(212,148,58,0.55);
    border-radius: 36px;
    background: rgba(22,20,21,0.74);
    box-shadow: 0 28px 80px rgba(0,0,0,0.55);
    padding: 64px 56px;
    display: flex; flex-direction: column;
    align-items: center; justify-content: space-between;
    text-align: center;
  }}
  .top-row {{
    width: 100%; display: flex; align-items: center; justify-content: space-between;
  }}
  .logo {{ height: 92px; width: auto; }}
  .pill {{
    background: {COLORS['burgundy']};
    border: 2px solid {COLORS['warm_amber']};
    color: {COLORS['warm_amber']};
    padding: 12px 26px; border-radius: 999px;
    font-size: 26px; font-weight: 700;
  }}
  .center {{
    display: flex; flex-direction: column; align-items: center; gap: 28px;
  }}
  .title {{
    font-size: 74px; font-weight: 800; line-height: 1.24;
    color: {COLORS['white']};
    text-shadow: 0 6px 24px rgba(0,0,0,0.45);
  }}
  .divider {{
    width: 180px; height: 6px; border-radius: 3px;
    background: {COLORS['warm_amber']};
  }}
  .subtitle {{
    font-size: 34px; font-weight: 600; line-height: 1.4;
    color: {COLORS['warm_cream']};
  }}
  .footer {{
    font-size: 25px; color: {COLORS['warm_cream']}; opacity: 0.9;
    padding: 14px 28px; border-radius: 16px;
    background: rgba(80,28,32,0.85);
    border: 1px solid rgba(212,148,58,0.45);
  }}
</style></head>
<body>
  <div class="frame">
    <div class="safe-square">
      <div class="top-row">
        <div class="pill">{tag}</div>
        <img class="logo" src="{logo_uri}" alt="RP." />
      </div>
      <div class="center">
        <div class="title">{title}</div>
        <div class="divider"></div>
        {f'<div class="subtitle">{subtitle}</div>' if subtitle else ''}
      </div>
      <div class="footer">{footer}</div>
    </div>
  </div>
</body></html>"""


def build_feed_card_html(spec: dict[str, Any]) -> str:
    theme = spec.get("theme", "dark")
    is_dark = theme == "dark"
    bg = COLORS["charcoal"] if is_dark else COLORS["warm_cream"]
    card_bg = "#201A1B" if is_dark else "#FFFFFF"
    text_main = COLORS["white"] if is_dark else COLORS["charcoal"]
    text_sub = "#E6D9DA" if is_dark else "#4E3A3C"
    border_col = COLORS["crimson_burgundy"] if is_dark else COLORS["burgundy"]

    logo_uri = b64_data_uri(LOGO_DIR / "logo_badge.png")
    tag = html.escape(spec.get("tag", "RP CAFE & GAMING"))
    title = html.escape(spec.get("title", ""))
    subtitle = html.escape(spec.get("subtitle", ""))
    cta = html.escape(spec.get("cta", ""))
    footer = html.escape(spec.get("footer", "دمياط الجديدة - ش البشبيشي فوق الشبكي  •  24 ساعة  •  01554000312"))

    items_html = []
    for item in spec.get("items", []):
        badge = html.escape(item.get("badge", "•"))
        it_title = html.escape(item.get("title", ""))
        it_desc = html.escape(item.get("desc", ""))
        items_html.append(f"""
        <div class="card-item">
          <div class="item-badge">{badge}</div>
          <div class="item-body">
            <div class="item-title">{it_title}</div>
            {f'<div class="item-desc">{it_desc}</div>' if it_desc else ''}
          </div>
        </div>""")

    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head><meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1350px; overflow: hidden;
    font-family: 'Tahoma', 'Segoe UI', 'Arial', sans-serif;
    background: {bg}; color: {text_main};
    display: flex; flex-direction: column;
  }}
  .header {{
    background: {COLORS['burgundy']};
    border-bottom: 5px solid {COLORS['warm_amber']};
    padding: 30px 44px;
    display: flex; align-items: center; justify-content: space-between; gap: 24px;
  }}
  .header-text {{ flex: 1; text-align: right; }}
  .tag {{
    display: inline-block;
    background: {COLORS['charcoal']};
    border: 1.5px solid {COLORS['warm_amber']};
    color: {COLORS['warm_amber']};
    padding: 6px 18px; border-radius: 999px;
    font-size: 20px; font-weight: 700; margin-bottom: 12px;
  }}
  .title {{ font-size: 46px; font-weight: 800; line-height: 1.24; color: #FFFFFF; }}
  .subtitle {{ font-size: 25px; color: {COLORS['warm_cream']}; margin-top: 8px; line-height: 1.35; }}
  .logo {{ width: 108px; height: 108px; flex-shrink: 0; }}
  .content {{
    flex: 1; padding: 34px 44px;
    display: flex; flex-direction: column; justify-content: space-between; gap: 18px;
  }}
  .items {{ display: flex; flex-direction: column; gap: 18px; flex: 1; justify-content: center; }}
  .card-item {{
    background: {card_bg};
    border: 2px solid {border_col};
    border-right: 10px solid {COLORS['warm_amber']};
    border-radius: 20px;
    padding: 22px 26px;
    display: flex; align-items: center; gap: 22px;
    box-shadow: 0 8px 24px rgba(0,0,0,0.16);
  }}
  .item-badge {{
    min-width: 92px; height: 64px;
    border-radius: 14px;
    background: {COLORS['burgundy']};
    color: {COLORS['warm_amber']};
    display: flex; align-items: center; justify-content: center;
    font-size: 24px; font-weight: 800; padding: 0 12px;
    direction: ltr;
  }}
  .item-body {{ flex: 1; text-align: right; }}
  .item-title {{ font-size: 31px; font-weight: 800; color: {text_main}; line-height: 1.25; }}
  .item-desc {{ font-size: 22px; color: {text_sub}; margin-top: 5px; line-height: 1.35; }}
  .cta-bar {{
    background: linear-gradient(90deg, {COLORS['burgundy']} 0%, {COLORS['crimson_burgundy']} 100%);
    border: 2px solid {COLORS['warm_amber']};
    border-radius: 18px; padding: 20px 28px;
    text-align: center; font-size: 29px; font-weight: 800; color: #FFFFFF;
  }}
  .footer {{
    background: {COLORS['burgundy']};
    color: {COLORS['warm_cream']};
    text-align: center; padding: 14px 24px;
    font-size: 20px; font-weight: 700;
  }}
</style></head>
<body>
  <div class="header">
    <div class="header-text">
      <div class="tag">{tag}</div>
      <div class="title">{title}</div>
      {f'<div class="subtitle">{subtitle}</div>' if subtitle else ''}
    </div>
    <img class="logo" src="{logo_uri}" alt="RP." />
  </div>
  <div class="content">
    <div class="items">{''.join(items_html)}</div>
    {f'<div class="cta-bar">{cta}</div>' if cta else ''}
  </div>
  <div class="footer">{footer}</div>
</body></html>"""


def build_story_card_html(spec: dict[str, Any]) -> str:
    theme = spec.get("theme", "dark")
    bg = COLORS["charcoal"] if theme == "dark" else COLORS["warm_cream"]
    card_bg = "#21191B" if theme == "dark" else "#FFFFFF"
    text_main = COLORS["white"] if theme == "dark" else COLORS["charcoal"]
    text_sub = "#E6D9DA" if theme == "dark" else "#4E3A3C"

    logo_uri = b64_data_uri(LOGO_DIR / "logo_badge.png")
    tag = html.escape(spec.get("tag", "RP. STORY"))
    title = html.escape(spec.get("title", ""))
    body = html.escape(spec.get("body", ""))
    sticker_hint = html.escape(spec.get("sticker_hint", ""))
    footer = html.escape(spec.get("footer", "@rpcafe.eg  •  دمياط الجديدة 24 ساعة"))

    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head><meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1920px; overflow: hidden;
    font-family: 'Tahoma', 'Segoe UI', 'Arial', sans-serif;
    background: radial-gradient(circle at 50% 25%, {COLORS['burgundy']} 0%, {bg} 55%);
    color: {text_main};
  }}
  /* Reserve 250px top and 320px bottom for IG Stories UI */
  .safe {{
    padding: 250px 64px 320px 64px;
    width: 100%; height: 100%;
    display: flex; flex-direction: column;
    align-items: center; justify-content: space-between; text-align: center;
  }}
  .top {{ display: flex; flex-direction: column; align-items: center; gap: 18px; }}
  .logo {{ width: 120px; height: 120px; }}
  .pill {{
    background: {COLORS['burgundy']}; border: 2px solid {COLORS['warm_amber']};
    color: {COLORS['warm_amber']}; padding: 10px 26px; border-radius: 999px;
    font-size: 26px; font-weight: 700;
  }}
  .card {{
    width: 100%; background: {card_bg};
    border: 3px solid {COLORS['burgundy']};
    border-radius: 32px; padding: 48px 42px;
    box-shadow: 0 24px 60px rgba(0,0,0,0.28);
    display: flex; flex-direction: column; gap: 24px;
  }}
  .title {{ font-size: 58px; font-weight: 800; line-height: 1.28; color: {text_main}; }}
  .body {{ font-size: 33px; line-height: 1.5; color: {text_sub}; }}
  .sticker-zone {{
    width: 86%; min-height: 210px;
    border: 2.5px dashed {COLORS['warm_amber']};
    border-radius: 26px; background: rgba(80,28,32,0.92);
    display: flex; align-items: center; justify-content: center;
    padding: 24px 32px; font-size: 30px; font-weight: 700; color: {COLORS['warm_cream']};
  }}
  .footer {{
    font-size: 26px; font-weight: 700; color: {COLORS['warm_cream']};
    background: {COLORS['burgundy']}; padding: 14px 30px; border-radius: 16px;
    unicode-bidi: plaintext;
  }}
</style></head>
<body>
  <div class="safe">
    <div class="top">
      <img class="logo" src="{logo_uri}" alt="RP." />
      <div class="pill">{tag}</div>
    </div>
    <div class="card">
      <div class="title">{title}</div>
      {f'<div class="body">{body}</div>' if body else ''}
    </div>
    {f'<div class="sticker-zone">{sticker_hint}</div>' if sticker_hint else ''}
    <div class="footer">{footer}</div>
  </div>
</body></html>"""


def build_reel_scene_html(scene: dict[str, Any], index: int, total: int) -> str:
    theme = scene.get("theme", "dark")
    bg = COLORS["charcoal"] if theme == "dark" else COLORS["warm_cream"]
    card_bg = "#20191A" if theme == "dark" else "#FFFFFF"
    text_main = COLORS["white"] if theme == "dark" else COLORS["charcoal"]
    text_sub = "#E6D9DA" if theme == "dark" else "#4E3A3C"

    tag = html.escape(scene.get("tag", f"SCENE {index + 1}/{total}"))
    title = html.escape(scene.get("title", ""))
    subtitle = html.escape(scene.get("subtitle", ""))
    highlight = html.escape(scene.get("highlight", ""))
    footer = html.escape(scene.get("footer", "RP Cafe & Gaming  •  دمياط الجديدة 24 ساعة"))

    art_html = ""
    if scene.get("image"):
        img_p = Path(scene["image"])
        if img_p.is_file():
            art_html = f'<div class="art-wrap"><img class="art" src="{b64_data_uri(img_p)}" /></div>'

    return f"""<!doctype html>
<html lang="ar" dir="rtl">
<head><meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: 1080px; height: 1920px; overflow: hidden;
    font-family: 'Tahoma', 'Segoe UI', 'Arial', sans-serif;
    background: radial-gradient(circle at 50% 20%, {COLORS['crimson_burgundy']} 0%, {bg} 62%);
    color: {text_main};
  }}
  .wrap {{
    padding: 290px 58px 340px 58px;
    width: 100%; height: 100%;
    display: flex; flex-direction: column;
    align-items: center; justify-content: center; gap: 32px; text-align: center;
  }}
  .tag {{
    background: {COLORS['burgundy']}; border: 2px solid {COLORS['warm_amber']};
    color: {COLORS['warm_amber']}; padding: 10px 28px; border-radius: 999px;
    font-size: 27px; font-weight: 700;
  }}
  .card {{
    width: 100%; background: {card_bg};
    border: 3px solid {COLORS['burgundy']};
    border-radius: 32px; padding: 44px 38px;
    box-shadow: 0 26px 70px rgba(0,0,0,0.35);
    display: flex; flex-direction: column; align-items: center; gap: 24px;
  }}
  .title {{ font-size: 58px; font-weight: 800; line-height: 1.26; color: {text_main}; }}
  .subtitle {{ font-size: 33px; line-height: 1.45; color: {text_sub}; }}
  .highlight {{
    background: {COLORS['burgundy']}; border: 2px solid {COLORS['warm_amber']};
    color: {COLORS['white']}; padding: 16px 30px; border-radius: 18px;
    font-size: 32px; font-weight: 800;
  }}
  .art-wrap {{
    width: 100%; max-height: 760px; overflow: hidden;
    border-radius: 22px; border: 3px solid {COLORS['warm_amber']};
  }}
  .art {{ width: 100%; height: auto; display: block; object-fit: cover; }}
  .footer {{
    font-size: 24px; font-weight: 700; color: {COLORS['warm_cream']};
    background: {COLORS['burgundy']}; padding: 12px 28px; border-radius: 14px;
    border: 1.5px solid rgba(212,148,58,0.55);
  }}
</style></head>
<body>
  <div class="wrap">
    <div class="tag">{tag}</div>
    <div class="card">
      {art_html}
      <div class="title">{title}</div>
      {f'<div class="subtitle">{subtitle}</div>' if subtitle else ''}
      {f'<div class="highlight">{highlight}</div>' if highlight else ''}
    </div>
    <div class="footer">{footer}</div>
  </div>
</body></html>"""


def render_animated_reel(spec: dict[str, Any], raw_master_out: Path) -> Path:
    scenes = spec.get("scenes", [])
    if not scenes:
        raise ValueError("Animated reel spec must contain non-empty 'scenes'.")

    work_dir = raw_master_out.parent / f"_frames_{raw_master_out.stem}"
    work_dir.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for idx, sc in enumerate(scenes):
        png_path = work_dir / f"scene_{idx:02d}.png"
        render_html_to_image(build_reel_scene_html(sc, idx, len(scenes)), 1080, 1920, png_path, fmt="png")
        dur = float(sc.get("duration", 3.0))
        frames = max(15, int(round(dur * 30)))
        clip_path = work_dir / f"clip_{idx:02d}.mp4"
        zoom_dir = sc.get("zoom", "in")
        z_expr = "min(zoom+0.0012,1.08)" if zoom_dir == "in" else "if(eq(on,1),1.08,max(zoom-0.0012,1.0))"
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", str(png_path),
            "-vf", f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=30,format=yuv420p",
            "-t", f"{dur:.2f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30", "-crf", "17",
            str(clip_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        clip_paths.append(clip_path)

    concat_list = work_dir / "concat.txt"
    concat_list.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths), encoding="utf-8")

    raw_video = work_dir / "video_only.mp4"
    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list), "-c", "copy", str(raw_video)],
        check=True,
        capture_output=True,
    )

    # Optional voiceover track (or subtle ambient sound bed if audio file given)
    audio_file = spec.get("audio")
    raw_master_out.parent.mkdir(parents=True, exist_ok=True)
    if audio_file and Path(audio_file).is_file():
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(raw_video),
                "-i", str(audio_file),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-shortest",
                str(raw_master_out),
            ],
            check=True,
            capture_output=True,
        )
    else:
        # Synthesize gentle warm low-level chime/pulse or keep clean silent audio? Keep silent if no audio provided,
        # or add soft TTS if provided via spec['tts_text'] before calling.
        raw_video.replace(raw_master_out)

    return raw_master_out


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate RP. branded covers, feed cards, stories, and animated reels.")
    parser.add_argument("mode", choices=["cover", "card", "story", "reel"], help="Asset type to render.")
    parser.add_argument("spec_json", type=Path, help="Path to JSON spec file.")
    parser.add_argument("output", type=Path, help="Output file path (.jpg or .mp4).")
    args = parser.parse_args()

    spec = json.loads(args.spec_json.read_text(encoding="utf-8"))
    if args.mode == "cover":
        out = render_html_to_image(build_reel_cover_html(spec), 1080, 1920, args.output, fmt="jpeg")
        print(f"[make_brand_visuals] Cover saved: {out}")
    elif args.mode == "card":
        out = render_html_to_image(build_feed_card_html(spec), 1080, 1350, args.output, fmt="jpeg")
        print(f"[make_brand_visuals] Card saved: {out}")
    elif args.mode == "story":
        out = render_html_to_image(build_story_card_html(spec), 1080, 1920, args.output, fmt="jpeg")
        print(f"[make_brand_visuals] Story saved: {out}")
    else:
        out = render_animated_reel(spec, args.output)
        print(f"[make_brand_visuals] Base Reel saved: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
