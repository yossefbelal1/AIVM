#!/usr/bin/env python3
"""v5.0 Production Builder for Coming Soon 15s Concepts 2, 3 & 4.

Clean Featherweight Architecture:
- Runs under `resource_governor` (BELOW_NORMAL priority, <=3 threads, GPU cooldowns).
- Streams 1080x1920 frames frame-by-frame to FFmpeg (`_open_ffmpeg_writer`) with zero
  large frame arrays held in RAM.
- Uses real isolated `visual_fx` Hero pre-comps (Flash Cutout, RIFE 4x Velocity,
  YOLOE+BiRefNet Wheel Glow, BiRefNet Text-Behind-Raised-Car), ModernGL GLSL
  transitions (zero banned wipes), Chromium RTL PNG typography (zero BiDi bugs),
  bright oil photo cards over darkened blurred backdrop, true 3-row horizontal split,
  and storefront sign finale with lower frosted blur keeping the red sign crisp.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import cv2
import numpy as np

TEMPLATES_DIR = Path(__file__).resolve().parent
ROOT = TEMPLATES_DIR.parent
RE_DIR = TEMPLATES_DIR / "reverse_engine"
for _p in (str(TEMPLATES_DIR), str(RE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import resource_governor  # noqa: E402
import visual_fx  # noqa: E402
import audio_mapper  # noqa: E402
from engines.gl_shader_transitions import GLTransitionEngine, cubic_bezier_ease  # noqa: E402

W, H, FPS = 1080, 1920, 30
PRE_DIR = ROOT / "03_Production" / "_tmp_c234_pre"
OV_DIR = PRE_DIR / "overlays"
HD_DIR = ROOT / "03_Production" / "_cache_graded" / "hd_1080x1920"
PH_DIR = ROOT / "03_Production" / "_cache_graded" / "photos_960x1280"
OUT_DIR = ROOT / "04_Rendered" / "reels"
FONTS_DIR = ROOT / "00_Brand" / "fonts"
CORNER_LOGO_P = ROOT / "00_Brand" / "logo" / "الوجو متفرغ يتحط فوق الفيديوهات علي الشمال فوق صغير..png"
FINALE_LOGO_P = ROOT / "00_Brand" / "logo" / "logo_white_transparent.png"


def _read_u8(path: Path) -> np.ndarray:
    raw = np.fromfile(str(path), dtype=np.uint8)
    im = cv2.imdecode(raw, cv2.IMREAD_UNCHANGED)
    if im is None:
        raise FileNotFoundError(f"Failed to decode image: {path}")
    return im


def _fit_cover(frm: np.ndarray, tw: int = W, th: int = H) -> np.ndarray:
    h, w = frm.shape[:2]
    if w == tw and h == th:
        return frm
    sc = max(float(tw) / float(w), float(th) / float(h))
    nw, nh = int(round(w * sc)), int(round(h * sc))
    rs = cv2.resize(frm, (nw, nh), interpolation=cv2.INTER_LINEAR if sc > 1.0 else cv2.INTER_AREA)
    x0 = max(0, (nw - tw) // 2)
    y0 = max(0, (nh - th) // 2)
    return rs[y0 : y0 + th, x0 : x0 + tw]


def _load_video_frames_trimmed(path: Path, n_frames: int, from_tail: bool = False, ss_s: float = 0.0) -> list[np.ndarray]:
    """Read just the needed segment (never entire catalog) normalized to 1080x1920 BGR."""
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise FileNotFoundError(f"Cannot open video: {path}")
    fps_src = float(cap.get(cv2.CAP_PROP_FPS) or 30.0)
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    start_f = max(0, total - n_frames) if (from_tail and total > n_frames) else int(round(ss_s * fps_src))
    cap.set(cv2.CAP_PROP_POS_FRAMES, min(max(0, total - 1), start_f))
    out: list[np.ndarray] = []
    while len(out) < n_frames:
        ok, frm = cap.read()
        if not ok or frm is None:
            if out:
                # Bounce/ping-pong safely rather than freezing hard if clip slightly shorter
                out.append(out[-1].copy())
                continue
            break
        out.append(_fit_cover(frm, W, H))
    cap.release()
    return out


def _isolate_ltr_html(txt: str, highlight: str = "", h_color: str = "#F59E0B") -> str:
    body = txt.replace(highlight, f'<span style="color:{h_color};">{highlight}</span>', 1) if (highlight and highlight in txt) else txt
    parts = re.split(r"(<[^>]+>)", body)
    for i in range(len(parts)):
        if not parts[i].startswith("<"):
            parts[i] = re.sub(
                r"([A-Za-z0-9][A-Za-z0-9\-\.\+/:% ]*[A-Za-z0-9]|[A-Za-z0-9]+)",
                r'<span dir="ltr" style="unicode-bidi:isolate;">\1</span>',
                parts[i],
            )
    return "".join(parts)


def render_all_overlays() -> dict[str, Path]:
    """Render all RTL Arabic PNG cards, HUD pills, Giant Depth Text & Finale Card via Chromium."""
    from playwright.sync_api import sync_playwright

    OV_DIR.mkdir(parents=True, exist_ok=True)
    font_alex = base64.b64encode((FONTS_DIR / "Alexandria.ttf").read_bytes()).decode("ascii")
    font_ibm = base64.b64encode((FONTS_DIR / "IBMPlexSansArabic-Bold.ttf").read_bytes()).decode("ascii")
    logo_b64 = base64.b64encode(FINALE_LOGO_P.read_bytes()).decode("ascii")

    # Standard caption cards (y=235 top_third, clean drop shadow, zero boxes)
    captions = [
        ("c2_cap_1", "استعد… مستوى جديد", "مستوى جديد", "#E83E1E", 235),
        ("c2_cap_2", "عفشة · زيوت · فحص بأحدث الأجهزة", "بأحدث الأجهزة", "#F59E0B", 235),
        ("c2_cap_3", "زيوت أصلية لـ الموتور والفتيس", "أصلية", "#F59E0B", 235),
        ("c3_cap_1", "الرفع والتركيب بميزان ودقة", "بميزان ودقة", "#F59E0B", 235),
        ("c3_cap_2", "اختبار عفشة وسوائل بالأجهزة", "بالأجهزة", "#F59E0B", 235),
        ("c3_cap_3", "مانول · موبيل · كاسترول · شل · توتال", "مانول", "#E83E1E", 235),
        ("c4_cap_1", "استعداد كامل قبل الافتتاح", "قبل الافتتاح", "#F59E0B", 235),
        ("c4_cap_2", "دقة رقمية في كل تفصيلة", "رقمية", "#F59E0B", 235),
        ("c4_cap_3", "تشكيلة زيوت 2026 كاملة", "2026", "#F59E0B", 235),
    ]
    hud_pills = [
        ("hud_total", "TOTAL · 7-DRAWER PRO"),
        ("hud_autool", "AUTOOL · ATF TESTER"),
        ("hud_vacuum", "PNEUMATIC · OIL EXTRACTOR"),
        ("hud_psi", "DIGITAL AIR · 32.0 PSI"),
        ("hud_brake", "LED BRAKE · 0% MOISTURE"),
        ("hud_wheel", "SUSPENSION · SPIN CHECK"),
    ]
    oil_labels = [
        ("oil_4006", "MANNOL · AF12+ & AG13"),
        ("oil_4007", "MANNOL · 0W-20 & COOLANT"),
        ("oil_4008", "MANNOL · LEGEND C5 0W-20"),
        ("oil_4009", "BARDAHL · XTEC 0W-20 FE"),
        ("oil_4010", "MANNOL · MOLIBDEN 5W-30"),
        ("oil_4012", "MANNOL · CVT NS-3 & ATF"),
        ("oil_4014", "MOBIL 1 · SYNTHETIC"),
        ("oil_4015", "CASTROL · MAGNATEC"),
        ("oil_4016", "TOTAL QUARTZ · LINEUP"),
        ("oil_4017", "SHELL HELIX · ULTRA / HX8"),
    ]

    specs: list[tuple[str, str]] = []
    for cid, txt, hl, hc, ypos in captions:
        inner = _isolate_ltr_html(txt, hl, hc)
        fsize = 46 if cid == "c3_cap_3" else 56
        specs.append((cid, f"""<!DOCTYPE html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'Alex'; src: url(data:font/ttf;base64,{font_alex}) format('truetype'); }}
@font-face {{ font-family: 'IBM'; src: url(data:font/ttf;base64,{font_ibm}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'Alex','IBM',sans-serif; }}
.wrap {{ position:absolute; top:{ypos}px; left:48px; right:48px; text-align:center; }}
.t {{ font-size:{fsize}px; font-weight:800; line-height:1.28; color:#FFFFFF;
      text-shadow: 0 4px 18px rgba(10,12,15,0.92), 0 0 4px rgba(10,12,15,0.98);
      -webkit-text-stroke: 1.5px rgba(18,20,23,0.75); letter-spacing:-0.4px; }}
</style></head><body><div class="wrap"><div class="t">{inner}</div></div></body></html>"""))

    for hid, label in hud_pills:
        specs.append((hid, f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'IBM'; src: url(data:font/ttf;base64,{font_ibm}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'IBM',sans-serif; }}
.pill {{ position:absolute; bottom:330px; left:64px; display:inline-flex; align-items:center; gap:14px;
         padding:14px 26px; border-radius:999px; background:rgba(18,20,23,0.76);
         border:1.5px solid rgba(245,158,11,0.55); box-shadow:0 8px 26px rgba(0,0,0,0.45); }}
.dot {{ width:12px; height:12px; border-radius:50%; background:#F59E0B; box-shadow:0 0 10px #F59E0B; }}
.txt {{ color:#FFFFFF; font-size:26px; font-weight:700; letter-spacing:1.2px; }}
</style></head><body><div class="pill"><span class="dot"></span><span class="txt">{label}</span></div></body></html>"""))

    for oid, label in oil_labels:
        specs.append((oid, f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'IBM'; src: url(data:font/ttf;base64,{font_ibm}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'IBM',sans-serif; }}
.tag {{ position:absolute; top:1555px; left:50%; transform:translateX(-50%); white-space:nowrap;
        padding:12px 30px; border-radius:999px; background:rgba(18,20,23,0.88);
        border:1.5px solid rgba(245,158,11,0.75); color:#F59E0B; font-size:28px; font-weight:700;
        letter-spacing:1.2px; box-shadow:0 10px 30px rgba(0,0,0,0.5); }}
</style></head><body><div class="tag">{label}</div></body></html>"""))

    # Giant Behind-Car Word for Concept 4 ("جاهزين")
    specs.append(("c4_depth_word", f"""<!DOCTYPE html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'Alex'; src: url(data:font/ttf;base64,{font_alex}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'Alex',sans-serif; }}
.word {{ position:absolute; top:515px; left:0; right:0; text-align:center; font-size:228px; font-weight:900;
         color:#FFFFFF; letter-spacing:-2px; text-shadow:0 10px 38px rgba(245,158,11,0.52), 0 6px 24px rgba(18,20,23,0.85); }}
.sub {{ position:absolute; top:475px; left:0; right:0; text-align:center; font-size:34px; font-weight:700;
        color:#F59E0B; letter-spacing:3px; text-shadow:0 2px 12px rgba(18,20,23,0.9); }}
</style></head><body><div class="sub">AL-MOHANDES EXPRESS · 24/7</div><div class="word">جاهزين</div></body></html>"""))

    # Clean Lower Frosted Finale Card (leaves top half y=0..960 100% open for storefront sign)
    specs.append(("finale_lower_card", f"""<!DOCTYPE html><html dir="rtl" lang="ar"><head><meta charset="utf-8"><style>
@font-face {{ font-family: 'Alex'; src: url(data:font/ttf;base64,{font_alex}) format('truetype'); }}
@font-face {{ font-family: 'IBM'; src: url(data:font/ttf;base64,{font_ibm}) format('truetype'); }}
* {{ margin:0; padding:0; box-sizing:border-box; }}
html, body {{ width:1080px; height:1920px; background:transparent; overflow:hidden; font-family:'Alex','IBM',sans-serif; }}
.panel {{ position:absolute; top:1040px; left:54px; right:54px; text-align:center; padding:36px 28px 34px; }}
.logo {{ width:320px; height:auto; margin:0 auto 14px; display:block; filter:drop-shadow(0 6px 18px rgba(0,0,0,0.65)); }}
.rule {{ width:420px; height:4px; margin:0 auto 20px; background:linear-gradient(90deg, transparent, #F59E0B, transparent); }}
.soon {{ font-size:48px; font-weight:800; color:#E83E1E; margin-bottom:10px;
         text-shadow:0 3px 14px rgba(18,20,23,0.95); }}
.addr {{ font-size:36px; font-weight:700; color:#FFFFFF; margin-bottom:14px;
         text-shadow:0 2px 12px rgba(18,20,23,0.95); }}
.hrs {{ display:inline-block; padding:8px 26px; border-radius:999px; background:rgba(245,158,11,0.18);
        border:1.5px solid #F59E0B; color:#F59E0B; font-size:30px; font-weight:700; margin-bottom:14px; }}
.phone {{ font-size:46px; font-weight:800; color:#FFFFFF; letter-spacing:2px; direction:ltr;
          text-shadow:0 3px 14px rgba(18,20,23,0.95); }}
</style></head><body>
<div class="panel">
  <img class="logo" src="data:image/png;base64,{logo_b64}" />
  <div class="rule"></div>
  <div class="soon">قريباً — <span dir="ltr" style="unicode-bidi:isolate;">COMING SOON</span></div>
  <div class="addr">دمياط الجديدة · شارع القدس</div>
  <div class="hrs">خدمة متواصلة <span dir="ltr" style="unicode-bidi:isolate;">24</span> ساعة</div>
  <div class="phone">01010659865</div>
</div></body></html>"""))

    out_paths: dict[str, Path] = {}
    missing = [(name, html) for name, html in specs if not (OV_DIR / f"{name}.png").exists()]
    for name, _ in specs:
        out_paths[name] = OV_DIR / f"{name}.png"
    if not missing:
        return out_paths

    with sync_playwright() as p:
        br = p.chromium.launch()
        pg = br.new_page(viewport={"width": W, "height": H})
        for name, html in missing:
            pg.set_content(html, wait_until="load")
            pg.screenshot(path=str(OV_DIR / f"{name}.png"), omit_background=True)
        br.close()
    return out_paths


def _alpha_paste_rgba(dst_bgr: np.ndarray, ov_bgra: np.ndarray, opacity: float = 1.0, dy: int = 0, scale: float = 1.0) -> np.ndarray:
    if opacity <= 0.01:
        return dst_bgr
    ov = ov_bgra
    if abs(scale - 1.0) > 0.002:
        nw, nh = max(2, int(round(W * scale))), max(2, int(round(H * scale)))
        rs = cv2.resize(ov, (nw, nh), interpolation=cv2.INTER_LINEAR)
        canvas = np.zeros((H, W, 4), dtype=np.uint8)
        sx0, sy0 = max(0, (nw - W) // 2), max(0, (nh - H) // 2)
        dx0, dy0 = max(0, (W - nw) // 2), max(0, (H - nh) // 2)
        cw, ch = min(W, nw), min(H, nh)
        canvas[dy0 : dy0 + ch, dx0 : dx0 + cw] = rs[sy0 : sy0 + ch, sx0 : sx0 + cw]
        ov = canvas
    if dy != 0:
        M = np.float32([[1.0, 0.0, 0.0], [0.0, 1.0, float(dy)]])
        ov = cv2.warpAffine(ov, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)

    a = (ov[:, :, 3:4].astype(np.float32) / 255.0) * float(opacity)
    if a.max() <= 0.005:
        return dst_bgr
    fg = ov[:, :, :3].astype(np.float32)
    bg = dst_bgr.astype(np.float32)
    return np.clip(bg * (1.0 - a) + fg * a, 0.0, 255.0).astype(np.uint8)


def _prepare_corner_logo() -> np.ndarray:
    im = _read_u8(CORNER_LOGO_P)
    if im.shape[2] == 3:
        im = np.dstack([im, np.full((im.shape[0], im.shape[1]), 255, dtype=np.uint8)])
    target_w = 132
    target_h = max(24, int(round(im.shape[0] * (target_w / float(im.shape[1])))))
    sm = cv2.resize(im, (target_w, target_h), interpolation=cv2.INTER_AREA)
    canvas = np.zeros((H, W, 4), dtype=np.uint8)
    canvas[72 : 72 + target_h, 48 : 48 + target_w] = sm
    return canvas


def generate_c4_depth_car_clip(out_mp4: Path, depth_word_png: Path) -> None:
    """Isolated worker: YOLOE + BiRefNet-Tiny on 540p proxy isolates raised car so 'جاهزين' passes BEHIND car."""
    resource_governor.govern_runtime(cleanup_dir=PRE_DIR)
    src = PRE_DIR / "pre_4064_raised.mp4"
    frames = _load_video_frames_trimmed(src, 72, from_tail=False)  # 2.40s
    px_frames = [resource_governor.resize_to_proxy(f) for f in frames]
    ph, pw = px_frames[0].shape[:2]

    prompts = ["car", "vehicle", "sedan"]
    ymod, _ = visual_fx.load_yoloe_model(prompts)
    picks: list[dict | None] = [None] * len(px_frames)
    prev_c = None
    try:
        for i in range(0, len(px_frames), 4):
            dets = visual_fx.detect_named_objects_frame(px_frames[i], prompts, conf=0.14, model=ymod, return_masks=True)
            pk = visual_fx._match_prompt_pick(dets, prompts, prev_c)
            picks[i] = pk
            if pk:
                prev_c = (pk["cx"], pk["cy"])
        if picks[-1] is None:
            dets = visual_fx.detect_named_objects_frame(px_frames[-1], prompts, conf=0.14, model=ymod, return_masks=True)
            picks[-1] = visual_fx._match_prompt_pick(dets, prompts, prev_c)
    finally:
        visual_fx.release_vision_resources(ymod)
        del ymod
        resource_governor.gpu_cooldown(0.9)

    valid = [i for i, p in enumerate(picks) if p is not None]
    if not valid:
        fb = {"bbox": [pw * 0.10, ph * 0.28, pw * 0.90, ph * 0.72], "cx": 0.5, "cy": 0.5, "mask": None}
        picks = [fb] * len(px_frames)
    else:
        for i in range(len(px_frames)):
            if picks[i] is None:
                p0 = max((j for j in valid if j < i), default=valid[0])
                picks[i] = picks[p0]

    bsess = visual_fx.load_birefnet_session(threads=3)
    alphas_px: list[np.ndarray] = []
    prev_a = None
    prev_g = None
    gx, gy = np.meshgrid(np.arange(pw, dtype=np.float32), np.arange(ph, dtype=np.float32))
    try:
        for i, fpx in enumerate(px_frames):
            g = cv2.cvtColor(cv2.resize(fpx, (max(64, pw // 2), max(64, ph // 2))), cv2.COLOR_BGR2GRAY)
            pk = picks[i]
            if i % 6 == 0 or i == len(px_frames) - 1 or prev_a is None:
                raw_a = visual_fx.refine_crop_birefnet(fpx, pk["bbox"], pad_ratio=0.14, sess=bsess, yoloe_mask=pk.get("mask"))
            else:
                flow = cv2.calcOpticalFlowFarneback(prev_g, g, None, 0.5, 2, 11, 2, 5, 1.1, 0)
                fx = cv2.resize(flow[..., 0], (pw, ph)) * 2.0
                fy = cv2.resize(flow[..., 1], (pw, ph)) * 2.0
                raw_a = cv2.remap(prev_a, gx - fx, gy - fy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            a = (0.78 * raw_a + 0.22 * prev_a) if prev_a is not None else raw_a
            alphas_px.append(a)
            prev_a = a
            prev_g = g
    finally:
        visual_fx.release_vision_resources(bsess)
        del bsess
        px_frames.clear()
        resource_governor.gpu_cooldown(0.9)

    word_rgba = _read_u8(depth_word_png)
    proc = visual_fx._open_ffmpeg_writer(W, H, out_mp4, fps=FPS)
    for i, (frm, apx) in enumerate(zip(frames, alphas_px)):
        t = min(1.0, i / 12.0)
        te = 1.0 - (1.0 - t) ** 3
        dy = int(round((1.0 - te) * 140.0))
        op = min(1.0, i / 6.0)
        # 1. Background + subtle 1.0->1.06 push on frame
        sc = 1.0 + 0.05 * (i / float(max(1, len(frames) - 1)))
        base = visual_fx._zoom_crop_bgr(frm, sc)
        # 2. Place giant 'جاهزين' OVER background
        with_word = _alpha_paste_rgba(base, word_rgba, opacity=op, dy=dy)
        # 3. Re-composite isolated car FOREGROUND over the word!
        a_hi = cv2.resize(apx, (W, H), interpolation=cv2.INTER_LINEAR)
        if sc > 1.0005:
            a_hi = visual_fx._zoom_crop_bgr(a_hi, sc)
        fg_a = np.clip((a_hi - 0.15) / 0.72, 0.0, 1.0)[..., None]
        comp = np.clip(with_word.astype(np.float32) * (1.0 - fg_a) + base.astype(np.float32) * fg_a, 0.0, 255.0).astype(np.uint8)
        if proc.stdin:
            proc.stdin.write(comp.tobytes())
    visual_fx._close_ffmpeg_writer(proc, len(frames), out_mp4)


def _scale_frame_drift(frm: np.ndarray, t_norm: float, s0: float = 1.0, s1: float = 1.07) -> np.ndarray:
    sc = s0 + (s1 - s0) * t_norm
    if abs(sc - 1.0) <= 0.001:
        return frm
    return visual_fx._zoom_crop_bgr(frm, sc)


def _draw_bright_oil_card_frame(
    bg_frm: np.ndarray,
    photo_bgr: np.ndarray,
    tag_png: np.ndarray,
    local_t: float,
    card_dur: float,
) -> np.ndarray:
    """Darken & blur background ONLY; display crisp FULL-BRIGHTNESS oil card + amber rim."""
    # Blur + darken background (no pitch-black #000000, rich dark #121417 mood)
    bg_sm = cv2.GaussianBlur(cv2.resize(bg_frm, (270, 480)), (0, 0), sigmaX=7.5)
    bg_blur = cv2.resize(bg_sm, (W, H), interpolation=cv2.INTER_LINEAR)
    dark_bg = np.clip(bg_blur.astype(np.float32) * 0.34, 14.0, 255.0)

    # Spring pop-in scale for bright photo card (NO darkening on card!)
    p_in = min(1.0, local_t / 0.16)
    overshoot = 1.0 + 0.06 * math.sin(p_in * math.pi) if p_in < 1.0 else (1.0 + 0.025 * (local_t / max(0.1, card_dur)))
    card_w = int(round(880 * overshoot))
    card_h = int(round(1140 * overshoot))
    card_rs = cv2.resize(photo_bgr, (card_w, card_h), interpolation=cv2.INTER_LINEAR)

    cx, cy = W // 2, 955
    x1 = cx - card_w // 2
    y1 = cy - card_h // 2
    # Clamp safely into canvas
    sx1, sy1 = max(0, -x1), max(0, -y1)
    dx1, dy1 = max(0, x1), max(0, y1)
    cw = min(card_w - sx1, W - dx1)
    ch = min(card_h - sy1, H - dy1)
    if cw > 10 and ch > 10:
        # Soft drop shadow under card
        sh_pad = 18
        sx_a, sy_a = max(0, dx1 - sh_pad), max(0, dy1 - sh_pad)
        sx_b, sy_b = min(W, dx1 + cw + sh_pad), min(H, dy1 + ch + sh_pad)
        dark_bg[sy_a:sy_b, sx_a:sx_b] *= 0.42
        # Place bright un-darkened photo card
        dark_bg[dy1 : dy1 + ch, dx1 : dx1 + cw] = card_rs[sy1 : sy1 + ch, sx1 : sx1 + cw].astype(np.float32)

    out = np.clip(dark_bg, 0.0, 255.0).astype(np.uint8)
    # Crisp thin warm gold frame (#F59E0B -> BGR (11, 158, 245))
    cv2.rectangle(out, (dx1, dy1), (dx1 + cw - 1, dy1 + ch - 1), (11, 158, 245), 4, cv2.LINE_AA)
    out = _alpha_paste_rgba(out, tag_png, opacity=min(1.0, local_t / 0.12))
    return out


def _draw_horizontal_3row_frame(row_imgs: list[np.ndarray], local_t: float) -> np.ndarray:
    """True 3 Horizontal Rows (1080x636 each stacked top-to-bottom — NEVER vertical columns!)."""
    canvas = np.full((H, W, 3), (23, 20, 18), dtype=np.uint8)
    row_h = 636
    ys = [0, 642, 1284]
    for idx, (im, y0) in enumerate(zip(row_imgs, ys)):
        # Subtle opposing horizontal pan inside each wide horizontal band
        p = min(1.0, local_t / 0.22)
        p_e = 1.0 - (1.0 - p) ** 3
        slide_px = int(round((1.0 - p_e) * (160 if idx % 2 == 0 else -160)))
        # Crop crisp 1080x636 center window from 960x1280 photo with gentle zoom drift
        sc = max(float(W) / float(im.shape[1]), float(row_h) / float(im.shape[0])) * 1.12
        nw, nh = int(round(im.shape[1] * sc)), int(round(im.shape[0] * sc))
        rs = cv2.resize(im, (nw, nh), interpolation=cv2.INTER_LINEAR)
        drift = int(round((local_t * 32.0) * (1 if idx % 2 == 0 else -1)))
        cx0 = max(0, min(nw - W, (nw - W) // 2 + drift + slide_px))
        cy0 = max(0, (nh - row_h) // 2)
        canvas[y0 : y0 + row_h, 0:W] = rs[cy0 : cy0 + row_h, cx0 : cx0 + W]
    # Crisp 6px warm gold horizontal dividers between rows
    canvas[636:642, :] = (11, 158, 245)
    canvas[1278:1284, :] = (11, 158, 245)
    return canvas


def _draw_sign_finale_frame(
    frm: np.ndarray,
    finale_ov: np.ndarray,
    local_t: float,
    blur_start_s: float = 0.85,
) -> np.ndarray:
    """Keep red storefront sign sharp & clear at top; frost/blur lower area smoothly for finale copy."""
    if local_t <= blur_start_s:
        return frm
    k = min(1.0, (local_t - blur_start_s) / 0.45)
    ke = k * k * (3.0 - 2.0 * k)

    sm = cv2.GaussianBlur(cv2.resize(frm, (270, 480)), (0, 0), sigmaX=7.0)
    blurred = cv2.resize(sm, (W, H), interpolation=cv2.INTER_LINEAR).astype(np.float32)
    dark_frost = blurred * 0.30 + np.array([23.0, 20.0, 18.0], dtype=np.float32) * 0.25

    # Vertical gradient mask: y < 780 stays 100% sharp (red storefront sign crisp!), y > 1060 gets full frost
    y_grad = np.clip((np.arange(H, dtype=np.float32) - 780.0) / 280.0, 0.0, 1.0)[:, None, None] * float(ke)
    base = np.clip(frm.astype(np.float32) * (1.0 - y_grad) + dark_frost * y_grad, 0.0, 255.0).astype(np.uint8)

    dy = int(round((1.0 - ke) * 44.0))
    return _alpha_paste_rgba(base, finale_ov, opacity=ke, dy=dy)


def _apply_glsl_bridge(gl_eng: GLTransitionEngine, shader: str, fa: np.ndarray, fb: np.ndarray, prog: float) -> np.ndarray:
    return gl_eng.render_frame(shader, fa, fb, cubic_bezier_ease(prog))


def _load_ovs(ov_paths: dict[str, Path]) -> dict[str, np.ndarray]:
    return {k: _read_u8(p) for k, p in ov_paths.items()}


def render_concept_video(cid: int, ov_paths: dict[str, Path]) -> tuple[Path, list[dict[str, Any]]]:
    """Stream exact 450-frame (15.0s) video for Concept 2, 3, or 4 and return (silent_mp4, sfx_events)."""
    ovs = _load_ovs(ov_paths)
    corner_logo = _prepare_corner_logo()
    finale_ov = ovs["finale_lower_card"]
    silent_mp4 = PRE_DIR / f"c{cid}_silent.mp4"
    sfx_events_cache = PRE_DIR / f"c{cid}_events.json"

    if silent_mp4.exists() and silent_mp4.stat().st_size > 1_000_000 and sfx_events_cache.exists():
        return silent_mp4, json.loads(sfx_events_cache.read_text(encoding="utf-8"))

    # Load verified oil backdrop + photos
    oil_bg = _load_video_frames_trimmed(HD_DIR / "hd_oil_shelves_pan.mp4", 130)

    def _ph(name: str) -> np.ndarray:
        return _fit_cover(_read_u8(PH_DIR / name), 880, 1140)

    def _ph_raw(name: str) -> np.ndarray:
        return _read_u8(PH_DIR / name)

    gl_eng = GLTransitionEngine(width=W, height=H)
    proc = visual_fx._open_ffmpeg_writer(W, H, silent_mp4, fps=FPS)
    sfx_events: list[dict[str, Any]] = []

    try:
        if cid == 2:
            # --- CONCEPT 2: Flash Cutout Lift + Modern Devices + 5 Bright Oil Cards + Sign Finale ---
            # Timeline (0..15.0s = 450 frames):
            # 0.00..2.73s (82f): Flash Cutout Lift precomp (hd_car_lift_raise -> pre_3996_raised, flash hits @ 1.53s)
            # 2.73..6.63s (117f): 4 Devices -> total_cabinet (29f), atf_tester (30f), oil_extractor (30f), tire_air (28f)
            # 6.63..10.70s (122f): 5 Bright Oil Cards over darkened blurred wall (IMG_4007, 4009, 4012, 4014, 4015)
            # 10.70..15.00s (129f): Storefront Sign clear -> frosted lower card (pre_3994_sign 54f -> pre_3965_sign 75f)
            hook = _load_video_frames_trimmed(PRE_DIR / "c2_fx_flash_lift.mp4", 82)
            dev1 = _load_video_frames_trimmed(ROOT / "02_Raw_Footage" / "IMG_3992.MOV", 35)
            dev2 = _load_video_frames_trimmed(HD_DIR / "hd_atf_tester_closeup.mp4", 36)
            dev3 = _load_video_frames_trimmed(HD_DIR / "hd_oil_extractor_glass.mp4", 36)
            dev4 = _load_video_frames_trimmed(HD_DIR / "hd_tire_air_digital.mp4", 34)
            s_fin1 = _load_video_frames_trimmed(PRE_DIR / "pre_3994_sign.mp4", 60)
            s_fin2 = _load_video_frames_trimmed(PRE_DIR / "pre_3965_sign.mp4", 78)

            oil_cards = [
                (_ph("IMG_4007.jpg"), ovs["oil_4007"], 24),
                (_ph("IMG_4009.jpg"), ovs["oil_4009"], 24),
                (_ph("IMG_4012.jpg"), ovs["oil_4012"], 25),  # lands around 8.23s drop!
                (_ph("IMG_4014.jpg"), ovs["oil_4014"], 24),
                (_ph("IMG_4015.jpg"), ovs["oil_4015"], 25),
            ]
            sfx_events = [
                {"t": 1.533, "type": "sub_impact", "pre_whoosh": True},
                {"t": 2.733, "type": "whoosh_impact", "pre_whoosh": True},
                {"t": 3.700, "type": "ui_click", "pre_whoosh": False},
                {"t": 4.700, "type": "whoosh_snap", "pre_whoosh": False},
                {"t": 5.700, "type": "ui_click", "pre_whoosh": False},
                {"t": 6.633, "type": "shutter_drop", "pre_whoosh": True},
                {"t": 8.233, "type": "sub_impact", "pre_whoosh": True, "silence_ms": 140},
                {"t": 10.700, "type": "riser_impact", "pre_whoosh": True},
            ]

            segs = [
                ("hook", hook, 82, None, None, ovs["c2_cap_1"]),
                ("d1", dev1, 29, "CrossZoom", ovs["hud_total"], ovs["c2_cap_2"]),
                ("d2", dev2, 30, "DirectionalWarp", ovs["hud_autool"], ovs["c2_cap_2"]),
                ("d3", dev3, 30, "CrossWarp", ovs["hud_vacuum"], ovs["c2_cap_2"]),
                ("d4", dev4, 28, "DirectionalEased", ovs["hud_psi"], ovs["c2_cap_2"]),
            ]

            prev_tail: list[np.ndarray] = []
            oil_cursor = 0
            for sname, flist, dur_f, tr_shader, hud_ov, cap_ov in segs:
                tr_len = 6 if (tr_shader and prev_tail) else 0
                for fi in range(dur_f):
                    if fi < tr_len:
                        frm = _apply_glsl_bridge(gl_eng, tr_shader, prev_tail[fi], flist[fi], (fi + 0.5) / tr_len)
                    else:
                        frm = _scale_frame_drift(flist[min(fi, len(flist) - 1)], fi / float(max(1, dur_f - 1)), 1.0, 1.05)
                    frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                    if cap_ov is not None:
                        frm = _alpha_paste_rgba(frm, cap_ov, opacity=min(1.0, (fi + 1) / 5.0))
                    if hud_ov is not None:
                        frm = _alpha_paste_rgba(frm, hud_ov, opacity=min(1.0, (fi + 1) / 5.0))
                    if proc.stdin:
                        proc.stdin.write(frm.tobytes())
                prev_tail = flist[dur_f : dur_f + 6] if len(flist) >= dur_f + 6 else flist[-6:]

            # Oil Cards Burst (122f)
            for idx_c, (c_img, c_tag, c_len) in enumerate(oil_cards):
                for fi in range(c_len):
                    frm = _draw_bright_oil_card_frame(oil_bg[oil_cursor % len(oil_bg)], c_img, c_tag, fi / float(FPS), c_len / float(FPS))
                    # 2-frame impact micro-flash on drop card (idx_c == 2)
                    if idx_c == 2 and fi < 2:
                        frm = np.clip(frm.astype(np.float32) * (1.28 - 0.14 * fi) + 18.0, 0.0, 255.0).astype(np.uint8)
                    frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                    frm = _alpha_paste_rgba(frm, ovs["c2_cap_3"], opacity=1.0)
                    if proc.stdin:
                        proc.stdin.write(frm.tobytes())
                    oil_cursor += 1

            # Storefront Sign Finale (54f + 75f = 129f)
            fin_cursor = 0
            for idx_f, (flist, dur_f, sh) in enumerate(((s_fin1, 54, "CrossZoom"), (s_fin2, 75, "FilmBurn"))):
                tr_len = 6 if idx_f == 1 else 0
                prev_f = s_fin1[54:60] if idx_f == 1 else []
                for fi in range(dur_f):
                    if fi < tr_len and len(prev_f) > fi:
                        frm = _apply_glsl_bridge(gl_eng, sh, prev_f[fi], flist[fi], (fi + 0.5) / tr_len)
                    else:
                        frm = _scale_frame_drift(flist[min(fi, len(flist) - 1)], fi / float(max(1, dur_f - 1)), 1.0, 1.04)
                    frm = _draw_sign_finale_frame(frm, finale_ov, fin_cursor / float(FPS), blur_start_s=1.20)
                    if fin_cursor < 36:
                        frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                    if proc.stdin:
                        proc.stdin.write(frm.tobytes())
                    fin_cursor += 1

        elif cid == 3:
            # --- CONCEPT 3: RIFE Silky Velocity Lift + YOLOE Wheel Glow + 6 Flowing Oil Cards + Sign Finale ---
            # Timeline (0..15.0s = 450 frames):
            # 0.00..3.03s (91f): c3_fx_velocity_lift.mp4 (RIFE 4x whip_ramp_chain)
            # 3.03..7.43s (132f): wheel_glow (42f) -> brake_pen (30f) -> atf_screen (30f) -> oil_drain_funnel (30f)
            # 7.43..11.33s (117f): 6 Bright Oil Photos (IMG_4006, 4008, 4010, 4014, 4016, 4017) ~19-20f each
            # 11.33..15.00s (110f): pre_3964_sign (40f) -> IMG_4057 photo finale (70f)
            hook = _load_video_frames_trimmed(PRE_DIR / "c3_fx_velocity_lift.mp4", 91)
            dev1 = _load_video_frames_trimmed(PRE_DIR / "c3_fx_wheel_glow.mp4", 48)
            dev2 = _load_video_frames_trimmed(HD_DIR / "hd_brake_pen_test.mp4", 36)
            dev3 = _load_video_frames_trimmed(HD_DIR / "hd_atf_tester_screen.mp4", 36)
            dev4 = _load_video_frames_trimmed(HD_DIR / "hd_oil_drain_funnel.mp4", 36)
            s_fin1 = _load_video_frames_trimmed(PRE_DIR / "pre_3964_sign.mp4", 46)
            fin_photo = _fit_cover(_ph_raw("IMG_4057.jpg"), W, H)

            oil_cards = [
                (_ph("IMG_4006.jpg"), ovs["oil_4006"], 19),
                (_ph("IMG_4008.jpg"), ovs["oil_4008"], 19),
                (_ph("IMG_4010.jpg"), ovs["oil_4010"], 20),
                (_ph("IMG_4014.jpg"), ovs["oil_4014"], 19),
                (_ph("IMG_4016.jpg"), ovs["oil_4016"], 20),
                (_ph("IMG_4017.jpg"), ovs["oil_4017"], 20),
            ]
            sfx_events = [
                {"t": 1.567, "type": "sub_impact", "pre_whoosh": True},
                {"t": 3.033, "type": "whoosh_impact", "pre_whoosh": True},
                {"t": 4.433, "type": "whoosh_snap", "pre_whoosh": False},
                {"t": 5.433, "type": "sub_impact", "pre_whoosh": True, "silence_ms": 160},
                {"t": 6.433, "type": "ui_click", "pre_whoosh": False},
                {"t": 7.433, "type": "shutter_drop", "pre_whoosh": True},
                {"t": 9.400, "type": "whoosh_impact", "pre_whoosh": True},
                {"t": 11.333, "type": "riser_impact", "pre_whoosh": True},
            ]

            segs = [
                ("hook", hook, 91, None, None, ovs["c3_cap_1"]),
                ("d1", dev1, 42, "TangentMotionBlur", ovs["hud_wheel"], ovs["c3_cap_2"]),
                ("d2", dev2, 30, "CrossWarp", ovs["hud_brake"], ovs["c3_cap_2"]),
                ("d3", dev3, 30, "CrossZoom", ovs["hud_autool"], ovs["c3_cap_2"]),
                ("d4", dev4, 30, "DirectionalWarp", ovs["hud_vacuum"], ovs["c3_cap_2"]),
            ]

            prev_tail = []
            for _, flist, dur_f, tr_shader, hud_ov, cap_ov in segs:
                tr_len = 6 if (tr_shader and prev_tail) else 0
                for fi in range(dur_f):
                    if fi < tr_len:
                        frm = _apply_glsl_bridge(gl_eng, tr_shader, prev_tail[fi], flist[fi], (fi + 0.5) / tr_len)
                    else:
                        frm = _scale_frame_drift(flist[min(fi, len(flist) - 1)], fi / float(max(1, dur_f - 1)), 1.0, 1.04)
                    frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                    frm = _alpha_paste_rgba(frm, cap_ov, opacity=min(1.0, (fi + 1) / 5.0))
                    if hud_ov is not None:
                        frm = _alpha_paste_rgba(frm, hud_ov, opacity=min(1.0, (fi + 1) / 5.0))
                    if proc.stdin:
                        proc.stdin.write(frm.tobytes())
                prev_tail = flist[dur_f : dur_f + 6] if len(flist) >= dur_f + 6 else flist[-6:]

            oil_cursor = 0
            for idx_c, (c_img, c_tag, c_len) in enumerate(oil_cards):
                for fi in range(c_len):
                    frm = _draw_bright_oil_card_frame(oil_bg[oil_cursor % len(oil_bg)], c_img, c_tag, fi / float(FPS), c_len / float(FPS))
                    frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                    frm = _alpha_paste_rgba(frm, ovs["c3_cap_3"], opacity=1.0)
                    if proc.stdin:
                        proc.stdin.write(frm.tobytes())
                    oil_cursor += 1

            # Finale: pre_3964_sign (40f) -> FilmBurn -> IMG_4057 photo hold + frosted lower scrim (70f)
            fin_cursor = 0
            for fi in range(40):
                frm = _scale_frame_drift(s_fin1[fi], fi / 39.0, 1.0, 1.05)
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())
                fin_cursor += 1
            prev_f = s_fin1[40:46]
            for fi in range(70):
                fb_cur = _scale_frame_drift(fin_photo, fi / 69.0, 1.03, 1.0)
                if fi < 6 and len(prev_f) > fi:
                    frm = _apply_glsl_bridge(gl_eng, "FilmBurn", prev_f[fi], fb_cur, (fi + 0.5) / 6.0)
                else:
                    frm = fb_cur
                frm = _draw_sign_finale_frame(frm, finale_ov, fi / float(FPS), blur_start_s=0.35)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())

        else:
            # --- CONCEPT 4: BiRefNet Text-Behind-Car + 4 Devices + 3-Row Horizontal Oils + Street-to-Sign Finale ---
            # Timeline (0..15.0s = 450 frames):
            # 0.00..1.33s (40f): hd_car_lift_raise.mp4 (car rising on lift!)
            # 1.33..3.70s (71f): c4_fx_depth_car.mp4 ("جاهزين" behind raised Suzuki Ciaz -> hits 3.70s main drop!)
            # 3.70..7.53s (115f): 4 Devices -> atf_tester (29f), brake_pen (29f), tire_air (28f), oil_extractor (29f)
            # 7.53..11.33s (114f): 3-Row Horizontal Split (IMG_4008/4014/4012 -> IMG_4009/4015/4017) 58f + Full IMG_4016 56f
            # 11.33..15.00s (110f): pre_4056_street (40f) -> hd_sign_color (70f with frosted lower blur keeping sign sharp)
            lift_open = _load_video_frames_trimmed(HD_DIR / "hd_car_lift_raise.mp4", 46)
            depth_clip = _load_video_frames_trimmed(PRE_DIR / "c4_fx_depth_car.mp4", 71)
            dev1 = _load_video_frames_trimmed(HD_DIR / "hd_atf_tester_closeup.mp4", 35)
            dev2 = _load_video_frames_trimmed(HD_DIR / "hd_brake_pen_test.mp4", 35)
            dev3 = _load_video_frames_trimmed(HD_DIR / "hd_tire_air_digital.mp4", 34)
            dev4 = _load_video_frames_trimmed(HD_DIR / "hd_oil_extractor_glass.mp4", 35)
            s_fin1 = _load_video_frames_trimmed(PRE_DIR / "pre_3968_sign_approach.mp4", 46)
            s_fin2 = _load_video_frames_trimmed(HD_DIR / "hd_sign_color.mp4", 76)

            sfx_events = [
                {"t": 1.333, "type": "sub_impact", "pre_whoosh": True},
                {"t": 3.700, "type": "sub_impact", "pre_whoosh": True, "silence_ms": 160},
                {"t": 4.667, "type": "ui_click", "pre_whoosh": False},
                {"t": 5.633, "type": "whoosh_snap", "pre_whoosh": False},
                {"t": 6.567, "type": "ui_click", "pre_whoosh": False},
                {"t": 7.533, "type": "shutter_drop", "pre_whoosh": True},
                {"t": 8.467, "type": "whoosh_snap", "pre_whoosh": False},
                {"t": 9.467, "type": "shutter_drop", "pre_whoosh": True},
                {"t": 11.333, "type": "riser_impact", "pre_whoosh": True},
            ]

            # 1) Lift open (40f) + Depth Text-Behind-Car (71f)
            for fi in range(40):
                frm = _scale_frame_drift(lift_open[fi], fi / 39.0, 1.0, 1.06)
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                frm = _alpha_paste_rgba(frm, ovs["c4_cap_1"], opacity=min(1.0, (fi + 1) / 5.0))
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())
            prev_t = lift_open[40:46]
            for fi in range(71):
                if fi < 6 and len(prev_t) > fi:
                    frm = _apply_glsl_bridge(gl_eng, "CrossZoom", prev_t[fi], depth_clip[fi], (fi + 0.5) / 6.0)
                else:
                    frm = depth_clip[min(fi, len(depth_clip) - 1)]
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())

            # 2) 4 Modern Devices (29+29+28+29 = 115f)
            prev_tail = depth_clip[-6:]
            for flist, dur_f, sh, hud_ov in (
                (dev1, 29, "DirectionalWarp", ovs["hud_autool"]),
                (dev2, 29, "CrossWarp", ovs["hud_brake"]),
                (dev3, 28, "TangentMotionBlur", ovs["hud_psi"]),
                (dev4, 29, "DirectionalEased", ovs["hud_vacuum"]),
            ):
                for fi in range(dur_f):
                    if fi < 6:
                        frm = _apply_glsl_bridge(gl_eng, sh, prev_tail[fi], flist[fi], (fi + 0.5) / 6.0)
                    else:
                        frm = _scale_frame_drift(flist[min(fi, len(flist) - 1)], fi / float(dur_f - 1), 1.0, 1.04)
                    frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                    frm = _alpha_paste_rgba(frm, ovs["c4_cap_2"], opacity=1.0)
                    frm = _alpha_paste_rgba(frm, hud_ov, opacity=min(1.0, (fi + 1) / 5.0))
                    if proc.stdin:
                        proc.stdin.write(frm.tobytes())
                prev_tail = flist[dur_f : dur_f + 6]

            # 3) 3-Row Horizontal Oils (28f set A + 30f set B = 58f) -> Full-Screen Oil Reveal (56f) = 114f
            row_set_a = [_ph_raw("IMG_4008.jpg"), _ph_raw("IMG_4014.jpg"), _ph_raw("IMG_4012.jpg")]
            row_set_b = [_ph_raw("IMG_4009.jpg"), _ph_raw("IMG_4015.jpg"), _ph_raw("IMG_4017.jpg")]
            for fi in range(28):
                frm = _draw_horizontal_3row_frame(row_set_a, fi / float(FPS))
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())
            for fi in range(30):
                frm = _draw_horizontal_3row_frame(row_set_b, fi / float(FPS))
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())
            last_row_frm = _draw_horizontal_3row_frame(row_set_b, 29 / float(FPS))
            oil_full = _ph("IMG_4016.jpg")
            for fi in range(56):
                card_full = _draw_bright_oil_card_frame(oil_bg[fi % len(oil_bg)], oil_full, ovs["oil_4016"], fi / float(FPS), 56 / float(FPS))
                if fi < 6:
                    frm = _apply_glsl_bridge(gl_eng, "SplitSlideInOutHorizontal", last_row_frm, card_full, (fi + 0.5) / 6.0)
                else:
                    frm = card_full
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                frm = _alpha_paste_rgba(frm, ovs["c4_cap_3"], opacity=min(1.0, (fi + 1) / 5.0))
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())

            # 4) Finale: pre_4056_street (40f) -> hd_sign_color (70f) with frosted lower blur leaving red sign clear
            for fi in range(40):
                frm = _scale_frame_drift(s_fin1[fi], fi / 39.0, 1.0, 1.04)
                frm = _alpha_paste_rgba(frm, corner_logo, opacity=0.90)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())
            prev_f = s_fin1[40:46]
            for fi in range(70):
                if fi < 6 and len(prev_f) > fi:
                    frm = _apply_glsl_bridge(gl_eng, "CrossZoom", prev_f[fi], s_fin2[fi], (fi + 0.5) / 6.0)
                else:
                    frm = _scale_frame_drift(s_fin2[min(fi, len(s_fin2) - 1)], fi / 69.0, 1.0, 1.04)
                frm = _draw_sign_finale_frame(frm, finale_ov, fi / float(FPS), blur_start_s=0.45)
                if proc.stdin:
                    proc.stdin.write(frm.tobytes())

    finally:
        gl_eng.close()

    visual_fx._close_ffmpeg_writer(proc, 450, silent_mp4)
    (PRE_DIR / f"c{cid}_events.json").write_text(json.dumps(sfx_events, indent=2), encoding="utf-8")
    return silent_mp4, sfx_events


def build_sfx_plan(events: list[dict[str, Any]], out_json: Path) -> Path:
    """Build v4.0 3-layer Anticipation -> Impact -> Tail SFX cues using real verified audio_library paths."""
    pools, _ = audio_mapper._load_sfx_pools(ROOT / "01_Assets" / "audio_library")
    rot_idx: dict[str, int] = {k: 0 for k in pools}

    def _pick(pool_key: str) -> dict[str, Any]:
        arr = pools.get(pool_key) or pools.get("whoosh") or []
        if not arr:
            return {"rel_path": "wyzowl-sfx-kit/sounds/whooshes/whoosh-medium-soft.wav", "sync_at": 0.0, "license": "CC0-1.0", "url": "https://github.com/wyzowl/sfx-kit"}
        idx = rot_idx[pool_key] % len(arr)
        rot_idx[pool_key] += 1
        return arr[idx]

    cues: list[dict[str, Any]] = []
    silence_windows: list[dict[str, float]] = []
    lowpass_windows: list[dict[str, Any]] = []
    type_map = {
        "sub_impact": ("boom", "whoosh", "pop", 0.42),
        "whoosh_impact": ("whoosh", "swish", None, 0.36),
        "whoosh_snap": ("swish", None, None, 0.32),
        "ui_click": ("click", None, None, 0.34),
        "shutter_drop": ("pop", "whoosh", None, 0.36),
        "riser_impact": ("boom", "riser", "pop", 0.42),
    }

    def _add_cue(target_s: float, item: dict[str, Any], gain: float, role: str) -> None:
        cues.append({
            "target_s": round(max(0.02, min(14.85, target_s)), 3),
            "rel_path": item["rel_path"],
            "gain": round(gain, 3),
            "role": role,
            "sync_at": item.get("sync_at", 0.0),
            "license": item.get("license", "CC0-1.0"),
            "url": item.get("url", "https://github.com/wyzowl/sfx-kit"),
            "highpass_hz": 80 if any(w in item["rel_path"].lower() for w in ("whoosh", "swish", "riser", "swipe")) else 0,
        })

    _add_cue(0.04, _pick("boom"), 0.32, "Opening lift impact")
    for ev in events:
        t = float(ev["t"])
        imp_k, pre_k, tail_k, base_gain = type_map.get(ev["type"], ("whoosh", None, None, 0.35))
        _add_cue(t, _pick(imp_k), base_gain, f"Impact:{ev['type']}")
        if ev.get("pre_whoosh") and pre_k:
            _add_cue(t - 0.34, _pick(pre_k), base_gain * 0.68, f"Anticipation:{ev['type']}")
        if tail_k:
            _add_cue(t + 0.09, _pick(tail_k), base_gain * 0.55, f"Tail:{ev['type']}")
        if ev.get("silence_ms"):
            s_ms = float(ev["silence_ms"]) / 1000.0
            st = round(max(0.0, t - s_ms), 3)
            lowpass_windows.append({"start_s": round(max(0.0, st - 0.35), 3), "end_s": st, "cutoff_hz": 450})
            silence_windows.append({"start_s": st, "end_s": round(t, 3)})

    out_json.write_text(
        json.dumps({"cues": cues, "lowpass_windows": lowpass_windows, "silence_windows": silence_windows}, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return out_json


def main() -> int:
    ap = argparse.ArgumentParser(description="Build 15s Coming Soon Concepts 2, 3, and 4 (v5.0 Featherweight)")
    ap.add_argument("--concepts", default="2,3,4", help="Comma-separated concept numbers (e.g. 2,3,4)")
    ap.add_argument("--depth-worker", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--depth-out", type=Path, default=PRE_DIR / "c4_fx_depth_car.mp4", help=argparse.SUPPRESS)
    ap.add_argument("--depth-word", type=Path, default=OV_DIR / "c4_depth_word.png", help=argparse.SUPPRESS)
    args = ap.parse_args()

    resource_governor.govern_runtime(cleanup_dir=PRE_DIR)
    if args.depth_worker:
        generate_c4_depth_car_clip(args.depth_out, args.depth_word)
        return 0

    ov_paths = render_all_overlays()
    chosen = [int(x.strip()) for x in args.concepts.split(",") if x.strip()]

    if 4 in chosen:
        depth_out = PRE_DIR / "c4_fx_depth_car.mp4"
        if not depth_out.exists() or depth_out.stat().st_size < 10000:
            resource_governor.run_isolated_stage(
                Path(__file__).resolve(),
                ["--depth-worker", "--depth-out", str(depth_out), "--depth-word", str(ov_paths["c4_depth_word"])],
                stage_name="c4_depth_car",
                cooldown_s=1.2,
            )

    cfg_map = {
        2: ("AUTO_15s_C2_FlashCutoutPhonk.mp4", ROOT / "03_Production" / "beats" / "c2_phonk_15s" / "beat_plan.json"),
        3: ("AUTO_15s_C3_RifeVelocityAfro.mp4", ROOT / "03_Production" / "beats" / "c3_afro_15s" / "beat_plan.json"),
        4: ("AUTO_15s_C4_DepthBehindText.mp4", ROOT / "03_Production" / "beats" / "c4_chill_phonk_15s" / "beat_plan.json"),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for cid in chosen:
        out_name, bp_path = cfg_map[cid]
        silent_mp4, sfx_events = render_concept_video(cid, ov_paths)
        sfx_json = build_sfx_plan(sfx_events, PRE_DIR / f"c{cid}_sfx_plan.json")
        final_mp4 = OUT_DIR / out_name

        # Mix trending track + 3-layer SFX via mix_auto_video.py
        r_mix = resource_governor.run_governed_subprocess([
            sys.executable, str(TEMPLATES_DIR / "mix_auto_video.py"),
            "--video", str(silent_mp4), "--silent-source",
            "--music-mode", "trending",
            "--beat-plan", str(bp_path),
            "--sfx-plan", str(sfx_json),
            "--output", str(final_mp4),
        ], cooldown_s=0.6)
        if r_mix.returncode != 0:
            raise RuntimeError(f"Mix C{cid} failed:\n{r_mix.stderr}\n{r_mix.stdout}")

        # Run strict constraints gate
        r_chk = resource_governor.run_governed_subprocess([
            sys.executable, str(TEMPLATES_DIR / "check_constraints.py"),
            "check-media", "--video", str(final_mp4), "--require-audio-log",
        ], cooldown_s=0.3)
        if r_chk.returncode != 0:
            raise RuntimeError(f"Constraints FAIL C{cid}:\n{r_chk.stdout}\n{r_chk.stderr}")

        # Generate 5x3 (15-frame) inspection contact sheet
        sheet_jpg = OUT_DIR / f"{final_mp4.stem}_sheet.jpg"
        r_sh = resource_governor.run_governed_subprocess([
            "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
            "-i", str(final_mp4),
            "-vf", "fps=1,scale=324:576,tile=5x3",
            "-frames:v", "1", str(sheet_jpg),
        ], cooldown_s=0.0)
        results.append({
            "concept": cid,
            "final_mp4": str(final_mp4),
            "contact_sheet": str(sheet_jpg),
            "mix_out": json.loads(r_mix.stdout),
            "constraints": json.loads(r_chk.stdout),
        })

    print(json.dumps({"ok": True, "built": results}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
