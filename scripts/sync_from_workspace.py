#!/usr/bin/env python3
"""Sync clean code, Agency OS Markdown files, playbooks, and configs into the AIVM Git repository.

Excludes all raw media, large binaries, AI model weights, caches, backups, and secrets,
then runs syntax checks and a secret/size audit before staging.
"""

from __future__ import annotations

import json
import py_compile
import re
import shutil
import sys
from pathlib import Path

AIVM_ROOT = Path(__file__).resolve().parent.parent
WORK_ROOT = AIVM_ROOT.parent
SHARED_CORE = WORK_ROOT / "_SharedStudioCore"
CLIENT_DIR = WORK_ROOT / "المهندس اكسبريس"

SKIP_DIRS = {
    "__pycache__", "_backup_pre_shared_v70", "_backup_pre_v2", "_backup_pre_v2_5",
    "_shared_core", "reverse_engine", "sfx_pro_transitions", "Sorted", "stems",
    "story_batches", "pinterest", "03_Reels", "analysis_frames",
}
MEDIA_EXTS = {
    ".mp4", ".mov", ".avi", ".mkv", ".wav", ".mp3", ".ogg", ".flac", ".m4a",
    ".aac", ".onnx", ".pt", ".pth", ".bin", ".npz", ".npy", ".zip", ".exe", ".dll",
    ".jpg", ".jpeg", ".png", ".webp", ".ecproj", ".ttf", ".otf", ".pyc", ".log",
}
SECRET_RE = re.compile(
    r"(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9\-_]{20,}|"
    r"AIza[0-9A-Za-z\-_]{30,}|glpat-[A-Za-z0-9\-_]{20,}|xox[baprs]-[A-Za-z0-9\-]{10,}|"
    r"-----BEGIN [A-Z ]+PRIVATE KEY-----)"
)


def _copy_tree_filtered(src: Path, dst: Path, allowed_exts: set[str] | None = None, max_bytes: int = 4 * 1024 * 1024) -> int:
    if not src.exists():
        return 0
    copied = 0
    for item in src.rglob("*"):
        if not item.is_file():
            continue
        rel = item.relative_to(src)
        if any(part in SKIP_DIRS or part.startswith("_backup") for part in rel.parts):
            continue
        ext = item.suffix.lower()
        if ext in MEDIA_EXTS:
            continue
        if allowed_exts is not None and ext not in allowed_exts:
            continue
        if item.stat().st_size > max_bytes:
            continue
        target = dst / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(item, target)
        copied += 1
    return copied


def main() -> int:
    counts: dict[str, int] = {}

    # 1. Shared multi-brand studio core
    counts["core_tools"] = _copy_tree_filtered(SHARED_CORE / "tools", AIVM_ROOT / "core" / "tools", {".py", ".json", ".md"})
    counts["core_reverse_engine"] = _copy_tree_filtered(SHARED_CORE / "reverse_engine", AIVM_ROOT / "core" / "reverse_engine", {".py", ".json", ".md"})
    counts["core_skills"] = _copy_tree_filtered(SHARED_CORE / "skills", AIVM_ROOT / "core" / "skills", {".md", ".py", ".json"})

    # 2. Agency OS (100% Markdown team) & 2026 Playbooks
    counts["agency_os"] = _copy_tree_filtered(CLIENT_DIR / "09_AI_Editor" / "agency", AIVM_ROOT / "agency", {".md"})
    for fn in [
        "CONSTRAINTS.md",
    ]:
        sp = CLIENT_DIR / fn
        if sp.exists():
            (AIVM_ROOT / "playbooks" / fn).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sp, AIVM_ROOT / "playbooks" / fn)
    for item in (CLIENT_DIR / "09_AI_Editor").iterdir():
        if item.is_file() and item.suffix.lower() in {".md", ".html"}:
            dst = AIVM_ROOT / "playbooks" / item.name
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, dst)
    counts["playbooks_presets"] = _copy_tree_filtered(CLIENT_DIR / "09_AI_Editor" / "presets", AIVM_ROOT / "playbooks" / "presets")
    counts["playbooks_director_brain"] = _copy_tree_filtered(CLIENT_DIR / "09_AI_Editor" / "director_brain", AIVM_ROOT / "playbooks" / "director_brain")
    counts["playbooks_feedback"] = _copy_tree_filtered(CLIENT_DIR / "09_AI_Editor" / "feedback", AIVM_ROOT / "playbooks" / "feedback")
    counts["playbooks_refs"] = _copy_tree_filtered(CLIENT_DIR / "09_AI_Editor" / "references", AIVM_ROOT / "playbooks" / "references", {".md", ".json", ".txt"}, max_bytes=512 * 1024)

    # 3. Templates & skills (top-level .py wrappers/builders, excluding junctions & backups)
    tpl_dst = AIVM_ROOT / "templates"
    tpl_dst.mkdir(parents=True, exist_ok=True)
    tpl_cnt = 0
    for f in (CLIENT_DIR / "08_Templates").iterdir():
        if f.is_file() and f.suffix.lower() in {".py", ".json", ".md"}:
            shutil.copy2(f, tpl_dst / f.name)
            tpl_cnt += 1
    counts["templates"] = tpl_cnt
    counts["skills"] = _copy_tree_filtered(CLIENT_DIR / ".agents" / "skills", AIVM_ROOT / "skills", {".md", ".py", ".json", ".txt"})

    # 4. Lightweight client profile & planning docs (no raw footage/models)
    cl_dst = AIVM_ROOT / "clients" / "almohandes_express"
    counts["client_brand"] = _copy_tree_filtered(CLIENT_DIR / "00_Brand", cl_dst / "00_Brand", {".json", ".md"})
    counts["client_planning"] = _copy_tree_filtered(CLIENT_DIR / "01_Content_Planning", cl_dst / "01_Content_Planning", {".md", ".json"})
    counts["client_projects_md"] = _copy_tree_filtered(CLIENT_DIR / "03_Production" / "projects", cl_dst / "projects", {".md"})
    counts["client_index"] = _copy_tree_filtered(CLIENT_DIR / "01_Assets" / "Media_Catalog" / "00_Index", cl_dst / "01_Assets" / "Media_Catalog" / "00_Index", {".md", ".json"})

    # 5. Lightweight visual preview sheet for README
    preview_src = CLIENT_DIR / "04_Rendered" / "posts" / "ALL_10_POSTS_CONTACT_SHEET.jpg"
    if preview_src.exists():
        (AIVM_ROOT / "previews").mkdir(parents=True, exist_ok=True)
        shutil.copy2(preview_src, AIVM_ROOT / "previews" / "posts_showcase.jpg")

    # 6. Pre-push QA: py_compile + secret scan + file size check
    py_errors: list[str] = []
    secret_hits: list[str] = []
    oversize_files: list[str] = []
    for f in AIVM_ROOT.rglob("*"):
        if not f.is_file() or ".git" in f.parts:
            continue
        if f.stat().st_size > 10 * 1024 * 1024:
            oversize_files.append(f"{f.relative_to(AIVM_ROOT)} ({f.stat().st_size // (1024*1024)} MB)")
        if f.suffix.lower() == ".py":
            try:
                py_compile.compile(str(f), doraise=True)
            except py_compile.PyCompileError as exc:
                py_errors.append(str(exc))
        if f.suffix.lower() in {".py", ".md", ".json", ".jsx", ".txt", ".html"}:
            if f.name == "sync_from_workspace.py":
                continue
            txt = f.read_text(encoding="utf-8", errors="ignore")
            if SECRET_RE.search(txt):
                secret_hits.append(str(f.relative_to(AIVM_ROOT)))

    report = {
        "ok": not (py_errors or secret_hits or oversize_files),
        "synced_counts": counts,
        "py_compile_errors": py_errors,
        "secret_hits": secret_hits,
        "oversize_files": oversize_files,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
