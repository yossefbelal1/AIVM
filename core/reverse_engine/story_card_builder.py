#!/usr/bin/env python3
"""v4.7 Narrative Story Card Generator & Merger (`story_card_builder.py` — 0 MB VRAM).

100% project-agnostic Layer-1 tool:
1. Computes OpenCV-measured `clean_text_zone` (`top_third | bottom_third | right_side | left_side | none`)
   avoiding busy objects/edges for both videos and photos.
2. Generates sequential `story_batches/batch_XX.jpg` contact sheets (8–10 units per sheet):
   - Videos/segments: 4-frame chronological strip (10%, 35%, 65%, 90%) with exact ID + seconds.
   - Photos: Full frame + subtle Rule-of-Thirds overlay + `clean_text_zone` guide box.
3. Merges verified `story_card` dictionaries into `ASSET_INTELLIGENCE.json` with `--resume` idempotency
   and optional local lightweight VLM hook (`qwen3-vl:2b` via Ollama if installed in future environments).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw

RE_DIR = Path(__file__).absolute().parent
if str(RE_DIR) not in sys.path:
    sys.path.insert(0, str(RE_DIR))

import resource_governor  # noqa: E402

DEFAULT_BATCH_SIZE = 9
REQUIRED_STORY_KEYS = (
    "media_type",
    "short_story",
    "event_beats",
    "visible_details_and_brands",
    "emotional_vibe",
    "clean_text_zone",
    "best_creative_uses",
    "story_fit_keywords",
)


def detect_clean_text_zone(frame_bgr: np.ndarray | None, objs: list[dict[str, Any]] | None = None) -> tuple[str, dict[str, float]]:
    """Measure edge clutter + brightness uniformity + object occupancy across safe overlay zones (0 VRAM)."""
    if frame_bgr is None or frame_bgr.size == 0:
        return "top_third", {}

    frame_bgr = resource_governor.resize_to_proxy(frame_bgr)
    small = cv2.resize(frame_bgr, (270, 480), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    edges = (cv2.Canny(cv2.GaussianBlur(gray, (5, 5), 1.0), 60, 150) > 0).astype(np.float32)
    h, w = gray.shape

    # Safe margin inside 9:16 frame avoiding Instagram UI chrome at very bottom right/bottom edge
    zones = {
        "top_third": (0, 0, w, int(h * 0.30)),
        "bottom_third": (0, int(h * 0.64), int(w * 0.86), int(h * 0.90)),
        "right_side": (int(w * 0.54), int(h * 0.14), w, int(h * 0.72)),
        "left_side": (0, int(h * 0.14), int(w * 0.46), int(h * 0.72)),
    }

    obj_boxes: list[tuple[float, float, float, float]] = []
    for o in (objs or []):
        if float(o.get("conf", 0.0)) < 0.18:
            continue
        cx, cy = float(o.get("cx", 0.5)) * w, float(o.get("cy", 0.5)) * h
        bw, bh = float(o.get("w", 0.2)) * w, float(o.get("h", 0.2)) * h
        # Skip huge full-frame boxes like entire room/car body covering 80%+
        if float(o.get("area_ratio", 0.0)) >= 0.75:
            continue
        obj_boxes.append((cx - bw * 0.5, cy - bh * 0.5, cx + bw * 0.5, cy + bh * 0.5))

    scores: dict[str, float] = {}
    for zname, (x1, y1, x2, y2) in zones.items():
        z_area = float(max(1, (x2 - x1) * (y2 - y1)))
        clutter = float(edges[y1:y2, x1:x2].mean())
        luma_std = float(gray[y1:y2, x1:x2].std()) / 90.0
        occ = 0.0
        for ox1, oy1, ox2, oy2 in obj_boxes:
            ix1, iy1 = max(x1, ox1), max(y1, oy1)
            ix2, iy2 = min(x2, ox2), min(y2, oy2)
            if ix2 > ix1 and iy2 > iy1:
                occ += ((ix2 - ix1) * (iy2 - iy1)) / z_area
        # Lower score == cleaner open background zone for typography / Liquid Glass HUD
        penalty = clutter * 1.4 + luma_std * 0.55 + min(1.0, occ) * 1.25
        # Slight editorial preference for top_third or bottom_third in vertical 9:16
        if zname in ("top_third", "bottom_third"):
            penalty -= 0.06
        scores[zname] = round(1.0 - min(1.0, max(0.0, penalty)), 3)

    best_zone, best_score = max(scores.items(), key=lambda kv: kv[1])
    if best_score < 0.28:
        return "none", scores
    return best_zone, scores


def _sample_video_frames(rec: dict[str, Any], pcts: tuple[float, ...] = (0.10, 0.35, 0.65, 0.90)) -> list[tuple[float, np.ndarray | None]]:
    p = Path(str(rec.get("path") or ""))
    if not p.exists():
        return [(pct, None) for pct in pcts]
    cap = cv2.VideoCapture(str(p))
    if not cap.isOpened():
        return [(pct, None) for pct in pcts]
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    nf = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)
    ss_s = float(rec.get("ss_s") or 0.0)
    en_s = float(rec["end_s"]) if rec.get("end_s") is not None else ((nf - 1) / max(1.0, fps))
    span = max(0.2, en_s - ss_s)

    out: list[tuple[float, np.ndarray | None]] = []
    for pct in pcts:
        t_s = ss_s + pct * span
        fi = min(max(0, nf - 1), max(0, int(round(t_s * fps))))
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, frm = cap.read()
        out.append((round(t_s, 2), resource_governor.resize_to_proxy(frm) if (ok and frm is not None) else None))
    cap.release()
    return out


def _draw_thirds_and_zone(im: Image.Image, zone: str) -> Image.Image:
    dr = ImageDraw.Draw(im, "RGBA")
    w, h = im.size
    # Subtle rule-of-thirds lines
    for frac in (1.0 / 3.0, 2.0 / 3.0):
        x = int(round(w * frac))
        y = int(round(h * frac))
        dr.line([(x, 0), (x, h)], fill=(255, 255, 255, 85), width=1)
        dr.line([(0, y), (w, y)], fill=(255, 255, 255, 85), width=1)
    zone_rects = {
        "top_third": (4, 4, w - 4, int(h * 0.31)),
        "bottom_third": (4, int(h * 0.64), int(w * 0.88), int(h * 0.90)),
        "right_side": (int(w * 0.54), int(h * 0.14), w - 4, int(h * 0.72)),
        "left_side": (4, int(h * 0.14), int(w * 0.46), int(h * 0.72)),
    }
    if zone in zone_rects:
        r = zone_rects[zone]
        dr.rectangle(r, outline=(70, 255, 130, 210), width=3)
    return im


def build_story_batches(
    intel_path: Path,
    out_dir: Path | None = None,
    batch_size: int = DEFAULT_BATCH_SIZE,
    resume: bool = True,
) -> dict[str, Any]:
    resource_governor.govern_runtime(cleanup_dir=intel_path.parent)
    intel = json.loads(intel_path.read_text(encoding="utf-8-sig"))
    assets: list[dict[str, Any]] = intel.get("assets") or []
    b_dir = out_dir or (intel_path.parent / "story_batches")
    b_dir.mkdir(parents=True, exist_ok=True)

    pending: list[dict[str, Any]] = []
    for a in assets:
        sc = a.get("story_card")
        if resume and isinstance(sc, dict) and all(k in sc for k in REQUIRED_STORY_KEYS) and str(sc.get("short_story", "")).strip():
            continue
        pending.append(a)

    # Measure clean_text_zone & build batch image sheets (width cleanly scaled for visual reading)
    thumb_w, thumb_h = 180, 320
    row_h = thumb_h + 44
    sheet_w = 4 * thumb_w + 64
    manifest_batches: list[dict[str, Any]] = []

    for b_idx in range(0, len(pending), batch_size):
        chunk = pending[b_idx : b_idx + batch_size]
        batch_num = (b_idx // batch_size) + 1
        batch_img_path = b_dir / f"batch_{batch_num:02d}.jpg"
        canvas = Image.new("RGB", (sheet_w, len(chunk) * row_h + 16), (16, 18, 22))
        dr = ImageDraw.Draw(canvas)
        batch_items: list[dict[str, Any]] = []

        for r_i, a in enumerate(chunk):
            y0 = 8 + r_i * row_h
            mtype = a.get("media_type", "video")
            all_objs = (a.get("entry_objects") or []) + (a.get("mid_objects") or []) + (a.get("exit_objects") or [])
            if mtype == "video":
                samples = _sample_video_frames(a, (0.10, 0.35, 0.65, 0.90))
                rep_frm = next((f for _, f in samples if f is not None), None)
                cz, z_scores = detect_clean_text_zone(rep_frm, all_objs)
                header = f"{a['id']} | VIDEO {a.get('dur_s', 0)}s | {a.get('usage_role','')} | zone={cz} | {str(a.get('note',''))[:52]}"
                dr.text((10, y0), header, fill=(255, 210, 80))
                for c_i, (t_s, frm) in enumerate(samples):
                    if frm is not None:
                        im = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).resize((thumb_w, thumb_h))
                        x0 = 10 + c_i * (thumb_w + 10)
                        canvas.paste(im, (x0, y0 + 20))
                        dr.text((x0 + 4, y0 + 24), f"{t_s:.2f}s", fill=(0, 255, 175))
            else:
                p = Path(str(a.get("path") or ""))
                frm = None
                if p.exists():
                    try:
                        # Handle Windows Unicode/Arabic paths safely via np.fromfile + imdecode
                        raw = np.fromfile(str(p), dtype=np.uint8)
                        frm = cv2.imdecode(raw, cv2.IMREAD_COLOR)
                        if frm is not None:
                            frm = resource_governor.resize_to_proxy(frm)
                    except Exception:
                        frm = None
                cz, z_scores = detect_clean_text_zone(frm, all_objs)
                header = f"{a['id']} | PHOTO | {a.get('usage_role','')} | zone={cz} | {str(a.get('note',''))[:56]}"
                dr.text((10, y0), header, fill=(130, 220, 255))
                if frm is not None:
                    fh, fw = frm.shape[:2]
                    target_h = thumb_h
                    target_w = max(140, min(thumb_w * 2, int(round(target_h * (fw / max(1, fh))))))
                    im = Image.fromarray(cv2.cvtColor(frm, cv2.COLOR_BGR2RGB)).resize((target_w, target_h))
                    im = _draw_thirds_and_zone(im, cz)
                    canvas.paste(im, (10, y0 + 20))

            batch_items.append({
                "id": a["id"],
                "source_file": a.get("source_file"),
                "media_type": mtype,
                "dur_s": a.get("dur_s", 0.0),
                "note": a.get("note", ""),
                "tag": a.get("tag", ""),
                "recommended_clean_text_zone": cz,
                "zone_scores": z_scores,
                "shot_size": a.get("shot_size"),
                "motion_physics": (a.get("motion_physics") or {}).get("dominant"),
                "camera_angle": (a.get("cinematography") or {}).get("camera_angle"),
                "lighting": (a.get("lighting_and_time") or {}).get("setting_type"),
                "primary_action": (a.get("events_and_subjects") or {}).get("primary_action"),
                "objects": sorted({o["label"] for o in all_objs if float(o.get("conf", 0)) >= 0.20}),
            })

        canvas.save(batch_img_path, quality=86)
        manifest_batches.append({
            "batch": batch_num,
            "image_path": str(batch_img_path).replace("\\", "/"),
            "count": len(chunk),
            "items": batch_items,
        })

    manifest = {
        "schema_version": "4.7",
        "intel_path": str(intel_path).replace("\\", "/"),
        "total_assets": len(assets),
        "pending_story_cards": len(pending),
        "batch_size": batch_size,
        "batch_count": len(manifest_batches),
        "batches": manifest_batches,
    }
    man_path = b_dir / "batches_manifest.json"
    man_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "manifest_path": str(man_path).replace("\\", "/"),
        "total_assets": len(assets),
        "pending_story_cards": len(pending),
        "batch_count": len(manifest_batches),
        "batch_images": [b["image_path"] for b in manifest_batches],
    }


def merge_story_cards(intel_path: Path, cards_sources: list[Path], resume: bool = True) -> dict[str, Any]:
    intel = json.loads(intel_path.read_text(encoding="utf-8-sig"))
    assets = intel.get("assets") or []

    card_map: dict[str, dict[str, Any]] = {}
    files_to_read: list[Path] = []
    for src in cards_sources:
        if src.is_dir():
            files_to_read.extend(sorted(src.glob("*_cards*.json")))
        elif src.exists():
            files_to_read.append(src)

    for fp in files_to_read:
        data = json.loads(fp.read_text(encoding="utf-8-sig"))
        rows = data if isinstance(data, list) else (data.get("cards") or list(data.values()) if isinstance(data, dict) and "cards" not in data else data.get("cards", []))
        if isinstance(data, dict) and "cards" not in data and all(isinstance(v, dict) and "short_story" in v for v in data.values()):
            for k, v in data.items():
                card_map[str(k)] = v
        elif isinstance(rows, list):
            for r in rows:
                if isinstance(r, dict) and "id" in r:
                    card_map[str(r["id"])] = r.get("story_card") if isinstance(r.get("story_card"), dict) else r

    merged = 0
    skipped = 0
    for a in assets:
        aid = a.get("id")
        if resume and isinstance(a.get("story_card"), dict) and all(k in a["story_card"] for k in REQUIRED_STORY_KEYS):
            skipped += 1
            continue
        raw_c = card_map.get(aid)
        if not raw_c:
            continue
        mtype = a.get("media_type", "video")
        sc = {
            "media_type": raw_c.get("media_type", mtype),
            "short_story": str(raw_c.get("short_story", "")).strip(),
            "event_beats": [] if mtype == "photo" else list(raw_c.get("event_beats") or []),
            "visible_details_and_brands": list(raw_c.get("visible_details_and_brands") or []),
            "emotional_vibe": str(raw_c.get("emotional_vibe", "trustworthy")),
            "clean_text_zone": str(raw_c.get("clean_text_zone", "top_third")),
            "best_creative_uses": list(raw_c.get("best_creative_uses") or []),
            "story_fit_keywords": list(raw_c.get("story_fit_keywords") or []),
        }
        if not sc["short_story"]:
            continue
        a["story_card"] = sc
        merged += 1

    complete = sum(
        1 for a in assets
        if isinstance(a.get("story_card"), dict) and all(k in a["story_card"] for k in REQUIRED_STORY_KEYS) and str(a["story_card"].get("short_story", "")).strip()
    )
    intel["schema_version"] = "4.7"
    intel["story_cards_complete"] = complete
    intel_path.write_text(json.dumps(intel, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"total_assets": len(assets), "newly_merged": merged, "already_complete": skipped, "story_cards_complete": complete}


def main() -> int:
    ap = argparse.ArgumentParser(description="v4.7 Narrative Story Card Batch Builder & Merger (0 VRAM)")
    ap.add_argument("--intel", required=True, type=Path, help="Path to ASSET_INTELLIGENCE.json")
    ap.add_argument("--out-dir", type=Path, default=None, help="Output folder for batch_XX.jpg sheets")
    ap.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    ap.add_argument("--merge-cards", nargs="*", type=Path, default=None, help="JSON file(s) or folder containing story cards to merge")
    ap.add_argument("--no-resume", action="store_true")
    args = ap.parse_args()

    resource_governor.govern_runtime()
    if args.merge_cards:
        res = merge_story_cards(args.intel, args.merge_cards, resume=not args.no_resume)
    else:
        res = build_story_batches(args.intel, args.out_dir, batch_size=args.batch_size, resume=not args.no_resume)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
