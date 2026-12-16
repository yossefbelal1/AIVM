#!/usr/bin/env python3
"""Scan, measure, deduplicate, and index reference Posts, Stories, and Reels (v2.0 Dynamic).

Upgrades:
- Windows/Arabic-path safe NTFS hard links with automatic `shutil.copy2` cross-drive fallback.
- Bounded concurrency (`max_workers=2`) and checkpointing (`--resume`).
- Single-source-of-truth video telemetry via `reverse_engine.telemetry_extractor`.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

TEMPLATES_DIR = Path(__file__).resolve().parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

from reverse_engine.paths import resolve_library_root, resolve_workspace  # noqa: E402
from reverse_engine.telemetry_extractor import extract_full_telemetry, probe_video_meta  # noqa: E402
from reverse_engine.universal_analyzer import (  # noqa: E402
    build_universal_blueprint,
    export_vision_packet,
    run_gemini_vision_review,
    update_global_effects_library,
)

ROOT = TEMPLATES_DIR.parent
REF_ROOT = resolve_library_root(None, ROOT)
SORTED_ROOT = REF_ROOT / "Sorted"
SHEETS_DIR = REF_ROOT / "_sheets"
ANALYSIS_ROOT = REF_ROOT / "analysis"
INDEX_JSON = REF_ROOT / "references_index.json"
GLOBAL_LIB = REF_ROOT / "GLOBAL_EFFECTS_LIBRARY.json"
PATTERNS_MD = REF_ROOT / "LEARNED_PATTERNS.md"

BUCKETS = ("01_Posts", "02_Stories", "03_Reels")
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}
VIDEO_EXTS = {".mp4", ".mov", ".m4v", ".webm"}


def sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def run_utf8(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def safe_link_or_copy(src: Path, dst: Path) -> str:
    """Create zero-space NTFS hard link; fall back to shutil.copy2 across drives."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        dst.unlink()
    try:
        os.link(src, dst)
        return "hardlink"
    except OSError:
        shutil.copy2(src, dst)
        return "copy"


def analyze_image(path: Path) -> dict:
    with Image.open(path) as im:
        w, h = im.size
        rgb = im.convert("RGB").resize((64, 64))
        arr = np.asarray(rgb, dtype=np.float32).reshape(-1, 3)
    mean_c = arr.mean(axis=0).astype(int)
    luma = float((0.299 * arr[:, 0] + 0.587 * arr[:, 1] + 0.114 * arr[:, 2]).mean())
    hex_dom = f"#{mean_c[0]:02X}{mean_c[1]:02X}{mean_c[2]:02X}"
    ar = "9:16" if h > w * 1.4 else ("4:5" if h > w * 1.05 else ("16:9" if w > h * 1.4 else "1:1"))
    mood = "dark_moody" if luma < 85 else ("bright_clean" if luma > 165 else "warm_balanced")
    return {
        "kind": "image",
        "width": w,
        "height": h,
        "aspect": ar,
        "mean_hex": hex_dom,
        "mean_luma": round(luma, 1),
        "auto_lighting_tag": mood,
    }


def analyze_video_fast(path: Path) -> dict:
    meta = probe_video_meta(path)
    dur = meta.get("duration_sec", 0.0)
    return {
        "kind": "video",
        "width": meta.get("width", 0),
        "height": meta.get("height", 0),
        "aspect": meta.get("aspect_ratio", "other"),
        "duration_s": dur,
        "has_audio": meta.get("has_audio", False),
        "auto_pacing_tag": "needs_deep_blueprint",
    }


def make_contact_sheets(bucket: str, records: list[dict]) -> list[str]:
    if not records:
        return []
    SHEETS_DIR.mkdir(parents=True, exist_ok=True)
    sheets = []
    tw, th, hdr_h = 220, 220, 22
    per_sheet = 16
    cols = 4
    for i in range(0, len(records), per_sheet):
        batch = records[i : i + per_sheet]
        rows = (len(batch) + cols - 1) // cols
        canvas = Image.new("RGB", (cols * (tw + 10) + 10, rows * (th + hdr_h + 10) + 10), (20, 20, 24))
        dr = ImageDraw.Draw(canvas)
        for idx, rec in enumerate(batch):
            r_p, c_p = idx // cols, idx % cols
            x0, y0 = 10 + c_p * (tw + 10), 10 + r_p * (th + hdr_h + 10)
            src = REF_ROOT / rec["rel_path"]
            tag = f"{rec['id']} {Path(rec['rel_path']).name[:22]}"
            dr.text((x0, y0), tag, fill=(140, 230, 255))
            if rec["kind"] == "image":
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    im.thumbnail((tw, th))
                    canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + hdr_h + (th - im.height) // 2))
            else:
                tmp = SHEETS_DIR / f"_tmp_{rec['id']}.jpg"
                t_mid = max(0.2, (rec.get("duration_s") or 2.0) * 0.35)
                run_utf8([
                    "ffmpeg", "-y", "-hide_banner", "-ss", f"{t_mid:.2f}", "-i", str(src),
                    "-frames:v", "1", "-vf", f"scale={tw}:{th}:force_original_aspect_ratio=decrease",
                    str(tmp),
                ])
                if tmp.exists():
                    with Image.open(tmp) as im:
                        canvas.paste(im, (x0 + (tw - im.width) // 2, y0 + hdr_h + (th - im.height) // 2))
                    tmp.unlink(missing_ok=True)
        out_p = SHEETS_DIR / f"{bucket}_sheet_{i // per_sheet + 1}.jpg"
        canvas.save(out_p, quality=88)
        sheets.append(str(out_p))
    return sheets


def build_sorted_links(records: list[dict]) -> dict[str, int]:
    if SORTED_ROOT.exists():
        shutil.rmtree(SORTED_ROOT, ignore_errors=True)
    counts = {"hardlink": 0, "copy": 0}
    for rec in records:
        if rec.get("duplicate_of"):
            continue
        bucket = rec["bucket"]
        cats = list(rec.get("categories") or [])
        if not cats:
            auto_tag = rec.get("auto_pacing_tag") or rec.get("auto_lighting_tag") or "Unsorted"
            cats = [f"{auto_tag}_{rec.get('aspect', 'any')}"]
        src = (REF_ROOT / rec["rel_path"]).resolve()
        if not src.exists():
            continue
        stem = re.sub(r"[^a-zA-Z0-9_-]+", "_", Path(rec["rel_path"]).stem)[:40]
        ext = src.suffix
        for c in cats:
            c_dir = SORTED_ROOT / bucket / re.sub(r"[^a-zA-Z0-9_-]+", "_", c)
            dst = c_dir / f"{rec['id']}_{stem}{ext}"
            mode = safe_link_or_copy(src, dst)
            counts[mode] += 1
    return counts


def _deep_analyze_one(rec: dict, use_vision_api: bool = False) -> dict:
    """Bounded worker for checkpointed deep telemetry + universal blueprint + vision_packet extraction."""
    vid_path = REF_ROOT / rec["rel_path"]
    ref_id = rec.get("analysis_id") or f"REF-{rec['id'].upper()}"
    out_dir = ANALYSIS_ROOT / ref_id
    bp_path = out_dir / "universal_blueprint.json"
    tel_path = out_dir / "telemetry.json"
    vp_path = out_dir / "vision_packet.json"
    meta_path = out_dir / ".analysis_meta.json"

    if meta_path.exists() and bp_path.exists() and tel_path.exists():
        prev = json.loads(meta_path.read_text(encoding="utf-8-sig"))
        if prev.get("hash16") == rec["hash16"]:
            if not vp_path.exists():
                tel_existing = json.loads(tel_path.read_text(encoding="utf-8-sig"))
                export_vision_packet(tel_existing, out_dir)
            return {"id": ref_id, "status": "checkpoint_skipped", "blueprint": str(bp_path), "vision_packet": str(vp_path)}

    telemetry = extract_full_telemetry(vid_path, out_dir, project_root=ROOT)
    export_vision_packet(telemetry, out_dir)
    vision_ov = None
    if use_vision_api and telemetry.get("dense_shots_sheet"):
        try:
            vision_ov = run_gemini_vision_review(telemetry, Path(telemetry["dense_shots_sheet"]))
        except Exception:
            vision_ov = None
    bp = build_universal_blueprint(telemetry, bp_path, vision_overrides=vision_ov)
    meta_path.write_text(json.dumps({
        "id": ref_id,
        "video": str(vid_path),
        "hash16": rec["hash16"],
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"id": ref_id, "status": "analyzed", "blueprint": str(bp_path), "vision_packet": str(vp_path), "bp": bp, "telemetry": telemetry}


def main() -> int:
    global ROOT, REF_ROOT, SORTED_ROOT, SHEETS_DIR, ANALYSIS_ROOT, INDEX_JSON, GLOBAL_LIB, PATTERNS_MD
    ap = argparse.ArgumentParser(description="Analyze and index reference Posts, Stories, and Reels (v2.5).")
    ap.add_argument("--scan", action="store_true", help="Scan 01_Posts, 02_Stories, 03_Reels and generate sheets + links")
    ap.add_argument("--deep", action="store_true", help="Also run bounded deep telemetry + universal_blueprint + vision_packet")
    ap.add_argument("--vision-api", action="store_true", help="Run Gemini Vision API during --deep if GEMINI_API_KEY is set")
    ap.add_argument("--max-workers", type=int, default=2, help="Bounded concurrency for --deep (default: 2)")
    ap.add_argument("--workspace", type=Path, default=None, help="Optional workspace root (or VIDEO_REVERSE_WORKSPACE)")
    ap.add_argument("--library-path", type=Path, default=None, help="Optional references library root (or VIDEO_REVERSE_LIB)")
    args = ap.parse_args()

    ROOT = resolve_workspace(args.workspace)
    REF_ROOT = resolve_library_root(args.library_path, ROOT)
    SORTED_ROOT = REF_ROOT / "Sorted"
    SHEETS_DIR = REF_ROOT / "_sheets"
    ANALYSIS_ROOT = REF_ROOT / "analysis"
    INDEX_JSON = REF_ROOT / "references_index.json"
    GLOBAL_LIB = REF_ROOT / "GLOBAL_EFFECTS_LIBRARY.json"
    PATTERNS_MD = REF_ROOT / "LEARNED_PATTERNS.md"

    existing_meta = {}
    if INDEX_JSON.exists():
        old = json.loads(INDEX_JSON.read_text(encoding="utf-8-sig"))
        existing_meta = {r["hash16"]: r for r in old.get("items", []) if "hash16" in r}

    items: list[dict] = []
    seen_hashes: dict[str, str] = {}
    all_sheets: list[str] = []

    for bucket in BUCKETS:
        bdir = REF_ROOT / bucket
        bdir.mkdir(parents=True, exist_ok=True)
        bucket_recs = []
        for p in sorted(bdir.rglob("*")):
            if not p.is_file():
                continue
            ext = p.suffix.lower()
            if ext not in IMAGE_EXTS and ext not in VIDEO_EXTS:
                continue
            h16 = sha256_short(p)
            rel = str(p.relative_to(REF_ROOT)).replace("\\", "/")
            dup_of = seen_hashes.get(h16)
            seen_hashes.setdefault(h16, rel)

            meta = analyze_image(p) if ext in IMAGE_EXTS else analyze_video_fast(p)
            prev = existing_meta.get(h16, {})
            rec = {
                "id": f"{bucket[:2]}_{len(bucket_recs) + 1:03d}",
                "bucket": bucket,
                "rel_path": rel,
                "hash16": h16,
                "duplicate_of": dup_of,
                "categories": prev.get("categories", []),
                "visual_notes": prev.get("visual_notes", ""),
                "learned_takeaways": prev.get("learned_takeaways", ""),
                "analysis_id": prev.get("analysis_id"),
                "universal_blueprint_path": prev.get("universal_blueprint_path"),
                "telemetry_path": prev.get("telemetry_path"),
                "has_universal_blueprint": prev.get("has_universal_blueprint", False),
                **meta,
            }
            items.append(rec)
            bucket_recs.append(rec)
        all_sheets.extend(make_contact_sheets(bucket, bucket_recs))

    deep_results = []
    vision_packets = []
    if args.deep:
        vid_recs = [r for r in items if r["kind"] == "video" and not r.get("duplicate_of")]
        workers = max(1, min(args.max_workers, 2))
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for res in ex.map(lambda r: _deep_analyze_one(r, args.vision_api), vid_recs):
                deep_results.append({"id": res["id"], "status": res["status"], "blueprint": res["blueprint"], "vision_packet": res["vision_packet"]})
                vision_packets.append(res["vision_packet"])
                if "bp" in res:
                    update_global_effects_library(res["bp"], GLOBAL_LIB, res["id"])
                    for r in items:
                        if (r.get("analysis_id") or f"REF-{r['id'].upper()}") == res["id"]:
                            r["analysis_id"] = res["id"]
                            try:
                                r["universal_blueprint_path"] = str(Path(res["blueprint"]).relative_to(ROOT)).replace("\\", "/")
                            except ValueError:
                                r["universal_blueprint_path"] = str(res["blueprint"]).replace("\\", "/")
                            r["has_universal_blueprint"] = True
                            r["detected_bpm"] = res["telemetry"]["meta"].get("detected_bpm", 0)
                            r["avg_shot_s"] = res["telemetry"]["meta"].get("avg_shot_duration_sec", 0)
        (ANALYSIS_ROOT / "batch_vision_manifest.json").write_text(
            json.dumps({"total_packets": len(vision_packets), "packets": vision_packets}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    link_counts = build_sorted_links(items)
    INDEX_JSON.write_text(json.dumps({
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "total_references": len(items),
        "counts_by_bucket": {b: sum(1 for x in items if x["bucket"] == b) for b in BUCKETS},
        "sorted_links": link_counts,
        "contact_sheets": all_sheets,
        "items": items,
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    print(json.dumps({
        "ok": True,
        "total_references": len(items),
        "counts": {b: sum(1 for x in items if x["bucket"] == b) for b in BUCKETS},
        "sorted_links": link_counts,
        "deep_analyzed": deep_results,
        "sheets": all_sheets,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
