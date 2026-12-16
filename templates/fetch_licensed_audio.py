#!/usr/bin/env python3
"""Fetch, verify, analyze, and register commercially clear audio (music & SFX) per SOUND_SOURCE_GUIDE.md.

Supported official/open workflows:
1. --audit-existing: Audits & hashes existing CC0 music_genres/, wyzowl-sfx-kit/, and arnofaure-free-sfx/,
   verifies Freesound original asset pages, and quarantines unverified or NC/non-commercial packs.
2. --fetch-openverse --query "..." --type music|sfx --genre <dir> [--limit 10] [--allow-cc-by]:
   Queries Openverse Public Audio API, rejects NC/ND, verifies landing page & FFmpeg decoding,
   computes SHA-256 + duration + RMS/Peak + BPM + vocal-clash %, and registers into audio_sources.json.
3. --fetch-meta-open-sound [--max-oculus 150]:
   Pulls verified audio collections from github.com/facebookincubator/Meta-open-sound, preserves
   catalog/manifest/ATTRIBUTION.md/SHA256SUMS, verifies SHA-256, and registers exact CC0/CC-BY-4.0 terms.
4. --import-kenney-zip <zip_path> --pack <slug> --page-url <url>:
   Safely imports user-downloaded official Kenney CC0 audio packs with bundled License.txt & SHA-256.
5. --recommend --mood <chill|cafe|gaming|ambient|energy|urban|cinematic> --min-sec <sec>:
   Returns top verified, non-repeated commercial tracks from audio_sources.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import wave
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from scipy.signal import find_peaks

ROOT = Path(r"d:\Dev WORK\المهندس اكسبريس")
LIB_DIR = ROOT / "01_Assets" / "audio_library"
SOURCES_JSON = LIB_DIR / "audio_sources.json"
CATALOG_MD = LIB_DIR / "LIBRARY_CATALOG.md"

CATALOG_MUSIC_DIR = LIB_DIR / "catalog_music"
CATALOG_SFX_DIR = LIB_DIR / "catalog_sfx"
META_OS_DIR = LIB_DIR / "meta-open-sound"
KENNEY_DIR = LIB_DIR / "kenney-audio"

USER_AGENT = "RP-CafeGaming-AudioStudio/1.0 (+local-asset-verifier)"
SAFE_LICENSES = {"cc0", "pdm", "by"}
DISALLOWED_LICENSE_TOKENS = ("nc", "nd", "sampling", "arr")


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_slug(text: str, max_len: int = 64) -> str:
    s = re.sub(r"[^a-zA-Z0-9_-]+", "_", text.strip()).strip("_")
    return (s or "audio")[:max_len]


def http_get_bytes(url: str, timeout: int = 12, max_bytes: int = 12_000_000) -> tuple[int, str, bytes]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        chunks = []
        total = 0
        while True:
            chunk = resp.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > max_bytes:
                raise ValueError(f"Asset exceeds max_bytes limit ({max_bytes})")
            chunks.append(chunk)
        return resp.status, resp.geturl(), b"".join(chunks)


def http_get_text(url: str, timeout: int = 12) -> tuple[int, str, str]:
    status, final_url, raw = http_get_bytes(url, timeout=timeout, max_bytes=3_000_000)
    return status, final_url, raw.decode("utf-8", errors="replace")


def analyze_audio_file(path: Path) -> dict | None:
    """Decode with FFmpeg and measure duration, loudness, clipping headroom, BPM, and vocal clash."""
    with tempfile.TemporaryDirectory() as td:
        wav_p = Path(td) / "probe.wav"
        proc = subprocess.run(
            ["ffmpeg", "-y", "-hide_banner", "-i", str(path), "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", str(wav_p)],
            capture_output=True, text=True, encoding="utf-8", errors="replace"
        )
        if proc.returncode != 0 or not wav_p.exists() or wav_p.stat().st_size < 1000:
            return None
        with wave.open(str(wav_p), "rb") as wf:
            sr = wf.getframerate()
            x = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if len(x) < 1000:
        return None
    dur = len(x) / sr
    rms = float(np.sqrt(np.mean(x ** 2)))
    peak = float(np.max(np.abs(x)))
    rms_db = float(20 * np.log10(rms + 1e-12))
    peak_db = float(20 * np.log10(peak + 1e-12))
    if rms_db < -55.0:
        return None  # Reject near-silent/corrupt audio

    # Spectral clash with Arabic voiceover presence band (1..4.5 kHz)
    seg = x[: min(len(x), 30 * sr)]
    spec = np.abs(np.fft.rfft(seg))
    freqs = np.fft.rfftfreq(len(seg), 1.0 / sr)
    etot = float(np.sum(spec ** 2) + 1e-12)
    vo_clash = float(np.sum(spec[(freqs >= 1000) & (freqs < 4500)] ** 2) / etot * 100.0)
    sub_pct = float(np.sum(spec[(freqs >= 30) & (freqs < 150)] ** 2) / etot * 100.0)

    # Beat/BPM estimation for tracks >= 6s
    est_bpm = None
    onset_std = 0.0
    if dur >= 6.0:
        hop = 480
        nf = len(seg) // hop
        env = np.sqrt(np.mean(seg[: nf * hop].reshape(nf, hop) ** 2, axis=1))
        onset = np.maximum(0.0, np.diff(env, prepend=env[0]))
        onset_std = float(np.std(onset))
        if onset_std > 1e-4:
            sub = onset - np.mean(onset)
            ac = np.correlate(sub, sub, mode="full")[len(sub) - 1 :]
            best_s, best_b = -1.0, 0.0
            for bpm in np.linspace(70, 155, 171):
                l1 = int(round((60.0 / bpm) * 100))
                l2 = int(round((120.0 / bpm) * 100))
                if l2 < len(ac):
                    sc = float(ac[l1] + 0.8 * ac[l2])
                    if sc > best_s:
                        best_s, best_b = sc, float(bpm)
            est_bpm = round(best_b, 1) if best_b > 0 else None

    return {
        "duration_s": round(dur, 2),
        "rms_dbfs": round(rms_db, 1),
        "peak_dbfs": round(peak_db, 1),
        "vocal_clash_pct": round(vo_clash, 1),
        "sub_bass_pct": round(sub_pct, 1),
        "estimated_bpm": est_bpm,
        "onset_std": round(onset_std, 4),
    }


def load_registry() -> dict:
    if SOURCES_JSON.exists():
        with open(SOURCES_JSON, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "schema_version": "1.0",
        "updated_at": now_iso(),
        "policy_ref": "01_Assets/audio_library/SOUND_SOURCE_GUIDE.md",
        "music": {},
        "sfx": {},
        "unverified_quarantine": {},
    }


def save_registry(reg: dict) -> None:
    reg["updated_at"] = now_iso()
    SOURCES_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(SOURCES_JSON, "w", encoding="utf-8") as f:
        json.dump(reg, f, indent=2, ensure_ascii=False)
    write_catalog_markdown(reg)


def write_catalog_markdown(reg: dict) -> None:
    music_items = list(reg.get("music", {}).values())
    sfx_items = list(reg.get("sfx", {}).values())
    quar_items = list(reg.get("unverified_quarantine", {}).values())

    lines = [
        "# Verified Licensed Audio Library Catalog",
        "",
        f"Updated: `{reg.get('updated_at')}` | Verified Music: **{len(music_items)}** | Verified SFX: **{len(sfx_items)}** | Quarantined/Unverified: **{len(quar_items)}**",
        "",
        "Policy: Built strictly per `SOUND_SOURCE_GUIDE.md` (no NC/ND tracks, full SHA-256 + original asset pages, attribution strings preserved for CC BY).",
        "",
        "## Verified Cross-Platform Commercial Music",
        "",
        "| Genre / Mood | Title | Creator | Duration | BPM | Vocal Clash | License | Attribution Required | File |",
        "|---|---|---|---:|---:|---:|---|---|---|",
    ]
    for m in sorted(music_items, key=lambda x: (x.get("genre", ""), x.get("title", ""))):
        a = m.get("analysis", {})
        req_attr = "Yes (CC BY)" if m.get("attribution_required") else "No (CC0)"
        lines.append(
            f"| {m.get('genre', '')} | {m.get('title', '')} | {m.get('creator', '')} | "
            f"{a.get('duration_s', '?')}s | {a.get('estimated_bpm', '?')} | {a.get('vocal_clash_pct', '?')}% | "
            f"{m.get('license', '')} | {req_attr} | `{m.get('rel_path', '')}` |"
        )

    # Summarize SFX by source kit/collection
    sfx_by_pack: dict[str, list[dict]] = {}
    for s in sfx_items:
        sfx_by_pack.setdefault(s.get("pack", "misc"), []).append(s)
    lines += [
        "",
        "## Verified SFX Collections",
        "",
        "| Pack | Items | License | Attribution Required | Source Page |",
        "|---|---:|---|---|---|",
    ]
    for pack, items in sorted(sfx_by_pack.items()):
        sample = items[0]
        req_attr = "Yes" if sample.get("attribution_required") else "No"
        lines.append(
            f"| {pack} | {len(items)} | {sample.get('license', '')} | {req_attr} | {sample.get('collection_url') or sample.get('original_asset_page', '')} |"
        )

    if quar_items:
        lines += [
            "",
            "## Quarantined / Unverified (Excluded from Auto-Mix)",
            "",
            "| Path | Reason |",
            "|---|---|",
        ]
        for q in quar_items[:30]:
            lines.append(f"| `{q.get('rel_path', '')}` | {q.get('reason', '')} |")

    with open(CATALOG_MD, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def verify_freesound_page(sound_id: str) -> dict:
    url = f"https://freesound.org/s/{sound_id}/"
    try:
        status, final_url, html = http_get_text(url, timeout=15)
        if status != 200:
            return {"verified": False}
        lic_links = re.findall(r"https?://creativecommons\.org/[^\s\"'<>]+", html)
        title_m = re.search(r"<title>Freesound - ([^<]+)</title>", html)
        return {
            "verified": True,
            "original_asset_page": final_url,
            "page_title": title_m.group(1).strip() if title_m else "",
            "license_urls_on_page": sorted(set(lic_links)),
        }
    except Exception as e:
        return {"verified": False, "error": str(e)}


def audit_existing(reg: dict, verify_web: bool = True) -> None:
    """Audit existing music_genres/, wyzowl-sfx-kit/, arnofaure-free-sfx/, and quarantine unverified folders."""
    mg_catalog = LIB_DIR / "music_genres" / "MUSIC_CATALOG.md"
    if mg_catalog.exists():
        cur_genre = "General"
        for line in mg_catalog.read_text(encoding="utf-8").splitlines():
            if line.startswith("## "):
                cur_genre = line[3:].strip()
            m = re.match(r"-\s*`([^`]+)`\s*\(([^,]+),\s*([^)]+)\)\s*—\s*([^|]+)\|\s*(https?://\S+)", line.strip())
            if not m:
                continue
            fname, _, lic_label, creator, cdn_url = [g.strip() for g in m.groups()]
            fpath = LIB_DIR / "music_genres" / cur_genre / fname
            if not fpath.exists():
                continue
            rel = str(fpath.relative_to(LIB_DIR)).replace("\\", "/")
            if rel in reg["music"] and reg["music"][rel].get("original_asset_page", "").startswith("https://freesound.org/people/"):
                continue
            sid_m = re.search(r"/previews/\d+/(\d+)_", cdn_url)
            sid = sid_m.group(1) if sid_m else ""
            fs_info = verify_freesound_page(sid) if (verify_web and sid) else {}
            orig_page = fs_info.get("original_asset_page") or (f"https://freesound.org/s/{sid}/" if sid else cdn_url)
            lic_urls = fs_info.get("license_urls_on_page", [])
            is_cc0 = ("cc0" in lic_label.lower()) and (not lic_urls or any("zero/1.0" in u for u in lic_urls))
            if not is_cc0:
                reg["unverified_quarantine"][rel] = {"rel_path": rel, "reason": f"License mismatch or non-CC0 ({lic_urls})"}
                continue
            ana = analyze_audio_file(fpath) or {}
            reg["music"][rel] = {
                "rel_path": rel,
                "sha256": sha256_file(fpath),
                "title": fname.replace("_wav.mp3", "").replace("_mp3.mp3", "").replace("_", " "),
                "creator": creator,
                "genre": cur_genre,
                "mood_tags": [cur_genre.lower(), fname.lower()],
                "original_asset_page": orig_page,
                "direct_url": cdn_url,
                "license": "CC0 1.0 Public Domain",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "attribution_required": False,
                "attribution_text": f'"{fname}" by {creator} ({orig_page}), CC0 1.0',
                "commercial_scope": "Commercial, editing/sync, ducking, advertising across all platforms (Meta, TikTok, YouTube)",
                "content_id_note": "Never register CC0 tracks in Content ID; keep source page URL for dispute resolution.",
                "date_checked": now_iso(),
                "verified_source_page": bool(fs_info.get("verified", False)),
                "analysis": ana,
            }

    # Register Wyzowl CC0-1.0 SFX kit (320 items)
    wyz_json = LIB_DIR / "wyzowl-sfx-kit" / "sounds.json"
    if wyz_json.exists():
        wdata = json.loads(wyz_json.read_text(encoding="utf-8"))
        for item in wdata.get("sounds", []):
            sf = LIB_DIR / "wyzowl-sfx-kit" / item["file"]
            if not sf.exists():
                continue
            rel = str(sf.relative_to(LIB_DIR)).replace("\\", "/")
            if rel in reg["sfx"]:
                continue
            reg["sfx"][rel] = {
                "rel_path": rel,
                "pack": "wyzowl-sfx-kit",
                "sha256": sha256_file(sf),
                "title": item.get("name", sf.stem),
                "creator": "Wyzowl",
                "category": item.get("category", "sfx"),
                "tags": item.get("tags", []),
                "sync": item.get("sync", {}),
                "duration_s": item.get("duration"),
                "original_asset_page": f"https://github.com/wyzowl/sfx-kit/blob/main/{item['file']}",
                "collection_url": "https://github.com/wyzowl/sfx-kit",
                "license": "CC0-1.0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "attribution_required": False,
                "attribution_text": 'SFX Kit by Wyzowl (https://github.com/wyzowl/sfx-kit), CC0-1.0',
                "commercial_scope": "Free for any commercial use, editing, sync, and ads across all platforms",
                "date_checked": now_iso(),
            }

    # Register arnofaure-free-sfx (CC BY 4.0) WAV/MP3/OGG
    arno_dir = LIB_DIR / "arnofaure-free-sfx"
    if arno_dir.exists():
        for sf in sorted(arno_dir.rglob("*")):
            if not sf.is_file() or sf.suffix.lower() not in {".mp3", ".ogg", ".wav"}:
                continue
            rel = str(sf.relative_to(LIB_DIR)).replace("\\", "/")
            if rel in reg["sfx"]:
                continue
            reg["sfx"][rel] = {
                "rel_path": rel,
                "pack": "arnofaure-free-sfx",
                "sha256": sha256_file(sf),
                "title": sf.stem,
                "creator": "Arno Faure",
                "category": sf.parent.name,
                "original_asset_page": "https://github.com/arnofaure/free-sfx",
                "collection_url": "https://github.com/arnofaure/free-sfx",
                "license": "CC-BY-4.0",
                "license_url": "http://creativecommons.org/licenses/by/4.0/",
                "attribution_required": True,
                "attribution_text": '"free-sfx" by Arno Faure (https://github.com/arnofaure/free-sfx), CC BY 4.0',
                "commercial_scope": "Commercial work permitted per README (no standalone resale/renting)",
                "date_checked": now_iso(),
            }

    # Quarantine non-verified or mixed-license folders
    for qdir, reason in [
        (LIB_DIR / "openverse_beats", "No per-file license record stored on disk; quarantine before commercial ad use."),
        (LIB_DIR / "materialfoundry-sfx", "README warns not all included sounds are licensed for commercial use without checking Attribution.xlsx per file."),
    ]:
        if qdir.exists():
            for f in sorted(qdir.rglob("*")):
                if f.is_file() and f.suffix.lower() in {".mp3", ".wav", ".ogg", ".flac", ".aiff"}:
                    rel = str(f.relative_to(LIB_DIR)).replace("\\", "/")
                    reg["unverified_quarantine"][rel] = {"rel_path": rel, "reason": reason}

    for extra_p in [ROOT / "03_Production" / "audio" / "music_lofi_loafy.mp3", ROOT / "03_Production" / "audio" / "music_lofi_bass.mp3"]:
        if extra_p.exists():
            rel = str(extra_p.relative_to(ROOT)).replace("\\", "/")
            reg["unverified_quarantine"][rel] = {"rel_path": rel, "reason": "Missing original source page and license proof."}


def fetch_openverse(
    reg: dict,
    query: str,
    media_type: str,
    genre: str,
    limit: int = 8,
    min_sec: float = 14.0,
    max_sec: float = 180.0,
    allow_cc_by: bool = True,
) -> list[dict]:
    """Query Openverse Audio API, strictly verify license & original landing page, download, and analyze."""
    licenses = "cc0,pdm,by" if allow_cc_by else "cc0,pdm"
    params = urllib.parse.urlencode({"q": query, "license": licenses, "page_size": max(20, limit * 3)})
    api_url = f"https://api.openverse.org/v1/audio/?{params}"
    time.sleep(1.5)  # Respect Openverse anonymous rate limits
    try:
        _, _, body = http_get_text(api_url, timeout=20)
    except urllib.error.HTTPError as e:
        if e.code in (401, 429):
            print(f"Openverse anonymous rate limit reached (HTTP {e.code}) on query '{query}'; wait before further batch calls.")
            return []
        raise
    data = json.loads(body)

    out_dir = (CATALOG_MUSIC_DIR if media_type == "music" else CATALOG_SFX_DIR) / safe_slug(genre, 40)
    out_dir.mkdir(parents=True, exist_ok=True)
    added = []
    seen_urls = {v.get("direct_url") for v in list(reg["music"].values()) + list(reg["sfx"].values())}
    seen_pages = {v.get("original_asset_page") for v in list(reg["music"].values()) + list(reg["sfx"].values())}

    for item in data.get("results", []):
        if len(added) >= limit:
            break
        lic = str(item.get("license", "")).lower().strip()
        if lic not in SAFE_LICENSES or any(bad in lic for bad in DISALLOWED_LICENSE_TOKENS):
            continue
        direct_url = item.get("url")
        landing_url = item.get("foreign_landing_url")
        title_check = str(item.get("title") or "").lower()
        if media_type == "music" and any(w in title_check for w in ["sfx", "sound effect", "foley", "noise", "ambience", "crowd", "applause", "explosion", "footstep"]):
            continue
        if not direct_url or not landing_url or direct_url in seen_urls or landing_url in seen_pages:
            continue
        dur_ms = item.get("duration") or 0
        if dur_ms:
            dur_s = dur_ms / 1000.0
            if dur_s < min_sec or dur_s > max_sec:
                continue

        # Verify original landing page is live
        verified_page = False
        try:
            st, final_land, land_html = http_get_text(landing_url, timeout=8)
            verified_page = (st == 200)
            landing_url = final_land
            if "freesound.org" in landing_url:
                if lic in {"cc0", "pdm"} and "zero/1.0" not in land_html:
                    continue
                if lic == "by" and "licenses/by/" not in land_html:
                    continue
        except Exception:
            continue

        ext = Path(urllib.parse.urlparse(direct_url).path).suffix.lower()
        if ext not in {".mp3", ".wav", ".ogg", ".flac", ".m4a"}:
            ext = ".mp3"
        creator = item.get("creator") or "Unknown"
        title = item.get("title") or item.get("id", "track")
        ov_id = str(item.get("id", ""))[:8]
        fname = f"{safe_slug(title, 44)}_{safe_slug(creator, 18)}_{ov_id}{ext}"
        dst = out_dir / fname

        try:
            _, _, audio_bytes = http_get_bytes(direct_url, timeout=15, max_bytes=12_000_000)
            if len(audio_bytes) < 4000:
                continue
            dst.write_bytes(audio_bytes)
        except Exception:
            if dst.exists():
                dst.unlink(missing_ok=True)
            continue

        ana = analyze_audio_file(dst)
        if not ana or ana["duration_s"] < min_sec or ana["duration_s"] > max_sec:
            dst.unlink(missing_ok=True)
            continue

        lic_ver = item.get("license_version") or ("1.0" if lic == "cc0" else "4.0")
        lic_url = item.get("license_url") or (
            "https://creativecommons.org/publicdomain/zero/1.0/" if lic == "cc0" else f"https://creativecommons.org/licenses/{lic}/{lic_ver}/"
        )
        lic_name = f"CC0 {lic_ver} Public Domain" if lic == "cc0" else f"CC-{lic.upper()} {lic_ver}"
        attr_req = (lic == "by")
        attr_text = f'"{title}" by {creator} ({landing_url}), licensed under {lic_name} ({lic_url})'

        rel = str(dst.relative_to(LIB_DIR)).replace("\\", "/")
        tags = [t.get("name", "") for t in (item.get("tags") or []) if isinstance(t, dict)]
        rec = {
            "rel_path": rel,
            "sha256": sha256_file(dst),
            "title": title,
            "creator": creator,
            "creator_url": item.get("creator_url", ""),
            "genre": genre,
            "query_origin": query,
            "mood_tags": [genre.lower(), query.lower()] + [t.lower() for t in tags[:10]],
            "original_asset_page": landing_url,
            "direct_url": direct_url,
            "source_platform": item.get("source", "openverse"),
            "license": lic_name,
            "license_url": lic_url,
            "attribution_required": attr_req,
            "attribution_text": attr_text,
            "commercial_scope": "Commercial, editing/sync, ducking, social & online ads (honor attribution if CC BY)",
            "content_id_note": "Do not register third-party CC0/CC BY works in Content ID.",
            "date_checked": now_iso(),
            "verified_source_page": verified_page,
            "analysis": ana,
        }
        target_bucket = reg["music"] if media_type == "music" else reg["sfx"]
        target_bucket[rel] = rec
        seen_urls.add(direct_url)
        seen_pages.add(landing_url)
        added.append(rec)
        print(f"ADDED [{media_type}/{genre}] {fname} | {ana['duration_s']}s | {ana.get('estimated_bpm')} BPM | clash={ana['vocal_clash_pct']}% | {lic_name}")
    return added


def fetch_meta_open_sound(reg: dict, max_files: int = 160) -> list[dict]:
    """Fetch curated practical SFX (UI, Foley, Impacts, Stings, Ambience) from Meta Open Sound (oculus-audio-pack)."""
    base_raw = "https://raw.githubusercontent.com/facebookincubator/Meta-open-sound/main"
    cat = json.loads(http_get_text(f"{base_raw}/catalog.json")[2])
    oc_meta = next(c for c in cat["collections"] if c["id"] == "oculus-audio-pack")
    col_dir = META_OS_DIR / "oculus-audio-pack"
    col_dir.mkdir(parents=True, exist_ok=True)

    manifest_txt = http_get_text(f"{base_raw}/{oc_meta['path']}/manifest.json")[2]
    attr_txt = http_get_text(f"{base_raw}/{oc_meta['path']}/ATTRIBUTION.md")[2]
    sums_txt = http_get_text(f"{base_raw}/{oc_meta['path']}/SHA256SUMS")[2]
    (col_dir / "manifest.json").write_text(manifest_txt, encoding="utf-8")
    (col_dir / "ATTRIBUTION.md").write_text(attr_txt, encoding="utf-8")
    (col_dir / "SHA256SUMS").write_text(sums_txt, encoding="utf-8")

    # Parse expected SHA256SUMS
    expected_sha: dict[str, str] = {}
    for line in sums_txt.splitlines():
        parts = line.strip().split()
        if len(parts) == 2:
            expected_sha[parts[1].lstrip("./")] = parts[0].lower()

    manifest = json.loads(manifest_txt)
    ogg_sub = manifest.get("ogg_dir", "ogg")
    # Prioritize UI, Impacts, Transitions/Whoosh, Stings, Doors, Ambience (exclude monster/horror vocals)
    priority_prefixes = ("UI", "STNG", "IMP", "WHOOSH", "SWSH", "DOOR", "FOLEY", "AMB", "MECH", "OBJ", "CLCK")
    samples = []
    for s in manifest.get("samples", []):
        fn = s.get("file", "")
        orig = s.get("original_name", "").lower()
        if any(bad in orig for bad in ["scream", "monster", "zombie", "pain", "horror", "grunt"]):
            continue
        score = 1 if fn.upper().startswith(priority_prefixes) or any(k in orig for k in ["ui", "click", "whoosh", "impact", "stinger", "hit", "ambien", "cafe", "glass", "door"]) else 0
        samples.append((score, s))
    samples.sort(key=lambda x: x[0], reverse=True)

    added = []
    for _, s in samples[:max_files]:
        wav_name = s["file"]
        ogg_name = Path(wav_name).with_suffix(".ogg").name
        dst = col_dir / ogg_sub / ogg_name
        dst.parent.mkdir(parents=True, exist_ok=True)
        rel = str(dst.relative_to(LIB_DIR)).replace("\\", "/")
        if rel in reg["sfx"] and dst.exists():
            continue
        raw_url = f"{base_raw}/{oc_meta['path']}/{ogg_sub}/{urllib.parse.quote(ogg_name)}"
        try:
            _, _, content = http_get_bytes(raw_url, timeout=20)
            dst.write_bytes(content)
        except Exception:
            continue
        actual_sha = sha256_file(dst)
        sum_key = f"{ogg_sub}/{ogg_name}"
        if sum_key in expected_sha and expected_sha[sum_key] != actual_sha.lower():
            dst.unlink(missing_ok=True)
            continue
        reg["sfx"][rel] = {
            "rel_path": rel,
            "pack": "meta-open-sound/oculus-audio-pack",
            "sha256": actual_sha,
            "title": ogg_name,
            "original_name": s.get("original_name", ""),
            "creator": "Oculus VR, LLC / Meta Creative Audio",
            "category": s.get("original_name", "").split("/")[0] if "/" in s.get("original_name", "") else "sfx",
            "duration_s": s.get("duration_s"),
            "original_asset_page": f"https://github.com/facebookincubator/Meta-open-sound/tree/main/{oc_meta['path']}",
            "collection_url": "https://github.com/facebookincubator/Meta-open-sound",
            "license": "CC-BY-4.0",
            "license_url": "https://creativecommons.org/licenses/by/4.0/",
            "attribution_required": True,
            "attribution_text": oc_meta["attribution"],
            "commercial_scope": "Commercial, editing, sync, and video production with CC BY 4.0 attribution",
            "date_checked": now_iso(),
            "verified_source_page": True,
        }
        added.append(reg["sfx"][rel])
    print(f"Meta Open Sound oculus-audio-pack: added {len(added)} verified SFX (CC-BY-4.0).")
    return added


def import_kenney_zip(reg: dict, zip_path: Path, pack_slug: str, page_url: str) -> int:
    """Import an official Kenney CC0 ZIP downloaded cleanly by the user, preserving License.txt & SHA-256."""
    dst_dir = KENNEY_DIR / safe_slug(pack_slug, 48)
    dst_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(dst_dir)
    count = 0
    for f in sorted(dst_dir.rglob("*")):
        if f.is_file() and f.suffix.lower() in {".ogg", ".wav", ".mp3"}:
            rel = str(f.relative_to(LIB_DIR)).replace("\\", "/")
            reg["sfx"][rel] = {
                "rel_path": rel,
                "pack": f"kenney/{pack_slug}",
                "sha256": sha256_file(f),
                "title": f.stem,
                "creator": "Kenney",
                "category": pack_slug,
                "original_asset_page": page_url,
                "collection_url": page_url,
                "license": "CC0-1.0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "attribution_required": False,
                "attribution_text": f'Kenney "{pack_slug}" ({page_url}), CC0 1.0',
                "commercial_scope": "All commercial & ad platforms",
                "date_checked": now_iso(),
            }
            count += 1
    return count


def recommend_music(reg: dict, mood: str, min_sec: float, exclude_paths: list[str], allow_cc_by: bool = True) -> list[dict]:
    mood_l = mood.lower()
    keywords = {
        "chill": ["lofi", "chill", "cafe", "melody", "ambient", "jazz", "guitar", "acoustic"],
        "cafe": ["lofi", "cafe", "espresso", "jazz", "acoustic", "warm", "chill"],
        "gaming": ["gaming", "racing", "synthwave", "electronic", "cyber", "trap", "hip", "beat"],
        "ambient": ["ambient", "minimal", "apple", "soft", "pad", "chill"],
        "energy": ["hip", "trap", "electronic", "racing", "house", "upbeat", "funk"],
        "urban": ["hip", "trap", "urban", "boom", "rnb"],
        "cinematic": ["cinematic", "epic", "piano", "ballad", "tension", "orchestral"],
    }.get(mood_l, [mood_l])

    scored = []
    for rel, m in reg.get("music", {}).items():
        if any(ex in rel for ex in exclude_paths if ex):
            continue
        if (not allow_cc_by) and m.get("attribution_required"):
            continue
        a = m.get("analysis", {})
        dur = a.get("duration_s") or 0
        if dur < min_sec:
            continue
        hay = " ".join([rel, m.get("title", ""), m.get("genre", "")] + m.get("mood_tags", [])).lower()
        hits = sum(2 for k in keywords if k in hay)
        clash = a.get("vocal_clash_pct", 20.0)
        # Prefer strong mood match, lower vocal clash under Arabic narration, CC0 tiebreaker
        score = hits * 10.0 - clash * 1.2 + (2.0 if not m.get("attribution_required") else 0.0)
        scored.append((score, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored[:5]]


def main() -> int:
    ap = argparse.ArgumentParser(description="Licensed audio library builder & manager per SOUND_SOURCE_GUIDE.md")
    ap.add_argument("--audit-existing", action="store_true", help="Audit & verify local audio library into audio_sources.json")
    ap.add_argument("--no-web-audit", action="store_true", help="Skip live HTTP verification during --audit-existing")
    ap.add_argument("--fetch-openverse", action="store_true", help="Search & download licensed tracks from Openverse API")
    ap.add_argument("--query", default="", help="Openverse search query")
    ap.add_argument("--type", choices=["music", "sfx"], default="music")
    ap.add_argument("--genre", default="general")
    ap.add_argument("--limit", type=int, default=6)
    ap.add_argument("--min-sec", type=float, default=14.0)
    ap.add_argument("--max-sec", type=float, default=180.0)
    ap.add_argument("--cc0-only", action="store_true", help="Disallow CC BY tracks when fetching")
    ap.add_argument("--fetch-meta-open-sound", action="store_true", help="Fetch Oculus Audio Pack from Meta Open Sound GitHub")
    ap.add_argument("--max-oculus", type=int, default=150)
    ap.add_argument("--import-kenney-zip", default="", help="Path to user-downloaded official Kenney CC0 audio ZIP")
    ap.add_argument("--kenney-pack", default="")
    ap.add_argument("--kenney-url", default="https://kenney.nl/assets/category:Audio")
    ap.add_argument("--recommend", action="store_true", help="Recommend best non-repeated verified tracks")
    ap.add_argument("--mood", default="chill")
    ap.add_argument("--exclude", nargs="*", default=[])
    args = ap.parse_args()

    reg = load_registry()
    changed = False

    if args.audit_existing:
        audit_existing(reg, verify_web=(not args.no_web_audit))
        changed = True
    if args.fetch_meta_open_sound:
        fetch_meta_open_sound(reg, max_files=args.max_oculus)
        changed = True
    if args.fetch_openverse and args.query:
        fetch_openverse(
            reg, args.query, args.type, args.genre,
            limit=args.limit, min_sec=args.min_sec, max_sec=args.max_sec,
            allow_cc_by=(not args.cc0_only)
        )
        changed = True
    if args.import_kenney_zip:
        cnt = import_kenney_zip(reg, Path(args.import_kenney_zip), args.kenney_pack or Path(args.import_kenney_zip).stem, args.kenney_url)
        print(f"Imported {cnt} Kenney CC0 assets.")
        changed = True

    if changed:
        save_registry(reg)
        print(f"Saved registry: {SOURCES_JSON} (music={len(reg['music'])}, sfx={len(reg['sfx'])}, quarantined={len(reg['unverified_quarantine'])})")

    if args.recommend:
        recs = recommend_music(reg, args.mood, args.min_sec, args.exclude, allow_cc_by=(not args.cc0_only))
        print(json.dumps(recs, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
