#!/usr/bin/env python3
"""Automotive Store Unified Series System: 0.0s Cover Frame Injector & 48h Performance Logger.

Addresses IG/FB Audit Gaps + Series Consistency:
- Enforces 1 visual template per content series (no clashing neon/yellow stickers).
- Generates & prepends a crisp 0.2s Cover Frame at t=0.0s so Reels display clean
  unified Arabic covers in the IG profile grid.
- Logs post-publish metrics at 48h into 09_AI_Editor/feedback/performance_48h.json
  so winners are automatically promoted to 09_AI_Editor/approved_projects/.
"""

from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from playwright.sync_api import sync_playwright

TEMPLATES_DIR = Path(__file__).resolve().parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

from brand_context import BrandContext, load_brand_context  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
FONTS = ROOT / "00_Brand" / "fonts"
LOGO_WHITE = ROOT / "00_Brand" / "logo" / "logo_white_transparent.png"
PERF_JSON = ROOT / "09_AI_Editor" / "feedback" / "performance_48h.json"

SERIES_STYLES = {
    "original_vs_fake": {
        "eyebrow": "ORIGINAL VS FAKE · الأصلي والتقليد",
        "accent": "#DC2626",
        "scrim": "linear-gradient(180deg, rgba(13,17,23,0.72) 0%, rgba(13,17,23,0.22) 45%, rgba(13,17,23,0.90) 100%)",
    },
    "oil_science": {
        "eyebrow": "OIL SCIENCE · هندسة الزيوت",
        "accent": "#D97706",
        "scrim": "linear-gradient(180deg, rgba(13,17,23,0.64) 0%, rgba(13,17,23,0.18) 45%, rgba(13,17,23,0.90) 100%)",
    },
    "suspension_craft": {
        "eyebrow": "SUSPENSION CRAFT · تشخيص العفشة",
        "accent": "#E5E7EB",
        "scrim": "linear-gradient(180deg, rgba(13,17,23,0.74) 0%, rgba(13,17,23,0.20) 45%, rgba(13,17,23,0.92) 100%)",
    },
    "parts_specs": {
        "eyebrow": "OEM SPECS · مواصفات القطع",
        "accent": "#D97706",
        "scrim": "linear-gradient(180deg, rgba(13,17,23,0.68) 0%, rgba(13,17,23,0.15) 45%, rgba(13,17,23,0.88) 100%)",
    },
    "diagnostic_pov": {
        "eyebrow": "WORKSHOP POV · تشخيص الأعطال",
        "accent": "#DC2626",
        "scrim": "linear-gradient(180deg, rgba(13,17,23,0.74) 0%, rgba(13,17,23,0.20) 46%, rgba(13,17,23,0.92) 100%)",
    },
    "workshop_bts": {
        "eyebrow": "BEHIND THE BAY · كواليس الورشة",
        "accent": "#E5E7EB",
        "scrim": "linear-gradient(180deg, rgba(13,17,23,0.58) 0%, rgba(13,17,23,0.18) 46%, rgba(13,17,23,0.88) 100%)",
    },
}


def b64(path: Path) -> str:
    return base64.b64encode(path.read_bytes()).decode("ascii")


def render_cover_png(
    series: str,
    title: str,
    subtitle: str,
    bg_image: Path,
    out_png: Path,
    *,
    ctx: BrandContext | None = None,
) -> Path:
    styles = ctx.config.get("series_styles", SERIES_STYLES) if ctx else SERIES_STYLES
    st = styles.get(series) or next(iter(styles.values()))
    fonts_dir = ctx.fonts_dir if ctx else FONTS
    logo_path = ctx.logo_white if ctx else LOGO_WHITE
    dark_bg = ctx.config.get("palette", {}).get("dark_bases", ["#11090B"])[0] if ctx else "#11090B"
    logo_html = f'<img class="logo" src="data:image/png;base64,{b64(logo_path)}" alt="{ctx.slug if ctx else "RP"}" />' if logo_path.exists() else ""
    html = f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8" />
<style>
  @font-face {{ font-family: 'Lalezar'; src: url(data:font/ttf;base64,{b64(fonts_dir / 'Lalezar-Regular.ttf')}) format('truetype'); }}
  @font-face {{ font-family: 'PlexMed'; src: url(data:font/ttf;base64,{b64(fonts_dir / 'IBMPlexSansArabic-Medium.ttf')}) format('truetype'); }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: 1080px; height: 1920px; overflow: hidden; background: {dark_bg}; color: #FFF; font-family: 'PlexMed', sans-serif; }}
  .bg {{ position: absolute; inset: 0; width: 1080px; height: 1920px; object-fit: cover; filter: contrast(1.07); }}
  .scrim {{ position: absolute; inset: 0; background: {st['scrim']}; }}
  .wrap {{ position: absolute; inset: 310px 76px 360px 76px; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; }}
  .logo {{ height: 56px; margin-bottom: 26px; filter: drop-shadow(0 4px 14px rgba(0,0,0,0.8)); }}
  .eyebrow {{ font-size: 24px; letter-spacing: 2px; color: #F5EDE4; border-bottom: 2px solid {st['accent']}; padding-bottom: 8px; margin-bottom: 28px; }}
  h1 {{ font-family: 'Lalezar', sans-serif; font-size: 94px; line-height: 1.12; text-shadow: 0 8px 30px rgba(0,0,0,0.92); margin-bottom: 20px; }}
  p {{ font-size: 34px; color: #F5EDE4; line-height: 1.4; max-width: 820px; text-shadow: 0 4px 16px rgba(0,0,0,0.92); }}
</style></head>
<body>
  <img class="bg" src="data:image/jpeg;base64,{b64(bg_image)}" alt="" />
  <div class="scrim"></div>
  <div class="wrap">
    {logo_html}
    <div class="eyebrow">{st['eyebrow']}</div>
    <h1>{title}</h1>
    <p>{subtitle}</p>
  </div>
</body></html>"""
    out_png.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.set_content(html, wait_until="load")
        pg.wait_for_timeout(120)
        pg.screenshot(path=str(out_png), type="png")
        b.close()
    return out_png


def prepend_cover_frame(video_path: Path, cover_png: Path, out_video: Path, cover_sec: float = 0.12) -> dict:
    """Prepends a clean 0.12s (4-frame) cover slate at t=0.0s keeping audio synced."""
    cover_mp4 = out_video.with_suffix(".cover.mp4")
    r1 = subprocess.run([
        "ffmpeg", "-y", "-loop", "1", "-t", str(cover_sec), "-i", str(cover_png),
        "-f", "lavfi", "-t", str(cover_sec), "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-vf", "scale=1080:1920,fps=30,format=yuv420p",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "aac", "-ar", "48000", "-ac", "2",
        "-shortest", str(cover_mp4),
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r1.returncode != 0:
        raise RuntimeError(f"Cover video build failed: {r1.stderr[-400:]}")

    r2 = subprocess.run([
        "ffmpeg", "-y", "-i", str(cover_mp4), "-i", str(video_path),
        "-filter_complex", "[0:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[v0];"
                           "[1:v]scale=1080:1920,setsar=1,fps=30,format=yuv420p[v1];"
                           "[v0][0:a][v1][1:a]concat=n=2:v=1:a=1[outv][outa]",
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv",
        "-c:a", "aac", "-b:a", "192k",
        str(out_video),
    ], capture_output=True, text=True, encoding="utf-8", errors="replace")
    cover_mp4.unlink(missing_ok=True)
    if r2.returncode != 0:
        raise RuntimeError(f"Cover concat failed: {r2.stderr[-400:]}")
    return {"ok": True, "output": str(out_video), "cover_sec": cover_sec}


def log_48h(
    slug: str,
    series: str,
    platform: str,
    views: int,
    likes: int,
    saves: int,
    shares: int,
    notes: str,
    *,
    ctx: BrandContext | None = None,
) -> dict:
    perf_path = ctx.perf_json if ctx else PERF_JSON
    lessons_md = ctx.lessons_md if ctx else (ROOT / "09_AI_Editor" / "lessons.md")
    perf_path.parent.mkdir(parents=True, exist_ok=True)
    data = json.loads(perf_path.read_text(encoding="utf-8")) if perf_path.exists() else {"entries": []}
    prev_entries = data.get("entries", [])[-5:]
    avg_prev_score = round(sum(e.get("weighted_engagement_pct", 0.0) for e in prev_entries) / len(prev_entries), 2) if prev_entries else None
    score = round((saves * 3 + shares * 4 + likes) / max(1, views) * 100, 2)
    verdict = "outperformed" if (avg_prev_score is not None and score > avg_prev_score) else ("baseline" if avg_prev_score is None else "below_avg")
    entry = {
        "logged_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "brand": ctx.slug if ctx else "rp",
        "slug": slug,
        "series": series,
        "platform": platform,
        "views_48h": views,
        "likes_48h": likes,
        "saves_48h": saves,
        "shares_48h": shares,
        "weighted_engagement_pct": score,
        "prev_5_avg_pct": avg_prev_score,
        "verdict_vs_prev5": verdict,
        "promote_template": score >= 4.0 or shares >= 15,
        "notes": notes,
    }
    data.setdefault("entries", []).append(entry)
    perf_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    # Auto-append 1 crisp lesson into the brand's own 09_AI_Editor/lessons.md (Agent 6 -> Agent 1 memory loop)
    if lessons_md.exists() and notes:
        day_str = entry["logged_at"][:10]
        lesson_line = f"- `{day_str}` (`{slug}` / `{series}`): `{score}%` vs prev-5 `{avg_prev_score}` (`{verdict}`) -> {notes}\n"
        with open(lessons_md, "a", encoding="utf-8") as lf:
            lf.write(lesson_line)
    return entry


def main() -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--brand", default=None, help="Brand slug (default: rp)")

    ap = argparse.ArgumentParser(description="Multi-Brand series cover frame injector & 48h analytics logger.")
    ap.add_argument("--brand", dest="top_brand", default="rp", help="Brand slug (default: rp)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("make-cover", parents=[common])
    c.add_argument("--series", required=True)
    c.add_argument("--title", required=True)
    c.add_argument("--subtitle", default=None)
    c.add_argument("--bg", required=True, type=Path)
    c.add_argument("--out-png", required=True, type=Path)
    c.add_argument("--video", type=Path)
    c.add_argument("--out-video", type=Path)

    l = sub.add_parser("log-48h", parents=[common])
    l.add_argument("--slug", required=True)
    l.add_argument("--series", required=True)
    l.add_argument("--platform", default="instagram")
    l.add_argument("--views", type=int, required=True)
    l.add_argument("--likes", type=int, default=0)
    l.add_argument("--saves", type=int, default=0)
    l.add_argument("--shares", type=int, default=0)
    l.add_argument("--notes", default="")

    args = ap.parse_args()
    ctx = load_brand_context(args.brand or args.top_brand or "rp")

    if args.cmd == "make-cover":
        subtitle = args.subtitle or ctx.config.get("subtitle_default", ctx.config.get("brand_name", ctx.slug))
        png = render_cover_png(args.series, args.title, subtitle, args.bg, args.out_png, ctx=ctx)
        res = {"ok": True, "brand": ctx.slug, "cover_png": str(png)}
        if args.video and args.out_video:
            res = prepend_cover_frame(args.video, png, args.out_video)
    else:
        res = log_48h(args.slug, args.series, args.platform, args.views, args.likes, args.saves, args.shares, args.notes, ctx=ctx)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
