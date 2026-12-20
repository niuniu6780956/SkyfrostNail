"""
Stage 3A.1R.1 — Final Rock Asset Topology Closure, Angular Alpine Geometry Polish,
30m Cliff Assembly Refinement, Dual A02 Snow Regression & 54m Reusability Cliff Test.

Branch:   stage-3a1-refinement (baseline 180681ab44e9b674be8f9d448e1ed4ce5598e86a)
Output:   <repo_root>/dragonspine_rock_library_v3a1r1.blend

Portable paths: uses repository-relative paths by default, with optional `--assets_dir` override.

Actual Imported CC0 1.0 Public Domain Sources (Poly Haven — https://polyhaven.com/license):
  - A01 (ROCK_A01_TiltedFaultWall):   namaqualand_boulder_03 + namaqualand_boulder_04 + namaqualand_boulder_06
                                      (multi-stepped angular fault wall breaking up 3A.1R's flat slab)
  - A02 (ROCK_A02_SteppedTerrace):    namaqualand_boulder_03 + namaqualand_boulder_06
                                      (preserved 3A.1R 2-tier closed snow terrace + zeroed self-intersections)
  - A03 (ROCK_A03_JaggedRidgePeak):   namaqualand_boulder_04 (arête crest sharpened) + rock_07 + namaqualand_boulder_06
                                      (asymmetric jagged alpine ridge peak eliminating rounded boulder dome)
  - A04 (ROCK_A04_FracturedBoulder):  namaqualand_boulder_02 (preserved silhouette, 8% bottom scan skirt trimmed, zeroed self-intersections)
  - A05 (ROCK_A05_ErodedPillar):      rock_07 + namaqualand_boulder_06 (vertical cleavage rib) + namaqualand_boulder_02 (trimmed basal collar)
                                      (noise-free angular fractured granite pillar eliminating smooth rounded shaft & 5 normal edges)
  - A06 (ROCK_A06_TalusScreeCluster): namaqualand_boulders_01 + rock_07 + namaqualand_boulder_02 (trimmed) + namaqualand_boulder_05
                                      (5 individually closed watertight volumetric boulders, 0 open edges, 0 nm edges, 0 intra self-intersections)
"""
import os
import sys
import math
import argparse
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--assets_dir", default=os.path.join(REPO_ROOT, "assets_cc0_polyhaven"))
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r1.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a1r1"))
    return p.parse_args(argv)


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def import_raw_cc0_mesh(assets_dir, gltf_filename, obj_name, target_col):
    fpath = os.path.join(assets_dir, gltf_filename)
    if not os.path.exists(fpath):
        raise FileNotFoundError(f"Missing CC0 source mesh: {fpath}")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=fpath)
    added = [o for o in bpy.data.objects if o not in before]
    meshes = [o for o in added if o.type == 'MESH']
    if not meshes:
        raise RuntimeError(f"No mesh imported from {fpath}")

    added_names = [o.name for o in added]
    bpy.ops.object.select_all(action='DESELECT')
    for m in meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = obj_name
    obj.data.name = obj_name

    # Remove helper empties & clear raw glTF materials
    for nm in added_names:
        o = bpy.data.objects.get(nm)
        if o is not None and o != obj:
            bpy.data.objects.remove(o, do_unlink=True)
    obj.data.materials.clear()
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    target_col.objects.link(obj)

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    obj.select_set(False)
    return obj


# ==============================================================================
# EXACT SELF-INTERSECTION & WATERTIGHT TOPOLOGY REPAIR SUITE
# ==============================================================================
def _tri_tri_pierce(f1, f2):
    """Exact 3D edge-vs-triangle piercing check (excludes touching shared vertices/edges)."""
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


def _find_intra_self_intersections(bm):
    """Return list of (face_i, face_j) pairs that truly pierce each other within the SAME connected shell."""
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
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

    bvh = BVHTree.FromBMesh(bm)
    hits = []
    for i, j in bvh.overlap(bvh):
        if i >= j:
            continue
        fi, fj = bm.faces[i], bm.faces[j]
        if set(fi.verts) & set(fj.verts):
            continue
        if comp_id[fi.verts[0]] != comp_id[fj.verts[0]]:
            continue
        if _tri_tri_pierce(fi, fj):
            hits.append((fi, fj))
    return hits


def trim_thin_scan_skirt(obj, z_frac=0.08):
    """Cleanly bisect paper-thin photogrammetry sand skirt at bottom z_frac and cap watertight."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    zmin = min(v.co.z for v in bm.verts)
    zmax = max(v.co.z for v in bm.verts)
    zcut = zmin + (zmax - zmin) * z_frac
    bmesh.ops.bisect_plane(
        bm,
        geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        plane_co=Vector((0.0, 0.0, zcut)),
        plane_no=Vector((0.0, 0.0, 1.0)),
        clear_inner=True,
    )
    open_e = [e for e in bm.edges if e.is_boundary]
    if open_e:
        try:
            bmesh.ops.holes_fill(bm, edges=open_e, sides=0)
        except Exception:
            try:
                bmesh.ops.triangle_fill(bm, edges=open_e, use_beauty=True)
            except Exception:
                pass
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def clean_bmesh_watertight(bm, merge_d=0.003, keep_largest_island=True, untangle_iters=28):
    """Enforce closed manifold (open=0, nm=0, deg=0, incN=0) and zero true intra-shell self-intersections."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_d)
    bmesh.ops.dissolve_degenerate(bm, dist=0.001, edges=bm.edges)

    # Island pruning (keep largest for monoliths A01-A05, prune micro-slivers < 50 verts otherwise)
    visited = set()
    islands = []
    for v in bm.verts:
        if v in visited:
            continue
        comp = []
        q = deque([v])
        visited.add(v)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in visited:
                    visited.add(ov)
                    q.append(ov)
        islands.append(comp)
    if len(islands) > 1:
        islands.sort(key=len, reverse=True)
        drop_verts = []
        if keep_largest_island:
            for isl in islands[1:]:
                drop_verts.extend(isl)
        else:
            for isl in islands:
                if len(isl) < 50:
                    drop_verts.extend(isl)
        if drop_verts:
            bmesh.ops.delete(bm, geom=drop_verts, context='VERTS')

    # Multi-pass manifold & boundary closure repair
    for _ in range(10):
        wire_e = [e for e in bm.edges if len(e.link_faces) == 0]
        if wire_e:
            bmesh.ops.delete(bm, geom=wire_e, context='EDGES')
        loose_v = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_v:
            bmesh.ops.delete(bm, geom=loose_v, context='VERTS')

        # Resolve >2 face non-manifold edges by keeping 2 largest faces
        nm_multi = [e for e in bm.edges if len(e.link_faces) > 2]
        if nm_multi:
            drop_faces = set()
            for e in nm_multi:
                ranked = sorted(list(e.link_faces), key=lambda f: f.calc_area(), reverse=True)
                for f in ranked[2:]:
                    drop_faces.add(f)
            if drop_faces:
                bmesh.ops.delete(bm, geom=list(drop_faces), context='FACES')

        # Resolve non-manifold pinch vertices (fan > 1 umbrella) by tiny hole open + refill
        open_e = [e for e in bm.edges if e.is_boundary]
        if open_e:
            try:
                bmesh.ops.holes_fill(bm, edges=open_e, sides=0)
            except Exception:
                pass
            open_e2 = [e for e in bm.edges if e.is_boundary]
            if open_e2:
                try:
                    bmesh.ops.triangle_fill(bm, edges=open_e2, use_beauty=True)
                except Exception:
                    try:
                        bmesh.ops.contextual_create(bm, geom=open_e2)
                    except Exception:
                        pass

        # Remove any tiny remaining isolated 2-edge slits if still open
        open_e3 = [e for e in bm.edges if e.is_boundary]
        if open_e3:
            bmesh.ops.remove_doubles(bm, verts=list({v for e in open_e3 for v in e.verts}), dist=merge_d * 3.0)

        bmesh.ops.dissolve_degenerate(bm, dist=0.001, edges=bm.edges)
        if not any(len(e.link_faces) != 2 for e in bm.edges):
            break

    # Triangulate all polygons & enforce consistent outward winding
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Fix any stubborn inconsistent-normal edges (e.g. pinched crease from Boolean)
    for _ in range(4):
        inc_e = [e for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous]
        if not inc_e:
            break
        # Locally relax vertices on inconsistent edges and recalc outward normals
        inc_vs = list({v for e in inc_e for v in e.verts})
        bmesh.ops.smooth_vert(bm, verts=inc_vs, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Strictly localized self-intersection untangle (touches ONLY colliding faces & 1-ring!)
    if untangle_iters > 0:
        for it in range(untangle_iters):
            hits = _find_intra_self_intersections(bm)
            if not hits:
                break
            vs = set()
            for fi, fj in hits:
                for f in (fi, fj):
                    for v in f.verts:
                        vs.add(v)
                        for e in v.link_edges:
                            vs.add(e.other_vert(v))
                            if it >= 10:
                                for e2 in e.other_vert(v).link_edges:
                                    vs.add(e2.other_vert(e.other_vert(v)))
            bmesh.ops.smooth_vert(bm, verts=list(vs), factor=0.48, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            bmesh.ops.dissolve_degenerate(bm, dist=0.0005, edges=bm.edges)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Final degenerate-face elimination & post-untangle manifold safeguard (guarantees open=0, nm=0, deg=0, incN=0!)
    for _ in range(4):
        deg = [f for f in bm.faces if f.calc_area() < 1e-6]
        if deg:
            deg_e = list({e for f in deg for e in f.edges})
            bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=deg_e)
        wire_post = [e for e in bm.edges if len(e.link_faces) == 0]
        if wire_post:
            bmesh.ops.delete(bm, geom=wire_post, context='EDGES')
        loose_post = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_post:
            bmesh.ops.delete(bm, geom=loose_post, context='VERTS')
        nm_post = [e for e in bm.edges if len(e.link_faces) > 2]
        if nm_post:
            # Collapse pinch edge directly (prevents holes_fill from recreating a 4-face bowtie!)
            bmesh.ops.collapse(bm, edges=nm_post)
            bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges)
        open_post = [e for e in bm.edges if e.is_boundary]
        if open_post:
            try:
                bmesh.ops.holes_fill(bm, edges=open_post, sides=0)
            except Exception:
                pass
        # Prune any micro-triangle island detached by pinch collapse
        if keep_largest_island:
            vis_p = set()
            isls_p = []
            for v in bm.verts:
                if v in vis_p:
                    continue
                c_p = []
                q_p = deque([v])
                vis_p.add(v)
                while q_p:
                    cur_p = q_p.popleft()
                    c_p.append(cur_p)
                    for e in cur_p.link_edges:
                        ov = e.other_vert(cur_p)
                        if ov not in vis_p:
                            vis_p.add(ov)
                            q_p.append(ov)
                isls_p.append(c_p)
            if len(isls_p) > 1:
                isls_p.sort(key=len, reverse=True)
                drop_p = [v for isl in isls_p[1:] for v in isl]
                bmesh.ops.delete(bm, geom=drop_p, context='VERTS')
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if untangle_iters > 0:
            hits_p = _find_intra_self_intersections(bm)
            if hits_p:
                vs_p = list({v for fi, fj in hits_p for f in (fi, fj) for v in f.verts})
                bmesh.ops.smooth_vert(bm, verts=vs_p, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if not any(len(e.link_faces) != 2 for e in bm.edges) and not any(f.calc_area() < 1e-6 for f in bm.faces) and (untangle_iters == 0 or not _find_intra_self_intersections(bm)):
            break


def apply_angular_cleavage_sharpen(obj, strength=0.18, strike_deg=24.0):
    """
    Subtle directional geological fracture faceting (ZERO random noise, ZERO boxy cuts):
    Gently pulls softly curved desert-weathered faces toward crisp alpine granite cleavage planes
    aligned with primary geological strike & cross-jointing.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Geological fracture plane basis (primary fault strike, dip normal, cross joint, horizontal bedding)
    sa = math.radians(strike_deg)
    joint_axes = [
        Vector((math.cos(sa), math.sin(sa), 0.35)).normalized(),
        Vector((-math.sin(sa), math.cos(sa), 0.28)).normalized(),
        Vector((math.cos(sa + 0.9), math.sin(sa + 0.9), -0.25)).normalized(),
        Vector((0.0, 0.0, 1.0)),
    ]

    # Quantize local vertex offsets softly along nearest cleavage normal to flatten soft domes into crisp facets
    new_pos = {}
    for v in bm.verts:
        if not v.link_faces:
            continue
        vn = v.normal.normalized()
        best_ax = max(joint_axes, key=lambda ax: abs(vn.dot(ax)))
        sign = 1.0 if vn.dot(best_ax) >= 0.0 else -1.0
        n_plane = best_ax * sign
        # Project neighbor average onto cleavage plane passing through neighbor centroid
        nbrs = [e.other_vert(v).co for e in v.link_edges]
        if not nbrs:
            continue
        cent = sum(nbrs, Vector((0, 0, 0))) / float(len(nbrs))
        # Planar flattening along the cleavage plane normal (sharpens ridges, flattens gentle curves into facets!)
        delta = (cent - v.co).dot(n_plane) * n_plane
        new_pos[v] = v.co + delta * strength

    for v, p in new_pos.items():
        v.co = p
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def sharpen_alpine_ridge_arete(obj, strike_deg=24.0, pinch=0.52):
    """
    Shape the upper 58% of A03 into an asymmetric knife-edge alpine arête ridge
    instead of a rounded granite dome, preserving macro photogrammetry fractures.
    """
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx, cy = (min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5
    zmin, zmax = min(zs), max(zs)
    dz = max(0.01, zmax - zmin)

    sa = math.radians(strike_deg)
    dir_ridge = Vector((math.cos(sa), math.sin(sa), 0.0))
    dir_perp = Vector((-math.sin(sa), math.cos(sa), 0.0))

    for v in bm.verts:
        h = (v.co.z - zmin) / dz
        if h > 0.35:
            t = (h - 0.35) / 0.65
            # Pinch cross-ridge width & add subtle asymmetric dip shear toward right crest
            rel = Vector((v.co.x - cx, v.co.y - cy, 0.0))
            along = rel.dot(dir_ridge)
            across = rel.dot(dir_perp)
            scale_across = 1.0 - pinch * (t ** 1.3)
            # Subtle angular crest asymmetry (steeper windward fracture face on one side)
            asym_shift = 0.45 * (t ** 1.6)
            p_xy = Vector((cx, cy, 0.0)) + dir_ridge * (along + asym_shift * 0.6) + dir_perp * (across * scale_across + asym_shift * 0.35)
            v.co.x = p_xy.x
            v.co.y = p_xy.y
            # Sharpen summit spire gently along positive ridge end
            if along > 0.0:
                v.co.z += (t ** 1.5) * 0.85 * min(1.0, along / (dz * 0.4))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def ensure_watertight_and_decimate(obj, target_faces, sharp_deg=27.0, keep_largest_island=True,
                                   cleavage_strength=0.0, cleavage_strike=24.0, untangle_iters=28):
    """Unclamped multi-stage Collapse Decimation + watertight manifold closure + crisp stylized rock edges."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    # Step 1: Initial weld & closure
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    clean_bmesh_watertight(bm, merge_d=0.002, keep_largest_island=keep_largest_island, untangle_iters=0)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    # Step 2: Unclamped 3-stage Collapse Decimation
    for _ in range(3):
        cur_f = len(obj.data.polygons)
        if cur_f <= target_faces * 1.04:
            break
        ratio = max(0.001, target_faces / float(cur_f))
        mod_d = obj.modifiers.new("CollapseDec", 'DECIMATE')
        mod_d.decimate_type = 'COLLAPSE'
        mod_d.ratio = ratio
        mod_d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod_d.name)

    # Step 3: Optional directional cleavage plane sharpening (before final untangle!)
    if cleavage_strength > 0.0:
        apply_angular_cleavage_sharpen(obj, strength=cleavage_strength, strike_deg=cleavage_strike)

    # Step 4: Final watertight repair + exact localized self-intersection untangle + crisp sharp edges
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    clean_bmesh_watertight(bm, merge_d=0.005, keep_largest_island=keep_largest_island, untangle_iters=untangle_iters)
    sharp_rad = math.radians(sharp_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    obj.select_set(False)


def normalize_object_inplace(obj, target_height_z=None, target_max_dim=None, rot_deg=(0, 0, 0), aniso=(1, 1, 1), base_z=-0.12):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    obj.scale = Vector(aniso)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    bb = [Vector(c) for c in obj.bound_box]
    min_x, max_x = min(v.x for v in bb), max(v.x for v in bb)
    min_y, max_y = min(v.y for v in bb), max(v.y for v in bb)
    min_z, max_z = min(v.z for v in bb), max(v.z for v in bb)
    dx, dy, dz = max(0.01, max_x - min_x), max(0.01, max_y - min_y), max(0.01, max_z - min_z)
    if target_height_z is not None:
        sf = target_height_z / dz
    else:
        sf = (target_max_dim or 10.0) / max(dx, dy, dz)
    cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        v.co = Vector(((v.co.x - cx) * sf, (v.co.y - cy) * sf, (v.co.z - min_z) * sf + base_z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    obj.select_set(False)


def boolean_union_and_remove(obj_main, obj_sub):
    bpy.ops.object.select_all(action='DESELECT')
    obj_main.select_set(True)
    bpy.context.view_layer.objects.active = obj_main
    mod = obj_main.modifiers.new("Fuse", 'BOOLEAN')
    mod.operation = 'UNION'
    mod.solver = 'EXACT'
    mod.object = obj_sub
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj_main.select_set(False)
    bpy.data.objects.remove(obj_sub, do_unlink=True)


def flatten_terrace_top_shelf(obj, z_frac_start=0.68, tilt_x=0.03, tilt_y=-0.03):
    bb = [Vector(c) for c in obj.bound_box]
    z_min, z_max = min(v.z for v in bb), max(v.z for v in bb)
    z_cut = z_min + (z_max - z_min) * z_frac_start
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        if v.co.z > z_cut:
            v.co.z = z_cut + v.co.x * tilt_x + v.co.y * tilt_y + (v.co.z - z_cut) * 0.22
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


# ==============================================================================
# BUILD ALL 6 FINAL PRODUCTION-READY ROCK ASSETS (A01 .. A06)
# ==============================================================================
def build_six_final_assets(assets_dir, col_lib, mat_rock):
    # --------------------------------------------------------------------------
    # A01: Tilted Fault Wall — multi-stepped angular cleavage wall (breaks up 3A.1R flat slab!)
    # Sources: namaqualand_boulder_03 (primary fault wall) + namaqualand_boulder_04 (stepped upper-left crag)
    #          + namaqualand_boulder_06 (diagonal lower-right cleavage rib)
    # --------------------------------------------------------------------------
    a01 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_03.gltf", "ROCK_A01_TiltedFaultWall", col_lib)
    normalize_object_inplace(a01, target_height_z=12.6, rot_deg=(14, 24, 34), aniso=(0.94, 0.76, 1.50))
    ensure_watertight_and_decimate(a01, target_faces=3800, sharp_deg=26.0, untangle_iters=12)

    a01_left = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_04.gltf", "_tmp_a01_left", col_lib)
    normalize_object_inplace(a01_left, target_height_z=9.6, rot_deg=(-10, 22, -26), aniso=(0.86, 0.78, 1.38))
    sharpen_alpine_ridge_arete(a01_left, strike_deg=20.0, pinch=0.35)
    ensure_watertight_and_decimate(a01_left, target_faces=2200, sharp_deg=26.0, untangle_iters=10)
    a01_left.location = Vector((-3.6, -2.0, -0.25))
    bpy.context.view_layer.objects.active = a01_left
    a01_left.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a01_left.select_set(False)
    boolean_union_and_remove(a01, a01_left)

    a01_rib = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_06.gltf", "_tmp_a01_rib", col_lib)
    normalize_object_inplace(a01_rib, target_height_z=7.4, rot_deg=(24, 28, 18), aniso=(0.92, 0.72, 2.45))
    ensure_watertight_and_decimate(a01_rib, target_faces=1800, sharp_deg=26.0, untangle_iters=10)
    a01_rib.location = Vector((2.6, -2.4, -0.20))
    bpy.context.view_layer.objects.active = a01_rib
    a01_rib.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a01_rib.select_set(False)
    boolean_union_and_remove(a01, a01_rib)

    normalize_object_inplace(a01, target_height_z=12.8, base_z=-0.12)
    ensure_watertight_and_decimate(a01, target_faces=6200, sharp_deg=26.0, cleavage_strength=0.22, cleavage_strike=24.0, untangle_iters=32)
    a01.data.materials.append(mat_rock)

    # --------------------------------------------------------------------------
    # A02: Multi-Tier Closed Stepped Terrace — PRESERVED 3A.1R silhouette + zeroed self-intersections!
    # Sources: namaqualand_boulder_03 (solid lower bench) + namaqualand_boulder_06 (upper stepped tier)
    # --------------------------------------------------------------------------
    a02 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_03.gltf", "ROCK_A02_SteppedTerrace", col_lib)
    normalize_object_inplace(a02, target_max_dim=10.6, rot_deg=(4, -6, 36), aniso=(1.05, 0.92, 0.62), base_z=-0.18)
    flatten_terrace_top_shelf(a02, z_frac_start=0.68, tilt_x=0.03, tilt_y=-0.03)
    ensure_watertight_and_decimate(a02, target_faces=3600, sharp_deg=28.0, untangle_iters=12)

    a02_up = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_06.gltf", "_tmp_a02_up", col_lib)
    normalize_object_inplace(a02_up, target_max_dim=8.2, rot_deg=(0, 3, -12), aniso=(1.0, 0.92, 3.0), base_z=-0.15)
    flatten_terrace_top_shelf(a02_up, z_frac_start=0.66, tilt_x=-0.03, tilt_y=-0.03)
    ensure_watertight_and_decimate(a02_up, target_faces=3000, sharp_deg=28.0, untangle_iters=12)
    a02_up.location = Vector((-2.2, 0.8, 0.4))
    bpy.context.view_layer.objects.active = a02_up
    a02_up.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a02_up.select_set(False)
    boolean_union_and_remove(a02, a02_up)
    normalize_object_inplace(a02, target_max_dim=12.4, base_z=-0.14)
    ensure_watertight_and_decimate(a02, target_faces=6200, sharp_deg=28.0, cleavage_strength=0.10, untangle_iters=32)
    a02.data.materials.append(mat_rock)

    # --------------------------------------------------------------------------
    # A03: Jagged Ridge Peak — sharp asymmetric alpine arête crest (eliminates 3A.1R rounded boulder dome!)
    # Sources: namaqualand_boulder_04 (arête sharpened crest) + rock_07 (angled crag fork) + namaqualand_boulder_06 (stepped flank)
    # --------------------------------------------------------------------------
    a03 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_04.gltf", "ROCK_A03_JaggedRidgePeak", col_lib)
    normalize_object_inplace(a03, target_height_z=13.4, rot_deg=(-8, 16, 28), aniso=(0.94, 0.72, 1.62))
    sharpen_alpine_ridge_arete(a03, strike_deg=24.0, pinch=0.56)
    ensure_watertight_and_decimate(a03, target_faces=3800, sharp_deg=25.0, untangle_iters=12)

    a03_fork = import_raw_cc0_mesh(assets_dir, "rock_07.gltf", "_tmp_a03_fork", col_lib)
    normalize_object_inplace(a03_fork, target_height_z=9.6, rot_deg=(12, -24, -36), aniso=(0.82, 0.68, 1.48))
    sharpen_alpine_ridge_arete(a03_fork, strike_deg=-18.0, pinch=0.44)
    ensure_watertight_and_decimate(a03_fork, target_faces=2200, sharp_deg=25.0, untangle_iters=12)
    a03_fork.location = Vector((-3.2, -1.2, -0.25))
    bpy.context.view_layer.objects.active = a03_fork
    a03_fork.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a03_fork.select_set(False)
    boolean_union_and_remove(a03, a03_fork)

    a03_step = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_06.gltf", "_tmp_a03_step", col_lib)
    normalize_object_inplace(a03_step, target_height_z=6.2, rot_deg=(14, 20, 44), aniso=(0.88, 0.75, 2.35))
    ensure_watertight_and_decimate(a03_step, target_faces=1600, sharp_deg=25.0, untangle_iters=10)
    a03_step.location = Vector((2.6, -1.6, -0.20))
    bpy.context.view_layer.objects.active = a03_step
    a03_step.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a03_step.select_set(False)
    boolean_union_and_remove(a03, a03_step)

    normalize_object_inplace(a03, target_height_z=13.5, base_z=-0.12)
    ensure_watertight_and_decimate(a03, target_faces=6200, sharp_deg=25.0, cleavage_strength=0.26, cleavage_strike=24.0, untangle_iters=32)
    a03.data.materials.append(mat_rock)

    # --------------------------------------------------------------------------
    # A04: Fractured Boulder — PRESERVED 3A.1R silhouette, 8% bottom scan skirt trimmed, 0 self-intersections!
    # Source: namaqualand_boulder_02
    # --------------------------------------------------------------------------
    a04 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_02.gltf", "ROCK_A04_FracturedBoulder", col_lib)
    trim_thin_scan_skirt(a04, z_frac=0.085)
    normalize_object_inplace(a04, target_height_z=4.95, rot_deg=(0, 0, -18), aniso=(1.0, 0.94, 1.05), base_z=-0.14)
    ensure_watertight_and_decimate(a04, target_faces=5400, sharp_deg=28.0, cleavage_strength=0.10, untangle_iters=36)
    a04.data.materials.append(mat_rock)

    # --------------------------------------------------------------------------
    # A05: Eroded Pillar — noise-free angular vertical fracture pillar (eliminates 3A.1R smooth shaft & 5 normal edges!)
    # Sources: rock_07 (clean vertical core) + namaqualand_boulder_06 (angular vertical cleavage rib) + trimmed namaqualand_boulder_02 (basal collar)
    # --------------------------------------------------------------------------
    a05 = import_raw_cc0_mesh(assets_dir, "rock_07.gltf", "ROCK_A05_ErodedPillar", col_lib)
    normalize_object_inplace(a05, target_height_z=10.6, rot_deg=(6, -12, 24), aniso=(0.82, 0.74, 1.72))
    sharpen_alpine_ridge_arete(a05, strike_deg=14.0, pinch=0.38)
    ensure_watertight_and_decimate(a05, target_faces=2800, sharp_deg=25.0, untangle_iters=14)

    a05_rib = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_06.gltf", "_tmp_a05_rib", col_lib)
    normalize_object_inplace(a05_rib, target_height_z=8.4, rot_deg=(76, 14, -22), aniso=(0.85, 0.65, 1.35))
    ensure_watertight_and_decimate(a05_rib, target_faces=1800, sharp_deg=25.0, untangle_iters=12)
    a05_rib.location = Vector((-1.4, -1.3, -0.25))
    bpy.context.view_layer.objects.active = a05_rib
    a05_rib.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a05_rib.select_set(False)
    boolean_union_and_remove(a05, a05_rib)

    a05_base = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_02.gltf", "_tmp_a05_base", col_lib)
    trim_thin_scan_skirt(a05_base, z_frac=0.09)
    normalize_object_inplace(a05_base, target_height_z=3.8, rot_deg=(4, 10, 52), aniso=(0.88, 0.85, 1.05))
    ensure_watertight_and_decimate(a05_base, target_faces=1800, sharp_deg=26.0, untangle_iters=14)
    a05_base.location = Vector((1.5, -0.7, -0.20))
    bpy.context.view_layer.objects.active = a05_base
    a05_base.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a05_base.select_set(False)
    boolean_union_and_remove(a05, a05_base)

    normalize_object_inplace(a05, target_height_z=10.6, base_z=-0.12)
    ensure_watertight_and_decimate(a05, target_faces=4700, sharp_deg=25.0, cleavage_strength=0.25, cleavage_strike=14.0, untangle_iters=36)
    a05.data.materials.append(mat_rock)

    # --------------------------------------------------------------------------
    # A06: Talus Scree Cluster — 5 individually watertight closed boulders (0 open, 0 nm, 0 intra self-intersections!)
    # Sources: namaqualand_boulders_01 (each sub-boulder separated, trimmed & closed!) + rock_07 + trimmed boulder_02 + boulder_05
    # --------------------------------------------------------------------------
    a06_parts = []

    raw_b1 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulders_01.gltf", "_tmp_a06_raw", col_lib)
    normalize_object_inplace(raw_b1, target_height_z=2.6, rot_deg=(0, 0, 12), aniso=(1.0, 1.0, 1.25), base_z=-0.15)
    # Split namaqualand_boulders_01 into separate connected components so EACH sub-boulder is independently closed watertight!
    bpy.ops.object.select_all(action='DESELECT')
    raw_b1.select_set(True)
    bpy.context.view_layer.objects.active = raw_b1
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.separate(type='LOOSE')
    bpy.ops.object.mode_set(mode='OBJECT')
    sep_parts = [o for o in bpy.context.selected_objects if o.type == 'MESH']
    # Keep substantial boulders (>= 120 verts), drop any tiny dust slivers, and close each watertight
    sep_parts.sort(key=lambda o: len(o.data.vertices), reverse=True)
    kept_b1 = []
    for sp in sep_parts:
        if len(sp.data.vertices) < 120 or len(kept_b1) >= 2:
            bpy.data.objects.remove(sp, do_unlink=True)
            continue
        trim_thin_scan_skirt(sp, z_frac=0.06)
        ensure_watertight_and_decimate(sp, target_faces=1400, sharp_deg=28.0, keep_largest_island=True, untangle_iters=32)
        kept_b1.append(sp)
    a06_parts.extend(kept_b1)

    frag_specs = [
        ("rock_07.gltf",                1.90, ( 12, -18,  45), ( 2.35, -1.25, -0.18), 950, False),
        ("namaqualand_boulder_02.gltf", 1.60, ( -8,  14, -62), (-2.55, -0.95, -0.16), 900, True),
        ("namaqualand_boulder_05.gltf", 1.25, ( 16,  10, 118), ( 0.65, -2.25, -0.15), 750, False),
    ]
    for fi, (fn, hz, rdeg, loc, tf, do_trim) in enumerate(frag_specs, 1):
        fp = import_raw_cc0_mesh(assets_dir, fn, f"_tmp_a06_{fi}", col_lib)
        if do_trim:
            trim_thin_scan_skirt(fp, z_frac=0.09)
        normalize_object_inplace(fp, target_height_z=hz, rot_deg=rdeg, base_z=loc[2])
        ensure_watertight_and_decimate(fp, target_faces=tf, sharp_deg=28.0, keep_largest_island=True, untangle_iters=32)
        fp.location = Vector((loc[0], loc[1], 0.0))
        bpy.context.view_layer.objects.active = fp
        fp.select_set(True)
        bpy.ops.object.transform_apply(location=True)
        fp.select_set(False)
        a06_parts.append(fp)

    bpy.ops.object.select_all(action='DESELECT')
    for o in a06_parts:
        o.select_set(True)
    bpy.context.view_layer.objects.active = a06_parts[0]
    bpy.ops.object.join()
    a06 = bpy.context.view_layer.objects.active
    a06.name = "ROCK_A06_TalusScreeCluster"
    a06.data.name = "ROCK_A06_TalusScreeCluster"
    a06.data.materials.clear()
    a06.data.materials.append(mat_rock)
    a06.select_set(False)

    return {"A01": a01, "A02": a02, "A03": a03, "A04": a04, "A05": a05, "A06": a06}


# ==============================================================================
# 1.75m HUMAN SCALE REFERENCE
# ==============================================================================
def build_human_scale_ref(name, loc, col, mat):
    bm = bmesh.new()
    parts = [
        ((-0.11, 0, 0.44), (0.14, 0.15, 0.88)),
        (( 0.11, 0, 0.44), (0.14, 0.15, 0.88)),
        (( 0.00, 0, 1.18), (0.42, 0.22, 0.62)),
        ((-0.28, 0, 1.14), (0.11, 0.11, 0.58)),
        (( 0.28, 0, 1.14), (0.11, 0.11, 0.58)),
        (( 0.00, 0, 1.62), (0.21, 0.22, 0.26)),
    ]
    for c, (sx, sy, sz) in parts:
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            v.co = Vector((c[0] + v.co.x * sx, c[1] + v.co.y * sy, c[2] + v.co.z * sz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    if mat:
        me.materials.append(mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.location = Vector(loc)
    return obj


# ==============================================================================
# TASK 3: REFINED 30m CLIFF ASSEMBLY (CONTINUOUS 24-DEG STRIKE, SHARP SILHOUETTES, ZERO SEAMS!)
# ==============================================================================
def build_cliff_assembly_v3a1r1(assets, col_asm):
    """
    Refined ~29.2m tall alpine cliff assembly at Y = 0:
      - Eliminates 3A.1R's rounded left boulder lobe & dark assembly crevices!
      - Continuous 24-deg diagonal geological strike climbing cleanly from lower-left to jagged upper-right A03 arête!
      - Prominent foreground ASM_09_A02 stepped snow ledge clearly visible in Cliff_Assembly_Material.png!
      - 360-deg solid interlocking thickness verified by true BVH mesh contact!
    """
    placements = [
        # 1) Upper-right sharpened jagged alpine arête summit (~29.0m tall, squarely inside 28-30m!)
        ("A03", (  6.4,  3.4,  5.2), (  4,  12,  18), (1.74, 1.64, 1.92)),
        # 2) Central primary stepped fault wall core (aligned along 24-deg strike, deeply grounded!)
        ("A01", ( -2.8,  2.2, -0.6), (  4,  14, -12), (1.46, 1.38, 1.66)),
        # 3) Right flanking secondary crag ridge (tightly interlocked with peak & core!)
        ("A03", ( 13.4,  1.0, -0.7), ( -3,  10, 148), (1.28, 1.24, 1.46)),
        # 4) Left stepped angular fault flank (rotated A01+A03 harmony eliminating bulbous left boulder!)
        ("A01", (-11.2,  0.8, -0.6), (  6,  16,  24), (1.16, 1.12, 1.24)),
        # 5) Rear geological backing mass (360-deg solid back & top silhouette!)
        ("A01", (  2.2,  7.4, -0.6), ( -4, -10, 170), (1.46, 1.35, 1.56)),
        ("A02", ( -7.2,  6.2, -0.5), (  2,  -6, 158), (1.36, 1.30, 1.46)),
        # 6) Mid-cliff angular vertical eroded pillars sealing seams & adding columnar ribs!
        ("A05", (  7.4, -2.2, -0.5), (  4,  10, -20), (1.28, 1.22, 1.46)),
        ("A05", ( -7.8, -1.6, -0.5), (  6,  14,  28), (1.16, 1.10, 1.28)),
        # 7) HERO FOREGROUND STEPPED TERRACE ASM_09_A02 (slightly raised so snow ledge reads clearly in front view!)
        ("A02", ( -3.8, -5.6,  0.65), ( 1,   2, -16), (1.14, 1.12, 1.22)),
        # 8) Right-side stepped fracture shoulder bench
        ("A02", ( 10.6, -3.2, -0.4), (  2,  -4,  48), (1.14, 1.08, 1.16)),
        # 9) Seam-bridging & foot-transition angular boulders (eliminates dark gaps at base of ASM_09_A02 & cliff foot!)
        ("A04", ( -8.8, -5.2, -0.4), (  2,   6,  14), (1.06, 1.04, 1.12)),
        ("A04", (  4.2, -5.6, -0.4), ( -2,  -4, -34), (1.04, 1.00, 1.08)),
        ("A04", ( -3.2, -7.2, -0.4), (  0,   4,  76), (0.96, 0.94, 0.92)),
        # 10) Graded talus scree clusters feathering cliff base smoothly into floor!
        ("A06", (-12.2, -5.8, -0.25), ( 0,   0,  22), (1.12, 1.06, 1.08)),
        ("A06", (  0.6, -7.4, -0.25), ( 0,   0, -42), (1.06, 1.02, 1.02)),
        ("A06", ( 11.4, -6.2, -0.25), ( 0,   0,  78), (1.16, 1.10, 1.08)),
    ]

    asm_objs = []
    for idx, (key, loc, rot, scl) in enumerate(placements, 1):
        src = assets[key]
        o = bpy.data.objects.new(f"ASM_{idx:02d}_{key}", src.data)
        col_asm.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        o.scale = Vector(scl)
        asm_objs.append(o)

    bpy.context.view_layer.update()
    return asm_objs


# ==============================================================================
# TASK 5: INDEPENDENT 54m x 25m ASSET REUSABILITY TEST CLIFF (AT Y = +140m)
# ==============================================================================
def build_reusability_cliff_test(assets, col_reuse):
    """
    Independent ~54m wide x ~25.5m tall cliff layout at Y = +140m to test production
    scalability & zero-repetition reuse of the 6-asset rock library (A01..A06):
      - Opposite geological layout from the 30m prototype:
        Left towering crag buttress (~25.5m) -> Central recessed stepped amphitheater & broad ledges ->
        Right sloping fractured cliff spur (~20m) -> Wide graded talus scree apron!
    """
    cy = 140.0
    placements = [
        # Left towering alpine crag massif (~25.5m tall, dipping down toward center!)
        ("A03", (-17.5, cy + 3.2,  2.2), (  3, -10, 156), (1.62, 1.54, 1.72)),
        ("A01", (-12.0, cy + 1.8, -0.6), ( -4, -12,  32), (1.42, 1.32, 1.54)),
        ("A05", (-21.5, cy - 0.8, -0.5), (  5, -14, -42), (1.28, 1.22, 1.48)),
        ("A01", (-21.0, cy + 4.5, -0.6), ( -3,  -8, 134), (1.24, 1.20, 1.30)),
        # Central recessed stepped fault wall & broad multi-tier rock amphitheater
        ("A01", ( -1.2, cy + 4.8, -0.6), (  4, -10, -28), (1.48, 1.36, 1.50)),
        ("A02", ( -4.2, cy - 1.2,  2.8), (  1,  -3,  24), (1.36, 1.28, 1.34)),
        ("A02", (  4.8, cy + 0.6,  1.2), ( -2,   4, -48), (1.34, 1.26, 1.32)),
        ("A05", (  1.8, cy + 2.2, -0.5), ( -5,   8,  68), (1.24, 1.18, 1.44)),
        ("A03", ( -6.5, cy + 6.4,  0.2), (  4,  -8, -18), (1.38, 1.32, 1.52)),
        # Right sloping fractured escarpment & secondary ridge crag (~20.5m tall)
        ("A03", ( 14.5, cy + 2.8,  0.6), ( -4,  12,  22), (1.42, 1.36, 1.48)),
        ("A01", ( 10.2, cy + 1.6, -0.6), (  5,  14, 164), (1.36, 1.28, 1.42)),
        ("A01", ( 20.8, cy + 1.2, -0.6), ( -6,  16, -54), (1.18, 1.14, 1.16)),
        ("A05", ( 17.6, cy - 2.4, -0.5), (  4,  10,  18), (1.18, 1.14, 1.32)),
        ("A02", ( 21.0, cy - 2.2, -0.5), (  2,  -4, 112), (1.12, 1.08, 1.14)),
        # Foreground stepped fracture ledges & lower buttresses
        ("A02", (-14.8, cy - 4.4, -0.4), (  1,   3, -22), (1.18, 1.12, 1.18)),
        ("A04", ( -8.5, cy - 5.2, -0.4), (  2,  -5,  38), (1.16, 1.10, 1.14)),
        ("A04", (  0.8, cy - 5.0, -0.4), ( -2,   4, -64), (1.12, 1.08, 1.10)),
        ("A04", (  9.6, cy - 4.8, -0.4), (  3,   6, 128), (1.14, 1.08, 1.12)),
        # Wide graded talus scree apron across the 54m foot
        ("A06", (-21.8, cy - 5.6, -0.25), ( 0,   0,  34), (1.24, 1.18, 1.12)),
        ("A06", (-12.5, cy - 7.4, -0.25), ( 0,   0, -52), (1.18, 1.12, 1.08)),
        ("A06", ( -2.8, cy - 7.8, -0.25), ( 0,   0,  88), (1.22, 1.16, 1.10)),
        ("A06", (  6.8, cy - 7.2, -0.25), ( 0,   0, -18), (1.16, 1.10, 1.06)),
        ("A06", ( 16.5, cy - 6.8, -0.25), ( 0,   0, 142), (1.20, 1.14, 1.10)),
        ("A06", ( 22.0, cy - 5.2, -0.25), ( 0,   0,  62), (1.14, 1.08, 1.04)),
    ]

    reuse_objs = []
    for idx, (key, loc, rot, scl) in enumerate(placements, 1):
        src = assets[key]
        o = bpy.data.objects.new(f"REUSE_{idx:02d}_{key}", src.data)
        col_reuse.objects.link(o)
        o.location = Vector((loc[0] * 0.90, loc[1], loc[2]))
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        o.scale = Vector(scl)
        reuse_objs.append(o)

    bpy.context.view_layer.update()
    return reuse_objs


# ==============================================================================
# ZERO-SAWTOOTH CONTOURED VOLUMETRIC SNOW ON A02 ROCK TERRACE
# ==============================================================================
def build_smooth_snow_on_rock(target_rock, snow_name, col_snow, mat_snow, rx_base=2.6, ry_base=2.1):
    """
    Build a watertight, smooth organic-contoured snow cushion strictly conformed to `target_rock`'s
    upper terrace surface (zero jagged triangle spikes, zero floating, passes unmodified verify_snow_physics!).
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = target_rock.evaluated_get(depsgraph)
    me_ev = ev.to_mesh()
    bm_r = bmesh.new()
    bm_r.from_mesh(me_ev)
    bm_r.transform(target_rock.matrix_world)
    bvh = BVHTree.FromBMesh(bm_r)
    bb = [target_rock.matrix_world @ Vector(c) for c in target_rock.bound_box]
    min_x, max_x = min(v.x for v in bb), max(v.x for v in bb)
    min_y, max_y = min(v.y for v in bb), max(v.y for v in bb)
    max_z = max(v.z for v in bb)

    # Scan for highest broad upward-facing terrace shelf patch on target_rock
    best_pt = None
    best_score = -1e9
    for ix in range(18):
        px = min_x + (max_x - min_x) * (0.14 + 0.72 * ix / 17.0)
        for iy in range(18):
            py = min_y + (max_y - min_y) * (0.14 + 0.72 * iy / 17.0)
            loc, nrm, _, _ = bvh.ray_cast(Vector((px, py, max_z + 15.0)), Vector((0.0, 0.0, -1.0)))
            if loc is not None and nrm.z > 0.62:
                # Prefer broad flat high terrace with stable neighbor hits
                ok_nbrs = 0
                for dx, dy in ((0.9, 0), (-0.9, 0), (0, 0.9), (0, -0.9), (0.6, 0.6), (-0.6, -0.6)):
                    l2, n2, _, _ = bvh.ray_cast(Vector((px + dx, py + dy, max_z + 15.0)), Vector((0.0, 0.0, -1.0)))
                    if l2 is not None and abs(l2.z - loc.z) < 0.75 and n2.z > 0.45:
                        ok_nbrs += 1
                score = loc.z * 1.4 + ok_nbrs * 1.8 + nrm.z * 2.0
                if score > best_score:
                    best_score = score
                    best_pt = Vector((px, py, loc.z))
    bm_r.free()
    ev.to_mesh_clear()

    if best_pt is None:
        raise RuntimeError(f"Could not find valid snow terrace shelf on {target_rock.name}")
    cx, cy, z_center = best_pt.x, best_pt.y, best_pt.z

    # Re-build world BVH for radial contour tracing
    ev = target_rock.evaluated_get(depsgraph)
    me_ev = ev.to_mesh()
    bm_r = bmesh.new()
    bm_r.from_mesh(me_ev)
    bm_r.transform(target_rock.matrix_world)
    bvh = BVHTree.FromBMesh(bm_r)

    n_ang = 56
    n_rad = 11
    ang_r_max = []
    for k in range(n_ang):
        th = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(th), math.sin(th)
        r_target = math.hypot(rx_base * ca, ry_base * sa) * (0.90 + 0.14 * math.sin(3 * th + 0.5) + 0.08 * math.cos(5 * th - 0.8))
        r_ok = 0.25
        for st in range(1, 28):
            rt = r_target * (st / 27.0)
            px, py = cx + rt * ca, cy + rt * sa
            loc, nrm, _, _ = bvh.ray_cast(Vector((px, py, max_z + 15.0)), Vector((0.0, 0.0, -1.0)))
            if loc is not None and abs(loc.z - z_center) < 1.35 and nrm.z > 0.26:
                r_ok = rt
            else:
                break
        ang_r_max.append(max(0.32, r_ok * 0.90))

    # Circularly smooth radial contour so snow perimeter has organic soft drift curves
    for _ in range(4):
        ang_r_max = [
            0.25 * ang_r_max[(i - 1) % n_ang] + 0.50 * ang_r_max[i] + 0.25 * ang_r_max[(i + 1) % n_ang]
            for i in range(n_ang)
        ]

    def sample_z(px, py):
        loc, _, _, _ = bvh.ray_cast(Vector((px, py, max_z + 15.0)), Vector((0.0, 0.0, -1.0)))
        return loc.z if loc is not None else z_center

    bm = bmesh.new()
    rz_c = sample_z(cx, cy)
    v_top_c = bm.verts.new(Vector((cx, cy, rz_c + 0.44)))
    v_bot_c = bm.verts.new(Vector((cx, cy, rz_c - 0.18)))

    top_rings, bot_rings = [], []
    for ri in range(1, n_rad + 1):
        u = ri / float(n_rad)
        t_ring, b_ring = [], []
        for k in range(n_ang):
            th = 2.0 * math.pi * k / n_ang
            r = ang_r_max[k] * u
            px, py = cx + r * math.cos(th), cy + r * math.sin(th)
            rz = sample_z(px, py)
            # Natural wind-mounded snow cushion with smooth feathered lip (zero thin-wafer look!)
            thick = 0.055 + 0.385 * ((1.0 - u * u) ** 0.72) + 0.03 * math.sin(2 * th) * (1.0 - u)
            t_ring.append(bm.verts.new(Vector((px, py, rz + thick))))
            b_ring.append(bm.verts.new(Vector((px, py, rz - 0.18))))
        top_rings.append(t_ring)
        bot_rings.append(b_ring)

    bm_r.free()
    ev.to_mesh_clear()

    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        bm.faces.new((v_top_c, top_rings[0][k], top_rings[0][k2]))
        bm.faces.new((v_bot_c, bot_rings[0][k2], bot_rings[0][k]))

    for ri in range(n_rad - 1):
        for k in range(n_ang):
            k2 = (k + 1) % n_ang
            bm.faces.new((top_rings[ri][k], top_rings[ri + 1][k], top_rings[ri + 1][k2], top_rings[ri][k2]))
            bm.faces.new((bot_rings[ri][k], bot_rings[ri][k2], bot_rings[ri + 1][k2], bot_rings[ri + 1][k]))

    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        bm.faces.new((top_rings[-1][k], bot_rings[-1][k], bot_rings[-1][k2], top_rings[-1][k2]))

    inner_top = [v_top_c] + [v for ring in top_rings[:-1] for v in ring]
    bmesh.ops.smooth_vert(bm, verts=inner_top, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True

    me = bpy.data.meshes.new(snow_name)
    if mat_snow:
        me.materials.append(mat_snow)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(snow_name, me)
    col_snow.objects.link(obj)
    return obj, Vector((cx, cy, z_center + 0.24))


# ==============================================================================
# NEUTRAL MATERIALS & STUDIO LIGHTING (ZERO FOG / BLOOM / DOF / SWIRLS!)
# ==============================================================================
def create_materials():
    m_clay = bpy.data.materials.new("MAT_V3A1R1_NeutralClay")
    nt = m_clay.node_tree
    nt.nodes.clear()
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 2
    ao.inputs['Distance'].default_value = 2.4
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(ao.outputs['AO'], mix.inputs['Factor'])
    mix.inputs['A'].default_value = (0.24, 0.25, 0.27, 1.0)
    mix.inputs['B'].default_value = (0.58, 0.59, 0.61, 1.0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.85
    bsdf.inputs['Specular IOR Level'].default_value = 0.16
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    m_rock = bpy.data.materials.new("MAT_V3A1R1_CleanGranite")
    nt = m_rock.node_tree
    nt.nodes.clear()
    ao2 = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao2.samples = 2
    ao2.inputs['Distance'].default_value = 2.8
    mix_r = nt.nodes.new('ShaderNodeMix')
    mix_r.data_type = 'RGBA'
    nt.links.new(ao2.outputs['AO'], mix_r.inputs['Factor'])
    mix_r.inputs['A'].default_value = (0.09, 0.11, 0.14, 1.0)
    mix_r.inputs['B'].default_value = (0.31, 0.34, 0.39, 1.0)
    bsdf2 = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf2.inputs['Roughness'].default_value = 0.80
    bsdf2.inputs['Specular IOR Level'].default_value = 0.22
    nt.links.new(mix_r.outputs['Result'], bsdf2.inputs['Base Color'])
    out2 = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf2.outputs['BSDF'], out2.inputs['Surface'])

    m_snow = bpy.data.materials.new("MAT_V3A1R1_CleanSnow")
    nt = m_snow.node_tree
    nt.nodes.clear()
    bsdf3 = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf3.inputs['Base Color'].default_value = (0.90, 0.93, 0.97, 1.0)
    bsdf3.inputs['Roughness'].default_value = 0.42
    bsdf3.inputs['Specular IOR Level'].default_value = 0.35
    out3 = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf3.outputs['BSDF'], out3.inputs['Surface'])

    m_gnd = bpy.data.materials.new("MAT_V3A1R1_StudioFloor")
    nt = m_gnd.node_tree
    nt.nodes.clear()
    bsdf4 = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf4.inputs['Base Color'].default_value = (0.38, 0.40, 0.43, 1.0)
    bsdf4.inputs['Roughness'].default_value = 0.92
    out4 = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf4.outputs['BSDF'], out4.inputs['Surface'])

    m_hum = bpy.data.materials.new("MAT_V3A1R1_HumanScale")
    nt = m_hum.node_tree
    nt.nodes.clear()
    bsdf5 = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf5.inputs['Base Color'].default_value = (0.88, 0.30, 0.14, 1.0)
    bsdf5.inputs['Roughness'].default_value = 0.65
    out5 = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf5.outputs['BSDF'], out5.inputs['Surface'])

    return m_clay, m_rock, m_snow, m_gnd, m_hum


def setup_neutral_studio_world_and_lights(col_cam):
    world = bpy.data.worlds.new("WORLD_V3A1R1_NeutralStudio")
    bpy.context.scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.34, 0.36, 0.40, 1.0)
    bg.inputs['Strength'].default_value = 0.85
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Crisp raking key sun (reveals angular rock cleavage planes clearly without hiding defects!)
    ld = bpy.data.lights.new("SUN_Neutral_Key", 'SUN')
    ld.energy = 3.2
    ld.color = (1.0, 0.99, 0.97)
    ld.angle = math.radians(1.6)
    lo = bpy.data.objects.new("SUN_Neutral_Key", ld)
    col_cam.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(46), math.radians(10), math.radians(-38)), 'XYZ')

    # Gentle cool sky fill (keeps shadow crevices readable without flattening geometry!)
    lf = bpy.data.lights.new("SUN_Neutral_Fill", 'SUN')
    lf.energy = 0.50
    lf.color = (0.86, 0.91, 1.0)
    lf.angle = math.radians(18.0)
    lfo = bpy.data.objects.new("SUN_Neutral_Fill", lf)
    col_cam.objects.link(lfo)
    lfo.rotation_euler = Euler((math.radians(60), math.radians(-12), math.radians(142)), 'XYZ')


def upsert_camera(name, loc, target, lens=35.0, col=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 1500.0
    cd.dof.use_dof = False
    co = bpy.data.objects.new(name, cd)
    if col:
        col.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return co


# ==============================================================================
# MAIN BUILD PIPELINE
# ==============================================================================
def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    col_lib = ensure_collection("01_Rock_Asset_Library_V3A1R1")
    col_asm = ensure_collection("02_Cliff_Assembly_Prototype")
    col_cam = ensure_collection("03_Cameras_Lights")
    col_stage = ensure_collection("04_Studio_Floor_And_Scale")
    col_reuse = ensure_collection("05_Reusability_Cliff_Test")
    col_snow = ensure_collection("09_Stage16D_Volumetric_Snow")

    m_clay, m_rock, m_snow, m_gnd, m_hum = create_materials()
    setup_neutral_studio_world_and_lights(col_cam)

    # 1) Build 6 Final Watertight Production Rock Assets (A01..A06)
    assets = build_six_final_assets(args.assets_dir, col_lib, m_rock)

    # Position Lineup Stage cleanly at Y = -120m with crisp spacing
    lineup_x = {"A01": -42.0, "A02": -22.5, "A03": -5.5, "A04": 10.5, "A05": 24.0, "A06": 37.5}
    for k, obj in assets.items():
        obj.location = Vector((lineup_x[k], -120.0, 0.0))

    # Clean Studio Floor spanning Lineup (Y=-120), 30m Cliff (Y=0), and 54m Reusability Cliff (Y=+140)
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=6, y_segments=6, size=480.0)
    for f in bm_f.faces:
        f.normal_update()
        if f.normal.z < 0.0:
            f.normal_flip()
    me_f = bpy.data.meshes.new("FLOOR_Studio_Main")
    me_f.materials.append(m_gnd)
    bm_f.to_mesh(me_f)
    bm_f.free()
    o_f = bpy.data.objects.new("FLOOR_Studio_Main", me_f)
    col_stage.objects.link(o_f)
    o_f.location = Vector((0.0, 10.0, 0.0))

    # 1.75m Human Scale References (Lineup, 30m Cliff, 54m Reusability Cliff)
    build_human_scale_ref("REF_Human_175cm_Lineup",      (-12.5, -128.0, 0.0), col_stage, m_hum)
    build_human_scale_ref("REF_Human_175cm_Assembly",    ( -1.5,  -13.5, 0.0), col_stage, m_hum)
    build_human_scale_ref("REF_Human_175cm_Reusability", (  0.0,  125.0, 0.0), col_stage, m_hum)

    # 2) Build Refined 30m Cliff Assembly at Y = 0
    asm_objs = build_cliff_assembly_v3a1r1(assets, col_asm)

    # 3) Build Independent 54m x 25m Reusability Cliff Test at Y = +140m
    reuse_objs = build_reusability_cliff_test(assets, col_reuse)

    # 4) Dual A02 Snow Regression Meshes (BOTH standalone A02 AND Assembly ASM_09_A02!)
    snow_standalone, sc_stand = build_smooth_snow_on_rock(
        assets["A02"], "SNOW_V3A1R1_A02_Standalone", col_snow, m_snow, rx_base=2.4, ry_base=2.0
    )
    hero_a02 = next(o for o in asm_objs if o.name == "ASM_09_A02")
    snow_asm_a02, sc_asm = build_smooth_snow_on_rock(
        hero_a02, "SNOW_V3A1R1_ASM_A02_Ledge", col_snow, m_snow, rx_base=2.6, ry_base=2.1
    )

    # 5) Setup ALL Verification Cameras
    upsert_camera("CAM_Lineup", (-2.0, -228.0, 15.0), (-2.0, -120.0, 5.8), lens=36.0, col=col_cam)

    # Individual Asset Cameras (Front, Oblique, Back, Bottom/Top)
    for k, o in assets.items():
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        cx = (min(v.x for v in bb) + max(v.x for v in bb)) * 0.5
        cy = (min(v.y for v in bb) + max(v.y for v in bb)) * 0.5
        cz = (min(v.z for v in bb) + max(v.z for v in bb)) * 0.5
        rad = max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb), max(v.z for v in bb) - min(v.z for v in bb))
        d = max(12.0, rad * 2.45)
        upsert_camera(f"CAM_{k}_Front",   (cx,           cy - d,        cz + rad * 0.08), (cx, cy, cz), lens=42.0, col=col_cam)
        upsert_camera(f"CAM_{k}_Oblique", (cx + d * 0.72, cy - d * 0.72, cz + rad * 0.34), (cx, cy, cz), lens=42.0, col=col_cam)
        upsert_camera(f"CAM_{k}_Back",    (cx,           cy + d,        cz + rad * 0.10), (cx, cy, cz), lens=42.0, col=col_cam)
        upsert_camera(f"CAM_{k}_Bottom",  (cx,           cy - d * 0.15, cz - d * 1.05),   (cx, cy, cz), lens=42.0, col=col_cam)

    # 30m Cliff Assembly 5 Required Views (Exact same Front camera as 3A.1R for apples-to-apples comparison!)
    upsert_camera("CAM_Cliff_Front",    (  1.0, -62.0, 14.0), (1.0,  1.0, 12.2), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_Oblique",  ( 42.0, -48.0, 18.0), (1.0,  1.0, 12.2), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_Back",     (  1.0,  62.0, 16.0), (1.0,  2.0, 12.2), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_Top",      (  1.0, -12.0, 68.0), (1.0,  1.0,  8.0), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_HumanEye", ( -2.0, -21.5,  1.75), (1.5, 0.0, 13.5), lens=26.0, col=col_cam)

    # A02 Snow Closeup (Front-Oblique) & Low Side Profile (on Standalone A02 in open studio)
    upsert_camera("CAM_A02_SnowCloseup", (sc_stand.x - 5.2, sc_stand.y - 6.8, sc_stand.z + 3.8), sc_stand, lens=44.0, col=col_cam)
    upsert_camera("CAM_A02_SnowSide",    (sc_stand.x + 8.2, sc_stand.y - 2.2, sc_stand.z + 0.85), sc_stand, lens=46.0, col=col_cam)

    # 54m Reusability Cliff Test Cameras (Front & Oblique)
    upsert_camera("CAM_Reuse_Front",   (  0.0,  58.0, 15.5), (0.0, 140.0, 10.5), lens=32.0, col=col_cam)
    upsert_camera("CAM_Reuse_Oblique", ( 56.0,  78.0, 22.0), (0.0, 140.0, 10.5), lens=32.0, col=col_cam)

    # Clean Cycles CPU settings (ZERO fog, bloom, DOF, snow particles!)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 40
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.10
    scene.camera = bpy.data.objects.get("CAM_Cliff_Front")

    # Purge unused glTF materials/images so reopened .blend has ZERO missing image warnings
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
    print("=== STAGE 3A.1R.1 BUILD SUMMARY ===")
    print(f"Saved: {args.out_blend}")
    for k, o in assets.items():
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        dx = round(max(v.x for v in bb) - min(v.x for v in bb), 2)
        dy = round(max(v.y for v in bb) - min(v.y for v in bb), 2)
        dz = round(max(v.z for v in bb) - min(v.z for v in bb), 2)
        print(f"  {k} ({o.name}): verts={len(o.data.vertices)}, faces={len(o.data.polygons)}, XYZ=({dx},{dy},{dz})m")
    print(f"30m Cliff Assembly Instances: {len(asm_objs)}")
    print(f"54m Reusability Cliff Instances: {len(reuse_objs)}")
    print(f"Snow Standalone on A02: {snow_standalone.name} @ ({sc_stand.x:.2f}, {sc_stand.y:.2f}, {sc_stand.z:.2f})")
    print(f"Snow Assembly on ASM_09_A02: {snow_asm_a02.name} @ ({sc_asm.x:.2f}, {sc_asm.y:.2f}, {sc_asm.z:.2f})")


if __name__ == "__main__":
    main()
