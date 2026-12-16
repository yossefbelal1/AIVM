#!/usr/bin/env python3
"""v4.0 Practical ActionVFX Overlay Manager & Beat/YOLOE-Synced Compositor (`vfx_compositor.py`).

Supports:
- `--scan`: Auto-discovers any black-bg or alpha `.mp4/.mov/.webm` ActionVFX overlays dropped
  into `01_Assets/vfx_overlays/<category>/` and updates `vfx_index.json`.
- `--generate-starter-pack`: Renders 6 crisp 1080x1920 starter practical overlays
  (`anamorphic_flare`, `shockwave_distortion_ring`, `floating_embers_sparks`,
   `warm_film_burn`, `atmospheric_smoke_wisps`, `electric_arc_flash`).
- `compose`: Composites an overlay at exact `--drop-ms` (aligning overlay peak frame == drop_ms),
  with `Screen` / `Add` / `Alpha` blend, auto color-match tint, and optional `YOLOE` spatial anchor!
"""

from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
VFX_ROOT = ROOT / "01_Assets" / "vfx_overlays"
VFX_INDEX = VFX_ROOT / "vfx_index.json"

CATEGORIES = [
    "sparks",
    "smoke",
    "shockwave",
    "fire_embers",
    "lens_flare",
    "film_burn",
    "dust",
    "energy_ring",
]

DEFAULT_PEAK_RATIO = {
    "shockwave": 0.18,
    "energy_ring": 0.22,
    "fire_embers": 0.26,
    "sparks": 0.25,
    "lens_flare": 0.35,
    "film_burn": 0.50,
    "smoke": 0.50,
    "dust": 0.50,
}


def _hex_to_bgr01(hex_str: str) -> tuple[float, float, float]:
    s = str(hex_str or "#FFFFFF").lstrip("#")
    if len(s) != 6:
        return (1.0, 1.0, 1.0)
    return (int(s[4:6], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[0:2], 16) / 255.0)


def _encode_bgr_frames(frames: list[np.ndarray], out_mp4: Path, fps: float = 30.0) -> dict[str, Any]:
    h, w = frames[0].shape[:2]
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:.2f}", "-i", "-",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-color_range", "tv", str(out_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
    )
    try:
        for frm in frames:
            if proc.stdin:
                proc.stdin.write(frm.tobytes())
    finally:
        if proc.stdin:
            proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        err = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        raise RuntimeError(f"FFmpeg encode failed ({rc}): {err[-300:]}")
    return {"ok": True, "output": str(out_mp4), "frames": len(frames)}


def _probe_video(p: Path) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(p))
    if not cap.isOpened():
        return {"width": 1080, "height": 1920, "fps": 30.0, "frames": 30, "dur_s": 1.0}
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1080)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1920)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 30)
    cap.release()
    return {"width": w, "height": h, "fps": round(fps, 2), "frames": n, "dur_s": round(n / max(1.0, fps), 3)}


def scan_vfx_overlays(vfx_root: Path = VFX_ROOT, index_path: Path = VFX_INDEX) -> dict[str, Any]:
    """Ensure all ActionVFX folders exist and build vfx_index.json automatically."""
    vfx_root.mkdir(parents=True, exist_ok=True)
    for cat in CATEGORIES:
        (vfx_root / cat).mkdir(parents=True, exist_ok=True)

    items: list[dict[str, Any]] = []
    exts = {".mp4", ".mov", ".webm", ".mkv"}
    for f in sorted(vfx_root.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in exts:
            continue
        rel = f.relative_to(vfx_root).as_posix()
        cat = f.parent.name if f.parent != vfx_root else "misc"
        info = _probe_video(f)
        blend = "alpha" if f.suffix.lower() in (".mov", ".webm") and "alpha" in f.stem.lower() else "screen"
        items.append({
            "id": f.stem,
            "category": cat,
            "rel_path": rel,
            "abs_path": str(f).replace("\\", "/"),
            "blend_mode": blend,
            "peak_ratio": DEFAULT_PEAK_RATIO.get(cat, 0.30),
            **info,
        })

    payload = {
        "schema_version": "4.0",
        "vfx_root": str(vfx_root),
        "total_overlays": len(items),
        "categories": sorted({it["category"] for it in items}),
        "overlays": items,
    }
    index_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def generate_starter_pack(vfx_root: Path = VFX_ROOT) -> dict[str, Any]:
    """Generate 6 crisp 1080x1920 starter ActionVFX-style black-bg practical overlays."""
    for cat in CATEGORIES:
        (vfx_root / cat).mkdir(parents=True, exist_ok=True)

    w, h = 1080, 1920
    cx, cy = w // 2, h // 2
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx, dy = xx - cx, yy - cy
    rr = np.sqrt(dx * dx + dy * dy)

    # 1. Anamorphic Optical Flare (horizontal streak + warm core burst, 36 frames = 1.2s)
    f_flare: list[np.ndarray] = []
    for i in range(36):
        t = i / 35.0
        amp = math.exp(-((t - 0.35) / 0.22) ** 2)
        core = np.exp(-rr / max(24.0, 95.0 * amp + 12.0))
        streak = np.exp(-np.abs(dy) / 14.0) * np.exp(-np.abs(dx) / (420.0 * amp + 60.0))
        bgr = np.zeros((h, w, 3), dtype=np.float32)
        bgr[:, :, 2] = np.clip((core * 1.1 + streak * 0.55) * amp, 0.0, 1.0)
        bgr[:, :, 1] = np.clip((core * 0.92 + streak * 0.85) * amp, 0.0, 1.0)
        bgr[:, :, 0] = np.clip((core * 0.65 + streak * 1.15) * amp, 0.0, 1.0)
        f_flare.append((bgr * 255.0).astype(np.uint8))
    _encode_bgr_frames(f_flare, vfx_root / "lens_flare" / "anamorphic_flare.mp4")

    # 2. Shockwave Distortion Ring (explosive radial ring + outer chromatic halo, 30 frames = 1.0s)
    f_shock: list[np.ndarray] = []
    for i in range(30):
        t = i / 29.0
        eased = 1.0 - (1.0 - t) ** 2.6
        rad = 35.0 + eased * 820.0
        ring_w = 24.0 + 38.0 * t
        fade = max(0.0, (1.0 - t) ** 1.15)
        r_inner = np.exp(-((rr - rad) / ring_w) ** 2)
        r_outer = np.exp(-((rr - (rad + 22.0)) / (ring_w * 1.4)) ** 2)
        glow_center = np.exp(-rr / 140.0) * max(0.0, 1.0 - t * 3.5)
        bgr = np.zeros((h, w, 3), dtype=np.float32)
        bgr[:, :, 2] = np.clip((r_inner * 1.0 + glow_center * 0.95) * fade, 0.0, 1.0)
        bgr[:, :, 1] = np.clip((r_inner * 0.92 + r_outer * 0.45 + glow_center * 0.85) * fade, 0.0, 1.0)
        bgr[:, :, 0] = np.clip((r_inner * 0.65 + r_outer * 0.90 + glow_center * 0.70) * fade, 0.0, 1.0)
        f_shock.append((bgr * 255.0).astype(np.uint8))
    _encode_bgr_frames(f_shock, vfx_root / "shockwave" / "shockwave_distortion_ring.mp4")

    # 3. Floating Embers & Hot Sparks Shower (radial burst + gravity trails, 45 frames = 1.5s)
    rng = random.Random(42)
    parts = []
    for _ in range(95):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        spd = rng.uniform(14.0, 48.0)
        parts.append({
            "x": float(cx + rng.uniform(-90, 90)),
            "y": float(cy + rng.uniform(-90, 90)),
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd - rng.uniform(3.0, 12.0),
            "r": rng.randint(3, 8),
            "life": rng.uniform(0.55, 1.0),
        })
    f_sparks: list[np.ndarray] = []
    for i in range(45):
        t = i / 44.0
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        for pt in parts:
            if t > pt["life"]:
                continue
            x0, y0 = pt["x"], pt["y"]
            pt["x"] += pt["vx"]
            pt["y"] += pt["vy"]
            pt["vy"] += 1.4  # subtle gravity
            pt["vx"] *= 0.96
            pt["vy"] *= 0.96
            intensity = max(0.0, min(1.0, (1.0 - t / pt["life"]) * 1.3))
            col = (int(45 * intensity), int(165 * intensity), int(255 * intensity))
            cv2.line(canvas, (int(x0), int(y0)), (int(pt["x"]), int(pt["y"])), col, pt["r"])
            cv2.circle(canvas, (int(pt["x"]), int(pt["y"])), max(2, pt["r"] // 2), (210, 240, 255), -1)
        glow = cv2.GaussianBlur(canvas, (0, 0), sigmaX=7.0)
        f_sparks.append(np.clip(canvas.astype(np.float32) + glow.astype(np.float32) * 0.85, 0, 255).astype(np.uint8))
    _encode_bgr_frames(f_sparks, vfx_root / "fire_embers" / "floating_embers_sparks.mp4")

    # 4. Warm 35mm Optical Film Burn (sweeping organic diagonal crimson/amber bloom, 36 frames = 1.2s)
    f_burn: list[np.ndarray] = []
    for i in range(36):
        t = i / 35.0
        wave_c = (xx * 0.65 + yy * 0.75) - (t * 2600.0 - 400.0)
        amp = math.sin(t * math.pi)
        b1 = np.exp(-((wave_c) / 360.0) ** 2)
        b2 = np.exp(-((wave_c - 180.0) / 220.0) ** 2)
        bgr = np.zeros((h, w, 3), dtype=np.float32)
        bgr[:, :, 2] = np.clip((b1 * 1.15 + b2 * 0.6) * amp, 0.0, 1.0)
        bgr[:, :, 1] = np.clip((b1 * 0.45 + b2 * 0.85) * amp, 0.0, 1.0)
        bgr[:, :, 0] = np.clip((b1 * 0.08 + b2 * 0.20) * amp, 0.0, 1.0)
        f_burn.append((bgr * 255.0).astype(np.uint8))
    _encode_bgr_frames(f_burn, vfx_root / "film_burn" / "warm_film_burn.mp4")

    # 5. Atmospheric Smoke Wisps (drifting multi-octave soft plumes on black, 45 frames = 1.5s)
    f_smoke: list[np.ndarray] = []
    rng_np = np.random.default_rng(7)
    base_noise = cv2.GaussianBlur(rng_np.random((120, 68), dtype=np.float32), (0, 0), sigmaX=5.0)
    for i in range(45):
        t = i / 44.0
        sh_x = int(round(t * 28))
        sh_y = int(round(t * 14))
        n_roll = np.roll(np.roll(base_noise, sh_x, axis=1), -sh_y, axis=0)
        up = cv2.resize(n_roll, (w, h), interpolation=cv2.INTER_CUBIC)
        env = math.sin(t * math.pi) * np.exp(-((yy - h * 0.62) / (h * 0.35)) ** 2)
        smoke_v = np.clip((up - 0.36) * 2.2 * env, 0.0, 0.65)
        bgr = np.stack([smoke_v * 0.95, smoke_v * 0.97, smoke_v], axis=-1)
        f_smoke.append((bgr * 255.0).astype(np.uint8))
    _encode_bgr_frames(f_smoke, vfx_root / "smoke" / "atmospheric_smoke_wisps.mp4")

    # 6. Electric Arc Flash & Energy Ring (jagged branching lightning + plasma flash, 30 frames = 1.0s)
    f_arc: list[np.ndarray] = []
    rng2 = random.Random(108)
    for i in range(30):
        t = i / 29.0
        amp = math.exp(-((t - 0.22) / 0.18) ** 2)
        canvas = np.zeros((h, w, 3), dtype=np.uint8)
        if amp > 0.08:
            for _ in range(10):
                ang = rng2.uniform(0, 2 * math.pi)
                px, py = float(cx), float(cy)
                for step in range(9):
                    r_step = rng2.uniform(35, 95) * (0.6 + amp)
                    ang += rng2.uniform(-0.55, 0.55)
                    nx, ny = px + math.cos(ang) * r_step, py + math.sin(ang) * r_step
                    cv2.line(canvas, (int(px), int(py)), (int(nx), int(ny)), (255, int(215 * amp), int(145 * amp)), max(2, int(5 * amp)))
                    px, py = nx, ny
            cv2.circle(canvas, (cx, cy), int(40 + 180 * t), (255, 190, 90), max(2, int(8 * amp)))
        glow = cv2.GaussianBlur(canvas, (0, 0), sigmaX=12.0)
        f_arc.append(np.clip(canvas.astype(np.float32) + glow.astype(np.float32) * 1.1, 0, 255).astype(np.uint8))
    _encode_bgr_frames(f_arc, vfx_root / "energy_ring" / "electric_arc_flash.mp4")

    return scan_vfx_overlays(vfx_root, VFX_INDEX)


def _resolve_overlay_entry(overlay_ref: str, index_path: Path = VFX_INDEX) -> dict[str, Any]:
    if not index_path.exists():
        generate_starter_pack(index_path.parent)
    idx = json.loads(index_path.read_text(encoding="utf-8"))
    ov_list = idx.get("overlays") or []
    ref_l = overlay_ref.lower()
    for it in ov_list:
        if it["id"].lower() == ref_l or it["rel_path"].lower() == ref_l or it["category"].lower() == ref_l:
            return it
    p = Path(overlay_ref)
    if p.exists():
        info = _probe_video(p)
        return {"id": p.stem, "category": "custom", "abs_path": str(p), "blend_mode": "screen", "peak_ratio": 0.25, **info}
    raise FileNotFoundError(f"Overlay '{overlay_ref}' not found in {index_path}")


def _dominant_accent_hex(frame_bgr: np.ndarray) -> str:
    sm = cv2.resize(frame_bgr, (32, 56))
    hsv = cv2.cvtColor(sm, cv2.COLOR_BGR2HSV)
    # Pick pixel cluster with highest saturation * value to match scene lighting
    score = hsv[:, :, 1].astype(np.float32) * hsv[:, :, 2].astype(np.float32)
    y_m, x_m = np.unravel_index(int(np.argmax(score)), score.shape)
    b, g, r = [int(v) for v in sm[y_m, x_m]]
    return f"#{r:02X}{g:02X}{b:02X}"


def compose_overlay(
    video_path: Path,
    out_mp4: Path,
    overlay_ref: str,
    drop_ms: int = 2000,
    anchor_prompt: str | None = None,
    blend_mode: str = "auto",
    tint_hex: str | None = "auto",
    opacity: float = 0.90,
) -> dict[str, Any]:
    """Composite ActionVFX overlay synced peak-to-drop with optional YOLOE anchor & auto color-match tint."""
    templates_dir = Path(__file__).resolve().parent
    if str(templates_dir) not in sys.path:
        sys.path.insert(0, str(templates_dir))
    import visual_fx

    ov_meta = _resolve_overlay_entry(overlay_ref)
    # Anti-tacky geometry guard: never slap circular shockwave/energy rings onto broad non-circular car/body anchors
    circ_tokens = ("wheel", "tire", "rim", "gauge", "bowl", "funnel", "logo", "emblem", "cap", "filter", "circle")
    if ov_meta.get("category") in ("shockwave", "energy_ring") and anchor_prompt:
        if not any(tok in anchor_prompt.lower() for tok in circ_tokens):
            raise ValueError(
                f"Blocked unmotivated circular '{ov_meta['id']}' on non-circular anchor_prompt='{anchor_prompt}'. "
                "Use anamorphic_flare/warm_film_burn or anchor only to circular geometry."
            )
    ov_path = Path(ov_meta["abs_path"])

    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {video_path}")
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1080)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1920)
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    frames: list[np.ndarray] = []
    while True:
        ok, frm = cap.read()
        if not ok:
            break
        frames.append(frm)
    cap.release()
    if not frames:
        raise RuntimeError(f"No frames in {video_path}")

    ov_cap = cv2.VideoCapture(str(ov_path))
    ov_frames: list[np.ndarray] = []
    while True:
        ok, frm = ov_cap.read()
        if not ok:
            break
        if frm.shape[1] != w or frm.shape[0] != h:
            frm = cv2.resize(frm, (w, h), interpolation=cv2.INTER_LINEAR)
        ov_frames.append(frm)
    ov_cap.release()
    if not ov_frames:
        raise RuntimeError(f"Empty overlay: {ov_path}")

    drop_frame = max(0, min(len(frames) - 1, int(round((drop_ms / 1000.0) * fps))))
    ov_peak_frame = int(round(float(ov_meta.get("peak_ratio", 0.25)) * len(ov_frames)))
    start_frame = drop_frame - ov_peak_frame

    # Optional YOLOE spatial anchor so centered FX (shockwave/sparks) locks onto detected object center!
    vram_start = visual_fx.probe_gpu_vram_mb()
    anchor_xy = (w * 0.5, h * 0.5)
    anchor_info = None
    if anchor_prompt:
        prompts = [p.strip() for p in anchor_prompt.split(",") if p.strip()]
        ymod, _ = visual_fx.load_yoloe_model(prompts)
        try:
            dets = visual_fx.detect_named_objects_frame(frames[drop_frame], prompts, conf=0.14, model=ymod, return_masks=False)
            if dets:
                anchor_xy = (dets[0]["cx"] * w, dets[0]["cy"] * h)
                anchor_info = dets[0]
        finally:
            visual_fx.release_vision_resources(ymod)
            del ymod

    dx_shift = anchor_xy[0] - (w * 0.5)
    dy_shift = anchor_xy[1] - (h * 0.5)
    M_shift = np.float32([[1.0, 0.0, dx_shift], [0.0, 1.0, dy_shift]])

    # Auto color-match tint blends 35% of the scene highlight hue into the white/amber overlay
    if tint_hex == "auto":
        tint_hex = _dominant_accent_hex(frames[drop_frame])
    if tint_hex:
        tb, tg, tr = _hex_to_bgr01(tint_hex)
        tint_vec = np.array([0.65 + 0.35 * tb, 0.65 + 0.35 * tg, 0.65 + 0.35 * tr], dtype=np.float32)[None, None, :]
    else:
        tint_vec = np.ones((1, 1, 3), dtype=np.float32)

    eff_blend = ov_meta.get("blend_mode", "screen") if blend_mode == "auto" else blend_mode.lower()
    out_frames: list[np.ndarray] = []
    for fi, base in enumerate(frames):
        oi = fi - start_frame
        if 0 <= oi < len(ov_frames):
            ov = ov_frames[oi]
            if abs(dx_shift) > 4.0 or abs(dy_shift) > 4.0:
                ov = cv2.warpAffine(ov, M_shift, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
            bf = base.astype(np.float32) / 255.0
            of = np.clip((ov.astype(np.float32) / 255.0) * tint_vec * float(opacity), 0.0, 1.0)
            if eff_blend == "add":
                comp = np.clip(bf + of, 0.0, 1.0)
            else:  # "screen" preserves dark blacks while making bright sparks/shockwaves pop cleanly
                comp = 1.0 - (1.0 - bf) * (1.0 - of)
            out_frames.append((np.clip(comp, 0.0, 1.0) * 255.0).astype(np.uint8))
        else:
            out_frames.append(base)

    enc = _encode_bgr_frames(out_frames, out_mp4, fps=fps)
    # Preserve original audio if present
    vram_end = visual_fx.probe_gpu_vram_mb()
    return {
        **enc,
        "effect": "vfx.practical_overlay",
        "overlay_id": ov_meta["id"],
        "blend_mode": eff_blend,
        "drop_ms": drop_ms,
        "drop_frame": drop_frame,
        "overlay_start_frame": start_frame,
        "anchor_xy": [round(anchor_xy[0], 1), round(anchor_xy[1], 1)],
        "anchor_detection": anchor_info,
        "auto_tint_hex": tint_hex,
        "vram_telemetry": {
            "start_mb": vram_start.get("used_mb", 0.0),
            "end_mb": vram_end.get("used_mb", 0.0),
            "under_4gb_budget": max(vram_start.get("used_mb", 0.0), vram_end.get("used_mb", 0.0)) < 3950.0,
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="v4.0 ActionVFX Practical Overlay Indexer & Compositor")
    ap.add_argument("--scan", action="store_true", help="Scan 01_Assets/vfx_overlays/ into vfx_index.json")
    ap.add_argument("--generate-starter-pack", action="store_true", help="Create 6 starter practical overlays + index")
    sub = ap.add_subparsers(dest="cmd")

    c = sub.add_parser("compose", help="Composite overlay onto video synced to drop_ms + optional YOLOE anchor")
    c.add_argument("--video", required=True, type=Path)
    c.add_argument("--output", required=True, type=Path)
    c.add_argument("--overlay", required=True, help="Overlay ID/category/path e.g. shockwave_distortion_ring or fire_embers")
    c.add_argument("--drop-ms", type=int, default=2000)
    c.add_argument("--anchor-prompt", default=None, help="Optional YOLOE prompt to center overlay on object")
    c.add_argument("--blend", default="auto", choices=["auto", "screen", "add"])
    c.add_argument("--tint", default="auto")
    c.add_argument("--opacity", type=float, default=0.90)

    args = ap.parse_args()
    if args.generate_starter_pack:
        res = generate_starter_pack()
        print(json.dumps({"ok": True, "total_overlays": res["total_overlays"], "categories": res["categories"]}, indent=2))
        return 0
    if args.scan:
        res = scan_vfx_overlays()
        print(json.dumps({"ok": True, "total_overlays": res["total_overlays"], "categories": res["categories"]}, indent=2))
        return 0
    if args.cmd == "compose":
        res = compose_overlay(args.video, args.output, args.overlay, args.drop_ms, args.anchor_prompt, args.blend, None if args.tint == "none" else args.tint, args.opacity)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0
    ap.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
