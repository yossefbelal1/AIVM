#!/usr/bin/env python3
"""Build clean_segments_index.json and 3-Tier pre-graded asset cache for المهندس إكسبريس.

Tiers:
- Tier 1 (hd_1080x1920): Curated full-screen 30fps -g 30 clean slices (workshop, oils, tools, diagnostics).
- Tier 2 (bento_360x640): Bento-safe 360x640 slots for multi-column & split compositions.
- Tier 3 (photos_960x1280): Normalized 960x1280 JPGs from photos_jpg/ for Photo Beat-Burst & 2.5D parallax.
"""

from __future__ import annotations

import concurrent.futures
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "02_Raw_Footage"
JPG_DIR = RAW_DIR / "photos_jpg"
CATALOG_DIR = ROOT / "01_Assets" / "Media_Catalog" / "00_Index"
CACHE_DIR = ROOT / "03_Production" / "_cache_graded"

# Engineering / Automotive Grade (Gunmetal contrast + subtle warm amber highlights + 2.5% anti-banding grain)
DARK_VF = (
    "scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,"
    "eq=contrast=1.08:brightness=-0.03:saturation=0.95,"
    "colorbalance=rs=0.02:bs=-0.01,noise=alls=2.5:allf=t+u"
)
SHOP_VF = (
    "scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,"
    "eq=contrast=1.06:brightness=-0.02:saturation=1.02,"
    "colorbalance=rs=0.02:bs=-0.02,noise=alls=2.5:allf=t+u"
)
NOIR_VF = (
    "scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},fps=30,"
    "hue=s=0,eq=contrast=1.18:brightness=-0.08,noise=alls=3:allf=t+u"
)


def _encode_slice(src: Path, ss: float, dur: float, out_path: Path, grade: str, w: int, h: int) -> None:
    if out_path.exists() and out_path.stat().st_size > 10_000:
        return
    vf_tpl = {"dark": DARK_VF, "shop": SHOP_VF, "noir": NOIR_VF}[grade]
    vf = vf_tpl.format(w=w, h=h)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-ss", f"{ss:.2f}", "-t", f"{dur:.2f}",
        "-i", str(src), "-an", "-vf", vf,
        "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", "-g", "30", "-keyint_min", "30",
        str(out_path),
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed for {out_path.name}: {r.stderr[-300:]}")


def _cache_photo(src: Path, out_path: Path) -> None:
    if out_path.exists() and out_path.stat().st_size > 5_000:
        return
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-v", "error", "-i", str(src),
        "-vf", "scale=960:1280:force_original_aspect_ratio=increase,crop=960:1280",
        "-q:v", "2", "-update", "1", "-frames:v", "1", str(out_path),
    ]
    subprocess.run(cmd, check=True)


TIER1_HD_CLEAN_SLICES = [
    {"id": "hd_sign_noir_hook", "file": "IMG_3965.MOV", "ss": 0.0, "dur": 3.5, "grade": "noir", "tag": "storefront_sign_noir", "note": "Noir pre-hook close-up of المهندس إكسبريس sign"},
    {"id": "hd_sign_color", "file": "IMG_3963.MOV", "ss": 0.0, "dur": 4.2, "grade": "shop", "tag": "storefront_sign", "note": "Exterior storefront sign + Mannol flag"},
    {"id": "hd_sign_car_bay", "file": "IMG_3968.MOV", "ss": 0.0, "dur": 4.5, "grade": "shop", "tag": "bay_entry", "note": "Kia Sportage inside bay under sign"},
    {"id": "hd_oil_shelves_pan", "file": "IMG_3956.MOV", "ss": 0.0, "dur": 5.0, "grade": "shop", "tag": "oil_shelves", "note": "Oil brands shelves pan"},
    {"id": "hd_oil_castrol_mobil", "file": "IMG_3962.MOV", "ss": 0.0, "dur": 4.5, "grade": "shop", "tag": "castrol_mobil", "note": "Castrol & Mobil shelves tilt"},
    {"id": "hd_mannol_rack", "file": "IMG_3960.MOV", "ss": 0.0, "dur": 2.4, "grade": "shop", "tag": "mannol_coolant", "note": "Mannol Legend + AF12+/AG13 coolant rack"},
    {"id": "hd_filters_shelf", "file": "IMG_3957.MOV", "ss": 0.0, "dur": 4.5, "grade": "shop", "tag": "filters_shelf", "note": "Filters & additives shelf pan"},
    {"id": "hd_bay_car_enter", "file": "IMG_3971.MOV", "ss": 0.5, "dur": 4.5, "grade": "shop", "tag": "car_enter_bay", "note": "Car entering glossy clean bay"},
    {"id": "hd_car_lift_raise", "file": "IMG_3991.MOV", "ss": 8.0, "dur": 5.0, "grade": "dark", "tag": "lift_raise", "note": "Kia Sportage rising on BRIGHT lift"},
    {"id": "hd_oil_drain_funnel", "file": "IMG_4021.MOV", "ss": 0.5, "dur": 4.5, "grade": "dark", "tag": "oil_drain", "note": "Old engine oil draining into funnel"},
    {"id": "hd_oil_extractor_glass", "file": "IMG_4022.MOV", "ss": 2.0, "dur": 4.5, "grade": "shop", "tag": "oil_extractor", "note": "Pneumatic transparent glass oil chamber"},
    {"id": "hd_oil_filter_wrench", "file": "IMG_4028.MOV", "ss": 1.0, "dur": 4.5, "grade": "dark", "tag": "oil_filter", "note": "Removing/tightening oil filter under engine"},
    {"id": "hd_oil_pour_macro", "file": "IMG_4029.MOV", "ss": 0.0, "dur": 4.1, "grade": "shop", "tag": "oil_pour", "note": "Pouring fresh golden oil through funnel"},
    {"id": "hd_engine_chem_spray", "file": "IMG_3986.MOV", "ss": 1.0, "dur": 4.5, "grade": "dark", "tag": "engine_wash", "note": "Technician chemical spraying engine bay"},
    {"id": "hd_engine_spray_macro", "file": "IMG_3987.MOV", "ss": 0.5, "dur": 4.5, "grade": "dark", "tag": "engine_wash_macro", "note": "Close-up chemical spray on engine"},
    {"id": "hd_engine_clean_after", "file": "IMG_3989.MOV", "ss": 0.5, "dur": 4.5, "grade": "shop", "tag": "engine_clean", "note": "Clean GDI engine bay"},
    {"id": "hd_brake_pen_test", "file": "IMG_4058.MOV", "ss": 4.0, "dur": 5.0, "grade": "dark", "tag": "brake_fluid_pen", "note": "LED pen testing brake fluid moisture"},
    {"id": "hd_atf_tester_screen", "file": "IMG_4060.MOV", "ss": 12.0, "dur": 5.0, "grade": "dark", "tag": "atf_tester", "note": "AUTOOL digital transmission fluid tester"},
    {"id": "hd_atf_tester_closeup", "file": "IMG_4075.MOV", "ss": 8.0, "dur": 5.0, "grade": "dark", "tag": "atf_tester_close", "note": "AUTOOL screen result close-up"},
    {"id": "hd_tire_air_digital", "file": "IMG_4042.MOV", "ss": 1.0, "dur": 4.5, "grade": "shop", "tag": "tire_air_gauge", "note": "Digital tire pressure gauge macro 31.3->32.0"},
    {"id": "hd_wheel_spin_check", "file": "IMG_4025.MOV", "ss": 0.5, "dur": 4.5, "grade": "dark", "tag": "suspension_wheel", "note": "Spinning wheel bearing & suspension check"},
    {"id": "hd_underbody_check", "file": "IMG_3993.MOV", "ss": 1.0, "dur": 4.5, "grade": "dark", "tag": "suspension_underbody", "note": "Technician inspecting underbody suspension"},
    {"id": "hd_total_cabinet", "file": "IMG_3955.MOV", "ss": 0.5, "dur": 3.8, "grade": "shop", "tag": "total_tools", "note": "TOTAL mechanic tool cabinet & waiting area"},
    {"id": "hd_ciaz_lift_finale", "file": "IMG_4064.MOV", "ss": 2.0, "dur": 4.5, "grade": "dark", "tag": "workshop_finale", "note": "Car raised on lift in illuminated workshop"},
]

TIER2_BENTO_HIGHLIGHTS = [
    {"id": "bento_sign", "file": "IMG_3965.MOV", "ss": 0.0, "dur": 3.8, "grade": "shop", "tag": "storefront_sign"},
    {"id": "bento_oil_shelf", "file": "IMG_3956.MOV", "ss": 0.0, "dur": 4.2, "grade": "shop", "tag": "oil_shelves"},
    {"id": "bento_filter_shelf", "file": "IMG_3957.MOV", "ss": 0.0, "dur": 4.2, "grade": "shop", "tag": "filters_shelf"},
    {"id": "bento_oil_pour", "file": "IMG_4029.MOV", "ss": 0.0, "dur": 4.1, "grade": "shop", "tag": "oil_pour"},
    {"id": "bento_engine_spray", "file": "IMG_3987.MOV", "ss": 0.5, "dur": 4.0, "grade": "dark", "tag": "engine_wash"},
    {"id": "bento_brake_pen", "file": "IMG_4058.MOV", "ss": 4.0, "dur": 4.2, "grade": "dark", "tag": "brake_pen"},
    {"id": "bento_atf_tester", "file": "IMG_4075.MOV", "ss": 8.0, "dur": 4.2, "grade": "dark", "tag": "atf_tester"},
    {"id": "bento_tire_gauge", "file": "IMG_4042.MOV", "ss": 1.0, "dur": 4.2, "grade": "shop", "tag": "tire_gauge"},
    {"id": "bento_suspension_wheel", "file": "IMG_4025.MOV", "ss": 0.5, "dur": 4.2, "grade": "dark", "tag": "suspension_wheel"},
]

PHOTO_THEME_BUCKETS = {
    "storefront_sign": ["IMG_4057.jpg"],
    "mannol_oils_coolant": ["IMG_4006.jpg", "IMG_4007.jpg", "IMG_4008.jpg", "IMG_4010.jpg", "IMG_4011.jpg", "IMG_4012.jpg", "IMG_4013.jpg"],
    "global_oil_brands": ["IMG_4009.jpg", "IMG_4014.jpg", "IMG_4015.jpg", "IMG_4016.jpg", "IMG_4017.jpg"],
    "kia_sportage_bay": ["IMG_3976.jpg", "IMG_3977.jpg", "IMG_3978.jpg", "IMG_3979.jpg", "IMG_3980.jpg", "IMG_3981.jpg", "IMG_4044.jpg", "IMG_4045.jpg", "IMG_4046.jpg", "IMG_4049.jpg", "IMG_4050.jpg", "IMG_4051.jpg"],
    "tire_air_service": ["IMG_4047.jpg", "IMG_4048.jpg", "IMG_4052.jpg", "IMG_4053.jpg", "IMG_4054.jpg"],
    "hatchback_tools": ["IMG_3954.jpg"],
}


def build_index_and_cache(encode: bool = True) -> dict:
    hd_dir = CACHE_DIR / "hd_1080x1920"
    bento_dir = CACHE_DIR / "bento_360x640"
    photos_dir = CACHE_DIR / "photos_960x1280"

    tasks = []
    if encode:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
            for item in TIER1_HD_CLEAN_SLICES:
                src = RAW_DIR / item["file"]
                out_mp4 = hd_dir / f"{item['id']}.mp4"
                if src.exists():
                    tasks.append(ex.submit(_encode_slice, src, item["ss"], item["dur"], out_mp4, item["grade"], 1080, 1920))
            for item in TIER2_BENTO_HIGHLIGHTS:
                src = RAW_DIR / item["file"]
                out_mp4 = bento_dir / f"{item['id']}.mp4"
                if src.exists():
                    tasks.append(ex.submit(_encode_slice, src, item["ss"], item["dur"], out_mp4, item["grade"], 360, 640))
            for jpg in sorted(JPG_DIR.glob("*.jpg")):
                tasks.append(ex.submit(_cache_photo, jpg, photos_dir / jpg.name))
            for fut in concurrent.futures.as_completed(tasks):
                fut.result()

    hd_entries = []
    for item in TIER1_HD_CLEAN_SLICES:
        src = RAW_DIR / item["file"]
        out_mp4 = hd_dir / f"{item['id']}.mp4"
        hd_entries.append({
            **item,
            "source_path": str(src),
            "cached_path": str(out_mp4) if out_mp4.exists() else None,
            "cached_res": "1080x1920",
        })

    bento_entries = []
    for item in TIER2_BENTO_HIGHLIGHTS:
        src = RAW_DIR / item["file"]
        out_mp4 = bento_dir / f"{item['id']}.mp4"
        bento_entries.append({
            **item,
            "max_slot_width": 460,
            "bento_only": True,
            "source_path": str(src),
            "cached_path": str(out_mp4) if out_mp4.exists() else None,
            "cached_res": "360x640",
        })

    verified_photos = {}
    for bucket, names in PHOTO_THEME_BUCKETS.items():
        verified_photos[bucket] = [str(photos_dir / n) for n in names if (photos_dir / n).exists() or (JPG_DIR / n).exists()]

    manifest = {
        "brand": "almohandes_express",
        "total_raw_photos": len(list(JPG_DIR.glob("*.jpg"))),
        "total_hd_native_videos": len(list(RAW_DIR.glob("*.MOV"))) + len(list(RAW_DIR.glob("*.MP4"))),
        "tier1_hd_clean_slices": hd_entries,
        "tier2_bento_only_cached": bento_entries,
        "tier3_curated_photos": verified_photos,
        "excluded_burned_text_reels": {},
    }
    CATALOG_DIR.mkdir(parents=True, exist_ok=True)
    out_json = CATALOG_DIR / "clean_segments_index.json"
    out_json.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "ok": True,
        "manifest": str(out_json),
        "hd_cached": sum(1 for x in hd_entries if x["cached_path"]),
        "bento_cached": sum(1 for x in bento_entries if x["cached_path"]),
        "photos_cached": len(list(photos_dir.glob("*.jpg"))),
        "photo_buckets": {k: len(v) for k, v in verified_photos.items()},
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Build المهندس إكسبريس clean_segments_index.json & 3-Tier pre-graded cache.")
    ap.add_argument("--no-encode", action="store_true", help="Only build JSON manifest without ffmpeg encoding.")
    args = ap.parse_args()
    res = build_index_and_cache(encode=not args.no_encode)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
