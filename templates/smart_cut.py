#!/usr/bin/env python3
"""Dead-Air Removal (auto-editor), Transcript-First Rough Cut (`matt-j-penny/rough-cut`), & J-Cuts.

Commands:
- trim-silence: fast `auto-editor` dead-air removal for clean studio audio.
- rough-cut: transcript-first word-timestamp cutter (handles noisy cafes, removes dead air >= 0.4s
  AND early repeated takes / false starts while snapping edges inside +-1.5s local audio windows).
- jcut: concatenates N video clips with 0.22s cinematic audio bridge overlap.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")


def _norm_phrase(text: str) -> str:
    t = re.sub(r"[أإآ]", "ا", text.lower())
    t = re.sub(r"[ً-ْ]", "", t)
    t = t.replace("ة", "ه").replace("ى", "ي")
    return " ".join(re.findall(r"[a-z0-9\u0600-\u06ff]+", t))


def _transcribe_words_whisperx(input_video: Path, tmp_dir: Path, lang: str = "ar") -> list[dict]:
    """Run local WhisperX CPU int8 to extract word-level timestamps without modifying source."""
    tmp_dir.mkdir(parents=True, exist_ok=True)
    r = run([
        sys.executable, "-m", "whisperx", str(input_video),
        "--language", lang, "--compute_type", "int8", "--output_dir", str(tmp_dir), "--output_format", "json",
    ])
    if r.returncode != 0:
        raise RuntimeError(f"WhisperX transcription failed: {r.stderr[-400:]}")
    out_json = tmp_dir / f"{input_video.stem}.json"
    data = json.loads(out_json.read_text(encoding="utf-8"))
    words: list[dict] = []
    for seg in data.get("segments", []):
        for w in seg.get("words", []):
            if "start" in w and "end" in w:
                words.append({"word": w.get("word", ""), "start": float(w["start"]), "end": float(w["end"])})
    return words


def _snap_local_silence(input_video: Path, target_t: float, search_back: bool) -> float:
    """Inspect a tight +-1.5s window around target_t (never a global scan) to land in breath/silence."""
    win_start = max(0.0, target_t - 1.5)
    r = run([
        "ffmpeg", "-hide_banner", "-ss", f"{win_start:.3f}", "-t", "3.0", "-i", str(input_video),
        "-af", "silencedetect=noise=-30dB:d=0.12", "-f", "null", "-",
    ])
    silences: list[tuple[float, float]] = []
    cur_s = None
    for ln in r.stderr.splitlines():
        ms = re.search(r"silence_start:\s*([\d.]+)", ln)
        me = re.search(r"silence_end:\s*([\d.]+)", ln)
        if ms:
            cur_s = win_start + float(ms.group(1))
        elif me and cur_s is not None:
            silences.append((cur_s, win_start + float(me.group(1))))
            cur_s = None
    for s, e in silences:
        if s <= target_t <= e or abs(target_t - (e if search_back else s)) <= 0.35:
            return round(max(s, e - 0.08) if search_back else min(e, s + 0.08), 3)
    return round(target_t, 3)


def compute_keep_ranges(
    words: list[dict],
    total_dur: float,
    min_gap: float = 0.40,
    pad: float = 0.12,
    drop_retakes: bool = True,
) -> tuple[list[tuple[float, float]], list[dict]]:
    """Compute kept speech intervals from word timestamps, keeping only the LAST clean repeated take."""
    if not words:
        return [(0.0, round(total_dur, 3))], []

    clauses: list[list[dict]] = [[words[0]]]
    for w in words[1:]:
        if w["start"] - clauses[-1][-1]["end"] >= min_gap:
            clauses.append([w])
        else:
            clauses[-1].append(w)

    dropped_takes: list[dict] = []
    kept_clauses: list[list[dict]] = []
    norms = [_norm_phrase(" ".join(x["word"] for x in cl)) for cl in clauses]

    for i, cl in enumerate(clauses):
        is_retake = False
        if drop_retakes and i + 1 < len(clauses):
            a, b = norms[i], norms[i + 1]
            aw, bw = a.split(), b.split()
            same_prefix = len(aw) >= 2 and len(bw) >= 2 and aw[:2] == bw[:2]
            sim = difflib.SequenceMatcher(None, a, b).ratio() if a and b else 0.0
            if (same_prefix and len(aw) <= len(bw) + 2) or sim >= 0.58:
                is_retake = True
        if is_retake:
            dropped_takes.append({
                "dropped_text": " ".join(x["word"] for x in cl),
                "start": cl[0]["start"],
                "end": cl[-1]["end"],
            })
        else:
            kept_clauses.append(cl)

    if not kept_clauses:
        kept_clauses = [clauses[-1]]

    ranges: list[tuple[float, float]] = []
    for cl in kept_clauses:
        st = max(0.0, cl[0]["start"] - pad)
        en = min(total_dur, cl[-1]["end"] + pad)
        if ranges and st <= ranges[-1][1]:
            ranges[-1] = (ranges[-1][0], max(ranges[-1][1], en))
        else:
            ranges.append((round(st, 3), round(en, 3)))
    return ranges, dropped_takes


def rough_cut_transcript(
    input_video: Path,
    out_video: Path,
    words_json: Path | None = None,
    min_gap: float = 0.40,
    pad: float = 0.12,
    lang: str = "ar",
) -> dict:
    """Rough-cut a video in ONE ffmpeg pass using word timestamps + local silence snapping."""
    if not input_video.exists():
        raise FileNotFoundError(f"Input video not found: {input_video}")
    pd = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(input_video)])
    if pd.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {pd.stderr[-300:]}")
    info = json.loads(pd.stdout)
    total_dur = float(info["format"]["duration"])
    has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))

    tmp = out_video.parent / f"_rough_{out_video.stem}"
    if words_json and words_json.exists():
        raw = json.loads(words_json.read_text(encoding="utf-8-sig"))
        words = raw if isinstance(raw, list) else raw.get("words", [])
    else:
        words = _transcribe_words_whisperx(input_video, tmp, lang=lang)

    ranges, dropped = compute_keep_ranges(words, total_dur, min_gap=min_gap, pad=pad)
    refined = [(_snap_local_silence(input_video, s, True), _snap_local_silence(input_video, e, False)) for s, e in ranges]
    refined = [(s, e) for s, e in refined if e - s >= 0.15] or [(0.0, total_dur)]

    expr = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in refined)
    out_video.parent.mkdir(parents=True, exist_ok=True)
    if has_audio:
        fc = f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[outv];[0:a]aselect='{expr}',asetpts=N/SR/TB[outa]"
        maps = ["-map", "[outv]", "-map", "[outa]", "-c:a", "aac", "-b:a", "192k"]
    else:
        fc = f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[outv]"
        maps = ["-map", "[outv]"]

    r = run([
        "ffmpeg", "-y", "-i", str(input_video),
        "-filter_complex", fc, *maps,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        str(out_video),
    ])
    if r.returncode != 0:
        raise RuntimeError(f"Single-pass rough-cut failed: {r.stderr[-500:]}")
    return {
        "ok": True,
        "output": str(out_video),
        "keep_ranges": refined,
        "dropped_retakes": dropped,
        "kept_sec": round(sum(e - s for s, e in refined), 2),
        "source_sec": round(total_dur, 2),
    }


def trim_silence(input_video: Path, out_video: Path, margin: str = "0.12sec", threshold: str = "0.04") -> dict:
    out_video.parent.mkdir(parents=True, exist_ok=True)
    r = run([
        sys.executable, "-m", "auto_editor",
        str(input_video),
        "--margin", margin,
        "--edit", f"audio:threshold={threshold}",
        "-o", str(out_video),
        "--no-open",
    ])
    if r.returncode != 0:
        raise RuntimeError(f"auto-editor failed: {r.stderr[-400:]}\n{r.stdout[-400:]}")
    return {"ok": True, "output": str(out_video), "margin": margin}


def vad_cut(
    input_video: Path,
    out_video: Path,
    noise_db: float = -30.0,
    min_silence: float = 0.35,
    pad: float = 0.08,
) -> dict:
    """Pure-FFmpeg Voice Activity Detection (VAD) jump-cut trimmer without external dependencies."""
    if not input_video.exists():
        raise FileNotFoundError(f"Input video not found: {input_video}")
    pd = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", str(input_video)])
    if pd.returncode != 0:
        raise RuntimeError(f"ffprobe failed: {pd.stderr[-300:]}")
    info = json.loads(pd.stdout)
    total_dur = float(info["format"]["duration"])
    has_audio = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    if not has_audio:
        raise RuntimeError("vad-cut requires an audio stream in input_video.")

    sd = run([
        "ffmpeg", "-hide_banner", "-i", str(input_video),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence:.2f}",
        "-f", "null", "-",
    ])
    silences: list[tuple[float, float]] = []
    cur_s = None
    for ln in sd.stderr.splitlines():
        ms = re.search(r"silence_start:\s*([\d.]+)", ln)
        me = re.search(r"silence_end:\s*([\d.]+)", ln)
        if ms:
            cur_s = float(ms.group(1))
        elif me and cur_s is not None:
            silences.append((cur_s, float(me.group(1))))
            cur_s = None
    if cur_s is not None:
        silences.append((cur_s, total_dur))

    keep: list[tuple[float, float]] = []
    cursor = 0.0
    for s, e in silences:
        seg_end = min(total_dur, s + pad)
        if seg_end - cursor >= 0.15:
            keep.append((round(cursor, 3), round(seg_end, 3)))
        cursor = max(cursor, e - pad)
    if total_dur - cursor >= 0.15:
        keep.append((round(cursor, 3), round(total_dur, 3)))
    if not keep:
        keep = [(0.0, round(total_dur, 3))]

    merged: list[tuple[float, float]] = []
    for st, en in keep:
        if merged and st <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], en))
        else:
            merged.append((st, en))

    expr = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in merged)
    out_video.parent.mkdir(parents=True, exist_ok=True)
    fc = f"[0:v]select='{expr}',setpts=N/FRAME_RATE/TB[outv];[0:a]aselect='{expr}',asetpts=N/SR/TB[outa]"
    r = run([
        "ffmpeg", "-y", "-i", str(input_video), "-filter_complex", fc,
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", str(out_video),
    ])
    if r.returncode != 0:
        raise RuntimeError(f"vad-cut failed: {r.stderr[-400:]}")
    return {
        "ok": True,
        "output": str(out_video),
        "keep_ranges": merged,
        "kept_sec": round(sum(e - s for s, e in merged), 2),
        "source_sec": round(total_dur, 2),
    }


def jcut_concat(
    clips: list[Path],
    out_video: Path,
    jcut_sec: float = 0.22,
    w: int = 1080,
    h: int = 1920,
    bridge_mode: str = "jcut",
) -> dict:
    if len(clips) < 2:
        raise ValueError("Need at least 2 clips for J-Cut concatenation.")
    out_video.parent.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_video.parent / "_jcut_tmp"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    norm_clips: list[tuple[Path, float]] = []

    for i, c in enumerate(clips):
        nc = tmp_dir / f"norm_{i:02d}.mp4"
        pr = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "json", str(c)])
        has_a = bool(json.loads(pr.stdout or "{}").get("streams"))
        vf = f"scale={w}:{h}:out_range=tv:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1,fps=30,format=yuv420p"
        if has_a:
            cmd = ["ffmpeg", "-y", "-i", str(c), "-vf", vf, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-ar", "48000", "-ac", "2", "-c:a", "aac", str(nc)]
        else:
            cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000", "-i", str(c),
                   "-map", "1:v:0", "-map", "0:a:0", "-vf", vf, "-shortest", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "aac", str(nc)]
        rn = run(cmd)
        if rn.returncode != 0:
            raise RuntimeError(f"Normalize failed for {c}: {rn.stderr[-300:]}")
        pd = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(nc)])
        dur = float(json.loads(pd.stdout)["format"]["duration"])
        norm_clips.append((nc, dur))

    inputs: list[str] = []
    for nc, _ in norm_clips:
        inputs.extend(["-i", str(nc)])

    v_filters: list[str] = []
    a_filters: list[str] = []
    cur_v = "[0:v]"
    cur_a = "[0:a]"
    offset = 0.0
    for i in range(1, len(norm_clips)):
        prev_dur = norm_clips[i - 1][1]
        overlap = max(0.20, min(0.85, jcut_sec if bridge_mode == "jcut" else jcut_sec * 1.6))
        offset += max(0.2, prev_dur - overlap)
        nxt_v = f"[v{i}]" if i < len(norm_clips) - 1 else "[outv]"
        nxt_a = f"[a{i}]" if i < len(norm_clips) - 1 else "[outa]"
        # J-Cut: visual switches slightly after audio bleed begins; L-Cut: visual cuts early while prior audio tapers smoothly
        v_fade = 0.04 if bridge_mode == "jcut" else 0.02
        c_curves = "c1=tri:c2=tri" if bridge_mode == "jcut" else "c1=exp:c2=tri"
        v_filters.append(f"{cur_v}[{i}:v]xfade=transition=fade:duration={v_fade:.2f}:offset={offset:.3f}{nxt_v}")
        a_filters.append(f"{cur_a}[{i}:a]acrossfade=d={overlap:.3f}:{c_curves}{nxt_a}")
        cur_v = nxt_v
        cur_a = nxt_a

    cmd = [
        "ffmpeg", "-y", *inputs,
        "-filter_complex", ";".join(v_filters + a_filters),
        "-map", "[outv]", "-map", "[outa]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        str(out_video),
    ]
    rm = run(cmd)
    for nc, _ in norm_clips:
        nc.unlink(missing_ok=True)
    if rm.returncode != 0:
        raise RuntimeError(f"J-Cut concat failed: {rm.stderr[-500:]}")
    return {"ok": True, "output": str(out_video), "clips": len(clips), "bridge_sec": jcut_sec, "mode": bridge_mode}


def main() -> int:
    ap = argparse.ArgumentParser(description="Transcript-first rough cut, VAD silence trimmer, & J/L-Cut builder.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    t = sub.add_parser("trim-silence")
    t.add_argument("--input", required=True, type=Path)
    t.add_argument("--output", required=True, type=Path)
    t.add_argument("--margin", default="0.12sec")

    vc = sub.add_parser("vad-cut")
    vc.add_argument("--input", required=True, type=Path)
    vc.add_argument("--output", required=True, type=Path)
    vc.add_argument("--noise-db", type=float, default=-30.0)
    vc.add_argument("--min-silence", type=float, default=0.35)
    vc.add_argument("--pad", type=float, default=0.08)

    rc = sub.add_parser("rough-cut")
    rc.add_argument("--input", required=True, type=Path)
    rc.add_argument("--output", required=True, type=Path)
    rc.add_argument("--words-json", type=Path)
    rc.add_argument("--min-gap", type=float, default=0.40)
    rc.add_argument("--pad", type=float, default=0.12)
    rc.add_argument("--lang", default="ar")

    j = sub.add_parser("jcut")
    j.add_argument("--clips", nargs="+", required=True, type=Path)
    j.add_argument("--output", required=True, type=Path)
    j.add_argument("--jcut-sec", type=float, default=0.22)
    j.add_argument("--mode", choices=["jcut", "lcut"], default="jcut")

    args = ap.parse_args()
    if args.cmd == "trim-silence":
        res = trim_silence(args.input, args.output, args.margin)
    elif args.cmd == "vad-cut":
        res = vad_cut(args.input, args.output, args.noise_db, args.min_silence, args.pad)
    elif args.cmd == "rough-cut":
        res = rough_cut_transcript(args.input, args.output, args.words_json, args.min_gap, args.pad, args.lang)
    else:
        res = jcut_concat(args.clips, args.output, args.jcut_sec, bridge_mode=args.mode)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
