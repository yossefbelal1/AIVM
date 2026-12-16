#!/usr/bin/env python3
"""AutoStore Audio-First Beat Director & Reference Video Analyzer.

Turns ANY music track or reference video into a frame-accurate, mood- & topic-aware
choreography blueprint (`beat_plan.json`) + synced `song_window.wav` locked to
frame 0 at 30fps for HyperFrames + GSAP.

Integrates patterns from:
  - BusyBee3333/viral-video-edit-skills (STFT band energy, RefraiD viral window, onset grid)
  - iart-ai/motion-design-skills (BPM frame grid, Mood x Topic x Beat motion personality)
  - HyperFrames (40-190ms anticipation + 0ms tl.set impact + 0-45ms reaction + Seam Vector Law)

Usage:
  # 1) Pick best 15s viral hook-to-drop window from a full song & build beat_plan.json
  python 08_Templates/beat_director.py --audio song.mp3 --duration 15 --topic drift --out 03_Production/beats/my_edit

  # 2) Extract audio + visual cut/motion blueprint from a user reference video
  python 08_Templates/beat_director.py --from-video ref.mp4 --analyze-reference --topic cafe --out 03_Production/beats/ref_scan
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import cv2
import librosa
import numpy as np
import scipy.ndimage
from scipy.signal import find_peaks
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

# ---------------------------------------------------------------------------
# Mood x Topic x Beat Direction Matrix (Grounded in motion-art-direction + HyperFrames)
# ---------------------------------------------------------------------------

PERSONALITIES = {
    "kinetic_sharp": {
        "matrix_cell": "Kinetic + Sharp",
        "label": "High-Energy Phonk / Trap / Drift Hype",
        "default_phrase_beats_low": 4,
        "default_phrase_beats_high": 1,
        "drop_cut_mode": "onset_locked",
        "transition_family": ["whip-pan-cut", "zoom-through", "hard-beat-smash", "iris-click"],
        "exit_ease": "power4.in",
        "entry_ease": "power4.out",
        "anticipation_ms": 90,
        "reaction_ms": 20,
        "text_stagger_ms": 40,
        "kick_scale_pulse": 1.045,
        "camera_style": "speed-ramp slow-mo (0.55x) into beat drop -> snap 1.25x, partial-travel 12% whip",
        "color_grade_hint": "Deep obsidian blacks (#11090b), high contrast S-curve, crimson sparks (#e02438)",
        "sfx_policy": "Sparse subtle risers into primary drops only (never spam whooshes over fast drops)",
    },
    "calm_sharp": {
        "matrix_cell": "Calm + Sharp",
        "label": "Apple Keynote / Clean Bento / Minimal Electronic",
        "default_phrase_beats_low": 8,
        "default_phrase_beats_high": 4,
        "drop_cut_mode": "bar_and_snare",
        "transition_family": ["morph", "bento-spotlight-snap", "carry-across", "cut-the-curve-left"],
        "exit_ease": "power3.in",
        "entry_ease": "expo.out",
        "anticipation_ms": 65,
        "reaction_ms": 15,
        "text_stagger_ms": 55,
        "kick_scale_pulse": 1.018,
        "camera_style": "Crisp locked Bento framing, deliberate 1.00->1.04 glide, instant spotlight switches on snare",
        "color_grade_hint": "Clean architectural warm-cream & burgundy contrast, crisp geometric edges",
        "sfx_policy": "Clean crisp tactile clicks / soft pops strictly synced 1 frame after UI snaps",
    },
    "calm_soft": {
        "matrix_cell": "Calm + Soft",
        "label": "Winter Espresso / Luxury Cinema / Lofi Chill",
        "default_phrase_beats_low": 16,
        "default_phrase_beats_high": 8,
        "drop_cut_mode": "phrase_downbeats",
        "transition_family": ["vertical-split-shutters", "rack-focus-blur-cut", "object-becomes-world"],
        "exit_ease": "power2.in",
        "entry_ease": "power3.out",
        "anticipation_ms": 130,
        "reaction_ms": 35,
        "text_stagger_ms": 110,
        "kick_scale_pulse": 1.012,
        "camera_style": "Slow organic parallax & 1.00->1.08 breathing drift; never chop rapid beats over soft piano",
        "color_grade_hint": "Warm roasted walnut shadows (#1e1210), amber highlights (#f5ede4), subtle film grain",
        "sfx_policy": "Natural ambient room/pour textures + warm gentle swells on downbeat transitions",
    },
    "kinetic_soft": {
        "matrix_cell": "Kinetic + Soft",
        "label": "Friends / Hangout / Upbeat Funk-House",
        "default_phrase_beats_low": 4,
        "default_phrase_beats_high": 2,
        "drop_cut_mode": "bar_and_kick",
        "transition_family": ["match-cut", "elastic-card-pop", "whip-pan-cut", "waterfall-cut"],
        "exit_ease": "power3.in",
        "entry_ease": "back.out(1.4)",
        "anticipation_ms": 80,
        "reaction_ms": 25,
        "text_stagger_ms": 70,
        "kick_scale_pulse": 1.03,
        "camera_style": "Playful rhythmic push-ins + match cuts linking coffee cups, controllers, and laughter",
        "color_grade_hint": "Rich saturated warm tones, balanced midtones, inviting lounge glow",
        "sfx_policy": "Light percussive pops & organic whooshes matching handoffs",
    },
}

TOPIC_GUIDE = {
    "drift": {
        "keywords": "steering wheel, simulator seat, drifting car monitor, hands on shifter",
        "default_personality": "kinetic_sharp",
        "hero_devices": ["Behind-the-seat 3D parallax", "RVM moving driver arm behind type", "1.25x speed-ramp drop"],
    },
    "ps5": {
        "keywords": "FC match, controllers, friends cheering, competitive screen",
        "default_personality": "kinetic_sharp",
        "hero_devices": ["Match-cut controller whip", "Goal/kick impact scale burst", "Slot-machine word swap"],
    },
    "cafe": {
        "keywords": "espresso pour, cappuccino foam, molten cake, latte art, barista",
        "default_personality": "calm_soft",
        "hero_devices": ["Behind-the-cup 3D parallax", "Barista RVM behind giant word", "3-column vertical split shutters"],
    },
    "cinema": {
        "keywords": "VIP private room, sofa cushions, cozy dim glow, winter hangout",
        "default_personality": "calm_soft",
        "hero_devices": ["Rack-focus blur cut", "Card-expands-to-world room reveal", "Slow architectural hall push"],
    },
    "work": {
        "keywords": "laptop on wooden table, coffee beside work, calm morning focus, 24/7",
        "default_personality": "calm_sharp",
        "hero_devices": ["2x2 live video Bento grid", "Minimal Keynote typographic cascade", "24/7 symmetry badge"],
    },
    "venue": {
        "keywords": "all zones combined: coffee + work + drift + VIP cinema + PS5",
        "default_personality": "calm_sharp",
        "hero_devices": ["Bento zone showcase", "Cross-world match cuts synced on downbeats"],
    },
}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed ({p.returncode}): {' '.join(cmd)}\n{p.stderr}")
    return p


def robust_norm(x: np.ndarray) -> np.ndarray:
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return x
    lo, hi = np.nanpercentile(x, 5), np.nanpercentile(x, 95)
    if hi <= lo:
        return np.zeros_like(x)
    return np.clip((x - lo) / (hi - lo), 0.0, 1.0)


def snap_to_frame(t_sec: float, fps: int) -> tuple[int, float]:
    f = max(0, int(round(t_sec * fps)))
    return f, round(f / fps, 4)


def ensure_wav(src_path: Path, out_wav: Path, sr: int = 44100) -> Path:
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src_path), "-vn", "-ac", "2", "-ar", str(sr), "-c:a", "pcm_s16le", str(out_wav),
    ])
    return out_wav


def slice_wav(src_wav: Path, start_s: float, dur_s: float, dst_wav: Path) -> Path:
    # Check total length first; pad/loop seamlessly ONLY if source is shorter than dur_s
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src_wav)])
    src_dur = float(r.stdout.strip() or 0.0)
    fade_out_start = max(0.0, dur_s - 0.85)
    if src_dur >= start_s + dur_s - 0.05:
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", f"{start_s:.4f}", "-i", str(src_wav), "-t", f"{dur_s:.4f}",
            "-af", f"afade=t=in:st=0:d=0.18,afade=t=out:st={fade_out_start:.3f}:d=0.80",
            "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(dst_wav),
        ])
    else:
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-stream_loop", "-1", "-i", str(src_wav), "-ss", f"{start_s:.4f}", "-t", f"{dur_s:.4f}",
            "-af", f"afade=t=in:st=0:d=0.18,afade=t=out:st={fade_out_start:.3f}:d=0.80",
            "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(dst_wav),
        ])
    return dst_wav


# ---------------------------------------------------------------------------
# Viral Window Finder (RefraiD repetition + Build->Drop + Loop Seam)
# ---------------------------------------------------------------------------

def pick_viral_window(audio_path: Path, target_dur: float) -> dict:
    y, sr = librosa.load(str(audio_path), sr=22050, mono=True)
    total_dur = float(len(y) / sr)
    if total_dur <= target_dur + 1.5:
        return {
            "window_start_s": 0.0,
            "window_end_s": min(total_dur, target_dur),
            "total_track_s": round(total_dur, 3),
            "reason": "Track shorter/equal to target duration; anchored at 0.00s",
            "score": 1.0,
        }

    hop = 512
    tempo, beat_frames = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop, trim=False)
    beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)
    if len(beat_times) < 8:
        return {
            "window_start_s": 0.0,
            "window_end_s": round(target_dur, 3),
            "total_track_s": round(total_dur, 3),
            "reason": "Too few detected beats; anchored at 0.00s",
            "score": 0.5,
        }

    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    chroma = librosa.feature.chroma_cqt(y=y, sr=sr, hop_length=hop, tuning=0.0)
    mfcc = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=13, hop_length=hop)
    onset_env = librosa.onset.onset_strength(y=y, sr=sr, hop_length=hop)

    # Sync features to beat intervals and align exact lengths
    b_rms = librosa.util.sync(rms[None, :], beat_frames, aggregate=np.mean)[0]
    b_chroma = librosa.util.sync(chroma, beat_frames, aggregate=np.mean)
    b_mfcc = librosa.util.sync(mfcc, beat_frames, aggregate=np.mean)
    b_onset = librosa.util.sync(onset_env[None, :], beat_frames, aggregate=np.max)[0]
    n_sync = min(len(beat_times), b_rms.shape[0], b_chroma.shape[1], b_mfcc.shape[1], b_onset.shape[0])
    beat_times = beat_times[:n_sync]
    b_rms, b_onset = b_rms[:n_sync], b_onset[:n_sync]
    b_chroma, b_mfcc = b_chroma[:, :n_sync], b_mfcc[:, :n_sync]

    # Pick true bar downbeat phase (0..3)
    usable = (len(beat_times) // 4) * 4
    phase_scores = [np.mean(b_onset[:usable].reshape(-1, 4)[:, ph]) for ph in range(4)]
    downbeat_phase = int(np.argmax(phase_scores))
    downbeat_indices = [i for i in range(downbeat_phase, len(beat_times), 4)]

    # Beat-synced chroma cosine self-similarity (chorus repetition)
    cnorm = b_chroma / (np.linalg.norm(b_chroma, axis=0, keepdims=True) + 1e-8)
    sim = cnorm.T @ cnorm
    n_b = sim.shape[0]
    for d in range(-8, 9):
        if -n_b < d < n_b:
            idx = np.arange(max(0, -d), min(n_b, n_b - d))
            sim[idx, idx + d] = 0.0
    rep = robust_norm(sim.mean(axis=1))
    rms_norm = robust_norm(b_rms)

    # Candidate downbeats that allow full target_dur
    best = None
    for b_idx in downbeat_indices:
        t0 = float(beat_times[b_idx])
        t1 = t0 + target_dur
        if t1 > total_dur - 0.15:
            continue
        in_win = (beat_times >= t0) & (beat_times <= t1)
        if not np.any(in_win):
            continue
        mean_energy = float(np.mean(rms_norm[in_win]))
        mean_rep = float(np.mean(rep[in_win]))

        # Energy rise inside the first half of the window (finds build -> drop inside hook)
        pre_mask = (beat_times >= max(0.0, t0 - 3.5)) & (beat_times < t0)
        early_mask = (beat_times >= t0) & (beat_times < t0 + min(4.5, target_dur * 0.4))
        late_mask = (beat_times >= t0 + min(4.5, target_dur * 0.4)) & (beat_times <= t1)
        pre_e = float(np.mean(rms_norm[pre_mask])) if np.any(pre_mask) else mean_energy * 0.7
        rise_intro = max(0.0, (float(np.mean(rms_norm[early_mask])) - pre_e))
        rise_drop = max(0.0, (float(np.mean(rms_norm[late_mask])) - float(np.mean(rms_norm[early_mask])))) if np.any(late_mask) else 0.0

        # Loop seam cosine similarity of chroma+mfcc at t0+0.8s vs t1-0.4s
        f0 = librosa.time_to_frames(t0 + 0.6, sr=sr, hop_length=hop)
        f1 = min(chroma.shape[1] - 1, librosa.time_to_frames(max(t0 + 1.0, t1 - 0.4), sr=sr, hop_length=hop))
        v0 = np.concatenate([chroma[:, min(f0, chroma.shape[1] - 1)], mfcc[:, min(f0, mfcc.shape[1] - 1)]])
        v1 = np.concatenate([chroma[:, f1], mfcc[:, f1]])
        loop_sim = float(np.dot(v0, v1) / ((np.linalg.norm(v0) * np.linalg.norm(v1)) + 1e-8))
        loop_sim = max(0.0, min(1.0, (loop_sim + 1.0) * 0.5))

        score = (
            0.30 * mean_energy
            + 0.22 * mean_rep
            + 0.22 * min(1.0, (rise_intro + rise_drop) * 1.8)
            + 0.14 * loop_sim
            + 0.12 * (1.0 - min(1.0, abs(t0 / max(1.0, total_dur) - 0.35)))  # mild preference away from tail
        )
        cand = {
            "window_start_s": round(t0, 3),
            "window_end_s": round(t1, 3),
            "total_track_s": round(total_dur, 3),
            "score": round(score, 4),
            "components": {
                "energy": round(mean_energy, 3),
                "chorus_repetition": round(mean_rep, 3),
                "build_to_drop_rise": round(rise_intro + rise_drop, 3),
                "loop_seam": round(loop_sim, 3),
            },
            "reason": f"Auto-picked highest chorus/drop energy window anchored to downbeat @ {t0:.2f}s",
        }
        if best is None or cand["score"] > best["score"]:
            best = cand

    return best or {
        "window_start_s": 0.0,
        "window_end_s": round(target_dur, 3),
        "total_track_s": round(total_dur, 3),
        "reason": "Fallback start @ 0.00s",
        "score": 0.5,
    }


# ---------------------------------------------------------------------------
# Full Cue, Band Energy, Drop, and Mood/Topic Choreography Analysis
# ---------------------------------------------------------------------------

def analyze_song_window(
    wav_path: Path,
    fps: int = 30,
    topic: str = "all",
    mood_override: str = "auto",
    onset_delta: float = 0.028,
    stems_dir: Path | None = None,
    use_demucs: bool = True,
    beat_model: str = "small0",
) -> dict:
    import gc
    import wave

    y, sr = librosa.load(str(wav_path), sr=44100, mono=True)
    dur_s = float(len(y) / sr)
    total_frames = max(1, int(round(dur_s * fps)))
    hop = 512

    # 1. Beat & Downbeat Tracking: CPJKU beat_this (MIT) primary, librosa fallback
    beat_engine = "librosa"
    bt_times: list[float] = []
    db_times: list[float] = []
    if beat_model != "librosa":
        try:
            from beat_this.inference import File2Beats
            f2b = File2Beats(checkpoint_path=beat_model, dbn=False)
            b_arr, d_arr = f2b(str(wav_path))
            bt_times = [float(x) for x in b_arr if 0.0 <= float(x) <= dur_s - 0.04]
            db_times = [float(x) for x in d_arr if 0.0 <= float(x) <= dur_s - 0.04]
            beat_engine = f"beat_this:{beat_model}"
            del f2b
            gc.collect()
        except Exception:
            bt_times, db_times = [], []

    tempo_raw, beat_frames = librosa.beat.beat_track(y=y, sr=sr, hop_length=hop, trim=False)
    tempo = float(np.atleast_1d(tempo_raw)[0])
    if len(bt_times) >= 4:
        diffs_b = np.diff(bt_times)
        med_b = float(np.median(diffs_b)) if len(diffs_b) > 0 else 0.5
        if med_b > 0.1:
            tempo = round(60.0 / med_b, 2)
        beat_times = np.array(bt_times, dtype=np.float32)
        beat_frames = librosa.time_to_frames(beat_times, sr=sr, hop_length=hop)
    else:
        beat_times = librosa.frames_to_time(beat_frames, sr=sr, hop_length=hop)

    # 2. Demucs htdemucs Stem Separation (drums/bass/vocals/other) with strict VRAM unload
    stem_paths: dict[str, str] = {}
    y_drums, y_bass = y, y
    if use_demucs and stems_dir is not None:
        try:
            import torch
            from demucs.pretrained import get_model
            from demucs.apply import apply_model
            stems_dir.mkdir(parents=True, exist_ok=True)
            y_st, sr_st = librosa.load(str(wav_path), sr=44100, mono=False)
            if y_st.ndim == 1:
                y_st = np.stack([y_st, y_st], axis=0)
            wav_t = torch.from_numpy(y_st.astype(np.float32))[None, ...]
            dm = get_model("htdemucs")
            dm.eval()
            with torch.no_grad():
                est = apply_model(dm, wav_t, split=True, overlap=0.12, progress=False)[0].cpu().numpy()
            src_names = list(dm.sources)
            for si_idx, s_name in enumerate(src_names):
                out_s = stems_dir / f"{s_name}.wav"
                pcm = (np.clip(est[si_idx].T, -0.99, 0.99) * 32767.0).astype(np.int16)
                with wave.open(str(out_s), "wb") as wf:
                    wf.setnchannels(pcm.shape[1])
                    wf.setsampwidth(2)
                    wf.setframerate(44100)
                    wf.writeframes(pcm.tobytes())
                stem_paths[s_name] = str(out_s)
            if "drums" in src_names:
                y_drums = est[src_names.index("drums")].mean(axis=0)
            if "bass" in src_names:
                y_bass = est[src_names.index("bass")].mean(axis=0)
            del dm, est, wav_t
            gc.collect()
            if torch.cuda.is_available():
                torch.cuda.empty_cache()
        except Exception:
            stem_paths = {}

    onset_env_raw = librosa.onset.onset_strength(y=y_drums, sr=sr, hop_length=hop)
    onset_env = robust_norm(onset_env_raw)
    rms_raw = librosa.feature.rms(y=y, frame_length=2048, hop_length=hop)[0]
    rms_norm = robust_norm(rms_raw)

    # 4096-pt STFT Frequency Bands driven by isolated drums + bass stems when available!
    S = np.abs(librosa.stft(y, n_fft=4096, hop_length=hop)) ** 2
    S_drums = np.abs(librosa.stft(y_drums, n_fft=4096, hop_length=hop)) ** 2 if len(y_drums) == len(y) else S
    S_bass = np.abs(librosa.stft(y_bass, n_fft=4096, hop_length=hop)) ** 2 if len(y_bass) == len(y) else S
    freqs = librosa.fft_frequencies(sr=sr, n_fft=4096)
    low_band = robust_norm(0.55 * S_drums[(freqs >= 25) & (freqs < 155)].mean(axis=0) + 0.45 * S_bass[(freqs >= 25) & (freqs < 155)].mean(axis=0))
    mid_band = robust_norm(S_drums[(freqs >= 160) & (freqs < 2500)].mean(axis=0))
    high_band = robust_norm(S_drums[(freqs >= 2500) & (freqs <= 12000)].mean(axis=0))
    bass_only_curve = robust_norm(librosa.feature.rms(y=y_bass, frame_length=2048, hop_length=hop)[0])
    centroid = robust_norm(librosa.feature.spectral_centroid(S=np.sqrt(S), sr=sr)[0])

    # Align frame lengths across all STFT arrays
    n_stft = min(len(onset_env), len(rms_norm), len(low_band), len(mid_band), len(high_band), len(centroid), len(bass_only_curve))
    onset_env, rms_norm = onset_env[:n_stft], rms_norm[:n_stft]
    low_band, mid_band, high_band, centroid = low_band[:n_stft], mid_band[:n_stft], high_band[:n_stft], centroid[:n_stft]
    bass_only_curve = bass_only_curve[:n_stft]
    stft_times = librosa.frames_to_time(np.arange(n_stft), sr=sr, hop_length=hop)

    composite_raw = 0.45 * rms_norm + 0.25 * low_band + 0.15 * high_band + 0.15 * onset_env
    composite_smooth = scipy.ndimage.median_filter(composite_raw, size=7)

    # Resample per video frame (30fps) for direct GSAP / Shader audio reactivity
    frame_times = np.arange(total_frames) / float(fps)
    env_energy_f = np.interp(frame_times, stft_times, composite_smooth)
    env_bass_f = np.interp(frame_times, stft_times, low_band)
    env_mid_f = np.interp(frame_times, stft_times, mid_band)
    env_high_f = np.interp(frame_times, stft_times, high_band)
    env_onset_f = np.interp(frame_times, stft_times, onset_env)

    envelope_30fps = [
        {
            "f": int(i),
            "t": round(float(frame_times[i]), 3),
            "e": round(float(env_energy_f[i]), 3),
            "bass": round(float(env_bass_f[i]), 3),
            "mid": round(float(env_mid_f[i]), 3),
            "high": round(float(env_high_f[i]), 3),
            "onset": round(float(env_onset_f[i]), 3),
        }
        for i in range(total_frames)
    ]

    # Classify track character -> Personality (Mood x Topic x Beat)
    mean_bass = float(np.mean(low_band))
    mean_trans = float(np.mean(onset_env))
    mean_bright = float(np.mean(centroid))
    energy_dyn = float(np.percentile(composite_smooth, 90) - np.percentile(composite_smooth, 20))

    effective_mood = mood_override
    if effective_mood == "auto":
        # Empirical acoustic classifier grounded in motion-art-direction + topic fit
        if (tempo >= 115 and mean_trans >= 0.30) or (mean_bass >= 0.44 and mean_trans >= 0.34):
            effective_mood = "kinetic_sharp"
        elif tempo < 98 and mean_trans < 0.28 and mean_bright < 0.48:
            effective_mood = "calm_soft"
        elif energy_dyn < 0.32 and mean_trans >= 0.26:
            effective_mood = "calm_sharp"
        else:
            # Break tie by topic affinity
            effective_mood = TOPIC_GUIDE.get(topic, {}).get("default_personality", "calm_sharp")

    if effective_mood not in PERSONALITIES:
        effective_mood = "calm_sharp"
    pers = PERSONALITIES[effective_mood]

    # Analyze Beats & True Downbeats (Phase 0..3 maximizing Bass + Onset strength)
    usable = (len(beat_frames) // 4) * 4
    downbeat_phase = 0
    if usable >= 4:
        b_strength = [float(onset_env[min(f, n_stft - 1)] * 0.6 + low_band[min(f, n_stft - 1)] * 0.4) for f in beat_frames[:usable]]
        mat = np.array(b_strength).reshape(-1, 4)
        downbeat_phase = int(np.argmax(mat.mean(axis=0)))

    beats_out = []
    downbeats_out = []
    for idx, bt in enumerate(beat_times):
        if bt > dur_s - 0.05:
            continue
        si = int(np.argmin(np.abs(stft_times - bt)))
        is_downbeat = (any(abs(bt - d) <= 0.06 for d in db_times)) if db_times else (idx % 4 == downbeat_phase)
        beat_in_bar = ((idx - downbeat_phase) % 4) + 1
        bar_num = (max(0, idx - downbeat_phase) // 4) + 1
        b_e = float(composite_smooth[si])
        b_bass = float(low_band[si])
        b_trans = float(onset_env[si])
        cut_prio = 0.40 * b_trans + 0.25 * b_e + 0.20 * (1.0 if is_downbeat else 0.0) + 0.15 * b_bass
        rec = "primary" if cut_prio >= 0.68 else ("secondary" if cut_prio >= 0.48 else "hold")
        fr, t_snapped = snap_to_frame(float(bt), fps)
        row = {
            "beat_idx": idx,
            "bar": int(bar_num),
            "beat_in_bar": int(beat_in_bar),
            "is_downbeat": bool(is_downbeat),
            "time_s": round(float(bt), 4),
            "frame": fr,
            "snapped_s": t_snapped,
            "energy": round(b_e, 3),
            "bass": round(b_bass, 3),
            "transient": round(b_trans, 3),
            "cut_priority": round(cut_prio, 3),
            "recommended_cut": rec,
        }
        beats_out.append(row)
        if is_downbeat:
            downbeats_out.append(row)

    # Kicks (20-160 Hz bass peaks), Snares/Claps (160-12kHz transient peaks), Onset Cut Grid
    min_dist_frames = max(1, int(0.16 * sr / hop))
    kick_idx, _ = find_peaks(low_band, height=np.percentile(low_band, 76), distance=min_dist_frames)
    kicks_out = [
        {"frame": snap_to_frame(float(stft_times[k]), fps)[0], "t": snap_to_frame(float(stft_times[k]), fps)[1], "bass": round(float(low_band[k]), 3)}
        for k in kick_idx if 0.08 < stft_times[k] < dur_s - 0.08
    ]

    mid_high = 0.5 * mid_band + 0.5 * high_band
    snare_idx, _ = find_peaks(mid_high * onset_env, height=np.percentile(mid_high * onset_env, 78), distance=min_dist_frames)
    snares_out = [
        {"frame": snap_to_frame(float(stft_times[s]), fps)[0], "t": snap_to_frame(float(stft_times[s]), fps)[1], "strength": round(float((mid_high * onset_env)[s]), 3)}
        for s in snare_idx if 0.08 < stft_times[s] < dur_s - 0.08
    ]

    # Onset-locked v2 grid (merged < 0.13s keeping stronger; frame 0 pinned)
    y22, sr22 = librosa.load(str(wav_path), sr=22050, mono=True)
    env22 = robust_norm(librosa.onset.onset_strength(y=y22, sr=sr22, hop_length=512))
    raw_onsets_t = librosa.onset.onset_detect(onset_envelope=env22, sr=sr22, hop_length=512, backtrack=False, delta=onset_delta, units="time")
    raw_onsets_f = librosa.time_to_frames(raw_onsets_t, sr=sr22, hop_length=512)

    merged_onsets = []
    for ot, of in zip(raw_onsets_t, raw_onsets_f):
        if ot > dur_s - 0.08:
            continue
        strength = float(env22[min(int(of), len(env22) - 1)])
        if merged_onsets and (ot - merged_onsets[-1]["raw_t"]) < 0.13:
            if strength > merged_onsets[-1]["strength"]:
                fr, ts = snap_to_frame(float(ot), fps)
                merged_onsets[-1] = {"raw_t": float(ot), "frame": fr, "t": ts, "strength": round(strength, 3)}
        else:
            fr, ts = snap_to_frame(float(ot), fps)
            merged_onsets.append({"raw_t": float(ot), "frame": fr, "t": ts, "strength": round(strength, 3)})

    # Detect Drops (sharp positive build->drop energy jump across 1.2s window)
    win_stft = max(3, int(1.2 * sr / hop))
    energy_rise = np.zeros(n_stft)
    for i in range(win_stft, n_stft - win_stft):
        energy_rise[i] = float(np.mean(composite_smooth[i:i + win_stft]) - np.mean(composite_smooth[i - win_stft:i]))
    drop_peaks, _ = find_peaks(energy_rise, height=max(0.08, np.percentile(energy_rise, 88)), distance=int(1.8 * sr / hop))
    drops_out = []
    for dp in drop_peaks:
        t_drop = float(stft_times[dp])
        if 0.6 <= t_drop <= dur_s - 0.8:
            # Snap drop to nearest downbeat or strong kick within 220ms
            best_t = t_drop
            for k in kicks_out + [{"t": d["snapped_s"]} for d in downbeats_out]:
                if abs(k["t"] - t_drop) <= 0.22:
                    best_t = k["t"]
                    break
            fr, ts = snap_to_frame(best_t, fps)
            drops_out.append({
                "frame": fr,
                "t": ts,
                "anticipation_start_s": round(max(0.0, ts - pers["anticipation_ms"] / 1000.0), 3),
                "reaction_end_s": round(min(dur_s, ts + pers["reaction_ms"] / 1000.0), 3),
                "rise_score": round(float(energy_rise[dp]), 3),
            })

    # Detect Musical Sections (Build / Drop / Breakdown) via beat-grouped KMeans
    sections_out = []
    if len(beats_out) >= 6:
        b_feats = np.array([[b["energy"], b["bass"], b["transient"]] for b in beats_out])
        X = StandardScaler().fit_transform(b_feats)
        k_best = min(4, max(2, len(beats_out) // 4))
        best_labels = np.zeros(len(beats_out), dtype=int)
        best_sil = -1.0
        for k in range(2, min(5, len(beats_out) - 1) + 1):
            labs = KMeans(n_clusters=k, random_state=42, n_init=10).fit_predict(X)
            try:
                sc = silhouette_score(X, labs)
                if sc > best_sil:
                    best_sil = sc
                    best_labels = labs
            except Exception:
                pass
        labs_smooth = scipy.ndimage.median_filter(best_labels, size=3)
        start_b = 0
        for i in range(1, len(labs_smooth) + 1):
            if i == len(labs_smooth) or labs_smooth[i] != labs_smooth[start_b]:
                seg = beats_out[start_b:i]
                avg_e = float(np.mean([s["energy"] for s in seg]))
                avg_b = float(np.mean([s["bass"] for s in seg]))
                t_a = seg[0]["snapped_s"] if start_b > 0 else 0.0
                t_b = seg[-1]["snapped_s"] if i < len(labs_smooth) else round(dur_s, 3)
                role = "peak_drop" if avg_e >= 0.65 else ("build_drive" if avg_e >= 0.45 else "breath_hold")
                cut_beats = pers["default_phrase_beats_high"] if avg_e >= 0.60 else pers["default_phrase_beats_low"]
                sections_out.append({
                    "start_s": round(t_a, 3),
                    "end_s": round(t_b, 3),
                    "start_frame": int(round(t_a * fps)),
                    "end_frame": int(round(t_b * fps)),
                    "role": role,
                    "avg_energy": round(avg_e, 3),
                    "avg_bass": round(avg_b, 3),
                    "recommended_cut_every_beats": cut_beats,
                })
                start_b = i
    if not sections_out:
        sections_out = [{
            "start_s": 0.0, "end_s": round(dur_s, 3),
            "start_frame": 0, "end_frame": total_frames,
            "role": "steady_drive", "avg_energy": round(float(np.mean(composite_smooth)), 3),
            "avg_bass": round(mean_bass, 3), "recommended_cut_every_beats": pers["default_phrase_beats_high"],
        }]

    # Build Recommended Master Scene Cut Schedule (HyperFrames ready!)
    # Combines Section boundaries + Drops + Phrase Downbeats/Beats with HyperFrames -anticipation / 0ms set / +reaction
    ant_s = pers["anticipation_ms"] / 1000.0
    react_s = pers["reaction_ms"] / 1000.0
    cut_candidates = [0.0]
    for d in drops_out:
        cut_candidates.append(d["t"])
    for sec in sections_out[1:]:
        cut_candidates.append(sec["start_s"])
    if pers["drop_cut_mode"] == "onset_locked":
        top_o = [o["t"] for o in merged_onsets if o["strength"] >= 0.55]
        cut_candidates.extend(top_o)
    else:
        for b in beats_out:
            sec_match = next((s for s in sections_out if s["start_s"] <= b["snapped_s"] <= s["end_s"]), sections_out[0])
            step = max(1, sec_match["recommended_cut_every_beats"])
            if ((b["beat_idx"] - downbeat_phase) % step) == 0:
                cut_candidates.append(b["snapped_s"])

    # Deduplicate cuts honoring minimum readable shot length by personality
    min_shot_s = 0.55 if effective_mood == "kinetic_sharp" else (1.10 if effective_mood == "calm_sharp" else 1.80)
    cut_candidates = sorted(set(round(c, 3) for c in cut_candidates if 0.0 <= c <= dur_s - 1.2))
    master_cuts = []
    for c in cut_candidates:
        if not master_cuts or (c - master_cuts[-1]["hit_s"]) >= min_shot_s:
            fr, ts = snap_to_frame(c, fps)
            is_drop = any(abs(d["t"] - ts) <= 0.12 for d in drops_out)
            trans_choices = pers["transition_family"]
            chosen_trans = trans_choices[0] if is_drop else trans_choices[len(master_cuts) % len(trans_choices)]
            master_cuts.append({
                "cut_index": len(master_cuts),
                "hit_frame": fr,
                "hit_s": ts,
                "anticipation_start_s": round(max(0.0, ts - ant_s), 3) if ts > 0 else 0.0,
                "reaction_end_s": round(min(dur_s, ts + react_s), 3),
                "is_drop_impact": is_drop,
                "transition": "opening_hook" if ts == 0.0 else chosen_trans,
                "exit_ease": pers["exit_ease"],
                "entry_ease": pers["entry_ease"],
            })

    kick_hits_ms = [int(round(k["t"] * 1000.0)) for k in kicks_out[:48]]
    snare_hits_ms = [int(round(s["t"] * 1000.0)) for s in snares_out[:48]]
    bass_curve_30fps = [round(float(x), 3) for x in np.interp(frame_times, stft_times, bass_only_curve)]
    main_drop_ms = int(round(drops_out[0]["t"] * 1000.0)) if drops_out else int(round((beats_out[min(8, max(0, len(beats_out) - 1))]["snapped_s"] if beats_out else dur_s * 0.35) * 1000.0))
    peak_i_ms = int(round(float(stft_times[int(np.argmax(composite_smooth))]) * 1000.0)) if n_stft > 0 else main_drop_ms
    structure_info = {
        "intro_end_ms": min(main_drop_ms, int(round(min(2.2, dur_s * 0.25) * 1000.0))),
        "buildup_start_ms": max(0, main_drop_ms - 1800),
        "main_drop_ms": main_drop_ms,
        "chorus_peak_ms": peak_i_ms,
    }

    return {
        "schema_version": "4.0",
        "beat_engine": beat_engine,
        "stems_dir": str(stems_dir) if stem_paths else None,
        "stems": stem_paths,
        "fps": fps,
        "duration_s": round(dur_s, 3),
        "total_frames": total_frames,
        "tempo_bpm": round(tempo, 2),
        "frames_per_beat": round((60.0 / max(tempo, 30.0)) * fps, 2),
        "seconds_per_beat": round(60.0 / max(tempo, 30.0), 4),
        "kick_hits_ms": kick_hits_ms,
        "snare_hits_ms": snare_hits_ms,
        "bass_energy_curve": bass_curve_30fps,
        "structure": structure_info,
        "acoustic_profile": {
            "mean_bass": round(mean_bass, 3),
            "mean_transient": round(mean_trans, 3),
            "mean_brightness": round(mean_bright, 3),
            "dynamic_range": round(energy_dyn, 3),
        },
        "classification": {
            "topic": topic,
            "topic_visuals": TOPIC_GUIDE.get(topic, TOPIC_GUIDE["venue"]),
            "personality_id": effective_mood,
            **pers,
        },
        "hyperframes_timing_law": {
            "rule": "Start anticipatory whip/zoom 40-190ms BEFORE hit_s; land hard visual swap at 0ms tl.set ON hit_s; settle rebound 0-45ms AFTER hit_s.",
            "css_cue_helper": "Round cut times to frame index (hit_frame / fps); never interpolate ease across a hard drop.",
        },
        "master_shot_cuts": master_cuts,
        "drops": drops_out,
        "downbeats": downbeats_out,
        "kicks": kicks_out[:40],
        "snares": snares_out[:40],
        "onset_cuts": merged_onsets[:60],
        "sections": sections_out,
        "beats": beats_out,
        "envelope_30fps": envelope_30fps,
    }


# ---------------------------------------------------------------------------
# Reference Video Reverse-Engineer (Visual Cuts + Optical Motion + Audio Pair)
# ---------------------------------------------------------------------------

def analyze_reference_video(ref_video: Path, audio_plan: dict, out_dir: Path) -> dict:
    fps = audio_plan["fps"]
    cap = cv2.VideoCapture(str(ref_video))
    src_fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 1080)
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 1920)
    frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    cap.release()

    # 1) ffmpeg scene detector + 2) OpenCV HSV histogram delta peaks (catches whip/iris/flash transitions)
    p = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(ref_video), "-vf", "scdet=threshold=4.5:sc_pass=0", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace"
    )
    import re
    raw_cuts = []
    for line in p.stderr.splitlines():
        m = re.search(r"lavfi\.scd\.score:\s*([\d.]+),\s*lavfi\.scd\.time:\s*([\d.]+)", line)
        if m:
            raw_cuts.append((float(m.group(1)), float(m.group(2)), "scdet"))

    # HSV histogram transition peaks every frame (downscaled for speed)
    cap_h = cv2.VideoCapture(str(ref_video))
    prev_hist = None
    hist_diffs, hist_times = [], []
    f_idx = 0
    while True:
        ok, fr = cap_h.read()
        if not ok or fr is None:
            break
        small = cv2.resize(fr, (160, 284) if h >= w else (284, 160))
        hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [16, 16], [0, 180, 0, 256])
        cv2.normalize(hist, hist)
        t_cur = f_idx / float(src_fps)
        if prev_hist is not None:
            d = float(cv2.compareHist(prev_hist, hist, cv2.HISTCMP_BHATTACHARYYA))
            hist_diffs.append(d)
            hist_times.append(t_cur)
        prev_hist = hist
        f_idx += 1
    cap_h.release()

    if len(hist_diffs) > 5:
        hd_arr = np.asarray(hist_diffs, dtype=float)
        thresh = max(0.18, float(np.percentile(hd_arr, 94)))
        h_peaks, _ = find_peaks(hd_arr, height=thresh, distance=max(2, int(0.32 * src_fps)))
        for hp in h_peaks:
            raw_cuts.append((round(float(hd_arr[hp]) * 100.0, 1), float(hist_times[hp]), "hsv_transition"))

    raw_cuts.sort(key=lambda x: x[1])
    cuts = []
    for score, t_s, kind in raw_cuts:
        if t_s < 0.25:
            continue
        if not cuts or (t_s - cuts[-1]["t_s"]) >= 0.32:
            # Find nearest beat / onset / kick in audio_plan
            nearest_beat = min(audio_plan["beats"], key=lambda b: abs(b["time_s"] - t_s), default=None)
            nearest_onset = min(audio_plan["onset_cuts"], key=lambda o: abs(o["t"] - t_s), default=None)
            delta_beat_ms = round((t_s - nearest_beat["time_s"]) * 1000.0, 1) if nearest_beat else None
            delta_onset_ms = round((t_s - nearest_onset["t"]) * 1000.0, 1) if nearest_onset else None
            cuts.append({
                "t_s": round(t_s, 3),
                "frame_30fps": int(round(t_s * fps)),
                "detector": kind,
                "score": round(score, 1),
                "nearest_beat_s": nearest_beat["time_s"] if nearest_beat else None,
                "delta_to_beat_ms": delta_beat_ms,
                "delta_to_onset_ms": delta_onset_ms,
            })

    # Compute per-shot duration & visual rhythm summary + build contact sheet
    dur_s = audio_plan["duration_s"]
    boundaries = [0.0] + [c["t_s"] for c in cuts] + [dur_s]
    shots = []
    for i in range(len(boundaries) - 1):
        a, b = boundaries[i], boundaries[i + 1]
        shots.append({
            "shot": i + 1,
            "start_s": round(a, 3),
            "end_s": round(b, 3),
            "duration_s": round(b - a, 3),
            "mid_s": round((a + b) * 0.5, 3),
        })

    # Export clean reference storyboard contact sheet (up to 12 shots)
    sample_times = [round(s["start_s"] + min(0.15, s["duration_s"] * 0.35), 2) for s in shots[:12]]
    if sample_times:
        cap = cv2.VideoCapture(str(ref_video))
        thumbs = []
        for idx, t_s in enumerate(sample_times):
            cap.set(cv2.CAP_PROP_POS_MSEC, t_s * 1000.0)
            ok, frame = cap.read()
            if ok and frame is not None:
                th = cv2.resize(frame, (270, 480) if h >= w else (480, 270))
                cv2.rectangle(th, (6, 6), (138, 38), (15, 10, 12), -1)
                cv2.putText(th, f"#{idx+1} @{t_s:.2f}s", (12, 29), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 2)
                thumbs.append(th)
        cap.release()
        if thumbs:
            cols = min(4, len(thumbs))
            rows_n = int(np.ceil(len(thumbs) / cols))
            th_h, th_w = thumbs[0].shape[:2]
            sheet = np.zeros((rows_n * th_h, cols * th_w, 3), dtype=np.uint8)
            for idx, im in enumerate(thumbs):
                r_i, c_i = divmod(idx, cols)
                sheet[r_i * th_h:(r_i + 1) * th_h, c_i * th_w:(c_i + 1) * th_w] = im
            cv2.imwrite(str(out_dir / "ref_storyboard_sheet.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 90])

    return {
        "source_video": str(ref_video),
        "width": w,
        "height": h,
        "src_fps": round(float(src_fps), 2),
        "duration_s": round(dur_s, 3),
        "detected_visual_cuts": cuts,
        "shots": shots,
        "avg_shot_s": round(float(np.mean([s["duration_s"] for s in shots])), 3) if shots else dur_s,
        "storyboard_sheet": str(out_dir / "ref_storyboard_sheet.jpg") if sample_times else None,
    }


def write_hf_beat_js(plan: dict, dst_js: Path) -> None:
    compact = {
        "fps": plan["fps"],
        "bpm": plan["tempo_bpm"],
        "duration": plan["duration_s"],
        "personality": plan["classification"]["personality_id"],
        "drops": [d["t"] for d in plan["drops"]],
        "downbeats": [d["snapped_s"] for d in plan["downbeats"]],
        "cuts": plan["master_shot_cuts"],
        "env30": plan["envelope_30fps"],
    }
    js_src = (
        "// Auto-generated by AutoStore beat_director.py (Audio-First Clock)\n"
        f"window.RP_BEAT_PLAN = {json.dumps(compact, ensure_ascii=False)};\n"
        "window.rpBeatEnv = function(tSec, prop = 'bass') {\n"
        "  const idx = Math.max(0, Math.min(window.RP_BEAT_PLAN.env30.length - 1, Math.round(tSec * window.RP_BEAT_PLAN.fps)));\n"
        "  return (window.RP_BEAT_PLAN.env30[idx] || {})[prop] || 0;\n"
        "};\n"
    )
    dst_js.write_text(js_src, encoding="utf-8")


# ---------------------------------------------------------------------------
# Main CLI
# ---------------------------------------------------------------------------

def main() -> None:
    ap = argparse.ArgumentParser(description="AutoStore Audio-First Beat Director & Reference Analyzer")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--audio", type=Path, help="Input song / audio file (.mp3/.wav/.m4a)")
    src.add_argument("--from-video", type=Path, help="Input video to extract audio & optionally reverse-engineer")
    ap.add_argument("--analyze-reference", action="store_true", help="Analyze visual cuts, beat sync deltas, and export storyboard sheet from --from-video")
    ap.add_argument("--duration", type=float, default=15.0, help="Target clip length in seconds (default 15.0; ignored when --match-duration)")
    ap.add_argument("--match-duration", action="store_true", help="Match full duration of input video/audio")
    ap.add_argument("--start", default="auto", help="Start second in audio, or 'auto' to pick best viral hook->drop window")
    ap.add_argument("--topic", default="all", choices=["all", "drift", "ps5", "cafe", "cinema", "work", "venue"], help="Content topic for Motion x Topic choreography selection")
    ap.add_argument("--mood", default="auto", choices=["auto", "kinetic_sharp", "calm_sharp", "calm_soft", "kinetic_soft"], help="Override motion personality")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--beat-model", default="small0", choices=["small0", "final0", "librosa"], help="Beat tracker backend (v4.0: CPJKU beat_this)")
    ap.add_argument("--no-stems", action="store_true", help="Disable Demucs htdemucs stem separation")
    ap.add_argument("--out", type=Path, required=True, help="Output folder for beat_plan.json, beat_cues.js, song_window.wav")
    args = ap.parse_args()

    out_dir = args.out.resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        full_wav = tmp_dir / "full.wav"
        if args.from_video:
            ensure_wav(args.from_video.resolve(), full_wav, sr=44100)
            source_ref = str(args.from_video.resolve())
        else:
            ensure_wav(args.audio.resolve(), full_wav, sr=44100)
            source_ref = str(args.audio.resolve())

        r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(full_wav)])
        src_dur = float(r.stdout.strip() or 15.0)
        target_dur = src_dur if args.match_duration else args.duration

        if str(args.start).lower() == "auto" and not args.from_video:
            win = pick_viral_window(full_wav, target_dur)
            start_s = win["window_start_s"]
        else:
            start_s = 0.0 if str(args.start).lower() == "auto" else float(args.start)
            win = {
                "window_start_s": round(start_s, 3),
                "window_end_s": round(min(src_dur, start_s + target_dur), 3),
                "total_track_s": round(src_dur, 3),
                "reason": "Direct start anchor (from reference video or explicit --start)",
                "score": 1.0,
            }

        song_win_wav = out_dir / "song_window.wav"
        slice_wav(full_wav, start_s, target_dur, song_win_wav)

        plan = analyze_song_window(
            song_win_wav,
            fps=args.fps,
            topic=args.topic,
            mood_override=args.mood,
            stems_dir=out_dir / "stems",
            use_demucs=not args.no_stems,
            beat_model=args.beat_model,
        )
        plan["source"] = source_ref
        plan["viral_window"] = win
        plan["song_window_wav"] = str(song_win_wav)

        if args.from_video and args.analyze_reference:
            plan["reference_visual_blueprint"] = analyze_reference_video(args.from_video.resolve(), plan, out_dir)

        (out_dir / "beat_plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
        write_hf_beat_js(plan, out_dir / "beat_cues.js")

    summary = {
        "ok": True,
        "out_dir": str(out_dir),
        "bpm": plan["tempo_bpm"],
        "frames_per_beat": plan["frames_per_beat"],
        "personality": plan["classification"]["personality_id"],
        "matrix_cell": plan["classification"]["matrix_cell"],
        "window": plan["viral_window"],
        "drops_count": len(plan["drops"]),
        "master_cuts_count": len(plan["master_shot_cuts"]),
        "downbeats_count": len(plan["downbeats"]),
        "reference_cuts_count": len(plan.get("reference_visual_blueprint", {}).get("detected_visual_cuts", [])),
        "files": {
            "beat_plan_json": str(out_dir / "beat_plan.json"),
            "beat_cues_js": str(out_dir / "beat_cues.js"),
            "song_window_wav": str(out_dir / "song_window.wav"),
        },
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
