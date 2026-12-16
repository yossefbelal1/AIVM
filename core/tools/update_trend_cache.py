#!/usr/bin/env python3
"""Weekly Music Trend Cache updater -> 01_Assets/audio_library/TREND_CACHE.md (0 live scraping per video).

Fetches public open chart metadata (Kworb Egypt Spotify charts) once per week (7-day TTL)
and separates Commercial Native-Audio Sync trends from locally licensed ready-to-bake tracks.
Enforces anti-Scott-Buckley monopoly and real measurement transparency.
"""

from __future__ import annotations

import argparse
import html as _html
import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

_HERE = Path(__file__).absolute().parent
TEMPLATES_DIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
RE_DIR = TEMPLATES_DIR / "reverse_engine"
for _p in (str(TEMPLATES_DIR), str(RE_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import paths as P  # type: ignore

ROOT = P.resolve_project_root(__file__)
AUDIO_LIB = ROOT / "01_Assets" / "audio_library"
APPROVED_DIR = AUDIO_LIB / "APPROVED_REAL_SONGS"
CATALOG_JSON = AUDIO_LIB / "UNIFIED_AUDIO_CATALOG.json"
TREND_CACHE_MD = AUDIO_LIB / "TREND_CACHE.md"
KWORB_EG_DAILY = "https://kworb.net/spotify/country/eg_daily.html"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
TTL_SECONDS = 7 * 24 * 3600


def _fetch_kworb_egypt(limit: int = 20) -> tuple[list[dict], str]:
    try:
        req = urllib.request.Request(KWORB_EG_DAILY, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", raw, flags=re.IGNORECASE | re.DOTALL)
        out: list[dict] = []
        for tr in rows:
            tds = re.findall(r"<td[^>]*>(.*?)</td>", tr, flags=re.IGNORECASE | re.DOTALL)
            if len(tds) < 3:
                continue
            rank_txt = re.sub(r"<[^>]+>", "", tds[0]).strip()
            if not rank_txt.isdigit():
                continue
            # Artist & Title sit in 3rd cell on Kworb tables (div class="mp text" with <a>Artist</a> - <a>Track</a>)
            cell = _html.unescape(re.sub(r"<[^>]+>", "", tds[2])).strip()
            if " - " in cell:
                artist, title = cell.split(" - ", 1)
            else:
                artist, title = "Chart Artist", cell
            streams_txt = _html.unescape(re.sub(r"<[^>]+>", "", tds[-1])).strip()
            out.append({
                "rank": int(rank_txt),
                "artist": artist.strip(),
                "title": title.strip(),
                "streams": streams_txt,
                "source": "Kworb Spotify Egypt Daily",
            })
            if len(out) >= limit:
                break
        if out:
            return out, "LIVE_KWORB_EGYPT_OK"
        return [], "KWORB_NO_ROWS_PARSED"
    except Exception as e:
        return [], f"OFFLINE_OR_BLOCKED ({type(e).__name__})"


def _load_local_audio() -> tuple[list[dict], list[dict], list[dict]]:
    approved: list[dict] = []
    if APPROVED_DIR.exists():
        for f in sorted(APPROVED_DIR.iterdir()):
            if f.suffix.lower() in {".mp3", ".wav", ".m4a", ".flac"}:
                approved.append({"file": f.name, "path": str(f), "pool": "APPROVED_REAL_SONGS"})

    local_licensed: list[dict] = []
    local_trending_saved: list[dict] = []
    if CATALOG_JSON.exists():
        data = json.loads(CATALOG_JSON.read_text(encoding="utf-8-sig"))
        for item in data.get("music", []):
            if not item.get("passes_beat_punch_gate"):
                continue
            pool = str(item.get("source_pool", ""))
            raw_title = str(item.get("title", "")).replace("|", "-").strip()
            raw_artist = str(item.get("artist", "")).replace("|", "-").strip()
            if not raw_artist:
                raw_artist = Path(str(item.get("rel_path", ""))).parent.name or "Catalog Creator"
            rec = {
                "title": raw_title,
                "artist": raw_artist,
                "bpm": item.get("bpm"),
                "audiobox_ce": item.get("audiobox_ce"),
                "audiobox_pq": item.get("audiobox_pq"),
                "harmonic_share": item.get("harmonic_share"),
                "start_s": item.get("recommended_window_start_s"),
                "license": item.get("license", ""),
                "rel_path": item.get("rel_path", ""),
                "source_pool": pool,
            }
            if pool == "trending" or "Trending" in str(item.get("license", "")):
                local_trending_saved.append(rec)
            else:
                local_licensed.append(rec)

    # Anti-Scott-Buckley monopoly ordering: diverse non-Scott-Buckley creators first, cap Scott Buckley display weight
    non_sb = [x for x in local_licensed if "scott buckley" not in str(x.get("artist", "")).lower()]
    sb = [x for x in local_licensed if "scott buckley" in str(x.get("artist", "")).lower()]
    balanced_licensed = non_sb + sb[:3]
    return approved, local_trending_saved, balanced_licensed


def update_cache(force: bool = False, max_age_days: int = 7) -> dict:
    AUDIO_LIB.mkdir(parents=True, exist_ok=True)
    if TREND_CACHE_MD.exists() and not force:
        age_s = time.time() - TREND_CACHE_MD.stat().st_mtime
        if age_s < max_age_days * 86400:
            return {
                "status": "FRESH_CACHE_SKIPPED",
                "cache_path": str(TREND_CACHE_MD),
                "age_hours": round(age_s / 3600.0, 2),
            }

    kworb_tracks, kworb_status = _fetch_kworb_egypt(limit=18)
    approved, local_trending_saved, balanced_licensed = _load_local_audio()
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# الكاش الأسبوعي للترندات والموسيقى (`TREND_CACHE.md`)",
        "",
        f"- **آخر تحديث:** `{now_str}` (صالح لمدة `7` أيام — **ممنوع السكرابينج الحي قبل كل فيديو**؛ يُحدَّث أسبوعياً أو عند الطلب عبر `python 08_Templates/update_trend_cache.py --force`).",
        f"- **حالة مصدر الترند المفتوح (`Kworb Egypt`):** `{kworb_status}`",
        "",
        "> **قاعدة النزاهة الصوتية (`Agency OS v2.0`):** ممنوع الاعتماد الحصري على `Scott Buckley`، وممنوع الادعاء بأن الذكاء الاصطناعي «سمع» أي ملف MP3 بدون تحليل قياسي فعلي (`Demucs / Audiobox / Beat-This`) وموافقة أذن المستخدم.",
        "",
        "---",
        "",
        "## القسم (أ): تراكات الترند التجارية لوضع `Native-Audio Sync` فقط (`0%` حقوق ملكية)",
        "> ⚠️ **تنبيه حظر الدمج المباشر:** هذه الأغاني للاستخدام مع وضع **`--native-audio-sync`** (تقطيع الصورة على BPM + تصدير `VO / Foley` أو صامت + بطاقة المزامنة، ثم اختيار الأغنية من داخل تيك توك/إنستجرام). لا تدمج ملفات تجارية محمية مباشرة في الرندر دون موافقة صريحة.",
        "",
    ]

    if kworb_tracks:
        lines.append("| الترتيب | التراك | الفنان | المصدر المفتوح | المشاهدات / ملاحظة |")
        lines.append("|---|---|---|---|---|")
        for row in kworb_tracks:
            lines.append(f"| #{row['rank']} | {row['title']} | {row['artist']} | {row['source']} | `{row['streams']}` |")
    else:
        lines.append("*(لم يتوفر جلب مباشر الآن — استخدم التراكات المحفوظة في مجلد `APPROVED_REAL_SONGS/` أو حدّث عند توفر اتصال.)*")

    lines.extend([
        "",
        "### تراكات ترند محلية مفحوصة قياسياً (`03_Production/audio/trending/` & `APPROVED_REAL_SONGS/`)",
        "| الاسم / الملف | الفنان / المصدر | `BPM` | `CE` | `PQ` | المسار |",
        "|---|---|---|---|---|---|",
    ])
    for ap_item in approved:
        lines.append(f"| `{ap_item['file']}` | `APPROVED_REAL_SONGS` | يُفحص عند الدمج | — | — | `01_Assets/audio_library/APPROVED_REAL_SONGS/{ap_item['file']}` |")
    for tr_item in local_trending_saved:
        lines.append(
            f"| {tr_item['title']} | {tr_item['artist']} | `{tr_item['bpm']}` | `{tr_item['audiobox_ce']}` | `{tr_item['audiobox_pq']}` | `{tr_item['rel_path']}` |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## القسم (ب): المكتبة المجانية المرخّصة الجاهزة للدمج المباشر (`Ready to Bake` — بدون احتكار فنان واحد)",
        "| التراك | الفنان (متنوّع) | الرخصة | `BPM` | `Harmonic` | `CE` | نقطة البداية (ث) | المسار |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for lic_item in balanced_licensed:
        lines.append(
            f"| {lic_item['title']} | {lic_item['artist']} | {lic_item['license']} | `{lic_item['bpm']}` | `{lic_item['harmonic_share']}` | `{lic_item['audiobox_ce']}` | `{lic_item['start_s']}` | `{lic_item['rel_path']}` |"
        )

    TREND_CACHE_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return {
        "status": "UPDATED",
        "cache_path": str(TREND_CACHE_MD),
        "kworb_status": kworb_status,
        "kworb_count": len(kworb_tracks),
        "approved_count": len(approved),
        "local_trending_count": len(local_trending_saved),
        "licensed_count": len(balanced_licensed),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Update weekly music TREND_CACHE.md from public charts & local catalog.")
    ap.add_argument("--force", action="store_true", help="Force refresh even if cache is newer than 7 days")
    ap.add_argument("--max-age-days", type=int, default=7, help="TTL in days (default: 7)")
    args = ap.parse_args()
    res = update_cache(force=bool(args.force), max_age_days=max(1, args.max_age_days))
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
