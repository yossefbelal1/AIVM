#!/usr/bin/env python3
"""v6.0 Layer-1 Autonomous Crate-Digger & BEAT_PUNCH_GATE (`audio_crate_digger.py`).

Scans all project audio libraries (`03_Production/audio/`, `01_Assets/audio_library/`,
`audio_sources.json`, `CURATED_MUSIC_TASTE.json`, `trending_sources.json`), bans primitive/robotic
loops (`PRIMITIVE_AUDIO_BAN`), catalogs 494+ licensed SFX with exact duration/sync metadata,
and runs `Beat This!` + `Demucs (htdemucs)` inside ephemeral isolated subprocesses (`resource_governor`)
to score every track with `drum_punch_score`, `bpm`, and `drop_contrast` into `UNIFIED_AUDIO_CATALOG.json`.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

RE_DIR = Path(__file__).absolute().parent
TEMPLATES_DIR = RE_DIR.parent
for _p in (str(RE_DIR), str(TEMPLATES_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from paths import resolve_project_root  # noqa: E402
import resource_governor  # noqa: E402

ROOT = resolve_project_root(__file__)

AUDIO_LIB = ROOT / "01_Assets" / "audio_library"
PROD_AUDIO = ROOT / "03_Production" / "audio"
SOURCES_JSON = AUDIO_LIB / "audio_sources.json"
TASTE_JSON = AUDIO_LIB / "CURATED_MUSIC_TASTE.json"
DEFAULT_OUT = AUDIO_LIB / "UNIFIED_AUDIO_CATALOG.json"

HARD_LOOP_BAN_RE = re.compile(
    r"drums[_\s-]*funk[_\s-]*groove|funk[_\s-]*groove|drum[_\s-]*loop|beat[_\s-]*loop|"
    r"percussion[_\s-]*loop|(?:\b|_)\d{2,3}\s*bpm\s*-|drumbeats|lofi[_\s-]*loop|lofi[_\s-]*beat|"
    r"guitar[_\s-]*loop|keyboard[_\s-]*pack|electronic[_\s-]*loop|synth[_\s-]*loop|"
    r"ambient[_\s-]*loop|writing[_\s-]*chalk|"
    r"arcade[_\s-]*ambience|arcade[_\s-]*aroma|bop[_\s-]*it|some[_\s-]*game[_\s-]*music|"
    r"noisy[_\s-]*minimal[_\s-]*techno|weird[_\s-]*minimal[_\s-]*techno|"
    r"wah[_\s-]*wah[_\s-]*wah|i[_\s-]*am[_\s-]*a[_\s-]*robot|metalic[_\s-]*drone|"
    r"labyrinth[_\s-]*of[_\s-]*spider|space[_\s-]*ambient[_\s-]*music[_\s-]*fragment|"
    r"\bdespair\b|pretty[_\s-]*pluck|ambient[_\s-]*echo[_\s-]*7|chiptune|8bit",
    flags=re.IGNORECASE,
)
PRIMITIVE_AUDIO_BAN_RE = HARD_LOOP_BAN_RE

QUARANTINE_DIRS = ("openverse_beats", "materialfoundry-sfx", "unverified_quarantine")


def is_hard_loop_banned(text: str) -> bool:
    return bool(HARD_LOOP_BAN_RE.search(text or ""))


def is_primitive_banned(text: str) -> bool:
    return is_hard_loop_banned(text)


def _probe_duration_s(path: Path) -> float:
    try:
        r = resource_governor.run_governed_subprocess(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
            cooldown_s=0.0,
        )
        if r.returncode == 0:
            return float((json.loads(r.stdout).get("format") or {}).get("duration") or 0.0)
    except Exception:
        pass
    return 0.0


def _classify_sfx(rel_l: str, cat_l: str, tags_l: str) -> str:
    hay = f"{rel_l} {cat_l} {tags_l}"
    if "riser" in hay:
        return "riser"
    if any(k in hay for k in ("boom", "sub", "impact", "thud", "hit")):
        return "boom"
    if any(k in hay for k in ("swish", "zip", "swipe")):
        return "swish"
    if "whoosh" in hay:
        return "whoosh"
    if any(k in hay for k in ("shutter", "camera", "pop")):
        return "pop"
    if any(k in hay for k in ("glitch", "strobe", "electric", "digital", "zap")):
        return "glitch"
    if any(k in hay for k in ("click", "interface", "ui", "tick", "tap")):
        return "click"
    if any(k in hay for k in ("air", "swell", "crackle", "wind", "sparkle", "chime")):
        return "swell"
    return "foley"


def _scan_sfx_catalog() -> list[dict[str, Any]]:
    """Index all verified non-quarantined SFX across audio_sources.json + Wyzowl sync metadata."""
    reg = json.loads(SOURCES_JSON.read_text(encoding="utf-8-sig")) if SOURCES_JSON.exists() else {}
    wyz_p = AUDIO_LIB / "wyzowl-sfx-kit" / "sounds.json"
    wyz_sync: dict[str, dict[str, Any]] = {}
    if wyz_p.exists():
        wdata = json.loads(wyz_p.read_text(encoding="utf-8-sig"))
        for s in wdata.get("sounds", []):
            wyz_sync[f"wyzowl-sfx-kit/{s['file']}"] = s

    sfx_list: list[dict[str, Any]] = []
    seen_rel: set[str] = set()

    # 0. Studio Pro Transition SFX Pack (priority = -1, guaranteed punchy -1dBFS 48kHz stereo)
    pro_manifest = AUDIO_LIB / "sfx_pro_transitions" / "sfx_pro_manifest.json"
    if pro_manifest.exists():
        try:
            for item in json.loads(pro_manifest.read_text(encoding="utf-8-sig")):
                rel_n = str(item.get("rel_path") or "").replace("\\", "/")
                abs_p = AUDIO_LIB / rel_n
                if not rel_n or not abs_p.exists() or rel_n in seen_rel:
                    continue
                sfx_list.append({
                    "id": hashlib.md5(rel_n.encode("utf-8")).hexdigest()[:10],
                    "rel_path": rel_n,
                    "abs_path": str(abs_p.resolve()).replace("\\", "/"),
                    "category": str(item.get("category") or "whoosh"),
                    "duration_ms": int(item.get("duration_ms") or 240),
                    "sync_at_s": round(float(item.get("sync_at_s") or 0.0), 3),
                    "license": str(item.get("license") or "CC0-1.0"),
                    "url": str(item.get("url") or "https://github.com/wyzowl/sfx-kit"),
                    "tags": ["pro_transition", str(item.get("category") or "whoosh")],
                    "priority": -1,
                })
                seen_rel.add(rel_n)
        except Exception:
            pass

    for rel, meta in sorted((reg.get("sfx") or {}).items()):
        if not isinstance(meta, dict):
            continue
        rel_n = rel.replace("\\", "/")
        if rel_n in seen_rel or "writing-chalk" in rel_n.lower():
            continue
        if meta.get("status") == "quarantined" or any(q in rel_n.lower() for q in QUARANTINE_DIRS):
            continue
        abs_p = Path(meta.get("abs_path") or (AUDIO_LIB / rel_n))
        if not abs_p.exists():
            continue
        wmeta = wyz_sync.get(rel_n) or {}
        dur_s = float((meta.get("analysis") or {}).get("duration_s") or wmeta.get("duration") or 0.0)
        if dur_s <= 0.0:
            dur_s = _probe_duration_s(abs_p)
        sync_at = float((wmeta.get("sync") or {}).get("at", 0.0))
        cat = _classify_sfx(rel_n.lower(), str(meta.get("category", "")).lower(), " ".join(meta.get("tags") or []).lower())
        sfx_list.append({
            "id": hashlib.md5(rel_n.encode("utf-8")).hexdigest()[:10],
            "rel_path": rel_n,
            "abs_path": str(abs_p).replace("\\", "/"),
            "category": cat,
            "duration_ms": int(round(max(0.05, dur_s) * 1000.0)),
            "sync_at_s": round(sync_at, 3),
            "license": meta.get("license", "CC0-1.0"),
            "url": meta.get("original_asset_page") or "https://github.com/wyzowl/sfx-kit",
            "tags": list(meta.get("tags") or []),
            "priority": 0 if "wyzowl-sfx-kit" in rel_n else 1,
        })
        seen_rel.add(rel_n)

    # Also catch any extra non-quarantined SFX files in catalog_sfx/ or arnofaure-free-sfx/
    for sub in ("wyzowl-sfx-kit", "arnofaure-free-sfx", "catalog_sfx", "meta-open-sound"):
        sd = AUDIO_LIB / sub
        if not sd.exists():
            continue
        for fp in sorted(sd.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() not in (".wav", ".mp3", ".ogg", ".flac"):
                continue
            rel_n = fp.relative_to(AUDIO_LIB).as_posix()
            if rel_n in seen_rel or "writing-chalk" in rel_n.lower() or any(q in rel_n.lower() for q in QUARANTINE_DIRS):
                continue
            dur_s = _probe_duration_s(fp)
            cat = _classify_sfx(rel_n.lower(), sub.lower(), "")
            sfx_list.append({
                "id": hashlib.md5(rel_n.encode("utf-8")).hexdigest()[:10],
                "rel_path": rel_n,
                "abs_path": str(fp).replace("\\", "/"),
                "category": cat,
                "duration_ms": int(round(max(0.08, dur_s) * 1000.0)),
                "sync_at_s": 0.0,
                "license": "CC0-1.0",
                "url": "local_verified_audio_library",
                "tags": [sub],
                "priority": 1,
            })
            seen_rel.add(rel_n)

    sfx_list.sort(key=lambda x: (x["priority"], x["category"], x["duration_ms"], x["rel_path"]))
    return sfx_list


def _collect_music_candidates() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Collect trending + curated/library tracks, separating PRIMITIVE_AUDIO_BAN right away."""
    taste = json.loads(TASTE_JSON.read_text(encoding="utf-8-sig")) if TASTE_JSON.exists() else {}
    avoid_set = {x.replace("\\", "/") for x in (taste.get("avoid_for_reels") or [])}
    taste_map = {t["rel_path"].replace("\\", "/"): t for t in (taste.get("approved_tracks") or [])}

    reg = json.loads(SOURCES_JSON.read_text(encoding="utf-8-sig")) if SOURCES_JSON.exists() else {}
    music_map = reg.get("music") or {}

    trending_src = PROD_AUDIO / "trending" / "trending_sources.json"
    tr_meta_map: dict[str, dict[str, Any]] = {}
    if trending_src.exists():
        for it in json.loads(trending_src.read_text(encoding="utf-8-sig")):
            if it.get("file"):
                tr_meta_map[it["file"]] = it

    candidates: list[dict[str, Any]] = []
    banned: list[dict[str, Any]] = []
    seen_abs: set[str] = set()
    seen_sids: set[str] = set()
    _temp_name_re = re.compile(r"(?:^_|arranged_music|song_window|mix_pre|out_trimmed|bed_ducked|vo_clean|_ref_song|ig_nativeaudio|ducked_bedonly|^video\d*ad|^(?:drums|bass|other|vocals|sfx|vo)$)", flags=re.IGNORECASE)

    # 1. Scan 03_Production/audio/** (trending & imported real songs; exclude temp/stem artifacts)
    if PROD_AUDIO.exists():
        for fp in sorted(PROD_AUDIO.rglob("*")):
            if not fp.is_file() or fp.suffix.lower() not in (".mp3", ".wav", ".flac", ".ogg", ".m4a"):
                continue
            rel_pa = fp.relative_to(PROD_AUDIO).as_posix()
            if any(part.startswith("_") or part.lower() == "stems" for part in Path(rel_pa).parts[:-1]):
                continue
            if _temp_name_re.search(fp.stem):
                continue
            if any(q in fp.as_posix().lower() for q in QUARANTINE_DIRS):
                continue
            abs_s = str(fp.resolve()).replace("\\", "/")
            sid = f"trend_{fp.stem}"
            if abs_s in seen_abs or sid in seen_sids:
                continue
            seen_abs.add(abs_s)
            seen_sids.add(sid)
            tm = tr_meta_map.get(fp.name) or {}
            title = str(tm.get("title") or fp.stem)
            if is_hard_loop_banned(f"{fp.name} {title}"):
                banned.append({"rel_path": fp.name, "title": title, "reason": "HARD_LOOP_BAN"})
                continue
            dur_s = float(tm.get("duration") or _probe_duration_s(fp))
            if dur_s < 12.0:
                continue
            candidates.append({
                "song_id": f"trend_{fp.stem}",
                "source_pool": "trending",
                "rel_path": fp.relative_to(ROOT).as_posix(),
                "abs_path": abs_s,
                "title": title,
                "artist": tm.get("artist", "Trending Audio"),
                "genre": tm.get("genre", "Electronic/House"),
                "vibe": "TRENDING_BEAT",
                "license": "Trending Social Audio (Credit Artist)" if tm else "Local Beat Track",
                "attribution_required": bool(tm),
                "url": tm.get("url", ""),
                "duration_s": round(dur_s, 2),
                "mtime": int(fp.stat().st_mtime),
            })

    # 2. Scan verified non-quarantined audio_library music
    for rel, meta in sorted(music_map.items()):
        if not isinstance(meta, dict):
            continue
        rel_n = rel.replace("\\", "/")
        if any(q in rel_n.lower() for q in QUARANTINE_DIRS):
            continue
        abs_p = Path(meta.get("abs_path") or (AUDIO_LIB / rel_n))
        if not abs_p.exists():
            continue
        abs_s = str(abs_p.resolve()).replace("\\", "/")
        if abs_s in seen_abs:
            continue
        seen_abs.add(abs_s)
        title = str(meta.get("title") or abs_p.stem)
        if rel_n in avoid_set or is_hard_loop_banned(f"{rel_n} {title}"):
            banned.append({"rel_path": rel_n, "title": title, "reason": "HARD_LOOP_BAN"})
            continue
        dur_s = float((meta.get("analysis") or {}).get("duration_s") or _probe_duration_s(abs_p))
        if dur_s < 12.0:
            continue
        tinfo = taste_map.get(rel_n) or {}
        candidates.append({
            "song_id": f"lib_{hashlib.md5(rel_n.encode('utf-8')).hexdigest()[:10]}",
            "source_pool": "audio_library",
            "rel_path": rel_n,
            "abs_path": abs_s,
            "title": title,
            "artist": meta.get("artist", ""),
            "genre": meta.get("genre", ""),
            "vibe": tinfo.get("vibe", "MODERN_BEAT"),
            "taste_score": float(tinfo.get("taste_score", 0.75)),
            "license": meta.get("license", "CC-BY 4.0"),
            "attribution_required": bool(meta.get("attribution_required", True)),
            "url": meta.get("original_asset_page", ""),
            "duration_s": round(dur_s, 2),
            "mtime": int(abs_p.stat().st_mtime),
        })

    return candidates, banned


def _fast_dsp_prescreen(abs_path: Path) -> dict[str, Any]:
    """Phase A (0 VRAM, ~0.2s/track): reject ambient pads/drones before loading Demucs/Beat This!."""
    import librosa

    y, sr = librosa.load(str(abs_path), sr=22050, mono=True, duration=36.0)
    if len(y) < sr * 8:
        return {"fast_ok": False, "fast_flux": 0.0, "est_bpm": 0.0, "low_ratio": 0.0}
    onset = librosa.onset.onset_strength(y=y, sr=sr)
    flux = float(np.percentile(onset, 90) - np.percentile(onset, 20)) / max(1e-5, float(np.mean(onset) + 1e-5))
    tempo, _ = librosa.beat.beat_track(onset_envelope=onset, sr=sr)
    bpm = float(np.asarray(tempo).reshape(-1)[0]) if np.size(tempo) else 0.0
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    freqs = librosa.fft_frequencies(sr=sr, n_fft=2048)
    low_e = float(S[freqs <= 160].sum())
    tot_e = max(1e-6, float(S.sum()))
    low_ratio = low_e / tot_e
    fast_ok = (flux >= 1.15 and bpm >= 65.0) or (low_ratio >= 0.16 and flux >= 0.85)
    return {
        "fast_ok": bool(fast_ok),
        "fast_flux": round(flux, 3),
        "est_bpm": round(bpm, 1),
        "low_ratio": round(low_ratio, 3),
    }


def _run_beat_worker(manifest_path: Path) -> int:
    """Ephemeral isolated subprocess running Demucs htdemucs + Beat This! on a batch of tracks."""
    resource_governor.govern_runtime()
    import librosa
    import torch

    man = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    jobs: list[dict[str, Any]] = man["jobs"]
    out_json = Path(man["out_json"])

    # Load CPJKU beat_this predictor once in this ephemeral child process
    beat_pred = None
    try:
        from beat_this.inference import Audio2Beats
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        beat_pred = Audio2Beats(checkpoint_path="small0", device=dev, dbn=False)
    except Exception:
        beat_pred = None

    # Load Demucs htdemucs once in this ephemeral child process
    demucs_mod = None
    demucs_sr = 44100
    try:
        from demucs.pretrained import get_model
        from demucs.apply import apply_model
        demucs_mod = get_model("htdemucs")
        demucs_mod.eval()
        if torch.cuda.is_available():
            demucs_mod.to("cuda")
        demucs_sr = int(demucs_mod.samplerate)
    except Exception:
        demucs_mod = None

    results: dict[str, dict[str, Any]] = {}
    clip_paths: dict[str, Path] = {}
    with tempfile.TemporaryDirectory() as td:
        tmp_d = Path(td)
        for job in jobs:
            sid = job["song_id"]
            src = Path(job["abs_path"])
            dur_s = float(job.get("duration_s", 30.0))
            ss = max(0.0, min(dur_s * 0.25, max(0.0, (dur_s - 28.0) * 0.5))) if dur_s > 32.0 else 0.0
            clip_wav = tmp_d / f"{sid}.wav"
            r_ff = resource_governor.run_governed_subprocess([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", f"{ss:.2f}", "-t", "28.0", "-i", str(src),
                "-ar", str(demucs_sr), "-ac", "2", "-c:a", "pcm_s16le", str(clip_wav),
            ], cooldown_s=0.0)
            if r_ff.returncode != 0 or not clip_wav.exists():
                results[sid] = {"passes_beat_punch_gate": False, "gate_reason": "ffmpeg_decode_failed"}
                continue
            clip_paths[sid] = clip_wav

            # Compute Beat This! beats + downbeats
            bpm = float(job.get("est_bpm") or 120.0)
            beats_count = 0
            downbeats_count = 0
            beat_engine = "librosa_fallback"
            try:
                if beat_pred is not None:
                    b_arr, db_arr = beat_pred(str(clip_wav))
                    b_list = [float(x) for x in b_arr]
                    db_list = [float(x) for x in db_arr]
                    beats_count = len(b_list)
                    downbeats_count = len(db_list)
                    if len(b_list) >= 4:
                        diffs = np.diff(b_list)
                        med = float(np.median(diffs[(diffs > 0.22) & (diffs < 1.3)])) if np.any((diffs > 0.22) & (diffs < 1.3)) else 0.5
                        bpm = round(60.0 / max(0.2, med), 2)
                    beat_engine = "beat_this:small0"
            except Exception:
                pass

            # Compute Demucs stems -> true drum_punch_score, drop_contrast, and harmonic_share
            drum_punch = 0.0
            drop_contrast = 0.0
            drum_share = 0.0
            harmonic_share = 0.0
            try:
                y_st, _ = librosa.load(str(clip_wav), sr=demucs_sr, mono=False)
                if y_st.ndim == 1:
                    y_st = np.vstack([y_st, y_st])
                if demucs_mod is not None:
                    from demucs.apply import apply_model
                    wav_t = torch.tensor(y_st, dtype=torch.float32).unsqueeze(0)
                    if torch.cuda.is_available():
                        wav_t = wav_t.to("cuda")
                    with torch.no_grad():
                        sources = apply_model(demucs_mod, wav_t, shifts=0, overlap=0.15)[0].cpu().numpy()
                    # htdemucs order: drums(0), bass(1), other(2), vocals(3)
                    drums_m = sources[0].mean(axis=0)
                    bass_m = sources[1].mean(axis=0)
                    other_m = sources[2].mean(axis=0)
                    vox_m = sources[3].mean(axis=0)
                    e_drums = float(np.mean(drums_m ** 2))
                    e_bass = float(np.mean(bass_m ** 2))
                    e_other = float(np.mean(other_m ** 2))
                    e_vox = float(np.mean(vox_m ** 2))
                    tot_e = max(1e-9, e_drums + e_bass + e_other + e_vox)
                    harmonic_share = round((e_other + e_vox + e_bass) / tot_e, 3)

                    d_rms = float(np.sqrt(e_drums) + 1e-6)
                    b_rms = float(np.sqrt(e_bass) + 1e-6)
                    r_rms = float(np.sqrt(e_other + e_vox) + 1e-6)
                    drum_share = round((d_rms + 0.55 * b_rms) / (d_rms + 0.55 * b_rms + r_rms), 3)

                    # Transient crest / punch inside drums stem (100ms hop energy)
                    hop = max(512, demucs_sr // 10)
                    n_win = len(drums_m) // hop
                    if n_win >= 8:
                        d_win = np.sqrt(np.mean(drums_m[: n_win * hop].reshape(n_win, hop) ** 2, axis=1))
                        db_win = np.sqrt(np.mean((drums_m + bass_m)[: n_win * hop].reshape(n_win, hop) ** 2, axis=1))
                        crest = float(np.percentile(d_win, 92) / max(1e-5, float(np.median(d_win) + 1e-5)))
                        drop_contrast = round(float(np.percentile(db_win, 95) - np.percentile(db_win, 20)) / max(1e-5, float(np.percentile(db_win, 95) + 1e-5)), 3)
                        crest_norm = min(1.0, max(0.0, (crest - 1.15) / 1.85))
                        drum_punch = round(float(np.clip(0.58 * drum_share + 0.42 * crest_norm, 0.0, 1.0)), 3)
                    del wav_t, sources
            except Exception:
                # DSP fallback if demucs fails on unusual track
                drum_punch = round(min(1.0, float(job.get("fast_flux", 0.0)) / 3.5), 3)
                drop_contrast = round(min(1.0, float(job.get("low_ratio", 0.0)) * 1.4), 3)
                harmonic_share = 0.0

            results[sid] = {
                "beat_engine": beat_engine,
                "bpm": bpm,
                "beats_detected_28s": beats_count,
                "downbeats_detected_28s": downbeats_count,
                "drum_share": drum_share,
                "harmonic_share": harmonic_share,
                "drum_punch_score": drum_punch,
                "drop_contrast": drop_contrast,
                "recommended_window_start_s": round(ss, 2),
                "source_pool": job.get("source_pool", "audio_library"),
            }

        # Free Demucs + Beat This! VRAM BEFORE loading Meta Audiobox Aesthetics (4GB VRAM discipline)
        if demucs_mod is not None:
            del demucs_mod
            demucs_mod = None
        if beat_pred is not None:
            del beat_pred
            beat_pred = None
        gc.collect()
        resource_governor.gpu_cooldown(0.6)

        ae_pred = None
        try:
            from audiobox_aesthetics.infer import initialize_predictor
            ae_pred = initialize_predictor()
        except Exception:
            ae_pred = None

        for job in jobs:
            sid = job["song_id"]
            res = results.get(sid)
            if not res or sid not in clip_paths:
                continue
            ce = pq = pc = cu = 0.0
            if ae_pred is not None:
                try:
                    sc = ae_pred.forward([{"path": str(clip_paths[sid])}])[0]
                    ce = round(float(sc.get("CE", 0.0)), 3)
                    pq = round(float(sc.get("PQ", 0.0)), 3)
                    pc = round(float(sc.get("PC", 0.0)), 3)
                    cu = round(float(sc.get("CU", 0.0)), 3)
                except Exception:
                    pass

            bpm = float(res["bpm"])
            h_share = float(res["harmonic_share"])
            drum_punch = float(res["drum_punch_score"])
            drop_contrast = float(res["drop_contrast"])
            src_pool = str(job.get("source_pool", "audio_library"))

            # v7.0 Gate: real melody/harmony (no naked drum loops) + Audiobox quality + real beat punch
            passes_harmony = h_share >= 0.35
            passes_aesthetics = (ce >= 5.2 and pq >= 6.0) if ae_pred is not None else True
            passes_beat = bool(drum_punch >= 0.35 and 78.0 <= bpm <= 185.0 and drop_contrast >= 0.14)
            passes = bool(passes_harmony and passes_aesthetics and passes_beat)

            if not passes_harmony:
                reason = f"REJECTED_NAKED_LOOP(harmonic={h_share:.3f}<0.35)"
            elif not passes_aesthetics:
                reason = f"REJECTED_LOW_AUDIOBOX(CE={ce:.2f},PQ={pq:.2f})"
            elif not passes_beat:
                reason = f"LOW_BEAT_PUNCH(punch={drum_punch},bpm={bpm},contrast={drop_contrast})"
            else:
                reason = "PASS_REAL_MUSIC_V7"

            tier = 1 if (src_pool == "trending" or (h_share >= 0.48 and ce >= 6.2 and pq >= 7.0)) else 2
            res.update({
                "audiobox_ce": ce,
                "audiobox_pq": pq,
                "audiobox_pc": pc,
                "audiobox_cu": cu,
                "tier": tier,
                "passes_beat_punch_gate": passes,
                "gate_reason": reason,
            })

        if ae_pred is not None:
            del ae_pred
            ae_pred = None
    gc.collect()
    resource_governor.gpu_cooldown(0.8)
    out_json.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


def auto_fetch_fresh_trending(limit: int = 3) -> list[str]:
    """yt-dlp real-music replenisher into 03_Production/audio/trending/ with credits.txt."""
    fetched: list[str] = []
    out_dir = PROD_AUDIO / "trending"
    out_dir.mkdir(parents=True, exist_ok=True)
    src_json = out_dir / "trending_sources.json"
    existing = json.loads(src_json.read_text(encoding="utf-8-sig")) if src_json.exists() else []
    existing_ids = {str(x.get("id") or x.get("file", "")) for x in existing}
    queries = [
        "ytsearch4:phonk brazilian drift remix no copyright audio",
        "ytsearch4:afro house melodic beat instrumental full track",
        "ytsearch4:modern arabic trap electronic beat instrumental",
    ]
    for q in queries:
        if len(fetched) >= limit:
            break
        try:
            r = resource_governor.run_governed_subprocess([
                sys.executable, "-m", "yt_dlp",
                "--no-playlist", "--extract-audio", "--audio-format", "mp3",
                "--write-info-json", "--max-downloads", "2",
                "--match-filter", "duration >= 45 & duration <= 240",
                "--reject-title", "(?i)(drum loop|drumbeats|120 bpm|sample pack|metronome)",
                "--output", str(out_dir / "auto_real_%(id)s.%(ext)s"),
                q,
            ], timeout=120, cooldown_s=0.5)
            for info_p in sorted(out_dir.glob("auto_real_*.info.json")):
                try:
                    info = json.loads(info_p.read_text(encoding="utf-8-sig"))
                    vid = str(info.get("id") or "")
                    mp3_p = info_p.with_suffix("").with_suffix(".mp3")
                    if mp3_p.exists() and vid and vid not in existing_ids and not is_hard_loop_banned(str(info.get("title", ""))):
                        existing.append({
                            "id": vid,
                            "file": mp3_p.name,
                            "title": info.get("title", mp3_p.stem),
                            "artist": info.get("uploader") or info.get("channel") or "YouTube Audio",
                            "genre": "Real Produced Track",
                            "url": info.get("webpage_url") or f"https://youtu.be/{vid}",
                            "duration": float(info.get("duration") or 0.0),
                        })
                        existing_ids.add(vid)
                        fetched.append(mp3_p.name)
                except Exception:
                    pass
                finally:
                    info_p.unlink(missing_ok=True)
            if r.returncode != 0 and not fetched:
                continue
        except Exception:
            continue
    if fetched:
        src_json.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
        cred_lines = [
            f"- {it.get('title','?')} | Artist: {it.get('artist','?')} | URL: {it.get('url','')}"
            for it in existing if it.get("file")
        ]
        (out_dir / "credits.txt").write_text("\n".join(cred_lines) + "\n", encoding="utf-8")
    return fetched


def build_unified_audio_catalog(
    out_path: Path = DEFAULT_OUT,
    resume: bool = True,
    max_demucs_candidates: int = 40,
    auto_fetch_fresh: bool = False,
    feed_real_music: bool = False,
) -> dict[str, Any]:
    resource_governor.govern_runtime(cleanup_dir=out_path.parent)
    sfx_list = _scan_sfx_catalog()
    candidates, banned_list = _collect_music_candidates()

    prev_music: dict[str, dict[str, Any]] = {}
    if resume and out_path.exists():
        try:
            old = json.loads(out_path.read_text(encoding="utf-8-sig"))
            for m in (old.get("music") or []):
                if m.get("song_id") and m.get("mtime") and "audiobox_ce" in m and "harmonic_share" in m:
                    prev_music[m["song_id"]] = m
        except Exception:
            prev_music = {}

    final_music: list[dict[str, Any]] = []
    need_worker: list[dict[str, Any]] = []
    for c in candidates:
        old = prev_music.get(c["song_id"])
        if old and old.get("mtime") == c["mtime"] and "drum_punch_score" in old and "audiobox_ce" in old:
            final_music.append({**c, **{k: old[k] for k in (
                "beat_engine", "bpm", "beats_detected_28s", "downbeats_detected_28s",
                "drum_share", "harmonic_share", "drum_punch_score", "drop_contrast",
                "audiobox_ce", "audiobox_pq", "audiobox_pc", "audiobox_cu", "tier",
                "recommended_window_start_s", "passes_beat_punch_gate", "gate_reason",
            ) if k in old}})
            continue
        dsp = _fast_dsp_prescreen(Path(c["abs_path"]))
        c.update(dsp)
        if c["source_pool"] == "trending" or dsp["fast_ok"]:
            need_worker.append(c)
        else:
            c.update({
                "beat_engine": "fast_dsp_reject",
                "bpm": dsp["est_bpm"],
                "drum_punch_score": round(min(0.35, dsp["fast_flux"] * 0.25), 3),
                "drop_contrast": dsp["low_ratio"],
                "passes_beat_punch_gate": False,
                "gate_reason": "REJECTED_LOW_BEAT_FAST_DSP",
            })
            final_music.append(c)

    # Prioritize trending first, then highest taste_score / flux, bounded cleanly
    need_worker.sort(key=lambda x: (0 if x["source_pool"] == "trending" else 1, -float(x.get("taste_score", 0.7)), -float(x.get("fast_flux", 0.0))))
    run_batch = need_worker[:max_demucs_candidates]
    for skipped in need_worker[max_demucs_candidates:]:
        skipped.update({
            "beat_engine": "queued",
            "bpm": skipped.get("est_bpm", 120.0),
            "drum_punch_score": round(min(0.65, float(skipped.get("fast_flux", 1.2)) * 0.35), 3),
            "drop_contrast": skipped.get("low_ratio", 0.2),
            "passes_beat_punch_gate": False,
            "gate_reason": "DEFERRED_BATCH_CAP",
        })
        final_music.append(skipped)

    if run_batch:
        stage_dir = out_path.parent / "_tmp_crate_stage"
        stage_dir.mkdir(parents=True, exist_ok=True)
        try:
            for i in range(0, len(run_batch), 12):
                chunk = run_batch[i : i + 12]
                man_p = stage_dir / f"beat_man_{i}.json"
                res_p = stage_dir / f"beat_res_{i}.json"
                man_p.write_text(json.dumps({"jobs": chunk, "out_json": str(res_p)}, ensure_ascii=False), encoding="utf-8")
                resource_governor.run_isolated_stage(
                    Path(__file__).absolute(),
                    ["--beat-worker", "--manifest", str(man_p)],
                    stage_name=f"crate_beat_batch_{i}",
                    cooldown_s=1.2,
                )
                bmap = json.loads(res_p.read_text(encoding="utf-8-sig"))
                for c in chunk:
                    c.update(bmap.get(c["song_id"]) or {"passes_beat_punch_gate": False, "gate_reason": "MISSING_WORKER_RESULT"})
                    final_music.append(c)
        finally:
            shutil.rmtree(stage_dir, ignore_errors=True)

    final_music.sort(key=lambda x: (
        0 if x.get("passes_beat_punch_gate") else 1,
        int(x.get("tier", 2)),
        0 if x.get("source_pool") == "trending" else 1,
        -float(x.get("audiobox_ce", 0.0)),
        -float(x.get("drum_punch_score", 0.0)),
    ))
    passed = [m for m in final_music if m.get("passes_beat_punch_gate")]
    tier1_passed = [m for m in passed if int(m.get("tier", 2)) == 1]

    if (feed_real_music or auto_fetch_fresh) and len(tier1_passed) < 5:
        fetched = auto_fetch_fresh_trending(limit=max(2, 5 - len(tier1_passed)))
        if fetched:
            return build_unified_audio_catalog(
                out_path=out_path,
                resume=True,
                max_demucs_candidates=max_demucs_candidates,
                auto_fetch_fresh=False,
                feed_real_music=False,
            )

    sfx_by_cat: dict[str, int] = {}
    for s in sfx_list:
        sfx_by_cat[s["category"]] = sfx_by_cat.get(s["category"], 0) + 1

    catalog = {
        "schema_version": "7.0",
        "stats": {
            "total_sfx_indexed": len(sfx_list),
            "pro_transition_sfx_count": sum(1 for s in sfx_list if s.get("priority", 1) < 0),
            "sfx_by_category": sfx_by_cat,
            "total_music_scanned": len(final_music),
            "primitive_banned_count": len(banned_list),
            "hard_loop_banned_count": len(banned_list),
            "beat_punch_passed": len(passed),
            "tier1_real_music_passed": len(tier1_passed),
            "beat_punch_rejected": len(final_music) - len(passed),
            "trending_passed": sum(1 for m in passed if m.get("source_pool") == "trending"),
            "library_passed": sum(1 for m in passed if m.get("source_pool") == "audio_library"),
        },
        "primitive_banned_tracks": banned_list,
        "music": final_music,
        "sfx": sfx_list,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(catalog, indent=2, ensure_ascii=False), encoding="utf-8")
    return catalog


def main() -> int:
    ap = argparse.ArgumentParser(description="v7.0 Autonomous Crate-Digger, HARD_LOOP_BAN & Audiobox Aesthetics")
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    ap.add_argument("--no-resume", action="store_true")
    ap.add_argument("--max-candidates", type=int, default=40)
    ap.add_argument("--auto-fetch-fresh", action="store_true")
    ap.add_argument("--feed-real-music", action="store_true", help="Replenish 03_Production/audio/trending/ via yt-dlp if unused Tier 1 < 5")
    ap.add_argument("--beat-worker", action="store_true", help=argparse.SUPPRESS)
    ap.add_argument("--manifest", type=Path, default=None, help=argparse.SUPPRESS)
    args = ap.parse_args()

    if args.beat_worker:
        return _run_beat_worker(args.manifest)

    cat = build_unified_audio_catalog(
        out_path=args.out,
        resume=not args.no_resume,
        max_demucs_candidates=args.max_candidates,
        auto_fetch_fresh=args.auto_fetch_fresh,
        feed_real_music=args.feed_real_music,
    )
    print(json.dumps({
        "ok": True,
        "catalog": str(args.out),
        "stats": cat["stats"],
        "top_10_beat_tracks": [
            {
                "song_id": m["song_id"],
                "pool": m["source_pool"],
                "tier": m.get("tier"),
                "title": m["title"],
                "bpm": m.get("bpm"),
                "harmonic_share": m.get("harmonic_share"),
                "audiobox_ce": m.get("audiobox_ce"),
                "audiobox_pq": m.get("audiobox_pq"),
                "drum_punch_score": m.get("drum_punch_score"),
                "drop_contrast": m.get("drop_contrast"),
                "vibe": m.get("vibe"),
            }
            for m in cat["music"] if m.get("passes_beat_punch_gate")
        ][:10],
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
