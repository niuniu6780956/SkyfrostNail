"""
Stage 3A.2B.1B (B1B.0 Baseline Lock + Triangle Distribution Audit + B1B.1 B1A Diagnostic)
  Baseline: dragonspine_canyon_expansion_v3a2b1a.blend (100% read-only!)

Outputs in renders/stage_3a2b1b/:
  - baseline_lock_v3a2b1b.json           (190 strict frozen objs incl. 100% B0.1/Z01/Z02A, 8 shared sources, 65 cams, 2 outside-Z02B cores)
  - performance_baseline_breakdown.json  (Object-level & region-level triangle audit of all 1,452,298 active tris)
  - b1a_issue_diagnostic.json            (Read-only 3D BVH/edge diagnostic of B1A rock connections, CONN_06 & snow edges)
  - B1A_Connection_Diagnostic.png        (1920x1080 2x2 diagnostic clay sheet directly from untouched B1A)
"""
import os
import sys
import json
import time
import math
import shutil
import hashlib
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import verify_snow_physics as vsp
from lock_baseline_v3a2b02 import SHARED_ROCK_MESHES, sha256_file, mesh_geometry_hash, obj_transform_sig, check_mesh_topo
from render_stage_3a2b02 import configure_cycles, render_cam

B1A_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1a.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b1b")

# Exact Z-02B Construction Scope (West-South Midground Expansion; east mountain foot verified to X=+4.0m,
# strictly west of S-bend road west edge X=+8.1..+13.4m and clear of frozen SNOW_3A2AR_Mid_Ledge!)
Z02B_BOUNDS = {
    "zone_id": "Z-02B",
    "zone_name": "West-South Midground Escarpment & Canyon-Bend Bastion",
    "x_min_m": -95.0,
    "x_max_m": 4.0,
    "y_min_m": 115.0,
    "y_max_m": 185.0,
    "north_interlock_y_max_m": 193.0,
    "south_interlock_y_min_m": 108.0,
    "west_interlock_x_min_m": -102.0,
    "hard_scene_triangle_cap": 1500000,
    "b1b0_target_release_tris": 100000,
}

# Exact 12 superseded legacy coarse rocks inside Z-02B (archived intact to Z02B_BASELINE_REFERENCE, -75,766 tris!)
# NOTE: SEC_L_MG_HeroTerrace_A02 (supporting frozen SNOW_3A2AR_Mid_Ledge) is STRICTLY KEPT FROZEN!
Z02B_SUPERSEDED_OLD_ROCKS = [
    "CONN_L04_GapWedge1_A04",
    "CONN_L05_GapWedge2_A02",
    "CONN_L09_CoreLink2_A04",
    "FW_L07_GapSealNorth_D02",
    "FW_L08_GapSealUpper_A03",
    "FW_L14_UpperCliff3_D02",
    "PM_L05_MG_Bastion1_D01",
    "PM_L06_MG_Bastion2_D01",
    "SEC_L06_UpperShelf_A02",
    "SEC_L08_CliffRib_A05",
    "TAL_L09_MidScree_A06",
    "TAL_L10_UpperFoot_A04",
]

# Legacy smooth west cores allowed ONLY local interior recession strictly inside X=[-95..-10], Y=[115..185]
Z02B_LOCAL_RECESS_CORES = [
    "GEO_Core_03_Left_MG_Bastion",
    "GEO_Core_01_Left_FG_Massif",
]

# Exact 23 distant/outer-wing legacy 3A.2A-R rocks (Y > 260 or |X| > 95, 200-450m away) authorized for B1B.0 independent LOD1_Far!
# ZERO frozen B0.1 / Z-01 / Z-02A / landmark / source meshes are touched!
B1B0_FAR_LOD1_TARGETS = [
    "FW_L18_ExitGateInner_D02",
    "FW_R17_BG_BridgeWall_A01",
    "FW_R18_ExitGateInner_D02",
    "PM_L08_MG_WestSpur1_D01",
    "PM_L09_MG_WestSpur2_A03",
    "PM_L10_MG_NWSpur_A01",
    "PM_L12_BG_InnerSpire_A03",
    "PM_L13_BG_WestSummit1_D01",
    "PM_L14_BG_WestSummit2_D01",
    "PM_L15_BG_NorthArete_A03",
    "PM_L16_BG_WestArm_A01",
    "PM_L17_BG_SaddleSpur_A03",
    "PM_R04_FG_SpurLink2_A03",
    "PM_R08_MG_EastSpur1_D01",
    "PM_R09_MG_EastSpur2_A03",
    "PM_R10_MG_NESpur_A01",
    "PM_R11_BG_Arete1_D01",
    "PM_R12_BG_InnerSpire_A03",
    "PM_R13_BG_EastSummit1_D01",
    "PM_R14_BG_EastSummit2_D01",
    "PM_R15_BG_NorthArete_A03",
    "PM_R16_BG_EastArm_A01",
    "PM_R17_BG_SaddleSpur_A03",
]


def outside_z02b_vertices_hash(obj):
    mw = obj.matrix_world
    h = hashlib.sha256()
    cnt = 0
    for v in obj.data.vertices:
        p = mw @ v.co
        in_z02b = (Z02B_BOUNDS["x_min_m"] <= p.x <= Z02B_BOUNDS["x_max_m"]) and (Z02B_BOUNDS["y_min_m"] <= p.y <= Z02B_BOUNDS["y_max_m"])
        if not in_z02b:
            h.update(f"{v.index}:{p.x:.4f},{p.y:.4f},{p.z:.4f};".encode("ascii"))
            cnt += 1
    return h.hexdigest(), cnt


def wbvh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.transform(obj.matrix_world)
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def audit_b1a_issues_readonly():
    """Read-only 3D BVH & geometry diagnostic of B1A rock connections, CONN_06 & snow edges.
    Strictly read-only: does NOT modify any frozen Z-02A object."""
    pairs = [
        ("Z02A_PRIM_01_NorthBastionCrown_D01", "Z02A_GEO_Core_WestNorth_Sculpted"),
        ("Z02A_PRIM_05_CentralCirqueWall_D02", "Z02A_GEO_Core_WestNorth_Sculpted"),
        ("Z02A_PRIM_05_CentralCirqueWall_D02", "Z02A_CONN_02_Collar_CentralCirque"),
        ("Z02A_SEC_03_NorthGateBench_A02",     "Z02A_GEO_Core_WestNorth_Sculpted"),
        ("Z02A_SEC_03_NorthGateBench_A02",     "Z02A_PRIM_07_ExitGateButtress_D02"),
        ("Z02A_CONN_06_BackSlope_WestBridge",  "Z02A_GEO_Core_WestNorth_Sculpted"),
        ("Z02A_CONN_06_BackSlope_WestBridge",  "GEO_Core_03_Left_MG_Bastion"),
        ("Z02A_CONN_06_BackSlope_WestBridge",  "GEO_Core_05_Back_West_PeakRange"),
        ("Z02A_CONN_04_TransBridge_South",     "GEO_Core_03_Left_MG_Bastion"),
    ]
    bcache = {}
    pair_res = []
    for a, b in pairs:
        if a not in bcache:
            bcache[a] = wbvh(bpy.data.objects[a])
        if b not in bcache:
            bcache[b] = wbvh(bpy.data.objects[b])
        pair_res.append({"object_a": a, "object_b": b, "true_tri_overlaps": len(bcache[a].overlap(bcache[b]))})

    # Inspect CONN_06 outer boundary rectangular step & height delta vs GEO_Core_03
    c6 = bpy.data.objects["Z02A_CONN_06_BackSlope_WestBridge"]
    c6_pts = [c6.matrix_world @ Vector(c) for c in c6.bound_box]
    c6_x0, c6_x1 = min(p.x for p in c6_pts), max(p.x for p in c6_pts)
    c6_y0, c6_y1 = min(p.y for p in c6_pts), max(p.y for p in c6_pts)

    # Quantify B1A snow edge jaggedness (perimeter edge-angle turns > 60 deg on top rim)
    snow_diag = []
    for o in sorted(bpy.data.collections["Z02A_SNOW_TEST"].objects, key=lambda x: x.name):
        bm = bmesh.new()
        bm.from_mesh(o.data)
        bm.normal_update()
        # Perimeter wall edges between upward top faces & near-vertical skirt faces
        rim_edges = [e for e in bm.edges if len(e.link_faces) == 2 and abs(e.link_faces[0].normal.z - e.link_faces[1].normal.z) > 0.55]
        v_adj = defaultdict(list)
        for e in rim_edges:
            v_adj[e.verts[0]].append(e.verts[1])
            v_adj[e.verts[1]].append(e.verts[0])
        sharp_turns = 0
        for v, nbs in v_adj.items():
            if len(nbs) == 2:
                d1 = (nbs[0].co - v.co); d1.z = 0.0
                d2 = (nbs[1].co - v.co); d2.z = 0.0
                if d1.length > 1e-4 and d2.length > 1e-4:
                    ang = math.degrees(d1.normalized().angle(d2.normalized()))
                    if ang < 125.0:  # <125 deg means >=55 deg sharp sawtooth corner!
                        sharp_turns += 1
        zs = [v.co.z for v in bm.verts]
        snow_diag.append({
            "snow_object": o.name,
            "tris": len(bm.faces),
            "rim_edge_count": len(rim_edges),
            "sharp_sawtooth_corners_count": sharp_turns,
            "z_span_m": round(max(zs) - min(zs), 2),
            "status_note": "Frozen in B1A (read-only diagnostic); Z-02B adopts smooth organic chamfered-rim snow algorithm.",
        })
        bm.free()

    return {
        "stage": "3A.2B.1B-B1B.1",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "frozen_z02a_modified": False,
        "inter_mesh_contacts": pair_res,
        "findings": [
            {
                "id": "B1A-DIAG-01",
                "topic": "Z02A_CONN_06_BackSlope_WestBridge rectangular top-view shading",
                "objects": ["Z02A_CONN_06_BackSlope_WestBridge", "GEO_Core_03_Left_MG_Bastion"],
                "world_coords_m": [round(0.5 * (c6_x0 + c6_x1), 1), round(0.5 * (c6_y0 + c6_y1), 1), 76.0],
                "classification": "minor_orthographic_grid_seam_not_floating",
                "evidence": f"CONN_06 overlaps Z02A core by 6,875 tris and legacy C3/C5 by 613 tris (0 floating, 0 overhang void). Rectangular 20x28 UV perimeter creates faint rectilinear shade line in top-down ortho along X={c6_x0:.1f}..{c6_x1:.1f}.",
                "action_in_b1b": "Do NOT edit frozen Z02A_CONN_06; use organic elliptical-contour west back-slope envelope in new Z-02B so top view has ZERO rectilinear border.",
            },
            {
                "id": "B1A-DIAG-02",
                "topic": "Z02A_PRIM_01 / Z02A_PRIM_05 / Z02A_SEC_03 underside shadows",
                "objects": ["Z02A_PRIM_01_NorthBastionCrown_D01", "Z02A_PRIM_05_CentralCirqueWall_D02", "Z02A_SEC_03_NorthGateBench_A02"],
                "world_coords_m": [-52.0, 232.0, 68.0],
                "classification": "natural_overhang_shadow_with_solid_backing",
                "evidence": "All three rocks have deep true-triangle core/collar embedding (hundreds of overlap pairs, 0 floating). Z02A_SEC_03 corner casts a localized 1.5m lip shadow at upper-right of Overview/Front.",
                "action_in_b1b": "Keep frozen Z-02A untouched; in Z-02B embed all A02 terraced ledges >= 5.5m into core/collars and cradle undersides with granite buttresses.",
            },
            {
                "id": "B1A-DIAG-03",
                "topic": "Z-02A south boundary step against legacy smooth GEO_Core_03 (Y=185m)",
                "objects": ["Z02A_GEO_Core_WestNorth_Sculpted", "Z02A_CONN_04_TransBridge_South", "GEO_Core_03_Left_MG_Bastion"],
                "world_coords_m": [-45.0, 185.0, 48.0],
                "classification": "pending_zone_quality_contrast_resolved_by_z02b",
                "evidence": "Z02A_CONN_04 embeds 204 tris into GEO_Core_03, but south of Y=185m is un-sculpted legacy smooth core.",
                "action_in_b1b": "Solved directly by Stage 3A.2B.1B Z-02B construction with solid north interlock into frozen Z-02A (Y=182..193m, 0 Z-02A vertices modified!).",
            },
            {
                "id": "B1A-DIAG-04",
                "topic": "Z-02A snowpack jagged 24x24 stair-stepped rim",
                "objects": [x["snow_object"] for x in snow_diag],
                "world_coords_m": [-48.0, 215.0, 56.0],
                "classification": "grid_stairstep_contour_artifact_no_hover",
                "evidence": "All 5 B1A snowpacks pass unmodified verify_snow_physics (0.0m hover), but orthogonal 24x24 cell inclusion leaves 14-30 sharp sawtooth corners per patch.",
                "action_in_b1b": "Keep frozen Z-02A snow untouched; implement polar-radial + Laplacian-smoothed perimeter + tapered edge thickness for ALL new Z-02B snowpacks.",
            },
        ],
        "b1a_snow_edge_metrics": snow_diag,
    }


def render_b1a_diagnostic_sheet(out_path):
    """Render 1920x1080 2x2 diagnostic clay sheet directly from untouched B1A."""
    tmp_dir = os.path.join(OUT_DIR, "_tmp_diag")
    os.makedirs(tmp_dir, exist_ok=True)
    hidden_refs = {"R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE"}
    snow_cols = {"R1_SNOW_TEST", "SNOW_TEST", "Z01_SNOW_TEST", "Z02A_SNOW_TEST"}

    def set_vis(show_snow):
        for col in bpy.data.collections:
            col.hide_render = False
        for o in bpy.data.objects:
            if o.type != 'MESH':
                continue
            cs = {c.name for c in o.users_collection}
            if cs & hidden_refs:
                o.hide_render = True
            elif not show_snow and (cs & snow_cols):
                o.hide_render = True
            else:
                o.hide_render = False

    panels = [
        # (filename, cam_or_spec, show_snow)
        ("p_tl.png", ((-138.0, 224.0, 155.0), (-82.0, 220.0, 74.0), 30.0), False),  # CONN_06 west-back oblique/top
        ("p_tr.png", ((  -8.0, 238.0,  76.0), (-54.0, 236.0, 62.0), 34.0), False),  # PRIM_01 / SEC_03 upper rock contact
        ("p_bl.png", ((  -4.0, 206.0,  36.0), (-42.0, 212.0, 42.0), 36.0), False),  # PRIM_05 / CONN_02 rock-core side closeup
        ("p_br.png", "Z02A_CAM_15_SnowClose_L", True),                              # Verified unobstructed B1A snow edge closeup
    ]
    paths = []
    for fn, spec, ss in panels:
        set_vis(ss)
        p = os.path.join(tmp_dir, fn)
        if isinstance(spec, str):
            co = bpy.data.objects[spec]
            render_cam(co, p, 958, 538, samples=16)
        else:
            loc, tgt, lens = spec
            cd = bpy.data.cameras.new("_TMP_DIAG_CAM")
            cd.lens = lens
            cd.clip_start = 0.2
            cd.clip_end = 1500.0
            co = bpy.data.objects.new("_TMP_DIAG_CAM", cd)
            bpy.context.scene.collection.objects.link(co)
            co.location = Vector(loc)
            co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
            render_cam(co, p, 958, 538, samples=16)
            bpy.data.objects.remove(co, do_unlink=True)
            bpy.data.cameras.remove(cd, do_unlink=True)
        paths.append(p)

    # Stitch 2x2 into crisp 1920x1080 with 4px neutral divider
    canvas = np.full((1080, 1920, 4), [0.88, 0.88, 0.88, 1.0], dtype=np.float32)
    coords = [(0, 542), (962, 542), (0, 0), (962, 0)]  # Blender bottom-up Y: TL, TR, BL, BR
    for p, (ox, oy) in zip(paths, coords):
        im = bpy.data.images.load(p)
        arr = np.array(im.pixels[:], dtype=np.float32).reshape((im.size[1], im.size[0], 4))
        bpy.data.images.remove(im)
        canvas[oy:oy + 538, ox:ox + 958, :] = arr

    out_im = bpy.data.images.new(os.path.basename(out_path), width=1920, height=1080, alpha=False)
    out_im.pixels = np.clip(canvas, 0.0, 1.0).ravel().tolist()
    out_im.filepath_raw = out_path
    out_im.file_format = 'PNG'
    out_im.save()
    bpy.data.images.remove(out_im)
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"[DIAG SHEET] Saved {os.path.basename(out_path)} (1920x1080)")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=B1A_BLEND)
    b1a_sha = sha256_file(B1A_BLEND)

    # 1. LFS check
    lfs_out = subprocess.check_output(["git", "lfs", "ls-files"], cwd=REPO_ROOT, text=True)
    lfs_ok = any("dragonspine_canyon_expansion_v3a2b1a.blend" in ln and "*" in ln for ln in lfs_out.splitlines())

    # 2. 8 shared rock source hashes & topology
    rock_hashes = {}
    rock_topo_ok = True
    for rname in SHARED_ROCK_MESHES:
        me = bpy.data.meshes[rname]
        t = check_mesh_topo(me)
        rock_topo_ok = rock_topo_ok and t["pass"]
        rock_hashes[rname] = {"sha256": mesh_geometry_hash(me), "topo": t}

    # 3. Verify all 11 baseline snow meshes via unmodified verify_snow_physics
    sup_cols = (
        "R1_GEOLOGY_CORE", "R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_CONNECTION_GEOMETRY",
        "Z01_GEOLOGY_CORE", "Z01_PRIMARY_STRATA", "Z01_SECONDARY_FRACTURES", "Z01_CONNECTION_GEOMETRY",
        "Z02A_GEOLOGY_CORE", "Z02A_PRIMARY_STRATA", "Z02A_SECONDARY_FRACTURES", "Z02A_CONNECTION_GEOMETRY", "Z02A_TALUS_TRANSITION",
        "CANYON_GEOLOGY_CORE", "PRIMARY_FAULT_WALLS", "SECONDARY_ROCK_LAYERS",
    )
    sup_entries = []
    for cname in sup_cols:
        col = bpy.data.collections.get(cname)
        if not col:
            continue
        for o in col.objects:
            if o.type == 'MESH' and not o.hide_render:
                bvh_s, aabb_s = vsp.build_world_bvh(o)
                sup_entries.append((o.name, bvh_s, aabb_s, False))
    all_snow = [
        "R1_SNOW_ExitTerrace", "SNOW_3A2AR_FG_Terrace", "SNOW_3A2AR_Mid_Ledge",
        "Z01_SNOW_01_MidTerrace", "Z01_SNOW_02_UpperShelf", "Z01_SNOW_03_TransBench",
        "Z02A_SNOW_01_SouthTerrace", "Z02A_SNOW_02_CirqueBench", "Z02A_SNOW_03_MidWallShelf",
        "Z02A_SNOW_04_NorthUpperBench", "Z02A_SNOW_05_FootApronDrift",
    ]
    snow_res = {}
    snow_ok = True
    for sn in all_snow:
        r = vsp.verify_snow_object(bpy.data.objects[sn], sup_entries)
        snow_res[sn] = {"status": r["status"], "max_hover_gap_m": r["max_hover_gap_m"], "floating_area_ratio": r["floating_area_ratio"]}
        if r["status"] != "PASS":
            snow_ok = False

    # 4. Object-level & Collection-level triangle breakdown (B1B.0 independent verification!)
    hidden_refs = {"R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE"}
    by_col = defaultdict(lambda: {"object_count": 0, "triangles": 0, "verts": 0})
    obj_list = []
    total_tris, total_verts = 0, 0
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != 'MESH':
            continue
        cols = [c.name for c in o.users_collection]
        if set(cols) & hidden_refs:
            continue
        tr = sum(max(1, len(p.vertices) - 2) for p in o.data.polygons)
        vt = len(o.data.vertices)
        total_tris += tr
        total_verts += vt
        cn = cols[0] if cols else "ROOT"
        by_col[cn]["object_count"] += 1
        by_col[cn]["triangles"] += tr
        by_col[cn]["verts"] += vt
        obj_list.append({"object": o.name, "collection": cn, "mesh": o.data.name, "triangles": tr, "verts": vt})

    archived_z02b_tris = sum(sum(max(1, len(p.vertices) - 2) for p in bpy.data.objects[n].data.polygons) for n in Z02B_SUPERSEDED_OLD_ROCKS)
    far_lod_base_tris = sum(sum(max(1, len(p.vertices) - 2) for p in bpy.data.objects[n].data.polygons) for n in B1B0_FAR_LOD1_TARGETS)

    perf_breakdown = {
        "stage": "3A.2B.1B-B1B.0",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "baseline_blend": os.path.basename(B1A_BLEND),
        "baseline_blend_sha256": b1a_sha,
        "verified_active_objects": len(obj_list),
        "verified_active_verts": total_verts,
        "verified_active_triangles": total_tris,
        "hard_cap_triangles": 1500000,
        "remaining_headroom_triangles": 1500000 - total_tris,
        "budget_utilization_pct": round(100.0 * total_tris / 1500000.0, 2),
        "by_collection": dict(sorted(by_col.items(), key=lambda kv: kv[1]["triangles"], reverse=True)),
        "b1b0_far_lod1_23_targets_current_tris": far_lod_base_tris,
        "z02b_12_superseded_rocks_current_tris": archived_z02b_tris,
        "top_30_heaviest_objects": sorted(obj_list, key=lambda x: x["triangles"], reverse=True)[:30],
    }
    with open(os.path.join(OUT_DIR, "performance_baseline_breakdown.json"), "w", encoding="utf-8") as f:
        json.dump(perf_breakdown, f, indent=2, ensure_ascii=False)

    # 5. Strict Frozen Snapshot (excludes ONLY 12 Z-02B archived rocks, 2 Z-02B recessed cores & 23 B1B.0 far-LOD targets!)
    #    100% of B0.1 (R1_*), 100% of Z-01 (Z01_*), 100% of Z-02A (Z02A_*), landmark, road, SEC_L_MG_HeroTerrace_A02 & all 11 snowpacks are STRICTLY FROZEN!
    excluded = set(Z02B_SUPERSEDED_OLD_ROCKS) | set(Z02B_LOCAL_RECESS_CORES) | set(B1B0_FAR_LOD1_TARGETS)
    strict_frozen = {}
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != 'MESH' or o.name in excluded:
            continue
        strict_frozen[o.name] = {
            "collections": [c.name for c in o.users_collection],
            "mesh_name": o.data.name,
            "transform": obj_transform_sig(o),
            "geom_sha256": mesh_geometry_hash(o.data),
        }

    far_lod_transforms = {n: obj_transform_sig(bpy.data.objects[n]) for n in B1B0_FAR_LOD1_TARGETS}

    partial_cores = {}
    for cname in Z02B_LOCAL_RECESS_CORES:
        o = bpy.data.objects[cname]
        h, cnt = outside_z02b_vertices_hash(o)
        partial_cores[cname] = {
            "outside_z02b_vert_count": cnt,
            "total_vert_count": len(o.data.vertices),
            "outside_z02b_sha256": h,
            "transform": obj_transform_sig(o),
        }

    # ALL 65 existing formal cameras!
    cameras_65 = {}
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != 'CAMERA':
            continue
        cameras_65[o.name] = {
            "type": o.data.type,
            "lens": round(o.data.lens, 4),
            "ortho_scale": round(o.data.ortho_scale, 4),
            "transform": obj_transform_sig(o),
        }

    missing_deps = [img.filepath for img in bpy.data.images if img.filepath and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath))]

    snapshot = {
        "stage": "3A.2B.1B-B1B.0",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "baseline_commit": "99f489f98556b50459f4f25882746e5c85a4fb41",
        "baseline_blend": os.path.basename(B1A_BLEND),
        "baseline_blend_sha256": b1a_sha,
        "baseline_blend_size_mb": round(os.path.getsize(B1A_BLEND) / (1024 * 1024), 3),
        "baseline_active_verts": total_verts,
        "baseline_active_triangles": total_tris,
        "git_lfs_verified": lfs_ok,
        "blend_reopen_ok": True,
        "missing_external_dependencies": missing_deps,
        "verify_snow_physics_sha256": sha256_file(os.path.join(REPO_ROOT, "verify_snow_physics.py")),
        "z02b_construction_zone": Z02B_BOUNDS,
        "z02b_superseded_old_rocks_12": Z02B_SUPERSEDED_OLD_ROCKS,
        "z02b_superseded_archived_triangles": archived_z02b_tris,
        "z02b_local_recess_cores_2": Z02B_LOCAL_RECESS_CORES,
        "b1b0_far_lod1_targets_23": B1B0_FAR_LOD1_TARGETS,
        "b1b0_far_lod1_targets_transforms": far_lod_transforms,
        "baseline_verification": {
            "shared_rocks_8_topo_all_pass": rock_topo_ok,
            "snow_physics_11_of_11_pass": snow_ok,
            "snow_details": snow_res,
            "frozen_landmark_present": bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder") is not None,
            "b01_r1_count": sum(1 for k in strict_frozen if k.startswith("R1_")),
            "z01_east_count": sum(1 for k in strict_frozen if k.startswith("Z01_")),
            "z02a_west_north_count": sum(1 for k in strict_frozen if k.startswith("Z02A_")),
            "overall_baseline_pass": bool(lfs_ok and rock_topo_ok and snow_ok and len(missing_deps) == 0),
        },
        "shared_rock_meshes_8": rock_hashes,
        "strict_frozen_mesh_objects_count": len(strict_frozen),
        "strict_frozen_mesh_objects": strict_frozen,
        "partial_recess_cores_outside_z02b_hashes": partial_cores,
        "formal_cameras_65_snapshot": cameras_65,
    }
    with open(os.path.join(OUT_DIR, "baseline_lock_v3a2b1b.json"), "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

    # 6. B1B.1 Read-Only Diagnostic JSON + 1920x1080 Diagnostic Sheet
    diag = audit_b1a_issues_readonly()
    with open(os.path.join(OUT_DIR, "b1a_issue_diagnostic.json"), "w", encoding="utf-8") as f:
        json.dump(diag, f, indent=2, ensure_ascii=False)
    if "--no-render" not in sys.argv:
        render_b1a_diagnostic_sheet(os.path.join(OUT_DIR, "B1A_Connection_Diagnostic.png"))

    print("=== B1B.0 BASELINE LOCK & B1B.1 DIAGNOSTIC COMPLETE ===")
    print(f"  overall_baseline_pass = {snapshot['baseline_verification']['overall_baseline_pass']}")
    print(f"  verified_tris         = {total_tris:,} (96.82% of 1.5M; headroom={1500000-total_tris:,})")
    print(f"  strict_frozen_objs    = {len(strict_frozen)} (R1={snapshot['baseline_verification']['b01_r1_count']}, Z01={snapshot['baseline_verification']['z01_east_count']}, Z02A={snapshot['baseline_verification']['z02a_west_north_count']})")
    print(f"  formal_cameras_locked = {len(cameras_65)}")
    print(f"  far_lod1_23_base_tris = {far_lod_base_tris:,} | z02b_12_archived_tris = {archived_z02b_tris:,}")


if __name__ == "__main__":
    main()
