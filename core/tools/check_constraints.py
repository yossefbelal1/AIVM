#!/usr/bin/env python3
"""Automated Quality Gate enforcing Automotive Store CONSTRAINTS.md.

Implements constraint-driven-development checks across:
- `check-text`: Arabic/English copy, JSON storyboards, `.ass` captions, secrets, forbidden colors.
- `audit-brand`: Brand docs (`00_Brand/*.md`) scanned for stale non-negated policy contradictions.
- `check-media`: Rendered MP4 resolution, fps, pixel format, EBU R128 loudness (-14..-16 LUFS), True Peak.

Exit codes:
  0 -> Pass (zero blocking violations)
  1 -> Blocking violations found
  2 -> Usage / missing file / unparseable media error
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

_HERE = Path(__file__).absolute().parent
TEMPLATES_DIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
for _p in (str(TEMPLATES_DIR), str(TEMPLATES_DIR / "reverse_engine")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from brand_context import BrandContext, DEFAULT_BRAND_SLUG, load_brand_context  # noqa: E402
from reverse_engine.audio_crate_digger import is_primitive_banned  # noqa: E402
from reverse_engine.paths import resolve_project_root  # noqa: E402

ROOT = resolve_project_root(__file__)
STORE_INFO = ROOT / "00_Brand" / "store_info.json"

FORBIDDEN_PHRASES = [
    ("empty_boast", r"أجمد\s*مكان|أحسن\s*محل\s*قطع\s*غيار\s*في\s*مصر|أفضل\s*مكان\s*في\s*مصر|أرخص\s*سعر\s*في\s*السوق"),
]

FORBIDDEN_COLORS = [
    ("pure_black", r"#000000\b"),
]

SECRET_PATTERNS = [
    ("secret_token", r"\b(?:sk_live_[A-Za-z0-9]{12,}|EAAG[A-Za-z0-9]{12,}|AIzaSy[A-Za-z0-9_-]{20,}|gsk_[A-Za-z0-9]{16,})\b"),
]

BOX_PATTERNS = [
    ("json_box_flag", r'"(?:box_bg|pill_box|has_box)"\s*:\s*true'),
]

NEGATION_LINE_RE = re.compile(
    r"\b(?:strictly\s+forbidden|strictly\s+avoid|zero|never|avoid|forbidden|banned|exclude)\b|ممنوع|لا\s+تركز|لا\s+تحدد|تجنب",
    flags=re.IGNORECASE,
)

ALLOWED_DIMS = {(1080, 1920), (1080, 1350), (1920, 1080)}


def _hourly_pricing_confirmed(store_info_path: Path | None = None) -> bool:
    """Return True if store_info.json already contains populated hourly prices."""
    p = store_info_path or STORE_INFO
    if not p.exists():
        return False
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return False
    pricing = data.get("pricing") or data.get("prices") or {}
    if isinstance(pricing, dict):
        return any(bool(v) and str(v).lower() not in {"unconfirmed", "unknown", "none", "tbd"} for v in pricing.values())
    return False


def _rules_for_brand(ctx: BrandContext | None) -> tuple[list[tuple[str, str]], list[tuple[str, str]], set[tuple[int, int]], tuple[float, float], float]:
    if ctx is None:
        return FORBIDDEN_PHRASES, FORBIDDEN_COLORS, ALLOWED_DIMS, (-16.5, -13.5), -1.4
    c_cfg = ctx.config.get("constraints", {})
    p_cfg = ctx.config.get("palette", {})
    phrases = [(x["rule"], x["pattern"]) for x in c_cfg.get("forbidden_phrases", [])]
    colors = [(x["rule"], x["pattern"]) for x in p_cfg.get("forbidden_colors", [])]
    dims = {tuple(d) for d in c_cfg.get("allowed_dims", list(ALLOWED_DIMS))}
    lufs = tuple(c_cfg.get("loudness_lufs_range", [-16.5, -13.5]))
    tp = float(c_cfg.get("max_true_peak_dbtp", -1.4))
    return phrases, colors, dims, (float(lufs[0]), float(lufs[1])), tp


def scan_text(
    text: str,
    *,
    source: str = "<text>",
    brand_doc_mode: bool = False,
    ext: str = "",
    ctx: BrandContext | None = None,
) -> list[dict]:
    """Return a list of blocking rule findings for a piece of text."""
    findings: list[dict] = []
    store_p = ctx.store_info if ctx else STORE_INFO
    require_pricing = ctx.config.get("constraints", {}).get("require_confirmed_pricing", True) if ctx else True
    check_unconfirmed_prices = require_pricing and not _hourly_pricing_confirmed(store_p) and not brand_doc_mode
    phrases, colors, _, _, _ = _rules_for_brand(ctx)

    for lineno, line in enumerate(text.splitlines(), start=1):
        low = line.lower()
        if brand_doc_mode and NEGATION_LINE_RE.search(low):
            continue

        for rule_id, pat in phrases + colors + SECRET_PATTERNS + BOX_PATTERNS:
            m = re.search(pat, line, flags=re.IGNORECASE)
            if m:
                findings.append({
                    "rule": rule_id,
                    "source": source,
                    "line": lineno,
                    "match": m.group(0),
                })

        if check_unconfirmed_prices:
            m_price = re.search(r"(?:الساعة\s*(?:بـ|ب|من)?\s*\d+|\b\d+\s*(?:جنيه|ج|egp)\s*(?:/|في|لـ)?\s*(?:الساعة|ساعة|hr|hour))", line, flags=re.IGNORECASE)
            if m_price:
                findings.append({
                    "rule": "unconfirmed_hourly_price",
                    "source": source,
                    "line": lineno,
                    "match": m_price.group(0),
                })

        if ext == ".ass" and line.startswith("Style:"):
            parts = line.split(",")
            # BorderStyle is column index 15 in V4+ Styles Format
            if len(parts) > 15 and parts[15].strip() == "3":
                findings.append({
                    "rule": "ass_borderstyle_box",
                    "source": source,
                    "line": lineno,
                    "match": "BorderStyle=3",
                })

    return findings


def check_text_cmd(file_path: Path | None, raw_text: str | None, ctx: BrandContext | None = None) -> int:
    if file_path is not None:
        if not file_path.exists():
            print(json.dumps({"ok": False, "error": f"File not found: {file_path}"}))
            return 2
        content = file_path.read_text(encoding="utf-8-sig", errors="replace")
        findings = scan_text(content, source=str(file_path), ext=file_path.suffix.lower(), ctx=ctx)
    elif raw_text is not None:
        findings = scan_text(raw_text, source="inline", ctx=ctx)
    else:
        print(json.dumps({"ok": False, "error": "Provide --file or --text"}))
        return 2

    ok = len(findings) == 0
    print(json.dumps({"ok": ok, "brand": ctx.slug if ctx else "rp", "blocking_count": len(findings), "findings": findings}, indent=2, ensure_ascii=False))
    return 0 if ok else 1


def audit_brand_cmd(ctx: BrandContext | None = None) -> int:
    root = ctx.root if ctx else ROOT
    targets = [
        root / "00_Brand" / "brand_guidelines.md",
        root / "00_Brand" / "Creative_Bible.md",
        root / "09_AI_Editor" / "feedback" / "preferences.md",
    ]
    all_findings: list[dict] = []
    checked = []
    for p in targets:
        if p.exists():
            checked.append(str(p.relative_to(root)).replace("\\", "/"))
            all_findings.extend(
                scan_text(p.read_text(encoding="utf-8", errors="replace"), source=str(p), brand_doc_mode=True, ctx=ctx)
            )
    ok = len(all_findings) == 0
    print(json.dumps({
        "ok": ok,
        "brand": ctx.slug if ctx else "rp",
        "checked_files": checked,
        "blocking_count": len(all_findings),
        "findings": all_findings,
    }, indent=2, ensure_ascii=False))
    return 0 if ok else 1


def check_media_cmd(video_path: Path, require_audio_log: bool = False, ctx: BrandContext | None = None, agency_mix: bool = False, allow_silent: bool = False) -> int:
    if not video_path.exists():
        print(json.dumps({"ok": False, "error": f"Video not found: {video_path}"}))
        return 2

    pr = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video_path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if pr.returncode != 0:
        print(json.dumps({"ok": False, "error": pr.stderr[-400:]}))
        return 2

    probe = json.loads(pr.stdout)
    streams = probe.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    findings: list[dict] = []
    is_audio_only = video_path.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac", ".flac"}

    _, _, allowed_dims, lufs_rng, max_tp = _rules_for_brand(ctx)

    if not is_audio_only:
        if not v_stream:
            findings.append({"rule": "missing_video_stream"})
        else:
            w = int(v_stream.get("width", 0))
            h = int(v_stream.get("height", 0))
            if (w, h) not in allowed_dims:
                findings.append({"rule": "invalid_dimensions", "value": f"{w}x{h}"})
            if v_stream.get("pix_fmt") != "yuv420p":
                findings.append({"rule": "invalid_pix_fmt", "value": v_stream.get("pix_fmt")})
            rate_str = str(v_stream.get("r_frame_rate", "0/1"))
            num, den = (rate_str.split("/") + ["1"])[:2]
            fps = float(num) / max(1.0, float(den))
            if not (29.5 <= fps <= 60.5):
                findings.append({"rule": "invalid_fps", "value": round(fps, 2)})

    # Pre-read audio_sources.json if present so --allow-silent / sparse-foley rules can be strictly verified without weakening defaults
    pre_alog = None
    log_candidates = [
        video_path.with_name(f"{video_path.stem}_audio_sources.json"),
        video_path.with_name("audio_sources.json"),
    ]
    existing_log = next((c for c in log_candidates if c.exists()), None)
    if existing_log:
        try:
            pre_alog = json.loads(existing_log.read_text(encoding="utf-8-sig"))
        except Exception:
            pre_alog = None

    is_declared_silent = bool(allow_silent and pre_alog and pre_alog.get("intentional_silent") is True and pre_alog.get("mode") in {"silent_video", "native_audio_sync"})
    is_sparse_foley = bool(agency_mix and pre_alog and pre_alog.get("foley_only_sparse") is True and pre_alog.get("mode") == "native_audio_sync")

    loudness_lufs = None
    true_peak_dbtp = None
    if not a_stream:
        if not is_declared_silent:
            findings.append({"rule": "missing_audio_stream"})
    elif not is_declared_silent:
        eb = subprocess.run(
            ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        # Summary block appears at the bottom of stderr with I: and Peak:
        m_i = re.findall(r"^\s*I:\s*([-\d.]+)\s*LUFS", eb.stderr, flags=re.MULTILINE)
        m_tp = re.findall(r"^\s*Peak:\s*([-\d.]+)\s*dBFS", eb.stderr, flags=re.MULTILINE)
        if m_i:
            loudness_lufs = float(m_i[-1])
            if not is_sparse_foley and not (lufs_rng[0] <= loudness_lufs <= lufs_rng[1]):
                findings.append({"rule": "loudness_out_of_range", "value_lufs": loudness_lufs, "target": f"{lufs_rng[0]}..{lufs_rng[1]}"})
        elif not is_sparse_foley:
            findings.append({"rule": "loudness_parse_failed"})
        if m_tp:
            true_peak_dbtp = float(m_tp[-1])
            if true_peak_dbtp > max_tp:
                findings.append({"rule": "true_peak_too_high", "value_dbtp": true_peak_dbtp, "max": max_tp})

    if require_audio_log:
        if not existing_log:
            findings.append({"rule": "missing_audio_sources_log"})
        else:
            try:
                alog = pre_alog if pre_alog is not None else json.loads(existing_log.read_text(encoding="utf-8-sig"))
                mus = alog.get("music") or {}
                mus_txt = f"{mus.get('rel_path', '')} {mus.get('title', '')}"
                if is_primitive_banned(mus_txt):
                    findings.append({"rule": "primitive_audio_banned", "track": mus_txt.strip()})
                is_agency = bool(agency_mix or alog.get("agency_mix") or alog.get("mode") in {"agency_mix", "native_audio_sync", "silent_video"})
                for sfx_item in (alog.get("sfx_used") or []):
                    rp = str(sfx_item.get("rel_path", "")).lower().replace("\\", "/")
                    if "sfx_pro_transitions" in rp:
                        findings.append({"rule": "banned_synthetic_sfx", "rel_path": sfx_item.get("rel_path")})
                aud = alog.get("sfx_audibility_audit") or {}
                if not is_agency:
                    if aud.get("status") == "FAIL_INAUDIBLE_SFX" or aud.get("failed_cues"):
                        findings.append({"rule": "inaudible_transition_sfx", "failed_cues": aud.get("failed_cues")})
                    for cq in (aud.get("cues") or []):
                        if cq.get("enforced", True) and float(cq.get("sfx_delta_db", 99.0)) < 1.5:
                            if not any(f.get("rule") == "inaudible_transition_sfx" for f in findings):
                                findings.append({"rule": "inaudible_transition_sfx", "cue": cq})
            except Exception:
                findings.append({"rule": "invalid_audio_sources_log"})

    ok = len(findings) == 0
    print(json.dumps({
        "ok": ok,
        "video": str(video_path),
        "loudness_lufs": loudness_lufs,
        "true_peak_dbtp": true_peak_dbtp,
        "blocking_count": len(findings),
        "findings": findings,
    }, indent=2, ensure_ascii=False))
    return 0 if ok else 1


def main() -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--brand", default=None, help=f"Brand slug (default: {DEFAULT_BRAND_SLUG})")

    ap = argparse.ArgumentParser(description="Multi-Brand CONSTRAINTS.md quality gate.")
    ap.add_argument("--brand", dest="top_brand", default=DEFAULT_BRAND_SLUG, help=f"Brand slug (default: {DEFAULT_BRAND_SLUG})")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_txt = sub.add_parser("check-text", parents=[common], help="Scan script/storyboard/ASS text for constraint violations")
    p_txt.add_argument("--file", type=Path)
    p_txt.add_argument("--text", type=str)

    sub.add_parser("audit-brand", parents=[common], help="Audit 00_Brand & feedback docs for stale contradictions")

    p_med = sub.add_parser("check-media", parents=[common], help="Verify video/audio resolution, pixel format, EBU R128 loudness & True Peak")
    p_med.add_argument("--video", required=True, type=Path)
    p_med.add_argument("--require-audio-log", action="store_true")
    p_med.add_argument("--agency-mix", action="store_true", help="Agency OS Cinema Mix gate: allow 0 SFX / Bare Beat & quiet Micro-SFX while strictly banning sfx_pro_transitions/")
    p_med.add_argument("--allow-silent", action="store_true", help="Only allow missing/silent audio when verified by intentional_silent=true in *_audio_sources.json")

    args = ap.parse_args()
    brand_slug = args.brand or args.top_brand or DEFAULT_BRAND_SLUG
    ctx = load_brand_context(brand_slug)

    if args.cmd == "check-text":
        return check_text_cmd(args.file, args.text, ctx=ctx)
    if args.cmd == "audit-brand":
        return audit_brand_cmd(ctx=ctx)
    return check_media_cmd(args.video, args.require_audio_log, ctx=ctx, agency_mix=bool(args.agency_mix), allow_silent=bool(args.allow_silent))


if __name__ == "__main__":
    raise SystemExit(main())
