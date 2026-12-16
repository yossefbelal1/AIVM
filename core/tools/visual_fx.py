#!/usr/bin/env python3
"""Open-Source Subject Cutout (rembg), Moving Video Matting (RVM ONNX) & Upscaler (visual_fx.py).

Features:
- cutout: uses `rembg` (ONNX CPU in .venv_rea) for transparent PNG cutouts of still frames.
- video-depth: uses `PeterL1n/RobustVideoMatting` (`rvm_mobilenetv3_fp32.onnx`) over moving
  video clips to place sculpted headlines behind moving real-life subjects with zero green screen.
- upscale: cleanly scales legacy low-res phone/reel footage up to 1080x1920 with Lanczos + grain.
"""

from __future__ import annotations

import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

_HERE = Path(__file__).absolute().parent
TEMPLATES_DIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
RE_DIR = TEMPLATES_DIR / "reverse_engine"
if str(RE_DIR) not in sys.path:
    sys.path.insert(0, str(RE_DIR))
from paths import resolve_project_root  # noqa: E402
import resource_governor  # noqa: E402

ROOT = resolve_project_root(__file__)

VENV_PY = ROOT / ".venv_rea" / "Scripts" / "python.exe"
MODELS_DIR = ROOT / "00_Tools" / "models"
RVM_MODEL = MODELS_DIR / "rvm_mobilenetv3_fp32.onnx"
BIREFNET_TINY_ONNX = MODELS_DIR / "BiRefNet-general-bb_swin_v1_tiny.onnx"
YOLOE_CANDIDATES = [
    MODELS_DIR / "yoloe-26s-seg.pt",
    MODELS_DIR / "yoloe-11s-seg.pt",
]


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return resource_governor.run_governed_subprocess(cmd, cooldown_s=0.0)


def _dispatch_venv(argv: list[str]) -> dict | None:
    """Re-exec current script inside .venv_rea if caller lacks rembg/onnxruntime."""
    if "--in-venv" in argv or not VENV_PY.exists():
        return None
    try:
        import onnxruntime  # noqa: F401
        import rembg  # noqa: F401
        return None
    except ImportError:
        r = run([str(VENV_PY), str(Path(__file__).absolute()), *argv, "--in-venv"])
        if r.returncode != 0:
            raise RuntimeError(f"venv execution failed: {r.stderr[-500:]}\n{r.stdout[-300:]}")
        return json.loads(r.stdout.strip().splitlines()[-1] if r.stdout.strip().startswith("{") is False else r.stdout)


def _resolve_u2net_onnx(model: str = "isnet-general-use") -> tuple[Path, int, tuple[float, float, float], tuple[float, float, float]]:
    u2_dir = Path.home() / ".u2net"
    if model in ("u2net", "fast"):
        mp = u2_dir / "u2net.onnx"
        if mp.exists():
            return mp, 320, (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
    mp = u2_dir / "isnet-general-use.onnx"
    if mp.exists():
        return mp, 1024, (0.5, 0.5, 0.5), (1.0, 1.0, 1.0)
    mp2 = u2_dir / "u2net.onnx"
    if mp2.exists():
        return mp2, 320, (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
    raise FileNotFoundError(f"No ONNX segmentation model found in {u2_dir}")


def _run_onnx_salient_matte(frame_bgr, sess, in_name: str, sz: int, mean: tuple[float, float, float], std: tuple[float, float, float]):
    import cv2
    import numpy as np
    h, w = frame_bgr.shape[:2]
    rgb = cv2.cvtColor(cv2.resize(frame_bgr, (sz, sz), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    for c in range(3):
        rgb[:, :, c] = (rgb[:, :, c] - mean[c]) / std[c]
    inp = np.transpose(rgb, (2, 0, 1))[None, ...]
    raw = sess.run(None, {in_name: inp})[0][0, 0]
    lo, hi = float(raw.min()), float(raw.max())
    norm = (raw - lo) / max(1e-6, hi - lo)
    alpha = cv2.resize(norm.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
    return np.clip((alpha - 0.18) / 0.72, 0.0, 1.0)


def cutout_subject(input_img: Path, out_png: Path, model: str = "isnet-general-use") -> dict:
    try:
        from PIL import Image
        from rembg import remove, new_session
        out_png.parent.mkdir(parents=True, exist_ok=True)
        sess = new_session(model)
        with Image.open(input_img) as im:
            out = remove(im.convert("RGBA"), session=sess)
            out.save(out_png, format="PNG")
            size = f"{out.width}x{out.height}"
        return {"ok": True, "output_png": str(out_png), "model": model, "backend": "rembg", "size": size}
    except ImportError:
        import cv2
        import numpy as np
        import onnxruntime as ort
        mp, sz, mean, std = _resolve_u2net_onnx(model)
        sess = ort.InferenceSession(str(mp), sess_options=resource_governor.make_ort_session_options(3), providers=["CPUExecutionProvider"])
        in_name = sess.get_inputs()[0].name
        bgr = cv2.imdecode(np.fromfile(str(input_img), dtype=np.uint8), cv2.IMREAD_COLOR)
        if bgr is None:
            raise FileNotFoundError(f"Failed to read image: {input_img}")
        alpha = _run_onnx_salient_matte(bgr, sess, in_name, sz, mean, std)
        rgba = np.dstack([bgr, (np.clip(alpha, 0.0, 1.0) * 255.0).astype(np.uint8)])
        out_png.parent.mkdir(parents=True, exist_ok=True)
        ok, buf = cv2.imencode(".png", rgba)
        if not ok:
            raise RuntimeError(f"Failed to encode cutout PNG: {out_png}")
        Path(out_png).write_bytes(buf.tobytes())
        return {"ok": True, "output_png": str(out_png), "model": mp.name, "backend": "onnxruntime_direct", "size": f"{bgr.shape[1]}x{bgr.shape[0]}"}


def extract_and_cutout_frame(video_path: Path, timestamp: float, out_png: Path, model: str = "u2net") -> dict:
    raw_frame = out_png.with_suffix(".frame.png")
    r = run(["ffmpeg", "-y", "-ss", str(timestamp), "-i", str(video_path), "-frames:v", "1", str(raw_frame)])
    if r.returncode != 0:
        raise RuntimeError(f"Frame extract failed: {r.stderr[-300:]}")
    res = cutout_subject(raw_frame, out_png, model=model)
    raw_frame.unlink(missing_ok=True)
    return res


def depth_text_over_moving_video(
    input_video: Path,
    overlay_png: Path,
    out_video: Path,
    downsample_ratio: float = 0.25,
) -> dict:
    """Composite a transparent Depth-Text PNG behind moving foreground subjects using RVM ONNX."""
    try:
        import cv2
        import numpy as np
        import onnxruntime as ort
    except ImportError:
        r = run([
            str(VENV_PY), str(Path(__file__).absolute()), "video-depth",
            "--video", str(input_video), "--overlay", str(overlay_png),
            "--output", str(out_video), "--downsample", str(downsample_ratio), "--in-venv",
        ])
        if r.returncode != 0:
            raise RuntimeError(f"RVM video-depth failed: {r.stderr[-500:]}")
        txt = r.stdout[r.stdout.find("{"):]
        return json.loads(txt)

    if not RVM_MODEL.exists():
        raise FileNotFoundError(f"RVM ONNX model missing at {RVM_MODEL}")
    if not input_video.exists():
        raise FileNotFoundError(f"Input video not found: {input_video}")
    if not overlay_png.exists():
        raise FileNotFoundError(f"Overlay PNG not found: {overlay_png}")

    providers = ["CUDAExecutionProvider", "CPUExecutionProvider"]
    sess = ort.InferenceSession(
        str(RVM_MODEL),
        sess_options=resource_governor.make_ort_session_options(3),
        providers=[p for p in providers if p in ort.get_available_providers()] or ["CPUExecutionProvider"],
    )

    cap = cv2.VideoCapture(str(input_video))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {input_video}")
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0

    ov = cv2.imread(str(overlay_png), cv2.IMREAD_UNCHANGED)
    if ov is None or ov.shape[2] < 4:
        raise ValueError(f"Overlay must be RGBA PNG: {overlay_png}")
    if ov.shape[1] != w or ov.shape[0] != h:
        ov = cv2.resize(ov, (w, h), interpolation=cv2.INTER_AREA)
    ov_bgr = ov[:, :, :3].astype(np.float32) / 255.0
    ov_a = ov[:, :, 3:4].astype(np.float32) / 255.0

    out_video.parent.mkdir(parents=True, exist_ok=True)
    err_log = out_video.with_suffix(".rvm_ffmpeg.log")
    mw, mh = max(256, w // 2), max(256, h // 2)
    err_fh = open(err_log, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:.3f}", "-i", "-",
            "-i", str(input_video),
            "-map", "0:v:0", "-map", "1:a?", "-shortest",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "copy",
            str(out_video),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh,
        **resource_governor.low_impact_popen_kwargs(),
    )

    rec = [np.zeros([1, 1, 1, 1], dtype=np.float32)] * 4
    ds = np.array([max(0.25, downsample_ratio * 2.0)], dtype=np.float32)
    frame_count = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            small = cv2.resize(frame, (mw, mh), interpolation=cv2.INTER_AREA)
            rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            src = np.transpose(rgb, (2, 0, 1))[None, ...]
            _, pha, *rec = sess.run(None, {
                "src": src, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3],
                "downsample_ratio": ds,
            })
            pha_up = cv2.resize(pha[0, 0], (w, h), interpolation=cv2.INTER_LINEAR)
            alpha = np.clip((pha_up[..., None] - 0.12) / 0.85, 0.0, 1.0)
            frame_f = frame.astype(np.float32) / 255.0
            bg_plus_txt = frame_f * (1.0 - ov_a) + ov_bgr * ov_a
            comp = bg_plus_txt * (1.0 - alpha) + frame_f * alpha
            out_bytes = (np.clip(comp, 0.0, 1.0) * 255.0).astype(np.uint8).tobytes()
            if proc.stdin:
                proc.stdin.write(out_bytes)
            frame_count += 1
    finally:
        cap.release()
        if proc.stdin:
            proc.stdin.close()
        rc = proc.wait()
        err_fh.close()
    err_txt = err_log.read_text(encoding="utf-8", errors="replace") if err_log.exists() else ""
    err_log.unlink(missing_ok=True)
    if rc != 0:
        raise RuntimeError(f"RVM ffmpeg mux failed: {err_txt[-400:]}")
    return {"ok": True, "output_video": str(out_video), "frames": frame_count, "providers": sess.get_providers()}


def export_rvm_matte_video(
    input_video: Path,
    out_matte_mp4: Path,
    downsample_ratio: float = 0.25,
) -> dict:
    """Export grayscale alpha matte MP4 (`pha` 0..255) from RVM ONNX for HyperFrames WebGL2 layering."""
    try:
        import cv2
        import numpy as np
        import onnxruntime as ort
    except ImportError:
        r = run([
            str(VENV_PY), str(Path(__file__).absolute()), "matte-video",
            "--video", str(input_video), "--output", str(out_matte_mp4),
            "--downsample", str(downsample_ratio), "--in-venv",
        ])
        if r.returncode != 0:
            raise RuntimeError(f"RVM matte-video failed: {r.stderr[-500:]}")
        return json.loads(r.stdout[r.stdout.find("{"):])

    if not RVM_MODEL.exists():
        raise FileNotFoundError(f"RVM ONNX model missing at {RVM_MODEL}")
    sess = ort.InferenceSession(str(RVM_MODEL), sess_options=resource_governor.make_ort_session_options(3), providers=["CPUExecutionProvider"])
    cap = cv2.VideoCapture(str(input_video))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {input_video}")
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
    mw, mh = max(256, w // 2), max(256, h // 2)

    out_matte_mp4.parent.mkdir(parents=True, exist_ok=True)
    err_log = out_matte_mp4.with_suffix(".matte_ffmpeg.log")
    err_fh = open(err_log, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:.3f}", "-i", "-",
            "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-an", str(out_matte_mp4),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh,
        **resource_governor.low_impact_popen_kwargs(),
    )
    rec = [np.zeros([1, 1, 1, 1], dtype=np.float32)] * 4
    ds = np.array([max(0.25, downsample_ratio * 2.0)], dtype=np.float32)
    frames = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            small = cv2.resize(frame, (mw, mh), interpolation=cv2.INTER_AREA)
            rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            src = np.transpose(rgb, (2, 0, 1))[None, ...]
            _, pha, *rec = sess.run(None, {"src": src, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3], "downsample_ratio": ds})
            pha_up = cv2.resize(pha[0, 0], (w, h), interpolation=cv2.INTER_LINEAR)
            gray_u8 = (np.clip(pha_up, 0.0, 1.0) * 255.0).astype(np.uint8)
            bgr_u8 = np.repeat(gray_u8[..., None], 3, axis=2)
            if proc.stdin:
                proc.stdin.write(bgr_u8.tobytes())
            frames += 1
    finally:
        cap.release()
        if proc.stdin:
            proc.stdin.close()
        rc = proc.wait()
        err_fh.close()
    err_txt = err_log.read_text(encoding="utf-8", errors="replace") if err_log.exists() else ""
    err_log.unlink(missing_ok=True)
    if rc != 0:
        raise RuntimeError(f"RVM matte ffmpeg failed: {err_txt[-400:]}")
    return {"ok": True, "matte_mp4": str(out_matte_mp4), "frames": frames}


def upscale_video(input_video: Path, out_video: Path, target_w: int = 1080, target_h: int = 1920) -> dict:
    out_video.parent.mkdir(parents=True, exist_ok=True)
    vf = (
        f"scale={target_w}:{target_h}:flags=lanczos:force_original_aspect_ratio=increase,"
        f"crop={target_w}:{target_h},setsar=1,"
        f"unsharp=5:5:0.65:3:3:0.35,"
        f"noise=alls=4:allf=t+u,format=yuv420p"
    )
    r = run([
        "ffmpeg", "-y", "-i", str(input_video),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        str(out_video),
    ])
    if r.returncode != 0:
        raise RuntimeError(f"Upscale failed: {r.stderr[-400:]}")
    return {"ok": True, "output_video": str(out_video), "resolution": f"{target_w}x{target_h}"}


def _hex_to_bgr01(hex_str: str) -> tuple[float, float, float]:
    s = str(hex_str or "#D4AF37").lstrip("#")
    if len(s) != 6:
        return (0.22, 0.69, 0.83)
    r = int(s[0:2], 16) / 255.0
    g = int(s[2:4], 16) / 255.0
    b = int(s[4:6], 16) / 255.0
    return (b, g, r)


def rvm_outline_glow(
    input_video: Path,
    out_video: Path,
    glow_hex: str = "#D4AF37",
    thickness_px: int = 7,
    downsample_ratio: float = 0.25,
    engine: str = "general",
    stride: int = 0,
) -> dict:
    """Render volumetric neon subject outline + additive bloom around ANY object (IS-Net/U2Net) or person (RVM)."""
    import cv2
    import numpy as np
    import onnxruntime as ort

    if not input_video.exists():
        raise FileNotFoundError(f"Input video not found: {input_video}")

    providers = [p for p in ("CUDAExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()] or ["CPUExecutionProvider"]
    cap = cv2.VideoCapture(str(input_video))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {input_video}")
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0

    # Auto mode: test RVM on frame 0; if human matte coverage < 4%, promote to general object IS-Net/U2Net
    use_engine = engine.lower()
    if use_engine == "auto":
        ok0, frm0 = cap.read()
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        if ok0 and RVM_MODEL.exists():
            mw0, mh0 = max(256, w // 2), max(256, h // 2)
            rsess = ort.InferenceSession(str(RVM_MODEL), sess_options=resource_governor.make_ort_session_options(3), providers=providers)
            sm0 = cv2.cvtColor(cv2.resize(frm0, (mw0, mh0)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
            rec0 = [np.zeros([1, 1, 1, 1], dtype=np.float32)] * 4
            _, pha0, *_ = rsess.run(None, {"src": np.transpose(sm0, (2, 0, 1))[None, ...], "r1i": rec0[0], "r2i": rec0[1], "r3i": rec0[2], "r4i": rec0[3], "downsample_ratio": np.array([0.5], dtype=np.float32)})
            cov0 = float((pha0[0, 0] > 0.35).mean())
            use_engine = "rvm" if cov0 >= 0.05 else "general"
        else:
            use_engine = "general"

    if use_engine == "rvm":
        if not RVM_MODEL.exists():
            raise FileNotFoundError(f"RVM ONNX model missing at {RVM_MODEL}")
        sess = ort.InferenceSession(str(RVM_MODEL), sess_options=resource_governor.make_ort_session_options(3), providers=providers)
        eff_stride = max(1, stride or 1)
        model_tag = RVM_MODEL.name
    else:
        mp, sz, mean, std = _resolve_u2net_onnx("u2net" if use_engine == "u2net" else "isnet-general-use")
        sess = ort.InferenceSession(str(mp), sess_options=resource_governor.make_ort_session_options(3), providers=providers)
        in_name = sess.get_inputs()[0].name
        eff_stride = max(1, stride or (2 if use_engine == "u2net" else 3))
        model_tag = mp.name

    mw, mh = max(256, w // 2), max(256, h // 2)
    out_video.parent.mkdir(parents=True, exist_ok=True)
    err_log = out_video.with_suffix(".glow_ffmpeg.log")
    err_fh = open(err_log, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:.3f}", "-i", "-",
            "-i", str(input_video),
            "-map", "0:v:0", "-map", "1:a?", "-shortest",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "copy",
            str(out_video),
        ],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=err_fh,
        **resource_governor.low_impact_popen_kwargs(),
    )

    b, g, r_ch = _hex_to_bgr01(glow_hex)
    glow_bgr = np.array([b, g, r_ch], dtype=np.float32)[None, None, :]
    core_bgr = np.clip(glow_bgr * 0.65 + 0.35, 0.0, 1.0)
    k_outer = max(5, int(thickness_px) * 2 + 3)
    k_inner = max(3, int(max(2, thickness_px // 2)) * 2 + 1)
    kern_outer = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_outer, k_outer))
    kern_inner = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k_inner, k_inner))
    rec = [np.zeros([1, 1, 1, 1], dtype=np.float32)] * 4
    ds = np.array([max(0.25, downsample_ratio * 2.0)], dtype=np.float32)

    frame_count = 0
    prev_alpha = None
    prev_small_gray = None
    cov_samples: list[float] = []
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            small_gray = cv2.cvtColor(cv2.resize(frame, (w // 4, h // 4)), cv2.COLOR_BGR2GRAY)
            if use_engine == "rvm":
                small = cv2.resize(frame, (mw, mh), interpolation=cv2.INTER_AREA)
                rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
                src = np.transpose(rgb, (2, 0, 1))[None, ...]
                _, pha, *rec = sess.run(None, {
                    "src": src, "r1i": rec[0], "r2i": rec[1], "r3i": rec[2], "r4i": rec[3],
                    "downsample_ratio": ds,
                })
                raw_alpha = np.clip((cv2.resize(pha[0, 0], (w, h), interpolation=cv2.INTER_LINEAR) - 0.14) / 0.82, 0.0, 1.0)
            elif frame_count % eff_stride == 0 or prev_alpha is None:
                raw_alpha = _run_onnx_salient_matte(frame, sess, in_name, sz, mean, std)
            else:
                # Optical-flow warp cached matte across intermediate frames for zero-flicker high speed
                flow_sm = cv2.calcOpticalFlowFarneback(prev_small_gray, small_gray, None, 0.5, 2, 11, 2, 5, 1.1, 0)
                flow_x = cv2.resize(flow_sm[..., 0], (w, h)) * 4.0
                flow_y = cv2.resize(flow_sm[..., 1], (w, h)) * 4.0
                grid_x, grid_y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
                raw_alpha = cv2.remap(prev_alpha, grid_x - flow_x, grid_y - flow_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

            alpha = (0.72 * raw_alpha + 0.28 * prev_alpha) if prev_alpha is not None else raw_alpha
            prev_alpha = alpha
            prev_small_gray = small_gray
            cov_samples.append(float((alpha > 0.45).mean()))

            dil_outer = cv2.dilate(alpha, kern_outer)
            dil_inner = cv2.dilate(alpha, kern_inner)
            ring_inner = np.clip(dil_inner - alpha, 0.0, 1.0)[..., None]
            ring_outer = np.clip(dil_outer - alpha, 0.0, 1.0)
            bloom = cv2.GaussianBlur(ring_outer, (0, 0), sigmaX=max(6.0, thickness_px * 2.2))[..., None]

            frame_f = frame.astype(np.float32) / 255.0
            fg_alpha = alpha[..., None]
            bg_lit = np.clip(frame_f * 0.78 + glow_bgr * (ring_outer[..., None] * 0.95 + bloom * 1.25) + core_bgr * (ring_inner * 0.95), 0.0, 1.0)
            comp = bg_lit * (1.0 - fg_alpha) + frame_f * fg_alpha
            if proc.stdin:
                proc.stdin.write((np.clip(comp, 0.0, 1.0) * 255.0).astype(np.uint8).tobytes())
            frame_count += 1
    finally:
        cap.release()
        if proc.stdin:
            proc.stdin.close()
        rc = proc.wait()
        err_fh.close()
    err_txt = err_log.read_text(encoding="utf-8", errors="replace") if err_log.exists() else ""
    err_log.unlink(missing_ok=True)
    if rc != 0:
        raise RuntimeError(f"outline-glow ffmpeg mux failed: {err_txt[-400:]}")
    return {
        "ok": True,
        "output_video": str(out_video),
        "frames": frame_count,
        "engine": use_engine,
        "model": model_tag,
        "stride": eff_stride,
        "avg_fg_coverage_pct": round(float(np.mean(cov_samples)) * 100.0, 2) if cov_samples else 0.0,
        "glow_hex": glow_hex,
        "providers": providers,
    }


def track_object_points(
    input_video: Path,
    out_json: Path,
    t_start: float = 0.0,
    t_end: float | None = None,
    init_x: float | None = None,
    init_y: float | None = None,
    max_points: int = 45,
) -> dict:
    """Track 2D feature cluster with OpenCV PyrLK optical flow and export [[rel_t, x, y], ...] keyframes for rpTrackedCallout."""
    try:
        import cv2
        import numpy as np
    except ImportError:
        cmd = [
            str(VENV_PY), str(Path(__file__).absolute()), "track-callout",
            "--video", str(input_video), "--output", str(out_json),
            "--t-start", str(t_start), "--max-points", str(max_points), "--in-venv",
        ]
        if t_end is not None:
            cmd += ["--t-end", str(t_end)]
        if init_x is not None and init_y is not None:
            cmd += ["--x", str(init_x), "--y", str(init_y)]
        r = run(cmd)
        if r.returncode != 0:
            raise RuntimeError(f"track-callout failed: {r.stderr[-500:]}")
        return json.loads(r.stdout[r.stdout.find("{"):])

    if not input_video.exists():
        raise FileNotFoundError(f"Input video not found: {input_video}")
    cap = cv2.VideoCapture(str(input_video))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {input_video}")

    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)) or 1
    dur = total_frames / fps
    start_s = max(0.0, min(dur - 0.1, float(t_start)))
    end_s = min(dur, float(t_end)) if t_end is not None else dur
    if end_s <= start_s:
        end_s = min(dur, start_s + 2.0)

    start_idx = int(start_s * fps)
    end_idx = max(start_idx + 1, int(end_s * fps))
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_idx)
    ok, first_frame = cap.read()
    if not ok:
        cap.release()
        raise RuntimeError(f"Could not read frame {start_idx} from {input_video}")

    prev_gray = cv2.cvtColor(first_frame, cv2.COLOR_BGR2GRAY)
    cx = float(init_x) if init_x is not None else w * 0.5
    cy = float(init_y) if init_y is not None else h * 0.48

    def _seed_pts(gray, px: float, py: float):
        mask = np.zeros_like(gray)
        rx = int(w * (0.14 if init_x is not None else 0.22))
        ry = int(h * (0.12 if init_y is not None else 0.22))
        x0, x1 = max(0, int(px) - rx), min(w, int(px) + rx)
        y0, y1 = max(0, int(py) - ry), min(h, int(py) + ry)
        mask[y0:y1, x0:x1] = 255
        pts = cv2.goodFeaturesToTrack(gray, maxCorners=28, qualityLevel=0.05, minDistance=8, mask=mask)
        if pts is None or len(pts) == 0:
            return np.array([[[px, py]]], dtype=np.float32)
        return pts

    p0 = _seed_pts(prev_gray, cx, cy)
    raw_samples: list[tuple[float, float, float]] = [(0.0, float(np.median(p0[:, 0, 0])), float(np.median(p0[:, 0, 1])))]

    lk_params = dict(winSize=(21, 21), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 20, 0.03))
    cur_idx = start_idx + 1
    while cur_idx <= end_idx:
        ok, frame = cap.read()
        if not ok:
            break
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        p1, st, _ = cv2.calcOpticalFlowPyrLK(prev_gray, gray, p0, None, **lk_params)
        if p1 is not None and st is not None:
            good = p1[st.flatten() == 1]
        else:
            good = np.empty((0, 1, 2), dtype=np.float32)
        if len(good) >= 3:
            mx = float(np.clip(np.median(good[:, 0, 0]), 24, w - 24))
            my = float(np.clip(np.median(good[:, 0, 1]), 24, h - 24))
            p0 = good.reshape(-1, 1, 2)
        else:
            mx, my = raw_samples[-1][1], raw_samples[-1][2]
            p0 = _seed_pts(gray, mx, my)
        rel_t = (cur_idx - start_idx) / fps
        raw_samples.append((rel_t, mx, my))
        prev_gray = gray
        cur_idx += 1
    cap.release()

    if len(raw_samples) > max_points:
        step = (len(raw_samples) - 1) / float(max_points - 1)
        sampled = [raw_samples[int(round(i * step))] for i in range(max_points)]
    else:
        sampled = raw_samples

    points = [[round(t, 3), round(x, 1), round(y, 1)] for t, x, y in sampled]
    payload = {
        "ok": True,
        "video": str(input_video),
        "width": w,
        "height": h,
        "fps": round(fps, 3),
        "t_start": round(start_s, 3),
        "t_end": round(end_s, 3),
        "point_count": len(points),
        "points": points,
        "output_json": str(out_json),
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


# ============================================================================
# LEVEL C: AI/CV Pro Transitions (IS-Net + Depth Anything V2 + Prism + Bridge)
# ============================================================================

DEPTH_MODEL = ROOT / "00_Tools" / "models" / "depth_anything_v2_vits.onnx"


def _read_clip_frames(clip_path: Path, max_frames: int, from_tail: bool = False, w: int = 1080, h: int = 1920, ss_sec: float = 0.0) -> list:
    import cv2
    cap = cv2.VideoCapture(str(clip_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {clip_path}")
    fps = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    if from_tail and total > max_frames:
        start_idx = max(0, total - max_frames)
    elif ss_sec > 0.0:
        start_idx = max(0, min(max(0, total - 1), int(round(ss_sec * fps))))
    else:
        start_idx = 0
    cap.set(cv2.CAP_PROP_POS_FRAMES, start_idx)
    frames = []
    while len(frames) < max_frames:
        ok, frm = cap.read()
        if not ok:
            break
        if frm.shape[1] != w or frm.shape[0] != h:
            frm = cv2.resize(frm, (w, h), interpolation=cv2.INTER_AREA)
        frames.append(frm)
    cap.release()
    return frames


def _open_ffmpeg_writer(w: int, h: int, out_mp4: Path, fps: float = 30.0) -> subprocess.Popen:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        [
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-f", "rawvideo", "-vcodec", "rawvideo",
            "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", f"{fps:.2f}", "-i", "-",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", str(out_mp4),
        ],
        stdin=subprocess.PIPE,
        **resource_governor.low_impact_popen_kwargs(),
    )


def _close_ffmpeg_writer(proc: subprocess.Popen, count: int, out_mp4: Path) -> dict:
    if proc.stdin:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed rc={rc}")
    return {"ok": True, "output_video": str(out_mp4), "frames": count}


def _encode_bgr_frames(frames: list, out_mp4: Path, fps: float = 30.0) -> dict:
    h, w = frames[0].shape[:2]
    proc = _open_ffmpeg_writer(w, h, out_mp4, fps=fps)
    for frm in frames:
        if proc.stdin:
            proc.stdin.write(frm.tobytes())
    return _close_ffmpeg_writer(proc, len(frames), out_mp4)


def cutout_foreground_reveal(clip_a: Path, clip_b: Path, out_mp4: Path, dur_s: float = 0.40) -> dict:
    """IS-Net foreground cutout of Clip B enters & scales cleanly 0.25s BEFORE Clip B's background arrives."""
    import cv2
    import numpy as np
    import onnxruntime as ort

    n_tr = max(6, int(round(dur_s * 30)))
    fa = _read_clip_frames(clip_a, n_tr, from_tail=True)
    fb = _read_clip_frames(clip_b, n_tr, from_tail=False)
    n = min(len(fa), len(fb))
    mp, sz, mean, std = _resolve_u2net_onnx("isnet-general-use")
    sess = ort.InferenceSession(str(mp), sess_options=resource_governor.make_ort_session_options(3), providers=["CPUExecutionProvider"])
    in_name = sess.get_inputs()[0].name
    out_frames = []
    cached_alpha = None
    for i in range(n):
        t = (i + 0.5) / float(n)
        if i % 3 == 0 or cached_alpha is None:
            cached_alpha = _run_onnx_salient_matte(fb[i], sess, in_name, sz, mean, std)
        # Background of B lags behind by 0.25s while foreground pops ahead at 1.0->1.08->1.0
        bg_mix = float(np.clip((t - 0.55) / 0.45, 0.0, 1.0))
        fg_op = float(np.clip(t / 0.35, 0.0, 1.0))
        a = fa[i].astype(np.float32)
        b = fb[i].astype(np.float32)
        bg = a * (1.0 - bg_mix) + b * bg_mix
        fg_mask = (cached_alpha * fg_op)[..., None]
        comp = bg * (1.0 - fg_mask) + b * fg_mask
        out_frames.append(np.clip(comp, 0, 255).astype(np.uint8))
    return {**_encode_bgr_frames(out_frames, out_mp4), "effect": "cutout-reveal", "model": mp.name}


def portal_mask_wipe(clip_a: Path, clip_b: Path, out_mp4: Path, glyph: str = "3", dur_s: float = 0.40) -> dict:
    """Video-inside-Glyph or diagonal portal scaling exponentially from 12% to full screen (REF-03_001/004 style)."""
    import cv2
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    n_tr = max(6, int(round(dur_s * 30)))
    fa = _read_clip_frames(clip_a, n_tr, from_tail=True)
    fb = _read_clip_frames(clip_b, n_tr, from_tail=False)
    n = min(len(fa), len(fb))
    h, w = fa[0].shape[:2]

    # Render crisp oversized glyph alpha mask on PIL once, then scale exponentially per frame
    base_sz = 900
    pil_m = Image.new("L", (w, h), 0)
    dr = ImageDraw.Draw(pil_m)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\impact.ttf", base_sz)
    except Exception:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", base_sz)
    bb = dr.textbbox((0, 0), glyph, font=font)
    gw, gh = bb[2] - bb[0], bb[3] - bb[1]
    dr.text(((w - gw) // 2 - bb[0], (h - gh) // 2 - bb[1]), glyph, fill=255, font=font)
    base_mask = np.asarray(pil_m, dtype=np.float32) / 255.0

    out_frames = []
    for i in range(n):
        t = (i + 0.5) / float(n)
        ease = 1.0 - pow(1.0 - t, 3.0)
        scale = 0.25 + (6.8 * ease)
        M = cv2.getRotationMatrix2D((w * 0.5, h * 0.5), 0.0, scale)
        m_warped = cv2.warpAffine(base_mask, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=1.0 if scale > 4.2 else 0.0)
        if t > 0.85:
            blend_tail = (t - 0.85) / 0.15
            m_warped = np.clip(m_warped + blend_tail * (1.0 - m_warped), 0.0, 1.0)
        m3 = m_warped[..., None]
        comp = fa[i].astype(np.float32) * (1.0 - m3) + fb[i].astype(np.float32) * m3
        out_frames.append(np.clip(comp, 0, 255).astype(np.uint8))
    return {**_encode_bgr_frames(out_frames, out_mp4), "effect": "portal-wipe", "glyph": glyph}


def depth_plane_wipe(clip_a: Path, clip_b: Path, out_mp4: Path, dur_s: float = 0.36) -> dict:
    """Reveal Clip B progressively along Depth Anything V2 near-to-far Z-plane of Clip A."""
    import cv2
    import numpy as np
    import onnxruntime as ort

    if not DEPTH_MODEL.exists():
        raise FileNotFoundError(f"Depth model missing: {DEPTH_MODEL}")
    n_tr = max(6, int(round(dur_s * 30)))
    fa = _read_clip_frames(clip_a, n_tr, from_tail=True)
    fb = _read_clip_frames(clip_b, n_tr, from_tail=False)
    n = min(len(fa), len(fb))
    h, w = fa[0].shape[:2]

    sess = ort.InferenceSession(str(DEPTH_MODEL), sess_options=resource_governor.make_ort_session_options(3), providers=["CPUExecutionProvider"])
    in_name = sess.get_inputs()[0].name
    # Compute depth on mid-tail frame (308x518 multiple of 14)
    dw, dh = 294, 518
    rgb = cv2.cvtColor(cv2.resize(fa[0], (dw, dh)), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    for c, (m_v, s_v) in enumerate(zip((0.485, 0.456, 0.406), (0.229, 0.224, 0.225))):
        rgb[:, :, c] = (rgb[:, :, c] - m_v) / s_v
    raw_d = sess.run(None, {in_name: np.transpose(rgb, (2, 0, 1))[None, ...]})[0][0]
    d_norm = (raw_d - raw_d.min()) / max(1e-6, raw_d.max() - raw_d.min())
    depth_map = cv2.resize(d_norm.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)

    out_frames = []
    for i in range(n):
        t = (i + 0.5) / float(n)
        thresh = 1.0 - t * 1.15
        m = np.clip((depth_map - thresh) / 0.18, 0.0, 1.0)[..., None]
        comp = fa[i].astype(np.float32) * (1.0 - m) + fb[i].astype(np.float32) * m
        out_frames.append(np.clip(comp, 0, 255).astype(np.uint8))
    return {**_encode_bgr_frames(out_frames, out_mp4), "effect": "depth-wipe", "model": DEPTH_MODEL.name}


def prism_chromatic_transition(clip_a: Path, clip_b: Path, out_mp4: Path, dur_s: float = 0.28) -> dict:
    """Restrained 25% RGB prism split + snap cross-velocity bridge."""
    import cv2
    import numpy as np

    n_tr = max(6, int(round(dur_s * 30)))
    fa = _read_clip_frames(clip_a, n_tr, from_tail=True)
    fb = _read_clip_frames(clip_b, n_tr, from_tail=False)
    n = min(len(fa), len(fb))
    h, w = fa[0].shape[:2]

    out_frames = []
    for i in range(n):
        t = (i + 0.5) / float(n)
        pulse = float(np.sin(t * np.pi))
        shift_px = int(round(26 * pulse))
        base = fb[i] if t >= 0.5 else fa[i]
        res = base.copy()
        if shift_px > 0:
            M_r = np.float32([[1, 0, shift_px], [0, 1, 0]])
            M_b = np.float32([[1, 0, -shift_px], [0, 1, 0]])
            r_shift = cv2.warpAffine(base[:, :, 2], M_r, (w, h), borderMode=cv2.BORDER_REFLECT)
            b_shift = cv2.warpAffine(base[:, :, 0], M_b, (w, h), borderMode=cv2.BORDER_REFLECT)
            res[:, :, 2] = cv2.addWeighted(base[:, :, 2], 0.65, r_shift, 0.35, 0)
            res[:, :, 0] = cv2.addWeighted(base[:, :, 0], 0.65, b_shift, 0.35, 0)
        out_frames.append(res)
    return {**_encode_bgr_frames(out_frames, out_mp4), "effect": "prism-chroma"}


def speed_ramp_bridge(clip_a: Path, clip_b: Path, out_mp4: Path, dur_s: float = 0.44) -> dict:
    """Velocity-matched Speed Ramp Bridge: Clip A accelerates 3.2x -> snap cut -> Clip B decelerates 3.2x->0.4x."""
    import cv2
    import numpy as np

    fa = _read_clip_frames(clip_a, 24, from_tail=True)
    fb = _read_clip_frames(clip_b, 24, from_tail=False)
    n_half = max(4, int(round(dur_s * 15)))
    out_frames = []
    # Fast whip into cut on A
    for i in range(n_half):
        idx = min(len(fa) - 1, int(round((i / float(max(1, n_half - 1))) ** 1.7 * (len(fa) - 1))))
        frm = cv2.GaussianBlur(fa[idx], (1, 19), 0) if i >= n_half - 2 else fa[idx]
        out_frames.append(frm)
    # Fast whip out -> slow settle on B
    for i in range(n_half):
        t = i / float(max(1, n_half - 1))
        idx = min(len(fb) - 1, int(round((1.0 - (1.0 - t) ** 2.1) * (len(fb) - 1))))
        frm = cv2.GaussianBlur(fb[idx], (1, 19), 0) if i <= 1 else fb[idx]
        out_frames.append(frm)
    return {**_encode_bgr_frames(out_frames, out_mp4), "effect": "speed-bridge"}


# ============================================================================
# v3.5 4GB-SAFE REAL EYES: YOLOE + BiRefNet-Tiny ONNX (Crop-to-Refine)
# ============================================================================

def probe_gpu_vram_mb() -> dict:
    """Query actual RTX GPU memory usage (MiB) via nvidia-smi without pulling heavy libs."""
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.free,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=5,
        )
        if r.returncode == 0 and r.stdout.strip():
            parts = [p.strip() for p in r.stdout.strip().splitlines()[0].split(",")]
            return {
                "gpu": parts[0],
                "used_mb": float(parts[1]),
                "free_mb": float(parts[2]),
                "total_mb": float(parts[3]),
            }
    except Exception:
        pass
    return {"gpu": "unknown", "used_mb": 0.0, "free_mb": 0.0, "total_mb": 0.0}


def release_vision_resources(*objs) -> dict:
    """Enforce Sequential VRAM Discipline: drop model/session refs, gc.collect(), clear CUDA cache."""
    import gc
    for o in objs:
        try:
            del o
        except Exception:
            pass
    gc.collect()
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            torch.cuda.ipc_collect()
    except Exception:
        pass
    return probe_gpu_vram_mb()


def load_yoloe_model(prompts: list[str] | None = None):
    """Load YOLOE-26s-seg (fallback YOLOE-11s-seg) cleanly inside 00_Tools/models/."""
    import os
    from ultralytics import YOLOE

    mp = next((p for p in YOLOE_CANDIDATES if p.exists()), None)
    if mp is None:
        mp = YOLOE_CANDIDATES[0]
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    old_cwd = os.getcwd()
    try:
        os.chdir(str(MODELS_DIR))
        model = YOLOE(mp.name if (MODELS_DIR / mp.name).exists() else str(mp))
        if prompts:
            tpe = model.get_text_pe(prompts)
            model.set_classes(prompts, tpe)
    finally:
        os.chdir(old_cwd)
    return model, mp.name


def detect_named_objects_frame(
    frame_bgr,
    prompts: list[str],
    conf: float = 0.16,
    model=None,
    imgsz: int = 640,
    return_masks: bool = True,
) -> list[dict]:
    """Run open-vocab YOLOE segmentation on a BGR frame -> sorted list of object dicts."""
    import cv2
    import numpy as np

    owns_model = model is None
    if owns_model:
        model, _ = load_yoloe_model(prompts)

    h, w = frame_bgr.shape[:2]
    out: list[dict] = []
    try:
        res = model.predict(frame_bgr, conf=conf, imgsz=imgsz, verbose=False)
        r = res[0]
        if r.boxes is not None and len(r.boxes) > 0:
            masks_arr = r.masks.data.cpu().numpy() if (return_masks and r.masks is not None) else None
            for idx, b in enumerate(r.boxes):
                cls_i = int(b.cls[0])
                lbl = prompts[cls_i] if 0 <= cls_i < len(prompts) else f"obj_{cls_i}"
                c_val = float(b.conf[0])
                x1, y1, x2, y2 = [float(v) for v in b.xyxy[0].tolist()]
                x1c, y1c = max(0.0, min(w - 1.0, x1)), max(0.0, min(h - 1.0, y1))
                x2c, y2c = max(x1c + 1.0, min(float(w), x2)), max(y1c + 1.0, min(float(h), y2))
                bw, bh = (x2c - x1c), (y2c - y1c)
                cx_n = (x1c + bw * 0.5) / float(max(1, w))
                cy_n = (y1c + bh * 0.5) / float(max(1, h))
                w_n = bw / float(max(1, w))
                h_n = bh / float(max(1, h))
                area_r = (bw * bh) / float(max(1, w * h))
                mask_full = None
                if masks_arr is not None and idx < masks_arr.shape[0]:
                    m_raw = (masks_arr[idx] > 0.45).astype(np.uint8)
                    if m_raw.shape[0] != h or m_raw.shape[1] != w:
                        m_raw = cv2.resize(m_raw, (w, h), interpolation=cv2.INTER_NEAREST)
                    mask_full = m_raw
                item = {
                    "label": lbl,
                    "conf": round(c_val, 3),
                    "bbox": [round(x1c, 1), round(y1c, 1), round(x2c, 1), round(y2c, 1)],
                    "cx": round(cx_n, 4),
                    "cy": round(cy_n, 4),
                    "w": round(w_n, 4),
                    "h": round(h_n, 4),
                    "area_ratio": round(area_r, 4),
                }
                if return_masks:
                    item["mask"] = mask_full
                out.append(item)
        out.sort(key=lambda d: (-d["conf"], -d["area_ratio"]))
    finally:
        if owns_model:
            release_vision_resources(model)
    return out


def load_birefnet_session(threads: int = 3):
    """Load BiRefNet-general-bb_swin_v1_tiny.onnx with capped ORT threads <= 3."""
    import onnxruntime as ort
    if not BIREFNET_TINY_ONNX.exists():
        raise FileNotFoundError(f"BiRefNet-Tiny ONNX missing at {BIREFNET_TINY_ONNX}")
    opts = resource_governor.make_ort_session_options(min(max(1, int(threads)), 3))
    return ort.InferenceSession(str(BIREFNET_TINY_ONNX), sess_options=opts, providers=["CPUExecutionProvider"])


def _detect_named_objects_proxy(
    frame_bgr,
    prompts: list[str],
    conf: float = 0.16,
    model=None,
    return_masks: bool = True,
) -> list[dict]:
    """Run YOLOE on 540x960 proxy and project bboxes + masks smoothly back to original dimensions."""
    import cv2

    h, w = frame_bgr.shape[:2]
    px = resource_governor.resize_to_proxy(frame_bgr)
    ph, pw = px.shape[:2]
    dets = detect_named_objects_frame(px, prompts, conf=conf, model=model, imgsz=640, return_masks=return_masks)
    if pw == w and ph == h:
        return dets
    sx, sy = float(w) / float(max(1, pw)), float(h) / float(max(1, ph))
    for d in dets:
        b = d["bbox"]
        d["bbox"] = [round(b[0] * sx, 1), round(b[1] * sy, 1), round(b[2] * sx, 1), round(b[3] * sy, 1)]
        if return_masks and d.get("mask") is not None:
            d["mask"] = cv2.resize(d["mask"], (w, h), interpolation=cv2.INTER_NEAREST)
    return dets


def _refine_crop_birefnet_proxy(
    frame_bgr,
    bbox: list[float],
    pad_ratio: float = 0.15,
    sess=None,
    yoloe_mask=None,
):
    """Run BiRefNet-Tiny Crop-to-Refine on 540x960 proxy, then upscale smooth alpha via INTER_LINEAR."""
    import cv2

    h, w = frame_bgr.shape[:2]
    px = resource_governor.resize_to_proxy(frame_bgr)
    ph, pw = px.shape[:2]
    if pw == w and ph == h:
        return refine_crop_birefnet(frame_bgr, bbox, pad_ratio=pad_ratio, sess=sess, yoloe_mask=yoloe_mask)
    rx, ry = float(pw) / float(max(1, w)), float(ph) / float(max(1, h))
    px_box = [bbox[0] * rx, bbox[1] * ry, bbox[2] * rx, bbox[3] * ry]
    px_mask = cv2.resize(yoloe_mask, (pw, ph), interpolation=cv2.INTER_NEAREST) if yoloe_mask is not None else None
    alpha_px = refine_crop_birefnet(px, px_box, pad_ratio=pad_ratio, sess=sess, yoloe_mask=px_mask)
    return cv2.resize(alpha_px, (w, h), interpolation=cv2.INTER_LINEAR)


def refine_crop_birefnet(
    frame_bgr,
    bbox: list[float],
    pad_ratio: float = 0.15,
    sess=None,
    yoloe_mask=None,
):
    """Crop-to-Refine: crop padded YOLOE bbox -> BiRefNet-Tiny ONNX (logits sigmoid) -> full-frame matte."""
    import cv2
    import numpy as np

    owns = sess is None
    if owns:
        sess = load_birefnet_session()

    h, w = frame_bgr.shape[:2]
    x1, y1, x2, y2 = [float(v) for v in bbox]
    bw, bh = max(32.0, x2 - x1), max(32.0, y2 - y1)
    pad_x, pad_y = bw * pad_ratio, bh * pad_ratio
    cx1 = max(0, int(round(x1 - pad_x)))
    cy1 = max(0, int(round(y1 - pad_y)))
    cx2 = min(w, int(round(x2 + pad_x)))
    cy2 = min(h, int(round(y2 + pad_y)))
    # Ensure meaningful minimum crop extent
    if (cx2 - cx1) < 120:
        cx1 = max(0, min(w - 120, int(0.5 * (cx1 + cx2) - 60)))
        cx2 = min(w, cx1 + 120)
    if (cy2 - cy1) < 120:
        cy1 = max(0, min(h - 120, int(0.5 * (cy1 + cy2) - 60)))
        cy2 = min(h, cy1 + 120)

    crop = frame_bgr[cy1:cy2, cx1:cx2]
    in_name = sess.get_inputs()[0].name
    mean = np.array([0.485, 0.456, 0.406], dtype=np.float32)
    std = np.array([0.229, 0.224, 0.225], dtype=np.float32)
    rgb = cv2.cvtColor(cv2.resize(crop, (1024, 1024), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    x = ((rgb - mean) / std).transpose(2, 0, 1)[None, ...]
    try:
        logits = sess.run(None, {in_name: x})[-1][0, 0]
        prob = 1.0 / (1.0 + np.exp(-np.clip(logits.astype(np.float32), -30.0, 30.0)))
        crop_alpha = cv2.resize(prob, (cx2 - cx1, cy2 - cy1), interpolation=cv2.INTER_LINEAR)
    finally:
        if owns:
            release_vision_resources(sess)

    # Soft crop-border taper on any interior edge so hard crop-box lines can never trigger false glow lines
    taper = 16
    ch_crop, cw_crop = crop_alpha.shape
    if cy1 > 0 and ch_crop > taper * 2:
        crop_alpha[:taper, :] *= np.linspace(0.0, 1.0, taper, dtype=np.float32)[:, None]
    if cy2 < h and ch_crop > taper * 2:
        crop_alpha[-taper:, :] *= np.linspace(1.0, 0.0, taper, dtype=np.float32)[:, None]
    if cx1 > 0 and cw_crop > taper * 2:
        crop_alpha[:, :taper] *= np.linspace(0.0, 1.0, taper, dtype=np.float32)[None, :]
    if cx2 < w and cw_crop > taper * 2:
        crop_alpha[:, -taper:] *= np.linspace(1.0, 0.0, taper, dtype=np.float32)[None, :]

    full_alpha = np.zeros((h, w), dtype=np.float32)
    full_alpha[cy1:cy2, cx1:cx2] = crop_alpha

    # Gate cleanly using connected-component containing the target YOLOE center/mask (avoids flat bbox clip lines)
    if yoloe_mask is not None:
        bin_fg = (full_alpha > 0.30).astype(np.uint8)
        n_lbl, lbl_map, stats, _ = cv2.connectedComponentsWithStats(bin_fg, connectivity=8)
        if n_lbl > 1:
            ym_bool = yoloe_mask > 0
            best_lbl = 0
            best_overlap = 0
            for lid in range(1, n_lbl):
                ov = int(np.sum((lbl_map == lid) & ym_bool))
                if ov > best_overlap:
                    best_overlap = ov
                    best_lbl = lid
            if best_lbl > 0:
                comp_mask = (lbl_map == best_lbl).astype(np.float32)
                comp_soft = cv2.GaussianBlur(cv2.dilate(comp_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))), (9, 9), 0)
                full_alpha *= np.clip(comp_soft, 0.0, 1.0)
    return np.clip((full_alpha - 0.14) / 0.78, 0.0, 1.0)


def _match_prompt_pick(dets: list[dict], preferred_prompts: list[str], prev_center: tuple[float, float] | None = None) -> dict | None:
    if not dets:
        return None
    if prev_center is None:
        return dets[0]
    px, py = prev_center
    best = None
    best_s = -999.0
    for d in dets:
        dist = ((d["cx"] - px) ** 2 + (d["cy"] - py) ** 2) ** 0.5
        s = d["conf"] - dist * 0.65
        if s > best_s:
            best_s = s
            best = d
    return best


def named_object_glow(
    input_video: Path,
    out_video: Path,
    prompt: str,
    glow_hex: str = "#D4AF37",
    thickness_px: int = 7,
    biref_stride: int = 8,
    conf: float = 0.16,
    max_frames: int = 0,
) -> dict:
    """YOLOE 540p-proxy tracking -> BiRefNet-Tiny Crop-to-Refine + Flow warp -> Streaming 1080p Glow Composite."""
    import cv2
    import numpy as np

    resource_governor.govern_runtime(cleanup_dir=out_video.parent)
    prompts = [p.strip() for p in prompt.split(",") if p.strip()] or ["car wheel"]
    vram_start = probe_gpu_vram_mb()
    cap = cv2.VideoCapture(str(input_video))
    if not cap.isOpened():
        raise RuntimeError(f"Failed to open video: {input_video}")
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
    px_frames: list = []
    while True:
        ok, frm = cap.read()
        if not ok:
            break
        px_frames.append(resource_governor.resize_to_proxy(frm))
        if max_frames > 0 and len(px_frames) >= max_frames:
            break
    cap.release()
    if not px_frames:
        raise RuntimeError(f"Zero frames read from {input_video}")
    ph, pw = px_frames[0].shape[:2]

    # Phase 1: YOLOE strided detection on 540p proxy (3x faster, 4x lower RAM)
    yolo_stride = 3
    yoloe_mod, yoloe_name = load_yoloe_model(prompts)
    picks: list[dict | None] = [None] * len(px_frames)
    prev_c = None
    try:
        for idx in range(0, len(px_frames), yolo_stride):
            dets = detect_named_objects_frame(px_frames[idx], prompts, conf=conf, model=yoloe_mod, return_masks=True)
            pk = _match_prompt_pick(dets, prompts, prev_c)
            picks[idx] = pk
            if pk:
                prev_c = (pk["cx"], pk["cy"])
        if picks[-1] is None:
            dets = detect_named_objects_frame(px_frames[-1], prompts, conf=conf, model=yoloe_mod, return_masks=True)
            picks[-1] = _match_prompt_pick(dets, prompts, prev_c)
    finally:
        vram_after_yolo = release_vision_resources(yoloe_mod)
        del yoloe_mod
        resource_governor.gpu_cooldown(0.9)

    valid_idxs = [i for i, p in enumerate(picks) if p is not None]
    if not valid_idxs:
        fallback = {"bbox": [pw * 0.2, ph * 0.25, pw * 0.8, ph * 0.75], "cx": 0.5, "cy": 0.5, "mask": None, "conf": 0.0, "label": prompts[0]}
        picks = [fallback] * len(px_frames)
    else:
        for i in range(len(px_frames)):
            if picks[i] is not None:
                continue
            prev_i = max((j for j in valid_idxs if j < i), default=valid_idxs[0])
            next_i = min((j for j in valid_idxs if j > i), default=valid_idxs[-1])
            if prev_i == next_i:
                picks[i] = picks[prev_i]
            else:
                t = (i - prev_i) / float(next_i - prev_i)
                ba, bb = picks[prev_i]["bbox"], picks[next_i]["bbox"]
                picks[i] = {
                    "bbox": [ba[k] * (1.0 - t) + bb[k] * t for k in range(4)],
                    "cx": picks[prev_i]["cx"] * (1.0 - t) + picks[next_i]["cx"] * t,
                    "cy": picks[prev_i]["cy"] * (1.0 - t) + picks[next_i]["cy"] * t,
                    "mask": picks[prev_i].get("mask") if t < 0.5 else picks[next_i].get("mask"),
                    "conf": picks[prev_i]["conf"],
                    "label": picks[prev_i]["label"],
                }

    # Phase 2: BiRefNet-Tiny Crop-to-Refine + Farneback flow on 540p proxy
    bref_sess = load_birefnet_session(threads=3)
    alphas_px: list = []
    prev_alpha = None
    prev_sm = None
    biref_runs = 0
    gx, gy = np.meshgrid(np.arange(pw, dtype=np.float32), np.arange(ph, dtype=np.float32))
    try:
        for i, frm_px in enumerate(px_frames):
            sm_gray = cv2.cvtColor(cv2.resize(frm_px, (max(64, pw // 2), max(64, ph // 2))), cv2.COLOR_BGR2GRAY)
            pk = picks[i]
            ym = pk.get("mask") if pk else None
            if i % max(1, biref_stride) == 0 or i == len(px_frames) - 1 or prev_alpha is None:
                raw_alpha = refine_crop_birefnet(frm_px, pk["bbox"], pad_ratio=0.15, sess=bref_sess, yoloe_mask=ym)
                biref_runs += 1
            else:
                flow_sm = cv2.calcOpticalFlowFarneback(prev_sm, sm_gray, None, 0.5, 2, 11, 2, 5, 1.1, 0)
                fx = cv2.resize(flow_sm[..., 0], (pw, ph)) * 2.0
                fy = cv2.resize(flow_sm[..., 1], (pw, ph)) * 2.0
                warped = cv2.remap(prev_alpha, gx - fx, gy - fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                raw_alpha = warped
            alpha = (0.76 * raw_alpha + 0.24 * prev_alpha) if prev_alpha is not None else raw_alpha
            alphas_px.append(alpha)
            prev_alpha = alpha
            prev_sm = sm_gray
    finally:
        vram_after_biref = release_vision_resources(bref_sess)
        del bref_sess
        px_frames.clear()
        resource_governor.gpu_cooldown(0.9)

    # Phase 3: Streaming Frame-by-Frame 1080p Composite (upscaling alpha via INTER_LINEAR) -> FFmpeg pipe
    b, g, r_ch = _hex_to_bgr01(glow_hex)
    glow_bgr = np.array([b, g, r_ch], dtype=np.float32)[None, None, :]
    core_bgr = np.clip(glow_bgr * 0.65 + 0.35, 0.0, 1.0)
    k_out = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(5, thickness_px * 2 + 3),) * 2)
    k_in = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (max(3, max(2, thickness_px // 2) * 2 + 1),) * 2)

    covs: list[float] = []
    cap2 = cv2.VideoCapture(str(input_video))
    proc = _open_ffmpeg_writer(w, h, out_video, fps=fps)
    written = 0
    try:
        for alpha_px in alphas_px:
            ok, frm = cap2.read()
            if not ok or frm is None:
                break
            alpha = cv2.resize(alpha_px, (w, h), interpolation=cv2.INTER_LINEAR) if (pw != w or ph != h) else alpha_px
            covs.append(float((alpha > 0.45).mean()))
            dil_o = cv2.dilate(alpha, k_out)
            dil_i = cv2.dilate(alpha, k_in)
            ring_i = np.clip(dil_i - alpha, 0.0, 1.0)[..., None]
            ring_o = np.clip(dil_o - alpha, 0.0, 1.0)
            bloom = cv2.GaussianBlur(ring_o, (0, 0), sigmaX=max(6.0, thickness_px * 2.2))[..., None]
            frm_f = frm.astype(np.float32) / 255.0
            fg_a = alpha[..., None]
            bg_lit = np.clip(frm_f * 0.78 + glow_bgr * (ring_o[..., None] * 0.95 + bloom * 1.25) + core_bgr * (ring_i * 0.95), 0.0, 1.0)
            comp = (np.clip(bg_lit * (1.0 - fg_a) + frm_f * fg_a, 0.0, 1.0) * 255.0).astype(np.uint8)
            if proc.stdin:
                proc.stdin.write(comp.tobytes())
            written += 1
    finally:
        cap2.release()
    enc = _close_ffmpeg_writer(proc, written, out_video)
    return {
        **enc,
        "effect": "named-object-glow",
        "prompt": prompt,
        "proxy_mask_res": f"{pw}x{ph}",
        "yoloe_model": yoloe_name,
        "birefnet_model": BIREFNET_TINY_ONNX.name,
        "birefnet_keyframes": biref_runs,
        "detected_frames": sum(1 for p in picks if p and p.get("conf", 0) > 0),
        "avg_fg_coverage_pct": round(float(np.mean(covs)) * 100.0, 2) if covs else 0.0,
        "vram_telemetry": {"start": vram_start, "after_yoloe": vram_after_yolo, "after_birefnet": vram_after_biref},
    }


def _compute_anchor_affine(src_box: list[float], target_cx: float, target_cy: float, target_w: float, w: int, h: int) -> tuple:
    """Compute border-safe Scale >= 1.0 + Translation matrix aligning src_box center/size with zero mirrored edges."""
    import numpy as np
    sx = 0.5 * (src_box[0] + src_box[2])
    sy = 0.5 * (src_box[1] + src_box[3])
    sw = max(24.0, src_box[2] - src_box[0])
    scale = float(np.clip(target_w / sw, 1.0, 1.75))
    # Guarantee enough zoom slack so pan shift never exposes mirrored edges
    min_sx = max(1.0 + abs(target_cx - sx) / max(1.0, min(sx, w - sx)), 1.0 + abs(target_cy - sy) / max(1.0, min(sy, h - sy)))
    if scale < min_sx <= 1.25:
        scale = float(min_sx)
    tx = float(np.clip(target_cx - sx * scale, w * (1.0 - scale), 0.0))
    ty = float(np.clip(target_cy - sy * scale, h * (1.0 - scale), 0.0))
    return np.float32([[scale, 0.0, tx], [0.0, scale, ty]]), scale


class IoUGateError(RuntimeError):
    """Raised when Match Cut alignment fails the >= 90% Mask/Contour IoU gate."""
    def __init__(self, message: str, report: dict):
        super().__init__(message)
        self.report = report
        self.exit_code = 2


def object_anchored_match_cut(
    clip_a: Path,
    clip_b: Path,
    out_mp4: Path,
    prompt: str = "car wheel",
    prompt_b: str | None = None,
    bg_shader: str = "CrossZoom",
    trans_dur_s: float = 0.42,
    lead_in_s: float = 2.0,
    lead_out_s: float = 2.0,
    ss_a: float | None = None,
    ss_b: float | None = None,
    rim_glow_hex: str = "#F59E0B",
    rim_opacity: float = 0.16,
    circle_a: tuple[float, float, float] | None = None,
    circle_b: tuple[float, float, float] | None = None,
    min_iou: float = 0.90,
    strict_iou: bool = True,
    debug_overlay_path: Path | None = None,
    conf: float = 0.14,
) -> dict:
    """fx.transition.object_anchored_match_cut:
    Aligns hero object across Clip A tail & Clip B head via YOLOE, cuts out sharp foreground
    via Crop-to-Refine (BiRefNet-Tiny ONNX), holds foreground locked with cross-morph + specular
    rim pulse while background swaps cleanly via v3.0 GPU GLSL transition.
    """
    import cv2
    import numpy as np

    prompts_a = [p.strip() for p in prompt.split(",") if p.strip()] or ["car wheel"]
    prompts_b = [p.strip() for p in (prompt_b or prompt).split(",") if p.strip()] or prompts_a
    prompts_all = list(dict.fromkeys(prompts_a + prompts_b))
    vram_start = probe_gpu_vram_mb()
    fps = 30.0
    n_tr_half = max(5, int(round((trans_dur_s * 0.5) * fps)))
    n_lead_a = max(0, int(round(lead_in_s * fps)))
    n_lead_b = max(0, int(round(lead_out_s * fps)))

    fa_all = _read_clip_frames(clip_a, n_lead_a + n_tr_half, from_tail=(ss_a is None), w=1080, h=1920, ss_sec=float(ss_a or 0.0))
    fb_all = _read_clip_frames(clip_b, n_lead_b + n_tr_half, from_tail=False, w=1080, h=1920, ss_sec=float(ss_b or 0.0))
    h, w = 1920, 1080
    fa_lead = fa_all[:-n_tr_half] if len(fa_all) > n_tr_half else []
    fa_tr = fa_all[-n_tr_half:]
    fb_tr = fb_all[:n_tr_half]
    fb_lead = fb_all[n_tr_half:] if len(fb_all) > n_tr_half else []
    del fa_all, fb_all

    # Step 1: Detect object geometry in tail of A and head of B on 540p proxy using YOLOE, then free
    yoloe_mod, yoloe_name = load_yoloe_model(prompts_all)
    try:
        dets_a = [_detect_named_objects_proxy(f, prompts_a, conf=conf, model=yoloe_mod, return_masks=True) for f in fa_tr]
        dets_b = [_detect_named_objects_proxy(f, prompts_b, conf=conf, model=yoloe_mod, return_masks=True) for f in fb_tr]
    finally:
        vram_after_yolo = release_vision_resources(yoloe_mod)
        del yoloe_mod
        resource_governor.gpu_cooldown(0.9)

    valid_a = [d[0] for d in dets_a if d]
    valid_b = [d[0] for d in dets_b if d]
    ref_a = valid_a[-1] if valid_a else {"bbox": [w * 0.25, h * 0.35, w * 0.75, h * 0.65], "conf": 0.0, "mask": None}
    ref_b = valid_b[0] if valid_b else {"bbox": [w * 0.25, h * 0.35, w * 0.75, h * 0.65], "conf": 0.0, "mask": None}

    if circle_a is not None:
        cx_px, cy_px = circle_a[0] * w, circle_a[1] * h
        rad_px = circle_a[2] * min(w, h)
        align_box_a = [cx_px - rad_px, cy_px - rad_px, cx_px + rad_px, cy_px + rad_px]
    else:
        align_box_a = ref_a["bbox"]
    if circle_b is not None:
        cx_px, cy_px = circle_b[0] * w, circle_b[1] * h
        rad_px = circle_b[2] * min(w, h)
        align_box_b = [cx_px - rad_px, cy_px - rad_px, cx_px + rad_px, cy_px + rad_px]
    else:
        align_box_b = ref_b["bbox"]

    ax_c = 0.5 * (align_box_a[0] + align_box_a[2])
    ay_c = 0.5 * (align_box_a[1] + align_box_a[3])
    aw = max(48.0, align_box_a[2] - align_box_a[0])
    ah = max(48.0, align_box_a[3] - align_box_a[1])
    bx_c = 0.5 * (align_box_b[0] + align_box_b[2])
    by_c = 0.5 * (align_box_b[1] + align_box_b[3])
    bw = max(48.0, align_box_b[2] - align_box_b[0])
    bh = max(48.0, align_box_b[3] - align_box_b[1])

    # Shared locked anchor (exact concentric overlap when circles match)
    target_cx = float(np.clip(0.5 * (ax_c + bx_c), w * 0.28, w * 0.72))
    target_cy = float(np.clip(0.5 * (ay_c + by_c), h * 0.28, h * 0.72))
    target_w = float(np.clip(max(aw, bw), w * 0.35, w * 0.94))
    target_h = float(np.clip(max(ah, bh) * 0.5 + 0.5 * min(ah, bh), h * 0.16, h * 0.72))

    M_a, sc_a = _compute_anchor_affine(align_box_a, target_cx, target_cy, target_w, w, h)
    M_b, sc_b = _compute_anchor_affine(align_box_b, target_cx, target_cy, target_w, w, h)

    # Align lead-out of A smoothly toward anchor over last 8 frames, and hold anchor cleanly during transition
    anchored_box = [
        max(0.0, target_cx - target_w * 0.52),
        max(0.0, target_cy - target_h * 0.52),
        min(float(w), target_cx + target_w * 0.52),
        min(float(h), target_cy + target_h * 0.52),
    ]

    def _ramp_warp_list(frames_list, M_goal, ease_in: bool):
        res = []
        n = len(frames_list)
        M_id = np.float32([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
        for idx, f in enumerate(frames_list):
            if ease_in:
                t = max(0.0, (idx - max(0, n - 8)) / 7.0) if n > 8 else (idx + 1) / float(max(1, n))
            else:
                t = max(0.0, 1.0 - (idx / float(min(10, max(1, n - 1)))))
            t_e = t * t * (3.0 - 2.0 * t)
            M_cur = M_id * (1.0 - t_e) + M_goal * t_e
            res.append(cv2.warpAffine(f, M_cur, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101))
        return res

    fa_lead_w = _ramp_warp_list(fa_lead, M_a, ease_in=True)
    fb_lead_w = _ramp_warp_list(fb_lead, M_b, ease_in=False)

    fa_tr_w = [cv2.warpAffine(f, M_a, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) for f in fa_tr]
    fb_tr_w = [cv2.warpAffine(f, M_b, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) for f in fb_tr]

    # Step 2: Crop-to-Refine aligned cut boundary keyframes via BiRefNet-Tiny ONNX (last frame A, first frame B + warp)
    ym_a_w = cv2.warpAffine(ref_a["mask"], M_a, (w, h), flags=cv2.INTER_NEAREST) if ref_a.get("mask") is not None else None
    ym_b_w = cv2.warpAffine(ref_b["mask"], M_b, (w, h), flags=cv2.INTER_NEAREST) if ref_b.get("mask") is not None else None
    pad_use = 0.35 if (circle_a is not None and circle_b is not None) else 0.15
    bref_sess = load_birefnet_session(threads=3)
    try:
        alpha_a_key = _refine_crop_birefnet_proxy(fa_tr_w[-1], anchored_box, pad_ratio=pad_use, sess=bref_sess, yoloe_mask=ym_a_w)
        alpha_b_key = _refine_crop_birefnet_proxy(fb_tr_w[0], anchored_box, pad_ratio=pad_use, sess=bref_sess, yoloe_mask=ym_b_w)
    finally:
        vram_after_biref = release_vision_resources(bref_sess)
        del bref_sess
        resource_governor.gpu_cooldown(0.9)

    if circle_a is not None and circle_b is not None:
        # True Circle/Ellipse Contour Mask (for Cross-Object Shape Match: e.g. wheel <-> upright speaker cone)
        def _fit_contour_ellipse_mask(frame_bgr: np.ndarray, exp_cx: float, exp_cy: float, exp_r: float) -> np.ndarray:
            g = cv2.GaussianBlur(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY), (5, 5), 1.2)
            ed = cv2.Canny(g, 55, 145)
            # Restrict search to annulus [0.65R..1.25R] around expected aligned circle center
            yy_m, xx_m = np.ogrid[:h, :w]
            dr_m = np.sqrt((xx_m - exp_cx) ** 2 + (yy_m - exp_cy) ** 2)
            pts_y, pts_x = np.where((ed > 0) & (dr_m >= 0.72 * exp_r) & (dr_m <= 1.22 * exp_r))
            out_m = np.zeros((h, w), dtype=np.float32)
            if len(pts_x) >= 20:
                pts = np.column_stack([pts_x, pts_y]).astype(np.int32).reshape(-1, 1, 2)
                try:
                    (ecx, ecy), (ax1, ax2), eang = cv2.fitEllipse(pts)
                    # Sanity check fitted ellipse stays close to real circular geometry
                    if max(ax1, ax2) > 20 and min(ax1, ax2) / max(ax1, ax2) >= 0.65:
                        cv2.ellipse(out_m, ((ecx, ecy), (ax1, ax2), eang), 1.0, -1)
                        return cv2.GaussianBlur(out_m, (9, 9), 2.0)
                except cv2.error:
                    pass
            # Fallback to soft radial mask from caller's measured Hough circle if Canny annulus sparse
            cv2.circle(out_m, (int(round(exp_cx)), int(round(exp_cy))), int(round(exp_r)), 1.0, -1)
            return cv2.GaussianBlur(out_m, (9, 9), 2.0)

        rad_t = max(24.0, 0.50 * target_w)
        alpha_a_key = _fit_contour_ellipse_mask(fa_tr_w[-1], target_cx, target_cy, rad_t)
        alpha_b_key = _fit_contour_ellipse_mask(fb_tr_w[0], target_cx, target_cy, rad_t)

    # Step 2B: Universal Mask/Contour Fine Registration & >= 90% IoU Gate + Debug Overlay
    def _mask_geom(mask_f: np.ndarray) -> tuple[float, float, float, float, float]:
        bin_m = (mask_f > 0.42).astype(np.uint8)
        ys, xs = np.where(bin_m > 0)
        if len(xs) < 25:
            return target_cx, target_cy, target_w, target_h, 0.0
        cx_m = float(xs.mean())
        cy_m = float(ys.mean())
        mw = max(12.0, float(xs.max() - xs.min()))
        mh = max(12.0, float(ys.max() - ys.min()))
        cnts, _ = cv2.findContours(bin_m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        ang = 0.0
        if cnts:
            big = max(cnts, key=cv2.contourArea)
            if len(big) >= 5:
                try:
                    _, _, ang = cv2.fitEllipse(big)
                except cv2.error:
                    ang = 0.0
        return cx_m, cy_m, mw, mh, float(ang)

    cxa_m, cya_m, mwa, mha, ang_a = _mask_geom(alpha_a_key)
    cxb_m, cyb_m, mwb, mhb, ang_b = _mask_geom(alpha_b_key)
    aspect_diff = abs((mwa / max(1.0, mha)) - (mwb / max(1.0, mhb)))
    angle_diff = min(abs(ang_a - ang_b) % 180.0, 180.0 - (abs(ang_a - ang_b) % 180.0))

    # Fine-align B mask onto A mask center + capped scale + bounded ECC overlap optimization (max 45 iters)
    sx_f = float(np.clip(mwa / max(1.0, mwb), 0.88, 1.14))
    sy_f = float(np.clip(mha / max(1.0, mhb), 0.88, 1.14))
    tx_f = cxa_m - cxb_m * sx_f
    ty_f = cya_m - cyb_m * sy_f
    M_fine_b = np.float32([[sx_f, 0.0, tx_f], [0.0, sy_f, ty_f]])

    alpha_b_init = cv2.warpAffine(alpha_b_key, M_fine_b, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

    # Run lightweight ECC alignment on 1/4 blurred masks to refine pixel overlap (capped to avoid fake stretching)
    try:
        sm_w, sm_h = max(64, w // 4), max(64, h // 4)
        ecc_a = cv2.GaussianBlur(cv2.resize(alpha_a_key, (sm_w, sm_h)), (7, 7), 1.5).astype(np.float32)
        ecc_b = cv2.GaussianBlur(cv2.resize(alpha_b_init, (sm_w, sm_h)), (7, 7), 1.5).astype(np.float32)
        warp_ecc = np.eye(2, 3, dtype=np.float32)
        crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 45, 1e-4)
        _, warp_ecc = cv2.findTransformECC(ecc_a, ecc_b, warp_ecc, cv2.MOTION_AFFINE, crit)
        det_ecc = float(warp_ecc[0, 0] * warp_ecc[1, 1] - warp_ecc[0, 1] * warp_ecc[1, 0])
        if 0.86 <= det_ecc <= 1.16 and abs(float(warp_ecc[0, 1])) <= 0.10 and abs(float(warp_ecc[1, 0])) <= 0.10:
            # Lift warp_ecc (dest->src or src->dest on sm_w,sm_h; findTransformECC warps template->input with WARP_INVERSE_MAP semantics)
            S_dn = np.float32([[0.25, 0.0, 0.0], [0.0, 0.25, 0.0], [0.0, 0.0, 1.0]])
            S_up = np.float32([[4.0, 0.0, 0.0], [0.0, 4.0, 0.0], [0.0, 0.0, 1.0]])
            W3 = np.vstack([warp_ecc, [0.0, 0.0, 1.0]])
            # Test both warp directions cleanly on binary mask overlap
            cand_w_inv = (S_up @ np.linalg.inv(W3) @ S_dn)[:2, :]
            cand_w_fwd = (S_up @ W3 @ S_dn)[:2, :]
            best_b = alpha_b_init
            best_w = np.eye(2, 3, dtype=np.float32)
            base_iou = float(np.logical_and(alpha_a_key > 0.42, alpha_b_init > 0.42).sum()) / float(max(1, np.logical_or(alpha_a_key > 0.42, alpha_b_init > 0.42).sum()))
            for cand in (cand_w_inv, cand_w_fwd):
                warped = cv2.warpAffine(alpha_b_init, cand, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                iou_c = float(np.logical_and(alpha_a_key > 0.42, warped > 0.42).sum()) / float(max(1, np.logical_or(alpha_a_key > 0.42, warped > 0.42).sum()))
                if iou_c > base_iou:
                    base_iou = iou_c
                    best_b = warped
                    best_w = cand
            # Compose total transform: M_tot = best_w * M_fine_b
            M_f3 = np.vstack([M_fine_b, [0.0, 0.0, 1.0]])
            M_b3 = np.vstack([best_w, [0.0, 0.0, 1.0]])
            M_fine_b = (M_b3 @ M_f3)[:2, :].astype(np.float32)
            alpha_b_aligned = best_b
        else:
            alpha_b_aligned = alpha_b_init
    except cv2.error:
        alpha_b_aligned = alpha_b_init
    fb_tr_aligned = [cv2.warpAffine(f, M_fine_b, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101) for f in fb_tr_w]
    # Ease fine transform smoothly to identity across fb_lead_w
    fb_lead_aligned: list = []
    n_fbl = len(fb_lead_w)
    M_id = np.float32([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]])
    for li, frm_l in enumerate(fb_lead_w):
        t_dec = max(0.0, 1.0 - (li / float(min(10, max(1, n_fbl - 1)))))
        t_dec = t_dec * t_dec * (3.0 - 2.0 * t_dec)
        M_cur = M_id * (1.0 - t_dec) + M_fine_b * t_dec
        fb_lead_aligned.append(cv2.warpAffine(frm_l, M_cur, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101))

    bin_a = alpha_a_key > 0.42
    bin_b = alpha_b_aligned > 0.42
    inter_px = int(np.logical_and(bin_a, bin_b).sum())
    union_px = int(np.logical_or(bin_a, bin_b).sum())
    mask_iou = float(inter_px) / float(max(1, union_px))

    # Build alignment_debug_overlay.png (Green contour = A, Red contour = B, IoU % badge)
    dbg_path = debug_overlay_path or out_mp4.with_name(f"{out_mp4.stem}_alignment_debug_overlay.png")
    dbg_path.parent.mkdir(parents=True, exist_ok=True)
    panel_a = fa_tr_w[-1].copy()
    panel_b = cv2.addWeighted(fa_tr_w[-1], 0.45, fb_tr_aligned[0], 0.55, 0)
    cnts_a, _ = cv2.findContours(bin_a.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cnts_b, _ = cv2.findContours(bin_b.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(panel_a, cnts_a, -1, (60, 255, 110), 4)
    cv2.drawContours(panel_b, cnts_a, -1, (60, 255, 110), 4)
    cv2.drawContours(panel_b, cnts_b, -1, (40, 40, 255), 4)
    dbg_canvas = np.hstack([cv2.resize(panel_a, (540, 960)), cv2.resize(panel_b, (540, 960))])
    gate_ok = mask_iou >= float(min_iou)
    badge_col = (40, 210, 90) if gate_ok else (50, 50, 240)
    cv2.rectangle(dbg_canvas, (0, 0), (1080, 74), (16, 18, 22), -1)
    cv2.putText(
        dbg_canvas,
        f"Mask IoU: {mask_iou * 100.0:.2f}% ({'PASS' if gate_ok else 'FAIL'} >= {min_iou * 100.0:.0f}%) | AspectDiff: {aspect_diff:.3f} | AngleDiff: {angle_diff:.1f}deg",
        (18, 46), cv2.FONT_HERSHEY_SIMPLEX, 0.62, badge_col, 2, cv2.LINE_AA,
    )
    cv2.putText(dbg_canvas, "A (Green Contour)", (18, 935), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (60, 255, 110), 2, cv2.LINE_AA)
    cv2.putText(dbg_canvas, "Overlay: A(Green) vs B(Red)", (558, 935), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
    cv2.imwrite(str(dbg_path), dbg_canvas)

    gate_report = {
        "ok": gate_ok,
        "status": "PASS" if gate_ok else "FAIL_LOW_IOU",
        "mask_iou": round(mask_iou, 4),
        "iou_pct": round(mask_iou * 100.0, 2),
        "min_iou_required": float(min_iou),
        "aspect_diff": round(aspect_diff, 3),
        "angle_diff_deg": round(angle_diff, 1),
        "debug_overlay": str(dbg_path),
    }
    if strict_iou and not gate_ok:
        raise IoUGateError(
            f"Blocked Match Cut: Mask IoU {mask_iou * 100.0:.2f}% < {min_iou * 100.0:.0f}% (see {dbg_path.name})",
            gate_report,
        )

    fb_tr_w = fb_tr_aligned
    fb_lead_w = fb_lead_aligned
    alpha_b_key = alpha_b_aligned

    # Step 3: Render Zero-Ghosting Velocity Snap / Kinetic Whip-Zoom Cut via ModernGL
    re_dir = ROOT / "08_Templates" / "reverse_engine"
    if str(re_dir) not in sys.path:
        sys.path.insert(0, str(re_dir))
    from engines.gl_shader_transitions import GLTransitionEngine, cubic_bezier_ease

    n_a_tr = len(fa_tr_w)
    n_b_tr = len(fb_tr_w)
    n_total_tr = n_a_tr + n_b_tr
    gl_eng = GLTransitionEngine(width=w, height=h)
    tr_frames: list = []
    try:
        for t_idx in range(n_total_tr):
            prog = (t_idx + 0.5) / float(max(1, n_total_tr))
            eased_bg = cubic_bezier_ease(prog)
            src_a = fa_tr_w[min(t_idx, n_a_tr - 1)]
            src_b = fb_tr_w[max(0, t_idx - n_a_tr)]
            bg_swapped = gl_eng.render_frame(bg_shader, src_a, src_b, eased_bg)

            if t_idx < n_a_tr:
                # Accelerating snap out on A ONLY (0% B ghosting!)
                step_ratio = (t_idx + 1) / float(max(1, n_a_tr))
                snap_sc = 1.0 + 0.065 * (step_ratio ** 2)
                zoomed_a = _zoom_crop_bgr(src_a, snap_sc)
                fg_f = zoomed_a.astype(np.float32) / 255.0
                bg_f = bg_swapped.astype(np.float32) / 255.0
                a_m = cv2.GaussianBlur(alpha_a_key, (0, 0), sigmaX=1.5)[..., None]
                comp = (bg_f * (1.0 - a_m) + fg_f * a_m)
                out_u8 = (np.clip(comp, 0.0, 1.0) * 255.0).astype(np.uint8)
                blur_amt = 0.14 + 0.32 * (step_ratio ** 2)
                tr_frames.append(_apply_motion_blur_burst(out_u8, blur_amt))
            else:
                # Instant crisp cut into opaque B (0% A ghosting!) completing momentum settle
                b_i = t_idx - n_a_tr
                rem_ratio = max(0.0, 1.0 - (b_i / float(max(1, n_b_tr))))
                snap_sc = 1.0 + 0.065 * (rem_ratio ** 2)
                zoomed_b = _zoom_crop_bgr(src_b, snap_sc)
                fg_f = zoomed_b.astype(np.float32) / 255.0
                bg_f = bg_swapped.astype(np.float32) / 255.0
                b_m = cv2.GaussianBlur(alpha_b_key, (0, 0), sigmaX=1.5)[..., None]
                comp = (bg_f * (1.0 - b_m) + fg_f * b_m)
                out_u8 = (np.clip(comp, 0.0, 1.0) * 255.0).astype(np.uint8)
                blur_amt = 0.36 * (rem_ratio ** 2)
                tr_frames.append(_apply_motion_blur_burst(out_u8, blur_amt))
    finally:
        gl_eng.close()
        vram_end = probe_gpu_vram_mb()

    proc = _open_ffmpeg_writer(w, h, out_mp4, fps=fps)
    lead_a_len = len(fa_lead_w)
    tr_len = len(tr_frames)
    total_written = 0
    for frm in fa_lead_w:
        if proc.stdin:
            proc.stdin.write(frm.tobytes())
        total_written += 1
    fa_lead_w.clear()
    for frm in tr_frames:
        if proc.stdin:
            proc.stdin.write(frm.tobytes())
        total_written += 1
    tr_frames.clear()
    for frm in fb_lead_w:
        if proc.stdin:
            proc.stdin.write(frm.tobytes())
        total_written += 1
    fb_lead_w.clear()
    enc = _close_ffmpeg_writer(proc, total_written, out_mp4)
    return {
        **enc,
        **gate_report,
        "effect": "object-anchored-match-cut",
        "prompt": prompt,
        "bg_shader": bg_shader,
        "yoloe_model": yoloe_name,
        "birefnet_model": BIREFNET_TINY_ONNX.name,
        "anchor_target": {"cx": round(target_cx, 1), "cy": round(target_cy, 1), "w": round(target_w, 1)},
        "clip_a_align": {"bbox": ref_a["bbox"], "conf": ref_a["conf"], "scale": round(sc_a, 3)},
        "clip_b_align": {"bbox": ref_b["bbox"], "conf": ref_b["conf"], "scale": round(sc_b, 3), "fine_scale": [round(sx_f, 3), round(sy_f, 3)]},
        "transition_window_frames": {"start_idx": lead_a_len, "end_idx": lead_a_len + tr_len},
        "vram_telemetry": {
            "start": vram_start,
            "after_yoloe": vram_after_yolo,
            "after_birefnet": vram_after_biref,
            "after_gl": vram_end,
            "under_4gb_budget": max(vram_start.get("used_mb", 0), vram_end.get("used_mb", 0)) < 3950.0,
        },
    }


def _zoom_crop_bgr(frame_bgr, scale: float):
    import cv2
    if scale <= 1.0005:
        return frame_bgr
    h, w = frame_bgr.shape[:2]
    cw, ch = max(64, int(round(w / scale))), max(64, int(round(h / scale)))
    x0 = max(0, (w - cw) // 2)
    y0 = max(0, (h - ch) // 2)
    cropped = frame_bgr[y0:y0 + ch, x0:x0 + cw]
    return cv2.resize(cropped, (w, h), interpolation=cv2.INTER_LINEAR)


def flash_cutout_transition(
    clip_a: Path,
    clip_b: Path,
    out_mp4: Path,
    prompt: str = "car, tire, oil bottle, bottle, person",
    fill_hex: str = "#FFFFFF",
    bloom_sigma: float = 22.0,
    lead_in_s: float = 2.0,
    lead_out_s: float = 2.2,
    conf: float = 0.14,
) -> dict:
    """Flash Cutout Transition (inspired by dHAx3HSVDLA):
    Freezes Clip B hero subject cutout (YOLOE + BiRefNet-Tiny ONNX) as a solid glowing
    white silhouette with Gaussian bloom, flickers opacity ON/OFF 3x over Clip A,
    triggers an Adjustment-Layer Invert negative flash behind the white silhouette right before
    the cut, then punches into Clip B with Transform scale zoom-settle + micro-echo flash.
    """
    import cv2
    import numpy as np

    prompts = [p.strip() for p in prompt.split(",") if p.strip()] or ["car", "tire", "oil bottle", "person"]
    vram_start = probe_gpu_vram_mb()
    fps = 30.0
    n_a = max(24, int(round(lead_in_s * fps)))
    n_b = max(20, int(round(lead_out_s * fps)))

    fa = _read_clip_frames(clip_a, n_a, from_tail=True, w=1080, h=1920)
    fb = _read_clip_frames(clip_b, n_b, from_tail=False, w=1080, h=1920)
    h, w = 1920, 1080

    # Phase 1: YOLOE detects hero object on 540p proxy in BOTH Clip A tail and Clip B head
    yoloe_mod, yoloe_name = load_yoloe_model(prompts)
    try:
        dets_a = _detect_named_objects_proxy(fa[-1], prompts, conf=conf, model=yoloe_mod, return_masks=True)
        dets_b = _detect_named_objects_proxy(fb[0], prompts, conf=conf, model=yoloe_mod, return_masks=True)
    finally:
        vram_after_yolo = release_vision_resources(yoloe_mod)
        del yoloe_mod
        resource_governor.gpu_cooldown(0.9)

    ref_a = dets_a[0] if dets_a else {"bbox": [w * 0.18, h * 0.35, w * 0.82, h * 0.85], "conf": 0.0, "mask": None, "label": prompts[0]}
    ref_b = dets_b[0] if dets_b else {"bbox": [w * 0.18, h * 0.35, w * 0.82, h * 0.85], "conf": 0.0, "mask": None, "label": prompts[0]}

    # Phase 2: BiRefNet-Tiny Crop-to-Refine on 540p proxy, upscaled cleanly with INTER_LINEAR
    bref_sess = load_birefnet_session(threads=3)
    try:
        alpha_a = _refine_crop_birefnet_proxy(fa[-1], ref_a["bbox"], pad_ratio=0.16, sess=bref_sess, yoloe_mask=ref_a.get("mask"))
        alpha_b = _refine_crop_birefnet_proxy(fb[0], ref_b["bbox"], pad_ratio=0.16, sess=bref_sess, yoloe_mask=ref_b.get("mask"))
    finally:
        vram_after_biref = release_vision_resources(bref_sess)
        del bref_sess
        resource_governor.gpu_cooldown(0.9)

    # Build Solid White Silhouette Fill + Soft Gaussian Bloom stamps for A (pre-cut) and B (post-cut)
    fb_b, fg_b, fr_b = _hex_to_bgr01(fill_hex)
    fill_bgr = np.array([fb_b, fg_b, fr_b], dtype=np.float32)[None, None, :]

    def _make_stamp(alpha_map):
        s_a = np.clip((alpha_map - 0.18) / 0.55, 0.0, 1.0)
        b_h = cv2.GaussianBlur(s_a, (0, 0), sigmaX=max(8.0, float(bloom_sigma)))
        b_h = np.clip(b_h * 1.45, 0.0, 1.0)
        return s_a, b_h

    solid_a, bloom_a = _make_stamp(alpha_a)
    solid_b, bloom_b = _make_stamp(alpha_b)

    def _compose_flash_frame(base_bgr, solid_src, bloom_src, silhouette_opacity: float, invert_opacity: float, punch_scale: float, exposure_boost: float = 0.0):
        # Scale frame AND silhouette mask together so white strobe stays glued pixel-exact to the real car!
        frm = _zoom_crop_bgr(base_bgr, punch_scale).astype(np.float32) / 255.0
        if invert_opacity > 0.01:
            inv = 1.0 - frm
            frm = frm * (1.0 - invert_opacity) + inv * invert_opacity
        if exposure_boost > 0.0:
            frm = np.clip(frm + exposure_boost, 0.0, 1.0)
        if silhouette_opacity > 0.01:
            sc = silhouette_opacity
            s_scaled = (_zoom_crop_bgr(solid_src, punch_scale) if punch_scale > 1.0005 else solid_src)[..., None]
            b_scaled = (_zoom_crop_bgr(bloom_src, punch_scale) if punch_scale > 1.0005 else bloom_src)[..., None]
            bloom_gain = 0.55 if invert_opacity > 0.3 else 0.85
            lit_bg = np.clip(frm + fill_bgr * (b_scaled * bloom_gain * sc), 0.0, 1.0)
            fg_blend = s_scaled * sc
            frm = lit_bg * (1.0 - fg_blend) + fill_bgr * fg_blend
        return (np.clip(frm, 0.0, 1.0) * 255.0).astype(np.uint8)

    # Subtle gentle focal alignment easing Clip B's car onto Clip A's focal center on cut entry for realism
    ax_c = 0.5 * (ref_a["bbox"][0] + ref_a["bbox"][2])
    ay_c = 0.5 * (ref_a["bbox"][1] + ref_a["bbox"][3])
    bx_c = 0.5 * (ref_b["bbox"][0] + ref_b["bbox"][2])
    by_c = 0.5 * (ref_b["bbox"][1] + ref_b["bbox"][3])
    shift_x = float(np.clip(ax_c - bx_c, -w * 0.14, w * 0.14))
    shift_y = float(np.clip(ay_c - by_c, -h * 0.14, h * 0.14))

    # Realistic Continuity Choreography:
    # Pre-cut on Clip A: Clip A's OWN car flashes glowing white 3x + Invert bg + scale punch
    len_a = len(fa)
    pre_schedule: dict[int, tuple[float, float, float, float]] = {
        -15: (1.0, 0.0, 1.01, 0.0),
        -14: (1.0, 0.0, 1.02, 0.0),
        -13: (0.0, 0.0, 1.025, 0.0),
        -12: (0.0, 0.0, 1.03, 0.0),
        -11: (1.0, 0.0, 1.04, 0.0),
        -10: (1.0, 0.0, 1.05, 0.0),
        -9:  (0.0, 0.0, 1.055, 0.0),
        -8:  (0.0, 0.0, 1.06, 0.0),
        -7:  (1.0, 0.0, 1.075, 0.0),
        -6:  (1.0, 0.0, 1.085, 0.0),
        -5:  (0.0, 0.0, 1.095, 0.0),
        -4:  (0.0, 0.0, 1.105, 0.0),
        -3:  (1.0, 1.00, 1.12, 0.0),   # Clip A car pure white + Invert bg flash
        -2:  (1.0, 1.00, 1.14, 0.0),
        -1:  (1.0, 1.00, 1.16, 0.08),
    }

    proc = _open_ffmpeg_writer(w, h, out_mp4, fps=fps)
    total_written = 0
    for idx, f in enumerate(fa):
        rel = idx - len_a
        if rel in pre_schedule:
            sil_op, inv_op, sc, ex = pre_schedule[rel]
            frm_out = _compose_flash_frame(f, solid_a, bloom_a, sil_op, inv_op, sc, ex)
        else:
            frm_out = f
        if proc.stdin:
            proc.stdin.write(frm_out.tobytes())
        total_written += 1
    fa.clear()

    # Post-cut on Clip B: punch-in settle + gentle center ease + Clip B's OWN car 2-frame Invert/White echo!
    post_schedule: dict[int, tuple[float, float, float, float]] = {
        0: (0.0,  0.0, 1.14, 0.14),
        1: (0.0,  0.0, 1.11, 0.06),
        2: (0.0,  0.0, 1.08, 0.0),
        3: (0.0,  0.0, 1.05, 0.0),
        4: (1.0,  0.90, 1.04, 0.0),
        5: (1.0,  0.0,  1.03, 0.0),
        6: (0.0,  0.0,  1.02, 0.0),
        7: (0.0,  0.0,  1.01, 0.0),
    }
    for idx, f in enumerate(fb):
        # Smoothly ease Clip B alignment back to natural framing over first 9 frames so cut lands in same visual spot
        if idx < 9:
            w_ease = max(0.0, 1.0 - (idx / 8.0))
            w_ease = w_ease * w_ease * (3.0 - 2.0 * w_ease)
            M_sh = np.float32([[1.0, 0.0, shift_x * w_ease], [0.0, 1.0, shift_y * w_ease]])
            f_use = cv2.warpAffine(f, M_sh, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
            sb_use = cv2.warpAffine(solid_b, M_sh, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
            bb_use = cv2.warpAffine(bloom_b, M_sh, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        else:
            f_use, sb_use, bb_use = f, solid_b, bloom_b

        if idx in post_schedule:
            sil_op, inv_op, sc, ex = post_schedule[idx]
            frm_out = _compose_flash_frame(f_use, sb_use, bb_use, sil_op, inv_op, sc, ex)
        else:
            frm_out = f_use
        if proc.stdin:
            proc.stdin.write(frm_out.tobytes())
        total_written += 1
    fb.clear()
    enc = _close_ffmpeg_writer(proc, total_written, out_mp4)
    cut_s = len_a / fps
    strobe_times_s = [
        round((len_a - 15) / fps, 3),
        round((len_a - 11) / fps, 3),
        round((len_a - 7) / fps, 3),
        round((len_a - 3) / fps, 3),
        round(cut_s, 3),
        round((len_a + 4) / fps, 3),
    ]
    return {
        **enc,
        "effect": "flash-cutout",
        "prompt": prompt,
        "detected_object": {"label": ref_b.get("label"), "conf": ref_b.get("conf"), "bbox": ref_b["bbox"]},
        "cut_frame_idx": len_a,
        "cut_time_s": round(cut_s, 3),
        "strobe_flash_times_s": strobe_times_s,
        "yoloe_model": yoloe_name,
        "birefnet_model": BIREFNET_TINY_ONNX.name,
        "vram_telemetry": {
            "start": vram_start,
            "after_yoloe": vram_after_yolo,
            "after_birefnet": vram_after_biref,
            "under_4gb_budget": max(vram_start.get("used_mb", 0), vram_after_biref.get("used_mb", 0)) < 3950.0,
        },
    }


# ============================================================================
# v4.0 SILKY VELOCITY ENGINE (RIFE-NCNN-Vulkan 4x + Optical Flow Fallback)
# ============================================================================

RIFE_DIR = ROOT / "00_Tools" / "rife"
RIFE_EXE = RIFE_DIR / "rife-ncnn-vulkan.exe"


def rife_interpolate_frames(frames_bgr: list, mult: int = 4, model_name: str = "rife-v4.6", gpu_id: int = 0) -> tuple[list, str]:
    """Interpolate frames cleanly by `mult` (2x-4x) using RIFE Vulkan on RTX 2050, with Optical Flow fallback."""
    import tempfile
    import cv2
    import numpy as np

    if mult <= 1 or len(frames_bgr) < 2:
        return frames_bgr, "identity"

    target_n = len(frames_bgr) * mult
    if RIFE_EXE.exists():
        try:
            with tempfile.TemporaryDirectory() as td:
                in_d = Path(td) / "in"
                out_d = Path(td) / "out"
                in_d.mkdir()
                out_d.mkdir()
                for idx, frm in enumerate(frames_bgr):
                    frm_use = resource_governor.resize_to_proxy(frm) if resource_governor.is_eco_mode() else frm
                    cv2.imwrite(str(in_d / f"{idx:08d}.jpg"), frm_use, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
                r = subprocess.run(
                    [str(RIFE_EXE), "-i", str(in_d), "-o", str(out_d), "-m", model_name, "-n", str(target_n), "-g", str(gpu_id), "-f", "%08d.jpg"],
                    cwd=str(RIFE_DIR), capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
                    **resource_governor.low_impact_popen_kwargs(),
                )
                resource_governor.gpu_cooldown(1.2)
                if r.returncode == 0:
                    files = sorted(out_d.glob("*.jpg"))
                    if len(files) >= len(frames_bgr):
                        h0, w0 = frames_bgr[0].shape[:2]
                        out_frames = []
                        for fp in files:
                            im_r = cv2.imread(str(fp))
                            if im_r is not None:
                                if im_r.shape[1] != w0 or im_r.shape[0] != h0:
                                    im_r = cv2.resize(im_r, (w0, h0), interpolation=cv2.INTER_CUBIC)
                                out_frames.append(im_r)
                        if out_frames:
                            return out_frames, f"rife:{model_name}:g{gpu_id}"
        except Exception:
            pass

    # Optical Flow Farneback fallback when Vulkan RIFE is unavailable
    h, w = frames_bgr[0].shape[:2]
    gx, gy = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    out_fb: list = []
    for i in range(len(frames_bgr) - 1):
        f0, f1 = frames_bgr[i], frames_bgr[i + 1]
        g0 = cv2.cvtColor(cv2.resize(f0, (w // 4, h // 4)), cv2.COLOR_BGR2GRAY)
        g1 = cv2.cvtColor(cv2.resize(f1, (w // 4, h // 4)), cv2.COLOR_BGR2GRAY)
        flow = cv2.calcOpticalFlowFarneback(g0, g1, None, 0.5, 2, 11, 2, 5, 1.1, 0)
        fx = cv2.resize(flow[..., 0], (w, h)) * 4.0
        fy = cv2.resize(flow[..., 1], (w, h)) * 4.0
        out_fb.append(f0)
        for m in range(1, mult):
            t = m / float(mult)
            w0 = cv2.remap(f0, gx - fx * t, gy - fy * t, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            w1 = cv2.remap(f1, gx + fx * (1.0 - t), gy + fy * (1.0 - t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            out_fb.append(cv2.addWeighted(w0, 1.0 - t, w1, t, 0))
    out_fb.append(frames_bgr[-1])
    return out_fb, "optical_flow_fallback"


def _apply_motion_blur_burst(frame_bgr, strength: float = 0.35):
    import cv2
    import numpy as np
    if strength <= 0.05:
        return frame_bgr
    k = max(3, int(round(strength * 15)) | 1)
    kern = np.zeros((k, k), dtype=np.float32)
    kern[k // 2, :] = 1.0 / float(k)
    return cv2.filter2D(frame_bgr, -1, kern)


def apply_velocity_preset(
    clip_a: Path,
    out_mp4: Path,
    preset: str = "beat_pulse",
    clip_b: Path | None = None,
    kicks_ms: list[int] | None = None,
    snares_ms: list[int] | None = None,
    dur_s: float = 3.2,
    use_rife: bool = True,
    ss_sec: float = 0.0,
) -> dict:
    """Apply trendy Beat-Synced Silky Velocity (`beat_pulse`, `pump_zoom_shake`, `ghost_freeze`, `whip_ramp_chain`)."""
    import cv2
    import numpy as np

    vram_start = probe_gpu_vram_mb()
    fps = 30.0
    n_out = max(18, int(round(dur_s * fps)))
    fa = _read_clip_frames(clip_a, 160, from_tail=False, w=1080, h=1920, ss_sec=ss_sec)
    h, w = 1920, 1080
    kicks_s = [float(k) / 1000.0 for k in (kicks_ms or [700, 1700, 2500]) if 0.05 < float(k) / 1000.0 < dur_s - 0.05]
    snares_s = [float(s) / 1000.0 for s in (snares_ms or [1200, 2100]) if 0.05 < float(s) / 1000.0 < dur_s - 0.05]
    rife_backend = "none"
    out_frames: list = []

    if preset in ("beat_pulse", "velocity_beat_pulse"):
        # Compute exact speed integral first so source frames NEVER run out and clamp/freeze!
        kick_anchor = kicks_s[0] if kicks_s else dur_s * 0.42
        raw_speeds: list[float] = []
        for i in range(n_out):
            t_s = i / fps
            dist = abs(t_s - kick_anchor)
            if dist <= 0.26:
                raw_speeds.append(0.42 + 0.45 * (dist / 0.26))  # crisp, continuous slow-mo without stalling
            elif t_s < kick_anchor:
                raw_speeds.append(2.2 - 1.2 * max(0.0, 1.0 - (kick_anchor - t_s) / 0.55))
            else:
                raw_speeds.append(1.85)
        n_src_use = min(len(fa), max(45, int(math.ceil(sum(raw_speeds))) + 4))
        src_slice = fa[:n_src_use]
        src_hi, rife_backend = rife_interpolate_frames(src_slice, mult=4) if use_rife else (src_slice, "disabled")
        n_hi = len(src_hi)
        hi_fps_scale = float(n_hi - 1) / float(max(1, n_src_use - 1))
        total_span = max(1.0, sum(raw_speeds))
        pos_scale = min(1.0, float(n_src_use - 1.5) / total_span)
        pos = 0.0
        for i, sp in enumerate(raw_speeds):
            hi_idx = min(n_hi - 1, max(0, int(round(pos * hi_fps_scale))))
            frm = src_hi[hi_idx]
            if sp >= 1.95:
                frm = _apply_motion_blur_burst(frm, 0.24)
            out_frames.append(frm)
            pos += sp * pos_scale

    elif preset in ("pump_zoom_shake", "velocity_pump_zoom_shake"):
        for i in range(n_out):
            t_s = i / fps
            frm = fa[i % len(fa)]
            # Find closest recent Kick impulse within [0.0, 0.26s]
            scale = 1.0
            dx, dy, blur_s = 0.0, 0.0, 0.0
            for ks in kicks_s:
                dt = t_s - ks
                if 0.0 <= dt <= 0.26:
                    p = dt / 0.26
                    pulse = math.sin(math.pi * (1.0 - p)) ** 1.6
                    scale = max(scale, 1.0 + 0.12 * pulse)
                    jolt = (1.0 - p) ** 2
                    dx += 11.0 * jolt * math.sin(dt * 95.0)
                    dy += 8.0 * jolt * math.cos(dt * 75.0)
                    blur_s = max(blur_s, 0.35 * (1.0 - p))
            if scale > 1.002 or abs(dx) > 0.4:
                M = np.float32([
                    [scale, 0.0, (1.0 - scale) * w * 0.5 + dx],
                    [0.0, scale, (1.0 - scale) * h * 0.5 + dy],
                ])
                frm = cv2.warpAffine(frm, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                if blur_s > 0.08:
                    frm = _apply_motion_blur_burst(frm, blur_s)
            out_frames.append(frm)

    elif preset in ("ghost_freeze", "velocity_ghost_freeze"):
        snare_t = snares_s[0] if snares_s else dur_s * 0.45
        snare_f = min(max(6, n_out - 10), int(round(snare_t * fps)))
        rem_f = max(1, n_out - (snare_f + 3))
        avail_tail = max(1.0, float(len(fa) - 1.5 - snare_f))
        post_speed = min(1.85, avail_tail / float(rem_f))
        pos = 0.0
        frozen_frm = None
        for i in range(n_out):
            if snare_f <= i < snare_f + 3:
                if frozen_frm is None:
                    frozen_frm = fa[min(len(fa) - 1, int(round(pos)))]
                step_k = (i - snare_f) + 1
                # Outward expanding ghost echoes over locked 3-frame snare accent
                ghost_sc = 1.0 + 0.042 * step_k
                M_g = np.float32([[ghost_sc, 0.0, (1.0 - ghost_sc) * w * 0.5], [0.0, ghost_sc, (1.0 - ghost_sc) * h * 0.5]])
                ghost = cv2.warpAffine(frozen_frm, M_g, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101)
                comp = cv2.addWeighted(frozen_frm, 0.68, ghost, 0.32, 0)
                out_frames.append(comp)
            else:
                speed = post_speed if i >= snare_f + 3 else min(1.0, float(len(fa) - 2) / float(max(1, snare_f)))
                idx = min(len(fa) - 1, int(round(pos)))
                frm = _apply_motion_blur_burst(fa[idx], 0.28 if i == snare_f + 3 or i == snare_f + 4 else 0.0)
                out_frames.append(frm)
                pos += speed

    elif preset in ("whip_ramp_chain", "velocity_whip_ramp_chain"):
        if not clip_b or not clip_b.exists():
            clip_b = clip_a
        fb = _read_clip_frames(clip_b, 90, from_tail=False, w=1080, h=1920)
        # Fast-Out 3.5x on A -> Cut on Kick -> Fast-In 3.5x on B -> Smooth RIFE 0.35x settle
        cut_f = int(round((kicks_s[0] if kicks_s else dur_s * 0.42) * fps))
        cut_f = max(8, min(n_out - 12, cut_f))
        pos_a = 0.0
        for i in range(cut_f):
            p = i / float(max(1, cut_f - 1))
            sp = 1.0 + 2.5 * (p ** 2)  # accelerates to 3.5x into cut
            idx = min(len(fa) - 1, int(round(pos_a)))
            frm = _apply_motion_blur_burst(fa[idx], 0.45 * (p ** 2))
            out_frames.append(frm)
            pos_a += sp
        fb_hi, rife_backend = rife_interpolate_frames(fb[:min(len(fb), 45)], mult=4) if use_rife else (fb, "disabled")
        n_b_rem = n_out - cut_f
        pos_b = 0.0
        hi_scale = float(len(fb_hi)) / float(max(1, min(len(fb), 45)))
        for j in range(n_b_rem):
            p = j / float(max(1, n_b_rem - 1))
            sp = 3.5 * ((1.0 - p) ** 2.2) + 0.35  # 3.5x whip entry decelerating smoothly into 0.35x RIFE slow-mo!
            hi_idx = min(len(fb_hi) - 1, int(round(pos_b * hi_scale)))
            frm = _apply_motion_blur_burst(fb_hi[hi_idx], 0.45 if p < 0.22 else 0.0)
            out_frames.append(frm)
            pos_b += sp
    else:
        raise ValueError(f"Unknown velocity preset: {preset}")

    enc = _encode_bgr_frames(out_frames, out_mp4, fps=fps)
    vram_end = probe_gpu_vram_mb()
    return {
        **enc,
        "effect": f"velocity:{preset}",
        "rife_backend": rife_backend,
        "kicks_s": kicks_s,
        "snares_s": snares_s,
        "vram_telemetry": {
            "start_mb": vram_start.get("used_mb", 0.0),
            "end_mb": vram_end.get("used_mb", 0.0),
            "under_4gb_budget": max(vram_start.get("used_mb", 0.0), vram_end.get("used_mb", 0.0)) < 3950.0,
        },
    }


def main() -> int:
    if "--isolated" in sys.argv[1:]:
        clean_argv = [a for a in sys.argv[1:] if a != "--isolated"]
        res_iso = resource_governor.run_isolated_stage(
            Path(__file__).absolute(),
            clean_argv,
            stage_name="visual_fx_isolated",
            cooldown_s=1.0,
        )
        out_txt = res_iso.get("stdout") or res_iso.get("stdout_tail") or ""
        if out_txt:
            print(out_txt.strip())
        return 0

    resource_governor.govern_runtime()
    ap = argparse.ArgumentParser(description="Subject cutout (rembg), moving RVM video-depth, & upscaler (v5.0 Featherweight).")
    ap.add_argument("--isolated", action="store_true", help="Run inside an ephemeral subprocess so OS reclaims 100%% RAM/VRAM on exit")
    sub = ap.add_subparsers(dest="cmd", required=True)

    c_img = sub.add_parser("cutout", help="Cut out subject from image into transparent PNG")
    c_img.add_argument("--input", required=True, type=Path)
    c_img.add_argument("--output", required=True, type=Path)
    c_img.add_argument("--model", default="u2net")
    c_img.add_argument("--in-venv", action="store_true", help=argparse.SUPPRESS)

    c_vid = sub.add_parser("cutout-frame", help="Extract video frame at timestamp and cut out subject")
    c_vid.add_argument("--video", required=True, type=Path)
    c_vid.add_argument("--time", type=float, default=1.0)
    c_vid.add_argument("--output", required=True, type=Path)
    c_vid.add_argument("--model", default="u2net")

    vd = sub.add_parser("video-depth", help="Place Depth-Text PNG behind moving subject with RVM ONNX")
    vd.add_argument("--video", required=True, type=Path)
    vd.add_argument("--overlay", required=True, type=Path)
    vd.add_argument("--output", required=True, type=Path)
    vd.add_argument("--downsample", type=float, default=0.25)
    vd.add_argument("--in-venv", action="store_true", help=argparse.SUPPRESS)

    mv = sub.add_parser("matte-video", help="Export grayscale alpha matte MP4 from RVM ONNX")
    mv.add_argument("--video", required=True, type=Path)
    mv.add_argument("--output", required=True, type=Path)
    mv.add_argument("--downsample", type=float, default=0.25)
    mv.add_argument("--in-venv", action="store_true", help=argparse.SUPPRESS)

    u_vid = sub.add_parser("upscale", help="Cleanly upscale <720p footage to 1080x1920")
    u_vid.add_argument("--input", required=True, type=Path)
    u_vid.add_argument("--output", required=True, type=Path)
    u_vid.add_argument("--width", type=int, default=1080)
    u_vid.add_argument("--height", type=int, default=1920)

    og = sub.add_parser("outline-glow", help="Object/Person outline + neon bloom glow (general IS-Net/U2Net or RVM)")
    og.add_argument("--video", required=True, type=Path)
    og.add_argument("--output", required=True, type=Path)
    og.add_argument("--color", default="#D4AF37")
    og.add_argument("--thickness", type=int, default=7)
    og.add_argument("--downsample", type=float, default=0.25)
    og.add_argument("--engine", default="general", choices=["auto", "general", "u2net", "rvm"])
    og.add_argument("--stride", type=int, default=0, help="Inference frame stride (0=auto: 3 for general, 2 for u2net, 1 for rvm)")
    og.add_argument("--in-venv", action="store_true", help=argparse.SUPPRESS)

    tc = sub.add_parser("track-callout", help="Track 2D feature cluster for rpTrackedCallout keyframes")
    tc.add_argument("--video", required=True, type=Path)
    tc.add_argument("--output", required=True, type=Path)
    tc.add_argument("--t-start", type=float, default=0.0)
    tc.add_argument("--t-end", type=float, default=None)
    tc.add_argument("--x", type=float, default=None)
    tc.add_argument("--y", type=float, default=None)
    tc.add_argument("--max-points", type=int, default=45)
    tc.add_argument("--in-venv", action="store_true", help=argparse.SUPPRESS)

    cr = sub.add_parser("cutout-reveal", help="Level C: IS-Net cutout of Clip B reveals 0.25s before background")
    cr.add_argument("--clip-a", required=True, type=Path)
    cr.add_argument("--clip-b", required=True, type=Path)
    cr.add_argument("--output", required=True, type=Path)
    cr.add_argument("--dur", type=float, default=0.40)

    pw = sub.add_parser("portal-wipe", help="Level C: Video-inside-Glyph scaling portal transition")
    pw.add_argument("--clip-a", required=True, type=Path)
    pw.add_argument("--clip-b", required=True, type=Path)
    pw.add_argument("--output", required=True, type=Path)
    pw.add_argument("--glyph", default="3")
    pw.add_argument("--dur", type=float, default=0.40)

    dw = sub.add_parser("depth-wipe", help="Level C: Depth Anything V2 Z-plane scene wipe")
    dw.add_argument("--clip-a", required=True, type=Path)
    dw.add_argument("--clip-b", required=True, type=Path)
    dw.add_argument("--output", required=True, type=Path)
    dw.add_argument("--dur", type=float, default=0.36)

    pc = sub.add_parser("prism-chroma", help="Level C: Restrained 25%% RGB chromatic split bridge")
    pc.add_argument("--clip-a", required=True, type=Path)
    pc.add_argument("--clip-b", required=True, type=Path)
    pc.add_argument("--output", required=True, type=Path)
    pc.add_argument("--dur", type=float, default=0.28)

    sb = sub.add_parser("speed-bridge", help="Level C: Velocity-matched 3.2x->cut->0.4x speed-ramp bridge")
    sb.add_argument("--clip-a", required=True, type=Path)
    sb.add_argument("--clip-b", required=True, type=Path)
    sb.add_argument("--output", required=True, type=Path)
    sb.add_argument("--dur", type=float, default=0.44)

    ng = sub.add_parser("named-object-glow", help="v3.5: YOLOE open-vocab + BiRefNet-Tiny Crop-to-Refine outline glow")
    ng.add_argument("--video", required=True, type=Path)
    ng.add_argument("--output", required=True, type=Path)
    ng.add_argument("--prompt", required=True, type=str, help='Target object e.g. "car wheel" or "oil bottle"')
    ng.add_argument("--color", default="#F59E0B")
    ng.add_argument("--thickness", type=int, default=7)
    ng.add_argument("--stride", type=int, default=8)
    ng.add_argument("--conf", type=float, default=0.16)
    ng.add_argument("--max-frames", type=int, default=0)

    om = sub.add_parser("object-anchored-match-cut", help="v3.5: Anchor shared hero object across cut while background swaps")
    om.add_argument("--clip-a", required=True, type=Path)
    om.add_argument("--clip-b", required=True, type=Path)
    om.add_argument("--output", required=True, type=Path)
    om.add_argument("--prompt", default="car wheel")
    om.add_argument("--bg-shader", default="CrossZoom")
    om.add_argument("--trans-dur", type=float, default=0.42)
    om.add_argument("--lead-in", type=float, default=2.0)
    om.add_argument("--lead-out", type=float, default=2.0)
    om.add_argument("--color", default="#F59E0B")
    om.add_argument("--min-iou", type=float, default=0.90)
    om.add_argument("--no-strict-iou", action="store_true")
    om.add_argument("--debug-overlay", type=Path, default=None)
    om.add_argument("--conf", type=float, default=0.14)

    fc_p = sub.add_parser("flash-cutout", help="Flash Cutout Transition (solid white BiRefNet silhouette strobe + Invert flash + punch-in)")
    fc_p.add_argument("--clip-a", required=True, type=Path)
    fc_p.add_argument("--clip-b", required=True, type=Path)
    fc_p.add_argument("--output", required=True, type=Path)
    fc_p.add_argument("--prompt", default="car, tire, oil bottle, bottle, person")
    fc_p.add_argument("--color", default="#FFFFFF")
    fc_p.add_argument("--bloom", type=float, default=22.0)
    fc_p.add_argument("--lead-in", type=float, default=2.0)
    fc_p.add_argument("--lead-out", type=float, default=2.2)
    fc_p.add_argument("--conf", type=float, default=0.14)

    vl_p = sub.add_parser("velocity", help="v4.0: RIFE 4x Beat-Synced Velocity Preset")
    vl_p.add_argument("--video", required=True, type=Path)
    vl_p.add_argument("--video-b", type=Path, default=None)
    vl_p.add_argument("--output", required=True, type=Path)
    vl_p.add_argument("--preset", default="beat_pulse", choices=["beat_pulse", "pump_zoom_shake", "ghost_freeze", "whip_ramp_chain"])
    vl_p.add_argument("--kicks", default="700,1700,2500", help="Comma-separated kick timestamps in ms")
    vl_p.add_argument("--snares", default="1200,2100", help="Comma-separated snare timestamps in ms")
    vl_p.add_argument("--dur", type=float, default=3.2)
    vl_p.add_argument("--no-rife", action="store_true")

    args = ap.parse_args()
    if args.cmd == "cutout":
        res = cutout_subject(args.input, args.output, args.model)
    elif args.cmd == "cutout-frame":
        res = extract_and_cutout_frame(args.video, args.time, args.output, args.model)
    elif args.cmd == "video-depth":
        res = depth_text_over_moving_video(args.video, args.overlay, args.output, args.downsample)
    elif args.cmd == "matte-video":
        res = export_rvm_matte_video(args.video, args.output, args.downsample)
    elif args.cmd == "outline-glow":
        res = rvm_outline_glow(args.video, args.output, args.color, args.thickness, args.downsample, args.engine, args.stride)
    elif args.cmd == "track-callout":
        res = track_object_points(args.video, args.output, args.t_start, args.t_end, args.x, args.y, args.max_points)
    elif args.cmd == "cutout-reveal":
        res = cutout_foreground_reveal(args.clip_a, args.clip_b, args.output, args.dur)
    elif args.cmd == "portal-wipe":
        res = portal_mask_wipe(args.clip_a, args.clip_b, args.output, args.glyph, args.dur)
    elif args.cmd == "depth-wipe":
        res = depth_plane_wipe(args.clip_a, args.clip_b, args.output, args.dur)
    elif args.cmd == "prism-chroma":
        res = prism_chromatic_transition(args.clip_a, args.clip_b, args.output, args.dur)
    elif args.cmd == "speed-bridge":
        res = speed_ramp_bridge(args.clip_a, args.clip_b, args.output, args.dur)
    elif args.cmd == "named-object-glow":
        res = named_object_glow(args.video, args.output, args.prompt, args.color, args.thickness, args.stride, args.conf, args.max_frames)
    elif args.cmd == "object-anchored-match-cut":
        try:
            res = object_anchored_match_cut(
                clip_a=args.clip_a, clip_b=args.clip_b, out_mp4=args.output,
                prompt=args.prompt, bg_shader=args.bg_shader,
                trans_dur_s=args.trans_dur, lead_in_s=args.lead_in, lead_out_s=args.lead_out,
                rim_glow_hex=args.color, min_iou=args.min_iou, strict_iou=not args.no_strict_iou,
                debug_overlay_path=args.debug_overlay, conf=args.conf,
            )
        except IoUGateError as exc:
            print(json.dumps(exc.report, indent=2))
            return 2
    elif args.cmd == "flash-cutout":
        res = flash_cutout_transition(args.clip_a, args.clip_b, args.output, args.prompt, args.color, args.bloom, args.lead_in, args.lead_out, args.conf)
    elif args.cmd == "velocity":
        km = [int(x.strip()) for x in args.kicks.split(",") if x.strip()]
        sm = [int(x.strip()) for x in args.snares.split(",") if x.strip()]
        res = apply_velocity_preset(args.video, args.output, args.preset, args.video_b, km, sm, args.dur, not args.no_rife)
    else:
        res = upscale_video(args.input, args.output, args.width, args.height)
    print(json.dumps(res, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
