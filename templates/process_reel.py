#!/usr/bin/env python3
"""
AutoStore Reel Processor (RP. Brand)
Normalizes an input video to 1080x1920 @ 30fps, exports a clean archival
_MASTER.mp4 (no watermark), and generates branded _IG.mp4, _FB.mp4, and
_TT.mp4 exports with the RP. logo placed in a safe corner away from center
subjects and platform captions/UI controls.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional

TEMPLATE_DIR = Path(__file__).resolve().parent
STORE_ROOT = TEMPLATE_DIR.parent
LOGO_DIR = STORE_ROOT / "00_Brand" / "logo"
RENDER_DIR = STORE_ROOT / "04_Rendered"

DEFAULT_LOGOS = {
    "badge": LOGO_DIR / "logo_badge.png",
    "transparent": LOGO_DIR / "logo_white_transparent.png",
}

# Safe-zone coordinates on a 1080x1920 vertical canvas.
# Top offset (150px) clears mobile status bar/notch; bottom offset (440px)
# clears platform captions, handle, and audio bar.
SAFE_CORNERS = {
    "top-left": "48:150",
    "top-right": "W-w-48:150",
    "bottom-left": "48:H-h-440",
}

PLATFORM_PROFILES = {
    "IG": {"suffix": "_IG.mp4", "folder": "instagram", "crf": "20", "maxrate": "12M", "bufsize": "24M"},
    "FB": {"suffix": "_FB.mp4", "folder": "facebook", "crf": "20", "maxrate": "12M", "bufsize": "24M"},
    "TT": {"suffix": "_TT.mp4", "folder": "tiktok", "crf": "19", "maxrate": "14M", "bufsize": "28M"},
}


def require_binary(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise RuntimeError(f"Required binary '{name}' not found on PATH.")
    return path


def probe_media(ffprobe_bin: str, media_path: Path) -> dict:
    cmd = [
        ffprobe_bin,
        "-v", "error",
        "-show_format",
        "-show_streams",
        "-of", "json",
        str(media_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(proc.stdout)


def has_audio_stream(probe_data: dict) -> bool:
    return any(s.get("codec_type") == "audio" for s in probe_data.get("streams", []))


def build_base_video_filter(fit_mode: str) -> str:
    if fit_mode == "contain":
        # Fit inside 1080x1920 and pad with brand #501C20
        return (
            "scale=1080:1920:force_original_aspect_ratio=decrease:flags=lanczos,"
            "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=#501C20,"
            "fps=30,setsar=1,format=yuv420p"
        )
    # Default 'cover': scale to fill 1080x1920 and center-crop cleanly
    return (
        "scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
        "crop=1080:1920:(iw-1080)/2:(ih-1920)/2,"
        "fps=30,setsar=1,format=yuv420p"
    )


def run_ffmpeg(cmd: list[str], label: str) -> None:
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(
            f"ffmpeg failed during {label} (exit {proc.returncode}):\n{proc.stderr[-1500:]}"
        )


def export_master(
    ffmpeg_bin: str,
    input_path: Path,
    master_path: Path,
    fit_mode: str,
    audio_present: bool,
    normalize_audio: bool = False,
    logo_path: Optional[Path] = None,
    corner: str = "top-left",
    logo_width: int = 120,
    opacity: float = 0.92,
) -> None:
    master_path.parent.mkdir(parents=True, exist_ok=True)
    base_vf = build_base_video_filter(fit_mode)

    cmd = [ffmpeg_bin, "-y", "-i", str(input_path)]
    if logo_path is not None:
        overlay_xy = SAFE_CORNERS[corner]
        filter_complex = (
            f"[0:v]{base_vf}[base];"
            f"[1:v]format=rgba,scale={logo_width}:-1:flags=lanczos,"
            f"colorchannelmixer=aa={opacity:.3f}[wm];"
            f"[base][wm]overlay={overlay_xy}:format=auto,format=yuv420p[vout]"
        )
        cmd += ["-i", str(logo_path), "-filter_complex", filter_complex, "-map", "[vout]"]
    else:
        cmd += ["-vf", base_vf, "-map", "0:v:0"]

    if audio_present:
        if normalize_audio:
            cmd += ["-af", "loudnorm=I=-16:TP=-1.5:LRA=11"]
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
    else:
        cmd += ["-an"]

    cmd += [
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level:v", "4.1",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-crf", "17",
        "-preset", "medium",
        "-movflags", "+faststart",
        str(master_path),
    ]
    run_ffmpeg(cmd, f"master ({master_path.name})")


def export_platform(
    ffmpeg_bin: str,
    master_path: Path,
    out_path: Path,
    logo_path: Path,
    corner: str,
    logo_width: int,
    opacity: float,
    crf: str,
    maxrate: str,
    bufsize: str,
    audio_present: bool,
) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    overlay_xy = SAFE_CORNERS[corner]
    filter_complex = (
        f"[1:v]format=rgba,scale={logo_width}:-1:flags=lanczos,"
        f"colorchannelmixer=aa={opacity:.3f}[wm];"
        f"[0:v][wm]overlay={overlay_xy}:format=auto,format=yuv420p[vout]"
    )
    cmd = [
        ffmpeg_bin, "-y",
        "-i", str(master_path),
        "-i", str(logo_path),
        "-filter_complex", filter_complex,
        "-map", "[vout]",
    ]
    if audio_present:
        cmd += ["-map", "0:a:0", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]
    else:
        cmd += ["-an"]

    cmd += [
        "-c:v", "libx264",
        "-profile:v", "high",
        "-level:v", "4.1",
        "-pix_fmt", "yuv420p",
        "-r", "30",
        "-crf", crf,
        "-maxrate", maxrate,
        "-bufsize", bufsize,
        "-preset", "medium",
        "-movflags", "+faststart",
        str(out_path),
    ]
    run_ffmpeg(cmd, f"platform export ({out_path.name})")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Process a reel into clean _MASTER.mp4 and branded _IG/_FB/_TT MP4s (1080x1920 @ 30fps)."
    )
    parser.add_argument("input", type=Path, help="Input video file path.")
    parser.add_argument("--name", type=str, default=None, help="Output base stem (defaults to input file stem).")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=None,
        help="Optional single output folder for all 4 exports (e.g. smoke tests). Defaults to 04_Rendered/<platform>/.",
    )
    parser.add_argument(
        "--fit",
        choices=["cover", "contain"],
        default="cover",
        help="How to fit input aspect ratio into 1080x1920 (default: cover = fill + center crop).",
    )
    parser.add_argument(
        "--logo-style",
        choices=["badge", "transparent"],
        default="badge",
        help="Which RP. logo asset to overlay on platform exports (default: badge).",
    )
    parser.add_argument(
        "--logo-path",
        type=Path,
        default=None,
        help="Optional custom logo PNG override.",
    )
    parser.add_argument(
        "--corner",
        choices=list(SAFE_CORNERS.keys()),
        default="top-left",
        help="Safe corner for logo overlay (default: top-left).",
    )
    parser.add_argument(
        "--logo-width",
        type=int,
        default=None,
        help="Logo overlay width in pixels (default: 120 for badge, 96 for transparent).",
    )
    parser.add_argument(
        "--opacity",
        type=float,
        default=None,
        help="Logo overlay opacity 0.0-1.0 (default: 0.94 for badge, 0.88 for transparent).",
    )
    parser.add_argument(
        "--brand-master",
        action="store_true",
        help="Also overlay the logo on _MASTER.mp4 (by default _MASTER.mp4 is clean).",
    )
    parser.add_argument(
        "--normalize-audio",
        action="store_true",
        help="Normalize audio with EBU R128 loudnorm (I=-16 LUFS, TP=-1.5 dBTP) when audio is present.",
    )
    parser.add_argument(
        "--verify",
        action="store_true",
        help="Run ffprobe verification on all exported MP4s and fail on mismatch.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    ffmpeg_bin = require_binary("ffmpeg")
    ffprobe_bin = require_binary("ffprobe")

    input_path = args.input.resolve()
    if not input_path.is_file():
        print(f"ERROR: Input video not found: {input_path}", file=sys.stderr)
        return 1

    logo_path = (args.logo_path or DEFAULT_LOGOS[args.logo_style]).resolve()
    if not logo_path.is_file():
        print(f"ERROR: Logo asset not found: {logo_path}", file=sys.stderr)
        return 1

    logo_width = args.logo_width or (120 if args.logo_style == "badge" else 96)
    opacity = args.opacity if args.opacity is not None else (0.94 if args.logo_style == "badge" else 0.88)
    stem = args.name or input_path.stem

    probe_in = probe_media(ffprobe_bin, input_path)
    audio_present = has_audio_stream(probe_in)

    if args.out_dir is not None:
        out_root = args.out_dir.resolve()
        master_path = out_root / f"{stem}_MASTER.mp4"
        platform_paths = {k: out_root / f"{stem}{v['suffix']}" for k, v in PLATFORM_PROFILES.items()}
    else:
        master_path = RENDER_DIR / "master" / f"{stem}_MASTER.mp4"
        platform_paths = {
            k: RENDER_DIR / v["folder"] / f"{stem}{v['suffix']}"
            for k, v in PLATFORM_PROFILES.items()
        }

    print(f"[process_reel] Input: {input_path} (audio={audio_present}, fit={args.fit})")
    export_master(
        ffmpeg_bin=ffmpeg_bin,
        input_path=input_path,
        master_path=master_path,
        fit_mode=args.fit,
        audio_present=audio_present,
        normalize_audio=args.normalize_audio,
        logo_path=logo_path if args.brand_master else None,
        corner=args.corner,
        logo_width=logo_width,
        opacity=opacity,
    )
    print(f"[process_reel] Master exported: {master_path}")

    for key, profile in PLATFORM_PROFILES.items():
        out_file = platform_paths[key]
        # If master already had the logo burned in (--brand-master), copy/transcode without double-overlaying
        if args.brand_master:
            out_file.parent.mkdir(parents=True, exist_ok=True)
            cmd = [
                ffmpeg_bin, "-y", "-i", str(master_path),
                "-c:v", "libx264", "-profile:v", "high", "-level:v", "4.1",
                "-pix_fmt", "yuv420p", "-r", "30",
                "-crf", profile["crf"], "-maxrate", profile["maxrate"], "-bufsize", profile["bufsize"],
                "-preset", "medium", "-movflags", "+faststart",
            ]
            if audio_present:
                cmd += ["-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]
            else:
                cmd += ["-an"]
            cmd.append(str(out_file))
            run_ffmpeg(cmd, f"platform export ({out_file.name})")
        else:
            export_platform(
                ffmpeg_bin=ffmpeg_bin,
                master_path=master_path,
                out_path=out_file,
                logo_path=logo_path,
                corner=args.corner,
                logo_width=logo_width,
                opacity=opacity,
                crf=profile["crf"],
                maxrate=profile["maxrate"],
                bufsize=profile["bufsize"],
                audio_present=audio_present,
            )
        print(f"[process_reel] {key} exported: {out_file}")

    if args.verify:
        targets = [master_path] + [platform_paths[k] for k in PLATFORM_PROFILES]
        for target in targets:
            meta = probe_media(ffprobe_bin, target)
            vstreams = [s for s in meta.get("streams", []) if s.get("codec_type") == "video"]
            astreams = [s for s in meta.get("streams", []) if s.get("codec_type") == "audio"]
            if not vstreams:
                raise RuntimeError(f"Verification failed (no video stream): {target}")
            vs = vstreams[0]
            if (vs.get("width"), vs.get("height")) != (1080, 1920):
                raise RuntimeError(f"Verification failed (dimensions {vs.get('width')}x{vs.get('height')} != 1080x1920): {target}")
            if vs.get("codec_name") != "h264" or vs.get("pix_fmt") != "yuv420p":
                raise RuntimeError(f"Verification failed (codec/pix_fmt {vs.get('codec_name')}/{vs.get('pix_fmt')}): {target}")
            dur = float(meta.get("format", {}).get("duration", 0.0))
            if dur <= 0:
                raise RuntimeError(f"Verification failed (duration <= 0): {target}")
            a_desc = f"aac {astreams[0].get('sample_rate')}Hz" if astreams else "no-audio"
            print(f"[verify] PASS {target.name}: 1080x1920 h264 yuv420p {vs.get('r_frame_rate')} {dur:.2f}s ({a_desc})")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
