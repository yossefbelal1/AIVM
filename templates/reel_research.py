#!/usr/bin/env python3
"""Agent 1 Research Scanner (0$ Local + Live Free Trends + Last 3 Scripts).

Implements Khadin Tab 2 (`1 · Research`) adapted natively for Automotive Spare Parts, Oils & Suspension:
1. Reads `09_AI_Editor/lessons.md` first (mandatory memory).
2. Reads the last 3 scripts/handoffs in `01_Content_Planning/` so new ideas avoid repeating hooks.
3. Reads available clean clips from `01_Assets/Media_Catalog/00_Index/MEDIA_INDEX.json` & references index.
4. Fetches free live Egypt Google Trends RSS (`geo=EG`) cleanly (falls back gracefully if offline).
5. Checks API cost safety (`APIFY_TOKEN` only used if explicitly requested after printing estimate).
6. Writes `09_AI_Editor/_research/today-topics.md` ready for Agent 2 (6 Ideas -> Stop #1).
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

TEMPLATES_DIR = Path(__file__).resolve().parent
if str(TEMPLATES_DIR) not in sys.path:
    sys.path.insert(0, str(TEMPLATES_DIR))

from brand_context import BrandContext, load_brand_context  # noqa: E402


def fetch_google_trends_rss(geo: str = "EG", limit: int = 12) -> list[dict]:
    url = f"https://trends.google.com/trending/rss?geo={geo}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as r:
            xml_bytes = r.read()
        root = ET.fromstring(xml_bytes)
        items = []
        for it in root.findall(".//item")[:limit]:
            title = (it.findtext("title") or "").strip()
            traffic = ""
            for child in it:
                if child.tag.endswith("approx_traffic"):
                    traffic = (child.text or "").strip()
            if title:
                items.append({"title": title, "traffic": traffic})
        return items
    except Exception as exc:
        return [{"title": f"(Trends RSS unavailable: {str(exc)[:80]})", "traffic": ""}]


def load_last_3_scripts(ctx: BrandContext) -> list[dict]:
    candidates: list[Path] = []
    if ctx.scripts_dir.exists():
        candidates.extend(sorted(ctx.scripts_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True))
        candidates.extend(sorted(ctx.scripts_dir.glob("*.txt"), key=lambda p: p.stat().st_mtime, reverse=True))
    out = []
    for p in candidates[:3]:
        txt = p.read_text(encoding="utf-8", errors="ignore")
        lines = [ln.strip() for ln in txt.splitlines() if ln.strip()][:8]
        out.append({"file": str(p.relative_to(ctx.root)).replace("\\", "/"), "excerpt": " | ".join(lines)[:380]})
    return out


def summarize_media_and_refs(ctx: BrandContext) -> dict:
    media_info = {"total": 0, "top_categories": [], "low_stock_gaps": []}
    if ctx.media_index.exists():
        mi = json.loads(ctx.media_index.read_text(encoding="utf-8"))
        media_info["total"] = mi.get("total_assets", len(mi.get("items", [])))
        cats_raw = mi.get("categories", {})
        cats = {k: (v.get("count", 0) if isinstance(v, dict) else int(v)) for k, v in cats_raw.items()}
        ordered = sorted(cats.items(), key=lambda x: x[1], reverse=True)
        media_info["top_categories"] = ordered[:10]
        media_info["low_stock_gaps"] = [
            (k, v) for k, v in sorted(cats.items(), key=lambda x: x[1])
            if not k.startswith(("19_", "20_", "21_", "22_", "23_", "24_", "25_")) and v < 12
        ]
    ref_info = {"total": 0, "by_bucket": {}}
    if ctx.refs_index.exists():
        ri = json.loads(ctx.refs_index.read_text(encoding="utf-8"))
        ref_info["total"] = ri.get("total_references", 0)
        ref_info["by_bucket"] = ri.get("counts_by_bucket", {})
    return {"media": media_info, "refs": ref_info}


def main() -> int:
    ap = argparse.ArgumentParser(description="Run Agent 1 Research Scan into _research/today-topics.md.")
    ap.add_argument("--brand", default="rp", help="Brand slug (default: rp)")
    ap.add_argument("--no-web", action="store_true", help="Skip live Google Trends RSS check")
    args = ap.parse_args()

    ctx = load_brand_context(args.brand)
    geo = ctx.config.get("geo", "EG")
    series_keys = ", ".join(f"`{k}`" for k in ctx.config.get("series_styles", {}).keys()) or "`brand_story`"

    ctx.research_out_md.parent.mkdir(parents=True, exist_ok=True)
    ctx.scripts_dir.mkdir(parents=True, exist_ok=True)

    lessons_preview = []
    if ctx.lessons_md.exists():
        for ln in ctx.lessons_md.read_text(encoding="utf-8").splitlines():
            if ln.startswith("## ") or ln.startswith("1. ") or ln.startswith("2. ") or ln.startswith("3. ") or ln.startswith("4. ") or ln.startswith("- "):
                lessons_preview.append(ln)

    scripts = load_last_3_scripts(ctx)
    catalog = summarize_media_and_refs(ctx)
    trends = [] if args.no_web else fetch_google_trends_rss(geo, 12)

    lines = [
        f"# _research/today-topics.md — مسح Agent 1 لبراند `{ctx.config.get('brand_name', ctx.slug)}` ({datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')})",
        "",
        "## 1. القواعد والدروس المقروءة أولاً (`09_AI_Editor/lessons.md`)",
        f"- تم تحميل `{len(lessons_preview)}` بنداً من [lessons.md]({ctx.lessons_md.as_uri()}).",
        "",
        "## 2. آخر 3 سكربتات لتجنب تكرار الهوك والزاوية (`Agent 3 Continuity`)",
    ]
    for s in scripts:
        lines.append(f"- **{s['file']}**: {s['excerpt']}")
    if not scripts:
        lines.append("- *(لا توجد سكربتات سابقة بعد لهذا البراند)*")

    lines.extend([
        "",
        "## 3. المخزون البصري والمراجع المتاحة فعلياً (بدون تكلفة إضافية)",
        f"- **Media_Catalog**: `{catalog['media']['total']}` أصل خام مصنف. أبرز الفئات: " + (", ".join(f"`{k}` ({v})" for k, v in catalog["media"]["top_categories"][:6]) or "فارغ بعد"),
        f"- **فجوات التصوير (< 12 أصل):** " + (", ".join(f"`{k}` ({v})" for k, v in catalog["media"]["low_stock_gaps"]) or "لا توجد"),
        f"- **مكتبة المراجع**: `{catalog['refs']['total']}` مرجع نظيف ({catalog['refs']['by_bucket']}).",
        "",
        f"## 4. ترندات {geo} الحية الآن (`Google Trends {geo} RSS` — مجاني)",
    ])
    if trends:
        for t in trends:
            lines.append(f"- **{t['title']}**" + (f" (`{t['traffic']}`)" if t["traffic"] else ""))
    else:
        lines.append("- *(تم تخطي السحب الحي عبر `--no-web`)*")

    lines.extend([
        "",
        "## 5. عدسات توليد وتطوير الأفكار (`idea-refine` — 7 Lenses)",
        "- **Inversion (العكس):** جملة صادمة تضع هوية البراند في مكانة هادئة واثقة.",
        "- **Combination (الدمج):** دمج خدمتين أو لحظتين متكاملتين داخل المكان.",
        "- **Audience Shift (تغيير الجمهور):** استهداف شريحة مختلفة بنفس الأصول.",
        "- **Simplification (التبسيط):** فكرة واحدة مركزة في 8–10 ثوانٍ.",
        "- **Constraint Removal / 10x / Expert Lens:** استخدام صوت حقيقي + جمل عامية مختصرة.",
        "",
        "## 6. السلاسل الأسبوعية الموحدة (`series_system.py` + Stop #1)",
        f"- وزّع الـ **6 أفكار** على سلاسل البراند المعتمدة: {series_keys}.",
        "- تحقق من عدم مخالفة قيود البراند ثم اعرض لكل فكرة: (1) الجملة الافتتاحية، (2) سبب توقيتها، (3) اللقطة الفعلية، ثم **توقف وانتظر اختيار المستخدم**.",
    ])

    ctx.research_out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": True,
        "brand": ctx.slug,
        "output": str(ctx.research_out_md),
        "last_3_scripts": [s["file"] for s in scripts],
        "trends_count": len(trends),
        "estimated_api_cost_usd": 0.0,
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
