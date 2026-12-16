#!/usr/bin/env python3
"""Safe Rate-Limited Viral Reference Downloader (IG Reels / TikTok / Shorts).

Enforces polite scraping & batch discipline:
- Batch slicing (`--batch 1 --batch-size 5`, etc.) so Stage 2 Vision stays sharp.
- `--sleep-requests` (default 3s) + inter-URL jitter (`2.5s–4.5s`).
- Windows proxy-safe `--compat-options no-certifi` + optional `--cookies-from-browser`.
- SHA-256 deduplication (`viral_checkpoint.json`) + `ffprobe` media verification.
- Zero workspace hardcoding: resolves destination via `--out-dir` or `reverse_engine.paths`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REVERSE_DIR = Path(__file__).absolute().parent
TEMPLATES_DIR = REVERSE_DIR.parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

from reverse_engine.paths import resolve_library_root, resolve_workspace  # noqa: E402


def _sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _probe_stream(video_path: Path) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe") or "ffprobe"
    cmd = [
        ffprobe,
        "-v", "error",
        "-show_entries", "format=duration:stream=codec_type,width,height",
        "-of", "json",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        return {"valid": False, "error": res.stderr.strip()[:200]}
    try:
        info = json.loads(res.stdout)
        streams = info.get("streams") or []
        v_streams = [s for s in streams if s.get("codec_type") == "video"]
        a_streams = [s for s in streams if s.get("codec_type") == "audio"]
        dur = float((info.get("format") or {}).get("duration") or 0.0)
        if not v_streams or dur <= 0.2:
            return {"valid": False, "error": "missing_video_or_zero_dur"}
        return {
            "valid": True,
            "width": int(v_streams[0].get("width") or 0),
            "height": int(v_streams[0].get("height") or 0),
            "has_audio": bool(a_streams),
            "duration_sec": round(dur, 2),
        }
    except Exception as exc:
        return {"valid": False, "error": str(exc)}


def _load_urls(urls: list[str], urls_file: Path | None) -> list[str]:
    out: list[str] = []
    for u in urls:
        u = u.strip()
        if u and not u.startswith("#"):
            out.append(u)
    if urls_file and urls_file.exists():
        for line in urls_file.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                out.append(line)
    # Preserve order while deduplicating
    seen: set[str] = set()
    uniq: list[str] = []
    for u in out:
        if u not in seen:
            seen.add(u)
            uniq.append(u)
    return uniq


def download_viral_url(
    url: str,
    dest_dir: Path,
    ref_id: str,
    sleep_requests: float = 3.0,
    cookies_browser: str | None = None,
    no_certifi: bool = True,
) -> dict[str, Any]:
    ytdlp = shutil.which("yt-dlp") or "yt-dlp"
    dest_dir.mkdir(parents=True, exist_ok=True)
    out_tpl = str(dest_dir / f"{ref_id}_%(id)s.%(ext)s")
    cmd = [
        ytdlp,
        "--no-playlist",
        "--sleep-requests", str(sleep_requests),
        "--sleep-interval", "2",
        "--max-sleep-interval", "4",
        "-f", "bv*[ext=mp4]+ba[ext=m4a]/b[ext=mp4]/bv*+ba/b",
        "--merge-output-format", "mp4",
        "--write-info-json",
        "-o", out_tpl,
    ]
    if no_certifi:
        cmd.extend(["--compat-options", "no-certifi"])
    if cookies_browser:
        cmd.extend(["--cookies-from-browser", cookies_browser])
    cmd.append(url)

    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    mp4s = sorted(dest_dir.glob(f"{ref_id}_*.mp4"), key=lambda p: p.stat().st_mtime, reverse=True)
    if not mp4s:
        return {
            "ref_id": ref_id,
            "url": url,
            "status": "FAILED",
            "error": (res.stderr or res.stdout or "no_mp4_created")[-400:].strip(),
        }

    vid_path = mp4s[0]
    probe = _probe_stream(vid_path)
    if not probe.get("valid"):
        return {
            "ref_id": ref_id,
            "url": url,
            "status": "INVALID_MEDIA",
            "file": str(vid_path),
            "error": probe.get("error", "corrupt_stream"),
        }

    # Read optional yt-dlp .info.json metadata (caption, uploader, duration, music/track)
    meta_extra: dict[str, Any] = {}
    info_path = vid_path.with_suffix(".info.json")
    if info_path.exists():
        try:
            info = json.loads(info_path.read_text(encoding="utf-8-sig"))
            meta_extra = {
                "platform": info.get("extractor_key") or info.get("extractor"),
                "uploader": info.get("uploader") or info.get("channel") or "",
                "title": str(info.get("title") or "")[:140],
                "track": info.get("track") or "",
                "artist": info.get("artist") or "",
                "view_count": info.get("view_count"),
                "like_count": info.get("like_count"),
                "comment_count": info.get("comment_count"),
            }
        except Exception:
            meta_extra = {}

    return {
        "ref_id": ref_id,
        "url": url,
        "status": "DOWNLOADED",
        "file": str(vid_path).replace("\\", "/"),
        "hash16": _sha256_short(vid_path),
        **probe,
        **meta_extra,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Safe rate-limited IG/TikTok viral reference downloader (5+5 batches).")
    ap.add_argument("--urls", nargs="*", default=[], help="Explicit video URLs")
    ap.add_argument("--urls-file", type=Path, default=None, help="Text file with 1 URL per line")
    ap.add_argument("--prefix", default="VIRAL", help="Ref ID prefix (default: VIRAL -> VIRAL_001..)")
    ap.add_argument("--batch", type=int, default=1, help="1-based batch index (default: 1)")
    ap.add_argument("--batch-size", type=int, default=5, help="Videos per batch (default: 5)")
    ap.add_argument("--sleep-requests", type=float, default=3.0, help="yt-dlp --sleep-requests seconds (default: 3.0)")
    ap.add_argument("--cookies-from-browser", default=None, help="Optional browser name for IG login cookies (chrome/edge)")
    ap.add_argument("--no-certifi", action="store_true", default=True, help="Pass --compat-options no-certifi (default: True)")
    ap.add_argument("--workspace", type=Path, default=None, help="Workspace root override")
    ap.add_argument("--out-dir", type=Path, default=None, help="Download output folder override")
    ap.add_argument("--force", action="store_true", help="Re-download even if URL is already in checkpoint")
    args = ap.parse_args()

    ws = resolve_workspace(args.workspace)
    ref_root = resolve_library_root(None, ws)
    dest_dir = args.out_dir or (ref_root / "03_Reels" / "viral_pack")
    dest_dir.mkdir(parents=True, exist_ok=True)
    ckpt_path = dest_dir / "viral_checkpoint.json"
    manifest_path = dest_dir / f"viral_batch_{args.batch}_manifest.json"

    all_urls = _load_urls(args.urls, args.urls_file)
    if not all_urls:
        print(json.dumps({"error": "No URLs provided via --urls or --urls-file"}, ensure_ascii=False))
        return 1

    start_idx = max(0, (args.batch - 1) * args.batch_size)
    end_idx = start_idx + args.batch_size
    batch_urls = all_urls[start_idx:end_idx]

    ckpt: dict[str, dict[str, Any]] = {}
    if ckpt_path.exists():
        try:
            ckpt = json.loads(ckpt_path.read_text(encoding="utf-8-sig"))
        except Exception:
            ckpt = {}

    seen_hashes: dict[str, str] = {
        v.get("hash16", ""): k for k, v in ckpt.items() if v.get("hash16") and Path(str(v.get("file", ""))).exists()
    }

    batch_records: list[dict[str, Any]] = []
    for offset, url in enumerate(batch_urls):
        global_num = start_idx + offset + 1
        ref_id = f"{args.prefix}_{global_num:03d}"

        if not args.force and url in ckpt and ckpt[url].get("status") == "DOWNLOADED":
            f_prev = Path(str(ckpt[url].get("file", "")))
            if f_prev.exists():
                rec = dict(ckpt[url])
                rec["resumed"] = True
                batch_records.append(rec)
                continue

        rec = download_viral_url(
            url=url,
            dest_dir=dest_dir,
            ref_id=ref_id,
            sleep_requests=args.sleep_requests,
            cookies_browser=args.cookies_from_browser,
            no_certifi=args.no_certifi,
        )
        # Retry once with Edge/Chrome cookies if Instagram blocked unauthenticated request
        if rec.get("status") == "FAILED" and "instagram.com" in url.lower() and not args.cookies_from_browser:
            for br in ("chrome", "edge"):
                rec2 = download_viral_url(
                    url=url,
                    dest_dir=dest_dir,
                    ref_id=ref_id,
                    sleep_requests=args.sleep_requests,
                    cookies_browser=br,
                    no_certifi=args.no_certifi,
                )
                if rec2.get("status") == "DOWNLOADED":
                    rec2["auto_cookie_browser"] = br
                    rec = rec2
                    break

        if rec.get("status") == "DOWNLOADED":
            h16 = rec.get("hash16", "")
            if h16 and h16 in seen_hashes and seen_hashes[h16] != url:
                # Duplicate file byte-for-byte
                dup_file = Path(rec["file"])
                if dup_file.exists():
                    dup_file.unlink()
                rec["status"] = "DUPLICATE_SKIPPED"
                rec["duplicate_of"] = seen_hashes[h16]
            else:
                seen_hashes[h16] = url
                ckpt[url] = rec
                ckpt_path.write_text(json.dumps(ckpt, indent=2, ensure_ascii=False), encoding="utf-8")

        batch_records.append(rec)
        if offset < len(batch_urls) - 1:
            time.sleep(random.uniform(2.0, 3.8))

    manifest = {
        "schema_version": "1.0",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "batch": args.batch,
        "batch_size": args.batch_size,
        "total_urls_supplied": len(all_urls),
        "downloaded_ok": sum(1 for r in batch_records if r.get("status") == "DOWNLOADED"),
        "failed": sum(1 for r in batch_records if r.get("status") not in ("DOWNLOADED", "DUPLICATE_SKIPPED")),
        "items": batch_records,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
