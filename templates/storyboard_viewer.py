#!/usr/bin/env python3
"""Interactive RTL Visual Storyboard Generator (`matt-j-penny/storyboard` adapted for Windows + RP).

Reads a storyboard `lines.json` (plus optional rendered `*.mp4` or clip paths), extracts crisp static
preview frames per scene, validates every line against `CONSTRAINTS.md`, and generates a standalone
RTL Burgundy/Dark interactive HTML review board (`*_storyboard.html`) featuring:
- Per-card Accept / Revise (+ note) / New Idea controls
- Optional Reels UI safe-zone guide toggle (bottom 340px / right 150px)
- 1-click JSON export (`review.json`) ready for Agent 5 revision loops
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
sys.path.insert(0, str(ROOT / "08_Templates"))
from check_constraints import scan_text

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def _extract_frame_b64(src: Path, at_sec: float, tmp_dir: Path, idx: int) -> str:
    tmp_dir.mkdir(parents=True, exist_ok=True)
    frame_jpg = tmp_dir / f"sb_{idx:02d}.jpg"
    if src.suffix.lower() in IMAGE_EXTS:
        cmd = [
            "ffmpeg", "-y", "-i", str(src),
            "-vf", "scale=540:960:flags=lanczos:force_original_aspect_ratio=increase,crop=540:960",
            "-frames:v", "1", "-q:v", "4", str(frame_jpg),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-ss", str(max(0.0, at_sec)), "-i", str(src),
            "-vf", "scale=540:960:flags=lanczos:force_original_aspect_ratio=increase,crop=540:960",
            "-frames:v", "1", "-q:v", "4", str(frame_jpg),
        ]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0 or not frame_jpg.exists():
        return ""
    b64 = base64.b64encode(frame_jpg.read_bytes()).decode("ascii")
    frame_jpg.unlink(missing_ok=True)
    return f"data:image/jpeg;base64,{b64}"


def build_storyboard_html(lines_json: Path, out_html: Path, title: str = "RP Reel Storyboard") -> dict:
    raw = lines_json.read_text(encoding="utf-8-sig")
    findings = scan_text(raw, source=str(lines_json), ext=".json")
    spec = json.loads(raw)
    tmp = out_html.parent / f"_sb_{out_html.stem}"

    cards_data = []
    for idx, item in enumerate(spec, 1):
        cp = Path(item["clip"])
        if not cp.is_absolute():
            cp = ROOT / cp
        img_uri = _extract_frame_b64(cp, float(item.get("clip_start", 0.0)) + 0.3, tmp, idx) if cp.exists() else ""
        cards_data.append({
            "id": f"L{idx}",
            "line": item.get("line", ""),
            "highlight": item.get("highlight", ""),
            "clip": item.get("clip", ""),
            "duration": float(item.get("duration", 2.4)),
            "depth_text": item.get("depth_text", ""),
            "grade": item.get("grade", "rp_warm"),
            "camera": item.get("camera", "steady"),
            "img_uri": img_uri,
        })

    if tmp.exists():
        try:
            tmp.rmdir()
        except OSError:
            pass

    cards_html = []
    for c in cards_data:
        safe_line = html.escape(c["line"])
        kw = html.escape(c["highlight"])
        if kw and kw in safe_line:
            safe_line = safe_line.replace(kw, f'<span class="hl">{kw}</span>', 1)
        tags = [f'{c["duration"]}s', c["grade"], c["camera"]]
        if c["depth_text"]:
            tags.append(f'Depth: {c["depth_text"]}')
        tags_html = " · ".join(html.escape(t) for t in tags)
        cards_html.append(f"""
        <article class="card" data-id="{c['id']}">
          <div class="head"><span class="cid">{c['id']}</span><span class="meta">{tags_html}</span></div>
          <div class="frame">
            {"<img src='" + c['img_uri'] + "' alt='' />" if c['img_uri'] else "<div class='missing'>Missing Clip</div>"}
            <div class="safe-zone">UI Safe Zone Warning</div>
            <div class="cap-preview">{safe_line}</div>
          </div>
          <div class="clip-src" dir="ltr">{html.escape(Path(c['clip']).name)}</div>
          <div class="actions">
            <button type="button" onclick="setVerdict('{c['id']}','accept',this)">اعتماد</button>
            <button type="button" onclick="setVerdict('{c['id']}','revise',this)">تعديل</button>
            <button type="button" onclick="setVerdict('{c['id']}','new_idea',this)">فكرة جديدة</button>
          </div>
          <textarea placeholder="اكتب ملاحظتك هنا لو محتاج تعديل..." oninput="setNote('{c['id']}',this.value)"></textarea>
        </article>""")

    badge_cls = "ok" if not findings else "bad"
    badge_txt = "CONSTRAINTS.md: نظيف (0 مخالفات)" if not findings else f"تحذير CONSTRAINTS: {len(findings)} مخالفات"

    page = f"""<!doctype html>
<html lang="ar" dir="rtl"><head><meta charset="utf-8" />
<title>{html.escape(title)}</title>
<style>
  :root {{ --bg:#11090B; --card:#1A0D10; --burg:#501C20; --hi:#B43443; --txt:#F5EDE4; }}
  * {{ box-sizing:border-box; margin:0; padding:0; font-family:'Segoe UI',Tahoma,sans-serif; }}
  body {{ background:var(--bg); color:var(--txt); padding:24px; }}
  header {{ display:flex; flex-wrap:wrap; gap:14px; justify-content:space-between; align-items:center; padding-bottom:18px; border-bottom:1px solid rgba(255,255,255,0.12); margin-bottom:22px; }}
  h1 {{ font-size:22px; color:#FFF; }}
  .badge {{ padding:6px 12px; border-radius:8px; font-size:13px; font-weight:700; }}
  .badge.ok {{ background:#163822; color:#9FF0BA; }}
  .badge.bad {{ background:#501C20; color:#FFB3BC; }}
  .toolbar {{ display:flex; gap:10px; }}
  .btn {{ background:var(--burg); color:#FFF; border:1px solid var(--hi); padding:9px 16px; border-radius:8px; cursor:pointer; font-weight:700; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(290px,1fr)); gap:18px; }}
  .card {{ background:var(--card); border:1px solid rgba(255,255,255,0.1); border-radius:12px; padding:12px; display:flex; flex-direction:column; gap:10px; }}
  .head {{ display:flex; justify-content:space-between; font-size:12px; color:#CBB8BC; }}
  .cid {{ color:#FFF; font-weight:800; background:var(--burg); padding:2px 8px; border-radius:5px; }}
  .frame {{ position:relative; aspect-ratio:9/16; background:#090506; border-radius:8px; overflow:hidden; }}
  .frame img {{ width:100%; height:100%; object-fit:cover; }}
  .cap-preview {{ position:absolute; bottom:18%; left:10px; right:10px; text-align:center; font-size:17px; font-weight:800; color:#FFF; text-shadow:0 3px 10px #000; pointer-events:none; }}
  .cap-preview .hl {{ color:var(--hi); }}
  .safe-zone {{ display:none; position:absolute; bottom:0; left:0; right:0; height:18%; border-top:2px dashed #B43443; background:rgba(180,52,67,0.18); font-size:11px; color:#FFB3BC; align-items:center; justify-content:center; }}
  body.show-safe .safe-zone {{ display:flex; }}
  .clip-src {{ font-size:11px; color:#A89498; overflow:hidden; text-overflow:ellipsis; white-space:nowrap; }}
  .actions {{ display:flex; gap:6px; }}
  .actions button {{ flex:1; background:#261418; color:#FFF; border:1px solid rgba(255,255,255,0.15); border-radius:6px; padding:7px; cursor:pointer; font-size:12px; font-weight:700; }}
  .actions button.active-accept {{ background:#1B4D2E; border-color:#44B86E; }}
  .actions button.active-revise {{ background:#5E3A12; border-color:#E59A38; }}
  .actions button.active-new_idea {{ background:#501C20; border-color:#B43443; }}
  textarea {{ width:100%; min-height:58px; background:#0F0709; color:#FFF; border:1px solid rgba(255,255,255,0.14); border-radius:6px; padding:8px; font-size:12px; resize:vertical; }}
</style></head>
<body>
<header>
  <div><h1>{html.escape(title)}</h1></div>
  <div class="badge {badge_cls}">{html.escape(badge_txt)}</div>
  <div class="toolbar">
    <button class="btn" type="button" onclick="document.body.classList.toggle('show-safe')">إظهار حدود أمان Reels</button>
    <button class="btn" type="button" onclick="exportReview()">تصدير المراجعة (review.json)</button>
  </div>
</header>
<main class="grid">{''.join(cards_html)}</main>
<script>
const review = {{}};
function setVerdict(id, v, btn) {{
  review[id] = review[id] || {{}};
  review[id].verdict = v;
  const row = btn.parentElement;
  row.querySelectorAll('button').forEach(b => b.className = '');
  btn.className = 'active-' + v;
}}
function setNote(id, txt) {{
  review[id] = review[id] || {{}};
  review[id].note = txt;
}}
function exportReview() {{
  const blob = new Blob([JSON.stringify(review, null, 2)], {{type:'application/json'}});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'review.json';
  a.click();
}}
</script>
</body></html>"""

    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(page, encoding="utf-8")
    return {"ok": True, "storyboard_html": str(out_html), "cards": len(cards_data), "constraint_warnings": len(findings)}


def main() -> int:
    ap = argparse.ArgumentParser(description="Build interactive RTL visual storyboard HTML from lines.json.")
    ap.add_argument("--lines-json", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--title", default="RP Cafe Storyboard Review")
    args = ap.parse_args()
    res = build_storyboard_html(args.lines_json, args.output, args.title)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
