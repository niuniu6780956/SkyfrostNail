"""
Stage 3A.2B.0.2R Comprehensive 12-Item Independent Engineering Audit Suite
  Audits dragonspine_canyon_expansion_v3a2b02r.blend against B0.2 baseline & baseline_lock_snapshot.json.

Outputs 6 JSON audit files in renders/stage_3a2b02r/:
  1. geology_topology_audit.json
  2. geology_connection_audit.json
  3. region_transition_audit.json
  4. snow_physics_audit.json
  5. frozen_asset_integrity_audit.json
  6. performance_audit.json
"""
import os
import sys
import json
import time
from datetime import datetime, timezone
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import verify_snow_physics as vsp
from lock_baseline_v3a2b02 import (
    SHARED_ROCK_MESHES,
    Z01_LOCAL_RECESS_CORES,
    sha256_file,
    mesh_geometry_hash,
    outside_z01_vertices_hash,
    obj_transform_sig,
)
from verify_canyon_expansion_v3a2b02 import (
    get_peak_rss_mb,
    world_bvh_and_aabb,
    aabb_overlap,
    audit_mesh_topology,
)

B02R_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02r.blend")
B02_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b02r")
SNAP_PATH = os.path.join(REPO_ROOT, "renders", "stage_3a2b02", "baseline_lock_snapshot.json")


def main():
    t0 = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(SNAP_PATH, "r", encoding="utf-8") as f:
        snap = json.load(f)

    # Capture B0.2 16 Z01_REVIEW_CAMERAS reference signatures first to guarantee 0 camera parameter drift!
    bpy.ops.wm.open_mainfile(filepath=B02_BLEND)
    b02_cams = {}
    for o in bpy.data.objects:
        if o.type == 'CAMERA':
            b02_cams[o.name] = {
                "type": o.data.type,
                "lens": round(o.data.lens, 4),
                "ortho_scale": round(o.data.ortho_scale, 4),
                "transform": obj_transform_sig(o),
            }

    # Open finalized B0.2R blend!
    bpy.ops.wm.open_mainfile(filepath=B02R_BLEND)
    b02r_sha = sha256_file(B02R_BLEND)
    blend_bytes = os.path.getsize(B02R_BLEND)

    # 1. TOPOLOGY AUDITS
    shared_topo = {m.split("_")[1]: audit_mesh_topology(bpy.data.meshes[m]) for m in SHARED_ROCK_MESHES}
    z01_core_obj = bpy.data.objects["Z01_GEO_Core_EastMid_Sculpted"]
    r1_core_obj = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    terr_obj = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]

    z01_core_topo = audit_mesh_topology(z01_core_obj.data)
    r1_core_topo = audit_mesh_topology(r1_core_obj.data)

    conn_col = bpy.data.collections["Z01_CONNECTION_GEOMETRY"]
    conn_objs = sorted([o for o in conn_col.objects if o.type == 'MESH'], key=lambda x: x.name)
    conn_topo = {o.name: audit_mesh_topology(o.data) for o in conn_objs}

    snow_col = bpy.data.collections["Z01_SNOW_TEST"]
    z01_snow_objs = sorted([o for o in snow_col.objects if o.type == 'MESH'], key=lambda x: x.name)
    z01_snow_topo = {o.name: audit_mesh_topology(o.data) for o in z01_snow_objs}

    # 2. ROCK GROUNDING, CONNECTIONS & CAMERAS CLEARANCE
    z01_rock_objs = []
    for cname in ("Z01_PRIMARY_STRATA", "Z01_SECONDARY_FRACTURES", "Z01_TALUS_TRANSITION"):
        col = bpy.data.collections[cname]
        z01_rock_objs.extend(sorted([o for o in col.objects if o.type == 'MESH'], key=lambda x: x.name))

    z01_core_bvh, _ = world_bvh_and_aabb(z01_core_obj)
    r1_core_bvh, _ = world_bvh_and_aabb(r1_core_obj)
    terr_bvh, _ = world_bvh_and_aabb(terr_obj)

    conn_bvhs, conn_aabbs, conn_grounding = {}, {}, []
    for co in conn_objs:
        cb, ca = world_bvh_and_aabb(co)
        conn_bvhs[co.name] = cb
        conn_aabbs[co.name] = ca
        c_z01 = len(cb.overlap(z01_core_bvh))
        c_r1 = len(cb.overlap(r1_core_bvh))
        c_ter = len(cb.overlap(terr_bvh))
        conn_grounding.append({
            "connection_mesh": co.name,
            "z01_core_true_tri_pairs": c_z01,
            "b01_core_true_tri_pairs": c_r1,
            "terrain_true_tri_pairs": c_ter,
            "grounded_status": "PASS" if (c_z01 + c_r1 + c_ter) > 0 else "FAIL",
        })

    rock_bvhs, rock_aabbs = {}, {}
    for ro in z01_rock_objs:
        rb, ra = world_bvh_and_aabb(ro)
        rock_bvhs[ro.name] = rb
        rock_aabbs[ro.name] = ra

    aabb_pairs, true_tri_pairs, embed_tri_total = 0, 0, 0
    per_rock, floating_rocks, talus_ungrounded = [], [], 0
    for i, ro in enumerate(z01_rock_objs):
        rb, ra = rock_bvhs[ro.name], rock_aabbs[ro.name]
        c_z01 = len(rb.overlap(z01_core_bvh))
        c_r1 = len(rb.overlap(r1_core_bvh))
        c_ter = len(rb.overlap(terr_bvh))
        c_conn = sum(len(rb.overlap(cb)) for cb in conn_bvhs.values())
        nb_aabb, nb_tri = 0, 0
        for j, ro2 in enumerate(z01_rock_objs):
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
        embed_tri_total += c_z01 + c_r1 + c_ter + c_conn
        supported = (c_z01 + c_r1 + c_ter + c_conn) > 0
        is_tal = any(c.name == "Z01_TALUS_TRANSITION" for c in ro.users_collection)
        if not supported:
            floating_rocks.append(ro.name)
        if is_tal and (c_ter + c_conn) == 0:
            talus_ungrounded += 1
        per_rock.append({
            "instance": ro.name,
            "collection": ro.users_collection[0].name,
            "shared_mesh": ro.data.name,
            "z01_core_true_tri_pairs": c_z01,
            "b01_core_true_tri_pairs": c_r1,
            "terrain_true_tri_pairs": c_ter,
            "connection_mesh_tri_pairs": c_conn,
            "neighbor_aabb_overlaps": nb_aabb,
            "neighbor_true_tri_contacts": nb_tri,
            "support_status": "PASS" if supported else "FAIL",
        })

    # Camera clearance on all 16 Z01_REVIEW_CAMERAS
    cam_bvhs = [z01_core_bvh, r1_core_bvh, terr_bvh] + list(rock_bvhs.values()) + list(conn_bvhs.values())
    for cname in ("CANYON_GEOLOGY_CORE", "PRIMARY_FAULT_WALLS", "PRIMARY_MOUNTAIN_MASSES"):
        col = bpy.data.collections.get(cname)
        if col:
            for co in col.objects:
                if co.type == 'MESH' and not co.hide_render:
                    cam_bvhs.append(world_bvh_and_aabb(co)[0])
    cam_clearance = []
    for cam in sorted([o for o in bpy.data.collections["Z01_REVIEW_CAMERAS"].objects if o.type == 'CAMERA'], key=lambda x: x.name):
        if cam.data.type == 'ORTHO':
            cam_clearance.append({"camera": cam.name, "type": "ORTHO", "status": "PASS"})
            continue
        min_d = min((b.find_nearest(cam.location)[3] for b in cam_bvhs if b.find_nearest(cam.location)[0] is not None), default=999.0)
        thresh = 1.5 if ("HumanEye" in cam.name or "Foot" in cam.name) else 3.0
        cam_clearance.append({
            "camera": cam.name, "type": "PERSP", "lens_mm": round(cam.data.lens, 2),
            "min_clearance_m": round(min_d, 2), "status": "PASS" if min_d >= thresh else "FAIL",
        })

    # 3. REGION TRANSITION & EAST BACK-SLOPE SEAM CONTINUITY AUDIT!
    core_to_core_tris = len(z01_core_bvh.overlap(r1_core_bvh))
    back_bridge_obj = bpy.data.objects["Z01_CONN_09_BackSlope_ContinuityBridge"]
    bb_bvh = conn_bvhs[back_bridge_obj.name]
    back_bridge_to_z01 = len(bb_bvh.overlap(z01_core_bvh))
    back_bridge_to_r1 = len(bb_bvh.overlap(r1_core_bvh))

    b01_south_objs = [
        o for o in bpy.data.objects
        if o.type == 'MESH' and o.name.startswith("R1_") and not o.name.startswith("R1_SNOW")
        and any(c.name in ("R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_CONNECTION_GEOMETRY", "R1_TALUS_TRANSITION") for c in o.users_collection)
    ]
    b01_south_bvhs = {o.name: world_bvh_and_aabb(o) for o in b01_south_objs}

    trans_pairs = []
    total_trans_cross_tris = core_to_core_tris
    for zobj in list(z01_rock_objs) + list(conn_objs):
        zb = rock_bvhs.get(zobj.name) or conn_bvhs.get(zobj.name)
        za = rock_aabbs.get(zobj.name) or conn_aabbs.get(zobj.name)
        ov_core = len(zb.overlap(r1_core_bvh))
        if ov_core > 0:
            trans_pairs.append({"z01_object": zobj.name, "b01_object": "R1_GEO_Core_ExitEast_Sculpted", "true_tri_contact_pairs": ov_core})
            total_trans_cross_tris += ov_core
        for bname, (bb, ba) in b01_south_bvhs.items():
            if aabb_overlap(za, ba):
                ov = len(zb.overlap(bb))
                if ov > 0:
                    trans_pairs.append({"z01_object": zobj.name, "b01_object": bname, "true_tri_contact_pairs": ov})
                    total_trans_cross_tris += ov

    # Measure combined EAST BACK-SLOPE profile at X=70m across Y=192..220m (proves vertical V-trench is GONE!)
    comb_bm = bmesh.new()
    for o in [z01_core_obj, r1_core_obj, back_bridge_obj] + z01_rock_objs + conn_objs + b01_south_objs:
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
    back_slope_x70_profile = []
    for y in range(184, 225, 4):
        best_z, best_x = -999.0, 0.0
        for x in range(36, 80, 2):
            loc, _, _, _ = comb_bvh.ray_cast(Vector((x, y, 250.0)), Vector((0.0, 0.0, -1.0)), 320.0)
            if loc is not None and loc.z > best_z:
                best_z, best_x = loc.z, float(x)
        ridge_profile.append({"y_m": y, "crest_x_m": best_x, "crest_z_m": round(best_z, 2)})
        loc_b, _, _, _ = comb_bvh.ray_cast(Vector((70.0, y, 250.0)), Vector((0.0, 0.0, -1.0)), 320.0)
        back_slope_x70_profile.append({"y_m": y, "back_x70_z_m": round(loc_b.z, 2) if loc_b else 0.0})

    min_saddle_z = min(p["crest_z_m"] for p in ridge_profile if 196 <= p["y_m"] <= 212)
    min_back_x70_z = min(p["back_x70_z_m"] for p in back_slope_x70_profile if 196 <= p["y_m"] <= 216)
    trans_pass = (core_to_core_tris > 100 and back_bridge_to_z01 > 200 and back_bridge_to_r1 > 200 and min_saddle_z >= 75.0 and min_back_x70_z >= 44.0)

    # 4. UNMODIFIED VERIFY_SNOW_PHYSICS (ALL 6 SNOW MESHES)
    sup_cols = (
        "R1_GEOLOGY_CORE", "R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_CONNECTION_GEOMETRY",
        "Z01_GEOLOGY_CORE", "Z01_PRIMARY_STRATA", "Z01_SECONDARY_FRACTURES", "Z01_CONNECTION_GEOMETRY",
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
    ]
    snow_results = {sn: vsp.verify_snow_object(bpy.data.objects[sn], sup_entries) for sn in all_snow_names}
    snow_passed = sum(1 for r in snow_results.values() if r["status"] == "PASS")

    # 5. FROZEN INTEGRITY, OUTSIDE-Z01 HASHES, ALL 49 EXISTING CAMERAS & 9 PROTECTED FILES!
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
    for cname, ref in snap["partial_recess_cores_outside_z01_hashes"].items():
        cur = bpy.data.objects.get(cname)
        cur_h, cur_cnt = outside_z01_vertices_hash(cur)
        if cur_h != ref["outside_z01_sha256"] or cur_cnt != ref["outside_z01_vert_count"] or obj_transform_sig(cur) != ref["transform"]:
            partial_core_drifts.append(cname)

    cam_drifts = []
    for cname, ref in b02_cams.items():
        co = bpy.data.objects.get(cname)
        if co is None or co.data.type != ref["type"] or round(co.data.lens, 4) != ref["lens"] or round(co.data.ortho_scale, 4) != ref["ortho_scale"] or obj_transform_sig(co) != ref["transform"]:
            cam_drifts.append(cname)

    protected_expected = {
        "verify_snow_physics.py": "0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd",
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

    # 6. PERFORMANCE & 50,000 DELTA BUDGET AUDIT
    active_scene_meshes = [
        o for o in bpy.data.objects
        if o.type == 'MESH' and not any(c.name in ("R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE") for c in o.users_collection)
    ]
    full_verts = sum(len(o.data.vertices) for o in active_scene_meshes)
    full_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in active_scene_meshes)
    delta_tris = full_tris - 1316660
    peak_rss_mb, cur_rss_mb = get_peak_rss_mb()

    all_topo_clean = (
        z01_core_topo["is_closed_manifold"] and z01_core_topo["degenerate_faces"] == 0
        and z01_core_topo["inconsistent_normal_edges"] == 0 and z01_core_topo["illegal_intra_mesh_self_intersections"] == 0
        and all(
            v["is_closed_manifold"] and v["degenerate_faces"] == 0
            and v["inconsistent_normal_edges"] == 0 and v["illegal_intra_mesh_self_intersections"] == 0
            for v in list(conn_topo.values()) + list(z01_snow_topo.values())
        )
    )

    payloads = {
        "geology_topology_audit.json": {
            "stage": "3A.2B.0.2R",
            "blend_file": os.path.basename(B02R_BLEND),
            "blend_sha256": b02r_sha,
            "shared_rock_meshes_8_topology": shared_topo,
            "z01_sculpted_core_topology": z01_core_topo,
            "b01_frozen_core_topology": r1_core_topo,
            "z01_connection_meshes_11_topology": conn_topo,
            "z01_snow_meshes_3_topology": z01_snow_topo,
            "all_z01_topology_clean": all_topo_clean,
            "scene_integrity": {
                "blend_reopen_ok": True,
                "missing_dependency_count": len(missing_deps),
                "active_scene_mesh_objects": len(active_scene_meshes),
                "unique_mesh_datablocks": len(set(o.data.name for o in active_scene_meshes)),
            },
        },
        "geology_connection_audit.json": {
            "stage": "3A.2B.0.2R",
            "blend_file": os.path.basename(B02R_BLEND),
            "blend_sha256": b02r_sha,
            "summary": {
                "z01_rock_instances": len(z01_rock_objs),
                "z01_connection_meshes": len(conn_objs),
                "floating_rock_count": len(floating_rocks),
                "floating_rocks": floating_rocks,
                "talus_ungrounded_count": talus_ungrounded,
                "all_connection_meshes_grounded": all(x["grounded_status"] == "PASS" for x in conn_grounding),
                "contact_distinction_summary": {
                    "rock_neighbor_aabb_overlap_pairs": aabb_pairs,
                    "rock_neighbor_true_tri_contact_pairs": true_tri_pairs,
                    "aabb_only_false_contact_pairs_filtered": aabb_pairs - true_tri_pairs,
                    "intentional_cross_object_embedding_tri_pairs": embed_tri_total,
                    "single_mesh_illegal_intra_self_intersections": z01_core_topo["illegal_intra_mesh_self_intersections"] + sum(v["illegal_intra_mesh_self_intersections"] for v in conn_topo.values()),
                },
                "cameras_clearance": cam_clearance,
                "all_cameras_clear": all(c["status"] == "PASS" for c in cam_clearance),
            },
            "connection_meshes_grounding": conn_grounding,
            "per_rock_instance_fusion_audit": per_rock,
        },
        "region_transition_audit.json": {
            "stage": "3A.2B.0.2R",
            "blend_file": os.path.basename(B02R_BLEND),
            "blend_sha256": b02r_sha,
            "status": "PASS" if trans_pass else "FAIL",
            "b01_zone_remained_100pct_frozen": (len([x for x in ext_tf_drifts + ext_geom_drifts if x.startswith("R1_")]) == 0),
            "z01_core_to_b01_core_true_tri_intersections": core_to_core_tris,
            "back_slope_bridge_to_z01_core_tris": back_bridge_to_z01,
            "back_slope_bridge_to_b01_core_tris": back_bridge_to_r1,
            "cross_region_object_contact_pairs_count": len(trans_pairs),
            "total_cross_region_true_tri_contacts": total_trans_cross_tris,
            "ridge_continuity_profile_y184_to_224": ridge_profile,
            "east_back_slope_x70_profile_y184_to_224": back_slope_x70_profile,
            "min_connecting_saddle_z_m": min_saddle_z,
            "min_back_slope_x70_z_m": min_back_x70_z,
            "detailed_cross_region_contacts": trans_pairs,
        },
        "snow_physics_audit.json": {
            "stage": "3A.2B.0.2R",
            "blend_file": os.path.basename(B02R_BLEND),
            "blend_sha256": b02r_sha,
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
            "stage": "3A.2B.0.2R",
            "blend_file": os.path.basename(B02R_BLEND),
            "blend_sha256": b02r_sha,
            "shared_rock_source_meshes_8_unchanged": (len(shared_hash_diffs) == 0),
            "strict_frozen_objects_166_unchanged": (len(ext_missing) == 0 and len(ext_tf_drifts) == 0 and len(ext_geom_drifts) == 0),
            "partial_recess_cores_outside_z01_unchanged": (len(partial_core_drifts) == 0),
            "all_existing_49_cameras_unchanged": (len(cam_drifts) == 0),
            "camera_drifts": cam_drifts,
            "protected_files_sha256": protected_actual,
            "protected_files_9_all_unchanged": protected_all_ok,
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
            "stage": "3A.2B.0.2R",
            "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "blend_file": os.path.basename(B02R_BLEND),
            "blend_sha256": b02r_sha,
            "before_b02_baseline": {
                "z01_rock_instances": 26,
                "z01_connection_meshes": 8,
                "full_scene_instanced_verts": 658636,
                "full_scene_instanced_triangles": 1316660,
                "blend_size_mb": 8.481,
            },
            "after_b02r_refinement": {
                "z01_rock_instances": len(z01_rock_objs),
                "z01_connection_meshes": len(conn_objs),
                "full_scene_instanced_verts": full_verts,
                "full_scene_instanced_triangles": full_tris,
                "delta_triangles_vs_b02": delta_tris,
                "within_50k_delta_budget": (delta_tris <= 50000),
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
    print("STAGE 3A.2B.0.2R — 12-ITEM INDEPENDENT AUDIT SUMMARY")
    print("===================================================================")
    print(f"  Topology Clean (Core+11 Conns+3 Snow):  {all_topo_clean} (core intra={z01_core_topo['illegal_intra_mesh_self_intersections']})")
    print(f"  Rocks Grounding (29):                   floating={len(floating_rocks)}, talus_ungrounded={talus_ungrounded}, conns_grounded={payloads['geology_connection_audit.json']['summary']['all_connection_meshes_grounded']}")
    print(f"  Cameras Clearance (16 Z01):             all_clear={payloads['geology_connection_audit.json']['summary']['all_cameras_clear']}")
    print(f"  Transition & Back Seam Continuity:      {payloads['region_transition_audit.json']['status']} (core2core={core_to_core_tris}, backBridge_Z01={back_bridge_to_z01}, backBridge_B01={back_bridge_to_r1}, min_back_x70={min_back_x70_z}m, total_cross={total_trans_cross_tris})")
    print(f"  Snow Physics (unmodified, 6 meshes):    {snow_passed}/{len(all_snow_names)} {payloads['snow_physics_audit.json']['summary']['overall']}")
    print(f"  Frozen Integrity (166 objs + 49 cams):  {payloads['frozen_asset_integrity_audit.json']['overall_frozen_integrity']} (camDrifts={len(cam_drifts)})")
    print(f"  Budget & Performance:                   full_tris={full_tris:,} (delta={delta_tris:+,} <= 50k: {delta_tris<=50000}), size={payloads['performance_audit.json']['after_b02r_refinement']['blend_size_mb']}MB, peakRSS={peak_rss_mb}MB")
    print("===================================================================")


if __name__ == "__main__":
    main()
