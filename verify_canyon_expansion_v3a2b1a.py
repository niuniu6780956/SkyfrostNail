"""
Stage 3A.2B.1A Comprehensive 14-Item Independent Engineering Audit Suite
  Audits dragonspine_canyon_expansion_v3a2b1a.blend against B0.2R baseline & baseline_lock_v3a2b1a.json.

Outputs 7 JSON audit files in renders/stage_3a2b1a/:
  1. geology_topology_audit.json      (Rock/Core/Connection/Snow topology + Reopen + External deps)
  2. geology_connection_audit.json    (20 Rock instances grounding/embedding + 8 Connections + 16 New cameras clearance)
  3. region_transition_audit.json     (South/North/West-back continuity, zero vertical back seam, ridge profile)
  4. road_clearance_audit.json        (Explicit S-bend road corridor encroachment audit every 2m across Y=180..260)
  5. snow_physics_audit.json          (Unmodified verify_snow_physics.py on ALL 11 snow meshes: 6 prior + 5 Z-02A)
  6. frozen_asset_integrity_audit.json(213 frozen objs incl. B0.1 & Z-01, 8 shared sources, 2 outside-Z02A cores, 49 cams, 10 protected files, Git LFS)
  7. performance_audit.json           (B0.2R vs B1A triangle/vertex/size/memory comparison vs <=120k delta & <=1.5M total)
"""
import os
import sys
import json
import time
import subprocess
from datetime import datetime, timezone
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import verify_snow_physics as vsp
from build_canyon_v3a2ar import terrain_height_at, path_center_x, road_half_width
from lock_baseline_v3a2b02 import SHARED_ROCK_MESHES, sha256_file, mesh_geometry_hash, obj_transform_sig
from lock_baseline_v3a2b1a import Z02A_LOCAL_RECESS_CORES, outside_z02a_vertices_hash
from verify_canyon_expansion_v3a2b02 import get_peak_rss_mb, world_bvh_and_aabb, aabb_overlap, audit_mesh_topology

B1A_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1a.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b1a")
SNAP_PATH = os.path.join(OUT_DIR, "baseline_lock_v3a2b1a.json")


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(SNAP_PATH, "r", encoding="utf-8") as f:
        snap = json.load(f)

    # Fresh reopen of finalized B1A blend
    bpy.ops.wm.open_mainfile(filepath=B1A_BLEND)
    b1a_sha = sha256_file(B1A_BLEND)
    blend_bytes = os.path.getsize(B1A_BLEND)

    # 1. TOPOLOGY AUDITS (8 Shared Sources + Z-02A Core + 8 Connections + 5 Snow Meshes)
    shared_topo = {m.split("_")[1]: audit_mesh_topology(bpy.data.meshes[m]) for m in SHARED_ROCK_MESHES}
    z2_core = bpy.data.objects["Z02A_GEO_Core_WestNorth_Sculpted"]
    c3_obj = bpy.data.objects["GEO_Core_03_Left_MG_Bastion"]
    c5_obj = bpy.data.objects["GEO_Core_05_Back_West_PeakRange"]
    terr_obj = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]

    z2_core_topo = audit_mesh_topology(z2_core.data)

    conn_col = bpy.data.collections["Z02A_CONNECTION_GEOMETRY"]
    conn_objs = sorted([o for o in conn_col.objects if o.type == 'MESH'], key=lambda x: x.name)
    conn_topo = {o.name: audit_mesh_topology(o.data) for o in conn_objs}

    snow_col = bpy.data.collections["Z02A_SNOW_TEST"]
    z2_snow_objs = sorted([o for o in snow_col.objects if o.type == 'MESH'], key=lambda x: x.name)
    z2_snow_topo = {o.name: audit_mesh_topology(o.data) for o in z2_snow_objs}

    # 2. ROCK GROUNDING, EMBEDDING, CONNECTIONS & 16 NEW CAMERAS CLEARANCE
    z2_rock_objs = []
    for cname in ("Z02A_PRIMARY_STRATA", "Z02A_SECONDARY_FRACTURES", "Z02A_TALUS_TRANSITION"):
        col = bpy.data.collections[cname]
        z2_rock_objs.extend(sorted([o for o in col.objects if o.type == 'MESH'], key=lambda x: x.name))

    z2_core_bvh, _ = world_bvh_and_aabb(z2_core)
    c3_bvh, _ = world_bvh_and_aabb(c3_obj)
    c5_bvh, _ = world_bvh_and_aabb(c5_obj)
    terr_bvh, _ = world_bvh_and_aabb(terr_obj)

    conn_bvhs, conn_aabbs, conn_grounding = {}, {}, []
    for co in conn_objs:
        cb, ca = world_bvh_and_aabb(co)
        conn_bvhs[co.name] = cb
        conn_aabbs[co.name] = ca
        c_z2 = len(cb.overlap(z2_core_bvh))
        c_c3 = len(cb.overlap(c3_bvh))
        c_c5 = len(cb.overlap(c5_bvh))
        c_ter = len(cb.overlap(terr_bvh))
        conn_grounding.append({
            "connection_mesh": co.name,
            "z02a_core_true_tri_pairs": c_z2,
            "legacy_c3_true_tri_pairs": c_c3,
            "legacy_c5_true_tri_pairs": c_c5,
            "terrain_true_tri_pairs": c_ter,
            "grounded_status": "PASS" if (c_z2 + c_c3 + c_c5 + c_ter) > 0 else "FAIL",
        })

    rock_bvhs, rock_aabbs = {}, {}
    for ro in z2_rock_objs:
        rb, ra = world_bvh_and_aabb(ro)
        rock_bvhs[ro.name] = rb
        rock_aabbs[ro.name] = ra

    aabb_pairs, true_tri_pairs, embed_tri_total = 0, 0, 0
    per_rock, floating_rocks, talus_ungrounded = [], [], 0
    for i, ro in enumerate(z2_rock_objs):
        rb, ra = rock_bvhs[ro.name], rock_aabbs[ro.name]
        c_z2 = len(rb.overlap(z2_core_bvh))
        c_c3 = len(rb.overlap(c3_bvh))
        c_c5 = len(rb.overlap(c5_bvh))
        c_ter = len(rb.overlap(terr_bvh))
        c_conn = sum(len(rb.overlap(cb)) for cb in conn_bvhs.values())
        nb_aabb, nb_tri = 0, 0
        for j, ro2 in enumerate(z2_rock_objs):
            if i == j:
                continue
            if aabb_overlap(ra, rock_aabbs[ro2.name]):
                nb_aabb += 1
                ov = len(rb.overlap(rock_bvhs[ro2.name]))
                if ov > 0:
                    nb_tri += 1
                if i < j:
                    aabb_pairs += 1
                    if ov > 0:
                        true_tri_pairs += 1
                        embed_tri_total += ov
        embed_tri_total += c_z2 + c_c3 + c_c5 + c_ter + c_conn
        supported = (c_z2 + c_c3 + c_c5 + c_ter + c_conn) > 0
        is_tal = any(c.name == "Z02A_TALUS_TRANSITION" for c in ro.users_collection)
        if not supported:
            floating_rocks.append(ro.name)
        if is_tal and (c_ter + c_conn + c_z2) == 0:
            talus_ungrounded += 1
        per_rock.append({
            "instance": ro.name,
            "collection": ro.users_collection[0].name,
            "shared_mesh": ro.data.name,
            "z02a_core_true_tri_pairs": c_z2,
            "legacy_cores_true_tri_pairs": c_c3 + c_c5,
            "terrain_true_tri_pairs": c_ter,
            "connection_mesh_tri_pairs": c_conn,
            "neighbor_aabb_overlaps": nb_aabb,
            "neighbor_true_tri_contacts": nb_tri,
            "support_status": "PASS" if supported else "FAIL",
        })

    # New 16 Z02A cameras clearance
    cam_bvhs = [z2_core_bvh, c3_bvh, c5_bvh, terr_bvh] + list(rock_bvhs.values()) + list(conn_bvhs.values())
    for cname in ("R1_GEOLOGY_CORE", "Z01_GEOLOGY_CORE", "Z01_PRIMARY_STRATA", "R1_PRIMARY_STRATA", "CANYON_GEOLOGY_CORE", "PRIMARY_FAULT_WALLS"):
        col = bpy.data.collections.get(cname)
        if col:
            for co in col.objects:
                if co.type == 'MESH' and not co.hide_render:
                    cam_bvhs.append(world_bvh_and_aabb(co)[0])
    cam_clearance = []
    for cam in sorted([o for o in bpy.data.collections["Z02A_REVIEW_CAMERAS"].objects if o.type == 'CAMERA'], key=lambda x: x.name):
        if cam.data.type == 'ORTHO':
            cam_clearance.append({"camera": cam.name, "type": "ORTHO", "status": "PASS"})
            continue
        min_d = min((b.find_nearest(cam.location)[3] for b in cam_bvhs if b.find_nearest(cam.location)[0] is not None), default=999.0)
        thresh = 1.5 if ("HumanEye" in cam.name or "Foot" in cam.name) else 3.0
        cam_clearance.append({
            "camera": cam.name, "type": "PERSP", "lens_mm": round(cam.data.lens, 2),
            "min_clearance_m": round(min_d, 2), "status": "PASS" if min_d >= thresh else "FAIL",
        })

    # 3. REGION TRANSITION & WEST BACK-SLOPE CONTINUITY AUDIT
    z2_to_c3_tris = len(z2_core_bvh.overlap(c3_bvh))
    z2_to_c5_tris = len(z2_core_bvh.overlap(c5_bvh))
    bb_obj = bpy.data.objects["Z02A_CONN_06_BackSlope_WestBridge"]
    bb_bvh = conn_bvhs[bb_obj.name]
    bb_to_z2 = len(bb_bvh.overlap(z2_core_bvh))
    bb_to_leg = len(bb_bvh.overlap(c3_bvh)) + len(bb_bvh.overlap(c5_bvh))

    south_bridge_bvh = conn_bvhs["Z02A_CONN_04_TransBridge_South"]
    north_bridge_bvh = conn_bvhs["Z02A_CONN_05_TransBridge_North"]
    sb_to_c3 = len(south_bridge_bvh.overlap(c3_bvh))
    nb_to_c5 = len(north_bridge_bvh.overlap(c5_bvh))

    # Measure combined west ridge & west back-slope elevation continuity across Y=176..268!
    comb_bm = bmesh.new()
    for o in [z2_core, c3_obj, c5_obj] + z2_rock_objs + conn_objs:
        bt = bmesh.new()
        bt.from_mesh(o.data)
        bt.transform(o.matrix_world)
        vm = {v.index: comb_bm.verts.new(v.co) for v in bt.verts}
        for f in bt.faces:
            try:
                comb_bm.faces.new([vm[v.index] for v in f.verts])
            except ValueError:
                pass
        bt.free()
    comb_bvh = BVHTree.FromBMesh(comb_bm)
    comb_bm.free()

    ridge_profile = []
    west_back_x90_profile = []
    for y in range(176, 269, 4):
        best_z, best_x = -999.0, 0.0
        for x in range(-95, -24, 3):
            loc, _, _, _ = comb_bvh.ray_cast(Vector((x, y, 260.0)), Vector((0.0, 0.0, -1.0)), 340.0)
            if loc is not None and loc.z > best_z:
                best_z, best_x = loc.z, float(x)
        ridge_profile.append({"y_m": y, "crest_x_m": best_x, "crest_z_m": round(best_z, 2)})
        loc_b, _, _, _ = comb_bvh.ray_cast(Vector((-90.0, y, 260.0)), Vector((0.0, 0.0, -1.0)), 340.0)
        west_back_x90_profile.append({"y_m": y, "back_x_minus90_z_m": round(loc_b.z, 2) if loc_b else 0.0})

    min_ridge_z = min(p["crest_z_m"] for p in ridge_profile if 180 <= p["y_m"] <= 260)
    min_back_z = min(p["back_x_minus90_z_m"] for p in west_back_x90_profile if 184 <= p["y_m"] <= 256)
    trans_pass = (z2_to_c3_tris > 100 and z2_to_c5_tris > 100 and bb_to_z2 > 100 and bb_to_leg > 100 and min_ridge_z >= 75.0 and min_back_z >= 60.0)

    # 4. EXPLICIT S-BEND ROAD CORRIDOR CLEARANCE AUDIT (every 2m across Y=180..260!)
    z2_all_bm = bmesh.new()
    for o in [z2_core] + z2_rock_objs + conn_objs:
        bt = bmesh.new()
        bt.from_mesh(o.data)
        bt.transform(o.matrix_world)
        vm = {v.index: z2_all_bm.verts.new(v.co) for v in bt.verts}
        for f in bt.faces:
            try:
                z2_all_bm.faces.new([vm[v.index] for v in f.verts])
            except ValueError:
                pass
        bt.free()
    z2_all_bvh = BVHTree.FromBMesh(z2_all_bm)
    z2_all_bm.free()

    road_samples = []
    road_violations = []
    min_horiz_clearance_m = 999.0
    for y in range(180, 261, 2):
        rcx = path_center_x(y)
        rhw = road_half_width(y)
        tz = terrain_height_at(rcx, y)
        # Check overhead/intrusion vertically across full road width [rcx - rhw, rcx + rhw]
        intruded = False
        for frac in (-1.0, -0.5, 0.0, 0.5, 1.0):
            rx = rcx + frac * rhw
            tz_s = terrain_height_at(rx, y)
            loc, _, _, _ = z2_all_bvh.ray_cast(Vector((rx, y, 220.0)), Vector((0.0, 0.0, -1.0)), 260.0)
            if loc is not None and loc.z > tz_s + 0.15:
                intruded = True
                road_violations.append({"y_m": y, "x_m": round(rx, 2), "hit_z_m": round(loc.z, 2), "road_z_m": round(tz_s, 2)})
        # Measure horizontal distance from west road edge (rcx - rhw, y, tz + 1.0) to nearest Z-02A geometry
        edge_pt = Vector((rcx - rhw, y, tz + 1.0))
        near_loc, _, _, near_d = z2_all_bvh.find_nearest(edge_pt)
        d_val = round(near_d, 2) if near_loc is not None else 999.0
        min_horiz_clearance_m = min(min_horiz_clearance_m, d_val)
        road_samples.append({
            "y_m": y, "road_cx_m": round(rcx, 2), "road_half_w_m": round(rhw, 2),
            "west_edge_x_m": round(rcx - rhw, 2), "nearest_z02a_dist_m": d_val, "intruded": intruded,
        })
    road_pass = (len(road_violations) == 0 and min_horiz_clearance_m >= 1.2)

    # 5. UNMODIFIED VERIFY_SNOW_PHYSICS ON ALL 11 SNOW MESHES (6 prior + 5 Z-02A!)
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

    all_snow_names = [
        "R1_SNOW_ExitTerrace", "SNOW_3A2AR_FG_Terrace", "SNOW_3A2AR_Mid_Ledge",
        "Z01_SNOW_01_MidTerrace", "Z01_SNOW_02_UpperShelf", "Z01_SNOW_03_TransBench",
    ] + [o.name for o in z2_snow_objs]
    snow_results = {sn: vsp.verify_snow_object(bpy.data.objects[sn], sup_entries) for sn in all_snow_names}
    snow_passed = sum(1 for r in snow_results.values() if r["status"] == "PASS")

    # 6. FROZEN INTEGRITY (213 frozen objs incl. B0.1 & Z-01, 8 shared sources, 2 partial cores, 49 cams, 10 protected files, LFS)
    shared_hash_diffs = {
        m: mesh_geometry_hash(bpy.data.meshes[m])
        for m in SHARED_ROCK_MESHES
        if mesh_geometry_hash(bpy.data.meshes[m]) != snap["shared_rock_meshes_8"][m]["sha256"]
    }
    ext_missing, ext_tf_drifts, ext_geom_drifts = [], [], []
    for oname, ref in snap["strict_frozen_mesh_objects"].items():
        cur = bpy.data.objects.get(oname)
        if cur is None:
            ext_missing.append(oname); continue
        if obj_transform_sig(cur) != ref["transform"]:
            ext_tf_drifts.append(oname)
        if mesh_geometry_hash(cur.data) != ref["geom_sha256"]:
            ext_geom_drifts.append(oname)

    partial_core_drifts = []
    for cname, ref in snap["partial_recess_cores_outside_z02a_hashes"].items():
        cur = bpy.data.objects.get(cname)
        cur_h, cur_cnt = outside_z02a_vertices_hash(cur)
        if cur_h != ref["outside_z02a_sha256"] or cur_cnt != ref["outside_z02a_vert_count"] or obj_transform_sig(cur) != ref["transform"]:
            partial_core_drifts.append(cname)

    cam_drifts = []
    for cname, ref in snap["formal_cameras_49_snapshot"].items():
        co = bpy.data.objects.get(cname)
        if co is None or co.data.type != ref["type"] or round(co.data.lens, 4) != ref["lens"] or round(co.data.ortho_scale, 4) != ref["ortho_scale"] or obj_transform_sig(co) != ref["transform"]:
            cam_drifts.append(cname)

    protected_expected = {
        "verify_snow_physics.py": "0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd",
        "dragonspine_canyon_expansion_v3a2b02r.blend": "2a01e78c34b284ae7f444d6e7b211c94e8623780fb6a2c0d800a917296213e07",
        "dragonspine_canyon_expansion_v3a2b02.blend": "560761946091b2cdf5fbc328308a614211cb5fea9175d8946c3dfac6d590763c",
        "dragonspine_geology_finalized_v3a2b01.blend": "d096f402953da1a5b996fad56cab977f1ce4570cbae52f197753de1b10caf9d5",
        "dragonspine_geology_refinement_v3a2ar2.blend": "f2dcc078dfada32f71055b24459e2819992c27d52858f1e4bb3b2ac5ad073698",
        "dragonspine_geology_fusion_v3a2ar1.blend": "746ba8b1f8c0438925c935fb49e644a829a302d984ca2dc48b5fdc706ff15471",
        "dragonspine_canyon_blockout_v3a2ar.blend": "f3017ce24beb4afc08f944a27b0181e51cb06a15de8a2052b825650cfc1aafbc",
        "dragonspine_canyon_blockout_v3a2a.blend": "95567855c3ca90bf94336a2af883c24c48273e11d3b92d43433a2c12c78bd58e",
        "dragonspine_rock_library_v3a1r1.blend": "ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490",
        "dragonspine_final_v2f.blend": "004aabebb9f8d85393d281e28a9f906c3919aac8c1a9231d5ea4dbeb97c6373b",
    }
    protected_actual = {fn: sha256_file(os.path.join(REPO_ROOT, fn)) for fn in protected_expected}
    protected_all_ok = all(protected_actual[k] == v for k, v in protected_expected.items())
    missing_deps = [img.name for img in bpy.data.images if img.source == 'FILE' and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath))]
    lfs_rule_ok = "*.blend filter=lfs" in open(os.path.join(REPO_ROOT, ".gitattributes"), encoding="utf-8").read()

    # 7. PERFORMANCE & TRIANGLE BUDGET AUDIT
    active_scene_meshes = [
        o for o in bpy.data.objects
        if o.type == 'MESH' and not any(c.name in ("R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE") for c in o.users_collection)
    ]
    full_verts = sum(len(o.data.vertices) for o in active_scene_meshes)
    full_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in active_scene_meshes)
    delta_tris = full_tris - snap["baseline_active_triangles"]
    peak_rss_mb, _ = get_peak_rss_mb()

    all_topo_clean = (
        z2_core_topo["is_closed_manifold"] and z2_core_topo["degenerate_faces"] == 0
        and z2_core_topo["inconsistent_normal_edges"] == 0 and z2_core_topo["illegal_intra_mesh_self_intersections"] == 0
        and all(
            v["is_closed_manifold"] and v["degenerate_faces"] == 0
            and v["inconsistent_normal_edges"] == 0 and v["illegal_intra_mesh_self_intersections"] == 0
            for v in list(conn_topo.values()) + list(z2_snow_topo.values())
        )
    )

    payloads = {
        "geology_topology_audit.json": {
            "stage": "3A.2B.1A",
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "shared_rock_meshes_8_topology": shared_topo,
            "z02a_sculpted_core_topology": z2_core_topo,
            "z02a_connection_meshes_8_topology": conn_topo,
            "z02a_snow_meshes_5_topology": z2_snow_topo,
            "all_z02a_topology_clean": all_topo_clean,
            "scene_integrity": {
                "blend_reopen_ok": True,
                "missing_dependency_count": len(missing_deps),
                "active_scene_mesh_objects": len(active_scene_meshes),
                "unique_mesh_datablocks": len(set(o.data.name for o in active_scene_meshes)),
            },
        },
        "geology_connection_audit.json": {
            "stage": "3A.2B.1A",
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "summary": {
                "z02a_rock_instances": len(z2_rock_objs),
                "z02a_connection_meshes": len(conn_objs),
                "floating_rock_count": len(floating_rocks),
                "floating_rocks": floating_rocks,
                "talus_ungrounded_count": talus_ungrounded,
                "all_connection_meshes_grounded": all(x["grounded_status"] == "PASS" for x in conn_grounding),
                "contact_distinction_summary": {
                    "rock_neighbor_aabb_overlap_pairs": aabb_pairs,
                    "rock_neighbor_true_tri_contact_pairs": true_tri_pairs,
                    "aabb_only_false_contact_pairs_filtered": aabb_pairs - true_tri_pairs,
                    "intentional_cross_object_embedding_tri_pairs": embed_tri_total,
                    "single_mesh_illegal_intra_self_intersections": z2_core_topo["illegal_intra_mesh_self_intersections"] + sum(v["illegal_intra_mesh_self_intersections"] for v in conn_topo.values()),
                },
                "cameras_clearance": cam_clearance,
                "all_cameras_clear": all(c["status"] == "PASS" for c in cam_clearance),
            },
            "connection_meshes_grounding": conn_grounding,
            "per_rock_instance_fusion_audit": per_rock,
        },
        "region_transition_audit.json": {
            "stage": "3A.2B.1A",
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "status": "PASS" if trans_pass else "FAIL",
            "z02a_core_to_legacy_c3_true_tris": z2_to_c3_tris,
            "z02a_core_to_legacy_c5_true_tris": z2_to_c5_tris,
            "west_back_bridge_to_z02a_tris": bb_to_z2,
            "west_back_bridge_to_legacy_tris": bb_to_leg,
            "south_bridge_to_legacy_c3_tris": sb_to_c3,
            "north_bridge_to_legacy_c5_tris": nb_to_c5,
            "min_ridge_z_y180_to_260_m": min_ridge_z,
            "min_west_back_x_minus90_z_m": min_back_z,
            "ridge_continuity_profile_y176_to_268": ridge_profile,
            "west_back_slope_x_minus90_profile": west_back_x90_profile,
        },
        "road_clearance_audit.json": {
            "stage": "3A.2B.1A",
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "status": "PASS" if road_pass else "FAIL",
            "sample_count": len(road_samples),
            "violation_count": len(road_violations),
            "violations": road_violations,
            "min_west_edge_clearance_m": min_horiz_clearance_m,
            "per_station_clearance": road_samples,
        },
        "snow_physics_audit.json": {
            "stage": "3A.2B.1A",
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "summary": {
                "engine": "unmodified verify_snow_physics.verify_snow_object",
                "verify_snow_physics_sha256": protected_actual["verify_snow_physics.py"],
                "total_snow_meshes": len(all_snow_names),
                "passed_count": snow_passed,
                "failed_count": len(all_snow_names) - snow_passed,
                "overall": "PASS" if snow_passed == len(all_snow_names) else "FAIL",
            },
            "per_mesh": snow_results,
        },
        "frozen_asset_integrity_audit.json": {
            "stage": "3A.2B.1A",
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "shared_rock_source_meshes_8_unchanged": (len(shared_hash_diffs) == 0),
            "strict_frozen_objects_213_unchanged": (len(ext_missing) == 0 and len(ext_tf_drifts) == 0 and len(ext_geom_drifts) == 0),
            "b01_r1_zone_unchanged": not any(x.startswith("R1_") for x in ext_missing + ext_tf_drifts + ext_geom_drifts),
            "z01_east_zone_unchanged": not any(x.startswith("Z01_") for x in ext_missing + ext_tf_drifts + ext_geom_drifts),
            "partial_recess_cores_outside_z02a_unchanged": (len(partial_core_drifts) == 0),
            "all_existing_49_cameras_unchanged": (len(cam_drifts) == 0),
            "camera_drifts": cam_drifts,
            "protected_files_sha256": protected_actual,
            "protected_files_10_all_unchanged": protected_all_ok,
            "git_lfs_rule_active": lfs_rule_ok,
            "missing_dependency_count": len(missing_deps),
            "overall_frozen_integrity": bool(
                len(shared_hash_diffs) == 0 and len(ext_missing) == 0
                and len(ext_tf_drifts) == 0 and len(ext_geom_drifts) == 0
                and len(partial_core_drifts) == 0 and len(cam_drifts) == 0
                and protected_all_ok and len(missing_deps) == 0 and lfs_rule_ok
            ),
        },
        "performance_audit.json": {
            "stage": "3A.2B.1A",
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "blend_file": os.path.basename(B1A_BLEND),
            "blend_sha256": b1a_sha,
            "before_b02r_baseline": {
                "full_scene_instanced_verts": snap["baseline_active_verts"],
                "full_scene_instanced_triangles": snap["baseline_active_triangles"],
                "blend_size_mb": snap["baseline_blend_size_mb"],
            },
            "after_b1a_expansion": {
                "z02a_core_triangles": z2_core_topo["triangles"],
                "z02a_rock_instances": len(z2_rock_objs),
                "z02a_connection_meshes": len(conn_objs),
                "z02a_snow_meshes": len(z2_snow_objs),
                "archived_legacy_z02a_triangles": snap["z02a_superseded_archived_triangles"],
                "full_scene_instanced_verts": full_verts,
                "full_scene_instanced_triangles": full_tris,
                "delta_triangles_vs_b02r": delta_tris,
                "within_120k_preferred_delta_budget": (delta_tris <= 120000),
                "within_1_5m_total_budget": (full_tris <= 1500000),
                "blend_size_mb": round(blend_bytes / (1024 * 1024), 3),
                "audit_elapsed_sec": round(time.time() - t0, 2),
                "peak_rss_memory_mb": peak_rss_mb,
            },
        },
    }

    for fn, pl in payloads.items():
        with open(os.path.join(OUT_DIR, fn), "w", encoding="utf-8") as f:
            json.dump(pl, f, indent=2, ensure_ascii=False)

    print("===================================================================")
    print("STAGE 3A.2B.1A — 14-ITEM INDEPENDENT AUDIT SUMMARY")
    print("===================================================================")
    print(f"  Topology Clean (Core+8 Conns+5 Snow):    {all_topo_clean} (core tris={z2_core_topo['triangles']:,}, intra={z2_core_topo['illegal_intra_mesh_self_intersections']})")
    print(f"  Rocks Grounding (20):                    floating={len(floating_rocks)}, talus_ungrounded={talus_ungrounded}, conns_grounded={payloads['geology_connection_audit.json']['summary']['all_connection_meshes_grounded']}")
    print(f"  Cameras Clearance (16 Z02A):             all_clear={payloads['geology_connection_audit.json']['summary']['all_cameras_clear']}")
    print(f"  Region Transition & West Back Seam:      {payloads['region_transition_audit.json']['status']} (c3={z2_to_c3_tris}, c5={z2_to_c5_tris}, bbZ2={bb_to_z2}, bbLeg={bb_to_leg}, minRidge={min_ridge_z}m, minBack={min_back_z}m)")
    print(f"  S-Bend Road Corridor Clearance:          {payloads['road_clearance_audit.json']['status']} (violations={len(road_violations)}, minClear={min_horiz_clearance_m}m)")
    print(f"  Snow Physics (unmodified, 11 meshes):    {snow_passed}/{len(all_snow_names)} {payloads['snow_physics_audit.json']['summary']['overall']}")
    print(f"  Frozen Integrity (213 objs + 49 cams):   {payloads['frozen_asset_integrity_audit.json']['overall_frozen_integrity']} (camDrifts={len(cam_drifts)})")
    print(f"  Budget & Performance:                    full_tris={full_tris:,} (delta={delta_tris:+,} <=120k: {delta_tris<=120000}, <=1.5M: {full_tris<=1500000}), size={payloads['performance_audit.json']['after_b1a_expansion']['blend_size_mb']}MB, peakRSS={peak_rss_mb}MB")
    print("===================================================================")


if __name__ == "__main__":
    main()
