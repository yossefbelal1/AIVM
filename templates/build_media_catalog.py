#!/usr/bin/env python3
"""Organize all raw media assets for المهندس إكسبريس into semantic category folders (.lnk) + index.

Builds:
- d:\\Dev WORK\\المهندس اكسبريس\\01_Assets\\Media_Catalog\\<Category Folders>\\*.lnk
- d:\\Dev WORK\\المهندس اكسبريس\\01_Assets\\Media_Catalog\\00_Index\\MEDIA_INDEX.json
- d:\\Dev WORK\\المهندس اكسبريس\\01_Assets\\Media_Catalog\\00_Index\\MEDIA_CATALOG.md
Leaves 02_Raw_Footage\\ untouched.
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "02_Raw_Footage"
JPG_DIR = RAW_DIR / "photos_jpg"
BRAND_LOGO_MOV = ROOT / "00_Brand" / "logo" / "IMG_3999.MOV"
OUT_ROOT = ROOT / "01_Assets" / "Media_Catalog"

CATEGORIES = {
    "01_Exterior_Storefront_Sign": "واجهة مركز المهندس إكسبريس واليافطة الخارجية وراية مانول والشارع",
    "02_Oil_Brands_Shelves": "أرفف الزيوت المعتمدة (Mannol, Bardahl, Mobil, Castrol, Total, Shell)",
    "03_Filters_Coolant_Additives": "فلاتر الزيت والهواء ومياه الردياتير AF12+/AG13 والإضافات",
    "04_Workshop_Lift_Car_Bays": "السيارات على الرافعة الهيدروليكية BRIGHT وأرضية المركز النظيفة",
    "05_Oil_Change_Extractor_Pour": "جهاز شفط الزيت الشفاف وفك الفلتر وصب الزيت الجديد بالقمع",
    "06_Engine_Chemical_Clean": "غسيل المحرك كيماوي بالبخاخة وتنظيف حوض الموتور",
    "07_Transmission_Fluid_Tester": "جهاز كشف صلاحية زيت الفتيس الرقمي AUTOOL وعينات الزيت",
    "08_Brake_Fluid_Pen_Check": "قلم كشف صلاحية زيت الفرامل ورطوبة الزيت",
    "09_Digital_Tire_Air_Gauge": "جهاز ضبط وقياس ضغط هواء الكاوتش الديجيتال (PSI)",
    "10_Suspension_Underbody_Check": "فحص العفشة وأسفل السيارة وتدوير العجل على الرافعة",
    "11_Tools_TOTAL_Waiting_Area": "عربية عدة TOTAL ومنطقة الانتظار وتجهيزات الورشة",
    "12_Portrait_9x16_Videos": "فيديوهات رأسية 1080x1920 و 1440x1920 جاهزة للريلز",
    "13_Horizontal_16x9_Videos": "فيديوهات أفقية 1920x1080 للقص أو الخلفيات",
    "14_HighRes_Photos_JPG": "صور عالية الدقة (3024x4032 و 4284x5712) للكاروسيل و Photo Burst",
    "15_Live_Photo_Motion_Clips": "لقطات Live Photo قصيرة (MP4 1440x1920) لحركة المنتجات والسيارات",
}

# Visually verified classifications across all 110 videos and 31 photos
VIDEO_SPECS: dict[str, tuple[str, list[str]]] = {
    "IMG_3954.MP4": ("Silver Hatchback Open Hood Service & TOTAL Cabinet", ["04_Workshop_Lift_Car_Bays", "11_Tools_TOTAL_Waiting_Area", "12_Portrait_9x16_Videos", "15_Live_Photo_Motion_Clips"]),
    "IMG_3955.MOV": ("TOTAL Tool Cabinet & Waiting Chairs", ["11_Tools_TOTAL_Waiting_Area", "12_Portrait_9x16_Videos"]),
    "IMG_3956.MOV": ("Pan Across Wall Oil Shelves (Mannol, Castrol, Shell)", ["02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_3957.MOV": ("Filters & Additives Shelf Pan", ["03_Filters_Coolant_Additives", "12_Portrait_9x16_Videos"]),
    "IMG_3958.MOV": ("Hatchback Car Bay & Oil Shelves View", ["04_Workshop_Lift_Car_Bays", "02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_3959.MOV": ("Workshop Interior Looking Out to Street & Mannol Flag", ["01_Exterior_Storefront_Sign", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3960.MOV": ("Mannol Rack: Legend 0W-20 + AF12+ Red + AG13 Green Coolant", ["02_Oil_Brands_Shelves", "03_Filters_Coolant_Additives", "12_Portrait_9x16_Videos"]),
    "IMG_3961.MOV": ("Long Pan of Filters, Additives & Oils Inventory", ["03_Filters_Coolant_Additives", "02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_3962.MOV": ("Castrol Magnatec & Mobil Shelf Tilt", ["02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_3963.MOV": ("Exterior Storefront Sign & Mannol Flag Street View", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3964.MOV": ("Exterior Storefront Sign Angled View", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3965.MOV": ("Close-up Storefront Sign المهندس إكسبريس", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3966.MOV": ("Clean Glossy Tile Floor Looking Out Open Bay", ["04_Workshop_Lift_Car_Bays", "01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3967.MOV": ("Quick Bay Door Frame", ["04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3968.MOV": ("Kia Sportage Inside Bay Under Storefront Sign", ["01_Exterior_Storefront_Sign", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3969.MOV": ("Exterior Sign & Car Parked Inside Service Bay", ["01_Exterior_Storefront_Sign", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3970.MOV": ("Adjacent Street Building Facade Walk", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3971.MOV": ("Kia Sportage Entering Clean Service Bay", ["04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3972.MOV": ("Kia Sportage Positioned on BRIGHT Lift", ["04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3973.MOV": ("Lift Arm Placement Under Kia Sportage", ["10_Suspension_Underbody_Check", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3974.MOV": ("Hood Roof & Oil Shelves Pan", ["04_Workshop_Lift_Car_Bays", "02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_3975.MOV": ("Kia Sportage Headlights On Inside Bay", ["04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3982.MOV": ("Technician Inspecting Kia Engine Bay", ["04_Workshop_Lift_Car_Bays", "06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3983.MOV": ("Engine Bay Inspection Top-Down Angle", ["04_Workshop_Lift_Car_Bays", "06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3984.MOV": ("BRIGHT Lift Post & Top Oil Shelf Pan", ["02_Oil_Brands_Shelves", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3985.MOV": ("Engine Chemical Cleaning Spray Application 1", ["06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3986.MOV": ("Technician Spraying Engine Bay Chemical Cleaner 2", ["06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3987.MOV": ("Close-up Chemical Spray on Engine Cover", ["06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3988.MOV": ("Wide Side View Technician Cleaning Engine", ["06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3989.MOV": ("Clean GDI Engine Bay Close-Up After Wash", ["06_Engine_Chemical_Clean", "12_Portrait_9x16_Videos"]),
    "IMG_3990.MOV": ("Kia Sportage Ready on Lift", ["04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_3991.MOV": ("Full Lift Raise Sequence of Kia Sportage (46s)", ["04_Workshop_Lift_Car_Bays", "10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_3992.MOV": ("TOTAL 7-Drawer Mechanic Tool Cabinet", ["11_Tools_TOTAL_Waiting_Area", "12_Portrait_9x16_Videos"]),
    "IMG_3993.MOV": ("Technician Inspecting Underbody & Suspension Front", ["10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_3994.MOV": ("Front Gate & Storefront Sign Low Angle", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3995.MOV": ("Quick Exterior Sign Shot", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_3996.MOV": ("Car Raised High on Lift Underbody Walk-In", ["04_Workshop_Lift_Car_Bays", "10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_3997.MOV": ("Rear View Underbody Inspection & Oil Drain Cart (37s)", ["10_Suspension_Underbody_Check", "05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_3998.MOV": ("Kia Sportage Rear Raised on Lift", ["04_Workshop_Lift_Car_Bays", "10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_3999.MOV": ("16:9 Storefront Sign المهندس إكسبريس Reveal", ["01_Exterior_Storefront_Sign", "13_Horizontal_16x9_Videos"]),
    "IMG_4001.MOV": ("16:9 Car Raised on Lift Wide View", ["04_Workshop_Lift_Car_Bays", "13_Horizontal_16x9_Videos"]),
    "IMG_4002.MOV": ("16:9 Underbody Raised Car & Full Oil Wall", ["04_Workshop_Lift_Car_Bays", "02_Oil_Brands_Shelves", "13_Horizontal_16x9_Videos"]),
    "IMG_4003.MOV": ("Technician Under Car Wheel & Suspension Check", ["10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_4004.MOV": ("Workshop Portable Speaker Close-Up", ["11_Tools_TOTAL_Waiting_Area", "12_Portrait_9x16_Videos"]),
    "IMG_4005.MOV": ("Exhaust & Rear Suspension Underbody Check", ["10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_4018.MOV": ("Transparent Oil Extractor Funnel Draining Oil 1", ["05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_4019.MOV": ("Oil Extractor Glass Chamber Filling", ["05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_4020.MOV": ("Blue Pneumatic Oil Extractor Cart Full View (18.5s)", ["05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_4021.MOV": ("Oil Drain Stream into Funnel Close-Up", ["05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_4022.MOV": ("Glass Chamber & Vacuum Gauge Close-Up (17.4s)", ["05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_4023.MOV": ("16:9 Oil Extractor Funnel & Chamber", ["05_Oil_Change_Extractor_Pour", "13_Horizontal_16x9_Videos"]),
    "IMG_4024.MOV": ("16:9 Underbody Drain Funnel Stream", ["05_Oil_Change_Extractor_Pour", "13_Horizontal_16x9_Videos"]),
    "IMG_4025.MOV": ("Spinning Wheel on Lift — Bearing & Suspension Check", ["10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_4026.MOV": ("Looking Out from Under Sign to Road & Traffic", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_4027.MOV": ("Hand Reaching Oil Filter Under Engine", ["05_Oil_Change_Extractor_Pour", "03_Filters_Coolant_Additives", "12_Portrait_9x16_Videos"]),
    "IMG_4028.MOV": ("Tightening/Removing Oil Filter with Wrench", ["05_Oil_Change_Extractor_Pour", "03_Filters_Coolant_Additives", "12_Portrait_9x16_Videos"]),
    "IMG_4029.MOV": ("Pouring Fresh Engine Oil Through Orange Funnel", ["05_Oil_Change_Extractor_Pour", "12_Portrait_9x16_Videos"]),
    "IMG_4030.MOV": ("Workshop Floor Jack & Movement (22s)", ["04_Workshop_Lift_Car_Bays", "11_Tools_TOTAL_Waiting_Area", "12_Portrait_9x16_Videos"]),
    "IMG_4031.MOV": ("Air Filter Box & GDI Engine Bay Close-Up", ["03_Filters_Coolant_Additives", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_4032.MOV": ("Engine Bay Intake & Coolant Reservoir Pan", ["03_Filters_Coolant_Additives", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_4033.MOV": ("Opening/Inspecting Air Filter Housing", ["03_Filters_Coolant_Additives", "12_Portrait_9x16_Videos"]),
    "IMG_4034.MOV": ("Kia Sportage Front Shot with Oil Shelves", ["04_Workshop_Lift_Car_Bays", "02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_4035.MOV": ("Digital Tire Pressure Gauge Reading 32.1 / 35.0 PSI", ["09_Digital_Tire_Air_Gauge", "12_Portrait_9x16_Videos"]),
    "IMG_4036.MOV": ("Digital Tire Pressure Gauge Operation 26s", ["09_Digital_Tire_Air_Gauge", "12_Portrait_9x16_Videos"]),
    "IMG_4037.MOV": ("Digital Tire Pressure Gauge Operation 34s", ["09_Digital_Tire_Air_Gauge", "12_Portrait_9x16_Videos"]),
    "IMG_4038.MOV": ("Car Roof & Mannol Shelves Quick Pan", ["02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_4039.MOV": ("Car Rear Roof & Oil Shelves Pan", ["02_Oil_Brands_Shelves", "12_Portrait_9x16_Videos"]),
    "IMG_4040.MOV": ("BRIGHT Lift & Oil Shelves Wall Pan", ["02_Oil_Brands_Shelves", "04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_4041.MOV": ("Digital Tire Air Gauge 32.1 -> 32.0 PSI", ["09_Digital_Tire_Air_Gauge", "12_Portrait_9x16_Videos"]),
    "IMG_4042.MOV": ("Macro Digital Tire Air Gauge Screen 31.3 -> 32.0", ["09_Digital_Tire_Air_Gauge", "12_Portrait_9x16_Videos"]),
    "IMG_4043.MOV": ("Car Bay Wide Pan", ["04_Workshop_Lift_Car_Bays", "12_Portrait_9x16_Videos"]),
    "IMG_4055.MOV": ("Street Exterior Walk Approach", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_4056.MOV": ("Street Building Approach 12s", ["01_Exterior_Storefront_Sign", "12_Portrait_9x16_Videos"]),
    "IMG_4058.MOV": ("Brake Fluid Tester LED Pen Checking Reservoir (31s)", ["08_Brake_Fluid_Pen_Check", "12_Portrait_9x16_Videos"]),
    "IMG_4059.MOV": ("Opening Coolant/Transmission Cap for Testing (39s)", ["07_Transmission_Fluid_Tester", "03_Filters_Coolant_Additives", "12_Portrait_9x16_Videos"]),
    "IMG_4060.MOV": ("AUTOOL Digital Transmission Fluid Tester On Engine (58s)", ["07_Transmission_Fluid_Tester", "12_Portrait_9x16_Videos"]),
    "IMG_4061.MOV": ("AUTOOL Transmission Fluid Tester Screen Reading (45s)", ["07_Transmission_Fluid_Tester", "12_Portrait_9x16_Videos"]),
    "IMG_4064.MOV": ("Suzuki Ciaz Burgundy Raised on Lift Inspection (36s)", ["04_Workshop_Lift_Car_Bays", "10_Suspension_Underbody_Check", "12_Portrait_9x16_Videos"]),
    "IMG_4073.MOV": ("Used Dark Transmission Oil Sample in White Cup", ["07_Transmission_Fluid_Tester", "12_Portrait_9x16_Videos"]),
    "IMG_4075.MOV": ("AUTOOL Transmission Fluid Tester Close-Up Reading (34s)", ["07_Transmission_Fluid_Tester", "12_Portrait_9x16_Videos"]),
}

# Live Photo MP4s (1440x1920) & corresponding HEIC/JPG photos
PHOTO_SPECS: dict[str, tuple[str, list[str]]] = {
    "IMG_3954": ("Silver Hatchback Service & TOTAL Tool Cabinet", ["04_Workshop_Lift_Car_Bays", "11_Tools_TOTAL_Waiting_Area"]),
    "IMG_3976": ("Kia Sportage on Lift Bay View 1", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_3977": ("Kia Sportage on Lift Bay View 2", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_3978": ("Kia Sportage on Lift Bay View 3", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_3979": ("Kia Sportage on Lift Bay View 4", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_3980": ("Kia Sportage on Lift Bay View 5", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_3981": ("Kia Sportage on Lift Bay View 6", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_4006": ("Mannol AF12+ Red & AG13 Green Antifreeze Rack", ["03_Filters_Coolant_Additives", "02_Oil_Brands_Shelves"]),
    "IMG_4007": ("Mannol Legend 0W-20 & AF12+ Antifreeze Close-Up", ["02_Oil_Brands_Shelves", "03_Filters_Coolant_Additives"]),
    "IMG_4008": ("Mannol Legend Formula C5 0W-20 Fully Synthetic", ["02_Oil_Brands_Shelves"]),
    "IMG_4009": ("Bardahl XTEC 0W-20 FE 100% Synthetic Yellow Bottles", ["02_Oil_Brands_Shelves"]),
    "IMG_4010": ("Mannol Molibden Ultra 5W-30 & Energy Formula JP 5W-30", ["02_Oil_Brands_Shelves"]),
    "IMG_4011": ("Mannol Energy Formula JP & Energy Premium 5W-30", ["02_Oil_Brands_Shelves"]),
    "IMG_4012": ("Mannol CVT NS-3 & Dexron VI Transmission Fluids", ["02_Oil_Brands_Shelves", "07_Transmission_Fluid_Tester"]),
    "IMG_4013": ("Mannol Defender 10W-40 & Elite 5W-40", ["02_Oil_Brands_Shelves"]),
    "IMG_4014": ("Mobil 1 & Mobil Super Synthetic Oils Shelf", ["02_Oil_Brands_Shelves"]),
    "IMG_4015": ("Castrol Magnatec & Mobil Special Oils Shelf", ["02_Oil_Brands_Shelves"]),
    "IMG_4016": ("Total Quartz, Shell Helix HX5 & Castrol GTX", ["02_Oil_Brands_Shelves"]),
    "IMG_4017": ("Shell Helix Ultra, HX8 & HX5 Full Lineup", ["02_Oil_Brands_Shelves"]),
    "IMG_4044": ("Kia Sportage Rear Quarter & Full Oil Wall", ["04_Workshop_Lift_Car_Bays", "02_Oil_Brands_Shelves"]),
    "IMG_4045": ("Kia Sportage Rear Angle Inside Clean Bay", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_4046": ("Kia Sportage Rear & Digital Air Gauge on Wall", ["04_Workshop_Lift_Car_Bays", "09_Digital_Tire_Air_Gauge"]),
    "IMG_4047": ("Kia Sportage Air Inflation Hose Connected 1", ["09_Digital_Tire_Air_Gauge", "04_Workshop_Lift_Car_Bays"]),
    "IMG_4048": ("Technician Holding Digital Air Hose by Car", ["09_Digital_Tire_Air_Gauge", "04_Workshop_Lift_Car_Bays"]),
    "IMG_4049": ("Kia Sportage Front in Bay 1", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_4050": ("Kia Sportage Front & Open Street View", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_4051": ("Kia Sportage Front in Bay 2", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_4052": ("Technician Standing Beside Kia Sportage", ["04_Workshop_Lift_Car_Bays"]),
    "IMG_4053": ("Technician Checking Tire Side by Car", ["09_Digital_Tire_Air_Gauge", "04_Workshop_Lift_Car_Bays"]),
    "IMG_4054": ("Technician Servicing Kia Tire Air", ["09_Digital_Tire_Air_Gauge", "04_Workshop_Lift_Car_Bays"]),
    "IMG_4057": ("Storefront Exterior Sign المهندس إكسبريس & Gate", ["01_Exterior_Storefront_Sign"]),
}


def create_catalog_links(pairs: list[tuple[Path, Path]]) -> int:
    """Create zero-space NTFS hard links so Explorer thumbnails & Unicode paths work natively."""
    import os
    created = 0
    for src, dst in pairs:
        if not dst.exists() and src.exists():
            os.link(src, dst)
            created += 1
    return created


def main() -> int:
    for cat in CATEGORIES:
        (OUT_ROOT / cat).mkdir(parents=True, exist_ok=True)
    (OUT_ROOT / "00_Index").mkdir(parents=True, exist_ok=True)

    probe_file = Path(r"C:\Users\NV LAP\.gemini\antigravity\brain\21742bf5-f77b-46f6-bb18-81b9f9ecdc2a\scratch\inspect\raw_probe.json")
    probe_map = {}
    if probe_file.exists():
        pdata = json.loads(probe_file.read_text(encoding="utf-8"))
        for v in pdata.get("videos", []):
            probe_map[v["file"]] = v
        for p in pdata.get("photos", []):
            probe_map[Path(p["file"]).stem + ".jpg"] = p

    items = []
    shortcut_pairs: list[tuple[Path, Path]] = []
    cat_counts: dict[str, int] = {k: 0 for k in CATEGORIES}

    # Videos (.MOV + .MP4 + IMG_3999.MOV)
    all_vids = sorted(list(RAW_DIR.glob("*.MOV")) + list(RAW_DIR.glob("*.MP4")))
    if BRAND_LOGO_MOV.exists():
        all_vids.append(BRAND_LOGO_MOV)

    for vp in all_vids:
        stem = vp.stem
        if vp.name in VIDEO_SPECS:
            desc, cats = VIDEO_SPECS[vp.name]
        elif stem in PHOTO_SPECS:
            desc, cats = PHOTO_SPECS[stem]
            cats = list(cats) + ["12_Portrait_9x16_Videos", "15_Live_Photo_Motion_Clips"]
        else:
            desc, cats = (vp.name, ["12_Portrait_9x16_Videos"])

        meta = probe_map.get(vp.name, {})
        items.append({
            "file": vp.name,
            "rel_path": str(vp.relative_to(ROOT)).replace("\\", "/"),
            "type": "video",
            "w": meta.get("w", 0),
            "h": meta.get("h", 0),
            "dur": meta.get("dur", 0),
            "description": desc,
            "categories": cats,
        })
        for cat in cats:
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
            lnk = OUT_ROOT / cat / vp.name
            if not lnk.exists():
                shortcut_pairs.append((vp, lnk))

    # JPG converted Photos
    for jp in sorted(JPG_DIR.glob("*.jpg")):
        stem = jp.stem
        desc, base_cats = PHOTO_SPECS.get(stem, (jp.name, []))
        cats = list(base_cats) + ["14_HighRes_Photos_JPG"]
        meta = probe_map.get(jp.name, {})
        items.append({
            "file": jp.name,
            "rel_path": str(jp.relative_to(ROOT)).replace("\\", "/"),
            "type": "photo",
            "w": meta.get("w", 0),
            "h": meta.get("h", 0),
            "dur": 0,
            "description": desc,
            "categories": cats,
        })
        for cat in cats:
            cat_counts[cat] = cat_counts.get(cat, 0) + 1
            lnk = OUT_ROOT / cat / jp.name
            if not lnk.exists():
                shortcut_pairs.append((jp, lnk))

    created = create_catalog_links(shortcut_pairs)

    index_data = {
        "brand_slug": "almohandes_express",
        "brand_name": "مركز المهندس إكسبريس",
        "total_assets": len(items),
        "total_videos": sum(1 for x in items if x["type"] == "video"),
        "total_photos": sum(1 for x in items if x["type"] == "photo"),
        "categories": {k: {"description": v, "count": cat_counts.get(k, 0)} for k, v in CATEGORIES.items()},
        "items": items,
    }
    (OUT_ROOT / "00_Index" / "MEDIA_INDEX.json").write_text(
        json.dumps(index_data, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    md_lines = [
        "# كتالوج خامات مركز المهندس إكسبريس (`MEDIA_CATALOG`)",
        "",
        f"- **إجمالي الأصول المفهرسة:** `{index_data['total_assets']}` ({index_data['total_videos']} فيديو + {index_data['total_photos']} صورة عالية الدقة)",
        "",
        "## التصنيفات",
        "| التصنيف | الوصف | العدد |",
        "|---|---|---|",
    ]
    for k, v in CATEGORIES.items():
        md_lines.append(f"| `{k}` | {v} | {cat_counts.get(k, 0)} |")
    (OUT_ROOT / "00_Index" / "MEDIA_CATALOG.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    print(json.dumps({"ok": True, "total_assets": len(items), "links_created": created}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
