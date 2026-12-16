#!/usr/bin/env python3
"""v5.0 Layer-1 Neutral Resource Governor (`resource_governor.py`).

Prevents OS freezes, pagefile thrashing, DWM/display stalls, and PyTorch/ONNX
CPU/RAM hoarding on 16GB RAM + 4GB VRAM Windows laptops:
  1. OS Low-Impact Priority (`BELOW_NORMAL_PRIORITY_CLASS` = 0x00004000) for current
     process and all spawned subprocesses (`ffmpeg`, `effectcraft-cli`, Python workers).
  2. Strict CPU Thread Cap (`OMP/MKL/OPENBLAS/TORCH=3`, `cv2=2`, `ORT intra_op=3`).
  3. Memory Preflight Gate (probing live Windows `GlobalMemoryStatusEx` physical &
     commit headroom, cleaning `_tmp*`, triggering `eco_mode` if < threshold).
  4. GPU Cooldown & Cache Flush (`gc.collect()`, `torch.cuda.empty_cache()`, 1.0-1.5s sleep).
  5. Ephemeral Subprocess Isolation (`run_isolated_stage`) so PyTorch/DINOv2/YOLOE/BiRefNet
     return 100% of allocated RAM & VRAM to Windows immediately on stage exit.
"""

from __future__ import annotations

import ctypes
import gc
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
IDLE_PRIORITY_CLASS = 0x00000040
DEFAULT_THREAD_CAP = 3
DEFAULT_CV_THREADS = 2
DEFAULT_MIN_FREE_RAM_GB = 2.5

# Quarter-pixel proxy target for optical flow, RANSAC, YOLOE/BiRefNet masks, DINOv2
PROXY_W = 540
PROXY_H = 960


class _MEMORYSTATUSEX(ctypes.Structure):
    _fields_ = [
        ("dwLength", ctypes.c_ulong),
        ("dwMemoryLoad", ctypes.c_ulong),
        ("ullTotalPhys", ctypes.c_ulonglong),
        ("ullAvailPhys", ctypes.c_ulonglong),
        ("ullTotalPageFile", ctypes.c_ulonglong),
        ("ullAvailPageFile", ctypes.c_ulonglong),
        ("ullTotalVirtual", ctypes.c_ulonglong),
        ("ullAvailVirtual", ctypes.c_ulonglong),
        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
    ]


def probe_system_memory() -> dict[str, float]:
    """Read real-time physical RAM and Windows commit charge via Win32 GlobalMemoryStatusEx."""
    if os.name == "nt":
        try:
            stat = _MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(_MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                tot_phys_mb = stat.ullTotalPhys / (1024.0 * 1024.0)
                avail_phys_mb = stat.ullAvailPhys / (1024.0 * 1024.0)
                tot_commit_mb = stat.ullTotalPageFile / (1024.0 * 1024.0)
                avail_commit_mb = stat.ullAvailPageFile / (1024.0 * 1024.0)
                return {
                    "total_ram_mb": round(tot_phys_mb, 1),
                    "free_ram_mb": round(avail_phys_mb, 1),
                    "used_ram_mb": round(tot_phys_mb - avail_phys_mb, 1),
                    "memory_load_pct": float(stat.dwMemoryLoad),
                    "commit_limit_mb": round(tot_commit_mb, 1),
                    "commit_avail_mb": round(avail_commit_mb, 1),
                    "commit_used_mb": round(tot_commit_mb - avail_commit_mb, 1),
                }
        except Exception:
            pass
    return {
        "total_ram_mb": 0.0,
        "free_ram_mb": 0.0,
        "used_ram_mb": 0.0,
        "memory_load_pct": 0.0,
        "commit_limit_mb": 0.0,
        "commit_avail_mb": 0.0,
        "commit_used_mb": 0.0,
    }


def probe_gpu_vram_mb() -> dict[str, float]:
    """Query live RTX VRAM usage via nvidia-smi without spinning up PyTorch."""
    try:
        r = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.used,memory.free,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=5,
        )
        if r.returncode == 0 and r.stdout.strip():
            parts = [p.strip() for p in r.stdout.strip().splitlines()[0].split(",")]
            if len(parts) >= 4:
                return {
                    "gpu": parts[0],
                    "used_mb": float(parts[1]),
                    "free_mb": float(parts[2]),
                    "total_mb": float(parts[3]),
                }
    except Exception:
        pass
    return {"used_mb": 0.0, "free_mb": 0.0, "total_mb": 0.0}


def _setup_win32_priority_api() -> tuple[Any, Any, Any]:
    from ctypes import wintypes
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.argtypes = []
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    k32.GetPriorityClass.argtypes = [wintypes.HANDLE]
    k32.GetPriorityClass.restype = wintypes.DWORD
    k32.SetPriorityClass.argtypes = [wintypes.HANDLE, wintypes.DWORD]
    k32.SetPriorityClass.restype = wintypes.BOOL
    return k32.GetCurrentProcess, k32.GetPriorityClass, k32.SetPriorityClass


def get_process_priority_name() -> str:
    if os.name != "nt":
        return "POSIX"
    try:
        get_proc, get_prio, _ = _setup_win32_priority_api()
        pc = int(get_prio(get_proc()))
        names = {
            0x00000040: "IDLE",
            0x00004000: "BELOW_NORMAL",
            0x00000020: "NORMAL",
            0x00008000: "ABOVE_NORMAL",
            0x00000080: "HIGH",
        }
        return names.get(pc, hex(pc))
    except Exception:
        return "UNKNOWN"


def set_low_impact_priority(below_normal: bool = True) -> bool:
    """Lower current process CPU/IO scheduling priority so Windows DWM & UI stay snappy."""
    if os.name != "nt":
        return False
    try:
        get_proc, _, set_prio = _setup_win32_priority_api()
        cls = BELOW_NORMAL_PRIORITY_CLASS if below_normal else IDLE_PRIORITY_CLASS
        return bool(set_prio(get_proc(), cls))
    except Exception:
        return False


def cap_cpu_threads(max_threads: int = DEFAULT_THREAD_CAP, cv_threads: int = DEFAULT_CV_THREADS) -> dict[str, int]:
    """Enforce hard thread limits across BLAS, OpenMP, PyTorch, and OpenCV."""
    t_str = str(max(1, int(max_threads)))
    for var in (
        "OMP_NUM_THREADS",
        "MKL_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "NUMEXPR_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "ORT_INTRA_OP_NUM_THREADS",
    ):
        os.environ[var] = t_str
    os.environ["ORT_INTER_OP_NUM_THREADS"] = "1"
    os.environ["OMP_WAIT_POLICY"] = "PASSIVE"

    try:
        import cv2
        cv2.setNumThreads(max(1, int(cv_threads)))
    except Exception:
        pass

    if "torch" in sys.modules:
        try:
            import torch
            torch.set_num_threads(max(1, int(max_threads)))
            torch.set_num_interop_threads(1)
        except Exception:
            pass

    return {"cpu_threads_cap": int(max_threads), "cv2_threads_cap": int(cv_threads)}


def make_ort_session_options(intra_threads: int = DEFAULT_THREAD_CAP) -> Any:
    """Build low-overhead ONNX Runtime SessionOptions capped to <= 3 intra threads."""
    import onnxruntime as ort
    so = ort.SessionOptions()
    so.intra_op_num_threads = max(1, int(intra_threads))
    so.inter_op_num_threads = 1
    so.enable_mem_pattern = False  # Prevents arena retention spikes across variable image sizes
    so.enable_cpu_mem_arena = False
    return so


def cleanup_temp_files(root_dir: Path | None = None, patterns: tuple[str, ...] = ("_tmp_*", "_cap_pngs", "_cv_tmp*")) -> int:
    """Safely prune stale transient scratch folders/files without touching rendered outputs."""
    removed = 0
    if root_dir and root_dir.exists():
        for pat in patterns:
            for p in root_dir.rglob(pat):
                try:
                    if p.is_file():
                        p.unlink(missing_ok=True)
                        removed += 1
                    elif p.is_dir():
                        shutil.rmtree(p, ignore_errors=True)
                        removed += 1
                except Exception:
                    pass
    return removed


def preflight_memory_gate(
    min_free_gb: float = DEFAULT_MIN_FREE_RAM_GB,
    cleanup_dir: Path | None = None,
    max_wait_s: float = 12.0,
) -> dict[str, Any]:
    """Verify sufficient free RAM & commit headroom before ML/render work; auto-trigger eco_mode if tight."""
    snap = probe_system_memory()
    min_free_mb = float(min_free_gb) * 1024.0
    eco_mode = False
    cleaned = 0

    if snap["free_ram_mb"] > 0 and snap["free_ram_mb"] < min_free_mb:
        gc.collect()
        if cleanup_dir is not None:
            cleaned = cleanup_temp_files(cleanup_dir)
        deadline = time.time() + max_wait_s
        while time.time() < deadline:
            time.sleep(1.5)
            snap = probe_system_memory()
            if snap["free_ram_mb"] >= min_free_mb:
                break
        if snap["free_ram_mb"] < min_free_mb:
            eco_mode = True

    return {
        "preflight_ok": True,
        "eco_mode": eco_mode,
        "cleaned_items": cleaned,
        "min_free_gb": min_free_gb,
        **snap,
    }


def gpu_cooldown(delay_s: float = 1.2) -> dict[str, Any]:
    """Release Python/Torch CUDA caches cleanly and yield GPU driver for 1.0-1.5s to prevent TDR stalls."""
    gc.collect()
    if "torch" in sys.modules:
        try:
            import torch
            if torch.cuda.is_available():
                torch.cuda.synchronize()
                torch.cuda.empty_cache()
                torch.cuda.ipc_collect()
        except Exception:
            pass
    if delay_s > 0:
        time.sleep(float(delay_s))
    return {
        "ram": probe_system_memory(),
        "vram": probe_gpu_vram_mb(),
    }


def low_impact_popen_kwargs() -> dict[str, Any]:
    """Subprocess kwargs ensuring child processes inherit BELOW_NORMAL priority & capped threads."""
    env = os.environ.copy()
    for var in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS", "TORCH_NUM_THREADS"):
        env[var] = str(DEFAULT_THREAD_CAP)
    env["ORT_INTRA_OP_NUM_THREADS"] = str(DEFAULT_THREAD_CAP)
    env["ORT_INTER_OP_NUM_THREADS"] = "1"
    kwargs: dict[str, Any] = {"env": env}
    if os.name == "nt":
        kwargs["creationflags"] = BELOW_NORMAL_PRIORITY_CLASS
    return kwargs


def run_governed_subprocess(
    cmd: list[str],
    cwd: Path | None = None,
    timeout: int | None = None,
    cooldown_s: float = 1.2,
    min_free_gb: float = DEFAULT_MIN_FREE_RAM_GB,
    input_text: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run any heavy tool (`ffmpeg`, `effectcraft-cli`, isolated ML worker) under OS priority + memory gate."""
    preflight_memory_gate(min_free_gb=min_free_gb, max_wait_s=8.0)
    kw = low_impact_popen_kwargs()
    proc = subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        input=input_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        **kw,
    )
    gpu_cooldown(delay_s=cooldown_s)
    return proc


def run_isolated_stage(
    script_path: Path,
    args: list[str],
    stage_name: str = "stage",
    cooldown_s: float = 1.2,
    min_free_gb: float = DEFAULT_MIN_FREE_RAM_GB,
) -> dict[str, Any]:
    """Execute a heavy ML stage (`YOLOE`, `BiRefNet`, `DINOv2`) in an ephemeral subprocess.

    Windows does not reliably reclaim PyTorch/CUDA/ONNX heap arenas inside a long-lived
    process even after `del model`. Running each heavy stage in a short-lived subprocess
    guarantees instant 100% OS RAM + VRAM reclamation on exit.
    """
    mem_before = probe_system_memory()
    vram_before = probe_gpu_vram_mb()
    t0 = time.time()
    cmd = [sys.executable, str(script_path)] + args
    proc = run_governed_subprocess(cmd, cooldown_s=cooldown_s, min_free_gb=min_free_gb)
    mem_after = probe_system_memory()
    vram_after = probe_gpu_vram_mb()
    if proc.returncode != 0:
        raise RuntimeError(f"Isolated stage '{stage_name}' failed (rc={proc.returncode}):\n{proc.stderr[-1000:]}\n{proc.stdout[-500:]}")
    return {
        "stage": stage_name,
        "elapsed_s": round(time.time() - t0, 2),
        "ram_before_mb": mem_before["free_ram_mb"],
        "ram_after_mb": mem_after["free_ram_mb"],
        "vram_before_mb": vram_before.get("used_mb", 0.0),
        "vram_after_mb": vram_after.get("used_mb", 0.0),
        "stdout": proc.stdout.strip(),
        "stdout_tail": proc.stdout.strip()[-600:],
    }


def govern_runtime(
    max_threads: int = DEFAULT_THREAD_CAP,
    cv_threads: int = DEFAULT_CV_THREADS,
    min_free_gb: float = DEFAULT_MIN_FREE_RAM_GB,
    cleanup_dir: Path | None = None,
) -> dict[str, Any]:
    """One-call initializer placed at top of every heavy pipeline entrypoint."""
    cap_info = cap_cpu_threads(max_threads=max_threads, cv_threads=cv_threads)
    prio_ok = set_low_impact_priority(below_normal=True)
    mem_info = preflight_memory_gate(min_free_gb=min_free_gb, cleanup_dir=cleanup_dir)
    return {
        "governed": True,
        "priority": get_process_priority_name() if prio_ok else "UNCHANGED",
        **cap_info,
        "memory": mem_info,
        "vram": probe_gpu_vram_mb(),
    }


def resize_to_proxy(frame_bgr: Any, proxy_w: int = PROXY_W, proxy_h: int = PROXY_H) -> Any:
    """Downscale any frame cleanly to 540x960 quarter-pixel proxy (preserving aspect or fit)."""
    import cv2
    fh, fw = frame_bgr.shape[:2]
    if fw == proxy_w and fh == proxy_h:
        return frame_bgr
    return cv2.resize(frame_bgr, (proxy_w, proxy_h), interpolation=cv2.INTER_AREA)


if __name__ == "__main__":
    info = govern_runtime()
    print(json.dumps(info, indent=2, ensure_ascii=False))
