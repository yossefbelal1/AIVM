#!/usr/bin/env python3
"""Dynamic Box-Free Arabic/Bilingual Caption Generator & Burner (FB-006).

Features:
- Generates standard `.ass` / `.srt` files for YouTube/archival compatibility.
- Uses Chromium Playwright (`dir="rtl"`, native HarfBuzz/Blink BiDi) to render
  transparent 2-3 word dynamic PNG caption cards overlaid cleanly via ffmpeg
  `enable='between(t,s,e)'`. This completely eliminates Windows `libass` BiDi
  reordering bugs when mixing Arabic + English/numbers (e.g. 'دريفت بـ 3 شاشات'
  or 'جوه RP دمياط الجديدة').
- Highlights designated keyword(s) inline in RP Crimson (#B43443) or Cream (#F5EDE4).
- Zero background boxes, strictly safe-zoned above bottom UI.
"""

from __future__ import annotations

import argparse
import base64
import json
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

import sys
_HERE = Path(__file__).absolute().parent
_TDIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
_RE_DIR = _TDIR / "reverse_engine"
if str(_RE_DIR) not in sys.path:
    sys.path.insert(0, str(_RE_DIR))
from paths import resolve_project_root  # noqa: E402

ROOT = resolve_project_root(__file__)
FONTS_DIR = ROOT / "00_Brand" / "fonts"


def fmt_ts(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def build_ass(cards: list[dict], out_ass: Path, width: int = 1080, height: int = 1920, margin_v: int = 370) -> Path:
    header = f"""[Script Info]
Title: RP Cafe Dynamic Captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 1
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: RPCaption,IBM Plex Sans Arabic,56,&H00FFFFFF,&H004334B4,&H000B0911,&H00000000,-1,0,0,0,100,100,0,0,1,3.2,2.2,2,80,80,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for c in cards:
        txt = f"\u202b{str(c['text']).strip()}\u202c"
        lines.append(f"Dialogue: 0,{fmt_ts(c['start'])},{fmt_ts(c['end'])},RPCaption,,0,0,0,,{txt}")
    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(header + "\n".join(lines) + "\n", encoding="utf-8-sig")
    return out_ass


def render_rtl_cards_and_burn(
    video_path: Path,
    cards: list[dict],
    out_video: Path,
    width: int = 1080,
    height: int = 1920,
    bottom_px: int = 340,
) -> dict:
    """Render box-free Arabic+English RTL caption PNGs via Chromium and overlay with ffmpeg."""
    tmp_dir = out_video.parent / "_cap_pngs"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    font_b64 = base64.b64encode((FONTS_DIR / "IBMPlexSansArabic-Bold.ttf").read_bytes()).decode("ascii")

    png_cards: list[tuple[Path, float, float]] = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": height})
        for idx, c in enumerate(cards, 1):
            import re as _re
            raw = str(c["text"]).strip()
            kw = str(c.get("highlight", "")).strip()
            color = c.get("highlight_color", "#E83E1E")
            if kw and kw in raw:
                body_html = raw.replace(
                    kw,
                    f'<span style="color:{color};font-size:1.06em;">{kw}</span>',
                    1,
                )
            else:
                body_html = raw
            # Isolate LTR English/numeric runs safely inside RTL without breaking HTML tags
            parts = _re.split(r"(<[^>]+>)", body_html)
            for pi in range(len(parts)):
                if not parts[pi].startswith("<"):
                    parts[pi] = _re.sub(
                        r"([A-Za-z0-9][A-Za-z0-9\-\.\+/: ]*[A-Za-z0-9]|[A-Za-z0-9]+)",
                        r'<span dir="ltr" style="unicode-bidi:isolate;">\1</span>',
                        parts[pi],
                    )
            body_html = "".join(parts)

            card_bottom = int(c.get("bottom_px", bottom_px))
            html = f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8" />
<style>
  @font-face {{ font-family: 'PlexBold'; src: url(data:font/ttf;base64,{font_b64}) format('truetype'); }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {width}px; height: {height}px; background: transparent; overflow: hidden; }}
  .cap-wrap {{
    position: absolute; bottom: {card_bottom}px; left: 96px; right: 96px;
    text-align: center;
    font-family: 'PlexBold', sans-serif;
    font-size: 54px;
    line-height: 1.25;
    color: #FFFFFF;
    -webkit-text-stroke: 2.5px rgba(12, 14, 18, 0.96);
    paint-order: stroke fill;
    text-shadow: 0 6px 22px rgba(0, 0, 0, 0.98), 0 2px 8px rgba(12, 14, 18, 0.98);
  }}
</style></head>
<body><div class="cap-wrap">{body_html}</div></body></html>"""
            pg.set_content(html, wait_until="load")
            pg.wait_for_timeout(60)
            png_path = tmp_dir / f"card_{idx:03d}.png"
            pg.screenshot(path=str(png_path), omit_background=True)
            png_cards.append((png_path, float(c["start"]), float(c["end"])))
        b.close()

    inputs = ["-i", str(video_path)]
    filters = []
    cur = "[0:v]"
    for i, (pp, st, en) in enumerate(png_cards, start=1):
        inputs.extend(["-i", str(pp)])
        nxt = f"[v{i}]" if i < len(png_cards) else "[outv]"
        filters.append(f"{cur}[{i}:v]overlay=0:0:enable='between(t,{st:.3f},{en:.3f})'{nxt}")
        cur = nxt

    out_video.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run([
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(filters),
        "-map", "[outv]", "-map", "0:a?",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-c:a", "copy",
        str(out_video),
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")

    for pp, _, _ in png_cards:
        pp.unlink(missing_ok=True)
    if r.returncode != 0:
        raise RuntimeError(f"RTL PNG caption burn failed: {r.stderr[-500:]}")
    return {"ok": True, "output": str(out_video), "cards": len(cards), "renderer": "chromium_rtl_png"}


def render_depth_headline_png(
    text: str,
    out_png: Path,
    width: int = 1080,
    height: int = 1920,
    accent: str = "#FFFFFF",
    font_size: int = 152,
    top_px: int = 340,
) -> Path:
    """Render a sculpted transparent Lalezar Arabic headline for Depth-Behind-Subject compositing."""
    font_b64 = base64.b64encode((FONTS_DIR / "Lalezar-Regular.ttf").read_bytes()).decode("ascii")
    html = f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8" />
<style>
  @font-face {{ font-family: 'Lalezar'; src: url(data:font/ttf;base64,{font_b64}) format('truetype'); }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {width}px; height: {height}px; background: transparent; overflow: hidden; }}
  .depth-word {{
    position: absolute; top: {top_px}px; left: 60px; right: 60px;
    text-align: center;
    font-family: 'Lalezar', sans-serif;
    font-size: {font_size}px;
    line-height: 1.05;
    letter-spacing: -1px;
    color: {accent};
    text-shadow: 0 12px 38px rgba(17, 9, 11, 0.85);
  }}
</style></head>
<body><div class="depth-word">{text}</div></body></html>"""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": width, "height": height})
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(80)
        pg.screenshot(path=str(out_png), omit_background=True)
        b.close()
    return out_png


def main() -> int:
    ap = argparse.ArgumentParser(description="Build .ass + burn crisp bilingual RTL dynamic captions.")
    ap.add_argument("--cards-json", required=True, type=Path, help="JSON list of {start, end, text, highlight}")
    ap.add_argument("--ass-out", required=True, type=Path, help="Output .ass path")
    ap.add_argument("--video", type=Path, help="Optional input video to burn captions onto")
    ap.add_argument("--out-video", type=Path, help="Optional output video path")
    args = ap.parse_args()

    cards = json.loads(args.cards_json.read_text(encoding="utf-8-sig"))
    ass_path = build_ass(cards, args.ass_out)
    out = {"ok": True, "ass": str(ass_path), "cards": len(cards)}
    if args.video and args.out_video:
        out = render_rtl_cards_and_burn(args.video, cards, args.out_video)
        out["ass"] = str(ass_path)
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
