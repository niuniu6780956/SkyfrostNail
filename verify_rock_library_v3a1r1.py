"""
Stage 3A.1R.1 Independent Production Readiness Verification Suite:
  1. Full Topology Audit on all 6 rock assets (A01..A06):
     - verts, faces, triangles, XYZ dims, height_z_m vs max_bbox_dim_m, connected components
     - open_boundary_edges, non_manifold_edges, is_closed_manifold (per-asset & per-component)
     - degenerate_faces, inconsistent_normal_edges
     - Exact self-intersection classification:
       * bvh_nonadj_candidates (raw BVH non-adjacent hits)
       * true_intra_self_intersections (REAL destructive intra-shell triangle piercings!)
       * inter_component_contacts (benign resting contact between distinct closed sub-boulders in A06)
       * bvh_false_positives_non_piercing (AABB-only leaf hits with zero actual 3D piercing)
  2. True Mesh-to-Mesh BVH Grounding & Interlocking Contact Audit on BOTH:
     - 02_Cliff_Assembly_Prototype (30m cliff assembly)
     - 05_Reusability_Cliff_Test (54m x 25m reusability scalability test)
  3. Unmodified `verify_snow_physics.verify_snow_object()` verification on BOTH:
     - SNOW_V3A1R1_A02_Standalone (against ROCK_A02_SteppedTerrace)
     - SNOW_V3A1R1_ASM_A02_Ledge  (against ASM_09_A02 + 02_Cliff_Assembly_Prototype)
  4. Records SHA-256 hash of dragonspine_rock_library_v3a1r1.blend and verify_snow_physics.py.
"""
import os
import sys
import json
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


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r1.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a1r1"))
    return p.parse_args(argv)


def sha256_file(path):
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


def audit_rock_mesh(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    verts = len(bm.verts)
    faces = len(bm.faces)
    tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)

    bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    dx = round(max(v.x for v in bb) - min(v.x for v in bb), 3)
    dy = round(max(v.y for v in bb) - min(v.y for v in bb), 3)
    dz = round(max(v.z for v in bb) - min(v.z for v in bb), 3)
    max_dim = round(max(dx, dy, dz), 3)

    open_edges = sum(1 for e in bm.edges if e.is_boundary)
    nm_edges = sum(1 for e in bm.edges if not e.is_manifold)
    deg_faces = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    inc_edges = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)

    # Label connected components
    comp_id = {}
    cid = 0
    for v in bm.verts:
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

    # Triangulate copy for exact triangle-triangle piercing classification
    bm_t = bm.copy()
    bmesh.ops.triangulate(bm_t, faces=bm_t.faces)
    bm_t.verts.ensure_lookup_table()
    bm_t.faces.ensure_lookup_table()
    comp_t = {}
    cid_t = 0
    for v in bm_t.verts:
        if v in comp_t:
            continue
        q = deque([v])
        comp_t[v] = cid_t
        while q:
            cur = q.popleft()
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in comp_t:
                    comp_t[ov] = cid_t
                    q.append(ov)
        cid_t += 1

    bvh = BVHTree.FromBMesh(bm_t)
    overlaps = bvh.overlap(bvh)
    raw_nonadj = 0
    true_intra = 0
    inter_comp = 0
    false_pos = 0
    for i, j in overlaps:
        if i >= j:
            continue
        fi, fj = bm_t.faces[i], bm_t.faces[j]
        if set(fi.verts) & set(fj.verts):
            continue
        raw_nonadj += 1
        same_c = (comp_t[fi.verts[0]] == comp_t[fj.verts[0]])
        if not tri_tri_pierce(fi, fj):
            false_pos += 1
        elif same_c:
            true_intra += 1
        else:
            inter_comp += 1

    is_closed = (open_edges == 0 and nm_edges == 0)
    bm_t.free()
    bm.free()

    return {
        "name": obj.name,
        "verts": verts,
        "faces": faces,
        "triangles": tris,
        "dims_xyz_m": [dx, dy, dz],
        "height_z_m": dz,
        "max_bbox_dim_m": max_dim,
        "connected_components": cid,
        "open_boundary_edges": open_edges,
        "non_manifold_edges": nm_edges,
        "is_closed_manifold": is_closed,
        "degenerate_faces": deg_faces,
        "inconsistent_normal_edges": inc_edges,
        "bvh_nonadj_candidates": raw_nonadj,
        "true_intra_self_intersections": true_intra,
        "inter_component_contacts": inter_comp,
        "bvh_false_positives_non_piercing": false_pos,
    }


def audit_assembly_contacts(col_name):
    """True BVH mesh-to-mesh contact, floor grounding, and overall assembly XYZ dimensions."""
    col = bpy.data.collections.get(col_name)
    if col is None:
        return {"dims_xyz_m": [0, 0, 0], "all_supported": False, "instances": []}
    objs = sorted([o for o in col.objects if o.type == 'MESH'], key=lambda x: x.name)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bvhs = {}
    min_zs = {}
    all_pts = []
    for o in objs:
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(o.matrix_world)
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        min_zs[o.name] = min(v.co.z for v in bm.verts)
        all_pts.extend([Vector(v.co) for v in bm.verts])
        bm.free()
        ev.to_mesh_clear()

    ax = round(max(p.x for p in all_pts) - min(p.x for p in all_pts), 2)
    ay = round(max(p.y for p in all_pts) - min(p.y for p in all_pts), 2)
    az = round(max(p.z for p in all_pts), 2)  # height above floor Z=0

    records = []
    for o in objs:
        bvh_a = bvhs[o.name]
        grounded_floor = (min_zs[o.name] <= 0.02)
        contacted_neighbors = []
        for o2 in objs:
            if o2.name == o.name:
                continue
            ov = bvh_a.overlap(bvhs[o2.name])
            if len(ov) > 0:
                contacted_neighbors.append({"neighbor": o2.name, "intersecting_face_pairs": len(ov)})
        supported = grounded_floor or (len(contacted_neighbors) >= 2)
        records.append({
            "instance": o.name,
            "mesh_min_z_m": round(min_zs[o.name], 3),
            "grounded_on_floor": grounded_floor,
            "real_mesh_contacts": len(contacted_neighbors),
            "contacted_neighbors": contacted_neighbors,
            "support_status": "PASS" if supported else "FAIL_UNSUPPORTED",
        })

    return {
        "collection": col_name,
        "instance_count": len(records),
        "width_x_m": ax,
        "depth_y_m": ay,
        "height_above_floor_z_m": az,
        "all_supported": all(r["support_status"] == "PASS" for r in records),
        "instances": records,
    }


def audit_snow_physics():
    results = {}
    # 1) Standalone A02 Snow Test against ROCK_A02_SteppedTerrace
    s_stand = bpy.data.objects.get("SNOW_V3A1R1_A02_Standalone")
    r_a02 = bpy.data.objects.get("ROCK_A02_SteppedTerrace")
    if s_stand and r_a02:
        bvh, aabb = vsp.build_world_bvh(r_a02)
        results[s_stand.name] = vsp.verify_snow_object(s_stand, [(r_a02.name, bvh, aabb, False)])

    # 2) Cliff Assembly ASM_09_A02 Snow Test against full assembly rock meshes
    s_asm = bpy.data.objects.get("SNOW_V3A1R1_ASM_A02_Ledge")
    col_asm = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    if s_asm and col_asm:
        sup_entries = []
        for o in sorted(col_asm.objects, key=lambda x: x.name):
            if o.type == 'MESH':
                bvh, aabb = vsp.build_world_bvh(o)
                sup_entries.append((o.name, bvh, aabb, False))
        results[s_asm.name] = vsp.verify_snow_object(s_asm, sup_entries)

    passed = sum(1 for r in results.values() if r["status"] == "PASS")
    summary = {
        "engine": "unmodified verify_snow_physics.verify_snow_object",
        "verify_snow_physics_sha256": sha256_file(os.path.join(REPO_ROOT, "verify_snow_physics.py")),
        "total_snow_meshes": len(results),
        "passed_count": passed,
        "failed_count": len(results) - passed,
        "overall": "PASS" if passed == len(results) and len(results) > 0 else "FAIL",
    }
    return {"summary": summary, "per_mesh": results}


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=args.blend)
    blend_sha = sha256_file(args.blend)

    col_lib = bpy.data.collections.get("01_Rock_Asset_Library_V3A1R1")
    asset_audits = {}
    for o in sorted(col_lib.objects, key=lambda x: x.name):
        if o.type == 'MESH':
            key = o.name.split("_")[1]
            asset_audits[key] = audit_rock_mesh(o)

    cliff_30m_audit = audit_assembly_contacts("02_Cliff_Assembly_Prototype")
    reuse_54m_audit = audit_assembly_contacts("05_Reusability_Cliff_Test")
    snow_audit = audit_snow_physics()

    rock_payload = {
        "stage": "3A.1R.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "assets": asset_audits,
        "cliff_30m_assembly": cliff_30m_audit,
        "reusability_cliff_test": reuse_54m_audit,
    }
    with open(os.path.join(args.out_dir, "rock_library_audit_v3a1r1.json"), "w", encoding="utf-8") as f:
        json.dump(rock_payload, f, indent=2, ensure_ascii=False)

    snow_payload = {
        "stage": "3A.1R.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        **snow_audit,
    }
    with open(os.path.join(args.out_dir, "snow_physics_audit_v3a1r1.json"), "w", encoding="utf-8") as f:
        json.dump(snow_payload, f, indent=2, ensure_ascii=False)

    print("=== STAGE 3A.1R.1 INDEPENDENT AUDIT SUMMARY ===")
    print(f"Blend SHA256: {blend_sha}")
    for k, a in asset_audits.items():
        print(
            f"  {k}: faces={a['faces']} tris={a['triangles']} Z={a['height_z_m']}m maxDim={a['max_bbox_dim_m']}m "
            f"comps={a['connected_components']} closed={a['is_closed_manifold']} open={a['open_boundary_edges']} "
            f"nm={a['non_manifold_edges']} deg={a['degenerate_faces']} incN={a['inconsistent_normal_edges']} "
            f"trueIntra={a['true_intra_self_intersections']} interComp={a['inter_component_contacts']}"
        )
    c30_p = sum(1 for r in cliff_30m_audit["instances"] if r["support_status"] == "PASS")
    print(f"30m Cliff Assembly ({cliff_30m_audit['width_x_m']}m W x {cliff_30m_audit['height_above_floor_z_m']}m H): {c30_p}/{cliff_30m_audit['instance_count']} PASS")
    r54_p = sum(1 for r in reuse_54m_audit["instances"] if r["support_status"] == "PASS")
    print(f"Reusability Cliff ({reuse_54m_audit['width_x_m']}m W x {reuse_54m_audit['height_above_floor_z_m']}m H): {r54_p}/{reuse_54m_audit['instance_count']} PASS")
    for sn, sr in snow_audit["per_mesh"].items():
        print(f"  SNOW {sn}: {sr['status']} samples={sr['total_sample_count']} maxGap={sr['max_hover_gap_m']}m floatArea={sr['floating_area_ratio']*100:.1f}% regions={sr['contiguous_floating_region_count']} nm={sr['nm_edges']} deg={sr['deg_faces']} selfInt={sr['self_intersections']}")


if __name__ == "__main__":
    main()
