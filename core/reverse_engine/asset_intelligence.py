#!/usr/bin/env python3
"""Layer 1/2 Project-Agnostic Deep Asset Intelligence (`asset_intelligence.py` v4.6).

Generates rich, reusable `ASSET_INTELLIGENCE.json` + `asset_embeddings.npz` for ANY project/domain:
1. Separated Entry / Mid / Exit Camera Motion (`0.6s` windows) via RANSAC Homography
   so `transition_selector.py` knows exact entry/exit vectors without foreground confusion.
2. Open-Vocabulary Object Detection & Normalized Bounds (`YOLOE-26s-seg` / `YOLOE-11s-seg`)
   at start / mid / end frames (`entry_objects`, `mid_objects`, `exit_objects`).
3. Structured 9-Dimension Deep Asset DNA (`schema_version = "4.6"`):
   - Dim 1a: `geometry_entry` & `geometry_exit` (HoughCircles + contour roundness + edge orientation + symmetry)
   - Dim 1b: `motion_physics` (Farneback optical flow curl / divergence / drift)
   - Dim 2:  `lighting_and_time` (Lab/HSV time_of_day, environment, setting_type, lighting_style, color_temperature, palette, contrast_ratio)
   - Dim 3:  `cinematography` (shot_size, camera_angle, entry/mid/exit_motion, eye_trace_entry_xy, eye_trace_exit_xy)
   - Dim 4:  `events_and_subjects` (primary_action, objects_*, has_human_face, has_working_hands, mood_vibe)
   - Dim 5:  `DINOv2-small` 384-d L2-normalized structural embeddings (`asset_embeddings.npz`)
4. Percentile-Calibrated `interest_score`, `interest_tier`, & `usage_role` across all assets
   (Top 17.5% HERO_HOOK, Bottom 17.5% BORING, Middle ~65% STANDARD / B_ROLL).
5. Automatic Match-Cut Pair Discovery (`auto_match_cut_pairs`).

Hardware Discipline:
- Sequential VRAM / RAM execution:
  - Phase 1: Pure OpenCV (0 VRAM) probes motion, geometry, flow physics, lighting, face/saliency, and stages frames.
  - Phase 2: Loads `YOLOE` once, extracts object tags for uncached items, and unloads cleanly (`release_vision_resources`).
  - Phase 3: Loads `facebook/dinov2-small` sequentially (batch 16, <=4GB VRAM), saves `asset_embeddings.npz`, and unloads cleanly.
- Smart `--resume` checkpointing reuses valid v4.6 DNA + `.npz` embeddings, or upgrades v4.5 object caches without re-running YOLOE.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import shutil
import sys
import time
from pathlib import Path
from typing import Any

import cv2
import numpy as np

# Import shared helpers from visual_fx without binding to any specific client project
RE_DIR = Path(__file__).absolute().parent
TEMPLATES_DIR = RE_DIR.parent
for _p in (str(RE_DIR), str(TEMPLATES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import resource_governor  # noqa: E402
from shot_matcher import _infer_shot_size  # noqa: E402
import visual_fx  # noqa: E402

DEFAULT_PROMPTS = [
    "car", "car wheel", "tire", "oil bottle", "bottle", "engine",
    "person", "product", "box", "screen", "tool", "building", "room",
]

DEFAULT_PROBES_PER_WINDOW = 6
DINOV2_MODEL_ID = "facebook/dinov2-small"
DINOV2_EMBED_DIM = 384
_FACE_CASCADE: cv2.CascadeClassifier | None = None
_FACE_CASCADE_CHECKED = False


def _extract_dominant_hex(bgr_img: np.ndarray, k: int = 3) -> list[str]:
    if bgr_img is None or bgr_img.size == 0:
        return ["#121417"]
    small = cv2.resize(bgr_img, (48, 84), interpolation=cv2.INTER_AREA)
    pixels = small.reshape(-1, 3).astype(np.float32)
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 12, 1.0)
    _, labels, centers = cv2.kmeans(pixels, k, None, criteria, 3, cv2.KMEANS_PP_CENTERS)
    counts = np.bincount(labels.flatten(), minlength=k)
    order = np.argsort(-counts)
    out: list[str] = []
    for idx in order:
        b, g, r = [int(np.clip(round(v), 0, 255)) for v in centers[idx]]
        out.append(f"#{r:02X}{g:02X}{b:02X}")
    return out


def _ransac_window_motion(frames_bgr: list[np.ndarray]) -> dict[str, Any]:
    """Classify camera motion across a short frame sequence (e.g. first 0.8s or last 0.8s)."""
    if len(frames_bgr) < 2:
        return {"motion": "static", "fg_energy": 0.0, "motion_energy": 0.0, "avg_inliers": 1.0}

    grays = [cv2.cvtColor(cv2.resize(f, (270, 480)), cv2.COLOR_BGR2GRAY) for f in frames_bgr]
    dx_l, dy_l, sc_l, inliers_l, fg_l, diff_l = [], [], [], [], [], []
    for i in range(len(grays) - 1):
        g0, g1 = grays[i], grays[i + 1]
        diff_l.append(float(np.abs(g1.astype(np.float32) - g0.astype(np.float32)).mean()))
        pts0 = cv2.goodFeaturesToTrack(g0, maxCorners=90, qualityLevel=0.02, minDistance=12)
        if pts0 is None or len(pts0) < 8:
            continue
        pts1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts0, None, winSize=(15, 15), maxLevel=2)
        if pts1 is None or st is None:
            continue
        good0, good1 = pts0[st.flatten() == 1], pts1[st.flatten() == 1]
        if len(good0) < 8:
            continue
        H, mask = cv2.findHomography(good0, good1, cv2.RANSAC, 4.0)
        if H is None or mask is None:
            continue
        inliers_l.append(float(mask.flatten().mean()))
        dx_l.append(float(H[0, 2]) / 270.0)
        dy_l.append(float(H[1, 2]) / 480.0)
        det2 = float(H[0, 0] * H[1, 1] - H[0, 1] * H[1, 0])
        sc_l.append(math.sqrt(max(0.05, abs(det2))) - 1.0)
        proj = cv2.perspectiveTransform(good0.reshape(-1, 1, 2), H).reshape(-1, 2)
        fg_l.append(float(np.percentile(np.linalg.norm(good1.reshape(-1, 2) - proj, axis=1), 85)))

    cum_dx = float(sum(dx_l))
    cum_dy = float(sum(dy_l))
    cum_sc = float(sum(sc_l))
    avg_in = float(np.mean(inliers_l)) if inliers_l else 1.0
    fg_e = round(float(np.mean(fg_l)) if fg_l else 0.0, 2)
    mot_e = round(float(np.mean(diff_l)) if diff_l else 0.0, 2)

    motion = "static"
    if avg_in < 0.48 and fg_e > 12.0:
        motion = "handheld"
    elif avg_in >= 0.50:
        if abs(cum_sc) > 0.038 and abs(cum_sc) > max(abs(cum_dx), abs(cum_dy)) * 0.55:
            motion = "zoom_in" if cum_sc > 0 else "zoom_out"
        elif max(abs(cum_dx), abs(cum_dy)) > 0.045:
            if abs(cum_dx) >= abs(cum_dy):
                motion = "pan_right" if cum_dx < 0 else "pan_left"
            else:
                motion = "tilt_down" if cum_dy < 0 else "tilt_up"
    return {
        "motion": motion,
        "fg_energy": fg_e,
        "motion_energy": mot_e,
        "avg_inliers": round(avg_in, 3),
    }


def _get_face_cascade() -> cv2.CascadeClassifier | None:
    global _FACE_CASCADE, _FACE_CASCADE_CHECKED
    if _FACE_CASCADE_CHECKED:
        return _FACE_CASCADE
    _FACE_CASCADE_CHECKED = True
    try:
        haar_dir = getattr(getattr(cv2, "data", None), "haarcascades", None)
        if haar_dir:
            xml_path = Path(haar_dir) / "haarcascade_frontalface_default.xml"
            if xml_path.exists():
                clf = cv2.CascadeClassifier(str(xml_path))
                if not clf.empty():
                    _FACE_CASCADE = clf
    except Exception:
        _FACE_CASCADE = None
    return _FACE_CASCADE


def _analyze_geometry(frame_bgr: np.ndarray | None) -> dict[str, Any]:
    """Dimension 1a: Pure-OpenCV circle, edge orientation, symmetry & dominant shape probe."""
    if frame_bgr is None or frame_bgr.size == 0:
        return {
            "circles": [],
            "dominant_line_angle_deg": 0.0,
            "symmetry_score": 0.0,
            "dominant_shape": "organic",
        }

    fh, fw = frame_bgr.shape[:2]
    scale = min(1.0, 384.0 / float(max(1, max(fh, fw))))
    if scale < 0.99:
        work = cv2.resize(frame_bgr, (max(32, int(round(fw * scale))), max(32, int(round(fh * scale)))), interpolation=cv2.INTER_AREA)
    else:
        work = frame_bgr
    h, w = work.shape[:2]
    min_dim = float(max(1, min(w, h)))

    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    gray_eq = clahe.apply(gray)
    blurred = cv2.GaussianBlur(gray_eq, (5, 5), 1.2)
    edges = cv2.Canny(blurred, 60, 150)

    # 1. Circle candidates via HoughCircles + circular contour verification
    min_r = max(10, int(round(min_dim * 0.06)))
    max_r = max(min_r + 8, int(round(min_dim * 0.48)))
    candidates: list[tuple[float, float, float, float]] = []

    def _score_circle(cx: float, cy: float, r: float, contour_bonus: float = 0.0) -> float:
        if r < min_r or r > max_r or not (0.0 <= cx < w and 0.0 <= cy < h):
            return 0.0
        angles = np.linspace(0.0, 2.0 * math.pi, 36, endpoint=False)
        band = max(2, int(round(r * 0.08)))
        hits = 0
        valid = 0
        for ang in angles:
            ca, sa = math.cos(ang), math.sin(ang)
            in_bounds = False
            hit = False
            for dr in range(-band, band + 1):
                px = int(round(cx + (r + dr) * ca))
                py = int(round(cy + (r + dr) * sa))
                if 0 <= px < w and 0 <= py < h:
                    in_bounds = True
                    if edges[py, px] > 0:
                        hit = True
                        break
            if in_bounds:
                valid += 1
                if hit:
                    hits += 1
        if valid < 18:
            return 0.0
        ring_support = hits / float(valid)

        x0 = max(0, int(round(cx - r)))
        x1 = min(w, int(round(cx + r)))
        y0 = max(0, int(round(cy - r)))
        y1 = min(h, int(round(cy + r)))
        radial_sym = 0.0
        if (x1 - x0) >= 12 and (y1 - y0) >= 12:
            patch = gray_eq[y0:y1, x0:x1].astype(np.float32)
            p_rot = cv2.flip(patch, -1)
            radial_sym = max(0.0, 1.0 - float(np.abs(patch - p_rot).mean()) / 68.0)

        strength = 0.55 * ring_support + 0.35 * radial_sym + 0.10 * contour_bonus
        if ring_support < 0.32:
            strength *= 0.55
        return float(np.clip(strength, 0.0, 1.0))

    hough = cv2.HoughCircles(
        blurred,
        cv2.HOUGH_GRADIENT,
        dp=1.2,
        minDist=max(20, int(round(min_dim * 0.14))),
        param1=115,
        param2=46,
        minRadius=min_r,
        maxRadius=max_r,
    )
    if hough is not None and len(hough) > 0:
        for c in hough[0][:12]:
            cx, cy, r = float(c[0]), float(c[1]), float(c[2])
            sc = _score_circle(cx, cy, r, contour_bonus=0.22)
            if sc >= 0.50:
                candidates.append((cx, cy, r, sc))

    # Circular contour check (catches partial/clean circular parts Hough might rank low)
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    rect_hits = 0
    vert_cyl_hits = 0
    for cnt in contours:
        if len(cnt) < 8:
            continue
        area = float(cv2.contourArea(cnt))
        if area < 0.006 * w * h:
            continue
        perim = float(cv2.arcLength(cnt, True))
        if perim <= 1e-3:
            continue
        circularity = (4.0 * math.pi * area) / (perim * perim)
        if circularity >= 0.60:
            (cx_c, cy_c), r_c = cv2.minEnclosingCircle(cnt)
            fill_ratio = area / max(1.0, math.pi * r_c * r_c)
            if fill_ratio >= 0.52 and min_r <= r_c <= max_r:
                sc = _score_circle(float(cx_c), float(cy_c), float(r_c), contour_bonus=min(1.0, circularity))
                if sc >= 0.38:
                    candidates.append((float(cx_c), float(cy_c), float(r_c), sc))

        if area >= 0.02 * w * h:
            bx, by, bw, bh = cv2.boundingRect(cnt)
            extent = area / float(max(1, bw * bh))
            approx = cv2.approxPolyDP(cnt, 0.04 * perim, True)
            if 4 <= len(approx) <= 6 and extent >= 0.68 and 0.35 <= (bw / max(1.0, float(bh))) <= 2.8:
                rect_hits += 1
            if (bh / max(1.0, float(bw))) >= 1.85 and extent >= 0.52:
                vert_cyl_hits += 1

    # Deduplicate overlapping circles and keep up to 3 strongest + fit concentric ellipses
    candidates.sort(key=lambda item: -item[3])
    circles_out: list[dict[str, float]] = []
    for cx, cy, r, sc in candidates:
        if any(math.hypot(cx - (prev["cx"] * w), cy - (prev["cy"] * h)) < 0.12 * min_dim for prev in circles_out):
            continue
        circles_out.append({
            "cx": round(float(np.clip(cx / float(w), 0.0, 1.0)), 4),
            "cy": round(float(np.clip(cy / float(h), 0.0, 1.0)), 4),
            "r_norm": round(float(r / min_dim), 4),
            "strength": round(sc, 3),
        })
        if len(circles_out) >= 3:
            break

    # Extract fitted ellipses (major, minor, aspect_ratio, angle_deg, outer_rim vs inner_core)
    ellipses_raw: list[dict[str, Any]] = []
    for cnt in contours:
        if len(cnt) < 8:
            continue
        area = float(cv2.contourArea(cnt))
        if area < 0.010 * w * h:
            continue
        perim = float(cv2.arcLength(cnt, True))
        if perim <= 1e-3 or ((4.0 * math.pi * area) / (perim * perim)) < 0.52:
            continue
        try:
            (ecx, ecy), (ax1, ax2), e_ang = cv2.fitEllipse(cnt)
        except cv2.error:
            continue
        major = max(float(ax1), float(ax2), 1.0)
        minor = min(float(ax1), float(ax2), major)
        if (major / min_dim) < 0.16 or (major / min_dim) > 1.15:
            continue
        ellipses_raw.append({
            "cx": round(float(np.clip(ecx / float(w), 0.0, 1.0)), 4),
            "cy": round(float(np.clip(ecy / float(h), 0.0, 1.0)), 4),
            "major_norm": round(major / min_dim, 4),
            "minor_norm": round(minor / min_dim, 4),
            "aspect_ratio": round(minor / major, 3),
            "angle_deg": round(float(e_ang % 180.0), 1),
            "role": "outer_rim",
        })
    ellipses_raw.sort(key=lambda e: -e["major_norm"])
    ellipses_out: list[dict[str, Any]] = []
    for e in ellipses_raw[:4]:
        # Distinguish nested liquid/hub inner_core from outer container rim
        for parent in ellipses_out:
            d_par = math.hypot(e["cx"] - parent["cx"], e["cy"] - parent["cy"])
            if d_par <= parent["major_norm"] * 0.28 and e["major_norm"] <= parent["major_norm"] * 0.78:
                e["role"] = "inner_core"
                break
        ellipses_out.append(e)
    if not ellipses_out and circles_out:
        c0 = circles_out[0]
        # Estimate minor/major aspect directly from edge intensity variance around circle axes
        ellipses_out.append({
            "cx": c0["cx"],
            "cy": c0["cy"],
            "major_norm": round(c0["r_norm"] * 2.0, 4),
            "minor_norm": round(c0["r_norm"] * 2.0, 4),
            "aspect_ratio": 1.0,
            "angle_deg": 0.0,
            "role": "outer_rim",
        })
    primary_ellipse = next((e for e in ellipses_out if e["role"] == "outer_rim"), ellipses_out[0] if ellipses_out else None)

    # 2. Canny edge line orientation histogram (18 bins across [0, 180) deg)
    gx = cv2.Sobel(blurred, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(blurred, cv2.CV_32F, 0, 1, ksize=3)
    edge_mask = edges > 0
    dominant_angle = 0.0
    line_anisotropy = 0.0
    horiz_bin = 0.0
    vert_bin = 0.0
    if int(edge_mask.sum()) > 20:
        mag = np.hypot(gx[edge_mask], gy[edge_mask])
        # Tangent orientation (line direction = gradient + 90 deg) in [0, 180)
        ang_deg = (np.degrees(np.arctan2(gy[edge_mask], gx[edge_mask])) + 90.0) % 180.0
        hist, _ = np.histogram(ang_deg, bins=18, range=(0.0, 180.0), weights=mag)
        total_w = float(hist.sum())
        if total_w > 1e-6:
            peak_idx = int(np.argmax(hist))
            dominant_angle = round(peak_idx * 10.0 + 5.0, 1)
            line_anisotropy = float(hist[peak_idx] / total_w)
            horiz_bin = float((hist[0] + hist[1] + hist[16] + hist[17]) / total_w)
            vert_bin = float((hist[7] + hist[8] + hist[9] + hist[10]) / total_w)

    # 3. Reflection & radial symmetry score [0.0..1.0]
    g_f = gray_eq.astype(np.float32)
    lr_sym = float(np.clip(1.0 - np.abs(g_f - cv2.flip(g_f, 1)).mean() / 78.0, 0.0, 1.0))
    ud_sym = float(np.clip(1.0 - np.abs(g_f - cv2.flip(g_f, 0)).mean() / 88.0, 0.0, 1.0))
    circ_sym = circles_out[0]["strength"] if circles_out else 0.0
    symmetry_score = round(float(np.clip(max(0.65 * lr_sym + 0.35 * ud_sym, circ_sym), 0.0, 1.0)), 3)

    # 4. Dominant shape classification (strictly from allowed enum)
    if circles_out and circles_out[0]["strength"] >= 0.58 and circles_out[0]["r_norm"] >= 0.11:
        dominant_shape = "circle"
    elif rect_hits >= 1 or (horiz_bin >= 0.28 and vert_bin >= 0.24):
        dominant_shape = "rect_frame"
    elif vert_cyl_hits >= 1 or (line_anisotropy >= 0.13 and 70.0 <= dominant_angle <= 110.0):
        dominant_shape = "vertical_cylinder"
    elif line_anisotropy >= 0.13:
        if dominant_angle <= 20.0 or dominant_angle >= 160.0:
            dominant_shape = "horizontal_line"
        elif 70.0 <= dominant_angle <= 110.0:
            dominant_shape = "vertical_cylinder"
        else:
            dominant_shape = "diagonal_line"
    else:
        dominant_shape = "organic"

    return {
        "circles": circles_out,
        "circles_detected": circles_out,
        "ellipses": ellipses_out,
        "primary_ellipse": primary_ellipse,
        "dominant_line_angle_deg": dominant_angle,
        "symmetry_score": symmetry_score,
        "dominant_shape": dominant_shape,
    }


def _flow_physics_window(frames_bgr: list[np.ndarray]) -> dict[str, Any]:
    """Farneback optical flow curl / divergence / directional drift for a frame sequence."""
    if len(frames_bgr) < 2:
        return {"label": "static", "curl": 0.0, "div": 0.0, "mag": 0.0}

    fh, fw = frames_bgr[0].shape[:2]
    scale = min(1.0, 224.0 / float(max(1, max(fh, fw))))
    w_s = max(48, int(round(fw * scale)))
    h_s = max(48, int(round(fh * scale)))
    grays = [cv2.cvtColor(cv2.resize(f, (w_s, h_s), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for f in frames_bgr]

    ys, xs = np.mgrid[0:h_s, 0:w_s].astype(np.float32)
    half_min = max(1.0, min(w_s, h_s) * 0.5)
    x_off = (xs - w_s * 0.5) / half_min
    y_off = (ys - h_s * 0.5) / half_min
    r_inv = 1.0 / np.sqrt(x_off * x_off + y_off * y_off + 1e-4)
    norm_scale = 100.0 / float(max(1, min(w_s, h_s)))

    curls, divs, vxs, vys, mags = [], [], [], [], []
    for i in range(len(grays) - 1):
        flow = cv2.calcOpticalFlowFarneback(grays[i], grays[i + 1], None, 0.5, 3, 15, 3, 5, 1.2, 0)
        vx = flow[..., 0] * norm_scale
        vy = flow[..., 1] * norm_scale
        # In image coords (x right, y down), CW torque around center is (vy * x_off - vx * y_off)
        curl_map = (vy * x_off - vx * y_off) * r_inv
        div_map = (vx * x_off + vy * y_off) * r_inv
        curls.append(float(curl_map.mean()))
        divs.append(float(div_map.mean()))
        vxs.append(float(vx.mean()))
        vys.append(float(vy.mean()))
        mags.append(float(np.hypot(vx, vy).mean()))

    curl_m = float(np.mean(curls))
    div_m = float(np.mean(divs))
    vx_m = float(np.mean(vxs))
    vy_m = float(np.mean(vys))
    mag_m = float(np.mean(mags))

    abs_curl = abs(curl_m)
    abs_div = abs(div_m)
    abs_vx = abs(vx_m)
    abs_vy = abs(vy_m)

    if mag_m < 0.20 and abs_curl < 0.18 and abs_div < 0.18:
        label = "static"
    elif abs_curl >= max(0.32, abs_div * 1.15, (abs_vx + abs_vy) * 0.65):
        label = "rotational_cw" if curl_m > 0 else "rotational_ccw"
    elif abs_div >= max(0.30, abs_curl * 1.10, (abs_vx + abs_vy) * 0.60):
        label = "radial_expand" if div_m > 0 else "radial_contract"
    elif abs_vy >= abs_vx * 1.15 and abs_vy >= 0.22:
        label = "vertical_flow_down" if vy_m >= 0 else "vertical_flow_up"
    elif abs_vx >= 0.22:
        label = "linear_horizontal"
    else:
        label = "static"

    return {
        "label": label,
        "curl": round(curl_m, 4),
        "div": round(div_m, 4),
        "mag": round(mag_m, 4),
    }


def _analyze_motion_physics(entry_seq: list[np.ndarray], exit_seq: list[np.ndarray]) -> dict[str, Any]:
    """Dimension 1b: Combined Farneback optical flow physics across entry & exit windows."""
    en = _flow_physics_window(entry_seq)
    ex = _flow_physics_window(exit_seq)
    if en["label"] == "static" and ex["label"] != "static":
        dominant = ex["label"]
    elif ex["label"] == "static" and en["label"] != "static":
        dominant = en["label"]
    else:
        dominant = en["label"] if en["mag"] >= ex["mag"] else ex["label"]
    return {
        "entry": en["label"],
        "exit": ex["label"],
        "dominant": dominant,
        "curl_score": round(0.5 * (en["curl"] + ex["curl"]), 4),
        "divergence_score": round(0.5 * (en["div"] + ex["div"]), 4),
    }


def _compute_eye_trace_xy(frame_bgr: np.ndarray | None, objects: list[dict[str, Any]]) -> list[float]:
    """Compute primary visual focal point [cx, cy] in [0..1] via YOLOE objects or gradient saliency."""
    valid_objs = [o for o in (objects or []) if float(o.get("conf", 0.0)) >= 0.16]
    if valid_objs:
        top_objs = sorted(valid_objs, key=lambda o: -float(o.get("conf", 0.0)) * (0.4 + 0.6 * min(1.0, float(o.get("area_ratio", 0.1)) * 3.0)))[:3]
        w_sum = 0.0
        cx_acc = 0.0
        cy_acc = 0.0
        for o in top_objs:
            wt = float(o.get("conf", 0.2)) * (0.4 + 0.6 * min(1.0, float(o.get("area_ratio", 0.1)) * 3.0))
            cx_acc += float(o.get("cx", 0.5)) * wt
            cy_acc += float(o.get("cy", 0.5)) * wt
            w_sum += wt
        if w_sum > 1e-6:
            return [
                round(float(np.clip(cx_acc / w_sum, 0.0, 1.0)), 4),
                round(float(np.clip(cy_acc / w_sum, 0.0, 1.0)), 4),
            ]

    if frame_bgr is None or frame_bgr.size == 0:
        return [0.5, 0.5]

    small = cv2.resize(frame_bgr, (160, 284), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    sal = cv2.GaussianBlur(np.hypot(gx, gy), (11, 11), 0)
    # Suppress outer 6% edge frame artifacts
    h, w = sal.shape
    sal[: max(1, int(h * 0.06)), :] = 0.0
    sal[h - max(1, int(h * 0.06)) :, :] = 0.0
    sal[:, : max(1, int(w * 0.06))] = 0.0
    sal[:, w - max(1, int(w * 0.06)) :] = 0.0

    weights = np.power(sal, 1.5)
    total_w = float(weights.sum())
    if total_w <= 1e-6:
        return [0.5, 0.5]
    ys, xs = np.mgrid[0:h, 0:w].astype(np.float32)
    cx = float((xs * weights).sum() / total_w) / float(w)
    cy = float((ys * weights).sum() / total_w) / float(h)
    return [round(float(np.clip(cx, 0.0, 1.0)), 4), round(float(np.clip(cy, 0.0, 1.0)), 4)]


def _analyze_lighting_base(frame_bgr: np.ndarray | None, dom_hex: list[str]) -> dict[str, Any]:
    """Pure visual lighting telemetry (LAB/HSV) without domain assumptions."""
    palette = (list(dom_hex) + ["#121417", "#121417", "#121417"])[:3]
    if frame_bgr is None or frame_bgr.size == 0:
        return {
            "lighting_style": "soft_diffused",
            "color_temperature": "neutral",
            "dominant_hex_palette": palette,
            "contrast_ratio": 2.5,
            "_top_v": 120.0,
            "_bot_v": 120.0,
            "_mean_v": 120.0,
            "_mean_s": 50.0,
            "_sky_frac": 0.0,
            "_warmth": 0.0,
        }

    small = cv2.resize(frame_bgr, (240, 320), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(small, cv2.COLOR_BGR2LAB)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

    p05 = float(np.percentile(gray, 5))
    p95 = float(np.percentile(gray, 95))
    contrast_ratio = round(p95 / max(5.0, p05), 3)

    v_ch = hsv[:, :, 2].astype(np.float32)
    s_ch = hsv[:, :, 1].astype(np.float32)
    h_ch = hsv[:, :, 0]
    mean_v = float(v_ch.mean())
    std_v = float(v_ch.std())
    mean_s = float(s_ch.mean())
    specular_frac = float((v_ch >= 242.0).mean())
    shadow_frac = float((v_ch <= 45.0).mean())

    hh, ww = v_ch.shape
    center_v = float(v_ch[int(hh * 0.30): int(hh * 0.70), int(ww * 0.30): int(ww * 0.70)].mean())
    border_mask = np.ones((hh, ww), dtype=bool)
    border_mask[int(hh * 0.22): int(hh * 0.82), int(ww * 0.18): int(ww * 0.82)] = False
    border_v = float(v_ch[border_mask].mean()) if border_mask.any() else mean_v

    if (border_v - center_v) > 48.0 and center_v < 115.0:
        lighting_style = "backlit_rim"
    elif mean_v < 88.0 and shadow_frac > 0.30:
        lighting_style = "low_key_moody"
    elif specular_frac >= 0.055 and std_v >= 52.0:
        lighting_style = "hard_specular"
    elif mean_v >= 145.0 and shadow_frac < 0.14:
        lighting_style = "high_key_bright"
    else:
        lighting_style = "soft_diffused"

    warmth = float(lab[:, :, 2].astype(np.float32).mean()) - 128.0
    if warmth >= 5.5:
        color_temp = "warm"
    elif warmth <= -4.0:
        color_temp = "cool"
    else:
        color_temp = "neutral"

    top_h = h_ch[: max(1, hh // 4), :]
    top_s = s_ch[: max(1, hh // 4), :]
    top_v_arr = v_ch[: max(1, hh // 4), :]
    sky_frac = float(((top_h >= 88) & (top_h <= 132) & (top_s >= 32) & (top_v_arr >= 110)).mean())

    return {
        "lighting_style": lighting_style,
        "color_temperature": color_temp,
        "dominant_hex_palette": palette,
        "contrast_ratio": contrast_ratio,
        "_top_v": round(float(top_v_arr.mean()), 2),
        "_bot_v": round(float(v_ch[int(hh * 0.75):, :].mean()), 2),
        "_mean_v": round(mean_v, 2),
        "_mean_s": round(mean_s, 2),
        "_sky_frac": round(sky_frac, 3),
        "_warmth": round(warmth, 2),
    }


def _detect_human_face(frames: list[np.ndarray], objs: list[dict[str, Any]]) -> bool:
    """Dimension 4 face check using Haar frontal face + confidence weight (0 VRAM)."""
    clf = _get_face_cascade()
    if clf is None:
        return False
    has_person = any(o.get("label", "").lower() == "person" and float(o.get("conf", 0.0)) >= 0.22 for o in (objs or []))
    for frm in frames:
        if frm is None or frm.size == 0:
            continue
        fh, fw = frm.shape[:2]
        scale = min(1.0, 360.0 / float(max(1, max(fh, fw))))
        small = cv2.resize(frm, (max(48, int(round(fw * scale))), max(48, int(round(fh * scale)))), interpolation=cv2.INTER_AREA) if scale < 0.99 else frm
        gray = cv2.equalizeHist(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
        min_sz = max(24, int(round(min(small.shape[:2]) * 0.08)))
        try:
            rects, _, weights = clf.detectMultiScale3(
                gray, scaleFactor=1.12, minNeighbors=5, minSize=(min_sz, min_sz), outputRejectLevels=True
            )
        except Exception:
            rects = clf.detectMultiScale(gray, scaleFactor=1.12, minNeighbors=5, minSize=(min_sz, min_sz))
            weights = np.ones((len(rects), 1), dtype=np.float32) * 2.0 if len(rects) else []
        if len(rects) == 0:
            continue
        frame_area = float(small.shape[0] * small.shape[1])
        min_w = 1.2 if has_person else 2.2
        for idx, (_, _, rw, rh) in enumerate(rects):
            wt = float(weights[idx][0]) if len(weights) > idx and hasattr(weights[idx], "__len__") else (float(weights[idx]) if len(weights) > idx else 1.5)
            area_r = (rw * rh) / max(1.0, frame_area)
            if wt >= min_w and 0.004 <= area_r <= 0.45:
                return True
    return False


def _detect_working_hands(frames: list[np.ndarray], objs: list[dict[str, Any]], fg_energy: float) -> bool:
    """Detect working hands via YOLOE hand/person+tool cues or active foreground skin motion."""
    obj_labels = {str(o.get("label", "")).lower() for o in (objs or []) if float(o.get("conf", 0.0)) >= 0.16}
    if any(k in lbl for lbl in obj_labels for k in ("hand", "glove")):
        return True
    if "person" in obj_labels and fg_energy >= 4.0:
        return True
    if "person" in obj_labels and any(k in obj_labels for k in ("tool", "bottle", "oil bottle", "spray", "box")):
        return True
    if not frames or frames[0] is None:
        return False

    # Foreground skin-tone + motion check inside central active region
    frm = cv2.resize(frames[0], (192, 256), interpolation=cv2.INTER_AREA)
    ycrcb = cv2.cvtColor(frm, cv2.COLOR_BGR2YCrCb)
    y_c, cr, cb = ycrcb[:, :, 0], ycrcb[:, :, 1], ycrcb[:, :, 2]
    skin = (y_c >= 65) & (cr >= 134) & (cr <= 172) & (cb >= 78) & (cb <= 126)
    center_skin = float(skin[25:230, 20:172].mean())
    if 0.015 <= center_skin <= 0.32 and fg_energy >= 5.5:
        if len(frames) >= 2 and frames[-1] is not None:
            frm2 = cv2.resize(frames[-1], (192, 256), interpolation=cv2.INTER_AREA)
            diff = np.abs(frm2.astype(np.float32) - frm.astype(np.float32)).mean(axis=2)
            skin_motion = float(diff[skin].mean()) if skin.any() else 0.0
            if skin_motion >= 10.0:
                return True
    return False


def _probe_video_cv_stage(
    clip_path: Path,
    window_sec: float = 0.6,
    ss_sec: float = 0.0,
    end_sec: float | None = None,
) -> tuple[dict[str, Any], list[np.ndarray]]:
    """Phase 1 pure-OpenCV probe inside [ss_sec, end_sec] returning 9D metadata + [start_bgr, mid_bgr, end_bgr]."""
    cap = cv2.VideoCapture(str(clip_path))
    if not cap.isOpened():
        raise RuntimeError(f"Cannot open video: {clip_path}")
    fps = float(cap.get(cv2.CAP_PROP_FPS)) or 30.0
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    full_dur = total_frames / max(fps, 1.0)

    s_f = max(0, min(max(0, total_frames - 4), int(round(ss_sec * fps))))
    e_f = total_frames - 1 if end_sec is None else min(total_frames - 1, max(s_f + 3, int(round(end_sec * fps))))
    span_frames = max(4, e_f - s_f + 1)
    dur_s = round(span_frames / max(fps, 1.0), 3)

    win_frames = min(span_frames - 1, max(4, int(round(window_sec * fps))))
    entry_end = min(e_f, s_f + win_frames)
    exit_start = max(s_f, e_f - win_frames)
    mid_idx = s_f + span_frames // 2
    mid_half = max(2, win_frames // 2)
    mid_start = max(s_f, mid_idx - mid_half)
    mid_end = min(e_f, mid_idx + mid_half)

    entry_idxs = sorted(set(int(round(x)) for x in np.linspace(s_f, entry_end, DEFAULT_PROBES_PER_WINDOW)))
    mid_idxs = sorted(set(int(round(x)) for x in np.linspace(mid_start, mid_end, DEFAULT_PROBES_PER_WINDOW)))
    exit_idxs = sorted(set(int(round(x)) for x in np.linspace(exit_start, e_f, DEFAULT_PROBES_PER_WINDOW)))
    all_wanted = sorted(set(entry_idxs + mid_idxs + [mid_idx] + exit_idxs))

    grabbed: dict[int, np.ndarray] = {}
    if all_wanted:
        wanted_set = set(all_wanted)
        max_f = all_wanted[-1]
        cur_f = all_wanted[0]
        cap.set(cv2.CAP_PROP_POS_FRAMES, cur_f)
        while cur_f <= max_f:
            if cur_f in wanted_set:
                ok, frm = cap.read()
                if ok and frm is not None:
                    frm = resource_governor.resize_to_proxy(frm)
                    grabbed[cur_f] = frm
                cur_f += 1
            else:
                nxt = next((w for w in all_wanted if w >= cur_f), max_f + 1)
                if nxt - cur_f > 90:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, nxt)
                    cur_f = nxt
                else:
                    if not cap.grab():
                        break
                    cur_f += 1
    cap.release()

    entry_seq = [grabbed[i] for i in entry_idxs if i in grabbed]
    mid_seq = [grabbed[i] for i in mid_idxs if i in grabbed]
    exit_seq = [grabbed[i] for i in exit_idxs if i in grabbed]
    mid_frm = grabbed.get(mid_idx)
    if mid_frm is None and entry_seq:
        mid_frm = entry_seq[0]
    start_frm = grabbed.get(entry_idxs[min(1, len(entry_idxs) - 1)])
    if start_frm is None:
        start_frm = mid_frm
    end_frm = grabbed.get(exit_idxs[max(0, len(exit_idxs) - 2)])
    if end_frm is None:
        end_frm = mid_frm

    en_m = _ransac_window_motion(entry_seq)
    mid_m = _ransac_window_motion(mid_seq)
    ex_m = _ransac_window_motion(exit_seq)

    if mid_frm is not None:
        small = cv2.resize(mid_frm, (270, 480))
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        brightness = round(float(hsv[:, :, 2].mean()), 2)
        sat = float(hsv[:, :, 1].mean())
        sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
        edge_density = round(float((cv2.Canny(gray, 80, 160) > 0).mean()), 3)
        dom_hex = _extract_dominant_hex(mid_frm, k=3)
    else:
        brightness, sat, sharpness, edge_density, dom_hex = 120.0, 60.0, 100.0, 0.1, ["#121417", "#121417", "#121417"]

    motion_energy = round(0.5 * (en_m["motion_energy"] + ex_m["motion_energy"]), 2)
    fg_energy = round(max(en_m["fg_energy"], ex_m["fg_energy"]), 2)

    geom_entry = _analyze_geometry(entry_seq[0] if entry_seq else start_frm)
    geom_exit = _analyze_geometry(exit_seq[-1] if exit_seq else end_frm)
    motion_physics = _analyze_motion_physics(entry_seq, exit_seq)
    lighting_base = _analyze_lighting_base(mid_frm, dom_hex)

    cv_meta = {
        "media_type": "video",
        "ss_s": round(s_f / max(fps, 1.0), 3),
        "end_s": round(e_f / max(fps, 1.0), 3),
        "source_full_dur_s": round(full_dur, 3),
        "dur_s": dur_s,
        "entry_motion": en_m["motion"],
        "mid_motion": mid_m["motion"],
        "exit_motion": ex_m["motion"],
        "entry_fg_energy": en_m["fg_energy"],
        "exit_fg_energy": ex_m["fg_energy"],
        "fg_energy": fg_energy,
        "motion_energy": motion_energy,
        "dominant_hex": dom_hex,
        "brightness_score": brightness,
        "sharpness_score": sharpness,
        "is_monochrome": sat < 18.0,
        "edge_density": edge_density,
        "geometry_entry": geom_entry,
        "geometry_exit": geom_exit,
        "motion_physics": motion_physics,
        "_lighting_base": lighting_base,
    }
    return cv_meta, [start_frm, mid_frm, end_frm]


def _probe_photo_cv_stage(img_path: Path) -> tuple[dict[str, Any], list[np.ndarray]]:
    data = np.fromfile(str(img_path), dtype=np.uint8)
    frm = cv2.imdecode(data, cv2.IMREAD_COLOR)
    if frm is None:
        raise RuntimeError(f"Cannot open image: {img_path}")
    frm = resource_governor.resize_to_proxy(frm)
    small = cv2.resize(frm, (270, 360))
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    brightness = round(float(hsv[:, :, 2].mean()), 2)
    sat = float(hsv[:, :, 1].mean())
    sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)
    edge_density = round(float((cv2.Canny(gray, 80, 160) > 0).mean()), 3)
    dom_hex = _extract_dominant_hex(frm, k=3)
    geom = _analyze_geometry(frm)
    lighting_base = _analyze_lighting_base(frm, dom_hex)
    cv_meta = {
        "media_type": "photo",
        "dur_s": 3.0,
        "entry_motion": "static",
        "mid_motion": "static",
        "exit_motion": "static",
        "entry_fg_energy": 0.0,
        "exit_fg_energy": 0.0,
        "fg_energy": 0.0,
        "motion_energy": 0.0,
        "dominant_hex": dom_hex,
        "brightness_score": brightness,
        "sharpness_score": sharpness,
        "is_monochrome": sat < 18.0,
        "edge_density": edge_density,
        "geometry_entry": geom,
        "geometry_exit": dict(geom),
        "motion_physics": {
            "entry": "static",
            "exit": "static",
            "dominant": "static",
            "curl_score": 0.0,
            "divergence_score": 0.0,
        },
        "_lighting_base": lighting_base,
    }
    return cv_meta, [frm]


def _refine_shot_size(tag: str, note: str, edge_density: float, objects: list[dict[str, Any]]) -> str:
    base_guess = _infer_shot_size(tag, note, edge_density)
    if base_guess not in ("ECU", "CU", "MCU", "MS", "WS"):
        base_guess = "MS"
    if not objects:
        return base_guess
    max_area = max(float(o.get("area_ratio", 0.0)) for o in objects)
    if max_area >= 0.42:
        return "ECU"
    if max_area >= 0.24 and base_guess not in ("ECU",):
        return "CU"
    if max_area < 0.07 and base_guess not in ("CU", "ECU"):
        return "WS"
    return base_guess


def _infer_lighting_and_time(rec: dict[str, Any]) -> dict[str, Any]:
    """Dimension 2: Complete lighting_and_time dictionary using OpenCV Lab/HSV + generic metadata."""
    lb = rec.pop("_lighting_base", None) or {}
    existing = rec.get("lighting_and_time") or {}
    palette = lb.get("dominant_hex_palette") or existing.get("dominant_hex_palette") or (list(rec.get("dominant_hex") or ["#121417"]) + ["#121417", "#121417"])[:3]
    lighting_style = lb.get("lighting_style") or existing.get("lighting_style") or "soft_diffused"
    color_temp = lb.get("color_temperature") or existing.get("color_temperature") or "neutral"
    contrast_ratio = float(lb.get("contrast_ratio") or existing.get("contrast_ratio") or 2.5)
    mean_v = float(lb.get("_mean_v", rec.get("brightness_score", 120.0)))
    mean_s = float(lb.get("_mean_s", 50.0))
    top_v = float(lb.get("_top_v", mean_v))
    sky_frac = float(lb.get("_sky_frac", 0.0))
    warmth = float(lb.get("_warmth", 0.0))

    raw_txt = f"{rec.get('tag', '')} {rec.get('note', '')} {rec.get('source_file', '')}".lower()
    objs = (rec.get("entry_objects") or []) + (rec.get("mid_objects") or []) + (rec.get("exit_objects") or [])
    obj_labels = {str(o.get("label", "")).lower() for o in objs if float(o.get("conf", 0.0)) >= 0.16}
    shot_size = rec.get("shot_size", "MS")

    if any(k in raw_txt for k in ("street", "outdoor", "exterior", "road", "parking", "facade", "storefront", "outside", "sky")) or (sky_frac >= 0.16 and top_v >= 132.0):
        environment = "outdoor"
    elif any(k in raw_txt for k in ("bay", "garage", "gate", "entrance", "canopy", "dock", "semi_open")):
        environment = "semi_open"
    elif any(k in raw_txt for k in ("indoor", "interior", "room", "shelf", "shelves", "shop", "store", "office", "studio", "workshop", "lift", "warehouse")):
        environment = "indoor"
    elif top_v >= 165.0 and mean_s >= 36.0 and warmth <= 3.0 and "room" not in obj_labels:
        environment = "outdoor"
    else:
        environment = "indoor"

    if environment == "outdoor":
        if mean_v < 78.0 or "night" in raw_txt:
            time_of_day = "night"
        elif warmth >= 10.0 and mean_v < 158.0 or "golden" in raw_txt or "sunset" in raw_txt:
            time_of_day = "golden_hour"
        else:
            time_of_day = "daylight"
    else:
        if "daylight" in raw_txt or (environment == "semi_open" and top_v >= 172.0 and warmth <= 2.5):
            time_of_day = "daylight"
        elif mean_v < 65.0 and "night" in raw_txt:
            time_of_day = "night"
        else:
            time_of_day = "indoor_artificial"

    if any(k in raw_txt for k in ("underbody", "under_lift", "chassis", "undercarriage")):
        setting_type = "under_lift"
    elif "engine" in obj_labels or any(k in raw_txt for k in ("engine", "hood", "motor")):
        setting_type = "engine_bay"
    elif any(k in raw_txt for k in ("shelf", "shelves", "aisle", "rack", "display")):
        setting_type = "shelf_display"
    elif environment == "outdoor" or any(k in raw_txt for k in ("street", "exterior", "storefront", "road", "facade")):
        setting_type = "street_exterior"
    elif any(k in raw_txt for k in ("workshop", "garage", "bay", "mechanic", "service", "lift")) or ("car" in obj_labels and environment != "outdoor"):
        setting_type = "workshop_bay"
    elif shot_size in ("ECU", "CU"):
        setting_type = "close_up_surface"
    elif environment == "indoor" or any(k in obj_labels for k in ("room", "building")):
        setting_type = "interior_space"
    else:
        setting_type = "close_up_surface" if shot_size == "MCU" else "interior_space"

    return {
        "time_of_day": time_of_day,
        "environment": environment,
        "setting_type": setting_type,
        "lighting_style": lighting_style,
        "color_temperature": color_temp,
        "dominant_hex_palette": palette,
        "contrast_ratio": round(contrast_ratio, 3),
        "_top_v": top_v,
        "_bot_v": float(lb.get("_bot_v", mean_v)),
    }


def _infer_camera_angle(rec: dict[str, Any], lt_meta: dict[str, Any]) -> str:
    """Dimension 3 camera angle heuristic from geometry, brightness gradient, objects & generic text."""
    raw_txt = f"{rec.get('tag', '')} {rec.get('note', '')} {rec.get('source_file', '')}".lower()
    if any(k in raw_txt for k in ("underbody", "under_lift", "underneath", "chassis")):
        return "underbody_up"
    if any(k in raw_txt for k in ("top_down", "top-down", "flatlay", "flat lay", "overhead")):
        return "top_down"
    if any(k in raw_txt for k in ("low_angle", "low angle")):
        return "low_angle"
    if any(k in raw_txt for k in ("high_angle", "high angle")):
        return "high_angle"
    if any(k in raw_txt for k in ("dutch", "tilted")):
        return "dutch_tilt"

    g_en = rec.get("geometry_entry") or {}
    g_ex = rec.get("geometry_exit") or {}
    ang_en = float(g_en.get("dominant_line_angle_deg", 0.0))
    ang_ex = float(g_ex.get("dominant_line_angle_deg", 0.0))
    for ang, g in ((ang_en, g_en), (ang_ex, g_ex)):
        if g.get("dominant_shape") == "diagonal_line" and (14.0 <= ang <= 34.0 or 146.0 <= ang <= 166.0):
            return "dutch_tilt"

    top_v = float(lt_meta.get("_top_v", 120.0))
    bot_v = float(lt_meta.get("_bot_v", 120.0))
    mid_objs = rec.get("mid_objects") or []
    avg_cy = float(np.mean([float(o.get("cy", 0.5)) for o in mid_objs])) if mid_objs else 0.5
    shot_size = rec.get("shot_size", "MS")

    if lt_meta.get("setting_type") == "under_lift":
        return "underbody_up"
    if shot_size in ("ECU", "CU") and abs(top_v - bot_v) < 14.0 and (g_en.get("dominant_shape") in ("circle", "rect_frame") or float(g_en.get("symmetry_score", 0.0)) >= 0.65):
        return "top_down"
    if top_v - bot_v > 38.0 and avg_cy <= 0.52:
        return "low_angle"
    if bot_v - top_v > 24.0 and avg_cy >= 0.56:
        return "high_angle"
    return "eye_level"


def _infer_events_and_subjects(
    rec: dict[str, Any],
    frames: list[np.ndarray],
    lt: dict[str, Any],
) -> dict[str, Any]:
    """Dimension 4: primary_action, objects_*, has_human_face, has_working_hands, mood_vibe."""
    en_objs = rec.get("entry_objects") or []
    mid_objs = rec.get("mid_objects") or []
    ex_objs = rec.get("exit_objects") or []
    all_objs = en_objs + mid_objs + ex_objs
    obj_labels = {str(o.get("label", "")).lower() for o in all_objs if float(o.get("conf", 0.0)) >= 0.16}
    raw_txt = f"{rec.get('tag', '')} {rec.get('note', '')} {rec.get('source_file', '')}".lower()

    mp = rec.get("motion_physics") or {}
    mp_dom = mp.get("dominant", "static")
    curl_abs = abs(float(mp.get("curl_score", 0.0)))
    fg_e = float(rec.get("fg_energy", 0.0))
    mot_e = float(rec.get("motion_energy", 0.0))
    shot_size = rec.get("shot_size", "MS")
    en_m = rec.get("entry_motion", "static")
    ex_m = rec.get("exit_motion", "static")

    if any(k in raw_txt for k in ("pour", "funnel", "refill", "drain")) or ("bottle" in obj_labels and mp_dom == "vertical_flow_down") or ("oil bottle" in obj_labels and mp_dom == "vertical_flow_down"):
        primary_action = "pouring"
    elif any(k in raw_txt for k in ("spray", "foam", "mist", "wash")) or (fg_e >= 8.0 and mp_dom == "radial_expand"):
        primary_action = "spraying"
    elif mp_dom in ("rotational_cw", "rotational_ccw") or (any(k in raw_txt for k in ("spin", "rotate", "wheel")) and curl_abs >= 0.25):
        primary_action = "spinning"
    elif any(k in raw_txt for k in ("lift", "jack", "hoist", "raise")) or (mp_dom in ("vertical_flow_up", "vertical_flow_down") and "car" in obj_labels):
        primary_action = "lifting"
    elif any(k in raw_txt for k in ("open", "unbox", "hood", "door", "cap")):
        primary_action = "opening"
    elif any(k in raw_txt for k in ("driv", "road", "highway", "street", "enter")) and "car" in obj_labels:
        primary_action = "driving"
    elif any(k in raw_txt for k in ("wip", "clean", "polish", "towel", "cloth")):
        primary_action = "wiping"
    elif any(k in raw_txt for k in ("test", "gauge", "meter", "diag", "scan", "check", "autool")) or "screen" in obj_labels:
        primary_action = "testing"
    elif any(k in raw_txt for k in ("inspect", "detail", "underbody")) or (mot_e >= 2.0 and (en_m != "static" or ex_m != "static" or fg_e >= 5.0)):
        primary_action = "inspecting"
    else:
        primary_action = "static_showcase"

    has_face = _detect_human_face(frames, all_objs)
    has_hands = _detect_working_hands(frames, all_objs, fg_e)

    sym_en = float((rec.get("geometry_entry") or {}).get("symmetry_score", 0.0))
    lighting_style = lt.get("lighting_style", "soft_diffused")
    contrast_ratio = float(lt.get("contrast_ratio", 2.5))
    sharp = float(rec.get("sharpness_score", 100.0))

    if primary_action in ("pouring", "spraying", "wiping", "spinning") and shot_size in ("ECU", "CU", "MCU"):
        mood_vibe = "satisfying_asmr"
    elif primary_action == "testing" or "screen" in obj_labels or (lighting_style in ("high_key_bright", "soft_diffused") and sym_en >= 0.68 and lt.get("color_temperature") == "cool"):
        mood_vibe = "tech_precision"
    elif mot_e >= 7.5 or fg_e >= 12.0 or primary_action == "driving" or en_m == "handheld":
        mood_vibe = "dynamic_action"
    elif lighting_style in ("high_key_bright", "soft_diffused") and contrast_ratio >= 3.8 and sharp >= 150.0 and lt.get("environment") == "indoor":
        mood_vibe = "luxury_clean"
    elif lighting_style in ("low_key_moody", "hard_specular", "backlit_rim") or lt.get("setting_type") in ("under_lift", "engine_bay", "workshop_bay"):
        mood_vibe = "industrial_raw"
    else:
        mood_vibe = "luxury_clean" if float(rec.get("brightness_score", 120.0)) >= 130.0 else "industrial_raw"

    return {
        "primary_action": primary_action,
        "objects_entry": en_objs,
        "objects_mid": mid_objs,
        "objects_exit": ex_objs,
        "has_human_face": has_face,
        "has_working_hands": has_hands,
        "mood_vibe": mood_vibe,
    }


def _analyze_pose_and_silhouette(
    frame_bgr: np.ndarray | None,
    objs: list[dict[str, Any]],
    geo: dict[str, Any],
    cam_angle: str,
) -> dict[str, Any]:
    """Compute mask aspect ratio, orientation angle, view_pose_hint & 7 log-Hu silhouette moments (0 VRAM)."""
    w_frame = int(frame_bgr.shape[1]) if frame_bgr is not None else 1080
    h_frame = int(frame_bgr.shape[0]) if frame_bgr is not None else 1920
    # Prefer specific non-generic hero object if present
    valid = [o for o in (objs or []) if float(o.get("conf", 0.0)) >= 0.14 and float(o.get("area_ratio", 0.0)) >= 0.02]
    primary = valid[0] if valid else None

    if primary is not None:
        bw = max(0.02, float(primary.get("w", 0.4)))
        bh = max(0.02, float(primary.get("h", 0.4)))
        # Convert normalized dims back to pixel aspect (w_px / h_px) for true visual ratio!
        mask_ar = round((bw * w_frame) / max(1.0, bh * h_frame), 3)
        bbox = primary.get("bbox") or [0.2 * w_frame, 0.2 * h_frame, 0.8 * w_frame, 0.8 * h_frame]
    else:
        mask_ar = round(float((geo.get("primary_ellipse") or {}).get("aspect_ratio") or (w_frame / max(1.0, float(h_frame)))), 3)
        bbox = [0.18 * w_frame, 0.20 * h_frame, 0.82 * w_frame, 0.80 * h_frame]

    sym = float(geo.get("symmetry_score", 0.5))
    dom_ang = float((geo.get("primary_ellipse") or {}).get("angle_deg") or geo.get("dominant_line_angle_deg", 0.0))
    if cam_angle == "top_down":
        pose_hint = "top_down"
    elif cam_angle == "underbody_up":
        pose_hint = "underbody_up"
    elif cam_angle == "dutch_tilt":
        pose_hint = "angled_tilt"
    elif sym >= 0.60 and mask_ar <= 1.25:
        pose_hint = "front_rear"
    elif mask_ar >= 1.28:
        pose_hint = "side_profile"
    else:
        pose_hint = "three_quarter"

    hu_list = [0.0] * 7
    if frame_bgr is not None and frame_bgr.size > 0:
        fh, fw = frame_bgr.shape[:2]
        x1 = max(0, int(round(min(max(0.0, float(bbox[0])), fw - 4))))
        y1 = max(0, int(round(min(max(0.0, float(bbox[1])), fh - 4))))
        x2 = min(fw, max(x1 + 8, int(round(float(bbox[2])))))
        y2 = min(fh, max(y1 + 8, int(round(float(bbox[3])))))
        roi = cv2.cvtColor(frame_bgr[y1:y2, x1:x2], cv2.COLOR_BGR2GRAY)
        if roi.size >= 64:
            roi_sm = cv2.resize(roi, (96, 96), interpolation=cv2.INTER_AREA)
            ed = cv2.Canny(cv2.GaussianBlur(roi_sm, (5, 5), 1.0), 50, 140)
            dil = cv2.dilate(ed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
            m = cv2.moments(dil)
            hu = cv2.HuMoments(m).flatten()
            hu_list = [
                round(float(-np.sign(val) * math.log10(abs(val) + 1e-12)) if abs(val) > 1e-12 else 0.0, 4)
                for val in hu
            ]

    return {
        "mask_aspect_ratio": mask_ar,
        "orientation_angle_deg": round(dom_ang, 1),
        "view_pose_hint": pose_hint,
        "silhouette_hu_moments": hu_list,
    }


def _populate_9d_post_yolo(rec: dict[str, Any], frames: list[np.ndarray]) -> None:
    """Assemble Dimensions 2, 3, 4 on `rec` after object detection (or cached v4.5 objects)."""
    en_objs = rec.get("entry_objects") or []
    mid_objs = rec.get("mid_objects") or []
    ex_objs = rec.get("exit_objects") or []
    all_objs = en_objs + mid_objs + ex_objs

    rec["shot_size"] = _refine_shot_size(rec.get("tag", ""), rec.get("note", ""), rec.get("edge_density", 0.1), all_objs)

    lt_full = _infer_lighting_and_time(rec)
    cam_angle = _infer_camera_angle(rec, lt_full)
    # Strip internal scratch fields from lighting_and_time
    lt_clean = {k: v for k, v in lt_full.items() if not k.startswith("_")}
    rec["lighting_and_time"] = lt_clean

    start_frm = frames[0] if frames else None
    end_frm = frames[-1] if frames else None
    rec["cinematography"] = {
        "shot_size": rec["shot_size"],
        "camera_angle": cam_angle,
        "entry_motion": rec.get("entry_motion", "static"),
        "mid_motion": rec.get("mid_motion", rec.get("entry_motion", "static")),
        "exit_motion": rec.get("exit_motion", "static"),
        "eye_trace_entry_xy": _compute_eye_trace_xy(start_frm, en_objs),
        "eye_trace_exit_xy": _compute_eye_trace_xy(end_frm, ex_objs),
    }

    rec["events_and_subjects"] = _infer_events_and_subjects(rec, frames, lt_clean)
    pose_en = _analyze_pose_and_silhouette(start_frm, en_objs, rec.get("geometry_entry") or {}, cam_angle)
    pose_ex = _analyze_pose_and_silhouette(end_frm, ex_objs, rec.get("geometry_exit") or {}, cam_angle)
    rec["pose_and_silhouette"] = {"entry": pose_en, "exit": pose_ex}
    rec["cinematography"]["view_pose_hint"] = pose_ex["view_pose_hint"]
    rec["events_and_subjects"]["mask_aspect_ratio"] = pose_ex["mask_aspect_ratio"]
    rec["events_and_subjects"]["orientation_angle_deg"] = pose_ex["orientation_angle_deg"]


def _score_interest_continuous(rec: dict[str, Any]) -> float:
    """Continuous quality & engagement score combining sharpness, contrast, motion, brightness, objects & geometry."""
    sharp = float(rec.get("sharpness_score", 0.0))
    sharp_s = min(1.0, math.pow(max(0.0, sharp) / 550.0, 0.75))

    lt = rec.get("lighting_and_time") or {}
    contrast = float(lt.get("contrast_ratio", 2.5))
    contrast_s = float(np.clip((contrast - 1.2) / 10.0, 0.0, 1.0))

    if rec.get("media_type") == "video":
        mot_s = min(1.0, float(rec.get("motion_energy", 0.0)) / 11.5)
    else:
        edge_d = float(rec.get("edge_density", 0.1))
        mot_s = float(np.clip(0.32 + 0.30 * min(1.0, edge_d / 0.22), 0.0, 0.65))

    bright = float(rec.get("brightness_score", 120.0))
    if 60.0 <= bright <= 200.0:
        bright_s = 1.0 - 0.16 * abs(bright - 130.0) / 70.0
    else:
        dist = min(abs(bright - 60.0), abs(bright - 200.0))
        bright_s = max(0.15, 0.84 - dist / 95.0)

    objs = (rec.get("entry_objects") or []) + (rec.get("mid_objects") or []) + (rec.get("exit_objects") or [])
    max_conf = max((float(o.get("conf", 0.0)) for o in objs), default=0.0)
    uniq_lbls = len({str(o.get("label", "")).lower() for o in objs if float(o.get("conf", 0.0)) >= 0.16})
    obj_s = 0.70 * max_conf + 0.30 * min(1.0, uniq_lbls / 4.0)

    g_en = rec.get("geometry_entry") or {}
    g_ex = rec.get("geometry_exit") or {}
    sym_max = max(float(g_en.get("symmetry_score", 0.0)), float(g_ex.get("symmetry_score", 0.0)))
    circ_max = max(
        [float(c.get("strength", 0.0)) for c in (g_en.get("circles") or []) + (g_ex.get("circles") or [])],
        default=0.0,
    )
    geom_s = 0.55 * sym_max + 0.45 * circ_max

    score = 0.24 * sharp_s + 0.14 * contrast_s + 0.18 * mot_s + 0.14 * bright_s + 0.20 * obj_s + 0.10 * geom_s
    return round(float(np.clip(score, 0.0, 1.0)), 4)


def _calibrate_interest_percentiles(assets_list: list[dict[str, Any]]) -> None:
    """Assign HERO_HOOK (top 17.5%), BORING (bottom 17.5%), STANDARD/B_ROLL (middle) by exact rank."""
    n = len(assets_list)
    if n == 0:
        return

    ranked: list[tuple[float, int]] = []
    for idx, rec in enumerate(assets_list):
        sc = _score_interest_continuous(rec)
        rec["interest_score"] = sc
        digest = hashlib.md5(str(rec.get("id", idx)).encode("utf-8")).digest()
        tie_break = (int.from_bytes(digest[:4], "big") / 4294967295.0) * 1e-4
        ranked.append((sc + tie_break, idx))

    ranked.sort(key=lambda item: -item[0])

    if n >= 5:
        k_hero = max(1, int(round(n * 0.175)))
        k_boring = max(1, int(round(n * 0.175)))
        if k_hero + k_boring >= n:
            k_hero = max(0, (n - 1) // 2)
            k_boring = k_hero
    else:
        k_hero = 0
        k_boring = 0

    for rank_pos, (_, asset_idx) in enumerate(ranked):
        rec = assets_list[asset_idx]
        if rank_pos < k_hero:
            rec["interest_tier"] = "HERO_HOOK"
            rec["usage_role"] = "HERO_HOOK"
        elif rank_pos >= n - k_boring:
            rec["interest_tier"] = "BORING"
            rec["usage_role"] = "BORING"
        else:
            rec["interest_tier"] = "STANDARD"
            rec["usage_role"] = "B_ROLL"


def _build_scene_semantics(rec: dict[str, Any]) -> tuple[list[str], str, str]:
    """Generate project-agnostic semantic `scene_tags`, `action_summary`, and initial `usage_role`."""
    raw_txt = f"{rec.get('tag', '')} {rec.get('note', '')} {rec.get('source_file', '')}".lower()
    objs = (rec.get("entry_objects") or []) + (rec.get("mid_objects") or []) + (rec.get("exit_objects") or [])
    obj_labels = sorted({o["label"] for o in objs if o.get("conf", 0) >= 0.20})

    tags: list[str] = list(obj_labels)
    kw_map = {
        "mannol": "mannol", "castrol": "castrol", "mobil": "mobil", "shell": "shell",
        "total": "total_tools", "autool": "autool_tester", "bright": "hydraulic_lift",
        "sportage": "kia_sportage", "ciaz": "suzuki_ciaz", "hatchback": "hatchback",
        "wheel": "wheel", "tire": "tire_service", "suspension": "suspension",
        "underbody": "underbody", "pour": "oil_pour", "drain": "oil_drain",
        "extractor": "oil_extractor", "spray": "engine_wash", "filter": "filter",
        "coolant": "coolant", "brake": "brake_fluid", "sign": "storefront_sign",
        "gauge": "digital_gauge", "shelf": "inventory_shelves", "shelves": "inventory_shelves",
    }
    for k, tag_name in kw_map.items():
        if k in raw_txt and tag_name not in tags:
            tags.append(tag_name)

    ss = rec.get("shot_size", "MS")
    en_m = rec.get("entry_motion", "static")
    ex_m = rec.get("exit_motion", "static")
    lt = rec.get("lighting_and_time") or {}
    ev = rec.get("events_and_subjects") or {}
    for tok in (
        ss,
        en_m if en_m != "static" else "static_hold",
        ex_m if ex_m != en_m else None,
        ev.get("primary_action"),
        lt.get("setting_type"),
    ):
        if tok and tok not in tags:
            tags.append(tok)

    tier = rec.get("interest_tier", "STANDARD")
    usage_role = "HERO_HOOK" if tier == "HERO_HOOK" else ("BORING" if tier == "BORING" else "B_ROLL")

    note_clean = str(rec.get("note") or rec.get("tag") or rec.get("source_file") or "").strip()
    obj_str = ", ".join(obj_labels[:3]) if obj_labels else "scene"
    mot_str = f"{en_m}->{ex_m}" if en_m != ex_m else en_m
    action_summary = f"{ss} {mot_str} ({obj_str}) — {note_clean}"
    return tags[:14], action_summary, usage_role


def _object_canon_group(label: str) -> str:
    l = label.lower().strip()
    if l in ("tire", "car wheel", "wheel"):
        return "car_wheel"
    if l in ("oil bottle", "bottle"):
        return "bottle"
    if l in ("engine", "engine bay"):
        return "engine"
    return l


def discover_auto_match_cut_pairs(assets: list[dict[str, Any]], max_pairs: int = 120) -> tuple[list[dict[str, Any]], dict[str, int]]:
    """Find diverse best (Clip A -> Clip B) pairs sharing an object OR aligned camera vector."""
    obj_pairs: list[dict[str, Any]] = []
    cam_pairs: list[dict[str, Any]] = []
    n = len(assets)
    for i in range(n):
        a = assets[i]
        for j in range(n):
            if i == j:
                continue
            b = assets[j]
            if a.get("media_type") == "photo" and b.get("media_type") == "photo":
                continue
            diff_source_bonus = 0.22 if (a.get("source_file") and a.get("source_file") != b.get("source_file")) else 0.0
            vid_vid_bonus = 0.12 if (a.get("media_type") == "video" and b.get("media_type") == "video") else 0.0

            # 1. Shared semantic object match (exit_objects(A) <-> entry_objects(B))
            ex_objs = [o for o in (a.get("exit_objects") or []) if o.get("conf", 0) >= 0.20 and 0.025 <= o.get("area_ratio", 0) <= 0.85]
            en_objs = [o for o in (b.get("entry_objects") or []) if o.get("conf", 0) >= 0.20 and 0.025 <= o.get("area_ratio", 0) <= 0.85]
            best_obj_match = None
            best_obj_score = 0.0
            for oa in ex_objs:
                for ob in en_objs:
                    ga, gb = _object_canon_group(oa["label"]), _object_canon_group(ob["label"])
                    if ga != gb:
                        continue
                    dist = math.hypot(oa["cx"] - ob["cx"], oa["cy"] - ob["cy"])
                    sc_ratio = max(oa["w"], ob["w"], 0.01) / max(0.01, min(oa["w"], ob["w"]))
                    pos_score = max(0.0, 1.0 - dist * 1.35)
                    sz_score = max(0.0, 1.0 - max(0.0, sc_ratio - 1.0) * 0.4)
                    conf_score = 0.5 * (oa["conf"] + ob["conf"])
                    # Specific hero parts rank higher than generic whole-frame car boxes
                    spec_bonus = 0.14 if ga in ("car_wheel", "bottle", "engine", "digital gauge", "storefront sign") else 0.0
                    s = conf_score * 0.40 + pos_score * 0.25 + sz_score * 0.20 + diff_source_bonus + vid_vid_bonus + spec_bonus
                    if s > best_obj_score:
                        best_obj_score = s
                        best_obj_match = {
                            "label": oa["label"] if oa["label"] == ob["label"] else ga.replace("_", " "),
                            "group": ga,
                            "a_box": oa,
                            "b_box": ob,
                            "center_dist": round(dist, 3),
                            "scale_ratio": round(sc_ratio, 2),
                        }

            if best_obj_match and best_obj_score >= 0.45:
                obj_pairs.append({
                    "clip_a": a["id"],
                    "clip_b": b["id"],
                    "clip_a_path": a["path"],
                    "clip_b_path": b["path"],
                    "media_pair": f"{a.get('media_type', 'video')}_to_{b.get('media_type', 'video')}",
                    "match_type": "OBJECT_ANCHORED",
                    "target_object": best_obj_match["label"],
                    "suggested_canonical_fx": "fx.transition.object_anchored_match_cut",
                    "suggested_transition": "ObjectAnchoredMatchCut",
                    "pair_score": round(min(1.0, best_obj_score), 3),
                    "details": best_obj_match,
                })

            # 2. Camera Vector Momentum match (both non-static matching direction)
            em_a = a.get("exit_motion", "static")
            em_b = b.get("entry_motion", "static")
            if em_a not in ("static", "handheld") and em_a == em_b:
                tr_map = {
                    "zoom_in": "CrossZoom",
                    "zoom_out": "SimpleZoomOut",
                    "pan_right": "DirectionalWarp",
                    "pan_left": "Directional",
                    "tilt_up": "LensPush",
                    "tilt_down": "WhipSpin",
                }
                cam_score = 0.58 + diff_source_bonus + vid_vid_bonus
                cam_pairs.append({
                    "clip_a": a["id"],
                    "clip_b": b["id"],
                    "clip_a_path": a["path"],
                    "clip_b_path": b["path"],
                    "media_pair": f"{a.get('media_type', 'video')}_to_{b.get('media_type', 'video')}",
                    "match_type": "CAMERA_MOMENTUM",
                    "target_object": None,
                    "suggested_canonical_fx": "fx.transition.zoom_through" if "zoom" in em_a else "fx.transition.whip_pan_blur",
                    "suggested_transition": tr_map.get(em_a, "CrossWarp"),
                    "pair_score": round(min(1.0, cam_score), 3),
                    "details": {"exit_motion": em_a, "entry_motion": em_b},
                })

    obj_pairs.sort(key=lambda x: -x["pair_score"])
    cam_pairs.sort(key=lambda x: -x["pair_score"])

    # Enforce per-category & per-clip diversity so hero wheels/bottles aren't crowded out
    diverse_obj: list[dict[str, Any]] = []
    grp_cnt: dict[str, int] = {}
    clip_a_cnt: dict[str, int] = {}
    for p in obj_pairs:
        g = (p.get("details") or {}).get("group", p["target_object"])
        if grp_cnt.get(g, 0) >= 14 or clip_a_cnt.get(p["clip_a"], 0) >= 3:
            continue
        diverse_obj.append(p)
        grp_cnt[g] = grp_cnt.get(g, 0) + 1
        clip_a_cnt[p["clip_a"]] = clip_a_cnt.get(p["clip_a"], 0) + 1
        if len(diverse_obj) >= int(max_pairs * 0.72):
            break

    diverse_cam: list[dict[str, Any]] = []
    cam_a_cnt: dict[str, int] = {}
    for p in cam_pairs:
        if cam_a_cnt.get(p["clip_a"], 0) >= 2:
            continue
        diverse_cam.append(p)
        cam_a_cnt[p["clip_a"]] = cam_a_cnt.get(p["clip_a"], 0) + 1
        if len(diverse_obj) + len(diverse_cam) >= max_pairs:
            break

    stats = {
        "total_object_match_raw": len(obj_pairs),
        "total_camera_momentum_raw": len(cam_pairs),
        "exported_object_pairs": len(diverse_obj),
        "exported_camera_pairs": len(diverse_cam),
    }
    return diverse_obj + diverse_cam, stats


def _collect_media_items(
    index_path: Path,
    profile: dict[str, Any],
    include_photos: bool,
    split_long_sec: float = 7.5,
) -> tuple[list[dict[str, Any]], int]:
    """Collect assets from `MEDIA_INDEX.json` (`items`) OR `clean_segments_index.json`, slicing long videos cleanly."""
    idx = json.loads(index_path.read_text(encoding="utf-8-sig"))
    items: list[dict[str, Any]] = []
    unique_sources: set[str] = set()
    resolved_idx = index_path.resolve()
    candidate_roots = [Path.cwd()] + list(resolved_idx.parents)

    # Format A: Full catalog MEDIA_INDEX.json ("items": [...])
    used_ids: set[str] = set()

    def _uniq_id(base_id: str) -> str:
        cand = base_id
        k = 2
        while cand in used_ids:
            cand = f"{base_id}_d{k}"
            k += 1
        used_ids.add(cand)
        return cand

    if isinstance(idx.get("items"), list) and idx["items"]:
        for it in idx["items"]:
            rel_p = it.get("rel_path") or ""
            p = Path(it.get("abs_path") or rel_p)
            if not p.is_absolute() or not p.exists():
                for root in candidate_roots:
                    cand = root / rel_p
                    if cand.exists():
                        p = cand
                        break
            if not p.exists():
                continue
            kind = str(it.get("type", "video")).lower()
            src_name = it.get("file") or p.name
            unique_sources.add(rel_p or str(p))
            cats = " ".join(it.get("categories") or [])
            desc = it.get("description") or ""
            if kind == "photo":
                if not include_photos:
                    continue
                items.append({
                    "id": _uniq_id(f"photo_{p.stem}"),
                    "path": str(p).replace("\\", "/"),
                    "source_file": src_name,
                    "grade": "photo",
                    "tag": cats,
                    "note": desc,
                    "kind": "photo",
                    "ss_sec": 0.0,
                    "end_sec": None,
                })
            else:
                dur = float(it.get("dur") or 0.0)
                if split_long_sec > 0 and dur > split_long_sec:
                    # Slice long raw videos into clean ~4.5s rhythmic segments (max 4 slices)
                    n_segs = min(4, max(2, int(round(dur / 4.8))))
                    seg_len = dur / float(n_segs)
                    for si in range(n_segs):
                        s0 = round(si * seg_len, 2)
                        s1 = round(min(dur, (si + 1) * seg_len), 2)
                        items.append({
                            "id": _uniq_id(f"vid_{p.stem}_seg{si + 1}"),
                            "path": str(p).replace("\\", "/"),
                            "source_file": src_name,
                            "grade": "raw",
                            "tag": cats,
                            "note": f"{desc} [seg {si + 1}/{n_segs}]",
                            "kind": "video",
                            "ss_sec": s0,
                            "end_sec": s1,
                        })
                else:
                    items.append({
                        "id": _uniq_id(f"vid_{p.stem}"),
                        "path": str(p).replace("\\", "/"),
                        "source_file": src_name,
                        "grade": "raw",
                        "tag": cats,
                        "note": desc,
                        "kind": "video",
                        "ss_sec": 0.0,
                        "end_sec": None,
                    })
        return items, len(unique_sources)

    # Format B: clean_segments_index.json ("tier1_hd_clean_slices" + "tier3_curated_photos")
    video_list = idx.get("tier1_hd_clean_slices") or idx.get("videos") or idx.get("clips") or []
    for item in video_list:
        p = Path(item.get("cached_path") or item.get("path") or "")
        if not p.exists():
            continue
        src_name = item.get("file") or p.name
        unique_sources.add(src_name)
        items.append({
            "id": item.get("id") or p.stem,
            "path": str(p).replace("\\", "/"),
            "source_file": src_name,
            "grade": item.get("grade", "default"),
            "tag": item.get("tag", ""),
            "note": item.get("note", ""),
            "kind": "video",
            "ss_sec": 0.0,
            "end_sec": None,
        })
    if include_photos:
        photos_raw = idx.get("tier3_curated_photos") or idx.get("photos") or {}
        if isinstance(photos_raw, dict):
            for tag, plist in photos_raw.items():
                for p_str in (plist if isinstance(plist, list) else []):
                    p = Path(p_str)
                    if p.exists():
                        unique_sources.add(p.name)
                        items.append({
                            "id": f"photo_{p.stem}",
                            "path": str(p).replace("\\", "/"),
                            "source_file": p.name,
                            "grade": "photo",
                            "tag": tag,
                            "note": f"Curated photo ({tag})",
                            "kind": "photo",
                            "ss_sec": 0.0,
                            "end_sec": None,
                        })
        elif isinstance(photos_raw, list):
            for p_str in photos_raw:
                p = Path(p_str)
                if p.exists():
                    unique_sources.add(p.name)
                    items.append({
                        "id": f"photo_{p.stem}",
                        "path": str(p).replace("\\", "/"),
                        "source_file": p.name,
                        "grade": "photo",
                        "tag": "photo",
                        "note": p.name,
                        "kind": "photo",
                        "ss_sec": 0.0,
                        "end_sec": None,
                    })
    return items, len(unique_sources)


def _extract_dinov2_embeddings(
    pending_dino: dict[str, tuple[np.ndarray, np.ndarray]],
    batch_size: int = 16,
) -> tuple[dict[str, tuple[np.ndarray, np.ndarray]], float]:
    """Phase 3: Sequential DINOv2-small 384-d L2-normalized CLS embeddings with clean VRAM release."""
    if not pending_dino:
        return {}, 0.0

    import torch
    from PIL import Image
    from transformers import AutoImageProcessor, AutoModel

    vram_peak = 0.0
    device = "cuda" if torch.cuda.is_available() else "cpu"
    processor = None
    model = None
    out_map: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    try:
        try:
            processor = AutoImageProcessor.from_pretrained(DINOV2_MODEL_ID, local_files_only=True)
            model = AutoModel.from_pretrained(DINOV2_MODEL_ID, local_files_only=True)
        except Exception:
            processor = AutoImageProcessor.from_pretrained(DINOV2_MODEL_ID)
            model = AutoModel.from_pretrained(DINOV2_MODEL_ID)

        model = model.to(device).eval()

        jobs: list[tuple[str, int, Any]] = []
        same_frame_ids: set[str] = set()
        zero_vec = np.zeros((DINOV2_EMBED_DIM,), dtype=np.float16)
        for aid, (s_bgr, e_bgr) in pending_dino.items():
            if s_bgr is None or getattr(s_bgr, "size", 0) == 0:
                if e_bgr is not None and getattr(e_bgr, "size", 0) > 0:
                    s_bgr = e_bgr
                else:
                    out_map[aid] = (zero_vec.copy(), zero_vec.copy())
                    continue
            s_pil = Image.fromarray(cv2.cvtColor(s_bgr, cv2.COLOR_BGR2RGB))
            jobs.append((aid, 0, s_pil))
            if e_bgr is not None and getattr(e_bgr, "size", 0) > 0 and e_bgr is not s_bgr:
                e_pil = Image.fromarray(cv2.cvtColor(e_bgr, cv2.COLOR_BGR2RGB))
                jobs.append((aid, 1, e_pil))
            else:
                same_frame_ids.add(aid)

        slot_vecs: dict[tuple[str, int], np.ndarray] = {}
        for i in range(0, len(jobs), batch_size):
            batch = jobs[i: i + batch_size]
            inputs = processor(images=[x[2] for x in batch], return_tensors="pt")
            inputs = {k: v.to(device) for k, v in inputs.items()}
            with torch.no_grad():
                outputs = model(**inputs)
                cls_feats = outputs.last_hidden_state[:, 0, :]
                cls_feats = torch.nn.functional.normalize(cls_feats, p=2, dim=-1)
                vecs = cls_feats.detach().cpu().numpy().astype(np.float16)
            for j, (aid, slot, _) in enumerate(batch):
                slot_vecs[(aid, slot)] = vecs[j]
            v_now = visual_fx.probe_gpu_vram_mb().get("used_mb", 0.0)
            if v_now > vram_peak:
                vram_peak = v_now
            del inputs, outputs, cls_feats

        for aid in pending_dino:
            if aid in out_map:
                continue
            v_en = slot_vecs[(aid, 0)]
            v_ex = v_en.copy() if aid in same_frame_ids else slot_vecs[(aid, 1)]
            out_map[aid] = (v_en, v_ex)
    finally:
        if model is not None:
            visual_fx.release_vision_resources(model)
            del model
        if processor is not None:
            del processor
        gc.collect()

    return out_map, vram_peak


def _has_complete_9d_dna(rec: dict[str, Any] | None) -> bool:
    if not rec:
        return False
    required_blocks = (
        "geometry_entry",
        "geometry_exit",
        "motion_physics",
        "lighting_and_time",
        "cinematography",
        "events_and_subjects",
        "scene_tags",
        "entry_objects",
        "mid_objects",
        "exit_objects",
    )
    return (
        all(k in rec for k in required_blocks)
        and "mid_motion" in (rec.get("cinematography") or {})
        and "primary_ellipse" in (rec.get("geometry_entry") or {})
        and "pose_and_silhouette" in rec
    )


def _load_existing_embeddings(emb_path: Path) -> dict[str, tuple[np.ndarray, np.ndarray]]:
    out: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    if not emb_path.exists():
        return out
    try:
        with np.load(str(emb_path), allow_pickle=False) as npz:
            ids = npz["ids"]
            entry_emb = npz["entry_emb"]
            exit_emb = npz["exit_emb"]
            if entry_emb.ndim == 2 and exit_emb.ndim == 2 and entry_emb.shape[1] == DINOV2_EMBED_DIM:
                for i, aid in enumerate(ids):
                    out[str(aid)] = (
                        np.asarray(entry_emb[i], dtype=np.float16),
                        np.asarray(exit_emb[i], dtype=np.float16),
                    )
    except Exception:
        return {}
    return out


def _read_bgr_unicode(path: Path) -> np.ndarray | None:
    if not path.exists():
        return None
    raw = np.fromfile(str(path), dtype=np.uint8)
    return cv2.imdecode(raw, cv2.IMREAD_COLOR)


def _write_bgr_unicode(path: Path, frm: np.ndarray | None) -> bool:
    if frm is None or getattr(frm, "size", 0) == 0:
        return False
    ok, buf = cv2.imencode(".jpg", frm, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    if not ok:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    buf.tofile(str(path))
    return True


def _run_stage_worker(worker: str, manifest_path: Path) -> int:
    """Ephemeral subprocess worker so OS reclaims 100% PyTorch/YOLOE/DINOv2 RAM on exit."""
    resource_governor.govern_runtime()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    if worker == "yoloe":
        prompts = list(manifest["prompts"])
        conf_thresh = float(manifest.get("conf_thresh", 0.16))
        jobs = dict(manifest.get("jobs") or {})
        out_json = Path(manifest["out_json"])
        model, model_used = visual_fx.load_yoloe_model(prompts)
        vram_peak = 0.0
        detections: dict[str, dict[str, Any]] = {}
        try:
            for aid, info in jobs.items():
                fpaths = [Path(p) for p in (info.get("frames") or [])]
                frames = [_read_bgr_unicode(p) for p in fpaths]
                frames = [f for f in frames if f is not None]
                if info.get("media_type") == "video" and len(frames) >= 3:
                    en_dets = visual_fx.detect_named_objects_frame(frames[0], prompts, conf=conf_thresh, model=model, return_masks=False)
                    mid_dets = visual_fx.detect_named_objects_frame(frames[1], prompts, conf=conf_thresh, model=model, return_masks=False)
                    ex_dets = visual_fx.detect_named_objects_frame(frames[2], prompts, conf=conf_thresh, model=model, return_masks=False)
                elif frames:
                    dets = visual_fx.detect_named_objects_frame(frames[0], prompts, conf=conf_thresh, model=model, return_masks=False)
                    en_dets = mid_dets = ex_dets = dets
                else:
                    en_dets = mid_dets = ex_dets = []
                detections[aid] = {"entry_objects": en_dets, "mid_objects": mid_dets, "exit_objects": ex_dets}
                v_now = visual_fx.probe_gpu_vram_mb().get("used_mb", 0.0)
                if v_now > vram_peak:
                    vram_peak = v_now
        finally:
            visual_fx.release_vision_resources(model)
            del model
            resource_governor.gpu_cooldown(0.8)
        out_json.write_text(
            json.dumps({"yoloe_model": model_used, "vram_peak_mb": vram_peak, "detections": detections}, ensure_ascii=False),
            encoding="utf-8",
        )
        return 0

    if worker == "dinov2":
        jobs = dict(manifest.get("jobs") or {})
        out_npz = Path(manifest["out_npz"])
        out_meta = Path(manifest["out_meta"])
        pending_dino: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        for aid, pair in jobs.items():
            s_frm = _read_bgr_unicode(Path(pair[0])) if pair[0] else None
            e_frm = _read_bgr_unicode(Path(pair[1])) if len(pair) > 1 and pair[1] else s_frm
            if s_frm is not None:
                pending_dino[aid] = (s_frm, e_frm if e_frm is not None else s_frm)
        embs, vram_peak = _extract_dinov2_embeddings(pending_dino, batch_size=16)
        pending_dino.clear()
        resource_governor.gpu_cooldown(0.8)
        ids_list = sorted(embs.keys())
        if ids_list:
            en_arr = np.vstack([embs[k][0] for k in ids_list]).astype(np.float16)
            ex_arr = np.vstack([embs[k][1] for k in ids_list]).astype(np.float16)
        else:
            en_arr = np.zeros((0, DINOV2_EMBED_DIM), dtype=np.float16)
            ex_arr = np.zeros((0, DINOV2_EMBED_DIM), dtype=np.float16)
        np.savez(str(out_npz), ids=np.array(ids_list), entry_emb=en_arr, exit_emb=ex_arr)
        out_meta.write_text(json.dumps({"vram_peak_mb": vram_peak, "count": len(ids_list)}), encoding="utf-8")
        return 0

    raise ValueError(f"Unknown stage worker: {worker}")


def build_asset_intelligence(
    media_index_path: Path,
    output_path: Path,
    profile_path: Path | None = None,
    prompts_override: list[str] | None = None,
    limit: int | None = None,
    include_photos: bool = True,
    resume: bool = True,
    conf_thresh: float = 0.16,
    embeddings_out: Path | None = None,
    isolate_stages: bool = True,
) -> dict[str, Any]:
    t0 = time.time()
    gov_start = resource_governor.govern_runtime(cleanup_dir=output_path.parent)
    ram_before = resource_governor.probe_system_memory()
    emb_out_path = embeddings_out or output_path.with_name("asset_embeddings.npz")
    profile = json.loads(profile_path.read_text(encoding="utf-8-sig")) if (profile_path and profile_path.exists()) else {}
    prompts = prompts_override or profile.get("object_prompts") or DEFAULT_PROMPTS

    all_items, unique_source_count = _collect_media_items(media_index_path, profile, include_photos=include_photos)
    if limit and limit > 0:
        all_items = all_items[:limit]

    prev_map: dict[str, dict[str, Any]] = {}
    old_emb_map: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    if resume and output_path.exists():
        try:
            old = json.loads(output_path.read_text(encoding="utf-8-sig"))
            for a in old.get("assets", []):
                if "id" in a:
                    prev_map[a["id"]] = a
        except Exception:
            prev_map = {}
        old_emb_map = _load_existing_embeddings(emb_out_path)

    vram_start = visual_fx.probe_gpu_vram_mb()

    prompts_digest = hashlib.md5("|".join(prompts).encode("utf-8")).hexdigest()[:12]
    stage_dir = output_path.parent / f"_tmp_ai_stage_{int(time.time())}"
    results_by_id: dict[str, dict[str, Any]] = {}
    pending_yolo_paths: dict[str, list[str]] = {}
    pending_dino_paths: dict[str, tuple[str, str]] = {}
    cached_emb_by_id: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    vram_peak_ml = 0.0
    yoloe_model_used = "cached"
    ram_after_yolo = ram_before
    ram_after_dino = ram_before

    try:
        # Phase 1: Pure OpenCV 540p proxy telemetry; stage only lightweight JPG probes to disk
        for idx_i, item in enumerate(all_items, 1):
            p = Path(item["path"])
            mtime = int(p.stat().st_mtime)
            aid = item["id"]
            old = prev_map.get(aid)
            meta_matches = bool(resume and old and old.get("mtime") == mtime and old.get("prompts_hash") == prompts_digest)
            has_objects = meta_matches and ("entry_objects" in old and "mid_objects" in old and "exit_objects" in old)
            has_9d = meta_matches and _has_complete_9d_dna(old)
            has_emb = aid in old_emb_map

            if has_9d and has_emb:
                results_by_id[aid] = dict(old)
                cached_emb_by_id[aid] = old_emb_map[aid]
                continue

            if item["kind"] == "video":
                cv_meta, frames = _probe_video_cv_stage(p, ss_sec=float(item.get("ss_sec", 0.0)), end_sec=item.get("end_sec"))
            else:
                cv_meta, frames = _probe_photo_cv_stage(p)
            if idx_i % 25 == 0 or idx_i == len(all_items):
                print(f"[Phase 1 OpenCV 540p] {idx_i}/{len(all_items)}", file=sys.stderr, flush=True)

            s_path = stage_dir / f"{aid}_s.jpg"
            m_path = stage_dir / f"{aid}_m.jpg"
            e_path = stage_dir / f"{aid}_e.jpg"

            if has_9d and not has_emb:
                results_by_id[aid] = dict(old)
                _write_bgr_unicode(s_path, frames[0])
                _write_bgr_unicode(e_path, frames[-1] if frames[-1] is not None else frames[0])
                pending_dino_paths[aid] = (str(s_path), str(e_path))
                del frames
                continue

            rec = {
                "id": aid,
                "path": item["path"],
                "source_file": item["source_file"],
                "grade": item["grade"],
                "tag": item["tag"],
                "note": item["note"],
                "mtime": mtime,
                "prompts_hash": prompts_digest,
                **cv_meta,
            }
            if has_objects:
                rec["entry_objects"] = old["entry_objects"]
                rec["mid_objects"] = old["mid_objects"]
                rec["exit_objects"] = old["exit_objects"]
                _populate_9d_post_yolo(rec, frames)
                s_tags, a_sum, u_role = _build_scene_semantics(rec)
                rec["scene_tags"] = s_tags
                rec["action_summary"] = a_sum
                rec["usage_role"] = u_role
                results_by_id[aid] = rec
            else:
                results_by_id[aid] = rec
                saved_paths: list[str] = []
                for frm_item, fp in ((frames[0], s_path), (frames[1] if len(frames) > 1 else frames[0], m_path), (frames[-1], e_path)):
                    if _write_bgr_unicode(fp, frm_item):
                        saved_paths.append(str(fp))
                pending_yolo_paths[aid] = saved_paths

            if has_emb and meta_matches:
                cached_emb_by_id[aid] = old_emb_map[aid]
            else:
                if not s_path.exists():
                    _write_bgr_unicode(s_path, frames[0])
                if not e_path.exists():
                    _write_bgr_unicode(e_path, frames[-1] if frames[-1] is not None else frames[0])
                pending_dino_paths[aid] = (str(s_path), str(e_path))
            del frames

        # Phase 2: Sequential YOLOE Open-Vocabulary pass (ephemeral isolated subprocess by default)
        if pending_yolo_paths:
            if isolate_stages:
                stage_dir.mkdir(parents=True, exist_ok=True)
                y_man_p = stage_dir / "yolo_manifest.json"
                y_out_p = stage_dir / "yolo_out.json"
                y_jobs = {
                    aid: {"media_type": results_by_id[aid]["media_type"], "frames": fpaths}
                    for aid, fpaths in pending_yolo_paths.items()
                }
                y_man_p.write_text(
                    json.dumps({"prompts": prompts, "conf_thresh": conf_thresh, "jobs": y_jobs, "out_json": str(y_out_p)}, ensure_ascii=False),
                    encoding="utf-8",
                )
                resource_governor.run_isolated_stage(
                    Path(__file__),
                    ["--stage-worker", "yoloe", "--stage-manifest", str(y_man_p)],
                    stage_name="yoloe_stage",
                    cooldown_s=1.2,
                )
                y_res = json.loads(y_out_p.read_text(encoding="utf-8-sig"))
                yoloe_model_used = str(y_res.get("yoloe_model", "yoloe"))
                vram_peak_ml = max(vram_peak_ml, float(y_res.get("vram_peak_mb", 0.0)))
                dets_map = y_res.get("detections") or {}
                for aid, fpaths in pending_yolo_paths.items():
                    rec = results_by_id[aid]
                    d_item = dets_map.get(aid) or {}
                    rec["entry_objects"] = d_item.get("entry_objects") or []
                    rec["mid_objects"] = d_item.get("mid_objects") or []
                    rec["exit_objects"] = d_item.get("exit_objects") or []
                    frms = [f for f in (_read_bgr_unicode(Path(fp)) for fp in fpaths) if f is not None]
                    _populate_9d_post_yolo(rec, frms)
                    s_tags, a_sum, u_role = _build_scene_semantics(rec)
                    rec["scene_tags"] = s_tags
                    rec["action_summary"] = a_sum
                    rec["usage_role"] = u_role
                    del frms
            else:
                model, yoloe_model_used = visual_fx.load_yoloe_model(prompts)
                try:
                    for aid, fpaths in pending_yolo_paths.items():
                        rec = results_by_id[aid]
                        frms = [f for f in (_read_bgr_unicode(Path(fp)) for fp in fpaths) if f is not None]
                        if rec["media_type"] == "video" and len(frms) >= 3:
                            en_dets = visual_fx.detect_named_objects_frame(frms[0], prompts, conf=conf_thresh, model=model, return_masks=False)
                            mid_dets = visual_fx.detect_named_objects_frame(frms[1], prompts, conf=conf_thresh, model=model, return_masks=False)
                            ex_dets = visual_fx.detect_named_objects_frame(frms[2], prompts, conf=conf_thresh, model=model, return_masks=False)
                        elif frms:
                            dets = visual_fx.detect_named_objects_frame(frms[0], prompts, conf=conf_thresh, model=model, return_masks=False)
                            en_dets = mid_dets = ex_dets = dets
                        else:
                            en_dets = mid_dets = ex_dets = []
                        rec["entry_objects"] = en_dets
                        rec["mid_objects"] = mid_dets
                        rec["exit_objects"] = ex_dets
                        _populate_9d_post_yolo(rec, frms)
                        s_tags, a_sum, u_role = _build_scene_semantics(rec)
                        rec["scene_tags"] = s_tags
                        rec["action_summary"] = a_sum
                        rec["usage_role"] = u_role
                        v_now = visual_fx.probe_gpu_vram_mb().get("used_mb", 0.0)
                        if v_now > vram_peak_ml:
                            vram_peak_ml = v_now
                        del frms
                finally:
                    visual_fx.release_vision_resources(model)
                    del model
                    resource_governor.gpu_cooldown(1.2)
            pending_yolo_paths.clear()
            gc.collect()
            ram_after_yolo = resource_governor.probe_system_memory()

        # Phase 3: Sequential DINOv2-small Embeddings (ephemeral isolated subprocess by default)
        if pending_dino_paths:
            if isolate_stages:
                stage_dir.mkdir(parents=True, exist_ok=True)
                d_man_p = stage_dir / "dino_manifest.json"
                d_npz_p = stage_dir / "dino_out.npz"
                d_meta_p = stage_dir / "dino_meta.json"
                d_man_p.write_text(
                    json.dumps({"jobs": {k: list(v) for k, v in pending_dino_paths.items()}, "out_npz": str(d_npz_p), "out_meta": str(d_meta_p)}, ensure_ascii=False),
                    encoding="utf-8",
                )
                resource_governor.run_isolated_stage(
                    Path(__file__),
                    ["--stage-worker", "dinov2", "--stage-manifest", str(d_man_p)],
                    stage_name="dinov2_stage",
                    cooldown_s=1.2,
                )
                d_meta = json.loads(d_meta_p.read_text(encoding="utf-8-sig"))
                vram_peak_ml = max(vram_peak_ml, float(d_meta.get("vram_peak_mb", 0.0)))
                cached_emb_by_id.update(_load_existing_embeddings(d_npz_p))
            else:
                dino_mem: dict[str, tuple[np.ndarray, np.ndarray]] = {}
                for aid, (sp, ep) in pending_dino_paths.items():
                    sf = _read_bgr_unicode(Path(sp))
                    ef = _read_bgr_unicode(Path(ep))
                    if sf is not None:
                        dino_mem[aid] = (sf, ef if ef is not None else sf)
                new_embs, dino_vram_peak = _extract_dinov2_embeddings(dino_mem, batch_size=16)
                cached_emb_by_id.update(new_embs)
                if dino_vram_peak > vram_peak_ml:
                    vram_peak_ml = dino_vram_peak
                dino_mem.clear()
                resource_governor.gpu_cooldown(1.2)
            pending_dino_paths.clear()
            gc.collect()
            ram_after_dino = resource_governor.probe_system_memory()
    finally:
        shutil.rmtree(stage_dir, ignore_errors=True)

    assets_list = [results_by_id[it["id"]] for it in all_items]

    # Re-run percentile calibration across ALL assets every build (even on --resume)
    _calibrate_interest_percentiles(assets_list)

    # Save aligned DINOv2 embeddings (.npz) and record embedding_idx on every asset
    emb_out_path.parent.mkdir(parents=True, exist_ok=True)
    if assets_list:
        ids_arr = np.array([a["id"] for a in assets_list])
        src_arr = np.array([a.get("source_file", "") for a in assets_list])
        entry_rows = []
        exit_rows = []
        zero_vec = np.zeros((DINOV2_EMBED_DIM,), dtype=np.float16)
        for idx_e, a in enumerate(assets_list):
            a["embedding_idx"] = idx_e
            pair_e = cached_emb_by_id.get(a["id"])
            if pair_e is not None:
                entry_rows.append(pair_e[0])
                exit_rows.append(pair_e[1])
            else:
                entry_rows.append(zero_vec)
                exit_rows.append(zero_vec)
        np.savez(
            str(emb_out_path),
            ids=ids_arr,
            entry_emb=np.vstack(entry_rows).astype(np.float16),
            exit_emb=np.vstack(exit_rows).astype(np.float16),
            source_files=src_arr,
        )
    else:
        np.savez(
            str(emb_out_path),
            ids=np.array([], dtype=str),
            entry_emb=np.zeros((0, DINOV2_EMBED_DIM), dtype=np.float16),
            exit_emb=np.zeros((0, DINOV2_EMBED_DIM), dtype=np.float16),
            source_files=np.array([], dtype=str),
        )

    pairs, pair_stats = discover_auto_match_cut_pairs(assets_list)
    vram_after = visual_fx.probe_gpu_vram_mb()
    ram_after_cleanup = resource_governor.probe_system_memory()

    payload = {
        "schema_version": "4.6",
        "project_id": profile.get("project_id", "generic"),
        "media_index": str(media_index_path),
        "prompts_used": prompts,
        "embeddings_file": str(emb_out_path).replace("\\", "/"),
        "embedding_model": DINOV2_MODEL_ID,
        "embedding_dim": DINOV2_EMBED_DIM,
        "source_assets_covered": unique_source_count,
        "total_assets": len(assets_list),
        "video_count": sum(1 for a in assets_list if a.get("media_type") == "video"),
        "photo_count": sum(1 for a in assets_list if a.get("media_type") == "photo"),
        "hero_hook_count": sum(1 for a in assets_list if a.get("usage_role") == "HERO_HOOK"),
        "b_roll_count": sum(1 for a in assets_list if a.get("usage_role") == "B_ROLL"),
        "boring_count": sum(1 for a in assets_list if a.get("usage_role") == "BORING"),
        "yoloe_model": yoloe_model_used,
        "pair_stats": pair_stats,
        "vram_telemetry": {
            "before_mb": vram_start,
            "peak_during_ml_mb": max(vram_peak_ml, vram_start.get("used_mb", 0.0)),
            "after_unload_mb": vram_after,
            "under_4gb_budget": max(vram_peak_ml, vram_after.get("used_mb", 0.0)) < 3950.0,
        },
        "resource_governor": {
            "isolated_stages": isolate_stages,
            "proxy_max": f"{resource_governor.PROXY_W}x{resource_governor.PROXY_H}",
            "priority": gov_start.get("priority"),
            "cpu_threads_cap": gov_start.get("cpu_threads_cap"),
            "cv2_threads_cap": gov_start.get("cv2_threads_cap"),
            "free_ram_before_mb": ram_before.get("free_ram_mb"),
            "free_ram_after_yoloe_mb": ram_after_yolo.get("free_ram_mb"),
            "free_ram_after_dinov2_mb": ram_after_dino.get("free_ram_mb"),
            "free_ram_after_cleanup_mb": ram_after_cleanup.get("free_ram_mb"),
        },
        "elapsed_sec": round(time.time() - t0, 2),
        "auto_match_cut_pairs": pairs,
        "assets": assets_list,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def main() -> int:
    ap = argparse.ArgumentParser(description="v5.0 Project-Agnostic Deep Asset Intelligence (9D DNA + DINOv2 + Featherweight)")
    ap.add_argument("--profile", type=Path, default=None, help="Client/Project JSON profile")
    ap.add_argument("--media-index", type=Path, default=None, help="clean_segments_index.json or generic MEDIA_INDEX.json")
    ap.add_argument("--output", type=Path, default=None, help="Output ASSET_INTELLIGENCE.json path")
    ap.add_argument("--embeddings-out", type=Path, default=None, help="Output asset_embeddings.npz path")
    ap.add_argument("--prompts", type=str, default=None, help="Comma-separated YOLOE open-vocab prompts")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--no-photos", action="store_true")
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--no-isolate", action="store_true", help="Disable ephemeral subprocess isolation for ML stages")
    ap.add_argument("--conf", type=float, default=0.16)
    ap.add_argument("--stage-worker", choices=["yoloe", "dinov2"], default=None, help=argparse.SUPPRESS)
    ap.add_argument("--stage-manifest", type=Path, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.stage_worker:
        if not args.stage_manifest:
            ap.error("--stage-manifest is required with --stage-worker")
        return _run_stage_worker(args.stage_worker, args.stage_manifest)

    if not args.media_index:
        ap.error("--media-index is required")

    resource_governor.govern_runtime()
    out_path = args.output or (args.media_index.parent / "ASSET_INTELLIGENCE.json")
    emb_out = args.embeddings_out or out_path.with_name("asset_embeddings.npz")
    prompts = [x.strip() for x in args.prompts.split(",") if x.strip()] if args.prompts else None
    res = build_asset_intelligence(
        media_index_path=args.media_index,
        output_path=out_path,
        profile_path=args.profile,
        prompts_override=prompts,
        limit=args.limit,
        include_photos=not args.no_photos,
        resume=not args.no_resume,
        conf_thresh=args.conf,
        embeddings_out=emb_out,
        isolate_stages=not args.no_isolate,
    )
    summary = {
        "schema_version": res["schema_version"],
        "output": str(out_path),
        "embeddings_file": res["embeddings_file"],
        "embedding_model": res["embedding_model"],
        "embedding_dim": res["embedding_dim"],
        "source_assets_covered": res["source_assets_covered"],
        "total_segments_and_photos": res["total_assets"],
        "videos_or_segments": res["video_count"],
        "photos": res["photo_count"],
        "hero_hooks": res["hero_hook_count"],
        "b_rolls": res["b_roll_count"],
        "boring": res["boring_count"],
        "pair_stats": res["pair_stats"],
        "pairs_exported": len(res["auto_match_cut_pairs"]),
        "vram_telemetry": res["vram_telemetry"],
        "resource_governor": res.get("resource_governor"),
        "elapsed_sec": res["elapsed_sec"],
        "sample_semantics": [
            {
                "id": a["id"],
                "usage_role": a.get("usage_role"),
                "interest_tier": a.get("interest_tier"),
                "interest_score": a.get("interest_score"),
                "embedding_idx": a.get("embedding_idx"),
                "scene_tags": a.get("scene_tags"),
                "action_summary": a.get("action_summary"),
            }
            for a in res["assets"][:5]
        ],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
