"""Portable Path Resolver for Global `reverse_engine` & Shared Studio Core.

Allows `reverse_engine/` and `_shared_core/` to live in `D:\\Dev WORK\\_SharedStudioCore`
and be mounted via NTFS Junctions into ANY client workspace (`المهندس اكسبريس`,
`GamingStore` RP, etc.) while ALWAYS resolving to the calling client's root.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path


def resolve_project_root(hint_file: str | Path | None = None, workspace: Path | None = None) -> Path:
    """Resolve the active client project root WITHOUT collapsing NTFS Junctions."""
    if workspace:
        return Path(workspace).absolute()
    for env_key in ("STUDIO_PROJECT_ROOT", "VIDEO_REVERSE_WORKSPACE"):
        env_w = os.environ.get(env_key)
        if env_w:
            p = Path(env_w).absolute()
            if (p / "00_Brand" / "brand_config.json").exists() or p.exists():
                return p

    # Walk parents of hint_file (__file__.absolute()) & sys.argv[0] WITHOUT resolving junctions
    probes: list[Path] = []
    if hint_file is not None:
        probes.append(Path(hint_file).absolute())
    if sys.argv and sys.argv[0] not in ("", "-c", "-"):
        probes.append(Path(sys.argv[0]).absolute())
    probes.append(Path.cwd().absolute())

    for p in probes:
        for anc in (p, *p.parents):
            if (anc / "00_Brand" / "brand_config.json").exists():
                return anc

    # Structural fallback if invoked before brand_config exists
    if hint_file is not None:
        hp = Path(hint_file).absolute().parent
        for anc in (hp, *hp.parents):
            if anc.name == "08_Templates" and anc.parent.exists():
                return anc.parent
    return Path.cwd().absolute()


def resolve_workspace(workspace: Path | None = None) -> Path:
    return resolve_project_root(hint_file=__file__, workspace=workspace)


def resolve_library_root(library_path: Path | None = None, workspace: Path | None = None) -> Path:
    if library_path:
        return Path(library_path).absolute()
    env_l = os.environ.get("VIDEO_REVERSE_LIB")
    if env_l:
        return Path(env_l).absolute()
    ws = resolve_workspace(workspace)
    return ws / "09_AI_Editor" / "references"
