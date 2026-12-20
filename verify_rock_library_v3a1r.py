"""
Stage 3A.1R Independent Verification Suite:
  1. Full Topology Audit on all 6 rock assets (A01..A06):
     verts, faces, triangles, XYZ dims, height_z_m vs max_bbox_dim_m, connected components,
     non-manifold edges, open boundary edges, closed manifold check, degenerate faces,
     normal consistency, self-intersections (BVH overlap).
  2. True Mesh-to-Mesh BVH Grounding & Interlocking Contact Audit on all 15 Cliff Assembly instances
     (NEVER uses bounding-box intersection as fake contact!).
  3. Unmodified `verify_snow_physics.verify_snow_object()` verification on BOTH:
     - SNOW_V3A1R_A02_Standalone (against ROCK_A02_SteppedTerrace)
     - SNOW_V3A1R_ASM_A02_Ledge  (against ASM_09_A02 + 02_Cliff_Assembly_Prototype)
  4. Records SHA-256 hash of dragonspine_rock_library_v3a1r.blend for end-to-end traceability!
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
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a1r"))
    return p.parse_args(argv)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def count_connected_components(bm):
    visited = set()
    comps = 0
    for v in bm.verts:
        if v in visited:
            continue
        comps += 1
        q = deque([v])
        visited.add(v)
        while q:
            cur = q.popleft()
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in visited:
                    visited.add(ov)
                    q.append(ov)
    return comps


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
    comps = count_connected_components(bm)

    # Check normal consistency: count edges where adjacent faces have opposite winding
    inconsistent_edges = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)

    # Check non-adjacent self-intersections via BVH overlap
    bvh = BVHTree.FromBMesh(bm)
    overlaps = bvh.overlap(bvh)
    self_int = 0
    for i, j in overlaps:
        if i >= j:
            continue
        fi, fj = bm.faces[i], bm.faces[j]
        if not (set(fi.verts) & set(fj.verts)):
            self_int += 1

    is_closed = (open_edges == 0 and nm_edges == 0)
    bm.free()

    return {
        "name": obj.name,
        "verts": verts,
        "faces": faces,
        "triangles": tris,
        "dims_xyz_m": [dx, dy, dz],
        "height_z_m": dz,
        "max_bbox_dim_m": max_dim,
        "connected_components": comps,
        "open_boundary_edges": open_edges,
        "non_manifold_edges": nm_edges,
        "is_closed_manifold": is_closed,
        "degenerate_faces": deg_faces,
        "inconsistent_normal_edges": inconsistent_edges,
        "self_intersection_pairs": self_int,
    }


def audit_cliff_assembly_contacts():
    """True BVH mesh-to-mesh contact & floor grounding audit (NEVER uses AABB overlap!)."""
    col_asm = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    if col_asm is None:
        return []
    objs = sorted([o for o in col_asm.objects if o.type == 'MESH'], key=lambda x: x.name)
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bvhs = {}
    min_zs = {}
    for o in objs:
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(o.matrix_world)
        bvhs[o.name] = BVHTree.FromBMesh(bm)
        min_zs[o.name] = min(v.co.z for v in bm.verts)
        bm.free()
        ev.to_mesh_clear()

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
    return records


def audit_snow_physics():
    results = {}
    # 1) Standalone A02 Snow Test against ROCK_A02_SteppedTerrace
    s_stand = bpy.data.objects.get("SNOW_V3A1R_A02_Standalone")
    r_a02 = bpy.data.objects.get("ROCK_A02_SteppedTerrace")
    if s_stand and r_a02:
        bvh, aabb = vsp.build_world_bvh(r_a02)
        results[s_stand.name] = vsp.verify_snow_object(s_stand, [(r_a02.name, bvh, aabb, False)])

    # 2) Cliff Assembly ASM_09_A02 Snow Test against ASM_09_A02 (and full assembly rocks)
    s_asm = bpy.data.objects.get("SNOW_V3A1R_ASM_A02_Ledge")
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

    col_lib = bpy.data.collections.get("01_Rock_Asset_Library_V3A1R")
    asset_audits = {}
    for o in sorted(col_lib.objects, key=lambda x: x.name):
        if o.type == 'MESH':
            key = o.name.split("_")[1]
            asset_audits[key] = audit_rock_mesh(o)

    contact_audits = audit_cliff_assembly_contacts()
    snow_audit = audit_snow_physics()

    rock_payload = {
        "stage": "3A.1R",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "assets": asset_audits,
        "cliff_assembly_contacts": contact_audits,
        "assembly_all_supported": all(r["support_status"] == "PASS" for r in contact_audits),
    }
    with open(os.path.join(args.out_dir, "rock_library_audit_v3a1r.json"), "w", encoding="utf-8") as f:
        json.dump(rock_payload, f, indent=2, ensure_ascii=False)

    snow_payload = {
        "stage": "3A.1R",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        **snow_audit,
    }
    with open(os.path.join(args.out_dir, "snow_physics_audit_v3a1r.json"), "w", encoding="utf-8") as f:
        json.dump(snow_payload, f, indent=2, ensure_ascii=False)

    print("=== STAGE 3A.1R INDEPENDENT AUDIT SUMMARY ===")
    print(f"Blend SHA256: {blend_sha}")
    for k, a in asset_audits.items():
        print(f"  {k}: faces={a['faces']} tris={a['triangles']} Z={a['height_z_m']}m maxDim={a['max_bbox_dim_m']}m comps={a['connected_components']} closed={a['is_closed_manifold']} open={a['open_boundary_edges']} nm={a['non_manifold_edges']} deg={a['degenerate_faces']} selfInt={a['self_intersection_pairs']}")
    sup_pass = sum(1 for r in contact_audits if r["support_status"] == "PASS")
    print(f"Cliff Assembly True BVH Contacts: {sup_pass}/{len(contact_audits)} PASS")
    for sn, sr in snow_audit["per_mesh"].items():
        print(f"  SNOW {sn}: {sr['status']} samples={sr['total_sample_count']} maxGap={sr['max_hover_gap_m']}m floatArea={sr['floating_area_ratio']*100:.1f}% regions={sr['contiguous_floating_region_count']}")


if __name__ == "__main__":
    main()
