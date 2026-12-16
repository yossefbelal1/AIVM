#!/usr/bin/env python3
"""AutoStore Pre-Production Asset Enhancer & Atmospheric Relighting Module.

Runs BEFORE any raw photo, post graphic, or video enters EffectCraft / HyperFrames / Post Generator.
Combines:
  1. Real-ESRGAN NCNN Vulkan (GPU super-resolution restoration on RTX 2050 with -t 256 tiling)
  2. Depth-Anything-V2 Small ONNX (monocular 3D depth map for true optical DoF bokeh & depth haze)
  3. Subject Boundary Rim-Lighting + Volumetric Light Beams + Optical Film Halation + RP. Color Harmony

Usage:
  # Relight + add atmosphere & depth bokeh to any photo before making a post:
  python 08_Templates/asset_enhancer.py atmosphere --input raw.jpg --output enhanced.png --mood winter_cozy --upscale

  # Upscale & restore a low-res video cleanly for EffectCraft/HyperFrames:
  python 08_Templates/asset_enhancer.py enhance-video --input IMG_9554.MOV --output clean_1080.mp4 --esrgan
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
TOOLS = ROOT / "00_Tools"
DA_ONNX = TOOLS / "models" / "depth_anything_v2_vits.onnx"
VENV_PY = ROOT / ".venv_rea" / "Scripts" / "python.exe"
VISUAL_FX = ROOT / "08_Templates" / "visual_fx.py"


def find_esrgan_exe() -> Path | None:
    hits = list((TOOLS / "realesrgan").rglob("realesrgan-ncnn-vulkan.exe"))
    return hits[0] if hits else None


MOODS = {
    "burgundy_studio": {
        "haze_rgb": (0.28, 0.09, 0.11),
        "haze_strength": 0.0,
        "key_rgb": (1.0, 0.94, 0.92),
        "rim_rgb": (0.92, 0.30, 0.36),
        "rim_strength": 0.14,
        "ray_angle_deg": -34.0,
        "ray_strength": 0.08,
        "dof_blur": 0,
        "halation": 0.08,
        "contrast": 1.08,
        "saturation": 0.96,
        "shadow_tint": (0.04, 0.015, 0.02),
    },
    "winter_cozy": {
        "haze_rgb": (0.24, 0.08, 0.09),
        "haze_strength": 0.0,
        "key_rgb": (1.0, 0.92, 0.84),
        "rim_rgb": (1.0, 0.82, 0.72),
        "rim_strength": 0.12,
        "ray_angle_deg": -28.0,
        "ray_strength": 0.08,
        "dof_blur": 0,
        "halation": 0.10,
        "contrast": 1.07,
        "saturation": 1.00,
        "shadow_tint": (0.04, 0.02, 0.02),
    },
    "neon_drift": {
        "haze_rgb": (0.14, 0.04, 0.07),
        "haze_strength": 0.0,
        "key_rgb": (0.98, 0.96, 1.0),
        "rim_rgb": (0.98, 0.22, 0.30),
        "rim_strength": 0.16,
        "ray_angle_deg": 30.0,
        "ray_strength": 0.06,
        "dof_blur": 0,
        "halation": 0.10,
        "contrast": 1.10,
        "saturation": 1.02,
        "shadow_tint": (0.03, 0.01, 0.02),
    },
    "morning_editorial": {
        "haze_rgb": (0.22, 0.10, 0.11),
        "haze_strength": 0.0,
        "key_rgb": (1.0, 0.98, 0.95),
        "rim_rgb": (0.98, 0.90, 0.90),
        "rim_strength": 0.14,
        "ray_angle_deg": -40.0,
        "ray_strength": 0.08,
        "dof_blur": 0,
        "halation": 0.06,
        "contrast": 1.06,
        "saturation": 0.98,
        "shadow_tint": (0.02, 0.01, 0.01),
    },
}


# ---------------------------------------------------------------------------
# Upscalers (Real-ESRGAN NCNN Vulkan)
# ---------------------------------------------------------------------------

def esrgan_upscale_image(src: Path, dst: Path, scale: int = 2, model: str = "realesrgan-x4plus") -> Path:
    exe = find_esrgan_exe()
    if not exe:
        raise FileNotFoundError("realesrgan-ncnn-vulkan.exe not found under 00_Tools/realesrgan/")
    dst.parent.mkdir(parents=True, exist_ok=True)
    # Run ESRGAN x4 (or native x2/x4) with -t 256 tiling for 4GB VRAM safety
    with tempfile.TemporaryDirectory() as td:
        tmp_out = Path(td) / "up.png"
        # Note: realesrgan-x4plus only natively supports scale 4; downscale smoothly if requested scale==2
        native_s = 4 if "x4plus" in model else scale
        cmd = [str(exe), "-i", str(src), "-o", str(tmp_out), "-n", model, "-s", str(native_s), "-t", "256", "-f", "png"]
        p = subprocess.run(cmd, cwd=str(exe.parent), capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0 or not tmp_out.exists():
            raise RuntimeError(f"ESRGAN failed: {p.stderr[-400:]}\n{p.stdout[-400:]}")
        im = cv2.imread(str(tmp_out), cv2.IMREAD_UNCHANGED)
        if scale < native_s:
            orig = cv2.imread(str(src))
            target_w, target_h = orig.shape[1] * scale, orig.shape[0] * scale
            im = cv2.resize(im, (target_w, target_h), interpolation=cv2.INTER_AREA)
        cv2.imwrite(str(dst), im)
    return dst


# ---------------------------------------------------------------------------
# Depth-Anything V2 ONNX + Subject Cutout
# ---------------------------------------------------------------------------

_DA_SESSION = None


def estimate_depth_map(bgr: np.ndarray) -> np.ndarray:
    """Returns float32 [H, W] depth map in [0.0=near foreground .. 1.0=far background]."""
    global _DA_SESSION
    if not DA_ONNX.exists():
        raise FileNotFoundError(f"Depth-Anything ONNX missing: {DA_ONNX}")
    if _DA_SESSION is None:
        _DA_SESSION = ort.InferenceSession(str(DA_ONNX), providers=["CPUExecutionProvider"])

    h, w = bgr.shape[:2]
    # Resize preserving aspect with dims multiple of 14 around ~518 long side
    scale = 518.0 / max(h, w)
    nw = max(14, int(round(w * scale / 14.0)) * 14)
    nh = max(14, int(round(h * scale / 14.0)) * 14)

    rgb = cv2.cvtColor(cv2.resize(bgr, (nw, nh), interpolation=cv2.INTER_CUBIC), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    norm = ((rgb - mean) / std).transpose(2, 0, 1)[None, ...]

    out = _DA_SESSION.run(None, {_DA_SESSION.get_inputs()[0].name: norm})[0][0]
    depth = cv2.resize(out.astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    # Depth-Anything outputs disparity-like inverse depth (higher = closer) -> invert so 0=near, 1=far
    dmin, dmax = float(np.percentile(depth, 2)), float(np.percentile(depth, 98))
    closeness = np.clip((depth - dmin) / max(dmax - dmin, 1e-6), 0.0, 1.0)
    farness = 1.0 - closeness
    return farness


def try_rembg_mask(img_path: Path, shape_hw: tuple[int, int]) -> np.ndarray | None:
    if not VISUAL_FX.exists() or not VENV_PY.exists():
        return None
    with tempfile.TemporaryDirectory() as td:
        cut_png = Path(td) / "cut.png"
        r = subprocess.run(
            [str(VENV_PY), str(VISUAL_FX), "cutout", "--input", str(img_path), "--output", str(cut_png), "--model", "u2net", "--in-venv"],
            capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        if r.returncode != 0 or not cut_png.exists():
            return None
        rgba = cv2.imread(str(cut_png), cv2.IMREAD_UNCHANGED)
        if rgba is None or rgba.shape[2] < 4:
            return None
        alpha = cv2.resize(rgba[:, :, 3], (shape_hw[1], shape_hw[0]), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
        return alpha


# ---------------------------------------------------------------------------
# Atmospheric Relighting, Bokeh, Light Rays & Halation Compositor
# ---------------------------------------------------------------------------

def make_volumetric_rays(h: int, w: int, angle_deg: float = -34.0) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = xx / w - 0.5, yy / h - 0.15
    rad = np.deg2rad(angle_deg)
    u = nx * np.cos(rad) + ny * np.sin(rad)
    # Soft organic light shafts
    rays = (
        0.50 * np.exp(-((u + 0.18) / 0.16) ** 2)
        + 0.35 * np.exp(-((u - 0.10) / 0.11) ** 2)
        + 0.25 * np.exp(-((u + 0.36) / 0.09) ** 2)
    )
    # Falloff along vertical direction from top light source
    falloff = np.clip(1.0 - (yy / (h * 0.92)), 0.0, 1.0) ** 1.4
    beam = rays * falloff
    beam = cv2.GaussianBlur(beam, (0, 0), sigmaX=max(12, w * 0.025))
    return np.clip(beam / max(float(beam.max()), 1e-5), 0.0, 1.0)


def apply_atmosphere(
    src_path: Path,
    out_path: Path,
    mood: str = "burgundy_studio",
    do_upscale: bool = True,
    max_dim: int = 2160,
) -> dict:
    cfg = MOODS.get(mood, MOODS["burgundy_studio"])
    out_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as td:
        work_img = src_path
        orig = cv2.imread(str(src_path))
        if orig is None:
            raise FileNotFoundError(f"Cannot read image: {src_path}")

        if do_upscale and find_esrgan_exe():
            up_tmp = Path(td) / "esrgan.png"
            scale = 2 if max(orig.shape[:2]) <= 1500 else 1
            if scale >= 2:
                esrgan_upscale_image(src_path, up_tmp, scale=scale)
                work_img = up_tmp

        bgr = cv2.imread(str(work_img))
        h, w = bgr.shape[:2]
        if max(h, w) > max_dim:
            sc = max_dim / float(max(h, w))
            bgr = cv2.resize(bgr, (int(w * sc), int(h * sc)), interpolation=cv2.INTER_AREA)
            h, w = bgr.shape[:2]

        img_f = bgr[:, :, ::-1].astype(np.float32) / 255.0  # RGB [0..1]

        # 1. Depth + Foreground Subject Mask
        farness = estimate_depth_map(bgr)
        fg_mask = try_rembg_mask(work_img, (h, w))
        if fg_mask is None:
            fg_mask = np.clip(1.0 - (farness - 0.18) / 0.45, 0.0, 1.0)

        # 2. Optical DoF Bokeh (disabled by default — zero blur unless explicitly configured > 0)
        if cfg["dof_blur"] and cfg["dof_blur"] > 0:
            blur_bg = cv2.GaussianBlur(img_f, (0, 0), sigmaX=cfg["dof_blur"], sigmaY=cfg["dof_blur"])
            blur_weight = np.clip((farness - 0.25) / 0.65, 0.0, 1.0) * (1.0 - 0.85 * fg_mask)
            comp = img_f * (1.0 - blur_weight[..., None]) + blur_bg * blur_weight[..., None]
        else:
            comp = img_f.copy()

        # 3. Depth-Driven Atmospheric Haze (zero by default to preserve razor-sharp clarity)
        if cfg["haze_strength"] > 0:
            haze_col = np.array(cfg["haze_rgb"], dtype=np.float32)[None, None, :]
            haze_amt = (farness ** 1.35) * (1.0 - 0.80 * fg_mask) * cfg["haze_strength"]
            comp = comp * (1.0 - haze_amt[..., None]) + haze_col * haze_amt[..., None]

        # 4. Key Spotlight + Shadow Contrast Curve (lifts hero center, deepens edges)
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        spot = np.exp(-(((xx / w - 0.5) / 0.48) ** 2 + ((yy / h - 0.42) / 0.46) ** 2))
        spot_gain = (0.78 + 0.34 * spot + 0.12 * fg_mask)[..., None]
        comp = comp * spot_gain
        shadow_rgb = np.array(cfg["shadow_tint"], dtype=np.float32)[None, None, :]
        comp = np.clip((comp - 0.5) * cfg["contrast"] + 0.5, 0.0, 1.0)
        # Blend darks subtly toward RP burgundy-black tint (never dull gray)
        dark_w = np.clip(1.0 - comp.mean(axis=2, keepdims=True) * 2.2, 0.0, 1.0)
        comp = comp * (1.0 - 0.35 * dark_w) + shadow_rgb * (0.35 * dark_w)

        # 5. Soft Natural Rim-Light Wrap restricted to true foreground subjects (never wall bezels)
        near_fg = fg_mask * np.clip(1.0 - (farness - 0.35) / 0.25, 0.0, 1.0)
        gx = cv2.Sobel(near_fg, cv2.CV_32F, 1, 0, ksize=5)
        gy = cv2.Sobel(near_fg, cv2.CV_32F, 0, 1, ksize=5)
        ang = np.deg2rad(cfg["ray_angle_deg"])
        lx, ly = np.sin(ang), -np.cos(ang)
        rim = np.clip((gx * lx + gy * ly), 0.0, None)
        rim = cv2.GaussianBlur(rim, (0, 0), sigmaX=max(6.0, w * 0.012))
        rim_norm = np.clip(rim / max(float(np.percentile(rim, 99.6)), 1e-4), 0.0, 1.0)
        rim_col = np.array(cfg["rim_rgb"], dtype=np.float32)[None, None, :] * cfg["rim_strength"]
        comp = 1.0 - (1.0 - comp) * (1.0 - np.clip(rim_norm[..., None] * rim_col, 0.0, 0.65))

        # 6. Volumetric Light Rays & Optical Halation Bloom
        rays = make_volumetric_rays(h, w, cfg["ray_angle_deg"])
        ray_col = np.array(cfg["key_rgb"], dtype=np.float32)[None, None, :] * (cfg["ray_strength"] * rays[..., None])
        comp = 1.0 - (1.0 - comp) * (1.0 - np.clip(ray_col, 0.0, 0.7))

        luma = 0.299 * comp[:, :, 0] + 0.587 * comp[:, :, 1] + 0.114 * comp[:, :, 2]
        hi_mask = np.clip((luma - 0.72) / 0.28, 0.0, 1.0)[..., None] * comp
        bloom = cv2.GaussianBlur(hi_mask, (0, 0), sigmaX=max(14.0, w * 0.018))
        comp = 1.0 - (1.0 - comp) * (1.0 - np.clip(bloom * cfg["halation"], 0.0, 0.55))

        # 7. Saturation tuning + Fine Anti-Banding Film Grain
        hsv = cv2.cvtColor((np.clip(comp, 0, 1) * 255).astype(np.uint8)[:, :, ::-1], cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * cfg["saturation"], 0, 255)
        final_bgr = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR).astype(np.float32)
        rng = np.random.default_rng(42)
        grain = rng.normal(0.0, 3.2, size=(h, w, 1)).astype(np.float32)
        final_bgr = np.clip(final_bgr + grain, 0, 255).astype(np.uint8)

        cv2.imwrite(str(out_path), final_bgr)

    return {
        "ok": True,
        "mode": "atmosphere",
        "mood": mood,
        "input": str(src_path),
        "output": str(out_path),
        "size": f"{w}x{h}",
        "used_esrgan": bool(do_upscale and find_esrgan_exe()),
        "used_depth_anything": True,
    }


# ---------------------------------------------------------------------------
# Video Pre-Enhancement (ESRGAN GPU Batch or Fast Harmonic Clarity + Denoise)
# ---------------------------------------------------------------------------

def enhance_video(
    src_video: Path,
    out_video: Path,
    mood: str = "burgundy_studio",
    use_esrgan: bool = False,
    target_w: int = 1080,
    target_h: int = 1920,
    fps: int = 30,
) -> dict:
    out_video.parent.mkdir(parents=True, exist_ok=True)
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(src_video)],
        capture_output=True, text=True, check=True
    )
    st = json.loads(pr.stdout)["streams"][0]
    in_w, in_h = int(st["width"]), int(st["height"])

    # RP harmonic grade filter: contrast + subtle burgundy shadow harmony + unsharp clarity + anti-banding grain
    vf_grade = "hqdn3d=1.8:1.4:3.2:2.4,unsharp=5:5:0.75:5:5:0.0,eq=contrast=1.08:saturation=0.92:brightness=-0.02,noise=alls=4:allf=t"

    if use_esrgan and find_esrgan_exe() and max(in_w, in_h) < 1200:
        exe = find_esrgan_exe()
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            raw_frames = td_p / "raw"
            up_frames = td_p / "up"
            raw_frames.mkdir(); up_frames.mkdir()
            # Normalize to exact 30fps portrait frames first
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src_video), "-vf", f"fps={fps},format=rgb24",
                str(raw_frames / "f_%05d.png")
            ], check=True)
            # Run Vulkan Real-ESRGAN animevideov3-x2 (purpose-built fast video restoration model!)
            model = "realesr-animevideov3"
            if not any((exe.parent / "models").glob(f"{model}*")):
                model = "realesrgan-x4plus"
            scale = 2 if "animevideov3" in model else 4
            p = subprocess.run(
                [str(exe), "-i", str(raw_frames), "-o", str(up_frames), "-n", model, "-s", str(scale), "-t", "256", "-f", "png"],
                cwd=str(exe.parent), capture_output=True, text=True
            )
            if p.returncode != 0:
                raise RuntimeError(f"ESRGAN video pass failed: {p.stderr[-400:]}")
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps), "-i", str(up_frames / "f_%05d.png"),
                "-vf", f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase,crop={target_w}:{target_h},{vf_grade},format=yuv420p",
                "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-g", "15", "-keyint_min", "15",
                str(out_video)
            ], check=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src_video), "-an",
            "-vf", f"scale={target_w}:{target_h}:force_original_aspect_ratio=increase:flags=lanczos,crop={target_w}:{target_h},fps={fps},{vf_grade},format=yuv420p",
            "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-g", "15", "-keyint_min", "15",
            str(out_video)
        ], check=True)

    return {
        "ok": True,
        "mode": "enhance-video",
        "input": str(src_video),
        "input_dims": f"{in_w}x{in_h}",
        "output": str(out_video),
        "output_dims": f"{target_w}x{target_h}@{fps}fps",
        "used_esrgan": bool(use_esrgan and find_esrgan_exe() and max(in_w, in_h) < 1200),
    }


def finalize_video(
    src_video: Path,
    out_video: Path,
    use_esrgan: bool = False,
    fps: int = 30,
) -> dict:
    """Final Mastering Station (post-render pass on finished MP4 ONLY — preserves exact audio stream)."""
    out_video.parent.mkdir(parents=True, exist_ok=True)
    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "json", str(src_video)],
        capture_output=True, text=True, check=True
    )
    st = json.loads(pr.stdout)["streams"][0]
    in_w, in_h = int(st["width"]), int(st["height"])

    # Gentle crispness + micro-grain finishing (keeps rendered color & typography crisp without crushing)
    vf_finish = "unsharp=5:5:0.45:5:5:0.0,noise=alls=3:allf=t"

    if use_esrgan and find_esrgan_exe():
        exe = find_esrgan_exe()
        with tempfile.TemporaryDirectory() as td:
            td_p = Path(td)
            raw_frames, up_frames = td_p / "raw", td_p / "up"
            raw_frames.mkdir(); up_frames.mkdir()
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-i", str(src_video), "-vf", f"fps={fps},format=rgb24",
                str(raw_frames / "f_%05d.png")
            ], check=True)
            model = "realesr-animevideov3" if any((exe.parent / "models").glob("realesr-animevideov3*")) else "realesrgan-x4plus"
            scale = 2 if "animevideov3" in model else 4
            p = subprocess.run(
                [str(exe), "-i", str(raw_frames), "-o", str(up_frames), "-n", model, "-s", str(scale), "-t", "256", "-f", "png"],
                cwd=str(exe.parent), capture_output=True, text=True
            )
            if p.returncode != 0:
                raise RuntimeError(f"ESRGAN finalize pass failed: {p.stderr[-400:]}")
            subprocess.run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-framerate", str(fps), "-i", str(up_frames / "f_%05d.png"),
                "-i", str(src_video),
                "-map", "0:v:0", "-map", "1:a?",
                "-vf", f"scale={in_w}:{in_h}:flags=lanczos,{vf_finish},format=yuv420p",
                "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-c:a", "copy", "-movflags", "+faststart",
                str(out_video)
            ], check=True)
    else:
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(src_video),
            "-map", "0:v:0", "-map", "0:a?",
            "-vf", f"{vf_finish},format=yuv420p",
            "-c:v", "libx264", "-preset", "medium", "-crf", "15", "-c:a", "copy", "-movflags", "+faststart",
            str(out_video)
        ], check=True)

    return {
        "ok": True,
        "mode": "finalize-video",
        "input": str(src_video),
        "output": str(out_video),
        "dims": f"{in_w}x{in_h}@{fps}fps",
        "used_esrgan": bool(use_esrgan and find_esrgan_exe()),
        "audio_preserved": True,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="AutoStore Pre-Production Asset Enhancer & Relighter")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("enhance-photo", help="Super-resolve & restore photo sharpness via Real-ESRGAN Vulkan GPU")
    p1.add_argument("--input", type=Path, required=True)
    p1.add_argument("--output", type=Path, required=True)
    p1.add_argument("--scale", type=int, default=2)

    p2 = sub.add_parser("atmosphere", help="Upscale + Depth-Anything DoF bokeh + Rim-light + Volumetric rays + Mood haze")
    p2.add_argument("--input", type=Path, required=True)
    p2.add_argument("--output", type=Path, required=True)
    p2.add_argument("--mood", default="burgundy_studio", choices=list(MOODS.keys()))
    p2.add_argument("--no-upscale", action="store_true")

    p3 = sub.add_parser("enhance-video", help="Optional raw video restoration (avoid batching unused footage)")
    p3.add_argument("--input", type=Path, required=True)
    p3.add_argument("--output", type=Path, required=True)
    p3.add_argument("--esrgan", action="store_true", help="Run Real-ESRGAN Vulkan GPU restoration frame-by-frame when <1200px")
    p3.add_argument("--mood", default="burgundy_studio", choices=list(MOODS.keys()))

    p4 = sub.add_parser("finalize-video", help="Final Mastering Station on finished MP4 ONLY (preserves audio)")
    p4.add_argument("--input", type=Path, required=True)
    p4.add_argument("--output", type=Path, required=True)
    p4.add_argument("--esrgan", action="store_true", help="Apply GPU Real-ESRGAN super-detail sharpening on final frames")
    p4.add_argument("--fps", type=int, default=30)

    args = ap.parse_args()
    if args.cmd == "enhance-photo":
        res = {"ok": True, "output": str(esrgan_upscale_image(args.input.resolve(), args.output.resolve(), scale=args.scale))}
    elif args.cmd == "atmosphere":
        res = apply_atmosphere(args.input.resolve(), args.output.resolve(), mood=args.mood, do_upscale=not args.no_upscale)
    elif args.cmd == "finalize-video":
        res = finalize_video(args.input.resolve(), args.output.resolve(), use_esrgan=args.esrgan, fps=args.fps)
    else:
        res = enhance_video(args.input.resolve(), args.output.resolve(), mood=args.mood, use_esrgan=args.esrgan)

    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
