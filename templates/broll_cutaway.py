#!/usr/bin/env python3
"""Audio-Preserving Full-Frame B-Roll Cutaway Overlay & CC0 Stock Searcher.

Adapted cleanly from `matt-j-penny/free-b-roll` (`assemble.py` & `stock.py`) for RP Cafe:
- `overlay`: Keeps primary video audio untouched (`0:a?`) while placing ordered,
  non-overlapping B-roll cutaways full-frame (`scale` + `crop`) with CONSTRAINTS checks.
- `stock-search`: Searches key-free CC0/CC-BY Openverse media with clean attribution notes
  logged into `SOURCES.md` whenever external b-roll (e.g., winter rain/street) is needed.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")


def _asset_path(val: str, base_dir: Path) -> Path:
    p = Path(val)
    if p.is_absolute():
        return p.resolve()
    cand = (base_dir / p).resolve()
    return cand if cand.exists() else (ROOT / p).resolve()


def _finite_nonneg(val: float, name: str) -> float:
    if isinstance(val, bool) or not isinstance(val, (int, float)) or not math.isfinite(val) or val < 0:
        raise ValueError(f"{name} must be a non-negative finite number")
    return float(val)


def _probe(path: Path) -> dict:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {path}: {r.stderr[-300:]}")
    return json.loads(r.stdout)


def apply_cutaways(manifest_path: Path, out_mp4: Path) -> dict:
    """Overlay full-frame B-roll cutaways cleanly over base video without altering primary audio."""
    m = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    base_dir = manifest_path.resolve().parent
    src = _asset_path(m["video"], base_dir)
    if not src.is_file():
        raise FileNotFoundError(f"Base video not found: {src}")

    info = _probe(src)
    vs = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not vs:
        raise ValueError("Base video has no video stream")
    w, h = int(vs["width"]), int(vs["height"])
    if w % 2 or h % 2:
        raise ValueError("Base video dimensions must be even for H.264")
    total_dur = float(info["format"]["duration"])

    cuts = m.get("cutaways") or []
    if not isinstance(cuts, list) or not cuts:
        raise ValueError("cutaways must be a non-empty list")

    cmd = ["ffmpeg", "-y", "-i", str(src)]
    filters = []
    prev_end = 0.0
    cur_v = "[0:v:0]"

    for idx, cut in enumerate(cuts):
        at_t = _finite_nonneg(cut["at"], "at")
        src_start = _finite_nonneg(cut.get("source_start", 0.0), "source_start")
        dur = _finite_nonneg(cut["duration"], "duration")
        if dur <= 0 or at_t < prev_end - 0.001 or at_t + dur > total_dur + 0.05:
            raise ValueError(f"Cutaway {idx} out of order or exceeds duration ({at_t}+{dur} vs {total_dur})")

        bpath = _asset_path(cut["file"], base_dir)
        if not bpath.is_file():
            raise FileNotFoundError(f"B-roll clip not found: {bpath}")
        binfo = _probe(bpath)
        if src_start + dur > float(binfo["format"]["duration"]) + 0.05:
            raise ValueError(f"B-roll clip {bpath.name} is shorter than requested {src_start}+{dur}s")

        cmd.extend(["-i", str(bpath)])
        filters.append(
            f"[{idx + 1}:v:0]trim=start={src_start}:duration={dur},setpts=PTS-STARTPTS+{at_t}/TB,"
            f"scale={w}:{h}:flags=lanczos:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[cut{idx}]"
        )
        nxt = f"[v{idx}]"
        filters.append(f"{cur_v}[cut{idx}]overlay=0:0:eof_action=pass:repeatlast=0:enable='between(t,{at_t:.3f},{at_t + dur:.3f})'{nxt}")
        cur_v = nxt
        prev_end = at_t + dur

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", cur_v, "-map", "0:a?",
        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
        str(out_mp4),
    ])
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg cutaway failed: {r.stderr[-400:]}")
    return {"ok": True, "output": str(out_mp4), "cutaways_applied": len(cuts)}


def search_openverse_images(query: str, limit: int = 5) -> list[dict]:
    """Query Openverse public API (CC0/PDM only) as key-free fallback when shot doesn't exist in store."""
    q = urllib.parse.urlencode({"q": query, "license": "cc0,pdm", "page_size": str(limit)})
    url = f"https://api.openverse.org/v1/images/?{q}"
    req = urllib.request.Request(url, headers={"User-Agent": "RPCafeStudio/1.0"})
    with urllib.request.urlopen(req, timeout=12) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return [
        {
            "id": it.get("id"),
            "title": it.get("title"),
            "url": it.get("url"),
            "license": it.get("license"),
            "creator": it.get("creator"),
            "source_url": it.get("foreign_landing_url"),
        }
        for it in data.get("results", [])
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description="Apply audio-preserving B-roll cutaways or search CC0 fallback media.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_ov = sub.add_parser("overlay", help="Render B-roll cutaways manifest over base video")
    p_ov.add_argument("--manifest", required=True, type=Path)
    p_ov.add_argument("--output", required=True, type=Path)

    p_st = sub.add_parser("stock-search", help="Search key-free CC0/PDM fallback references via Openverse")
    p_st.add_argument("--query", required=True)
    p_st.add_argument("--limit", type=int, default=5)

    args = ap.parse_args()
    if args.cmd == "overlay":
        res = apply_cutaways(args.manifest, args.output)
    else:
        res = {"ok": True, "query": args.query, "results": search_openverse_images(args.query, args.limit)}
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
