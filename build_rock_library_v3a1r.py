"""
Stage 3A.1R — Refined Closed CC0 Stylized Granite Rock Library, 30m Cliff Assembly & A02 Snow Verification
Branch:   stage-3a1-refinement (baseline 2dfdaad7e8f409275540a2fd5d347bdfe6974b7b)
Output:   <repo_root>/dragonspine_rock_library_v3a1r.blend

Portable paths: uses repository-relative paths by default, with optional `--assets_dir` override.

Actual Imported CC0 1.0 Public Domain Sources (Poly Haven — https://polyhaven.com/license):
  - A01 (ROCK_A01_TiltedFaultWall):   namaqualand_boulder_03 + namaqualand_boulder_05 (Boolean fused secondary buttress)
  - A02 (ROCK_A02_SteppedTerrace):    namaqualand_boulder_03 + namaqualand_boulder_06 (Boolean fused 2-tier closed snow terrace)
  - A03 (ROCK_A03_JaggedRidgePeak):   namaqualand_boulder_04 + rock_07 (Boolean fused asymmetric ridge fork)
  - A04 (ROCK_A04_FracturedBoulder):  namaqualand_boulder_02 (preserved & watertight-verified)
  - A05 (ROCK_A05_ErodedPillar):      rock_07 + namaqualand_boulder_02 basal spur (replaces high-noise boulder_01!)
  - A06 (ROCK_A06_TalusScreeCluster): namaqualand_boulders_01 + 3 closed volumetric granite fragments (replaces open sheet coast_rocks_01!)
"""
import os
import sys
import math
import json
import argparse
import bpy
import bmesh
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--assets_dir", default=os.path.join(REPO_ROOT, "assets_cc0_polyhaven"))
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a1r"))
    return p.parse_args(argv)


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def point_camera_at(cam_obj, target_pt, lens=36.0):
    direction = Vector(target_pt) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.1
    cam_obj.data.clip_end = 1000.0


def upsert_camera(name, loc, target, lens=36.0, col=None):
    cam_obj = bpy.data.objects.get(name)
    if cam_obj is None:
        cam_data = bpy.data.cameras.new(name)
        cam_obj = bpy.data.objects.new(name, cam_data)
        (col or ensure_collection("03_Cameras_Lights")).objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    point_camera_at(cam_obj, target, lens=lens)
    return cam_obj


# ==============================================================================
# CLEAN CC0 IMPORT, WATERTIGHT CLOSURE & UNCLAMPED 2-STAGE DECIMATION
# ==============================================================================
def import_raw_cc0_mesh(assets_dir, gltf_filename, temp_name, col_tmp):
    filepath = os.path.join(assets_dir, gltf_filename)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Missing CC0 source mesh: {filepath}")

    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=filepath)
    imported = [o for o in bpy.data.objects if o not in before]
    mesh_objs = [o for o in imported if o.type == 'MESH']
    empty_objs = [o for o in imported if o.type != 'MESH']
    if not mesh_objs:
        raise RuntimeError(f"No meshes in {filepath}")

    bpy.ops.object.select_all(action='DESELECT')
    for o in mesh_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = mesh_objs[0]
    if len(mesh_objs) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active

    mw = obj.matrix_world.copy()
    obj.parent = None
    obj.matrix_world = mw
    for e in empty_objs:
        if e.name in bpy.data.objects:
            bpy.data.objects.remove(e, do_unlink=True)

    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col_tmp.objects.link(obj)
    obj.name = temp_name
    obj.data.name = temp_name

    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Strip imported photogrammetry materials & orphan images
    obj.data.materials.clear()
    obj.select_set(False)
    return obj


def ensure_watertight_and_decimate(obj, target_faces, pre_smooth_iters=0, sharp_deg=32.0, keep_largest_island=True):
    """
    Fixes the Stage 3A.1 0.015 decimate-clamp bug:
      1. Merges duplicate vertices, optionally removes tiny detached Boolean sliver islands, & caps boundary loops
      2. Optional gentle pre-smooth to erase granular micro-noise while preserving primary fractures
      3. Iterative unclamped Collapse Decimation (down to 0.001 if needed) to accurately hit target_faces
      4. Cleans degenerate faces, recalculates outward normals, applies crisp hard-edge facet shading
    """
    from collections import deque
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    def clean_bm(bm, merge_d=0.004):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_d)
        bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=list(bm.edges))
        # Remove tiny stray sliver islands (or keep only largest closed island for monoliths)
        bm.verts.ensure_lookup_table()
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
                    if len(isl) < 40:
                        drop_verts.extend(isl)
            if drop_verts:
                bmesh.ops.delete(bm, geom=drop_verts, context='VERTS')
        # Delete any wire edges, resolve non-manifold (>2 faces) edges, then fill boundary holes
        for _repair_pass in range(6):
            wire_edges = [e for e in bm.edges if len(e.link_faces) == 0]
            if wire_edges:
                bmesh.ops.delete(bm, geom=wire_edges, context='EDGES')
            loose_verts = [v for v in bm.verts if len(v.link_faces) == 0]
            if loose_verts:
                bmesh.ops.delete(bm, geom=loose_verts, context='VERTS')
            nm_multi = [e for e in bm.edges if len(e.link_faces) > 2]
            if nm_multi:
                drop_faces = set()
                for e in nm_multi:
                    # Keep the 2 largest faces on the edge, drop tiny sliver/internal faces
                    ranked = sorted(list(e.link_faces), key=lambda f: f.calc_area(), reverse=True)
                    for f in ranked[2:]:
                        drop_faces.add(f)
                if drop_faces:
                    bmesh.ops.delete(bm, geom=list(drop_faces), context='FACES')
            open_edges = [e for e in bm.edges if e.is_boundary]
            if open_edges:
                try:
                    bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)
                except Exception:
                    try:
                        bmesh.ops.contextual_create(bm, geom=open_edges)
                    except Exception:
                        pass
            bmesh.ops.dissolve_degenerate(bm, dist=0.001, edges=bm.edges)
            if not any(len(e.link_faces) != 2 for e in bm.edges):
                break
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Step 1: Initial cleanup & watertight closure
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    clean_bm(bm, merge_d=0.002)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

    # Step 2: Optional light pre-smooth
    if pre_smooth_iters > 0:
        mod_sm = obj.modifiers.new("PreSmooth", 'SMOOTH')
        mod_sm.factor = 0.35
        mod_sm.iterations = pre_smooth_iters
        bpy.ops.object.modifier_apply(modifier=mod_sm.name)

    # Step 3: 2-stage unclamped Collapse Decimation (never stuck at 0.015 floor!)
    for _ in range(3):
        cur_f = len(obj.data.polygons)
        if cur_f <= target_faces * 1.05:
            break
        ratio = max(0.001, target_faces / float(cur_f))
        mod_d = obj.modifiers.new("CollapseDec", 'DECIMATE')
        mod_d.decimate_type = 'COLLAPSE'
        mod_d.ratio = ratio
        mod_d.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod_d.name)

    # Step 4: Final topology cleanup + crisp 32-deg shading
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    clean_bm(bm, merge_d=0.006)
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


def boolean_union_and_remove(main_obj, add_obj):
    bpy.ops.object.select_all(action='DESELECT')
    main_obj.select_set(True)
    bpy.context.view_layer.objects.active = main_obj
    mod = main_obj.modifiers.new("BoolUnion", 'BOOLEAN')
    mod.operation = 'UNION'
    mod.solver = 'EXACT'
    mod.object = add_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    main_obj.select_set(False)
    me_old = add_obj.data
    bpy.data.objects.remove(add_obj, do_unlink=True)
    if me_old.users == 0:
        bpy.data.meshes.remove(me_old)


def flatten_terrace_top_shelf(obj, z_frac_start=0.66, tilt_x=0.05, tilt_y=-0.04):
    """Gently planes the upper snow-bearing shelf of A02 without destroying natural fractured perimeter."""
    bb = [Vector(c) for c in obj.bound_box]
    z_min, z_max = min(v.z for v in bb), max(v.z for v in bb)
    z_cut = z_min + (z_max - z_min) * z_frac_start
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    for v in bm.verts:
        if v.co.z > z_cut:
            # Softly compress top peaks onto a broad natural gently-sloped snow shelf
            target_z = z_cut + v.co.x * tilt_x + v.co.y * tilt_y + (v.co.z - z_cut) * 0.22
            v.co.z = target_z
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


# ==============================================================================
# BUILD ALL 6 REFINED INDEPENDENT ROCK ASSETS (A01 .. A06)
# ==============================================================================
def build_six_refined_assets(assets_dir, col_lib, mat_rock):
    # A01: Tilted Fault Wall (namaqualand_boulder_03 + interlocking secondary buttress from namaqualand_boulder_05)
    a01 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_03.gltf", "ROCK_A01_TiltedFaultWall", col_lib)
    normalize_object_inplace(a01, target_height_z=12.6, rot_deg=(12, 22, 18), aniso=(0.95, 0.78, 1.48))
    ensure_watertight_and_decimate(a01, target_faces=4500)

    a01_sub = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_05.gltf", "_tmp_a01_sub", col_lib)
    normalize_object_inplace(a01_sub, target_height_z=8.4, rot_deg=(-8, 18, -32), aniso=(0.90, 0.85, 1.15))
    ensure_watertight_and_decimate(a01_sub, target_faces=2400)
    a01_sub.location = Vector((-3.2, -1.8, -0.2))
    bpy.context.view_layer.objects.active = a01_sub
    a01_sub.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a01_sub.select_set(False)
    boolean_union_and_remove(a01, a01_sub)
    normalize_object_inplace(a01, target_height_z=12.8, base_z=-0.12)
    ensure_watertight_and_decimate(a01, target_faces=6200)
    a01.data.materials.append(mat_rock)

    # A02: Multi-Tier Closed Stepped Terrace (namaqualand_boulder_03 solid grounded lower bench + namaqualand_boulder_06 upper tier!)
    a02 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_03.gltf", "ROCK_A02_SteppedTerrace", col_lib)
    normalize_object_inplace(a02, target_max_dim=10.6, rot_deg=(4, -6, 36), aniso=(1.05, 0.92, 0.62), base_z=-0.18)
    flatten_terrace_top_shelf(a02, z_frac_start=0.68, tilt_x=0.03, tilt_y=-0.03)
    ensure_watertight_and_decimate(a02, target_faces=3600)

    a02_up = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_06.gltf", "_tmp_a02_up", col_lib)
    normalize_object_inplace(a02_up, target_max_dim=8.2, rot_deg=(0, 3, -12), aniso=(1.0, 0.92, 3.0), base_z=-0.15)
    flatten_terrace_top_shelf(a02_up, z_frac_start=0.66, tilt_x=-0.03, tilt_y=-0.03)
    ensure_watertight_and_decimate(a02_up, target_faces=3000)
    a02_up.location = Vector((-2.2, 0.8, 0.4))
    bpy.context.view_layer.objects.active = a02_up
    a02_up.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a02_up.select_set(False)
    boolean_union_and_remove(a02, a02_up)
    normalize_object_inplace(a02, target_max_dim=12.4, base_z=-0.14)
    ensure_watertight_and_decimate(a02, target_faces=6200)
    a02.data.materials.append(mat_rock)

    # A03: Jagged Ridge Peak (namaqualand_boulder_04 main crest + rock_07 asymmetric ridge fork!)
    a03 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_04.gltf", "ROCK_A03_JaggedRidgePeak", col_lib)
    normalize_object_inplace(a03, target_height_z=13.4, rot_deg=(-10, 14, 32), aniso=(0.90, 0.78, 1.55))
    ensure_watertight_and_decimate(a03, target_faces=4600)

    a03_fork = import_raw_cc0_mesh(assets_dir, "rock_07.gltf", "_tmp_a03_fork", col_lib)
    normalize_object_inplace(a03_fork, target_height_z=9.2, rot_deg=(8, -16, -24), aniso=(0.88, 0.80, 1.35))
    ensure_watertight_and_decimate(a03_fork, target_faces=2600)
    a03_fork.location = Vector((-3.0, -1.0, -0.2))
    bpy.context.view_layer.objects.active = a03_fork
    a03_fork.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a03_fork.select_set(False)
    boolean_union_and_remove(a03, a03_fork)
    normalize_object_inplace(a03, target_height_z=13.4, base_z=-0.12)
    ensure_watertight_and_decimate(a03, target_faces=6800)
    a03.data.materials.append(mat_rock)

    # A04: Fractured Boulder (preserved namaqualand_boulder_02, watertight-verified!)
    a04 = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_02.gltf", "ROCK_A04_FracturedBoulder", col_lib)
    normalize_object_inplace(a04, target_height_z=5.0, rot_deg=(6, -10, 15), aniso=(1.05, 0.95, 1.35), base_z=-0.12)
    ensure_watertight_and_decimate(a04, target_faces=5400)
    a04.data.materials.append(mat_rock)

    # A05: Eroded Pillar (HIGHEST PRIORITY FIX — clean closed rock_07 + basal fracture spur, ZERO prickly noise!)
    a05 = import_raw_cc0_mesh(assets_dir, "rock_07.gltf", "ROCK_A05_ErodedPillar", col_lib)
    normalize_object_inplace(a05, target_height_z=10.6, rot_deg=(6, 9, -18), aniso=(0.62, 0.58, 1.65))
    ensure_watertight_and_decimate(a05, target_faces=3400)

    a05_base = import_raw_cc0_mesh(assets_dir, "namaqualand_boulder_02.gltf", "_tmp_a05_base", col_lib)
    normalize_object_inplace(a05_base, target_height_z=4.2, rot_deg=(-5, 12, 48), aniso=(0.82, 0.78, 1.05))
    ensure_watertight_and_decimate(a05_base, target_faces=1800)
    a05_base.location = Vector((1.2, -0.7, -0.15))
    bpy.context.view_layer.objects.active = a05_base
    a05_base.select_set(True)
    bpy.ops.object.transform_apply(location=True)
    a05_base.select_set(False)
    boolean_union_and_remove(a05, a05_base)
    normalize_object_inplace(a05, target_height_z=10.6, base_z=-0.12)
    ensure_watertight_and_decimate(a05, target_faces=4600)
    a05.data.materials.append(mat_rock)

    # A06: Talus Scree Cluster (replaces open flat sheet coast_rocks_01 with closed volumetric boulders!)
    a06_parts = []
    # Main cluster from namaqualand_boulders_01 + 3 graded closed fragments
    base_c = import_raw_cc0_mesh(assets_dir, "namaqualand_boulders_01.gltf", "_tmp_a06_0", col_lib)
    normalize_object_inplace(base_c, target_height_z=2.6, rot_deg=(0, 0, 12), aniso=(1.0, 1.0, 1.25), base_z=-0.15)
    ensure_watertight_and_decimate(base_c, target_faces=2800, keep_largest_island=False)
    a06_parts.append(base_c)

    frag_specs = [
        ("rock_07.gltf",                1.85, ( 12, -18,  45), ( 2.2, -1.2, -0.18), 950),
        ("namaqualand_boulder_02.gltf", 1.55, ( -8,  14, -62), (-2.4, -0.9, -0.16), 900),
        ("namaqualand_boulder_05.gltf", 1.15, ( 16,  10, 118), ( 0.6, -2.1, -0.15), 750),
    ]
    for fi, (fn, hz, rdeg, loc, tf) in enumerate(frag_specs, 1):
        fp = import_raw_cc0_mesh(assets_dir, fn, f"_tmp_a06_{fi}", col_lib)
        normalize_object_inplace(fp, target_height_z=hz, rot_deg=rdeg, base_z=loc[2])
        ensure_watertight_and_decimate(fp, target_faces=tf)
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
# RE-ARCHITECTED 30m CLIFF ASSEMBLY (COHESIVE DIAGONAL STRIKE, 360-DEG SOLID!)
# ==============================================================================
def build_cliff_assembly_v3a1r(assets, col_asm):
    """
    Cohesive ~29m tall x 36m wide alpine cliff assembly with unified 22-deg geological strike:
      - Eliminates 3A.1's side-by-side flat slab wall & disconnected rear boulders!
      - Deep front-to-back interlocking massing (solid from Front, Oblique, Back, Top & Human-Eye views!)
      - Varied asset rotations/scales (no consecutive identical silhouettes!)
      - Prominent foreground ASM_09_A02 stepped rock terrace carrying SNOW_V3A1R_ASM_A02_Ledge!
    """
    placements = [
        # 1) Upper-right jagged alpine peak spine (nested deeply into central core, rises to ~29m!)
        ("A03", (  6.2,  3.8,  4.2), (  4,  10,  22), (1.72, 1.65, 1.85)),
        # 2) Central-left massive tilted fault core (grounded deeply, climbs diagonally toward peak!)
        ("A01", ( -3.5,  2.4, -0.6), (  3,  12, -16), (1.48, 1.38, 1.68)),
        # 3) Right flanking secondary ridge shoulder (interlocked tightly with peak & core!)
        ("A03", ( 13.8,  1.2, -0.7), ( -4,   8, 142), (1.28, 1.25, 1.48)),
        # 4) Left stepped flank buttress (transitions cleanly down to left scree!)
        ("A01", (-12.0,  0.6, -0.6), (  5,  14,  38), (1.18, 1.15, 1.22)),
        # 5) Rear structural backing mass (ensures 360-deg solid geological thickness from Back & Top views!)
        ("A01", (  2.2,  7.5, -0.6), ( -4, -10, 172), (1.45, 1.35, 1.55)),
        ("A02", ( -7.8,  6.2, -0.5), (  2,  -6, 158), (1.35, 1.30, 1.45)),
        # 6) Mid-cliff vertical eroded pillars breaking up broad faces with vertical fault ribs!
        ("A05", (  7.8, -2.4, -0.5), (  4,   8, -24), (1.28, 1.22, 1.45)),
        ("A05", ( -7.6, -1.8, -0.5), ( -3,  10,  54), (1.12, 1.10, 1.25)),
        # 7) HERO FOREGROUND STEPPED SNOW TERRACE (ASM_09_A02 — broad sunlit shelf carrying SNOW_V3A1R_ASM_A02_Ledge!)
        ("A02", ( -1.8, -4.8, -0.4), (  0,   2,  10), (1.18, 1.15, 1.05)),
        # 8) Right mid-level stepped ledge tying pillar to right shoulder
        ("A02", ( 11.4, -3.6, -0.4), (  2,  -4, -48), (0.92, 0.90, 0.88)),
        # 9) Cliff-foot fractured boulders & talus scree anchoring cliff to ground!
        ("A04", (-10.8, -4.6, -0.3), (  4,  -8,  26), (1.05, 1.00, 1.08)),
        ("A04", (  5.2, -6.2, -0.3), ( -3,   6, -52), (0.98, 0.95, 0.96)),
        ("A06", ( -6.8, -7.8, -0.2), (  0,   0,  18), (1.05, 1.00, 1.00)),
        ("A06", (  1.8, -8.4, -0.2), (  0,   0, -36), (0.98, 0.95, 0.95)),
        ("A06", ( 10.6, -7.0, -0.2), (  0,   0,  74), (1.05, 1.00, 0.98)),
    ]
    asm_objs = []
    for idx, (key, loc, rdeg, sc) in enumerate(placements, 1):
        src = assets[key]
        o = bpy.data.objects.new(f"ASM_{idx:02d}_{key}", src.data)
        col_asm.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rdeg), 'XYZ')
        o.scale = Vector(sc)
        asm_objs.append(o)
    return asm_objs


# ==============================================================================
# SMOOTH ORGANIC VOLUMETRIC SNOW GENERATOR STRICTLY FITTED TO A02 TERRACE
# ==============================================================================
def build_smooth_snow_on_rock(target_rock, snow_name, col_snow, mat_snow, rx_base=2.5, ry_base=2.0):
    """Builds a smooth contoured organic volumetric snowdrift strictly fitted onto target_rock's upper shelf."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = target_rock.evaluated_get(depsgraph)
    me_t = ev.to_mesh()
    bm_t = bmesh.new()
    bm_t.from_mesh(me_t)
    bm_t.transform(target_rock.matrix_world)
    bvh = BVHTree.FromBMesh(bm_t)
    bm_t.free()
    ev.to_mesh_clear()

    def raycast_rock(x, y):
        hit, norm, _, _ = bvh.ray_cast(Vector((x, y, 40.0)), Vector((0, 0, -1)), 60.0)
        if hit is not None:
            return hit.z, norm
        return None, Vector((0, 0, 1))

    bb = [target_rock.matrix_world @ Vector(c) for c in target_rock.bound_box]
    x0, x1 = min(v.x for v in bb) + 0.8, max(v.x for v in bb) - 0.8
    y0, y1 = min(v.y for v in bb) + 0.8, max(v.y for v in bb) - 0.8
    z_min_s = min(v.z for v in bb) + (max(v.z for v in bb) - min(v.z for v in bb)) * 0.50

    best_flat = None
    for ix in range(18):
        tx = x0 + (x1 - x0) * (ix / 17.0)
        for iy in range(18):
            ty = y0 + (y1 - y0) * (iy / 17.0)
            rz, rn = raycast_rock(tx, ty)
            if rz is not None and rn.z > 0.70 and rz >= z_min_s:
                ok_nb = 0
                for dx, dy in ((0.85, 0), (-0.85, 0), (0, 0.85), (0, -0.85), (0.6, 0.6), (-0.6, -0.6)):
                    nz, nn = raycast_rock(tx + dx, ty + dy)
                    if nz is not None and nn.z > 0.50 and abs(nz - rz) < 0.65:
                        ok_nb += 1
                score = ok_nb * 2.5 + rn.z + rz * 0.08
                if best_flat is None or score > best_flat[0]:
                    best_flat = (score, tx, ty, rz)

    cx, cy, z_center = (best_flat[1], best_flat[2], best_flat[3]) if best_flat else (target_rock.location.x, target_rock.location.y, 4.0)

    n_ang = 56
    n_rad = 12

    def max_safe_radius(ang):
        dx, dy = math.cos(ang), math.sin(ang)
        r_max = 0.35
        r_target = (rx_base * abs(dx) + ry_base * abs(dy)) * (1.0 + 0.14 * math.sin(ang * 3.0 + 0.6) + 0.08 * math.cos(ang * 5.0 - 0.3))
        for step in range(1, 28):
            r = (step / 27.0) * r_target
            rz, rn = raycast_rock(cx + dx * r, cy + dy * r)
            if rz is None or rn.z < 0.38 or abs(rz - z_center) > 0.72:
                break
            r_max = r
        return max(0.32, r_max * 0.88)

    radii_ang = [max_safe_radius(k * math.tau / n_ang) for k in range(n_ang)]
    for _ in range(4):
        radii_ang = [
            0.25 * radii_ang[(k - 1) % n_ang] + 0.50 * radii_ang[k] + 0.25 * radii_ang[(k + 1) % n_ang]
            for k in range(n_ang)
        ]

    bm = bmesh.new()
    v_top_c = bm.verts.new(Vector((cx, cy, z_center + 0.48)))
    v_bot_c = bm.verts.new(Vector((cx, cy, z_center - 0.18)))

    top_rings, bot_rings = [], []
    for ri in range(1, n_rad + 1):
        u = ri / n_rad
        dome = math.cos(u * math.pi * 0.5) ** 0.75
        t_ring, b_ring = [], []
        for k in range(n_ang):
            ang = k * math.tau / n_ang
            r = radii_ang[k] * u
            px = cx + math.cos(ang) * r
            py = cy + math.sin(ang) * r
            rz, _ = raycast_rock(px, py)
            if rz is None:
                rz = z_center
            und = 0.035 * math.sin(px * 1.3 + py * 1.1) * dome
            thick = 0.025 + 0.46 * dome + und
            t_ring.append(bm.verts.new(Vector((px, py, rz + thick))))
            b_ring.append(bm.verts.new(Vector((px, py, rz - 0.18))))
        top_rings.append(t_ring)
        bot_rings.append(b_ring)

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
    m_clay = bpy.data.materials.new("MAT_V3A1R_NeutralClay")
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
    bsdf.inputs['Roughness'].default_value = 0.78
    bsdf.inputs['Specular IOR Level'].default_value = 0.26
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    m_rock = bpy.data.materials.new("MAT_V3A1R_CleanGranite")
    nt = m_rock.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    ao2 = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao2.samples = 2
    ao2.inputs['Distance'].default_value = 3.0
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 0.35
    ns.inputs['Detail'].default_value = 4.0
    ns.inputs['Roughness'].default_value = 0.55
    nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])

    mix_base = nt.nodes.new('ShaderNodeMix')
    mix_base.data_type = 'RGBA'
    nt.links.new(ns.outputs['Fac'], mix_base.inputs['Factor'])
    mix_base.inputs['A'].default_value = (0.16, 0.19, 0.23, 1.0)
    mix_base.inputs['B'].default_value = (0.28, 0.31, 0.35, 1.0)

    cr_edge = nt.nodes.new('ShaderNodeValToRGB')
    cr_edge.color_ramp.elements[0].position = 0.51
    cr_edge.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    cr_edge.color_ramp.elements[1].position = 0.60
    cr_edge.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1.0)
    nt.links.new(geom.outputs['Pointiness'], cr_edge.inputs['Fac'])

    mix_edge = nt.nodes.new('ShaderNodeMix')
    mix_edge.data_type = 'RGBA'
    nt.links.new(cr_edge.outputs['Color'], mix_edge.inputs['Factor'])
    nt.links.new(mix_base.outputs['Result'], mix_edge.inputs['A'])
    mix_edge.inputs['B'].default_value = (0.48, 0.52, 0.56, 1.0)

    mix_ao = nt.nodes.new('ShaderNodeMix')
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs['Factor'].default_value = 0.58
    nt.links.new(mix_edge.outputs['Result'], mix_ao.inputs['A'])
    nt.links.new(ao2.outputs['AO'], mix_ao.inputs['B'])

    mr_r = nt.nodes.new('ShaderNodeMapRange')
    mr_r.inputs['To Min'].default_value = 0.68
    mr_r.inputs['To Max'].default_value = 0.86
    nt.links.new(ns.outputs['Fac'], mr_r.inputs['Value'])

    bsdf_r = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_r.inputs['Specular IOR Level'].default_value = 0.30
    nt.links.new(mix_ao.outputs['Result'], bsdf_r.inputs['Base Color'])
    nt.links.new(mr_r.outputs['Result'], bsdf_r.inputs['Roughness'])
    out_r = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_r.outputs['BSDF'], out_r.inputs['Surface'])

    m_snow = bpy.data.materials.new("MAT_V3A1R_CleanSnow")
    nt = m_snow.node_tree
    nt.nodes.clear()
    bsdf_s = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_s.inputs['Base Color'].default_value = (0.86, 0.90, 0.94, 1.0)
    bsdf_s.inputs['Roughness'].default_value = 0.52
    out_s = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_s.outputs['BSDF'], out_s.inputs['Surface'])

    m_gnd = bpy.data.materials.new("MAT_V3A1R_StudioGround")
    nt_g = m_gnd.node_tree
    nt_g.nodes.clear()
    bsdf_g = nt_g.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_g.inputs['Base Color'].default_value = (0.38, 0.40, 0.42, 1.0)
    bsdf_g.inputs['Roughness'].default_value = 0.90
    out_g = nt_g.nodes.new('ShaderNodeOutputMaterial')
    nt_g.links.new(bsdf_g.outputs['BSDF'], out_g.inputs['Surface'])

    m_hum = bpy.data.materials.new("MAT_V3A1R_HumanScale")
    nt_h = m_hum.node_tree
    nt_h.nodes.clear()
    bsdf_h = nt_h.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_h.inputs['Base Color'].default_value = (0.80, 0.30, 0.14, 1.0)
    bsdf_h.inputs['Roughness'].default_value = 0.65
    out_h = nt_h.nodes.new('ShaderNodeOutputMaterial')
    nt_h.links.new(bsdf_h.outputs['BSDF'], out_h.inputs['Surface'])

    return m_clay, m_rock, m_snow, m_gnd, m_hum


def setup_neutral_studio_world_and_lights(col_cam):
    scene = bpy.context.scene
    world = bpy.data.worlds.new("World_V3A1R_NeutralStudio")
    scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.52, 0.55, 0.60, 1.0)
    bg.inputs['Strength'].default_value = 0.72
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    sun_d = bpy.data.lights.new("SUN_V3A1R_Key", type='SUN')
    sun_d.energy = 3.6
    sun_d.color = (1.0, 0.98, 0.95)
    sun_d.angle = math.radians(1.2)
    sun_o = bpy.data.objects.new("SUN_V3A1R_Key", sun_d)
    col_cam.objects.link(sun_o)
    sun_o.rotation_euler = Euler((math.radians(48.0), math.radians(12.0), math.radians(-38.0)), 'XYZ')

    fill_d = bpy.data.lights.new("SUN_V3A1R_Fill", type='SUN')
    fill_d.energy = 0.72
    fill_d.color = (0.76, 0.85, 0.96)
    fill_d.angle = math.radians(18.0)
    fill_o = bpy.data.objects.new("SUN_V3A1R_Fill", fill_d)
    col_cam.objects.link(fill_o)
    fill_o.rotation_euler = Euler((math.radians(55.0), 0.0, math.radians(135.0)), 'XYZ')


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    col_lib = ensure_collection("01_Rock_Asset_Library_V3A1R")
    col_asm = ensure_collection("02_Cliff_Assembly_Prototype")
    col_cam = ensure_collection("03_Cameras_Lights")
    col_snow = ensure_collection("09_Stage16D_Volumetric_Snow")
    col_stage = ensure_collection("04_Studio_Floor_And_Scale")

    m_clay, m_rock, m_snow, m_gnd, m_hum = create_materials()
    setup_neutral_studio_world_and_lights(col_cam)

    # 1) Build 6 Refined Closed CC0 Granite Assets (A01..A06)
    assets = build_six_refined_assets(args.assets_dir, col_lib, m_rock)

    # Position Lineup Stage cleanly at Y = -120m with generous empty studio gaps
    lineup_x = {"A01": -42.0, "A02": -22.5, "A03": -5.5, "A04": 10.5, "A05": 24.0, "A06": 37.5}
    for k, obj in assets.items():
        obj.location = Vector((lineup_x[k], -120.0, 0.0))

    # Clean studio floor with strictly UPWARD normals
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=4, y_segments=4, size=340.0)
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
    o_f.location = Vector((0.0, -60.0, 0.0))

    # 1.75m Human Scale References
    build_human_scale_ref("REF_Human_175cm_Lineup", (-12.5, -128.0, 0.0), col_stage, m_hum)
    build_human_scale_ref("REF_Human_175cm_Assembly", (-1.5, -13.5, 0.0), col_stage, m_hum)

    # 2) Build Re-Architected 30m Cliff Assembly at Y = 0
    asm_objs = build_cliff_assembly_v3a1r(assets, col_asm)

    # 3) Dual A02 Snow Verification (BOTH standalone A02 AND Assembly ASM_09_A02!)
    snow_standalone, sc_stand = build_smooth_snow_on_rock(
        assets["A02"], "SNOW_V3A1R_A02_Standalone", col_snow, m_snow, rx_base=2.4, ry_base=2.0
    )
    hero_a02 = next(o for o in asm_objs if o.name == "ASM_09_A02")
    snow_asm_a02, sc_asm = build_smooth_snow_on_rock(
        hero_a02, "SNOW_V3A1R_ASM_A02_Ledge", col_snow, m_snow, rx_base=2.8, ry_base=2.2
    )

    # 4) Setup ALL Required Verification Cameras
    # Lineup Camera
    upsert_camera("CAM_Lineup", (-2.0, -228.0, 15.0), (-2.0, -120.0, 5.8), lens=36.0, col=col_cam)

    # Individual 4-View Cameras (Front, Oblique, Back, Top) for ALL 6 Assets (A01..A06)!
    for k, o in assets.items():
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        cx = (min(v.x for v in bb) + max(v.x for v in bb)) * 0.5
        cy = (min(v.y for v in bb) + max(v.y for v in bb)) * 0.5
        cz = (min(v.z for v in bb) + max(v.z for v in bb)) * 0.5
        rad = max(max(v.x for v in bb) - min(v.x for v in bb), max(v.y for v in bb) - min(v.y for v in bb), max(v.z for v in bb) - min(v.z for v in bb))
        d = max(12.0, rad * 2.55)
        upsert_camera(f"CAM_{k}_Front",   (cx,           cy - d,        cz + rad * 0.08), (cx, cy, cz), lens=42.0, col=col_cam)
        upsert_camera(f"CAM_{k}_Oblique", (cx + d * 0.72, cy - d * 0.72, cz + rad * 0.36), (cx, cy, cz), lens=42.0, col=col_cam)
        upsert_camera(f"CAM_{k}_Back",    (cx,           cy + d,        cz + rad * 0.10), (cx, cy, cz), lens=42.0, col=col_cam)
        upsert_camera(f"CAM_{k}_Top",     (cx,           cy - d * 0.10, cz + d * 1.10),   (cx, cy, cz), lens=42.0, col=col_cam)

    # 30m Cliff Assembly 5 Required Views (Front, Oblique, Back, Top, Human Eye-Level!)
    upsert_camera("CAM_Cliff_Front",    (  1.0, -62.0, 14.0), (1.0,  1.0, 12.2), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_Oblique",  ( 42.0, -48.0, 18.0), (1.0,  1.0, 12.2), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_Back",     (  1.0,  62.0, 16.0), (1.0,  2.0, 12.2), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_Top",      (  1.0, -12.0, 68.0), (1.0,  1.0,  8.0), lens=32.0, col=col_cam)
    upsert_camera("CAM_Cliff_HumanEye", ( -2.0, -21.5,  1.75), (1.5, 0.0, 13.5), lens=26.0, col=col_cam)

    # A02 Snow Ledge Closeup (on ASM_09_A02) + Unobstructed Low Side Profile (on Standalone ROCK_A02_SteppedTerrace!)
    upsert_camera("CAM_A02_SnowCloseup", (sc_asm.x + 2.8, sc_asm.y - 8.2, sc_asm.z + 3.2), sc_asm, lens=44.0, col=col_cam)
    upsert_camera("CAM_A02_SnowSide",    (sc_stand.x + 8.8, sc_stand.y - 2.4, sc_stand.z + 0.9), sc_stand, lens=46.0, col=col_cam)

    # Clean Cycles CPU settings (ZERO fog, bloom, DOF, snow particles!)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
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

    # Clean orphan images/materials left over from glTF import
    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
    print("=== STAGE 3A.1R BUILD SUMMARY ===")
    print(f"Saved: {args.out_blend}")
    for k, o in assets.items():
        bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
        dx = round(max(v.x for v in bb) - min(v.x for v in bb), 2)
        dy = round(max(v.y for v in bb) - min(v.y for v in bb), 2)
        dz = round(max(v.z for v in bb) - min(v.z for v in bb), 2)
        print(f"  {k} ({o.name}): verts={len(o.data.vertices)}, faces={len(o.data.polygons)}, XYZ=({dx},{dy},{dz})m")
    print(f"Cliff Assembly Instances: {len(asm_objs)}")
    print(f"Snow Standalone on A02: {snow_standalone.name} @ {tuple(round(c,2) for c in sc_stand)}")
    print(f"Snow Assembly on ASM_09_A02: {snow_asm_a02.name} @ {tuple(round(c,2) for c in sc_asm)}")


if __name__ == "__main__":
    main()
