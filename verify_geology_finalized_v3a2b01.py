"""
Stage 3A.2B.0 (Subphase B0.1) Comprehensive Independent Engineering Audit:
  - Reuses exact zero-tolerance topology, BVH contact, unmodified verify_snow_physics,
    frozen asset, shared source rock hash, outside-region hash, formal camera hash,
    external dependency, and R.2 vs B0.1 performance/memory comparison!
  - Outputs in renders/stage_3a2b01/:
      * geology_topology_audit.json
      * geology_connection_audit.json
      * snow_physics_audit.json
      * frozen_asset_integrity_audit.json
"""
import os
import sys
import json
import time
import hashlib
import argparse
import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import verify_snow_physics as vsp
from verify_geology_refinement_v3a2ar2 import (
    SHARED_ROCK_MESHES,
    sha256_file,
    mesh_geometry_hash,
    obj_transform_sig,
    cam_param_sig,
    audit_mesh_topology,
    build_world_bvh_and_aabb,
    aabb_overlaps,
)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_finalized_v3a2b01.blend"))
    p.add_argument("--r2_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_refinement_v3a2ar2.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2b01"))
    return p.parse_args(argv)


def snapshot_r2_baseline(r2_blend):
    bpy.ops.wm.open_mainfile(filepath=r2_blend)
    snap = {
        "r2_file_bytes": os.path.getsize(r2_blend),
        "r2_file_sha256": sha256_file(r2_blend),
        "shared_rock_hashes": {},
        "formal_cameras": {},
        "external_objects": {},
        "landmark": None,
        "r2_stats": {},
    }
    for k, mname in SHARED_ROCK_MESHES.items():
        me = bpy.data.meshes.get(mname)
        if me:
            snap["shared_rock_hashes"][k] = mesh_geometry_hash(me)

    for o in bpy.data.objects:
        if o.type == 'CAMERA' and (o.name.startswith("CAM_") or o.name.startswith("R1_CAM_") or o.name.startswith("R2_CAM_")):
            snap["formal_cameras"][o.name] = cam_param_sig(o)

    land = bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder")
    if land:
        snap["landmark"] = {"transform": obj_transform_sig(land), "mesh_hash": mesh_geometry_hash(land.data)}

    r1_col = bpy.data.collections.get("R1_TEST_REGION")
    r1_names = set()
    if r1_col:
        def _collect(c):
            for ob in c.objects:
                r1_names.add(ob.name)
            for ch in c.children:
                _collect(ch)
        _collect(r1_col)

    for o in bpy.data.objects:
        if o.name in r1_names or o.name.startswith(("R1_", "R2_", "BASE_")):
            continue
        rec = {"type": o.type, "transform": obj_transform_sig(o)}
        if o.type == 'MESH' and o.data:
            rec["mesh_name"] = o.data.name
            rec["mesh_hash"] = mesh_geometry_hash(o.data)
        snap["external_objects"][o.name] = rec

    active_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith("BASE_")]
    r1_meshes = [o for o in active_meshes if o.name.startswith("R1_")]
    r1_core = bpy.data.objects.get("R1_GEO_Core_ExitEast_Sculpted")
    r1_rocks = [o for c in ("R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_TALUS_TRANSITION")
                if bpy.data.collections.get(c) for o in bpy.data.collections[c].objects if o.type == 'MESH']
    r1_conns = [o for o in bpy.data.collections["R1_CONNECTION_GEOMETRY"].objects if o.type == 'MESH']
    snap["r2_stats"] = {
        "rock_source_assets": len(SHARED_ROCK_MESHES),
        "r1_rock_instances": len(r1_rocks),
        "geology_cores_total": 10,
        "r1_connection_meshes": len(r1_conns),
        "core_verts": len(r1_core.data.vertices) if r1_core else 0,
        "core_triangles": sum(max(1, len(p.vertices) - 2) for p in r1_core.data.polygons) if r1_core else 0,
        "test_region_verts": sum(len(o.data.vertices) for o in r1_meshes),
        "test_region_triangles": sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in r1_meshes),
        "full_scene_instanced_verts": sum(len(o.data.vertices) for o in active_meshes),
        "full_scene_instanced_triangles": sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in active_meshes),
        "blend_size_mb": round(snap["r2_file_bytes"] / (1024 * 1024), 3),
    }
    return snap


def main():
    t0 = time.time()
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)

    r2_snap = snapshot_r2_baseline(args.r2_blend)

    blend_sha = sha256_file(args.blend)
    blend_bytes = os.path.getsize(args.blend)
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # Topology audit
    shared_audits = {k: audit_mesh_topology(bpy.data.meshes[m]) for k, m in SHARED_ROCK_MESHES.items()}
    core_obj = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    core_audit = audit_mesh_topology(core_obj.data)
    conn_col = bpy.data.collections["R1_CONNECTION_GEOMETRY"]
    conn_objs = sorted([o for o in conn_col.objects if o.type == 'MESH'], key=lambda x: x.name)
    conn_audits = {o.name: audit_mesh_topology(o.data) for o in conn_objs}

    # Connection & Rock Support audit
    terrain_obj = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]
    core_bvh, _ = build_world_bvh_and_aabb(core_obj, depsgraph)
    terr_bvh, _ = build_world_bvh_and_aabb(terrain_obj, depsgraph)
    conn_bvhs = {o.name: build_world_bvh_and_aabb(o, depsgraph)[0] for o in conn_objs}

    conn_grounding = []
    for o in conn_objs:
        cb = conn_bvhs[o.name]
        c_cnt = len(cb.overlap(core_bvh))
        t_cnt = len(cb.overlap(terr_bvh))
        conn_grounding.append({
            "connection_mesh": o.name,
            "core_true_tri_pairs": c_cnt,
            "terrain_true_tri_pairs": t_cnt,
            "grounded_status": "PASS" if (c_cnt > 0 or t_cnt > 0) else "FAIL",
        })

    r1_rocks = []
    for cname in ("R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_TALUS_TRANSITION"):
        c = bpy.data.collections.get(cname)
        if c:
            for o in sorted(c.objects, key=lambda x: x.name):
                if o.type == 'MESH':
                    r1_rocks.append((cname, o))

    rock_bvhs, rock_aabbs = {}, {}
    for _, o in r1_rocks:
        rock_bvhs[o.name], rock_aabbs[o.name] = build_world_bvh_and_aabb(o, depsgraph)

    aabb_pairs = tri_pairs = 0
    nb_aabb = {o.name: 0 for _, o in r1_rocks}
    nb_tri = {o.name: 0 for _, o in r1_rocks}
    for i in range(len(r1_rocks)):
        ni = r1_rocks[i][1].name
        for j in range(i + 1, len(r1_rocks)):
            nj = r1_rocks[j][1].name
            if aabb_overlaps(rock_aabbs[ni], rock_aabbs[nj]):
                aabb_pairs += 1
                nb_aabb[ni] += 1; nb_aabb[nj] += 1
                if len(rock_bvhs[ni].overlap(rock_bvhs[nj])) > 0:
                    tri_pairs += 1
                    nb_tri[ni] += 1; nb_tri[nj] += 1

    floating, talus_ungrounded, inst_records = [], [], []
    total_embed_tris = 0
    for cname, o in r1_rocks:
        rb = rock_bvhs[o.name]
        c_cnt = len(rb.overlap(core_bvh))
        t_cnt = len(rb.overlap(terr_bvh))
        cn_cnt = sum(len(rb.overlap(cb)) for cb in conn_bvhs.values())
        total_embed_tris += (c_cnt + t_cnt + cn_cnt)
        supported = (c_cnt + t_cnt + cn_cnt) > 0
        if not supported:
            floating.append(o.name)
        if cname == "R1_TALUS_TRANSITION" and not supported:
            talus_ungrounded.append(o.name)
        inst_records.append({
            "instance": o.name, "collection": cname, "shared_mesh": o.data.name,
            "scale_xyz": [round(v, 3) for v in o.scale],
            "core_true_tri_contact_pairs": c_cnt, "terrain_true_tri_contact_pairs": t_cnt,
            "connection_mesh_tri_contact_pairs": cn_cnt,
            "neighbor_aabb_overlaps": nb_aabb[o.name], "neighbor_true_tri_contacts": nb_tri[o.name],
            "support_status": "PASS" if supported else "FAIL",
        })

    # Unmodified verify_snow_physics check
    sup_entries = []
    for cname in ("R1_GEOLOGY_CORE", "R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_CONNECTION_GEOMETRY",
                  "SECONDARY_ROCK_LAYERS", "PRIMARY_FAULT_WALLS", "CANYON_GEOLOGY_CORE"):
        col = bpy.data.collections.get(cname)
        if col:
            for o in sorted(col.objects, key=lambda x: x.name):
                if o.type == 'MESH':
                    bvh_s, aabb_s = vsp.build_world_bvh(o)
                    sup_entries.append((o.name, bvh_s, aabb_s, False))

    snow_results = {}
    for sname in ("R1_SNOW_ExitTerrace", "SNOW_3A2AR_FG_Terrace", "SNOW_3A2AR_Mid_Ledge"):
        so = bpy.data.objects.get(sname)
        if so:
            snow_results[sname] = vsp.verify_snow_object(so, sup_entries)
    snow_passed = sum(1 for r in snow_results.values() if r["status"] == "PASS")

    # Frozen integrity & outside-region hash comparison vs R2 baseline
    shared_hash_diffs = {}
    for k, mname in SHARED_ROCK_MESHES.items():
        cur_h = mesh_geometry_hash(bpy.data.meshes[mname])
        if cur_h != r2_snap["shared_rock_hashes"].get(k):
            shared_hash_diffs[k] = {"r2": r2_snap["shared_rock_hashes"].get(k), "b01": cur_h}

    land = bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder")
    landmark_ok = (
        land is not None
        and obj_transform_sig(land) == r2_snap["landmark"]["transform"]
        and mesh_geometry_hash(land.data) == r2_snap["landmark"]["mesh_hash"]
    )

    ext_missing, ext_tf_drifts, ext_geom_drifts = [], [], []
    for oname, ref in r2_snap["external_objects"].items():
        cur = bpy.data.objects.get(oname)
        if cur is None:
            ext_missing.append(oname); continue
        if obj_transform_sig(cur) != ref["transform"]:
            ext_tf_drifts.append(oname)
        if ref["type"] == 'MESH' and cur.type == 'MESH' and cur.data:
            if mesh_geometry_hash(cur.data) != ref["mesh_hash"]:
                ext_geom_drifts.append(oname)

    cam_drifts = [
        cname for cname, ref_sig in r2_snap["formal_cameras"].items()
        if bpy.data.objects.get(cname) is None or cam_param_sig(bpy.data.objects[cname]) != ref_sig
    ]

    check_bvhs = [core_bvh] + list(rock_bvhs.values()) + list(conn_bvhs.values())
    cam_clearance = []
    for col_name in ("R1_REVIEW_CAMERAS", "R2_INSPECTION_CAMERAS"):
        cc = bpy.data.collections.get(col_name)
        if not cc:
            continue
        for co in sorted([o for o in cc.objects if o.type == 'CAMERA'], key=lambda x: x.name):
            if co.data.type == 'ORTHO':
                cam_clearance.append({"camera": co.name, "collection": col_name, "type": "ORTHO", "status": "PASS"})
                continue
            min_d = min((b.find_nearest(co.location)[3] for b in check_bvhs if b.find_nearest(co.location)[0] is not None), default=999.0)
            thresh = 1.6 if ("HumanEye" in co.name or "Foot" in co.name) else 3.5
            cam_clearance.append({
                "camera": co.name, "collection": col_name, "type": "PERSP",
                "lens_mm": round(co.data.lens, 2), "min_clearance_m": round(min_d, 2),
                "status": "PASS" if min_d >= thresh else "FAIL",
            })

    missing_imgs = [
        img.name for img in bpy.data.images
        if img.source == 'FILE' and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath))
    ]

    active_meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.name.startswith("BASE_")]
    r1_meshes = [o for o in active_meshes if o.name.startswith("R1_")]
    b01_stats = {
        "rock_source_assets": len(SHARED_ROCK_MESHES),
        "r1_rock_instances": len(r1_rocks),
        "geology_cores_total": 10,
        "r1_connection_meshes": len(conn_objs),
        "core_verts": core_audit["verts"],
        "core_triangles": core_audit["triangles"],
        "test_region_verts": sum(len(o.data.vertices) for o in r1_meshes),
        "test_region_triangles": sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in r1_meshes),
        "full_scene_instanced_verts": sum(len(o.data.vertices) for o in active_meshes),
        "full_scene_instanced_triangles": sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in active_meshes),
        "blend_size_mb": round(blend_bytes / (1024 * 1024), 3),
        "audit_elapsed_sec": round(time.time() - t0, 2),
    }

    protected_hashes = {
        "verify_snow_physics.py": sha256_file(os.path.join(REPO_ROOT, "verify_snow_physics.py")),
        "dragonspine_geology_refinement_v3a2ar2.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_geology_refinement_v3a2ar2.blend")),
        "dragonspine_geology_fusion_v3a2ar1.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_geology_fusion_v3a2ar1.blend")),
        "dragonspine_canyon_blockout_v3a2ar.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2ar.blend")),
        "dragonspine_canyon_blockout_v3a2a.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2a.blend")),
        "dragonspine_rock_library_v3a1r1.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r1.blend")),
        "dragonspine_final_v2f.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_final_v2f.blend")),
    }
    protected_checks = {
        "verify_snow_physics_unchanged": (protected_hashes["verify_snow_physics.py"] == "0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd"),
        "v3a2ar2_baseline_unchanged": (protected_hashes["dragonspine_geology_refinement_v3a2ar2.blend"] == "f2dcc078dfada32f71055b24459e2819992c27d52858f1e4bb3b2ac5ad073698"),
        "v3a2ar1_baseline_unchanged": (protected_hashes["dragonspine_geology_fusion_v3a2ar1.blend"] == "746ba8b1f8c0438925c935fb49e644a829a302d984ca2dc48b5fdc706ff15471"),
        "v3a2ar_baseline_unchanged": (protected_hashes["dragonspine_canyon_blockout_v3a2ar.blend"] == "f3017ce24beb4afc08f944a27b0181e51cb06a15de8a2052b825650cfc1aafbc"),
        "v3a2a_baseline_unchanged": (protected_hashes["dragonspine_canyon_blockout_v3a2a.blend"] == "95567855c3ca90bf94336a2af883c24c48273e11d3b92d43433a2c12c78bd58e"),
        "rock_library_unchanged": (protected_hashes["dragonspine_rock_library_v3a1r1.blend"] == "ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490"),
        "v2f_archive_unchanged": (protected_hashes["dragonspine_final_v2f.blend"] == "004aabebb9f8d85393d281e28a9f906c3919aac8c1a9231d5ea4dbeb97c6373b"),
    }

    topo_payload = {
        "stage": "3A.2B.0-B0.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "shared_rock_meshes_8_topology": shared_audits,
        "b01_sculpted_core_topology": core_audit,
        "b01_connection_meshes_7_topology": conn_audits,
        "before_after_geometry_comparison": {
            "stage_3a2ar2_before": r2_snap["r2_stats"],
            "stage_3a2b01_after": b01_stats,
            "delta": {
                "rock_instances": b01_stats["r1_rock_instances"] - r2_snap["r2_stats"]["r1_rock_instances"],
                "connection_meshes": b01_stats["r1_connection_meshes"] - r2_snap["r2_stats"]["r1_connection_meshes"],
                "core_triangles": b01_stats["core_triangles"] - r2_snap["r2_stats"]["core_triangles"],
                "test_region_triangles": b01_stats["test_region_triangles"] - r2_snap["r2_stats"]["test_region_triangles"],
                "full_scene_instanced_triangles": b01_stats["full_scene_instanced_triangles"] - r2_snap["r2_stats"]["full_scene_instanced_triangles"],
                "blend_size_mb": round(b01_stats["blend_size_mb"] - r2_snap["r2_stats"]["blend_size_mb"], 3),
            },
        },
        "scene_integrity": {
            "blend_reopen_ok": True,
            "missing_external_dependencies": missing_imgs,
            "missing_dependency_count": len(missing_imgs),
            "active_scene_mesh_objects": len(active_meshes),
            "unique_mesh_datablocks": len({o.data.name for o in active_meshes}),
        },
    }
    with open(os.path.join(args.out_dir, "geology_topology_audit.json"), "w", encoding="utf-8") as f:
        json.dump(topo_payload, f, indent=2, ensure_ascii=False)

    conn_payload = {
        "stage": "3A.2B.0-B0.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "new_old_region_connection_audit": {
            "status": "NOT_RUN",
            "reason": "B0.2 adjacent canyon expansion has not started; awaiting explicit manual acceptance of B0.1 per Stage 3A.2B.0 Section Four & Nine.",
        },
        "summary": {
            "r1_rock_instances": len(r1_rocks),
            "r1_connection_meshes": len(conn_objs),
            "floating_rock_count": len(floating),
            "floating_rocks": floating,
            "talus_ungrounded_count": len(talus_ungrounded),
            "all_connection_meshes_grounded": all(c["grounded_status"] == "PASS" for c in conn_grounding),
            "contact_distinction_summary": {
                "rock_neighbor_aabb_overlap_pairs": aabb_pairs,
                "rock_neighbor_true_tri_contact_pairs": tri_pairs,
                "aabb_only_false_contact_pairs_filtered": aabb_pairs - tri_pairs,
                "intentional_cross_object_embedding_tri_pairs": total_embed_tris,
                "single_mesh_illegal_intra_self_intersections": (
                    sum(a["illegal_intra_mesh_self_intersections"] for a in shared_audits.values())
                    + core_audit["illegal_intra_mesh_self_intersections"]
                    + sum(a["illegal_intra_mesh_self_intersections"] for a in conn_audits.values())
                ),
            },
            "cameras_clearance": cam_clearance,
        },
        "connection_meshes_grounding": conn_grounding,
        "per_rock_instance_fusion_audit": inst_records,
    }
    with open(os.path.join(args.out_dir, "geology_connection_audit.json"), "w", encoding="utf-8") as f:
        json.dump(conn_payload, f, indent=2, ensure_ascii=False)

    snow_payload = {
        "stage": "3A.2B.0-B0.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "summary": {
            "engine": "unmodified verify_snow_physics.verify_snow_object",
            "verify_snow_physics_sha256": protected_hashes["verify_snow_physics.py"],
            "total_snow_meshes": len(snow_results),
            "passed_count": snow_passed,
            "failed_count": len(snow_results) - snow_passed,
            "overall": "PASS" if snow_passed == len(snow_results) and len(snow_results) > 0 else "FAIL",
        },
        "per_mesh": snow_results,
    }
    with open(os.path.join(args.out_dir, "snow_physics_audit.json"), "w", encoding="utf-8") as f:
        json.dump(snow_payload, f, indent=2, ensure_ascii=False)

    frozen_payload = {
        "stage": "3A.2B.0-B0.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "baseline_r2_blend": os.path.basename(args.r2_blend),
        "baseline_r2_sha256": r2_snap["r2_file_sha256"],
        "frozen_landmark_integrity": {"object": "BLOCKOUT_Landmark_Vista_Placeholder", "transform_and_geometry_100pct_unchanged": landmark_ok},
        "shared_rock_source_meshes_8_hash_check": {
            "all_8_source_meshes_100pct_unchanged": (len(shared_hash_diffs) == 0),
            "diffs": shared_hash_diffs,
        },
        "outside_test_region_objects_and_geometry_hash_check": {
            "external_objects_verified_count": len(r2_snap["external_objects"]),
            "missing_external_objects": ext_missing,
            "external_transform_drifts": ext_tf_drifts,
            "external_geometry_hash_drifts": ext_geom_drifts,
            "outside_region_100pct_unchanged": (len(ext_missing) == 0 and len(ext_tf_drifts) == 0 and len(ext_geom_drifts) == 0),
        },
        "existing_formal_cameras_integrity": {
            "formal_cameras_checked_count": len(r2_snap["formal_cameras"]),
            "camera_parameter_drifts": cam_drifts,
            "all_existing_formal_cameras_100pct_unchanged": (len(cam_drifts) == 0),
        },
        "protected_files_sha256": protected_hashes,
        "protected_files_all_unchanged": all(protected_checks.values()),
        "protected_checks": protected_checks,
        "overall_frozen_integrity": (
            landmark_ok and len(shared_hash_diffs) == 0 and len(ext_missing) == 0
            and len(ext_tf_drifts) == 0 and len(ext_geom_drifts) == 0
            and len(cam_drifts) == 0 and all(protected_checks.values())
        ),
    }
    with open(os.path.join(args.out_dir, "frozen_asset_integrity_audit.json"), "w", encoding="utf-8") as f:
        json.dump(frozen_payload, f, indent=2, ensure_ascii=False)

    print("=== STAGE 3A.2B.0 (B0.1) INDEPENDENT AUDIT SUMMARY ===")
    print(f"Blend SHA256: {blend_sha} ({b01_stats['blend_size_mb']} MB vs R2 {r2_snap['r2_stats']['blend_size_mb']} MB)")
    print(f"Shared 8 Rock Meshes: all_closed={all(a['is_closed_manifold'] for a in shared_audits.values())} illegalIntra={sum(a['illegal_intra_mesh_self_intersections'] for a in shared_audits.values())} hashUnchanged={len(shared_hash_diffs)==0}")
    print(f"B0.1 Sculpted Core: faces={core_audit['faces']} closed={core_audit['is_closed_manifold']} open={core_audit['open_boundary_edges']} nm={core_audit['non_manifold_edges']} deg={core_audit['degenerate_faces']} incN={core_audit['inconsistent_normal_edges']} illegalIntra={core_audit['illegal_intra_mesh_self_intersections']}")
    for cn, ca in conn_audits.items():
        print(f"  CONN {cn}: faces={ca['faces']} closed={ca['is_closed_manifold']} open={ca['open_boundary_edges']} nm={ca['non_manifold_edges']} deg={ca['degenerate_faces']} incN={ca['inconsistent_normal_edges']} illegalIntra={ca['illegal_intra_mesh_self_intersections']}")
    print(f"Contacts: rocks={len(r1_rocks)} conns={len(conn_objs)} floating={len(floating)} talusUngrounded={len(talus_ungrounded)} AABB={aabb_pairs} TrueTri={tri_pairs} EmbedTris={total_embed_tris}")
    print(f"Frozen Integrity: overall={frozen_payload['overall_frozen_integrity']} landmark={landmark_ok} extObjs={len(r2_snap['external_objects'])} extDrifts={len(ext_tf_drifts)+len(ext_geom_drifts)} formalCamsUnchanged={len(cam_drifts)==0}/{len(r2_snap['formal_cameras'])} protectedAll={all(protected_checks.values())}")
    print(f"Camera Clearance: {sum(1 for c in cam_clearance if c['status']=='PASS')}/{len(cam_clearance)} PASS | MissingDeps: {len(missing_imgs)}")
    for sn, sr in snow_results.items():
        print(f"  SNOW {sn}: {sr['status']} maxGap={sr['max_hover_gap_m']}m floatArea={sr['floating_area_ratio']*100:.1f}% regions={sr['contiguous_floating_region_count']} nm={sr['nm_edges']} deg={sr['deg_faces']} selfInt={sr['self_intersections']}")


if __name__ == "__main__":
    main()
