#!/usr/bin/env python3
"""Universal Reference Video Reverse-Engineering CLI (v2.0 Project-Agnostic).

Pipeline:
1. Extract single-source-of-truth `telemetry.json` + `dense_shots_sheet.jpg`
   (`rea-video` shot boundaries + `librosa` BPM/drops + OpenCV RANSAC camera motion).
2. Generate neutral `universal_blueprint.json` (canonical `fx.*` IDs, zero brand/engine lock-in).
3. Update `GLOBAL_EFFECTS_LIBRARY.json` across all analyzed videos.
4. Supports checkpointing (skips matching SHA-256 unless `--force`) and Vision override merging (`--vision-json`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

from reverse_engine.paths import resolve_library_root, resolve_workspace  # noqa: E402
from reverse_engine.telemetry_extractor import extract_full_telemetry  # noqa: E402
from reverse_engine.universal_analyzer import (  # noqa: E402
    build_universal_blueprint,
    export_vision_packet,
    run_gemini_vision_review,
    update_global_effects_library,
)

ROOT = TEMPLATES_DIR.parent


def sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def update_index(ref_id: str, out_dir: Path, h16: str, telemetry: dict, index_json: Path, workspace_root: Path) -> None:
    if not index_json.exists():
        return
    data = json.loads(index_json.read_text(encoding="utf-8-sig"))
    try:
        rel_dir = str(out_dir.relative_to(workspace_root)).replace("\\", "/")
    except ValueError:
        rel_dir = str(out_dir).replace("\\", "/")
    for item in data.get("items", []):
        if item.get("hash16") == h16:
            item["analysis_id"] = ref_id
            item["analysis_dir"] = rel_dir
            item["telemetry_path"] = f"{rel_dir}/telemetry.json"
            item["universal_blueprint_path"] = f"{rel_dir}/universal_blueprint.json"
            item["has_universal_blueprint"] = (out_dir / "universal_blueprint.json").exists()
            item["detected_bpm"] = telemetry.get("meta", {}).get("detected_bpm", 0)
    index_json.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description="Project-agnostic reference reverse-engineering (v2.5).")
    ap.add_argument("--video", type=Path, help="Path to reference video file")
    ap.add_argument("--id", required=True, help="Analysis ID folder name (e.g. REF-REEL-001)")
    ap.add_argument("--workspace", type=Path, default=None, help="Optional workspace root (or VIDEO_REVERSE_WORKSPACE)")
    ap.add_argument("--library-path", type=Path, default=None, help="Optional references library root (or VIDEO_REVERSE_LIB)")
    ap.add_argument("--force", action="store_true", help="Re-run even if matching SHA-256 checkpoint exists")
    ap.add_argument("--vision-json", type=Path, help="Optional Vision/VLM review JSON to merge into universal_blueprint.json")
    ap.add_argument("--vision-api", action="store_true", help="Run Gemini Vision API automatically if GEMINI_API_KEY is set")
    args = ap.parse_args()

    ws_root = resolve_workspace(args.workspace)
    ref_root = resolve_library_root(args.library_path, ws_root)
    analysis_root = ref_root / "analysis"
    index_json = ref_root / "references_index.json"
    global_lib = ref_root / "GLOBAL_EFFECTS_LIBRARY.json"

    out_dir = analysis_root / args.id
    out_dir.mkdir(parents=True, exist_ok=True)
    meta_file = out_dir / ".analysis_meta.json"
    tel_path = out_dir / "telemetry.json"
    bp_path = out_dir / "universal_blueprint.json"
    vp_path = out_dir / "vision_packet.json"

    if args.vision_json and tel_path.exists():
        telemetry = json.loads(tel_path.read_text(encoding="utf-8-sig"))
        if not vp_path.exists():
            export_vision_packet(telemetry, out_dir)
        overrides = json.loads(args.vision_json.read_text(encoding="utf-8-sig"))
        bp = build_universal_blueprint(telemetry, bp_path, vision_overrides=overrides)
        lib = update_global_effects_library(bp, global_lib, args.id)
        print(json.dumps({
            "ok": True,
            "status": "vision_merged",
            "id": args.id,
            "universal_blueprint": str(bp_path),
            "vision_packet": str(vp_path),
            "schema_validation": bp.get("schema_validation"),
            "catalog_effects_count": len(bp.get("reusable_effects_catalog", [])),
            "global_unique_effects": lib["total_unique_effects"],
        }, indent=2, ensure_ascii=False))
        return 0

    if not args.video or not args.video.exists():
        print("ERROR: --video path is required and must exist.", file=sys.stderr)
        return 1

    h16 = sha256_short(args.video)
    if meta_file.exists() and tel_path.exists() and bp_path.exists() and not args.force:
        prev = json.loads(meta_file.read_text(encoding="utf-8-sig"))
        if prev.get("hash16") == h16:
            if not vp_path.exists():
                tel_existing = json.loads(tel_path.read_text(encoding="utf-8-sig"))
                export_vision_packet(tel_existing, out_dir)
            print(json.dumps({
                "ok": True,
                "status": "checkpoint_skipped",
                "id": args.id,
                "hash16": h16,
                "telemetry": str(tel_path),
                "vision_packet": str(vp_path),
                "universal_blueprint": str(bp_path),
                "dense_shots_sheet": str(out_dir / "dense_shots_sheet.jpg"),
            }, indent=2, ensure_ascii=False))
            return 0

    t0 = time.time()
    telemetry = extract_full_telemetry(args.video, out_dir, project_root=ws_root)
    vp_path = export_vision_packet(telemetry, out_dir)
    vision_ov = None
    if args.vision_api and telemetry.get("dense_shots_sheet"):
        vision_ov = run_gemini_vision_review(telemetry, Path(telemetry["dense_shots_sheet"]))
    bp = build_universal_blueprint(telemetry, bp_path, vision_overrides=vision_ov)
    lib = update_global_effects_library(bp, global_lib, args.id)

    meta_file.write_text(json.dumps({
        "id": args.id,
        "video": str(args.video),
        "hash16": h16,
        "elapsed_s": round(time.time() - t0, 2),
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    update_index(args.id, out_dir, h16, telemetry, index_json, ws_root)

    print(json.dumps({
        "ok": True,
        "status": "blueprint_generated",
        "id": args.id,
        "hash16": h16,
        "elapsed_s": round(time.time() - t0, 2),
        "shot_count": telemetry["meta"]["shot_count"],
        "timing_source": telemetry["timing_source_of_truth"],
        "detected_bpm": telemetry["meta"]["detected_bpm"],
        "telemetry": str(tel_path),
        "vision_packet": str(vp_path),
        "dense_shots_sheet": telemetry.get("dense_shots_sheet"),
        "universal_blueprint": str(bp_path),
        "schema_validation": bp.get("schema_validation"),
        "catalog_effects_count": len(bp["reusable_effects_catalog"]),
        "global_unique_effects": lib["total_unique_effects"],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
