#!/usr/bin/env python3
"""Synced wrapper -> _shared_core.view_eyecannndy_reference (D:\\Dev WORK\\_SharedStudioCore\\tools)."""
import importlib, sys
from pathlib import Path
_TDIR = str(Path(__file__).absolute().parent)
if _TDIR not in sys.path:
    sys.path.insert(0, _TDIR)
_mod = importlib.import_module("_shared_core.view_eyecannndy_reference")
if __name__ == "__main__":
    raise SystemExit(_mod.main())
sys.modules[__name__] = _mod
