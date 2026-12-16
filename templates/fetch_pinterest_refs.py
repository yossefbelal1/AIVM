#!/usr/bin/env python3
"""Standalone Pinterest Board & Pin Media Fetcher (Images + Videos, Rate-Limited, SHA-256 Resumable).

Fetches pins cleanly without running analysis:
- Accepts a Pinterest Board URL (scrolls gently to collect pins) or explicit pin URLs.
- Downloads MP4/HLS videos via yt-dlp/urllib into `09_AI_Editor/references/03_Reels/`
  and HD images into `09_AI_Editor/references/01_Posts/` (or `--img-bucket`).
- Enforces polite rate limiting (`--delay`), SHA-256 deduplication, and `pinterest_checkpoint.json` resume.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

TEMPLATES_DIR = Path(__file__).resolve().parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))
from reverse_engine.paths import resolve_library_root, resolve_workspace  # noqa: E402

ROOT = resolve_workspace()
REF_ROOT = resolve_library_root(None, ROOT)

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

JS_COLLECT_PIN_LINKS = """() => {
  const links = Array.from(document.querySelectorAll('a[href*="/pin/"]'))
    .map(a => a.href.split('?')[0])
    .filter(h => /\\/pin\\/\\d+/.test(h));
  return Array.from(new Set(links));
}"""

JS_EXTRACT_PIN_MEDIA = """() => {
  let pwsVideo = '', pwsImage = '';
  const pwsEl = document.querySelector('script#__PWS_DATA__, script[data-relay-response="true"]');
  if (pwsEl && pwsEl.textContent) {
    const cleanTxt = pwsEl.textContent.replace(/\\\\u002F/gi, '/').replace(/\\\\\//g, '/');
    const mVid = cleanTxt.match(/https:\\/\\/v\\d*\\.pinimg\\.com\\/videos\\/[^"'\\s]+\\.(?:mp4|m3u8)/);
    if (mVid) pwsVideo = mVid[0];
    const mImg = cleanTxt.match(/https:\\/\\/i\\.pinimg\\.com\\/originals\\/[^"'\\s]+\\.(?:jpg|jpeg|png|webp)/);
    if (mImg) pwsImage = mImg[0];
  }
  const ogVid = document.querySelector('meta[property="og:video"], meta[property="og:video:secure_url"]');
  const vids = Array.from(document.querySelectorAll('video, source'))
    .map(v => v.currentSrc || v.src || '')
    .filter(s => s.includes('pinimg.com') && (s.includes('.mp4') || s.includes('.m3u8')));
  const ogImg = document.querySelector('meta[property="og:image"]');
  const imgs = Array.from(document.querySelectorAll('img'))
    .map(i => i.currentSrc || i.src || '')
    .filter(s => s.includes('pinimg.com/originals') || s.includes('pinimg.com/1200x') || s.includes('pinimg.com/736x'));
  const loginWall = Boolean(document.querySelector('div[data-test-id="login-wall"], form[data-test-id="login-form"]'));
  return {
    title: (document.title || '').trim(),
    login_wall: loginWall,
    video_url: pwsVideo || (ogVid && ogVid.content) || (vids.length ? vids[0] : ''),
    image_url: pwsImage || (imgs.length ? imgs[0] : '') || (ogImg && ogImg.content && !ogImg.content.includes('pinterest-logo') ? ogImg.content : '')
  };
}"""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:16]


def download_video(pin_url: str, video_url: str, out_dir: Path, slug: str) -> Path | None:
    out_dir.mkdir(parents=True, exist_ok=True)
    out_tpl = str(out_dir / f"{slug}_%(id)s.%(ext)s")
    for target in [pin_url, video_url]:
        if not target:
            continue
        r = subprocess.run(
            ["yt-dlp", "--no-playlist", "-f", "mp4/best", "--merge-output-format", "mp4", "-o", out_tpl, target],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        matches = sorted(out_dir.glob(f"{slug}_*.mp4"))
        if r.returncode == 0 and matches:
            return matches[-1]
    if video_url and ".mp4" in video_url.lower():
        req = urllib.request.Request(video_url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=25) as resp:
            data = resp.read()
        fp = out_dir / f"{slug}_{sha256_bytes(data)[:8]}.mp4"
        fp.write_bytes(data)
        return fp
    if video_url and ".m3u8" in video_url.lower():
        fp = out_dir / f"{slug}_hls.mp4"
        r2 = subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", video_url, "-c", "copy", str(fp)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        if r2.returncode == 0 and fp.exists() and fp.stat().st_size > 10240:
            return fp
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description="Fetch Pinterest board/pin videos & images safely with resume.")
    ap.add_argument("--board-url", type=str, help="Public Pinterest board URL")
    ap.add_argument("--pin-urls", nargs="*", default=[], help="Explicit pin URLs")
    ap.add_argument("--max-pins", "--limit", dest="max_pins", type=int, default=30)
    ap.add_argument("--scroll-rounds", type=int, default=6)
    ap.add_argument("--delay", type=float, default=1.5, help="Polite delay seconds between requests")
    ap.add_argument("--img-bucket", default="01_Posts", choices=["01_Posts", "02_Stories"])
    ap.add_argument("--force", action="store_true", help="Re-fetch URLs even if already recorded in checkpoint")
    ap.add_argument("--workspace", type=Path, default=None)
    ap.add_argument("--library-path", type=Path, default=None)
    args = ap.parse_args()

    ref_root = resolve_library_root(args.library_path, resolve_workspace(args.workspace))
    vid_dir = ref_root / "03_Reels" / "pinterest"
    img_dir = ref_root / args.img_bucket / "pinterest"
    ckpt_path = ref_root / "pinterest_checkpoint.json"
    ckpt = json.loads(ckpt_path.read_text(encoding="utf-8")) if ckpt_path.exists() else {"done_urls": {}, "seen_hashes": {}}

    pin_urls: list[str] = list(args.pin_urls)
    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        ctx = b.new_context(user_agent=UA, viewport={"width": 1280, "height": 900})

        if args.board_url:
            pg = ctx.new_page()
            pg.goto(args.board_url, wait_until="domcontentloaded", timeout=30000)
            pg.wait_for_timeout(2500)
            collected: list[str] = []
            for _ in range(args.scroll_rounds):
                found = pg.evaluate(JS_COLLECT_PIN_LINKS)
                for u in found:
                    if u not in collected:
                        collected.append(u)
                if len(collected) >= args.max_pins:
                    break
                pg.evaluate("window.scrollBy(0, window.innerHeight * 1.8)")
                pg.wait_for_timeout(1200)
            pg.close()
            for u in collected:
                if u not in pin_urls:
                    pin_urls.append(u)

        pin_urls = pin_urls[: args.max_pins]
        downloaded = []
        skipped = 0
        for idx, url in enumerate(pin_urls, 1):
            if url in ckpt["done_urls"] and not args.force:
                skipped += 1
                continue
            pg = ctx.new_page()
            rec = {"url": url, "status": "unknown", "file": None}
            try:
                pg.goto(url, wait_until="domcontentloaded", timeout=25000)
                pg.wait_for_timeout(3200)
                media = pg.evaluate(JS_EXTRACT_PIN_MEDIA)
                html_clean = pg.content().replace("\\u002F", "/").replace("\\/", "/")
                v_hits = sorted(set(re.findall(r'https://v\d*\.pinimg\.com/[^\s"\'<>]+?\.(?:mp4|m3u8)', html_clean)))
                if v_hits:
                    mp4s = [v for v in v_hits if v.lower().endswith(".mp4")]
                    preferred = sorted(mp4s, key=lambda u: (0 if "/720p/" in u else (1 if "720w" in u else 2), u))
                    media["video_url"] = (preferred[0] if preferred else v_hits[0])
                media["final_url"] = pg.url.split("?")[0]
                slug = f"pin_{idx:03d}"
                if media.get("video_url"):
                    vp = download_video(media.get("final_url") or url, media["video_url"], vid_dir, slug)
                    if vp and vp.exists():
                        h16 = sha256_bytes(vp.read_bytes())
                        if h16 in ckpt["seen_hashes"] and not args.force:
                            vp.unlink(missing_ok=True)
                            rec["status"] = "duplicate_skipped"
                        else:
                            ckpt["seen_hashes"][h16] = str(vp)
                            rec.update({"status": "ok_video", "file": str(vp), "hash16": h16, "video_url": media["video_url"]})
                    else:
                        rec["status"] = "video_download_failed"
                elif media.get("image_url"):
                    req = urllib.request.Request(media["image_url"], headers={"User-Agent": UA})
                    with urllib.request.urlopen(req, timeout=20) as resp:
                        data = resp.read()
                    h16 = sha256_bytes(data)
                    if h16 in ckpt["seen_hashes"]:
                        rec["status"] = "duplicate_skipped"
                    else:
                        ext = ".png" if "png" in media["image_url"].lower() else ".jpg"
                        ip = img_dir / f"{slug}_{h16[:8]}{ext}"
                        ip.parent.mkdir(parents=True, exist_ok=True)
                        ip.write_bytes(data)
                        ckpt["seen_hashes"][h16] = str(ip)
                        rec.update({"status": "ok_image", "file": str(ip), "hash16": h16})
                elif media.get("login_wall"):
                    rec["status"] = "login_wall_detected"
                else:
                    rec["status"] = "no_media_found"
            except Exception as exc:
                rec["status"] = f"error: {str(exc)[:140]}"
            finally:
                pg.close()
            ckpt["done_urls"][url] = rec
            ckpt_path.write_text(json.dumps(ckpt, indent=2, ensure_ascii=False), encoding="utf-8")
            downloaded.append(rec)
            time.sleep(random.uniform(max(1.5, args.delay), max(2.5, args.delay + 2.2)))

        b.close()

    # Optional pinterest-dl fallback if login wall blocked Playwright on board
    pdl_exe = shutil.which("pinterest-dl")
    if args.board_url and not downloaded and pdl_exe:
        r_pdl = subprocess.run([pdl_exe, "scrape", args.board_url, str(vid_dir), "-n", str(args.max_pins)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        downloaded.append({"status": "pinterest_dl_fallback", "returncode": r_pdl.returncode})

    print(json.dumps({
        "ok": True,
        "total_candidate_pins": len(pin_urls),
        "skipped_from_checkpoint": skipped,
        "processed_now": len(downloaded),
        "videos": sum(1 for d in downloaded if d.get("status") == "ok_video"),
        "images": sum(1 for d in downloaded if d.get("status") == "ok_image"),
        "checkpoint": str(ckpt_path),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
