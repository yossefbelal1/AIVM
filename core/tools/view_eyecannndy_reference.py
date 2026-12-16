#!/usr/bin/env python3
"""Lightweight Eyecannndy & motion reference frame-sequence viewer (0 VRAM, CPU-only).

Usage:
  python 08_Templates/view_eyecannndy_reference.py --source <local_gif_webp_mp4_or_url> [--frames 8] [--output out.jpg]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageSequence

_HERE = Path(__file__).absolute().parent
TEMPLATES_DIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
RE_DIR = TEMPLATES_DIR / "reverse_engine"
for _p in (str(TEMPLATES_DIR), str(RE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import resource_governor  # type: ignore
except Exception:
    resource_governor = None

import paths as P  # type: ignore

ROOT = P.resolve_project_root(__file__)
REF_CACHE_DIR = ROOT / "03_Production" / "_ref_cache" / "eyecannndy"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"


def _download_bytes(url: str, timeout: int = 18) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        return resp.read(), ctype


def _resolve_url_to_local(url: str) -> Path:
    REF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    uhash = hashlib.sha256(url.encode("utf-8")).hexdigest()[:12]
    parsed = urllib.parse.urlparse(url)
    ext = Path(parsed.path).suffix.lower()

    data, ctype = _download_bytes(url)
    if "text/html" in ctype or ext in ("", ".html", ".htm"):
        html = data.decode("utf-8", errors="replace")
        # Extract candidate animated media URLs (mp4, webm, webp, gif) from Eyecannndy or generic reference pages
        candidates: list[str] = []
        for pat in [
            r'<meta[^>]+property=["\']og:video(?::secure_url)?["\'][^>]+content=["\']([^"\']+)["\']',
            r'<video[^>]+src=["\']([^"\']+)["\']',
            r'<source[^>]+src=["\']([^"\']+)["\']',
            r'https?://[^\s"\'<>]+?\.(?:mp4|webm|webp|gif)(?:\?[^\s"\'<>]*)?',
            r'["\']([^"\']+?\.(?:mp4|webm|webp|gif)(?:\?[^"\']*)?)["\']',
        ]:
            for m in re.findall(pat, html, flags=re.IGNORECASE):
                absu = urllib.parse.urljoin(url, m)
                if absu not in candidates:
                    candidates.append(absu)
        if not candidates:
            raise RuntimeError(f"No animated media (.mp4/.webm/.webp/.gif) found at URL: {url}")
        media_url = candidates[0]
        m_ext = Path(urllib.parse.urlparse(media_url).path).suffix.lower() or ".webp"
        out_f = REF_CACHE_DIR / f"ref_{uhash}{m_ext}"
        if not out_f.exists():
            mdata, _ = _download_bytes(media_url)
            out_f.write_bytes(mdata)
        return out_f

    if not ext or ext not in {".gif", ".webp", ".mp4", ".mov", ".webm", ".mkv"}:
        if "gif" in ctype:
            ext = ".gif"
        elif "webp" in ctype:
            ext = ".webp"
        elif "mp4" in ctype:
            ext = ".mp4"
        elif "webm" in ctype:
            ext = ".webm"
        else:
            ext = ".webp"
    out_f = REF_CACHE_DIR / f"ref_{uhash}{ext}"
    if not out_f.exists():
        out_f.write_bytes(data)
    return out_f


def _extract_pil_frames(src: Path, n_frames: int) -> list[tuple[Image.Image, float]]:
    frames: list[Image.Image] = []
    durations_ms: list[float] = []
    with Image.open(src) as im:
        for fr in ImageSequence.Iterator(im):
            frames.append(fr.convert("RGB"))
            durations_ms.append(float(fr.info.get("duration", 80) or 80))
    if not frames:
        raise RuntimeError(f"No frames decoded from {src}")
    cum_s: list[float] = []
    acc = 0.0
    for d in durations_ms:
        cum_s.append(acc / 1000.0)
        acc += d
    total = len(frames)
    idxs = [0] if total == 1 else sorted({min(total - 1, round(i * (total - 1) / max(1, n_frames - 1))) for i in range(n_frames)})
    if len(idxs) < min(n_frames, total):
        idxs = [min(total - 1, int(round(i * (total - 1) / max(1, n_frames - 1)))) for i in range(min(n_frames, total))]
    return [(frames[idx], cum_s[idx]) for idx in idxs]


def _extract_video_frames(src: Path, n_frames: int) -> list[tuple[Image.Image, float]]:
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(src)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    dur_s = float(pr.stdout.strip()) if pr.returncode == 0 and pr.stdout.strip() else 1.5
    dur_s = max(0.2, dur_s)
    out: list[tuple[Image.Image, float]] = []
    with tempfile.TemporaryDirectory() as td:
        for i in range(n_frames):
            t_s = (dur_s * 0.02) if n_frames == 1 else (i / max(1, n_frames - 1)) * max(0.05, dur_s - 0.04)
            fp = Path(td) / f"f_{i:02d}.jpg"
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-ss", f"{t_s:.3f}", "-i", str(src), "-frames:v", "1", "-q:v", "2", str(fp)],
                check=True,
            )
            with Image.open(fp) as im:
                out.append((im.convert("RGB"), t_s))
    return out


def build_sequence_sheet(
    source: str,
    n_frames: int = 8,
    out_path: Path | None = None,
    save_frames_dir: Path | None = None,
) -> dict:
    if resource_governor is not None:
        resource_governor.govern_runtime(max_threads=3)

    is_url = source.lower().startswith(("http://", "https://"))
    local_src = _resolve_url_to_local(source) if is_url else Path(source)
    if not local_src.exists():
        raise FileNotFoundError(f"Reference file not found: {local_src}")

    ext = local_src.suffix.lower()
    if ext in {".gif", ".webp", ".apng", ".png"}:
        sampled = _extract_pil_frames(local_src, n_frames)
    else:
        sampled = _extract_video_frames(local_src, n_frames)

    if save_frames_dir is not None:
        save_frames_dir.mkdir(parents=True, exist_ok=True)
        for idx, (im, ts) in enumerate(sampled, 1):
            im.save(save_frames_dir / f"seq_{idx:02d}_{ts:.2f}s.jpg", quality=92)

    cols = 4 if len(sampled) >= 4 else len(sampled)
    rows = (len(sampled) + cols - 1) // cols
    tw, th = 360, 270
    # Preserve portrait framing if source frames are taller than wide
    fw, fh = sampled[0][0].size
    if fh > fw:
        tw, th = 270, 420
    pad = 12
    header_h = 46
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * th + (rows + 1) * pad + header_h), (18, 20, 23))
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    draw.text((pad, 14), f"EYECANNNDY SEQUENCE INSPECTOR | {local_src.name} | {len(sampled)} sequential frames", fill=(245, 158, 11), font=font)

    for idx, (im, ts) in enumerate(sampled):
        c = idx % cols
        r = idx // cols
        x0 = pad + c * (tw + pad)
        y0 = header_h + pad + r * (th + pad)
        tile = im.copy()
        tile.thumbnail((tw, th), Image.LANCZOS)
        ox = x0 + (tw - tile.width) // 2
        oy = y0 + (th - tile.height) // 2
        sheet.paste(tile, (ox, oy))
        draw.rectangle([x0 + 6, y0 + 6, x0 + 116, y0 + 28], fill=(18, 20, 23))
        draw.text((x0 + 12, y0 + 11), f"#{idx + 1:02d}  t={ts:.2f}s", fill=(255, 255, 255), font=font)

    if out_path is None:
        REF_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        out_path = REF_CACHE_DIR / f"{local_src.stem}_sequence_{len(sampled)}f.jpg"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_path, quality=92)
    return {
        "ok": True,
        "source": str(local_src),
        "frames_extracted": len(sampled),
        "timestamps_s": [round(ts, 3) for _, ts in sampled],
        "contact_sheet": str(out_path),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Extract sequential frames from GIF/WebP/Video Eyecannndy references (CPU-only).")
    ap.add_argument("--source", required=True, help="Local .gif/.webp/.mp4 path OR Eyecannndy/direct animation URL")
    ap.add_argument("--frames", type=int, default=8, help="Number of sequential frames (default: 8)")
    ap.add_argument("--output", type=Path, default=None, help="Output sequence sheet JPG path")
    ap.add_argument("--save-frames-dir", type=Path, default=None, help="Optional folder for individual numbered frames")
    args = ap.parse_args()
    res = build_sequence_sheet(args.source, n_frames=max(2, args.frames), out_path=args.output, save_frames_dir=args.save_frames_dir)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
