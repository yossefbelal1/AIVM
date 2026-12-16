#!/usr/bin/env python3
"""Layer 2/3 Semantic Shot Matcher (`universal_blueprint.json` <-> Client Clean Cache).

100% project-agnostic: enriches any client's `clean_segments_index.json` with a sidecar
`clean_segments_telemetry.json` (motion_dir via RANSAC, shot_size, visual_energy, monochrome),
then matches every blueprint shot to the best-fitting client clip without breaking match cuts.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import cv2
import numpy as np

SHOT_SIZE_ORDER = ["ECU", "CU", "MCU", "MS", "WS"]

CREATIVE_AXIS_BONUS: dict[str, float] = {
    "CROSS_OBJECT_SHAPE_MATCH": 0.32,
    "OBJECT_ANCHORED_AND_CAMERA": 0.28,
    "ACTION_PHYSICS_MATCH": 0.26,
    "SILHOUETTE_DINOV2_MATCH": 0.24,
    "LIGHT_AND_TIME_BRIDGE": 0.20,
}


def _infer_shot_size(tag: str, note: str, edge_density: float) -> str:
    txt = f"{tag} {note}".lower()
    if any(k in txt for k in ("macro", "closeup", "close-up", "pen", "gauge", "tester", "pouring", "funnel", "detail")):
        return "ECU" if any(k in txt for k in ("macro", "closeup", "close-up")) else "CU"
    if any(k in txt for k in ("spray", "filter", "extractor", "cabinet", "shelf", "shelves")):
        return "MCU"
    if any(k in txt for k in ("lift", "enter", "bay", "interior", "car", "finale")):
        return "MS"
    if any(k in txt for k in ("exterior", "wide", "street", "facade", "sign")):
        return "WS"
    if edge_density > 0.16:
        return "CU"
    if edge_density < 0.08:
        return "WS"
    return "MS"


def _probe_clip_telemetry(clip_path: Path) -> dict[str, Any]:
    cap = cv2.VideoCapture(str(clip_path))
    if not cap.isOpened():
        return {"motion_dir": "static", "fg_energy": 0.0, "is_monochrome": False, "edge_density": 0.1, "dur_s": 0.0}
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    n_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur_s = round(n_frames / max(fps, 1.0), 2)
    idxs = sorted(set(int(round(x)) for x in np.linspace(1, max(2, n_frames - 2), min(5, max(2, n_frames)))))

    grays, bgrs = [], []
    for fi in idxs:
        cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
        ok, frm = cap.read()
        if ok and frm is not None:
            small = cv2.resize(frm, (270, 480))
            bgrs.append(small)
            grays.append(cv2.cvtColor(small, cv2.COLOR_BGR2GRAY))
    cap.release()

    dx_l, dy_l, sc_l, inliers_l, fg_l = [], [], [], [], []
    for i in range(len(grays) - 1):
        g0, g1 = grays[i], grays[i + 1]
        pts0 = cv2.goodFeaturesToTrack(g0, maxCorners=80, qualityLevel=0.02, minDistance=12)
        if pts0 is None or len(pts0) < 8:
            continue
        pts1, st, _ = cv2.calcOpticalFlowPyrLK(g0, g1, pts0, None, winSize=(15, 15), maxLevel=2)
        if pts1 is None or st is None:
            continue
        good0, good1 = pts0[st.flatten() == 1], pts1[st.flatten() == 1]
        if len(good0) < 8:
            continue
        H, mask = cv2.findHomography(good0, good1, cv2.RANSAC, 4.0)
        if H is None or mask is None:
            continue
        inliers_l.append(float(mask.flatten().mean()))
        dx_l.append(float(H[0, 2]) / 270.0)
        dy_l.append(float(H[1, 2]) / 480.0)
        det2 = float(H[0, 0] * H[1, 1] - H[0, 1] * H[1, 0])
        sc_l.append(math.sqrt(max(0.05, abs(det2))) - 1.0)
        proj = cv2.perspectiveTransform(good0.reshape(-1, 1, 2), H).reshape(-1, 2)
        fg_l.append(float(np.percentile(np.linalg.norm(good1.reshape(-1, 2) - proj, axis=1), 85)))

    cum_dx, cum_dy, cum_sc = sum(dx_l), sum(dy_l), sum(sc_l)
    avg_in = float(np.mean(inliers_l)) if inliers_l else 1.0
    motion_dir = "static"
    if avg_in >= 0.55:
        if abs(cum_sc) > 0.04 and abs(cum_sc) > max(abs(cum_dx), abs(cum_dy)) * 0.6:
            motion_dir = "push_in" if cum_sc > 0 else "pull_out"
        elif abs(cum_dx) > 0.05:
            motion_dir = "pan_right" if cum_dx < 0 else "pan_left"
    sat = float(cv2.cvtColor(bgrs[len(bgrs) // 2], cv2.COLOR_BGR2HSV)[:, :, 1].mean()) if bgrs else 60.0
    edge_d = float((cv2.Canny(grays[len(grays) // 2], 80, 160) > 0).mean()) if grays else 0.1
    return {
        "motion_dir": motion_dir,
        "fg_energy": round(float(np.mean(fg_l)) if fg_l else 0.0, 2),
        "is_monochrome": sat < 18.0,
        "edge_density": round(edge_d, 3),
        "dur_s": dur_s,
    }


def enrich_cache_metadata(clean_index_path: Path) -> list[dict[str, Any]]:
    """Build or refresh companion `clean_segments_telemetry.json` without breaking clean_segments_index.json."""
    idx = json.loads(clean_index_path.read_text(encoding="utf-8-sig"))
    sidecar_path = clean_index_path.with_name("clean_segments_telemetry.json")
    prev = {}
    if sidecar_path.exists():
        prev_data = json.loads(sidecar_path.read_text(encoding="utf-8-sig"))
        prev = {c["id"]: c for c in prev_data.get("clips", []) if "id" in c}

    enriched: list[dict[str, Any]] = []
    changed = False
    for item in idx.get("tier1_hd_clean_slices", []):
        cp = Path(item.get("cached_path") or "")
        if not cp.exists():
            continue
        mtime = int(cp.stat().st_mtime)
        old = prev.get(item["id"])
        if old and old.get("mtime") == mtime:
            old["source_file"] = item.get("file") or old.get("source_file", "")
            enriched.append(old)
            continue
        tel = _probe_clip_telemetry(cp)
        shot_size = _infer_shot_size(item.get("tag", ""), item.get("note", ""), tel["edge_density"])
        rec = {
            "id": item["id"],
            "source_file": item.get("file", ""),
            "cached_path": str(cp).replace("\\", "/"),
            "grade": item.get("grade", "shop"),
            "tag": item.get("tag", ""),
            "note": item.get("note", ""),
            "dur": float(item.get("dur", tel["dur_s"] or 3.5)),
            "mtime": mtime,
            "shot_size": shot_size,
            "motion_dir": tel["motion_dir"],
            "fg_energy": tel["fg_energy"],
            "is_monochrome": tel["is_monochrome"] or item.get("grade") == "noir",
        }
        enriched.append(rec)
        changed = True

    if changed or not sidecar_path.exists():
        sidecar_path.write_text(json.dumps({"schema_version": "2.5", "clips": enriched}, indent=2, ensure_ascii=False), encoding="utf-8")
    return enriched


def _size_score(want: str, got: str) -> float:
    if want not in SHOT_SIZE_ORDER or got not in SHOT_SIZE_ORDER:
        return 0.22
    diff = abs(SHOT_SIZE_ORDER.index(want) - SHOT_SIZE_ORDER.index(got))
    return 0.40 if diff == 0 else (0.26 if diff == 1 else (0.12 if diff == 2 else 0.04))


def _motion_score(want: str, got: str) -> float:
    if want == got:
        return 0.35
    if ("pan" in want and "pan" in got) or (want in ("push_in", "pull_out") and got in ("push_in", "pull_out")):
        return 0.22
    if want == "static_active_subject" and got == "static":
        return 0.25
    if got == "static":
        return 0.14
    return 0.06


def _extract_creative_edges(cmg_data: Any) -> list[dict[str, Any]]:
    """Collect edge records from any supported CREATIVE_MATCH_GRAPH.json structure."""
    edges: list[dict[str, Any]] = []
    if isinstance(cmg_data, list):
        return [e for e in cmg_data if isinstance(e, dict)]
    if not isinstance(cmg_data, dict):
        return edges

    for list_key in ("edges", "creative_edges", "match_edges", "pairs"):
        raw = cmg_data.get(list_key)
        if isinstance(raw, list):
            edges.extend(e for e in raw if isinstance(e, dict))

    for map_key in ("by_axis", "edges_by_axis"):
        sub = cmg_data.get(map_key)
        if isinstance(sub, dict):
            for axis_name, items in sub.items():
                if isinstance(items, list):
                    for e in items:
                        if isinstance(e, dict):
                            edge_copy = dict(e)
                            edge_copy.setdefault("axis", axis_name)
                            edges.append(edge_copy)

    for axis_name in CREATIVE_AXIS_BONUS:
        raw = cmg_data.get(axis_name)
        if isinstance(raw, list):
            for e in raw:
                if isinstance(e, dict):
                    edge_copy = dict(e)
                    edge_copy.setdefault("axis", axis_name)
                    edges.append(edge_copy)
    return edges


def _edge_axis(edge: dict[str, Any]) -> str:
    return str(edge.get("axis") or edge.get("match_axis") or edge.get("match_type") or "").upper().strip()


def _edge_rank(edge: dict[str, Any]) -> tuple[float, float]:
    axis = _edge_axis(edge)
    bonus = CREATIVE_AXIS_BONUS.get(axis, 0.15)
    score = float(edge.get("score") or edge.get("edge_score") or edge.get("pair_score") or 0.0)
    return (bonus, score)


def _build_creative_edge_map(cmg_path: Path | None) -> dict[tuple[str, str], dict[str, Any]]:
    """Build `(clip_a_or_source, clip_b_or_source) -> best_creative_edge` lookup map."""
    edge_map: dict[tuple[str, str], dict[str, Any]] = {}
    if cmg_path is None or not cmg_path.exists():
        return edge_map
    try:
        cmg_data = json.loads(cmg_path.read_text(encoding="utf-8-sig"))
    except Exception:
        return edge_map

    def _put(ka: str, kb: str, edge: dict[str, Any]) -> None:
        if not ka or not kb:
            return
        cur = edge_map.get((ka, kb))
        if cur is None or _edge_rank(edge) > _edge_rank(cur):
            edge_map[(ka, kb)] = edge

    for e in _extract_creative_edges(cmg_data):
        a_id = str(e.get("clip_a") or e.get("from_id") or e.get("source_id") or "").strip()
        b_id = str(e.get("clip_b") or e.get("to_id") or e.get("target_id") or "").strip()
        a_src = str(
            e.get("clip_a_source")
            or e.get("source_file_a")
            or (Path(str(e.get("clip_a_path", ""))).name if e.get("clip_a_path") else "")
        ).strip().lower()
        b_src = str(
            e.get("clip_b_source")
            or e.get("source_file_b")
            or (Path(str(e.get("clip_b_path", ""))).name if e.get("clip_b_path") else "")
        ).strip().lower()

        a_keys = [k for k in (a_id, a_src) if k]
        b_keys = [k for k in (b_id, b_src) if k]
        for ka in a_keys:
            for kb in b_keys:
                _put(ka, kb, e)
        if e.get("bidirectional") is True or e.get("directed") is False:
            for kb in b_keys:
                for ka in a_keys:
                    _put(kb, ka, e)
    return edge_map


def _lookup_creative_edge(
    creative_edge_map: dict[tuple[str, str], dict[str, Any]],
    prev_clip: dict[str, Any],
    cur_clip: dict[str, Any],
) -> dict[str, Any] | None:
    if not creative_edge_map or prev_clip["id"] == cur_clip["id"]:
        return None
    p_id = str(prev_clip.get("id") or "")
    c_id = str(cur_clip.get("id") or "")
    p_src = str(prev_clip.get("source_file") or "").lower()
    c_src = str(cur_clip.get("source_file") or "").lower()
    for ka, kb in ((p_id, c_id), (p_id, c_src), (p_src, c_id), (p_src, c_src)):
        if ka and kb:
            edge = creative_edge_map.get((ka, kb))
            if edge is not None:
                return edge
    return None


def _get_camera_angle(clip: dict[str, Any]) -> str:
    cin = clip.get("cinematography")
    if isinstance(cin, dict) and cin.get("camera_angle"):
        return str(cin["camera_angle"]).lower().strip()
    return str(clip.get("camera_angle") or "").lower().strip()


def _summarize_lighting(clip: dict[str, Any]) -> str:
    lt = clip.get("lighting_and_time")
    if isinstance(lt, str):
        return lt.strip()
    if not isinstance(lt, dict) or not lt:
        return ""
    if lt.get("summary"):
        return str(lt["summary"]).strip()
    parts: list[str] = []
    for k in ("lighting_style", "key_tone", "environment", "time_of_day", "color_temp", "brightness_band"):
        v = lt.get(k)
        if v is not None and str(v).strip():
            parts.append(str(v).strip())
    if not parts:
        for v in lt.values():
            if isinstance(v, (str, int, float)) and str(v).strip():
                parts.append(str(v).strip())
    return " | ".join(parts)


def _summarize_geometry(clip: dict[str, Any]) -> str:
    def _shape_of(g: Any) -> str:
        if isinstance(g, str):
            return g.strip()
        if isinstance(g, dict):
            for k in ("dominant_shape", "shape", "primary_shape", "summary"):
                v = g.get(k)
                if v is not None and str(v).strip():
                    return str(v).strip()
        return ""

    s_in = _shape_of(clip.get("geometry_entry"))
    s_out = _shape_of(clip.get("geometry_exit"))
    if s_in and s_out:
        return s_in if s_in == s_out else f"entry:{s_in} -> exit:{s_out}"
    if s_in:
        return f"entry:{s_in}"
    if s_out:
        return f"exit:{s_out}"
    return ""


def match_blueprint_shots(
    blueprint: dict[str, Any],
    clean_index_path: Path,
    profile_cfg: dict[str, Any],
) -> dict[str, Any]:
    clips = enrich_cache_metadata(clean_index_path)
    if not clips:
        raise ValueError(f"No cached HD clips found via {clean_index_path}")

    # Merge v3.5/v4.6 ASSET_INTELLIGENCE.json when present (separated entry/exit motion + semantic YOLOE objects + 9D fields)
    ai_rel = profile_cfg.get("asset_intelligence_path")
    ai_path = (clean_index_path.parent / "ASSET_INTELLIGENCE.json") if not ai_rel else Path(ai_rel)
    ai_map: dict[str, dict[str, Any]] = {}
    ai_by_file: dict[str, list[dict[str, Any]]] = {}
    match_pair_lookup: set[tuple[str, str]] = set()
    if ai_path.exists():
        try:
            ai_data = json.loads(ai_path.read_text(encoding="utf-8-sig"))
            for a in ai_data.get("assets", []):
                if "id" in a:
                    ai_map[a["id"]] = a
                sf = a.get("source_file") or Path(str(a.get("path", ""))).name
                if sf:
                    ai_by_file.setdefault(sf.lower(), []).append(a)
            for p in ai_data.get("auto_match_cut_pairs", []):
                if p.get("clip_a") and p.get("clip_b"):
                    match_pair_lookup.add((p["clip_a"], p["clip_b"]))
        except Exception:
            ai_map = {}

    # Load companion v4.6 CREATIVE_MATCH_GRAPH.json when present
    cmg_rel = profile_cfg.get("creative_match_graph_path")
    cmg_candidates: list[Path] = []
    if cmg_rel:
        cmg_candidates.append(Path(cmg_rel))
    cmg_candidates.append(ai_path.with_name("CREATIVE_MATCH_GRAPH.json"))
    cmg_candidates.append(clean_index_path.parent / "CREATIVE_MATCH_GRAPH.json")
    cmg_path = next((p for p in cmg_candidates if p.exists()), None)
    creative_edge_map = _build_creative_edge_map(cmg_path)

    for c in clips:
        ai = ai_map.get(c["id"])
        if not ai:
            src_key = str(c.get("source_file") or "").lower()
            if src_key and src_key in ai_by_file:
                cands = ai_by_file[src_key]
                ai = max(cands, key=lambda x: float(x.get("interest_score", 0.0)))
        if ai:
            c["entry_motion"] = ai.get("entry_motion", c["motion_dir"])
            c["exit_motion"] = ai.get("exit_motion", c["motion_dir"])
            c["entry_objects"] = ai.get("entry_objects", [])
            c["exit_objects"] = ai.get("exit_objects", [])
            c["interest_tier"] = ai.get("interest_tier", "STANDARD")
            c["interest_score"] = ai.get("interest_score", 0.5)
            c["usage_role"] = ai.get("usage_role", "B_ROLL")
            c["scene_tags"] = ai.get("scene_tags", [])
            c["action_summary"] = ai.get("action_summary", "")
            c["shot_size"] = ai.get("shot_size", c["shot_size"])
            c["fg_energy"] = ai.get("fg_energy", c["fg_energy"])
            c["geometry_entry"] = ai.get("geometry_entry") if ai.get("geometry_entry") is not None else {}
            c["geometry_exit"] = ai.get("geometry_exit") if ai.get("geometry_exit") is not None else {}
            c["motion_physics"] = ai.get("motion_physics") if ai.get("motion_physics") is not None else {}
            c["lighting_and_time"] = ai.get("lighting_and_time") if ai.get("lighting_and_time") is not None else {}
            c["cinematography"] = ai.get("cinematography") if ai.get("cinematography") is not None else {}
            c["events_and_subjects"] = ai.get("events_and_subjects") if ai.get("events_and_subjects") is not None else {}
            c["story_card"] = ai.get("story_card") if isinstance(ai.get("story_card"), dict) else {}
        else:
            c.setdefault("entry_motion", c["motion_dir"])
            c.setdefault("exit_motion", c["motion_dir"])
            c.setdefault("entry_objects", [])
            c.setdefault("exit_objects", [])
            c.setdefault("interest_tier", "STANDARD")
            c.setdefault("usage_role", "B_ROLL")
            c.setdefault("geometry_entry", {})
            c.setdefault("geometry_exit", {})
            c.setdefault("motion_physics", {})
            c.setdefault("lighting_and_time", {})
            c.setdefault("cinematography", {})
            c.setdefault("events_and_subjects", {})
            c.setdefault("story_card", {})

    disallowed = set((profile_cfg.get("layout_rules") or {}).get("disallow_effects", []))
    ban_mono = "fx.hook.noir_to_color" in disallowed

    pool = [c for c in clips if not (ban_mono and c.get("is_monochrome"))] or clips
    used_counts: dict[str, int] = {}
    matches: list[dict[str, Any]] = []
    prev_clip: dict[str, Any] | None = None

    for idx_s, sh in enumerate(blueprint.get("shot_by_shot_timeline", [])):
        cam = sh.get("camera") or {}
        want_size = str(cam.get("shot_size", "MS")).upper()
        if want_size == "POV" or want_size == "TOP_DOWN":
            want_size = "CU"
        want_motion = str(cam.get("homography_motion_class", "static"))
        shot_dur = max(0.5, (float(sh["end_ms"]) - float(sh["start_ms"])) / 1000.0)
        want_fg = float(cam.get("fg_motion_energy", 5.0))
        want_txt = f"{cam.get('subject_and_action', '')} {sh.get('text', '')} {sh.get('narrative_role', '')}".lower()
        total_shots = max(1, len(blueprint.get("shot_by_shot_timeline", [])))

        best_clip = None
        best_score = -999.0
        best_edge: dict[str, Any] | None = None
        for c in pool:
            s_sz = _size_score(want_size, c["shot_size"])
            s_mot = _motion_score(want_motion, c.get("entry_motion") or c["motion_dir"])
            s_dur = 0.15 if c["dur"] >= shot_dur else max(0.0, 0.15 * (c["dur"] / shot_dur))
            s_fg = max(0.0, 0.10 - abs(want_fg - c["fg_energy"]) * 0.004)
            s_tier = 0.0
            usage_role = str(c.get("usage_role") or "").upper()
            interest_tier = str(c.get("interest_tier") or "STANDARD").upper()
            if idx_s == 0 and usage_role == "HERO_HOOK":
                s_tier += 0.24
            elif idx_s == 0 and interest_tier == "HERO_HOOK":
                s_tier += 0.22
            elif usage_role == "BORING" or interest_tier == "BORING":
                s_tier -= 0.28

            # v4.7 Narrative Story Card matching: script keywords + narrative role + HUD/text zone
            sc = c.get("story_card") or {}
            s_story = 0.0
            if sc:
                uses = set(sc.get("best_creative_uses") or [])
                if idx_s == 0 and "hook_opener" in uses:
                    s_story += 0.14
                elif idx_s == total_shots - 1 and ("finale_lock" in uses or "result_payoff" in uses):
                    s_story += 0.14
                elif 0 < idx_s < total_shots - 1 and ("process_step" in uses or "proof_shot" in uses):
                    s_story += 0.08
                if sh.get("has_text") or sh.get("on_screen_graphics"):
                    if str(sc.get("clean_text_zone") or "none") != "none":
                        s_story += 0.08
                kw_hits = sum(1 for kw in (sc.get("story_fit_keywords") or []) if kw and str(kw).lower() in want_txt)
                if kw_hits:
                    s_story += min(0.18, kw_hits * 0.06)

            s_pair = 0.0
            edge = None
            edge_axis = ""
            if prev_clip is not None:
                edge = _lookup_creative_edge(creative_edge_map, prev_clip, c)
                if edge is not None:
                    edge_axis = _edge_axis(edge)
                    s_pair += CREATIVE_AXIS_BONUS.get(edge_axis, 0.18)
                elif (prev_clip["id"], c["id"]) in match_pair_lookup:
                    s_pair += 0.28
                elif prev_clip.get("exit_motion") != "static" and prev_clip.get("exit_motion") == c.get("entry_motion"):
                    s_pair += 0.14

                prev_angle = _get_camera_angle(prev_clip)
                cur_angle = _get_camera_angle(c)
                if prev_angle == "underbody_up" and cur_angle == "top_down" and edge_axis != "CROSS_OBJECT_SHAPE_MATCH":
                    s_pair -= 0.10
                elif prev_angle and cur_angle and prev_angle == cur_angle:
                    s_pair += 0.04

            reuse_pen = used_counts.get(c["id"], 0) * 0.45
            tot = s_sz + s_mot + s_dur + s_fg + s_tier + s_story + s_pair - reuse_pen
            if tot > best_score:
                best_score = tot
                best_clip = c
                best_edge = edge

        assert best_clip is not None
        used_counts[best_clip["id"]] = used_counts.get(best_clip["id"], 0) + 1
        prev_clip = best_clip
        best_axis = _edge_axis(best_edge) if best_edge else None
        best_hint = (
            best_edge.get("suggested_transition")
            or best_edge.get("transition_hint")
            or best_edge.get("recommended_transition")
        ) if best_edge else None
        best_sc = best_clip.get("story_card") or {}
        matches.append({
            "shot_id": sh["shot_id"],
            "want_shot_size": want_size,
            "want_motion": want_motion,
            "matched_clip_id": best_clip["id"],
            "matched_path": best_clip["cached_path"],
            "matched_shot_size": best_clip["shot_size"],
            "matched_motion": best_clip["motion_dir"],
            "entry_motion": best_clip.get("entry_motion", best_clip["motion_dir"]),
            "exit_motion": best_clip.get("exit_motion", best_clip["motion_dir"]),
            "entry_objects": best_clip.get("entry_objects", []),
            "exit_objects": best_clip.get("exit_objects", []),
            "interest_tier": best_clip.get("interest_tier", "STANDARD"),
            "usage_role": best_clip.get("usage_role", "B_ROLL"),
            "creative_match_axis": best_axis or None,
            "creative_transition_hint": best_hint,
            "lighting_summary": _summarize_lighting(best_clip),
            "geometry_summary": _summarize_geometry(best_clip),
            "clean_text_zone": best_sc.get("clean_text_zone"),
            "short_story": best_sc.get("short_story"),
            "match_score": round(max(0.0, min(1.0, best_score)), 3),
        })

    avg_score = round(sum(m["match_score"] for m in matches) / max(1, len(matches)), 3)
    return {"avg_shot_match_score": avg_score, "matches": matches}
