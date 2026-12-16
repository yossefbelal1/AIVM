#!/usr/bin/env python3
"""Multi-Brand Context Resolver & Client Workspace Scaffolder.

Resolves `--brand <slug>` seamlessly:
- `rp` (default): maps to `d:\\Dev WORK\\المهندس اكسبريس` without moving existing files.
- Any other `<slug>`: maps to `d:\\Dev WORK\\المهندس اكسبريس\\Clients\\<slug>`
  with completely isolated `00_Brand`, `01_Assets`, `01_Content_Planning`, `04_Rendered`, and `09_AI_Editor`.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import sys

_HERE = Path(__file__).absolute().parent
_TDIR = _HERE.parent if _HERE.name == "_shared_core" else _HERE
_RE_DIR = _TDIR / "reverse_engine"
if str(_RE_DIR) not in sys.path:
    sys.path.insert(0, str(_RE_DIR))
from paths import resolve_project_root  # noqa: E402

ENGINE_ROOT = resolve_project_root(__file__)
CLIENTS_DIR = ENGINE_ROOT / "Clients"


def _detect_default_slug(root: Path) -> str:
    cfg_p = root / "00_Brand" / "brand_config.json"
    if cfg_p.exists():
        try:
            return str(json.loads(cfg_p.read_text(encoding="utf-8-sig")).get("brand_slug") or "almohandes_express")
        except Exception:
            pass
    return "almohandes_express"


DEFAULT_BRAND_SLUG = _detect_default_slug(ENGINE_ROOT)


@dataclass
class BrandContext:
    slug: str
    root: Path
    shared_root: Path
    config: dict[str, Any]

    @property
    def brand_dir(self) -> Path:
        return self.root / "00_Brand"

    @property
    def store_info(self) -> Path:
        return self.brand_dir / "store_info.json"

    @property
    def fonts_dir(self) -> Path:
        local_fonts = self.brand_dir / "fonts"
        if local_fonts.exists() and any(local_fonts.glob("*.ttf")):
            return local_fonts
        return self.shared_root / "00_Brand" / "fonts"

    @property
    def logo_white(self) -> Path:
        p = self.brand_dir / "logo" / "logo_white_transparent.png"
        return p if p.exists() else (self.shared_root / "00_Brand" / "logo" / "logo_white_transparent.png")

    @property
    def logo_dark(self) -> Path:
        p = self.brand_dir / "logo" / "logo_burgundy_transparent.png"
        return p if p.exists() else (self.shared_root / "00_Brand" / "logo" / "logo_burgundy_transparent.png")

    @property
    def lessons_md(self) -> Path:
        return self.root / "09_AI_Editor" / "lessons.md"

    @property
    def perf_json(self) -> Path:
        return self.root / "09_AI_Editor" / "feedback" / "performance_48h.json"

    @property
    def scripts_dir(self) -> Path:
        return self.root / "01_Content_Planning" / "scripts"

    @property
    def handoffs_dir(self) -> Path:
        return self.root / "01_Content_Planning"

    @property
    def media_index(self) -> Path:
        return self.root / "01_Assets" / "Media_Catalog" / "00_Index" / "MEDIA_INDEX.json"

    @property
    def refs_index(self) -> Path:
        p = self.root / "09_AI_Editor" / "references" / "references_index.json"
        return p if p.exists() else (self.shared_root / "09_AI_Editor" / "references" / "references_index.json")

    @property
    def research_out_md(self) -> Path:
        return self.root / "09_AI_Editor" / "_research" / "today-topics.md"

    @property
    def rendered_dir(self) -> Path:
        return self.root / "04_Rendered"


def _slugify(val: str) -> str:
    clean = re.sub(r"[^a-z0-9_-]+", "_", val.strip().lower()).strip("_")
    if not clean:
        raise ValueError(f"Invalid brand slug: {val!r}")
    return clean


def resolve_brand_root(slug: str = DEFAULT_BRAND_SLUG) -> Path:
    s = _slugify(slug)
    if s in {DEFAULT_BRAND_SLUG, "default", "main"}:
        return ENGINE_ROOT
    return CLIENTS_DIR / s


def load_brand_context(slug: str = DEFAULT_BRAND_SLUG) -> BrandContext:
    s = _slugify(slug)
    root = resolve_brand_root(s)
    cfg_path = root / "00_Brand" / "brand_config.json"
    if not cfg_path.exists():
        raise FileNotFoundError(
            f"Brand config missing for '{s}': {cfg_path}. Run `brand_context.py init --slug {s} ...` first."
        )
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    return BrandContext(slug=s, root=root, shared_root=ENGINE_ROOT, config=cfg)


def list_brands() -> list[str]:
    brands = []
    if (ENGINE_ROOT / "00_Brand" / "brand_config.json").exists():
        brands.append(DEFAULT_BRAND_SLUG)
    if CLIENTS_DIR.exists():
        for d in sorted(CLIENTS_DIR.iterdir()):
            if d.is_dir() and (d / "00_Brand" / "brand_config.json").exists():
                brands.append(d.name)
    return brands


def init_brand_scaffold(
    slug: str,
    name: str,
    handle: str,
    city: str,
    *,
    geo: str = "EG",
    primary: str = "#1F2937",
    dark: str = "#111318",
    accent: str = "#D946EF",
    text_primary: str = "#FFFFFF",
    overwrite: bool = False,
) -> Path:
    s = _slugify(slug)
    if s == DEFAULT_BRAND_SLUG:
        raise ValueError(f"'{DEFAULT_BRAND_SLUG}' is the core primary brand and already lives at ENGINE_ROOT.")
    root = CLIENTS_DIR / s
    cfg_path = root / "00_Brand" / "brand_config.json"
    if cfg_path.exists() and not overwrite:
        raise FileExistsError(f"Brand '{s}' already exists at {root} (pass --overwrite to replace config).")

    for rel in [
        "00_Brand/logo",
        "00_Brand/fonts",
        "01_Assets/Media_Catalog/00_Index",
        "01_Content_Planning/scripts",
        "02_Raw_Footage",
        "03_Production",
        "04_Rendered/instagram",
        "04_Rendered/carousels",
        "09_AI_Editor/feedback",
        "09_AI_Editor/_research",
        "09_AI_Editor/references",
    ]:
        (root / rel).mkdir(parents=True, exist_ok=True)

    prefix = s.upper()
    cfg = {
        "schema_version": "1.0",
        "brand_slug": s,
        "brand_name": name,
        "brand_mark": name.split()[0],
        "handle": handle,
        "geo": geo,
        "language": "ar-EG",
        "subtitle_default": f"{name} · {city}",
        "palette": {
            "primary": primary,
            "dark_bases": [dark],
            "accents": [accent],
            "text_primary": text_primary,
            "text_soft": "#F3F5F8",
            "forbidden_colors": [
                {"rule": "pure_black", "pattern": "#000000\\b"}
            ],
        },
        "constraints": {
            "forbidden_phrases": [
                {"rule": "empty_boast", "pattern": "أجمد\\s*مكان|أفضل\\s*مكان\\s*في\\s*مصر"}
            ],
            "require_confirmed_pricing": True,
            "allowed_dims": [[1080, 1920], [1080, 1350], [1920, 1080]],
            "loudness_lufs_range": [-16.5, -13.5],
            "max_true_peak_dbtp": -1.4,
        },
        "series_styles": {
            "brand_story": {
                "eyebrow": f"{name.upper()} · القصة",
                "accent": accent,
                "scrim": f"linear-gradient(180deg, rgba(17,19,24,0.68) 0%, rgba(17,19,24,0.18) 45%, rgba(17,19,24,0.90) 100%)",
            },
            "product_spotlight": {
                "eyebrow": f"{name.upper()} · عرض مميز",
                "accent": primary,
                "scrim": f"linear-gradient(180deg, rgba(17,19,24,0.62) 0%, rgba(17,19,24,0.15) 45%, rgba(17,19,24,0.92) 100%)",
            },
            "pov_behind_scenes": {
                "eyebrow": "BEHIND THE SCENES · كواليسنا",
                "accent": "#F3F5F8",
                "scrim": f"linear-gradient(180deg, rgba(17,19,24,0.65) 0%, rgba(17,19,24,0.15) 45%, rgba(17,19,24,0.88) 100%)",
            },
        },
        "automation": {
            "weekly_target_pieces": 21,
            "ig_user_id_env": f"{prefix}_IG_USER_ID",
            "fb_page_id_env": f"{prefix}_FB_PAGE_ID",
            "meta_token_env": f"{prefix}_META_ACCESS_TOKEN",
            "r2_prefix": f"{s}/",
            "telegram_chat_id_env": f"{prefix}_TELEGRAM_CHAT_ID",
            "notify_handle": handle,
        },
    }
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False), encoding="utf-8")

    (root / "00_Brand" / "store_info.json").write_text(
        json.dumps(
            {
                "brand_name": name,
                "handle": handle,
                "city": city,
                "pricing": {},
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    (root / "00_Brand" / "brand_guidelines.md").write_text(
        f"# {name} ({handle}) Brand Guidelines\n\n- Primary: `{primary}` · Dark Base: `{dark}` · Accent: `{accent}`\n- Never use pure `#000000` black.\n",
        encoding="utf-8",
    )
    (root / "00_Brand" / "Creative_Bible.md").write_text(
        f"# {name} Creative Bible\n\n- City: {city}\n- Handle: {handle}\n",
        encoding="utf-8",
    )
    (root / "09_AI_Editor" / "lessons.md").write_text(
        f"# lessons.md — {name} (`{s}`)\n\n## 1. Brand Rules\n1. Zero boxes behind captions (`FB-006`).\n2. Always match copy strictly to `00_Brand/store_info.json`.\n\n## 2. Agent 6 Performance Log\n",
        encoding="utf-8",
    )
    (root / "09_AI_Editor" / "feedback" / "preferences.md").write_text(
        f"# Preferences — {name}\n\n- Default dark canvas: `{dark}`\n",
        encoding="utf-8",
    )
    (root / "01_Assets" / "Media_Catalog" / "00_Index" / "MEDIA_INDEX.json").write_text(
        json.dumps({"brand_slug": s, "total_assets": 0, "categories": {}, "items": []}, indent=2),
        encoding="utf-8",
    )
    return root


def export_brands_registry() -> list[dict[str, Any]]:
    rows = []
    for slug in list_brands():
        ctx = load_brand_context(slug)
        auto = ctx.config.get("automation", {})
        rows.append({
            "brand_slug": ctx.slug,
            "brand_name": ctx.config.get("brand_name", ctx.slug),
            "handle": ctx.config.get("handle", ""),
            "geo": ctx.config.get("geo", "EG"),
            "primary_color": ctx.config.get("palette", {}).get("primary", ""),
            "r2_prefix": auto.get("r2_prefix", f"{ctx.slug}/"),
            "ig_user_id_env": auto.get("ig_user_id_env", ""),
            "fb_page_id_env": auto.get("fb_page_id_env", ""),
            "meta_token_env": auto.get("meta_token_env", ""),
            "telegram_chat_id_env": auto.get("telegram_chat_id_env", ""),
            "weekly_target_pieces": auto.get("weekly_target_pieces", 0),
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Manage Multi-Brand contexts and client scaffolds.")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list", help="List configured brands")

    p_show = sub.add_parser("show", help="Print resolved BrandContext paths & config")
    p_show.add_argument("--brand", default=DEFAULT_BRAND_SLUG)

    p_init = sub.add_parser("init", help="Create isolated client workspace under Clients/<slug>/")
    p_init.add_argument("--slug", required=True)
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--handle", required=True)
    p_init.add_argument("--city", required=True)
    p_init.add_argument("--geo", default="EG")
    p_init.add_argument("--primary", default="#1F2937")
    p_init.add_argument("--dark", default="#111318")
    p_init.add_argument("--accent", default="#D946EF")
    p_init.add_argument("--overwrite", action="store_true")

    sub.add_parser("registry", help="Export N8N Brands_Registry rows (non-secret metadata only)")

    args = ap.parse_args()
    if args.cmd == "list":
        print(json.dumps({"brands": list_brands()}, indent=2, ensure_ascii=False))
    elif args.cmd == "show":
        ctx = load_brand_context(args.brand)
        print(json.dumps({
            "slug": ctx.slug,
            "root": str(ctx.root),
            "store_info": str(ctx.store_info),
            "lessons_md": str(ctx.lessons_md),
            "perf_json": str(ctx.perf_json),
            "series_keys": list(ctx.config.get("series_styles", {}).keys()),
        }, indent=2, ensure_ascii=False))
    elif args.cmd == "init":
        root = init_brand_scaffold(
            args.slug, args.name, args.handle, args.city,
            geo=args.geo, primary=args.primary, dark=args.dark, accent=args.accent,
            overwrite=args.overwrite,
        )
        print(json.dumps({"ok": True, "slug": args.slug, "root": str(root)}, indent=2, ensure_ascii=False))
    else:
        print(json.dumps({"brands_registry": export_brands_registry()}, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
