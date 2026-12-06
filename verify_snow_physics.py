"""
Stage 1.6D.2 (Audit Tooling) — Rigorous Physical Snow Verification Engine
Project: SkyfrostNail (Baseline: 12f4827, Scene & Art Assets FROZEN)

Key Engineering Guarantees:
  1. Splits whole-mesh floating (`is_whole_floating`) and local floating (`has_local_floating`)
     into independent metrics; overall embed ratio NEVER masks local floating.
  2. Traverses 100% of bottom faces (`normal.z < -0.20`) with dense barycentric interior
     sampling on larger triangles (ZERO sparse `::step` skipping).
  3. Uses true geometric ray-parity inside/outside containment for closed support meshes +
     exact heightfield Z containment for open terrain sheets + true nearest-surface contact
     distance — completely immune to overhead-rock ray interference!
  4. Restricts valid support objects strictly to each snow mesh's corresponding rock/ruin
     objects and legal terrain (never other snow or unrelated props).
  5. Fails explicitly (`NO_VALID_BOTTOM_SAMPLES`) when a snow mesh has zero valid bottom
     samples — NEVER defaults to pass.
  6. Reports `max_hover_gap_m`, `floating_area_ratio`, `contiguous_floating_region_count`,
     `problem_mesh_name`, and exact world coordinates `[x, y, z]` of worst & regional gaps.

Run audit on frozen Stage 1.6D.1 scene via:
  blender --background D:\\Projects\\SkyfrostNail\\dragonspine_terrain_snow_v16_d1.blend --python D:\\Projects\\SkyfrostNail\\verify_snow_physics.py
"""
import os
import json
import math
from collections import deque
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\SkyfrostNail"
AUDIT_JSON_OUT = os.path.join(ROOT, "renders", "stage_1_6d1", "snow_physics_audit_v16_d1.json")

# Explicit legal support mapping for frozen Stage 1.6D.1 scene
TERRAIN_SHEET_NAME = "GEO_Valley_Asymmetric_Basin"

LEGAL_SUPPORT_MAP = {
    "SNOW_A_LeftMassif_Shoulders": [
        "GEO_Left_Mountain_Massif", "GEO_A_Left_FaultRib_01",
        "GEO_A_Left_L2_BladePeak_04", "GEO_A_Left_BaseStrata_05",
        "GEO_A_Left_BaseStrata_06", TERRAIN_SHEET_NAME,
    ],
    "SNOW_A_RightMassif_Shoulders": [
        "GEO_Right_Cliff_Massif", "GEO_B_Right_Headland_01",
        "GEO_B_Right_ConcaveBay_02", "GEO_B_Right_Shoulder_03",
        "GEO_B_Right_OverhangSupport", TERRAIN_SHEET_NAME,
    ],
    "SNOW_A_FG_Ledge_Cap": ["GEO_FG_Perched_Ledge", TERRAIN_SHEET_NAME],
    "SNOW_A_Far_BG1_Slopes": ["GEO_Far_BG1_Escarpment", "GEO_D_Far_BG1_Crag_01", TERRAIN_SHEET_NAME],
    "SNOW_A_Far_BG2_Leeward": ["GEO_Far_BG2_TiltedMassif", "GEO_D_Far_BG2_PrimaryFault_02"],
    "SNOW_A_Far_BG3_Leeward": ["GEO_Far_BG3_FarRightPeak"],
    "SNOW_B_LeftBase_Ledge": ["GEO_A_Left_BaseStrata_05", "GEO_Left_Mountain_Massif", TERRAIN_SHEET_NAME],
    "SNOW_B_RightBase_Ledge04": ["GEO_B_Right_BaseTerrace_04", "GEO_Right_Cliff_Massif", TERRAIN_SHEET_NAME],
    "SNOW_B_RightBase_Ledge05": ["GEO_B_Right_BaseTerrace_05", "GEO_Right_Cliff_Massif", TERRAIN_SHEET_NAME],
    "SNOW_B_RightBase_Slab06": ["GEO_B_Right_BaseSlab_06", "GEO_Right_Cliff_Massif", TERRAIN_SHEET_NAME],
    "SNOW_B_RightOverhang_Plinth": [
        "GEO_B_Right_OverhangSupport", "GEO_B_Right_ConcaveBay_02",
        "GEO_Right_Cliff_Massif", TERRAIN_SHEET_NAME,
    ],
    "SNOW_B_BenchRetain_04": ["GEO_C_Bench_RetainLedge_04", TERRAIN_SHEET_NAME],
    "SNOW_B_BenchRetain_05": ["GEO_C_Bench_RetainLedge_05", TERRAIN_SHEET_NAME],
    "SNOW_C_LeftFoothill_Apron": [
        TERRAIN_SHEET_NAME, "GEO_Left_Mountain_Massif",
        "GEO_A_Left_BaseStrata_05", "GEO_A_Left_BaseStrata_06", "GEO_A_Left_FaultRib_01",
    ],
    "SNOW_C_RightFoothill_Apron": [
        TERRAIN_SHEET_NAME, "GEO_Right_Cliff_Massif",
        "GEO_B_Right_BaseTerrace_04", "GEO_B_Right_BaseTerrace_05",
        "GEO_B_Right_BaseSlab_06", "GEO_B_Right_OverhangSupport",
    ],
    "SNOW_C_Basin_RightDriftBank": [TERRAIN_SHEET_NAME, "GEO_B_Right_BaseSlab_06"],
    "SNOW_C_Basin_ArchwaySlopeDrift": [
        TERRAIN_SHEET_NAME, "PH_Ruin_Archway",
        "GEO_C_Bench_RetainLedge_04", "GEO_C_Bench_RetainLedge_05",
    ],
    "SNOW_D_UpperSteps_HalfBuryBank": [TERRAIN_SHEET_NAME, "PH_Upper_Steps", "GEO_Left_Mountain_Massif"],
    "SNOW_D_RuinArchway_Caps": ["PH_Ruin_Archway"],
    "SNOW_E_MidOutcrop_Main": [
        "GEO_Midground_Stepped_Outcrop", "GEO_C_MidOutcrop_Dome_01",
        "GEO_C_MidOutcrop_Terrace_02", "GEO_C_MidOutcrop_FrontShelf_03", TERRAIN_SHEET_NAME,
    ],
    "SNOW_E_MidOutcrop_TerraceCap": [
        "GEO_C_MidOutcrop_Terrace_02", "GEO_Midground_Stepped_Outcrop", TERRAIN_SHEET_NAME,
    ],
    "SNOW_E_MidOutcrop_ShelfCap": [
        "GEO_C_MidOutcrop_FrontShelf_03", "GEO_Midground_Stepped_Outcrop", TERRAIN_SHEET_NAME,
    ],
}


def build_world_bvh(obj):
    """Build world-space triangulated BVHTree and AABB for a mesh object."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.transform(bm, matrix=obj.matrix_world, verts=bm.verts[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bvh = BVHTree.FromBMesh(bm)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    aabb = (Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))) if xs else None
    bm.free()
    return bvh, aabb


def point_in_aabb(pt, aabb, pad=0.05):
    if aabb is None:
        return False
    bmin, bmax = aabb
    return (
        bmin.x - pad <= pt.x <= bmax.x + pad
        and bmin.y - pad <= pt.y <= bmax.y + pad
        and bmin.z - pad <= pt.z <= bmax.z + pad
    )


def ray_parity_inside_closed_bvh(bvh, aabb, pt):
    """
    True geometric inside/outside test for a closed manifold BVH using dual-direction ray parity.
    Completely immune to overhead/neighboring geometry outside the tested closed volume!
    """
    if not point_in_aabb(pt, aabb, pad=0.01):
        return False

    # Two non-axis irrational directions to guard against grazing triangle edges
    dirs = (
        Vector((0.37139068, 0.55708601, 0.74278135)),
        Vector((-0.61545745, 0.24618298, 0.74854851)),
    )
    inside_votes = 0
    for d in dirs:
        hits = 0
        origin = pt + d * 1e-4
        for _ in range(64):
            loc, norm, idx, dist = bvh.ray_cast(origin, d, 5000.0)
            if loc is None:
                break
            hits += 1
            origin = loc + d * 1e-3
        if (hits % 2) == 1:
            inside_votes += 1
    return inside_votes >= 1


def point_below_open_terrain_sheet(bvh, aabb, pt, contact_tol=0.05):
    """
    For an open terrain heightfield sheet (`GEO_Valley_Asymmetric_Basin`):
    Casts a vertical ray from high above (z + 500m) straight down (-Z) to find ground Z at (pt.x, pt.y).
    Returns (is_embedded_or_contact, vertical_gap_above_ground_or_None).
    """
    if aabb is None:
        return False, None
    bmin, bmax = aabb
    if not (bmin.x - 0.1 <= pt.x <= bmax.x + 0.1 and bmin.y - 0.1 <= pt.y <= bmax.y + 0.1):
        return False, None
    sky_origin = Vector((pt.x, pt.y, bmax.z + 200.0))
    loc, _, _, _ = bvh.ray_cast(sky_origin, Vector((0.0, 0.0, -1.0)), 2000.0)
    if loc is None:
        return False, None
    dz = pt.z - loc.z
    if dz <= contact_tol:
        return True, 0.0
    return False, dz


def sample_triangle_points(v0, v1, v2, area):
    """
    Dense deterministic interior sampling for a triangle:
      - area <= 0.50 m²: centroid (1 sample)
      - 0.50 < area <= 4.0 m²: centroid + 3 weighted sub-centroids (4 samples)
      - area > 4.0 m²: regular barycentric grid N×N (N up to 6 -> up to 21 samples)
    Returns list of (world_point, area_weight).
    """
    c = (v0 + v1 + v2) / 3.0
    if area <= 0.50:
        return [(c, area)]
    if area <= 4.0:
        pts = [
            c,
            (v0 * 2.0 + v1 + v2) / 4.0,
            (v0 + v1 * 2.0 + v2) / 4.0,
            (v0 + v1 + v2 * 2.0) / 4.0,
        ]
        w = area / 4.0
        return [(p, w) for p in pts]

    n = min(6, max(3, int(math.ceil(math.sqrt(area / 1.5)))))
    pts = []
    for i in range(n):
        for j in range(n - i):
            u = (i + 0.3333) / float(n)
            v = (j + 0.3333) / float(n)
            w = 1.0 - u - v
            if w > 0.0:
                pts.append(v0 * u + v1 * v + v2 * w)
    if not pts:
        return [(c, area)]
    aw = area / float(len(pts))
    return [(p, aw) for p in pts]


def verify_snow_object(
    snow_obj,
    support_entries,
    hover_threshold_m=0.08,
    contact_tol_m=0.05,
    whole_float_area_ratio=0.90,
    bottom_normal_z_max=-0.20,
):
    """
    Verify a single snow mesh against its explicit list of legal `support_entries`,
    where each entry is `(name, bvh, aabb, is_open_sheet)`.
    """
    bm = bmesh.new()
    bm.from_mesh(snow_obj.data)
    bmesh.ops.transform(bm, matrix=snow_obj.matrix_world, verts=bm.verts[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    nm_edges = sum(1 for e in bm.edges if not e.is_manifold)
    deg_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-6)

    # Self-intersection check (non-adjacent triangles)
    sbvh = BVHTree.FromBMesh(bm)
    self_intersections = 0
    for f1_idx, f2_idx in sbvh.overlap(sbvh):
        if f1_idx >= f2_idx:
            continue
        if set(bm.faces[f1_idx].verts).isdisjoint(bm.faces[f2_idx].verts):
            self_intersections += 1

    # Select ALL bottom faces (NO sparse skipping!)
    bottom_faces = [f for f in bm.faces if f.normal.z < bottom_normal_z_max and f.calc_area() >= 1e-6]

    if not bottom_faces or not support_entries:
        reason = "NO_VALID_BOTTOM_SAMPLES" if not bottom_faces else "NO_LEGAL_SUPPORT_OBJECTS"
        bm.free()
        return {
            "problem_mesh_name": snow_obj.name,
            "status": "FAIL",
            "failure_reasons": [reason],
            "nm_edges": nm_edges,
            "deg_faces": deg_faces,
            "self_intersections": self_intersections,
            "bottom_face_count": len(bottom_faces),
            "total_sample_count": 0,
            "total_bottom_area_m2": 0.0,
            "embedded_or_contact_area_ratio": 0.0,
            "floating_area_ratio": 1.0,
            "max_hover_gap_m": None,
            "is_whole_floating": True,
            "has_local_floating": True,
            "contiguous_floating_region_count": 0,
            "worst_floating_world_coords": None,
            "floating_regions": [],
            "legal_supports_checked": [s[0] for s in support_entries],
        }

    total_bottom_area = 0.0
    embedded_area = 0.0
    floating_area = 0.0
    total_samples = 0
    max_hover_gap = 0.0
    worst_pt = None
    floating_faces = {}  # BMFace -> (max_gap_on_face, worst_pt_on_face)

    for f in bottom_faces:
        area = f.calc_area()
        total_bottom_area += area
        v0, v1, v2 = f.verts[0].co, f.verts[1].co, f.verts[2].co
        samples = sample_triangle_points(v0, v1, v2, area)
        face_max_gap = 0.0
        face_worst_pt = None

        for pt, aw in samples:
            total_samples += 1
            is_supported = False
            best_gap = None

            # 1. Check geometric containment / true surface contact across ALL legal supports
            for sup_name, sup_bvh, sup_aabb, is_open_sheet in support_entries:
                if is_open_sheet:
                    emb, dz = point_below_open_terrain_sheet(sup_bvh, sup_aabb, pt, contact_tol=contact_tol_m)
                    if emb:
                        is_supported = True
                        best_gap = 0.0
                        break
                    elif dz is not None:
                        if best_gap is None or dz < best_gap:
                            best_gap = dz
                else:
                    # Closed manifold rock/ruin: check ray-parity inside OR nearest contact <= contact_tol_m
                    if ray_parity_inside_closed_bvh(sup_bvh, sup_aabb, pt):
                        is_supported = True
                        best_gap = 0.0
                        break
                    n_loc, _, _, n_dist = sup_bvh.find_nearest(pt)
                    if n_loc is not None and n_dist <= contact_tol_m:
                        is_supported = True
                        best_gap = 0.0
                        break
                    # Strictly outside & not in contact -> cast DOWNWARD (-Z) ray to measure real hover gap
                    dn_loc, _, _, dn_dist = sup_bvh.ray_cast(pt, Vector((0.0, 0.0, -1.0)), 500.0)
                    if dn_loc is not None:
                        if best_gap is None or dn_dist < best_gap:
                            best_gap = dn_dist

            if is_supported:
                embedded_area += aw
            else:
                gap = best_gap if best_gap is not None else 999.0
                if gap > hover_threshold_m:
                    floating_area += aw
                    if gap > face_max_gap:
                        face_max_gap = gap
                        face_worst_pt = pt
                    if gap > max_hover_gap:
                        max_hover_gap = gap
                        worst_pt = pt
                else:
                    embedded_area += aw

        if face_max_gap > hover_threshold_m:
            floating_faces[f] = (face_max_gap, face_worst_pt)

    # Compute contiguous floating regions (BFS connected components over floating bottom faces)
    visited = set()
    regions = []
    for f in floating_faces:
        if f in visited:
            continue
        q = deque([f])
        visited.add(f)
        comp_area = 0.0
        comp_max_gap = 0.0
        comp_worst_pt = None
        comp_faces = 0
        while q:
            cur = q.popleft()
            comp_faces += 1
            comp_area += cur.calc_area()
            fg, fpt = floating_faces[cur]
            if fg > comp_max_gap:
                comp_max_gap = fg
                comp_worst_pt = fpt
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf in floating_faces and nf not in visited:
                        visited.add(nf)
                        q.append(nf)
        regions.append({
            "face_count": comp_faces,
            "area_m2": round(comp_area, 3),
            "max_gap_m": round(comp_max_gap, 3),
            "worst_world_coord": [round(comp_worst_pt.x, 3), round(comp_worst_pt.y, 3), round(comp_worst_pt.z, 3)] if comp_worst_pt else None,
        })

    regions.sort(key=lambda r: r["max_gap_m"], reverse=True)
    embed_ratio = embedded_area / max(1e-6, total_bottom_area)
    float_ratio = floating_area / max(1e-6, total_bottom_area)

    is_whole_floating = (float_ratio >= whole_float_area_ratio)
    has_local_floating = (len(regions) > 0 or max_hover_gap > hover_threshold_m)

    failure_reasons = []
    if is_whole_floating:
        failure_reasons.append("WHOLE_FLOATING")
    if has_local_floating:
        failure_reasons.append("LOCAL_FLOATING")

    status = "FAIL" if failure_reasons else "PASS"

    bm.free()
    return {
        "problem_mesh_name": snow_obj.name,
        "status": status,
        "failure_reasons": failure_reasons,
        "nm_edges": nm_edges,
        "deg_faces": deg_faces,
        "self_intersections": self_intersections,
        "bottom_face_count": len(bottom_faces),
        "total_sample_count": total_samples,
        "total_bottom_area_m2": round(total_bottom_area, 3),
        "embedded_or_contact_area_ratio": round(embed_ratio, 4),
        "floating_area_ratio": round(float_ratio, 4),
        "max_hover_gap_m": round(max_hover_gap, 3),
        "is_whole_floating": is_whole_floating,
        "has_local_floating": has_local_floating,
        "contiguous_floating_region_count": len(regions),
        "worst_floating_world_coords": [round(worst_pt.x, 3), round(worst_pt.y, 3), round(worst_pt.z, 3)] if worst_pt else None,
        "floating_regions": regions[:5],
        "legal_supports_checked": [s[0] for s in support_entries],
    }


def audit_scene():
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
    if col_snow is None:
        raise RuntimeError("Collection '09_Stage16D_Volumetric_Snow' not found!")

    # Prebuild BVHs for all referenced legal support objects
    needed_supports = set()
    for s_list in LEGAL_SUPPORT_MAP.values():
        needed_supports.update(s_list)
    bvh_cache = {}
    for s_name in sorted(needed_supports):
        sobj = bpy.data.objects.get(s_name)
        if sobj is not None and sobj.type == 'MESH':
            bvh, aabb = build_world_bvh(sobj)
            is_open = (s_name == TERRAIN_SHEET_NAME)
            bvh_cache[s_name] = (s_name, bvh, aabb, is_open)

    results = {}
    summary = {
        "baseline_commit": "12f4827",
        "blend_file": os.path.basename(bpy.data.filepath),
        "total_snow_meshes": 0,
        "passed_count": 0,
        "failed_count": 0,
        "whole_floating_count": 0,
        "local_floating_count": 0,
        "no_sample_count": 0,
        "max_hover_gap_scene_m": 0.0,
        "total_floating_regions": 0,
        "total_self_intersections": 0,
        "failed_mesh_names": [],
    }

    for snow_obj in sorted(col_snow.objects, key=lambda o: o.name):
        if snow_obj.type != 'MESH':
            continue
        summary["total_snow_meshes"] += 1
        legal_names = LEGAL_SUPPORT_MAP.get(snow_obj.name, [TERRAIN_SHEET_NAME])
        support_entries = [bvh_cache[n] for n in legal_names if n in bvh_cache]
        res = verify_snow_object(snow_obj, support_entries)
        results[snow_obj.name] = res

        if res["status"] == "PASS":
            summary["passed_count"] += 1
        else:
            summary["failed_count"] += 1
            summary["failed_mesh_names"].append(snow_obj.name)
        if res["is_whole_floating"]:
            summary["whole_floating_count"] += 1
        if res["has_local_floating"]:
            summary["local_floating_count"] += 1
        if "NO_VALID_BOTTOM_SAMPLES" in res["failure_reasons"]:
            summary["no_sample_count"] += 1
        if res["max_hover_gap_m"] is not None and res["max_hover_gap_m"] > summary["max_hover_gap_scene_m"]:
            summary["max_hover_gap_scene_m"] = res["max_hover_gap_m"]
        summary["total_floating_regions"] += res["contiguous_floating_region_count"]
        summary["total_self_intersections"] += res["self_intersections"]

    payload = {"summary": summary, "per_mesh": results}
    os.makedirs(os.path.dirname(AUDIT_JSON_OUT), exist_ok=True)
    with open(AUDIT_JSON_OUT, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)

    print("=== SNOW PHYSICS AUDIT SUMMARY ===")
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    print("=== PER-MESH RESULTS ===")
    for k, v in results.items():
        print(
            f"  {k}: {v['status']} reasons={v['failure_reasons']} "
            f"faces={v['bottom_face_count']} samples={v['total_sample_count']} "
            f"maxGap={v['max_hover_gap_m']}m floatArea={v['floating_area_ratio']*100:.1f}% "
            f"regions={v['contiguous_floating_region_count']} worstPt={v['worst_floating_world_coords']} "
            f"selfInt={v['self_intersections']}"
        )
    print("SAVED_AUDIT:", AUDIT_JSON_OUT)


if __name__ == "__main__":
    audit_scene()
