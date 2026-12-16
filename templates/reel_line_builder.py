#!/usr/bin/env python3
"""Line-by-Line Scene & Caption Reel Assembler (6-Agent Pattern + RVM + Interactive Storyboard).

Accepts a JSON storyboard where EACH line is self-contained:
  [
    {
      "line": "مش أي قعدة بتظبط المود",
      "highlight": "المود",
      "clip": "02_Raw_Footage/IMG_9570.MOV",
      "clip_start": 0.0,
      "duration": 2.4,
      "depth_text": "المود",         // optional Apple Text-Behind-Subject beat
      "depth_mode": "moving",        // "still" (rembg) | "moving" (RVM ONNX)
      "depth_color": "#F5EDE4",      // optional Lalezar tint
      "grade": "noir_shadow",        // "rp_warm" | "noir_shadow"
      "camera": "punch_in",          // "steady" | "punch_in" (1.15x beat zoom)
      "voice_wav": null
    }, ...
  ]
Features:
- Enforces `CONSTRAINTS.md` upfront (`check_constraints.scan_text`) before any rendering.
- Supports video clips & photos (`zoompan`), `Noir Wall-Shadow` cold opens, and `1.15x` punch-in zooms.
- Supports both static (`rembg`) and moving-subject (`RVM ONNX`) Text-Behind-Subject Depth Text.
- Applies `smart_cut.py` J-Cuts, box-free Chromium RTL PNG captions (`FB-006`), `0.0s` series covers,
  `-15 LUFS` audio mixing, media verification, Contact Sheet preview, and interactive `*_storyboard.html`.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from PIL import Image

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
sys.path.insert(0, str(ROOT / "08_Templates"))
from smart_cut import jcut_concat
from ass_captions import build_ass, render_rtl_cards_and_burn, render_depth_headline_png
from series_system import render_cover_png, prepend_cover_frame
from visual_fx import cutout_subject, extract_and_cutout_frame, depth_text_over_moving_video
from check_constraints import scan_text, check_media_cmd
from storyboard_viewer import build_storyboard_html

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{r.stderr[-500:]}")


def _prep_base_segment(
    clip_path: Path,
    st: float,
    dur: float,
    out_mp4: Path,
    is_image: bool,
    grade: str = "rp_warm",
    camera: str = "steady",
) -> None:
    """Scale, grade (warm burgundy vs monochrome wall-shadow), camera move, and grain."""
    if grade == "noir_shadow":
        color_f = "hue=s=0.08,eq=contrast=1.24:brightness=-0.06,vignette=PI/4"
    else:
        color_f = "eq=contrast=1.05:saturation=1.06:brightness=-0.02"

    if is_image:
        frames = max(30, int(round(dur * 30)))
        z_step = "0.0018,1.14" if camera == "punch_in" else "0.0008,1.06"
        vf = (
            "scale=2160:3840:flags=lanczos:out_range=tv:force_original_aspect_ratio=increase,crop=2160:3840,"
            f"zoompan=z='min(zoom+{z_step})':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,"
            f"setsar=1,{color_f},unsharp=5:5:0.45:3:3:0.25,noise=alls=4:allf=t+u,format=yuv420p"
        )
        run([
            "ffmpeg", "-y", "-loop", "1", "-t", str(dur), "-i", str(clip_path),
            "-f", "lavfi", "-t", str(dur), "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
            "-vf", vf, "-shortest",
            "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "aac", "-ar", "48000", "-ac", "2",
            str(out_mp4),
        ])
    else:
        if camera == "punch_in":
            geo = (
                "scale=2160:3840:flags=lanczos:out_range=tv:force_original_aspect_ratio=increase,crop=2160:3840,fps=30,"
                "zoompan=z='min(1.15,1+0.008*in)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30"
            )
        else:
            geo = "scale=1080:1920:flags=lanczos:out_range=tv:force_original_aspect_ratio=increase,crop=1080:1920"
        vf = f"{geo},setsar=1,fps=30,{color_f},unsharp=5:5:0.55:3:3:0.30,noise=alls=4:allf=t+u,format=yuv420p"
        run([
            "ffmpeg", "-y", "-ss", str(st), "-t", str(dur), "-i", str(clip_path),
            "-vf", vf, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-ar", "48000", "-ac", "2", "-c:a", "aac",
            str(out_mp4),
        ])


def _apply_depth_text(
    src_path: Path,
    st: float,
    dur: float,
    base_mp4: Path,
    out_mp4: Path,
    depth_text: str,
    depth_color: str,
    depth_mode: str,
    tmp_dir: Path,
    idx: int,
    is_image: bool,
    depth_top: int = 340,
) -> None:
    """Place sculpted Lalezar text behind foreground via static `rembg` or moving `RVM ONNX`."""
    txt_png = tmp_dir / f"depth_{idx:02d}.png"
    render_depth_headline_png(depth_text, txt_png, accent=depth_color, top_px=depth_top)

    if not is_image and depth_mode == "moving":
        depth_text_over_moving_video(base_mp4, txt_png, out_mp4)
        return

    fg_png = tmp_dir / f"fg_{idx:02d}.png"
    if is_image:
        still_1080 = tmp_dir / f"still_{idx:02d}.png"
        run([
            "ffmpeg", "-y", "-i", str(src_path),
            "-vf", "scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920",
            "-frames:v", "1", str(still_1080),
        ])
        cutout_subject(still_1080, fg_png, model="u2net")
    else:
        extract_and_cutout_frame(src_path, st + min(0.35, dur * 0.25), fg_png, model="u2net")
        fg_norm = tmp_dir / f"fg_norm_{idx:02d}.png"
        run([
            "ffmpeg", "-y", "-i", str(fg_png),
            "-vf", "scale=1080:1920:flags=lanczos:force_original_aspect_ratio=increase,crop=1080:1920,format=rgba",
            "-frames:v", "1", str(fg_norm),
        ])
        fg_norm.replace(fg_png)

    fade_expr = "[1:v]fade=t=in:st=0.08:d=0.22:alpha=1[txt];[0:v][txt]overlay=0:0[bg_txt];[bg_txt][2:v]overlay=0:0,format=yuv420p[outv]"
    run([
        "ffmpeg", "-y", "-i", str(base_mp4), "-loop", "1", "-t", str(dur), "-i", str(txt_png),
        "-loop", "1", "-t", str(dur), "-i", str(fg_png),
        "-filter_complex", fade_expr,
        "-map", "[outv]", "-map", "0:a?", "-shortest",
        "-c:v", "libx264", "-crf", "18", "-c:a", "copy",
        str(out_mp4),
    ])


def build_from_lines(
    lines_json: Path,
    out_mp4: Path,
    mood: str = "cafe",
    series: str = "vip_gaming",
    cover_title: str = "",
    cover_bg: Path | None = None,
    jcut_sec: float = 0.20,
    storyboard_only: bool = False,
    music: str = "",
) -> dict:
    spec_text = lines_json.read_text(encoding="utf-8-sig")
    violations = scan_text(spec_text, source=str(lines_json), ext=".json")
    if violations:
        raise ValueError(f"CONSTRAINTS.md blocking copy violations: {json.dumps(violations, ensure_ascii=False)}")

    spec = json.loads(spec_text)
    if len(spec) < 2:
        raise ValueError("Storyboard must contain at least 2 line segments for J-Cut concatenation.")

    sb_html = out_mp4.with_name(f"{out_mp4.stem}_storyboard.html")
    sb_res = build_storyboard_html(lines_json, sb_html, title=cover_title or out_mp4.stem)
    if storyboard_only:
        return {"ok": True, "status": "STOP_2_STORYBOARD_READY", **sb_res}

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    tmp = out_mp4.parent / f"_lines_{out_mp4.stem}"
    tmp.mkdir(parents=True, exist_ok=True)

    prepped_clips: list[Path] = []
    cards: list[dict] = []
    cursor_t = 0.0

    for idx, item in enumerate(spec, 1):
        clip_path = Path(item["clip"])
        if not clip_path.is_absolute():
            clip_path = ROOT / clip_path
        if not clip_path.exists():
            raise FileNotFoundError(f"Line {idx} clip not found: {clip_path}")
        st = float(item.get("clip_start", 0.0))
        dur = float(item.get("duration", 2.4))
        is_image = clip_path.suffix.lower() in IMAGE_EXTS
        raw_seg = tmp / f"raw_{idx:02d}.mp4"
        _prep_base_segment(
            clip_path, st, dur, raw_seg, is_image,
            grade=str(item.get("grade", "rp_warm")),
            camera=str(item.get("camera", "steady")),
        )

        seg_out = tmp / f"line_{idx:02d}.mp4"
        depth_word = str(item.get("depth_text", "")).strip()
        if depth_word:
            _apply_depth_text(
                clip_path, st, dur, raw_seg, seg_out,
                depth_word,
                str(item.get("depth_color", "#F5EDE4")),
                str(item.get("depth_mode", "still")),
                tmp, idx, is_image,
                int(item.get("depth_top", 340)),
            )
        else:
            raw_seg.replace(seg_out)

        prepped_clips.append(seg_out)
        vis_dur = dur - (jcut_sec if idx < len(spec) else 0.0)
        start_c = round(cursor_t + 0.10, 3)
        end_c = round(max(start_c + 0.45, cursor_t + vis_dur - 0.08), 3)
        cards.append({
            "start": start_c,
            "end": end_c,
            "text": item["line"],
            "highlight": item.get("highlight", ""),
        })
        cursor_t += vis_dur

    joined = tmp / "joined_jcut.mp4"
    jcut_concat(prepped_clips, joined, jcut_sec=jcut_sec)

    captioned = tmp / "captioned.mp4"
    ass_path = out_mp4.with_suffix(".ass")
    build_ass(cards, ass_path)
    ass_violations = scan_text(ass_path.read_text(encoding="utf-8-sig"), source=str(ass_path), ext=".ass")
    if ass_violations:
        raise ValueError(f"ASS caption gate failed: {json.dumps(ass_violations, ensure_ascii=False)}")
    render_rtl_cards_and_burn(joined, cards, captioned)

    target_for_mix = captioned
    if cover_title and cover_bg and cover_bg.exists():
        cov_png = tmp / "cover_0s.png"
        render_cover_png(series, cover_title, "RP Cafe & Gaming · دمياط الجديدة", cover_bg, cov_png)
        cov_vid = tmp / "covered.mp4"
        prepend_cover_frame(captioned, cov_png, cov_vid, cover_sec=0.12)
        target_for_mix = cov_vid

    mix_cmd = [
        sys.executable, str(ROOT / "08_Templates" / "mix_auto_video.py"),
        "--video", str(target_for_mix),
        "--silent-source",
        "--mood", mood,
        "--cc0-only",
        "--output", str(out_mp4),
    ]
    if music:
        mix_cmd.extend(["--music", music])
    run(mix_cmd)

    if check_media_cmd(out_mp4) != 0:
        raise RuntimeError(f"Final video failed CONSTRAINTS.md media gate: {out_mp4}")

    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(out_mp4)], capture_output=True, text=True)
    dur_total = float(json.loads(pr.stdout)["format"]["duration"])
    thumbs = []
    for i, frac in enumerate([0.04, 0.25, 0.50, 0.72, 0.90], 1):
        fp = tmp / f"sheet_{i}.jpg"
        run(["ffmpeg", "-y", "-ss", f"{min(dur_total - 0.1, dur_total * frac):.2f}", "-i", str(out_mp4), "-frames:v", "1", "-q:v", "2", str(fp)])
        with Image.open(fp) as im:
            thumbs.append(im.convert("RGB").resize((324, 576)))
    sheet = Image.new("RGB", (324 * 5, 576), (17, 9, 11))
    for i, im in enumerate(thumbs):
        sheet.paste(im, (i * 324, 0))
    sheet_path = out_mp4.with_name(f"{out_mp4.stem}_preview_sheet.jpg")
    sheet.save(sheet_path, quality=92)

    return {
        "ok": True,
        "status": "STOP_3_PREVIEW_READY",
        "output_mp4": str(out_mp4),
        "preview_sheet": str(sheet_path),
        "storyboard_html": str(sb_html),
        "duration_s": round(dur_total, 2),
        "lines": len(spec),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Line-by-line scene & caption builder for RP Reels.")
    ap.add_argument("--lines-json", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--mood", default="cafe")
    ap.add_argument("--series", default="vip_gaming")
    ap.add_argument("--cover-title", default="")
    ap.add_argument("--cover-bg", type=Path)
    ap.add_argument("--music", default="", help="Optional specific track title/path override")
    ap.add_argument("--storyboard-only", action="store_true", help="Generate interactive *_storyboard.html without rendering MP4")
    args = ap.parse_args()
    res = build_from_lines(args.lines_json, args.output, args.mood, args.series, args.cover_title, args.cover_bg, storyboard_only=args.storyboard_only, music=args.music)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
