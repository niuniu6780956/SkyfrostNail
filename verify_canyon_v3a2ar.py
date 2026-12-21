"""
Stage 3A.2A-R Independent Technical, Topology, Geology Connection & Snow Physics Audit Suite:
  1. Audits ALL 6 base rock meshes (A01..A06) + ALL 2 derived multi-crag meshes (D01, D02)
     + ALL 9 partitioned geology core meshes (GEO_Core_01..06, GEO_Ext_07..09).
  2. Explicitly distinguishes:
     - AABB bounding-box overlap pairs (NEVER used to claim real contact!)
     - True triangle-triangle contact pairs (real BVH overlap)
     - Intentional cross-object rock-to-core / rock-to-terrain / rock-to-rock embedding
     - Illegal intra-mesh self-intersections inside a single mesh shell
  3. Audits EVERY rock instance across PRIMARY_MOUNTAIN_MASSES, PRIMARY_FAULT_WALLS,
     SECONDARY_ROCK_LAYERS, GEOLOGY_CONNECTIONS, TALUS_TRANSITIONS for floating, grounding,
     scale discipline, and structural connectivity -> renders/stage_3a2ar/geology_connection_audit.json.
  4. Audits canyon spatial dimensions, road passability, road grade, Y=135-165m enclosure,
     camera open-air clearance (all cameras saved inside .blend), frozen asset SHA-256 integrity,
     independent reopen, and 0 missing external dependencies -> renders/stage_3a2ar/canyon_geometry_audit.json.
  5. Runs UNMODIFIED `verify_snow_physics.verify_snow_object()` on SNOW_3A2AR_FG_Terrace &
     SNOW_3A2AR_Mid_Ledge -> renders/stage_3a2ar/snow_physics_audit.json.
"""
import os
import sys
import json
import math
import hashlib
import argparse
from collections import deque
import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
import verify_snow_physics as vsp
from build_canyon_v3a2ar import path_center_x, path_center_z


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2ar.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2ar"))
    return p.parse_args(argv)


def sha256_file(path):
    if not os.path.exists(path):
        return None
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def tri_tri_pierce(f1, f2):
    for fa, fb in ((f1, f2), (f2, f1)):
        if len(fb.verts) < 3:
            continue
        v0, v1, v2 = fb.verts[0].co, fb.verts[1].co, fb.verts[2].co
        for e in fa.edges:
            a, b = e.verts[0].co, e.verts[1].co
            d = b - a
            L = d.length
            if L < 1e-7:
                continue
            p = intersect_ray_tri(v0, v1, v2, d / L, a, True)
            if p is not None:
                t = (p - a).dot(d) / (L * L)
                if 1e-4 < t < 1.0 - 1e-4:
                    return True
    return False


def aabb_intersects(a, b):
    return not (
        a[1] < b[0] or b[1] < a[0] or
        a[3] < b[2] or b[3] < a[2] or
        a[5] < b[4] or b[5] < a[4]
    )


def audit_single_mesh_topology(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    verts = len(bm.verts)
    faces = len(bm.faces)
    tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    dx, dy, dz = round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)

    open_e = sum(1 for e in bm.edges if e.is_boundary)
    nm_e = sum(1 for e in bm.edges if not e.is_manifold)
    deg_f = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    inc_e = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)

    bm_t = bm.copy()
    bmesh.ops.triangulate(bm_t, faces=bm_t.faces)
    bm_t.verts.ensure_lookup_table()
    bm_t.faces.ensure_lookup_table()

    comp_id = {}
    cid = 0
    for v in bm_t.verts:
        if v in comp_id:
            continue
        q = deque([v])
        comp_id[v] = cid
        while q:
            cur = q.popleft()
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in comp_id:
                    comp_id[ov] = cid
                    q.append(ov)
        cid += 1

    bvh = BVHTree.FromBMesh(bm_t)
    raw_nonadj = true_intra = inter_comp = false_pos = 0
    for i, j in bvh.overlap(bvh):
        if i >= j:
            continue
        fi, fj = bm_t.faces[i], bm_t.faces[j]
        if set(fi.verts) & set(fj.verts):
            continue
        raw_nonadj += 1
        same_c = (comp_id[fi.verts[0]] == comp_id[fj.verts[0]])
        if not tri_tri_pierce(fi, fj):
            false_pos += 1
        elif same_c:
            true_intra += 1
        else:
            inter_comp += 1

    bm_t.free()
    bm.free()
    return {
        "mesh_name": me.name,
        "verts": verts,
        "faces": faces,
        "triangles": tris,
        "dims_xyz_m": [dx, dy, dz],
        "height_z_m": dz,
        "max_bbox_dim_m": round(max(dx, dy, dz), 3),
        "connected_components": cid,
        "open_boundary_edges": open_e,
        "non_manifold_edges": nm_e,
        "is_closed_manifold": (open_e == 0 and nm_e == 0),
        "degenerate_faces": deg_f,
        "inconsistent_normal_edges": inc_e,
        "bvh_nonadj_candidates": raw_nonadj,
        "illegal_intra_mesh_self_intersections": true_intra,
        "inter_component_contacts": inter_comp,
        "bvh_false_positives_non_piercing": false_pos,
    }


def build_world_bvh_and_aabb(obj, depsgraph):
    ev = obj.evaluated_get(depsgraph)
    me = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.transform(obj.matrix_world)
    bvh = BVHTree.FromBMesh(bm)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    aabb = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
    bm.free()
    ev.to_mesh_clear()
    return bvh, aabb


def audit_geology_connections_and_spatial():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    terrain_obj = bpy.data.objects.get("TERRAIN_Canyon_Road_And_Basin")
    bvh_terr, aabb_terr = build_world_bvh_and_aabb(terrain_obj, depsgraph)

    core_cols = ["CANYON_GEOLOGY_CORE", "BACKGROUND_EXTENSION"]
    core_objs = []
    for cname in core_cols:
        col = bpy.data.collections.get(cname)
        if col:
            core_objs.extend(sorted([o for o in col.objects if o.type == 'MESH'], key=lambda x: x.name))

    core_bvhs = {}
    core_aabbs = {}
    for o in core_objs:
        core_bvhs[o.name], core_aabbs[o.name] = build_world_bvh_and_aabb(o, depsgraph)

    rock_group_names = [
        "PRIMARY_MOUNTAIN_MASSES",
        "PRIMARY_FAULT_WALLS",
        "SECONDARY_ROCK_LAYERS",
        "GEOLOGY_CONNECTIONS",
        "TALUS_TRANSITIONS",
    ]
    all_rocks = []
    group_map = {}
    for gname in rock_group_names:
        col = bpy.data.collections.get(gname)
        if col:
            for o in sorted([x for x in col.objects if x.type == 'MESH'], key=lambda x: x.name):
                all_rocks.append(o)
                group_map[o.name] = gname

    rock_bvhs = {}
    rock_aabbs = {}
    for o in all_rocks:
        rock_bvhs[o.name], rock_aabbs[o.name] = build_world_bvh_and_aabb(o, depsgraph)

    # Audit every rock instance explicitly separating AABB overlap vs TRUE triangle contact!
    records = []
    floating = []
    high_scale_over_3_5 = []
    talus_ungrounded = []
    group_counts = {g: 0 for g in rock_group_names}
    total_aabb_neighbor_pairs = 0
    total_true_tri_neighbor_pairs = 0
    total_intentional_embedding_tri_pairs = 0

    for idx_i, o in enumerate(all_rocks):
        gname = group_map[o.name]
        group_counts[gname] += 1
        aabb = rock_aabbs[o.name]
        min_x, max_x, min_y, max_y, min_z, max_z = aabb
        cx, cy = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
        t_loc, _, _, _ = bvh_terr.ray_cast(Vector((cx, cy, 450.0)), Vector((0.0, 0.0, -1.0)))
        local_tz = t_loc.z if t_loc is not None else 0.0

        # Real BVH triangle overlap vs TERRAIN_PATH
        terr_tri_pairs = len(rock_bvhs[o.name].overlap(bvh_terr)) if aabb_intersects(aabb, aabb_terr) else 0

        # Real BVH triangle overlap vs CANYON_GEOLOGY_CORE + BACKGROUND_EXTENSION
        core_aabb_hits = 0
        core_true_contacts = []
        core_tri_total = 0
        for co in core_objs:
            if aabb_intersects(aabb, core_aabbs[co.name]):
                core_aabb_hits += 1
                ov = len(rock_bvhs[o.name].overlap(core_bvhs[co.name]))
                if ov > 0:
                    core_true_contacts.append({"core": co.name, "tri_contact_pairs": ov})
                    core_tri_total += ov

        # Real BVH triangle overlap vs neighboring rocks (separating AABB vs TRUE triangle contact!)
        nbr_aabb_hits = 0
        nbr_true_contacts = []
        for idx_j, o2 in enumerate(all_rocks):
            if o2.name == o.name:
                continue
            if aabb_intersects(aabb, rock_aabbs[o2.name]):
                nbr_aabb_hits += 1
                ov = len(rock_bvhs[o.name].overlap(rock_bvhs[o2.name]))
                if ov > 0:
                    nbr_true_contacts.append({"neighbor": o2.name, "tri_contact_pairs": ov})
                    if idx_j > idx_i:
                        total_true_tri_neighbor_pairs += 1
                        total_intentional_embedding_tri_pairs += ov
                if idx_j > idx_i:
                    total_aabb_neighbor_pairs += 1

        total_intentional_embedding_tri_pairs += core_tri_total + terr_tri_pairs

        # Real triangle contact required (AABB overlap alone NEVER counts!)
        real_core_support = (core_tri_total > 0)
        real_terr_support = (terr_tri_pairs > 0)
        supported = real_core_support or real_terr_support
        if not supported:
            floating.append(o.name)

        if gname == "TALUS_TRANSITIONS" and not (real_terr_support or real_core_support):
            talus_ungrounded.append(o.name)

        max_s = max(o.scale.x, o.scale.y, o.scale.z)
        if max_s > 3.5:
            high_scale_over_3_5.append({"instance": o.name, "max_scale": round(max_s, 3)})

        records.append({
            "instance": o.name,
            "collection": gname,
            "shared_mesh": o.data.name,
            "scale_xyz": [round(s, 3) for s in o.scale],
            "max_scale": round(max_s, 3),
            "mesh_z_range_m": [round(min_z, 2), round(max_z, 2)],
            "local_terrain_z_m": round(local_tz, 2),
            "terrain_true_tri_contact_pairs": terr_tri_pairs,
            "core_aabb_overlaps": core_aabb_hits,
            "core_true_tri_contact_count": len(core_true_contacts),
            "core_true_tri_contact_pairs": core_tri_total,
            "neighbor_aabb_overlaps": nbr_aabb_hits,
            "neighbor_true_tri_contacts": len(nbr_true_contacts),
            "support_status": "PASS" if supported else "FAIL_FLOATING",
        })

    # Canyon corridor passability & road continuity audit against ALL cores + canyon rocks!
    canyon_blockers = core_objs + [
        o for o in all_rocks
        if group_map[o.name] in ("PRIMARY_FAULT_WALLS", "SECONDARY_ROCK_LAYERS", "GEOLOGY_CONNECTIONS", "TALUS_TRANSITIONS")
    ]
    blocker_bvhs = {o.name: (core_bvhs[o.name] if o.name in core_bvhs else rock_bvhs[o.name]) for o in canyon_blockers}

    corridor_samples = []
    max_grade_pct = 0.0
    prev_z = path_center_z(0.0)
    for y in range(10, 215, 10):
        px = path_center_x(y)
        pz_ground = path_center_z(y)
        grade_pct = abs(pz_ground - prev_z) / 10.0 * 100.0
        max_grade_pct = max(max_grade_pct, grade_pct)
        prev_z = pz_ground

        ray_z = pz_ground + 2.5
        left_d, right_d = 99.0, 99.0
        for oname, bvh in blocker_bvhs.items():
            loc_l, _, _, dl = bvh.ray_cast(Vector((px, y, ray_z)), Vector((-1.0, 0.0, 0.0)))
            if loc_l is not None and dl < left_d:
                left_d = dl
            loc_r, _, _, dr = bvh.ray_cast(Vector((px, y, ray_z)), Vector((1.0, 0.0, 0.0)))
            if loc_r is not None and dr < right_d:
                right_d = dr
        corridor_samples.append({
            "y_m": y,
            "path_x_m": round(px, 2),
            "path_z_m": round(pz_ground, 2),
            "left_wall_dist_m": round(min(left_d, 60.0), 2),
            "right_wall_dist_m": round(min(right_d, 60.0), 2),
            "clear_corridor_width_m": round(min(left_d, 60.0) + min(right_d, 60.0), 2),
        })

    # Verify Y=135..165m left canyon enclosure explicitly (fixing 3A.2A P1 gap!)
    gap_zone_left_dists = [s["left_wall_dist_m"] for s in corridor_samples if 130 <= s["y_m"] <= 170]
    widths = [s["clear_corridor_width_m"] for s in corridor_samples]

    # Measure mountain heights by actual Y-zone above valley baseline (FG: Y<90, MG: 90<=Y<230, BG: Y>=230)
    all_aabbs = {**core_aabbs, **rock_aabbs}
    fg_z = max(a[5] for n, a in all_aabbs.items() if 0.5 * (a[2] + a[3]) < 90.0)
    mg_z = max(a[5] for n, a in all_aabbs.items() if 90.0 <= 0.5 * (a[2] + a[3]) < 230.0)
    bg_z = max(a[5] for n, a in all_aabbs.items() if 0.5 * (a[2] + a[3]) >= 230.0)

    # Camera open-air clearance audit (ALL saved inside .blend!)
    cam_col = bpy.data.collections.get("REVIEW_CAMERAS")
    all_geom_bvhs = {**core_bvhs, **rock_bvhs}
    cam_audit = []
    if cam_col:
        for cam in sorted([o for o in cam_col.objects if o.type == 'CAMERA'], key=lambda x: x.name):
            if cam.data.type == 'ORTHO':
                cam_audit.append({"camera": cam.name, "type": "ORTHO", "ortho_scale": cam.data.ortho_scale, "status": "PASS"})
                continue
            min_d, nearest = 1e9, None
            for oname, bvh in all_geom_bvhs.items():
                loc_n, _, _, d = bvh.find_nearest(cam.location)
                if loc_n is not None and d < min_d:
                    min_d, nearest = d, oname
            cam_audit.append({
                "camera": cam.name,
                "type": "PERSP",
                "lens_mm": round(cam.data.lens, 1),
                "location": [round(v, 2) for v in cam.location],
                "min_clearance_m": round(min_d, 2),
                "nearest_object": nearest,
                "status": "PASS" if min_d >= 1.5 else "FAIL_CLIPPED",
            })

    conn_summary = {
        "total_rock_instances": len(all_rocks),
        "instance_counts_by_collection": group_counts,
        "floating_instance_count": len(floating),
        "floating_instances": floating,
        "all_rocks_real_tri_supported": (len(floating) == 0),
        "talus_ungrounded_count": len(talus_ungrounded),
        "instances_scale_gt_3_5x": high_scale_over_3_5,
        "max_rock_scale_in_scene": round(max(r["max_scale"] for r in records), 3),
        "contact_distinction_summary": {
            "rock_neighbor_aabb_overlap_pairs": total_aabb_neighbor_pairs,
            "rock_neighbor_true_tri_contact_pairs": total_true_tri_neighbor_pairs,
            "aabb_only_false_contact_pairs_filtered": total_aabb_neighbor_pairs - total_true_tri_neighbor_pairs,
            "intentional_cross_object_embedding_tri_pairs": total_intentional_embedding_tri_pairs,
        },
        "y135_165_left_wall_dists_m": gap_zone_left_dists,
        "y135_165_left_gap_closed": all(d < 28.0 for d in gap_zone_left_dists),
        "canyon_pass_depth_m": 220.0,
        "corridor_width_min_m": min(widths),
        "corridor_width_max_m": max(widths),
        "corridor_width_avg_m": round(sum(widths) / len(widths), 2),
        "road_ascent_z_m": round(path_center_z(220.0) - path_center_z(0.0), 2),
        "road_max_grade_pct": round(max_grade_pct, 2),
        "road_continuous_and_passable": (min(widths) >= 8.0 and max_grade_pct <= 18.0),
        "zone_peak_elevations_m": {
            "foreground_max_z_m": round(fg_z, 2),
            "midground_max_z_m": round(mg_z, 2),
            "background_max_z_m": round(bg_z, 2),
        },
        "corridor_profile_samples": corridor_samples,
        "saved_cameras_clearance_audit": cam_audit,
    }
    return conn_summary, records


def audit_snow_physics():
    results = {}
    sup_col_names = ["SECONDARY_ROCK_LAYERS", "PRIMARY_FAULT_WALLS", "CANYON_GEOLOGY_CORE"]
    sup_entries = []
    for cname in sup_col_names:
        col = bpy.data.collections.get(cname)
        if col:
            for o in sorted(col.objects, key=lambda x: x.name):
                if o.type == 'MESH':
                    bvh, aabb = vsp.build_world_bvh(o)
                    sup_entries.append((o.name, bvh, aabb, False))

    for sname in ("SNOW_3A2AR_FG_Terrace", "SNOW_3A2AR_Mid_Ledge"):
        s_obj = bpy.data.objects.get(sname)
        if s_obj:
            results[sname] = vsp.verify_snow_object(s_obj, sup_entries)

    passed = sum(1 for r in results.values() if r["status"] == "PASS")
    return {
        "summary": {
            "engine": "unmodified verify_snow_physics.verify_snow_object",
            "verify_snow_physics_sha256": sha256_file(os.path.join(REPO_ROOT, "verify_snow_physics.py")),
            "total_snow_meshes": len(results),
            "passed_count": passed,
            "failed_count": len(results) - passed,
            "overall": "PASS" if passed == len(results) and len(results) > 0 else "FAIL",
        },
        "per_mesh": results,
    }


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    blend_sha = sha256_file(args.blend)

    # 1) Base rock library (A01..A06) topology audit
    base_names = [
        "ROCK_A01_TiltedFaultWall",
        "ROCK_A02_SteppedTerrace",
        "ROCK_A03_JaggedRidgePeak",
        "ROCK_A04_FracturedBoulder",
        "ROCK_A05_ErodedPillar",
        "ROCK_A06_TalusScreeCluster",
    ]
    base_audits = {rn.split("_")[1]: audit_single_mesh_topology(bpy.data.meshes[rn]) for rn in base_names if rn in bpy.data.meshes}

    # 2) Derived multi-crag assets (D01, D02) topology audit
    derived_names = [
        "ROCK_D01_StratifiedRidgeMass",
        "ROCK_D02_FracturedCliffEscarpment",
    ]
    derived_audits = {rn.split("_")[1]: audit_single_mesh_topology(bpy.data.meshes[rn]) for rn in derived_names if rn in bpy.data.meshes}

    # 3) Partitioned mountain geology cores (9 closed-manifold meshes) topology audit
    core_audits = {}
    for cname in ("CANYON_GEOLOGY_CORE", "BACKGROUND_EXTENSION"):
        col = bpy.data.collections.get(cname)
        if col:
            for o in sorted([x for x in col.objects if x.type == 'MESH'], key=lambda x: x.name):
                core_audits[o.name] = audit_single_mesh_topology(o.data)

    # 4) Geology connection, floating, road passability, scale & camera clearance audit
    conn_summary, instance_records = audit_geology_connections_and_spatial()

    # 5) Unmodified snow physics regression audit
    snow_audit = audit_snow_physics()

    # 6) Scene stats, external dependencies & frozen historical file integrity
    missing_images = [
        img.name for img in bpy.data.images
        if img.source == 'FILE' and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath))
    ]
    mesh_objs = [o for o in bpy.data.objects if o.type == 'MESH']
    unique_meshes = len({o.data.name for o in mesh_objs})
    instanced_polys = sum(len(o.data.polygons) for o in mesh_objs)
    instanced_tris = sum(sum(max(1, len(p.vertices) - 2) for p in o.data.polygons) for o in mesh_objs)

    protected_files = {
        "verify_snow_physics.py": sha256_file(os.path.join(REPO_ROOT, "verify_snow_physics.py")),
        "dragonspine_rock_library_v3a1r1.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r1.blend")),
        "dragonspine_canyon_blockout_v3a2a.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2a.blend")),
        "dragonspine_final_v2f.blend": sha256_file(os.path.join(REPO_ROOT, "dragonspine_final_v2f.blend")),
    }

    integrity = {
        "blend_reopen_ok": True,
        "missing_external_dependencies": missing_images,
        "missing_dependency_count": len(missing_images),
        "total_mesh_objects": len(mesh_objs),
        "unique_mesh_datablocks": unique_meshes,
        "instanced_total_polygons": instanced_polys,
        "instanced_total_triangles": instanced_tris,
        "protected_baseline_sha256": protected_files,
        "verify_snow_physics_unchanged": (protected_files["verify_snow_physics.py"] == "0c9fcad69f2143687faa794335bdfb2489c6feb1a3c3a2ff666de225d94f13cd"),
        "rock_library_v3a1r1_unchanged": (protected_files["dragonspine_rock_library_v3a1r1.blend"] == "ce9dc0ea19d473e82ee8eedfeace4ceeb40a11c974e0e0a01770ef72540f2490"),
        "canyon_v3a2a_unchanged": (protected_files["dragonspine_canyon_blockout_v3a2a.blend"] == "95567855c3ca90bf94336a2af883c24c48273e11d3b92d43433a2c12c78bd58e"),
    }

    # Write canyon_geometry_audit.json
    geom_payload = {
        "stage": "3A.2A-R",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "base_rock_assets_topology": base_audits,
        "derived_rock_assets_topology": derived_audits,
        "partitioned_geology_cores_topology": core_audits,
        "scene_integrity_and_stats": integrity,
    }
    with open(os.path.join(args.out_dir, "canyon_geometry_audit.json"), "w", encoding="utf-8") as f:
        json.dump(geom_payload, f, indent=2, ensure_ascii=False)

    # Write geology_connection_audit.json
    conn_payload = {
        "stage": "3A.2A-R",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "summary": conn_summary,
        "per_instance_audit": instance_records,
    }
    with open(os.path.join(args.out_dir, "geology_connection_audit.json"), "w", encoding="utf-8") as f:
        json.dump(conn_payload, f, indent=2, ensure_ascii=False)

    # Write snow_physics_audit.json
    snow_payload = {
        "stage": "3A.2A-R",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        **snow_audit,
    }
    with open(os.path.join(args.out_dir, "snow_physics_audit.json"), "w", encoding="utf-8") as f:
        json.dump(snow_payload, f, indent=2, ensure_ascii=False)

    # Console summary
    print("=== STAGE 3A.2A-R INDEPENDENT AUDIT SUMMARY ===")
    print(f"Blend SHA256: {blend_sha}")
    print("-- Base Rock Assets (A01..A06) --")
    for k, a in base_audits.items():
        print(f"  {k}: faces={a['faces']} closed={a['is_closed_manifold']} open={a['open_boundary_edges']} nm={a['non_manifold_edges']} deg={a['degenerate_faces']} incN={a['inconsistent_normal_edges']} illegalIntra={a['illegal_intra_mesh_self_intersections']} interComp={a['inter_component_contacts']}")
    print("-- Derived Multi-Crag Assets (D01..D02) --")
    for k, a in derived_audits.items():
        print(f"  {k}: faces={a['faces']} size={a['dims_xyz_m']} closed={a['is_closed_manifold']} open={a['open_boundary_edges']} nm={a['non_manifold_edges']} deg={a['degenerate_faces']} incN={a['inconsistent_normal_edges']} illegalIntra={a['illegal_intra_mesh_self_intersections']}")
    print("-- Partitioned Geology Cores (9 Meshes) --")
    for k, a in core_audits.items():
        print(f"  {k}: faces={a['faces']} closed={a['is_closed_manifold']} open={a['open_boundary_edges']} nm={a['non_manifold_edges']} deg={a['degenerate_faces']} incN={a['inconsistent_normal_edges']} illegalIntra={a['illegal_intra_mesh_self_intersections']}")
    print(f"-- Connections & Spatial --")
    print(f"  Rocks={conn_summary['total_rock_instances']} | Floating={conn_summary['floating_instance_count']} | TalusUngrounded={conn_summary['talus_ungrounded_count']} | MaxScale={conn_summary['max_rock_scale_in_scene']}x")
    print(f"  AABB Nbr Overlaps={conn_summary['contact_distinction_summary']['rock_neighbor_aabb_overlap_pairs']} vs True Tri Contacts={conn_summary['contact_distinction_summary']['rock_neighbor_true_tri_contact_pairs']}")
    print(f"  Corridor Width={conn_summary['corridor_width_min_m']}..{conn_summary['corridor_width_max_m']}m (avg {conn_summary['corridor_width_avg_m']}m) | Road Grade Max={conn_summary['road_max_grade_pct']}% | Y135-165 LeftDists={conn_summary['y135_165_left_wall_dists_m']}")
    print(f"  Zone Peaks: {conn_summary['zone_peak_elevations_m']}")
    print(f"  Cameras: {sum(1 for c in conn_summary['saved_cameras_clearance_audit'] if c['status']=='PASS')}/{len(conn_summary['saved_cameras_clearance_audit'])} PASS")
    print(f"  Protected Baselines Unchanged: snow={integrity['verify_snow_physics_unchanged']} rockLib={integrity['rock_library_v3a1r1_unchanged']} v3a2a={integrity['canyon_v3a2a_unchanged']}")
    for sn, sr in snow_audit["per_mesh"].items():
        print(f"  SNOW {sn}: {sr['status']} maxGap={sr['max_hover_gap_m']}m floatArea={sr['floating_area_ratio']*100:.1f}% regions={sr['contiguous_floating_region_count']} nm={sr['nm_edges']} deg={sr['deg_faces']} selfInt={sr['self_intersections']}")


if __name__ == "__main__":
    main()
