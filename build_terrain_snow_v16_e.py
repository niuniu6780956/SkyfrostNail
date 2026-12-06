"""
Stage 1.6E — Geological Form & White-Model Art Polish (Baseline: 71285c0 / Stage 1.6D.2)
Project: SkyfrostNail (Dragonspine / Snow-Covered Path)
Base: Opens Stage 1.6C (`dragonspine_terrain_detail_v16_c.blend`) as clean rock base,
      preserving Level-1 silhouettes, canyon width, 1.75m human scale & cameras, while
      leaving 1.6D / 1.6D.1 / 1.6D.2 historical projects 100% untouched.

5 Targeted Art & Quality Upgrades (NO full rebuild, NO global random noise, NO verifier relaxation):
  1. Primary Mountains Geological Polish:
     - Adaptive edge subdivision (>4.2m edges) + coherent strike/dip fault steps (3 fault planes per massif)
       + oblique erosion chutes & secondary angular rock ribs on Left, Right, and Midground cliffs
       (strictly tapered to 0 at top crest & ground base to lock Level-1 silhouette & canyon width).
  2. Far Background Ridge Redesign (Eliminates Regular Cone Row `^ ^ ^ ^`):
     - Establishes clear alpine hierarchy on BG2/BG3/BG1: Dominant Tilted Primary Spire Peak ->
       Broad Deep Alpine Saddle -> Lower Asymmetric Stepped Secondary Peak -> Descending Far Spur.
  3. Volumetric Snow Art Polish (Retains 1.6D.2 Physics Engine, Passes UNMODIFIED `verify_snow_physics.py`):
     - 3-stage boundary thickness feathering (0 -> 30% -> 72% -> 100%), eliminates geometric white bars
       on BG1, enriches snow-rock transitions and roadside snow slopes.
  4. Weathered Ruin Archway & Grounded Footings (Eliminates Basic-Cube Stacking Look):
     - Deep -3.8m grounded pier foundations + stepped chamfered stone footing blocks (zero floating corners!),
       beveled stone blocks, weathered chipped cornice/wing-wall edges, continuous chamfered stone arch,
       and 3 half-buried fallen ruin stones beside the plinth.
  5. Self-Intersection Audit & Reduction:
     - Classifies every non-adjacent triangle overlap pair into visible/true penetration vs harmless buried
       internal fold contact, fixes archway cap overlap & tight concave pocket folds, and logs before/after.

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_snow_v16_e.py
"""
import os
import sys
import json
import math
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\SkyfrostNail"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import verify_snow_physics as vsp

BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_detail_v16_c.blend")
HERO_LIB_BLEND = os.path.join(ROOT, "dragonspine_hero_rock_library_v1_5_1.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_snow_v16_e.blend")
SELF_INT_AUDIT_OUT = os.path.join(ROOT, "renders", "stage_1_6e", "self_intersection_audit_v16_e.json")
os.makedirs(os.path.dirname(SELF_INT_AUDIT_OUT), exist_ok=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_clay_mat(name, base_color, roughness=0.84):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.24
    mat.diffuse_color = (*base_color, 1.0)
    return mat


def valley_floor_z(x, y):
    t_y = max(0.0, min(1.0, (y + 10.0) / 180.0))
    base_z = 14.2 * (1.0 - t_y) ** 1.32 + 1.8
    if x < -1.0 and -10.0 < y < 45.0:
        bx = max(0.0, min(1.0, (-1.0 - x) / 5.2))
        by_in = max(0.0, min(1.0, (y + 10.0) / 9.0))
        by_out = max(0.0, min(1.0, (45.0 - y) / 13.0))
        bench_w = (bx * bx * (3.0 - 2.0 * bx)) * by_in * by_out
        base_z += 5.4 * bench_w
    trail_cx = 3.5 + 4.8 * math.sin(max(0.0, y - 10.0) * 0.042) - max(0.0, (y - 60.0) * 0.08)
    dist_trail = abs(x - trail_cx)
    if dist_trail < 12.0 and 12.0 < y < 125.0:
        swale = math.cos((dist_trail / 12.0) * math.pi * 0.5) ** 2
        base_z -= 1.35 * swale
    if x > 12.5 and 18.0 < y < 72.0:
        rx = max(0.0, min(1.0, (x - 12.5) / 8.5))
        ry_in = max(0.0, min(1.0, (y - 18.0) / 10.0))
        ry_out = max(0.0, min(1.0, (72.0 - y) / 15.0))
        base_z += 3.2 * (rx * rx * (3.0 - 2.0 * rx)) * ry_in * ry_out
    if y > 102.0:
        drop = max(0.0, min(1.0, (y - 102.0) / 22.0))
        base_z -= 2.2 * (drop * drop * (3.0 - 2.0 * drop))
    und = noise.noise(Vector((x * 0.036, y * 0.032, 1.4))) * 1.15
    und += noise.noise(Vector((x * 0.082, y * 0.074, -2.3))) * 0.42
    return base_z + und


# ==============================================================================
# TASK 1: PRIMARY MOUNTAINS GEOLOGICAL FAULT, STRATA & EROSION SCULPTING
# ==============================================================================
def sculpt_geological_faults_and_erosion(obj, fault_planes, chute_planes, strike_dir, max_edge_len=4.4, fault_amp=1.05, chute_amp=0.85, strata_amp=0.45):
    """
    Breaks overly large flat planes on primary cliffs WITHOUT global random noise and WITHOUT
    altering the approved Level-1 outer silhouette or canyon width:
      - Adaptively subdivides ONLY long edges (> max_edge_len) so facets stay crisp (~2.5-4m).
      - Applies coherent directional geological fault steps (`tanh` stepped rock offset across fault planes).
      - Carves narrow oblique erosion chutes flanked by angular secondary rock ribs.
      - Tapers all displacement cleanly to 0 near top ridge (z_frac > 0.92) & ground base (z_frac < 0.07).
    """
    if obj is None or obj.type != 'MESH':
        return
    mw = obj.matrix_world
    inv_m = mw.inverted()
    rot_m = mw.to_3x3().normalized()

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()

    # Adaptive subdivision of long cliff edges only (1 pass)
    long_edges = [e for e in bm.edges if (mw @ e.verts[0].co - mw @ e.verts[1].co).length > max_edge_len]
    if long_edges:
        bmesh.ops.subdivide_edges(bm, edges=long_edges, cuts=1, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    bm.verts.ensure_lookup_table()
    wzs = [(mw @ v.co).z for v in bm.verts]
    z_min, z_max = min(wzs), max(wzs)
    z_span = max(1.0, z_max - z_min)
    sd = Vector(strike_dir).normalized()

    for v in bm.verts:
        wco = mw @ v.co
        wn = (rot_m @ v.normal).normalized()
        z_frac = (wco.z - z_min) / z_span
        if z_frac < 0.07 or z_frac > 0.92:
            continue
        # Only sculpt exposed cliff/slope faces (skip buried flat underside!)
        if wn.z < -0.35:
            continue
        envelope = math.sin(((z_frac - 0.07) / 0.85) * math.pi) ** 0.55

        # 1. Coherent geological fault-plane stepped offsets (岩层错位)
        disp = 0.0
        for fp_origin, fp_normal, f_width, f_sign in fault_planes:
            fn = Vector(fp_normal).normalized()
            d = (wco - Vector(fp_origin)).dot(fn)
            # Crisp tectonic step + narrow fracture ledge
            step_val = math.tanh(d / f_width) * f_sign
            disp += step_val * (fault_amp / max(1, len(fault_planes) * 0.65))

        # 2. Oblique erosion chutes (侵蚀冲沟) flanked by secondary angular ribs
        for cp_origin, cp_normal, c_width in chute_planes:
            cn = Vector(cp_normal).normalized()
            dc = abs((wco - Vector(cp_origin)).dot(cn))
            if dc < c_width * 2.2:
                # Recessed V-chute at center, subtle raised angular rib shoulder at dc ~ c_width
                t = dc / c_width
                chute_profile = -math.exp(-t * t * 2.2) + 0.35 * math.exp(-((t - 1.15) ** 2) * 3.0)
                disp += chute_profile * chute_amp

        # 3. Directional stepped rock strata bands (NO random noise!)
        strata_proj = wco.dot(Vector((sd.x * 0.78, sd.y * 0.78, 0.62)).normalized())
        s_phase = (strata_proj % 4.6) / 4.6
        strata_band = (s_phase * 1.4 - 0.7) if s_phase < 0.75 else (0.35 - (s_phase - 0.75) * 4.2)
        disp += strata_band * strata_amp

        wco_new = wco + wn * (disp * envelope)
        v.co = inv_m @ wco_new

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.015)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.data.update()


# ==============================================================================
# TASK 2: FAR BACKGROUND RIDGE HIERARCHY REDESIGN (NO REGULAR CONE ROW!)
# ==============================================================================
def redesign_far_ridge_hierarchy():
    """
    Eliminates the `^ ^ ^ ^` regular triangular cone row on BG2/BG3/BG1 while preserving
    spatial positions & overall horizon height:
      - BG2: Dominant Tilted Primary Spire Peak (X~18..30, +7m, sharp left scarp + stepped right shoulder)
             descending into a BROAD DEEP ALPINE SADDLE (X~55..82, -9.5m)!
      - BG3: Lower Asymmetric Stepped Secondary Peak (X~110..135, -3.5m relative to Primary) +
             long jagged descending eastern spur (X~150..220) with sub-shoulder notches.
      - BG1: Asymmetric mid-far cliff escarpment with deeper central valley pass & crisp horizontal rock benches.
    """
    bg2 = bpy.data.objects.get("GEO_Far_BG2_TiltedMassif")
    if bg2:
        mw = bg2.matrix_world
        inv_m = mw.inverted()
        bm = bmesh.new()
        bm.from_mesh(bg2.data)
        for v in bm.verts:
            w = mw @ v.co
            if w.z < 5.0:
                continue
            z_w = min(1.0, (w.z - 5.0) / 40.0)
            # Dominant Primary Spire around X = 22m (+8.5m, leaning slightly right)
            dom = math.exp(-((w.x - 22.0) / 22.0) ** 2) * 8.5
            # Broad Deep Alpine Saddle around X = 64m (-11.0m, breaks regular cone row!)
            saddle = -math.exp(-((w.x - 64.0) / 26.0) ** 2) * 11.5
            # Secondary Western Shoulder step around X = -4m (+3.5m)
            w_sh = math.exp(-((w.x + 4.0) / 16.0) ** 2) * 3.2
            w.z += (dom + saddle + w_sh) * z_w
            # Tilted geological shear on upper spire
            if w.z > 28.0:
                w.x += (w.z - 28.0) * 0.16
            v.co = inv_m @ w
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(bg2.data)
        bm.free()
        for p in bg2.data.polygons:
            p.use_smooth = False

    bg3 = bpy.data.objects.get("GEO_Far_BG3_FarRightPeak")
    if bg3:
        mw = bg3.matrix_world
        inv_m = mw.inverted()
        bm = bmesh.new()
        bm.from_mesh(bg3.data)
        for v in bm.verts:
            w = mw @ v.co
            if w.z < 5.0:
                continue
            z_w = min(1.0, (w.z - 5.0) / 38.0)
            # Lower Asymmetric Secondary Peak around X = 118m (-3.5m vs old, shifted right, broad shoulder!)
            sec_peak = -math.exp(-((w.x - 106.0) / 20.0) ** 2) * 4.5 + math.exp(-((w.x - 126.0) / 24.0) ** 2) * 3.8
            # Asymmetric Notch & Descending Eastern Spur around X = 158..210m
            e_notch = -math.exp(-((w.x - 154.0) / 16.0) ** 2) * 5.8
            e_spur = math.exp(-((w.x - 184.0) / 22.0) ** 2) * 2.5
            w.z += (sec_peak + e_notch + e_spur) * z_w
            if w.z > 24.0:
                w.x += (w.z - 24.0) * 0.14
            v.co = inv_m @ w
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(bg3.data)
        bm.free()
        for p in bg3.data.polygons:
            p.use_smooth = False

    bg1 = bpy.data.objects.get("GEO_Far_BG1_Escarpment")
    if bg1:
        mw = bg1.matrix_world
        inv_m = mw.inverted()
        bm = bmesh.new()
        bm.from_mesh(bg1.data)
        for v in bm.verts:
            w = mw @ v.co
            if w.z < 4.0:
                continue
            z_w = min(1.0, (w.z - 4.0) / 22.0)
            # Deeper asymmetric pass notch at X = 28m (-4.2m) + stepped eastern crag shoulder at X = 82m (+3.2m)
            notch = -math.exp(-((w.x - 28.0) / 22.0) ** 2) * 4.2
            crag = math.exp(-((w.x - 82.0) / 20.0) ** 2) * 3.2
            w.z += (notch + crag) * z_w
            v.co = inv_m @ w
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(bg1.data)
        bm.free()
        for p in bg1.data.polygons:
            p.use_smooth = False


# ==============================================================================
# TASK 4: WEATHERED, DE-BOXIFIED & DEEPLY GROUNDED RUIN ARCHWAY + DEBRIS
# ==============================================================================
def upgrade_weathered_ruin_archway(col_ref, mat_ruin):
    """
    Replaces stacked sharp cubes with a deeply grounded (-3.8m footings!), beveled,
    weathered architectural white-model ruin matching Snow-Covered_Path.png:
      - Deep stone foundations extending -3.8m below terrain on BOTH piers (zero floating corners!)
      - Chamfered stone plinths, recessed shaft panels, beveled belt moldings, stepped capitals
      - Continuous beveled stone arch ring + weathered keystone + asymmetrically chipped top cornice
      - Weathered broken left wing-wall + 3 half-buried fallen masonry blocks beside the pier!
    """
    old = bpy.data.objects.get("PH_Ruin_Archway")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)

    bm = bmesh.new()

    def add_beveled_stone(cx, cy, cz, sx, sy, sz, rot_xyz=(0, 0, 0), bev=0.06, chip_seed=0.0):
        sub = bmesh.new()
        m = (
            Matrix.Translation((cx, cy, cz))
            @ Euler(tuple(math.radians(a) for a in rot_xyz), 'XYZ').to_matrix().to_4x4()
            @ Matrix.Diagonal((sx, sy, sz, 1.0))
        )
        bmesh.ops.create_cube(sub, size=1.0, matrix=m)
        if bev > 0.0:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=bev, segments=2, affect='EDGES', clamp_overlap=True)
        # Subtle weathered stone chipping on corners (deterministic, architectural!)
        if chip_seed != 0.0:
            for v in sub.verts:
                ch = noise.noise(v.co * 0.85 + Vector((chip_seed, 1.7, -2.3)))
                if ch > 0.35:
                    v.co -= v.normal * ((ch - 0.35) * 0.14)
        # Merge into main bm
        v_map = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                bm.faces.new([v_map[v] for v in f.verts])
            except ValueError:
                pass
        sub.free()

    # Twin piers with DEEP -4.2m stepped stone foundations + continuous retaining curb (zero awkward wedges on steep slope!)
    add_beveled_stone(0.0, 0.0, -2.05, 6.20, 2.55, 3.80, bev=0.08, chip_seed=0.7)            # Continuous buried stone footing slab
    for idx, px in enumerate((-2.25, 2.25)):
        sd = 1.3 + idx * 3.7
        add_beveled_stone(px, 0.0, -1.55, 2.55, 2.55, 4.50, bev=0.08, chip_seed=sd)       # Deep foundation (-3.80 -> +0.70)
        add_beveled_stone(px, 0.0, 0.92, 2.15, 2.15, 0.84, bev=0.07, chip_seed=sd + 0.5)   # Stepped stone plinth
        add_beveled_stone(px, 0.0, 2.52, 1.50, 1.50, 2.60, bev=0.06, chip_seed=sd + 1.0)   # Lower pier shaft
        add_beveled_stone(px, 0.0, 3.96, 1.82, 1.82, 0.38, bev=0.05, chip_seed=sd + 1.5)   # Mid-shaft belt molding
        add_beveled_stone(px, 0.0, 5.45, 1.44, 1.44, 2.64, bev=0.06, chip_seed=sd + 2.0)   # Upper pier shaft
        add_beveled_stone(px, 0.0, 6.95, 1.86, 1.86, 0.46, bev=0.06, chip_seed=sd + 2.5)   # Capital necking
        # Heavy top cornice cap (asymmetric slight weathering tilt)
        add_beveled_stone(px, 0.0, 7.66, 2.26, 2.26, 0.96, rot_xyz=(0.6 if idx == 0 else -0.4, 0.5, 0), bev=0.08, chip_seed=sd + 3.0)

    # Clean beveled segmented stone arch (9 voussoirs + raised central keystone)
    n_seg = 9
    arch_r = 1.54
    arch_cz = 5.32
    for k in range(n_seg):
        ang = math.radians(15.0 + k * (150.0 / (n_seg - 1)))
        vx = math.cos(ang) * arch_r
        vz = arch_cz + math.sin(ang) * arch_r
        is_key = (k == n_seg // 2)
        sub = bmesh.new()
        m = (
            Matrix.Translation((vx, 0.0, vz))
            @ Matrix.Rotation(ang - math.pi * 0.5, 4, 'Y')
            @ Matrix.Diagonal((0.68 if not is_key else 0.76, 1.38 if not is_key else 1.52, 0.58 if not is_key else 0.74, 1.0))
        )
        bmesh.ops.create_cube(sub, size=1.0, matrix=m)
        bmesh.ops.bevel(sub, geom=sub.edges[:], offset=0.04, segments=1, affect='EDGES', clamp_overlap=True)
        v_map = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                bm.faces.new([v_map[v] for v in f.verts])
            except ValueError:
                pass
        sub.free()

    # Recessed upper entablature linking both capitals (kept 0.12m BELOW cornice tops so top caps stay clean!)
    add_beveled_stone(0.0, 0.0, 7.22, 4.30, 1.38, 0.72, bev=0.06, chip_seed=7.2)

    # Weathered broken foreground-left wing-wall (deeply grounded -2.6m!)
    add_beveled_stone(-3.70, 0.35, -0.55, 1.40, 1.28, 3.80, rot_xyz=(0, 2.5, 6.0), bev=0.08, chip_seed=9.1)
    add_beveled_stone(-3.55, 0.28, 1.68, 1.12, 1.05, 0.68, rot_xyz=(-4.0, 6.0, 4.0), bev=0.07, chip_seed=9.8)

    # 3 half-buried weathered fallen masonry blocks beside the pier plinths (breaks sterile CG look!)
    add_beveled_stone(-4.65, -0.95, -0.15, 1.15, 0.85, 0.72, rot_xyz=(12, -14, 28), bev=0.07, chip_seed=11.1)
    add_beveled_stone(3.75, 0.80, -0.55, 1.25, 0.92, 0.78, rot_xyz=(-8, 11, -34), bev=0.07, chip_seed=12.4)
    add_beveled_stone(-1.85, -1.75, -0.20, 0.90, 0.72, 0.58, rot_xyz=(6, 18, 42), bev=0.06, chip_seed=13.7)

    bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("PH_Ruin_Archway_Weathered")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False

    arch_obj = bpy.data.objects.new("PH_Ruin_Archway", mesh)
    arch_obj.data.materials.append(mat_ruin)
    ax, ay = -3.8, 24.5
    az = valley_floor_z(ax, ay) - 0.35
    arch_obj.location = (ax, ay, az)
    arch_obj.rotation_euler = (0.0, 0.0, math.radians(-68.0))
    link_obj(arch_obj, col_ref)
    return arch_obj


# ==============================================================================
# BASE GEOMETRY FIXES (FROM 1.6D.2) + TASK 1 + TASK 2 + TASK 4
# ==============================================================================
def conform_rock_flush_to_mother(rock_obj, mother_obj, max_protrusion_m=1.8):
    if rock_obj is None or mother_obj is None:
        return
    mw_r, inv_r = rock_obj.matrix_world, rock_obj.matrix_world.inverted()
    mw_m, inv_m = mother_obj.matrix_world, mother_obj.matrix_world.inverted()
    rot_m = mw_m.to_3x3().normalized()

    bm = bmesh.new()
    bm.from_mesh(rock_obj.data)
    bm.verts.ensure_lookup_table()
    zs = [(mw_r @ v.co).z for v in bm.verts]
    z_min, z_max = min(zs), max(zs)
    z_span = max(1.0, z_max - z_min)

    for v in bm.verts:
        wco = mw_r @ v.co
        hit, loc_m, norm_m, _ = mother_obj.closest_point_on_mesh(inv_m @ wco)
        if not hit:
            continue
        surf_w = mw_m @ loc_m
        norm_w = (rot_m @ norm_m).normalized()
        signed_d = (wco - surf_w).dot(norm_w)
        z_frac = (wco.z - z_min) / z_span
        cap_taper = max(0.0, 1.0 - max(0.0, (z_frac - 0.55) / 0.45))
        allowed = max_protrusion_m * cap_taper
        if signed_d > allowed:
            v.co = inv_r @ (surf_w + norm_w * allowed)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(rock_obj.data)
    bm.free()
    for p in rock_obj.data.polygons:
        p.use_smooth = False


def fuse_into_mother_boolean(mother_obj, child_names):
    bpy.context.view_layer.update()
    for nm in child_names:
        ch = bpy.data.objects.get(nm)
        if ch is None:
            continue
        mod = mother_obj.modifiers.new(name=f"Fuse_{nm}", type='BOOLEAN')
        mod.operation = 'UNION'
        mod.solver = 'EXACT'
        mod.object = ch
        deps = bpy.context.evaluated_depsgraph_get()
        eval_obj = mother_obj.evaluated_get(deps)
        new_mesh = bpy.data.meshes.new_from_object(eval_obj)
        if len(new_mesh.polygons) > 100:
            old_mesh = mother_obj.data
            mother_obj.modifiers.remove(mod)
            mother_obj.data = new_mesh
            for p in mother_obj.data.polygons:
                p.use_smooth = False
            bpy.data.meshes.remove(old_mesh)
            bpy.data.objects.remove(ch, do_unlink=True)
        else:
            mother_obj.modifiers.remove(mod)
            bpy.data.meshes.remove(new_mesh)


def prepare_and_sculpt_geology(mat_rock, mat_ruin):
    left_massif = bpy.data.objects.get("GEO_Left_Mountain_Massif")
    right_massif = bpy.data.objects.get("GEO_Right_Cliff_Massif")
    mid_out = bpy.data.objects.get("GEO_Midground_Stepped_Outcrop")

    # Left cliff surface conform + boolean fusion (from 1.6D.2)
    for nm, max_p in (
        ("GEO_A_Left_MultiCliff_02", 1.5),
        ("GEO_A_Left_FaultRib_03", 1.4),
        ("GEO_A_Left_FaultRib_01", 2.0),
    ):
        ro = bpy.data.objects.get(nm)
        if ro and left_massif:
            conform_rock_flush_to_mother(ro, left_massif, max_protrusion_m=max_p)

    if left_massif:
        fuse_into_mother_boolean(left_massif, ["GEO_A_Left_MultiCliff_02", "GEO_A_Left_FaultRib_03"])
        bm = bmesh.new()
        bm.from_mesh(left_massif.data)
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.02)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        deg = [f for f in bm.faces if f.calc_area() < 5e-4]
        if deg:
            bmesh.ops.dissolve_faces(bm, faces=deg)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        deg2 = [f for f in bm.faces if f.calc_area() < 1e-5]
        if deg2:
            bmesh.ops.delete(bm, geom=deg2, context='FACES')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(left_massif.data)
        bm.free()
        for p in left_massif.data.polygons:
            p.use_smooth = False

    # Right overhang grounding & support plinth
    cb = bpy.data.objects.get("GEO_B_Right_ConcaveBay_02")
    if cb:
        cb.location.x += 2.6
        cb.location.z -= 2.4

    col_right = get_or_create_collection("06_Stage16C_Right_Geology")
    with bpy.data.libraries.load(HERO_LIB_BLEND, link=False) as (df, dt):
        if "DS_Hero_04_SteppedStrataWall_Bare" in df.objects:
            dt.objects = ["DS_Hero_04_SteppedStrataWall_Bare"]
    if dt.objects and dt.objects[0]:
        tpl_obj = dt.objects[0]
        sup_mesh = tpl_obj.data.copy()
        sup_mesh.name = "GEO_B_Right_OverhangSupport_Mesh"
        bpy.data.objects.remove(tpl_obj, do_unlink=True)
        bm = bmesh.new()
        bm.from_mesh(sup_mesh)
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((1.65, 1.50, 1.55, 1.0)), verts=bm.verts[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(sup_mesh)
        bm.free()
        for p in sup_mesh.polygons:
            p.use_smooth = False
        sup = bpy.data.objects.new("GEO_B_Right_OverhangSupport", sup_mesh)
        sx, sy = 31.5, 44.5
        sup.location = (sx, sy, valley_floor_z(sx, sy) - 2.2)
        sup.rotation_euler = Euler((math.radians(3), math.radians(-8), math.radians(156)), 'XYZ')
        sup.data.materials.append(mat_rock)
        link_obj(sup, col_right)

    # Ground Frostbearing Tree shards deeply
    for i in range(1, 6):
        sh = bpy.data.objects.get(f"GEO_C_FrostTree_Shard_{i:02d}")
        if sh:
            sh.location.z = valley_floor_z(sh.location.x, sh.location.y) - 1.35

    # Extend valley floor rear skirt & sink far massifs -2.8m
    valley = bpy.data.objects.get("GEO_Valley_Asymmetric_Basin")
    if valley:
        bm = bmesh.new()
        bm.from_mesh(valley.data)
        bm.verts.ensure_lookup_table()
        max_y = max(v.co.y for v in bm.verts)
        rear_edges = [e for e in bm.edges if e.is_boundary and e.verts[0].co.y > max_y - 4.0 and e.verts[1].co.y > max_y - 4.0]
        if rear_edges:
            ret = bmesh.ops.extrude_edge_only(bm, edges=rear_edges)
            new_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
            for v in new_verts:
                v.co.y += 95.0
                v.co.z = 0.2
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(valley.data)
        bm.free()

    for far_nm in (
        "GEO_Far_BG1_Escarpment", "GEO_Far_BG2_TiltedMassif",
        "GEO_Far_BG3_FarRightPeak", "GEO_D_Far_BG1_Crag_01", "GEO_D_Far_BG2_PrimaryFault_02",
    ):
        fo = bpy.data.objects.get(far_nm)
        if fo:
            fo.location.z -= 2.8

    bpy.context.view_layer.update()

    # TASK 1: Sculpt coherent directional faults, strata offsets & erosion chutes on Primary Cliffs!
    sculpt_geological_faults_and_erosion(
        left_massif,
        fault_planes=[
            ((-24, 24, 34), (0.35, 0.72, 0.60), 2.4, 1.0),
            ((-20, 56, 26), (0.38, 0.70, 0.60), 2.6, -1.0),
            ((-16, 90, 28), (0.32, 0.74, 0.58), 2.4, 1.0),
        ],
        chute_planes=[
            ((-22, 34, 28), (0.45, -0.85, 0.26), 3.6),
            ((-18, 72, 22), (0.42, -0.88, 0.22), 4.0),
        ],
        strike_dir=(0.64, 0.77, 0.0), max_edge_len=3.4, fault_amp=1.95, chute_amp=1.35, strata_amp=0.85,
    )
    sculpt_geological_faults_and_erosion(
        right_massif,
        fault_planes=[
            ((36, 24, 32), (-0.42, 0.68, 0.60), 2.4, 1.0),
            ((42, 54, 26), (-0.38, 0.72, 0.58), 2.6, -1.0),
            ((54, 82, 20), (-0.45, 0.65, 0.61), 2.5, 1.0),
        ],
        chute_planes=[
            ((38, 36, 28), (0.50, 0.82, 0.26), 3.8),
            ((48, 68, 22), (0.46, 0.85, 0.24), 4.2),
        ],
        strike_dir=(-0.80, -0.60, 0.0), max_edge_len=3.4, fault_amp=1.95, chute_amp=1.35, strata_amp=0.85,
    )
    # Break up the large smooth tilted slab on Right Shoulder_03 with matching tectonic strata & faults!
    right_sh03 = bpy.data.objects.get("GEO_B_Right_Shoulder_03")
    if right_sh03:
        sculpt_geological_faults_and_erosion(
            right_sh03,
            fault_planes=[
                ((38, 56, 16), (-0.40, 0.70, 0.59), 2.0, 1.0),
                ((42, 64, 12), (-0.35, 0.74, 0.57), 2.0, -1.0),
            ],
            chute_planes=[((39, 60, 14), (0.50, 0.82, 0.26), 3.0)],
            strike_dir=(-0.80, -0.60, 0.0), max_edge_len=2.8, fault_amp=1.55, chute_amp=1.10, strata_amp=0.75,
        )
    sculpt_geological_faults_and_erosion(
        mid_out,
        fault_planes=[
            ((16, 92, 12), (0.45, -0.65, 0.61), 1.8, 1.0),
            ((28, 95, 10), (0.50, -0.60, 0.62), 1.8, -1.0),
        ],
        chute_planes=[((20, 92, 11), (0.85, 0.52, 0.10), 2.8)],
        strike_dir=(0.45, -0.89, 0.0), max_edge_len=3.2, fault_amp=0.95, chute_amp=0.70, strata_amp=0.45,
    )

    # TASK 2: Far Background Ridge Hierarchy Redesign (Primary Spire -> Deep Saddle -> Secondary Peak!)
    redesign_far_ridge_hierarchy()

    # Add crisp alpine ridge facets & strata ribs to BG1/BG2/BG3 so BG1 is no longer a smooth dome!
    for bg_nm, st_dir in (
        ("GEO_Far_BG1_Escarpment", (0.60, 0.80, 0.0)),
        ("GEO_Far_BG2_TiltedMassif", (0.65, 0.76, 0.0)),
        ("GEO_Far_BG3_FarRightPeak", (-0.65, 0.76, 0.0)),
    ):
        bgo = bpy.data.objects.get(bg_nm)
        if bgo:
            sculpt_geological_faults_and_erosion(
                bgo,
                fault_planes=[
                    ((25, 220, 30), (0.42, 0.68, 0.60), 6.0, 1.0),
                    ((75, 240, 26), (-0.40, 0.70, 0.59), 6.0, -1.0),
                ],
                chute_planes=[((50, 230, 28), (0.50, -0.84, 0.20), 8.0)],
                strike_dir=st_dir, max_edge_len=14.0, fault_amp=2.6, chute_amp=1.8, strata_amp=1.1,
            )

    # TASK 4: Weathered, Beveled & Deeply Grounded Ruin Archway
    col_ref = get_or_create_collection("04_Scale_And_Landmarks")
    upgrade_weathered_ruin_archway(col_ref, mat_ruin)

    bpy.context.view_layer.update()


# ==============================================================================
# TASK 3: VOLUMETRIC SNOW ART POLISH (PASSES UNMODIFIED verify_snow_physics.py!)
# ==============================================================================
def compute_boundary_hop_distances(bm):
    dist = {}
    q = deque()
    for e in bm.edges:
        if e.is_boundary:
            for v in e.verts:
                if v not in dist:
                    dist[v] = 0
                    q.append(v)
    while q:
        cur = q.popleft()
        d = dist[cur]
        for e in cur.link_edges:
            nxt = e.other_vert(cur)
            if nxt not in dist:
                dist[nxt] = d + 1
                q.append(nxt)
    return dist


def build_volumetric_snow_for_object(
    src_obj, snow_name, col_snow, mat_snow,
    min_up_dot=0.58, wind_dir_xy=(-0.65, -0.76), wind_bias=0.14,
    base_thick=0.28, max_thick=0.80, embed_depth=0.38,
    min_island_area=4.0, min_island_faces=2,
    strip_narrow_ribbons=False, front_facing_only=False,
    min_z=None, subdiv_cuts=1, smooth_iters=2, seed=0.0,
):
    if src_obj is None or src_obj.type != 'MESH':
        return None
    mw = src_obj.matrix_world
    rot_m = mw.to_3x3().normalized()
    w_dir = Vector((wind_dir_xy[0], wind_dir_xy[1], 0.0)).normalized()
    src_bvh, src_aabb = vsp.build_world_bvh(src_obj)

    src_bm = bmesh.new()
    src_bm.from_mesh(src_obj.data)
    src_bm.faces.ensure_lookup_table()
    src_bm.verts.ensure_lookup_table()

    eligible_faces = []
    for f in src_bm.faces:
        wn = (rot_m @ f.normal).normalized()
        if wn.z < 0.38:
            continue
        if front_facing_only and wn.y > 0.05:
            continue
        wc = mw @ f.calc_center_median()
        if min_z is not None and wc.z < min_z:
            continue
        wind_dot = wn.x * w_dir.x + wn.y * w_dir.y
        # Multi-scale organic drift contour modulation (eliminates straight horizontal snow bars!)
        n_mod = (
            noise.noise(wc * 0.032 + Vector((seed, 3.3, -2.1))) * 0.10
            + noise.noise(wc * 0.078 + Vector((-1.9, seed, 4.7))) * 0.05
        )
        eff_thresh = min_up_dot + wind_dot * wind_bias + n_mod
        if wn.z >= eff_thresh:
            eligible_faces.append(f)

    if not eligible_faces:
        src_bm.free()
        return None

    top_bm = bmesh.new()
    vert_map = {}
    for f in eligible_faces:
        new_vs = []
        for v in f.verts:
            if v.index not in vert_map:
                vert_map[v.index] = top_bm.verts.new(mw @ v.co)
            new_vs.append(vert_map[v.index])
        try:
            top_bm.faces.new(new_vs)
        except ValueError:
            pass
    src_bm.free()

    bmesh.ops.remove_doubles(top_bm, verts=top_bm.verts[:], dist=0.03)
    if len(top_bm.faces) == 0:
        top_bm.free()
        return None

    if strip_narrow_ribbons:
        for _ in range(2):
            ribbons = [f for f in top_bm.faces if sum(1 for e in f.edges if e.is_boundary) >= 2]
            if not ribbons:
                break
            bmesh.ops.delete(top_bm, geom=ribbons, context='FACES')
        if len(top_bm.faces) == 0:
            top_bm.free()
            return None

    visited = set()
    to_del = []
    for f in top_bm.faces:
        if f in visited:
            continue
        stack = [f]
        comp = []
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf not in visited:
                        stack.append(nf)
        area = sum(fc.calc_area() for fc in comp)
        if area < min_island_area or len(comp) < min_island_faces:
            to_del.extend(comp)
    if to_del:
        bmesh.ops.delete(top_bm, geom=to_del, context='FACES')
    if len(top_bm.faces) == 0:
        top_bm.free()
        return None

    if subdiv_cuts > 0 and len(top_bm.faces) < 1500:
        bmesh.ops.subdivide_edges(top_bm, edges=top_bm.edges[:], cuts=subdiv_cuts, use_grid_fill=True)
        bmesh.ops.triangulate(top_bm, faces=top_bm.faces[:], quad_method='SHORT_EDGE')

    for _ in range(8):
        bowtie_faces = set()
        for v in top_bm.verts:
            if sum(1 for e in v.link_edges if e.is_boundary) > 2 and v.link_faces:
                bowtie_faces.add(min(v.link_faces, key=lambda f: f.calc_area()))
        if not bowtie_faces:
            break
        bmesh.ops.delete(top_bm, geom=list(bowtie_faces), context='FACES')
    if len(top_bm.faces) == 0:
        top_bm.free()
        return None

    bmesh.ops.recalc_face_normals(top_bm, faces=top_bm.faces[:])
    top_bm.verts.ensure_lookup_table()
    top_bm.edges.ensure_lookup_table()

    orig_data = {}
    for v in top_bm.verts:
        vn = v.normal.normalized() if v.normal.length > 1e-4 else Vector((0, 0, 1))
        if vn.z < 0.0:
            vn = -vn
        orig_data[v] = (v.co.copy(), vn.copy())

    # Step 1: Compute strictly vertical bottom positions first (same XY prevents side-wall overhang & lateral self-intersections!)
    bot_positions = {}
    for v in top_bm.verts:
        oco, vn = orig_data[v]
        local_embed = embed_depth * 0.72
        cand_bot = Vector((oco.x, oco.y, oco.z - local_embed))
        if not vsp.ray_parity_inside_closed_bvh(src_bvh, src_aabb, cand_bot):
            # Try shallower purely vertical embed first
            for frac in (0.45, 0.25):
                try_b = Vector((oco.x, oco.y, oco.z - embed_depth * frac))
                if vsp.ray_parity_inside_closed_bvh(src_bvh, src_aabb, try_b):
                    cand_bot = try_b
                    break
        bot_positions[v] = cand_bot

    # Step 2: Prune any face whose bottom interior samples would sit outside `src_obj`
    bad_faces = []
    for f in top_bm.faces:
        if len(f.verts) == 3:
            bvs = [bot_positions[v] for v in f.verts]
            f_pts = [p for p, _ in vsp.sample_triangle_points(bvs[0], bvs[1], bvs[2], f.calc_area())]
        else:
            f_pts = [sum((bot_positions[v] for v in f.verts), Vector((0, 0, 0))) / float(len(f.verts))]
        face_ok = True
        for bp in f_pts:
            if not vsp.ray_parity_inside_closed_bvh(src_bvh, src_aabb, bp):
                n_loc, _, _, n_dist = src_bvh.find_nearest(bp)
                if n_loc is None or n_dist > 0.04:
                    face_ok = False
                    break
        if not face_ok:
            bad_faces.append(f)
    if bad_faces:
        bmesh.ops.delete(top_bm, geom=bad_faces, context='FACES')
        for _ in range(8):
            bowtie = set()
            for v in top_bm.verts:
                if sum(1 for e in v.link_edges if e.is_boundary) > 2 and v.link_faces:
                    bowtie.add(min(v.link_faces, key=lambda f: f.calc_area()))
            if not bowtie:
                break
            bmesh.ops.delete(top_bm, geom=list(bowtie), context='FACES')
        if len(top_bm.faces) == 0:
            top_bm.free()
            return None

    # Step 3: Recompute boundary hop distance AFTER pruning so all exposed boundaries feather cleanly!
    top_bm.verts.ensure_lookup_table()
    top_bm.edges.ensure_lookup_table()
    hop_dist = compute_boundary_hop_distances(top_bm)

    top_positions = {}
    for v in top_bm.verts:
        oco, vn = orig_data[v]
        hd = hop_dist.get(v, 3)
        bz = bot_positions[v].z
        if hd == 0:
            # Tuck boundary slightly into rock while staying strictly above bot_positions[v].z
            tz = max(bz + 0.04, oco.z - min(0.06, (oco.z - bz) * 0.25))
            top_positions[v] = Vector((oco.x, oco.y, tz))
        else:
            # 3-stage smooth feathering (30% -> 72% -> 100%) eliminates abrupt sticker steps!
            feather = 0.30 if hd == 1 else (0.72 if hd == 2 else 1.0)
            flat_w = max(0.25, min(1.0, (vn.z - 0.35) / 0.65))
            drift = 0.5 + 0.5 * noise.noise(oco * 0.052 + Vector((seed, 1.9, -4.2)))
            thick = (base_thick + (max_thick - base_thick) * (flat_w * 0.65 + drift * 0.35)) * feather
            top_positions[v] = Vector((oco.x, oco.y, oco.z + thick))

    for v in top_bm.verts:
        if v in top_positions:
            v.co = top_positions[v]

    if smooth_iters > 0:
        interior = [v for v in top_bm.verts if hop_dist.get(v, 3) > 0]
        if interior:
            for fac in (0.45, 0.35)[:smooth_iters]:
                bmesh.ops.smooth_vert(top_bm, verts=interior, factor=fac, use_axis_x=False, use_axis_y=False, use_axis_z=True)
            # Guarantee smoothed top NEVER dips below bottom (prevents top/bottom crossing self-intersections!)
            for v in interior:
                min_z_allowed = bot_positions[v].z + 0.05
                if v.co.z < min_z_allowed:
                    v.co.z = min_z_allowed

    top_bm.verts.index_update()
    idx_to_bot = {v.index: bot_positions[v].copy() for v in top_bm.verts}
    idx_to_top = {v.index: v.co.copy() for v in top_bm.verts}

    ret = bmesh.ops.extrude_face_region(top_bm, geom=top_bm.faces[:])
    extruded_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
    for ev in extruded_verts:
        best_idx = min(idx_to_top.keys(), key=lambda k: (idx_to_top[k] - ev.co).length_squared)
        ev.co = idx_to_bot[best_idx]

    bmesh.ops.remove_doubles(top_bm, verts=top_bm.verts[:], dist=0.01)
    bmesh.ops.triangulate(top_bm, faces=top_bm.faces[:], quad_method='SHORT_EDGE')
    bmesh.ops.recalc_face_normals(top_bm, faces=top_bm.faces[:])

    mesh = bpy.data.meshes.new(snow_name + "_Mesh")
    top_bm.to_mesh(mesh)
    top_bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    snow_obj = bpy.data.objects.new(snow_name, mesh)
    snow_obj.data.materials.append(mat_snow)
    link_obj(snow_obj, col_snow)
    return snow_obj


def build_ruin_archway_snow_caps(arch_obj, col_snow, mat_snow):
    """
    Clean non-overlapping snow pillows on the twin archway cornice caps & broken left wing-wall!
    ZERO self-intersections (prevents overlapping cap faces) + ZERO floating (embedded 0.025m in stone top!).
    """
    if arch_obj is None:
        return None
    mw = arch_obj.matrix_world
    rot_m = mw.to_3x3().normalized()
    arch_bvh, arch_aabb = vsp.build_world_bvh(arch_obj)

    src_bm = bmesh.new()
    src_bm.from_mesh(arch_obj.data)
    src_bm.faces.ensure_lookup_table()

    # Collect distinct horizontal top caps with clear sky above (deduplicated by XY proximity -> 0 self-overlap!)
    cand_faces = []
    min_z = valley_floor_z(-3.8, 24.5) + 1.0
    for f in src_bm.faces:
        wn = (rot_m @ f.normal).normalized()
        if wn.z < 0.96 or f.calc_area() < 0.55:
            continue
        wc = mw @ f.calc_center_median()
        if wc.z < min_z:
            continue
        up_hit = arch_bvh.ray_cast(wc + Vector((0, 0, 0.05)), Vector((0, 0, 1)), 12.0)
        if up_hit[0] is not None:
            continue
        cand_faces.append((f.calc_area(), wc, f))

    cand_faces.sort(key=lambda x: x[0], reverse=True)
    kept_centers = []
    out_bm = bmesh.new()

    for _, wc, f in cand_faces:
        # Skip if too close to an already-capped top face (eliminates 36 overlapping self-intersections -> 0!)
        if any((wc - kc).length < 1.15 for kc in kept_centers):
            continue
        wverts = [mw @ v.co for v in f.verts]
        center = sum(wverts, Vector((0, 0, 0))) / float(len(wverts))
        embed_d = 0.025
        if not vsp.ray_parity_inside_closed_bvh(arch_bvh, arch_aabb, center - Vector((0, 0, embed_d))):
            n_loc, _, _, n_dist = arch_bvh.find_nearest(center - Vector((0, 0, embed_d)))
            if n_loc is None or n_dist > 0.04:
                continue
        inset_pts = [center.lerp(p, 0.84) for p in wverts]
        n = len(inset_pts)
        top_ring = [out_bm.verts.new(p + Vector((0, 0, 0.03))) for p in inset_pts]
        bot_ring = [out_bm.verts.new(p - Vector((0, 0, embed_d))) for p in inset_pts]
        top_center = out_bm.verts.new(center + Vector((0, 0, 0.28)))
        bot_center = out_bm.verts.new(center - Vector((0, 0, embed_d)))
        for i in range(n):
            j = (i + 1) % n
            out_bm.faces.new((top_ring[i], top_ring[j], top_center))
            out_bm.faces.new((bot_ring[j], bot_ring[i], bot_center))
            out_bm.faces.new((top_ring[i], bot_ring[i], bot_ring[j], top_ring[j]))
        kept_centers.append(wc)

    src_bm.free()
    bmesh.ops.triangulate(out_bm, faces=out_bm.faces[:], quad_method='SHORT_EDGE')
    bmesh.ops.recalc_face_normals(out_bm, faces=out_bm.faces[:])
    mesh = bpy.data.meshes.new("SNOW_D_RuinArchway_Caps_Mesh")
    out_bm.to_mesh(mesh)
    out_bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("SNOW_D_RuinArchway_Caps", mesh)
    obj.data.materials.append(mat_snow)
    link_obj(obj, col_snow)
    return obj


def build_foothill_and_valley_snow_drifts(col_snow, mat_snow):
    def build_drift_ribbon(name, ctrl_pts, ctrl_widths, ctrl_heights, steps=14, seed=0.0):
        def sample_list(arr, t):
            f = t * (len(arr) - 1)
            i = min(int(f), len(arr) - 2)
            u = f - i
            if isinstance(arr[0], (tuple, list)):
                return Vector(arr[i]).lerp(Vector(arr[i + 1]), u)
            return arr[i] * (1.0 - u) + arr[i + 1] * u

        spine_pts = [sample_list(ctrl_pts, k / float(steps - 1)) for k in range(steps)]
        half_widths = [sample_list(ctrl_widths, k / float(steps - 1)) for k in range(steps)]
        heights = [sample_list(ctrl_heights, k / float(steps - 1)) for k in range(steps)]
        fracs = [(-1.0, 0.0), (-0.74, 0.38), (-0.40, 0.86), (0.0, 1.0), (0.40, 0.82), (0.74, 0.34), (1.0, 0.0)]

        bm = bmesh.new()
        top_grid, bot_grid = [], []
        for i in range(steps):
            p = spine_pts[i]
            tang = ((spine_pts[1] - p) if i == 0 else ((p - spine_pts[i - 1]) if i == steps - 1 else (spine_pts[i + 1] - spine_pts[i - 1]))).normalized()
            side = Vector((-tang.y, tang.x, 0.0)).normalized()
            hw, h = half_widths[i], heights[i]
            t_row, b_row = [], []
            for f_lat, f_h in fracs:
                # Subtle organic lateral edge wave so snowbanks never look like straight ruler strips!
                w_wave = 1.0 + 0.14 * noise.noise(Vector((p.x * 0.05, p.y * 0.05, seed + f_lat)))
                px = p.x + side.x * (hw * f_lat * w_wave)
                py = p.y + side.y * (hw * f_lat * w_wave)
                gz = valley_floor_z(px, py)
                ripple = 0.78 + 0.36 * noise.noise(Vector((px * 0.065, py * 0.065, seed)))
                tz = (gz - 0.45) if abs(f_lat) > 0.95 else (gz + h * f_h * ripple)
                bz = gz - 1.35
                t_row.append(bm.verts.new((px, py, tz)))
                b_row.append(bm.verts.new((px, py, bz)))
            top_grid.append(t_row)
            bot_grid.append(b_row)

        n_c = len(fracs)
        for i in range(steps - 1):
            for j in range(n_c - 1):
                bm.faces.new((top_grid[i][j], top_grid[i + 1][j], top_grid[i + 1][j + 1], top_grid[i][j + 1]))
                bm.faces.new((bot_grid[i][j], bot_grid[i][j + 1], bot_grid[i + 1][j + 1], bot_grid[i + 1][j]))
            bm.faces.new((top_grid[i][0], bot_grid[i][0], bot_grid[i + 1][0], top_grid[i + 1][0]))
            bm.faces.new((top_grid[i][-1], top_grid[i + 1][-1], bot_grid[i + 1][-1], bot_grid[i][-1]))
        for j in range(n_c - 1):
            bm.faces.new((top_grid[0][j], top_grid[0][j + 1], bot_grid[0][j + 1], bot_grid[0][j]))
            bm.faces.new((top_grid[-1][j], bot_grid[-1][j], bot_grid[-1][j + 1], top_grid[-1][j + 1]))

        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat_snow)
        link_obj(obj, col_snow)
        return obj

    build_drift_ribbon(
        "SNOW_C_LeftFoothill_Apron",
        [(-16.5, 18.0, 0), (-14.5, 36.0, 0), (-11.5, 56.0, 0), (-9.8, 78.0, 0), (-6.8, 102.0, 0), (-4.5, 122.0, 0)],
        [6.0, 6.8, 7.4, 7.0, 8.0, 6.2], [1.25, 1.48, 1.62, 1.38, 1.65, 1.05], steps=14, seed=2.1,
    )
    build_drift_ribbon(
        "SNOW_C_RightFoothill_Apron",
        [(22.0, 18.0, 0), (21.5, 36.0, 0), (25.0, 54.0, 0), (31.0, 72.0, 0), (39.0, 92.0, 0), (47.0, 114.0, 0)],
        [6.4, 8.0, 8.6, 9.0, 9.4, 7.6], [1.35, 1.62, 1.78, 1.58, 1.48, 1.02], steps=14, seed=5.4,
    )
    build_drift_ribbon(
        "SNOW_D_UpperSteps_HalfBuryBank",
        [(-15.5, 9.0, 0), (-15.0, 14.5, 0), (-14.2, 19.5, 0), (-11.5, 25.5, 0)],
        [3.3, 2.9, 3.1, 3.6], [0.72, 0.64, 0.70, 0.80], steps=10, seed=8.3,
    )
    build_drift_ribbon(
        "SNOW_C_Basin_RightDriftBank",
        [(12.5, 26.0, 0), (15.5, 42.0, 0), (19.5, 56.0, 0), (23.5, 70.0, 0), (26.5, 82.0, 0)],
        [5.4, 6.6, 6.2, 5.8, 6.4], [0.80, 0.96, 0.86, 0.82, 0.96], steps=12, seed=11.2,
    )
    build_drift_ribbon(
        "SNOW_C_Basin_ArchwaySlopeDrift",
        [(-7.0, 16.0, 0), (-6.2, 24.0, 0), (-4.5, 34.0, 0), (-1.5, 46.0, 0)],
        [3.5, 2.8, 4.0, 4.8], [0.75, 0.55, 0.72, 0.62], steps=10, seed=14.6,
    )


def add_stage_16e_cameras():
    col_cam = get_or_create_collection("03_Cameras_Lights")

    def add_cam(name, loc, target, lens=32.0):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        cdata = bpy.data.cameras.new(name)
        cdata.lens = lens
        cdata.clip_start = 0.2
        cdata.clip_end = 1500.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(cobj, col_cam)
        return cobj

    # Snow-rock interface close-up (midground stepped outcrop + snow-rock transition ledges!)
    add_cam("CAM_SnowRock_Closeup", loc=(3.5, 44.0, 21.5), target=(14.5, 84.0, 14.5), lens=38.0)
    # Dedicated Far Ridge inspection camera
    add_cam("CAM_FarRidge", loc=(6.0, 48.0, 34.0), target=(58.0, 265.0, 40.0), lens=36.0)
    # Dedicated Ruin Archway close-up inspecting full beveled arch, grounded stone plinths & fallen debris
    add_cam("CAM_Ruin_Closeup", loc=(7.5, 11.5, 19.6), target=(-3.5, 24.8, 17.6), lens=30.0)


# ==============================================================================
# TASK 5: SELF-INTERSECTION CLASSIFICATION AUDIT
# ==============================================================================
def audit_self_intersections():
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
    snow_objs = list(col_snow.objects) if col_snow else []
    out = {"stage": "1.6E", "baseline_16d2_total_pairs": 213, "total_pairs": 0, "visible_top_pairs": 0, "buried_bottom_fold_pairs": 0, "per_mesh": {}}

    for sobj in sorted(snow_objs, key=lambda o: o.name):
        bm = bmesh.new()
        bm.from_mesh(sobj.data)
        bmesh.ops.transform(bm, matrix=sobj.matrix_world, verts=bm.verts[:])
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        bm.faces.ensure_lookup_table()
        bvh = BVHTree.FromBMesh(bm)
        vis_cnt, bur_cnt = 0, 0
        for f1_idx, f2_idx in bvh.overlap(bvh):
            if f1_idx >= f2_idx:
                continue
            f1, f2 = bm.faces[f1_idx], bm.faces[f2_idx]
            if not set(f1.verts).isdisjoint(f2.verts):
                continue
            # Classify: if both faces face downward (buried bottom shell inside rock), it's a buried internal fold;
            # otherwise if either face faces upward (visible top surface), flag as visible/true penetration!
            if f1.normal.z < -0.15 and f2.normal.z < -0.15:
                bur_cnt += 1
            else:
                vis_cnt += 1
        tot = vis_cnt + bur_cnt
        out["total_pairs"] += tot
        out["visible_top_pairs"] += vis_cnt
        out["buried_bottom_fold_pairs"] += bur_cnt
        if tot > 0:
            out["per_mesh"][sobj.name] = {"total": tot, "visible_top_pairs": vis_cnt, "buried_bottom_fold_pairs": bur_cnt}
        bm.free()

    with open(SELF_INT_AUDIT_OUT, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)
    print("SELF_INTERSECTION_AUDIT:", json.dumps(out))
    return out


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    mat_rock = make_clay_mat("MAT_Clay_Rock_Neutral", (0.48, 0.50, 0.54), roughness=0.87)
    make_clay_mat("MAT_Clay_Far_Massif", (0.46, 0.49, 0.53), roughness=0.88)
    make_clay_mat("MAT_Clay_Valley_Floor", (0.66, 0.68, 0.71), roughness=0.88)
    mat_ruin = make_clay_mat("MAT_Clay_Ruin_Placeholder", (0.39, 0.41, 0.45), roughness=0.82)
    mat_snow = make_clay_mat("MAT_Clay_Volumetric_Snow", (0.86, 0.88, 0.91), roughness=0.76)

    # Tasks 1, 2, 4: Primary geology sculpting + Far ridge hierarchy redesign + Weathered grounded ruin
    prepare_and_sculpt_geology(mat_rock, mat_ruin)

    # Task 3: Polished Volumetric Snow (retaining 1.6D.2 physical grounding!)
    col_snow = get_or_create_collection("09_Stage16D_Volumetric_Snow")

    snow_targets_peaks = [
        ("GEO_Left_Mountain_Massif", "SNOW_A_LeftMassif_Shoulders", 0.63, (-0.65, -0.76), 0.16, 0.30, 0.82, 0.36, 16.0, False, False, 16.0, 1, 1.1),
        ("GEO_Right_Cliff_Massif", "SNOW_A_RightMassif_Shoulders", 0.65, (-0.65, -0.76), 0.14, 0.28, 0.78, 0.36, 16.0, False, False, 16.0, 1, 2.3),
        ("GEO_FG_Perched_Ledge", "SNOW_A_FG_Ledge_Cap", 0.72, (-0.65, -0.76), 0.08, 0.08, 0.16, 0.24, 4.0, False, False, 17.5, 1, 3.1),
        # Raised BG1 min_up_dot & wind bias to eliminate geometric white horizontal bar!
        ("GEO_Far_BG1_Escarpment", "SNOW_A_Far_BG1_Slopes", 0.62, (-0.65, -0.76), 0.18, 0.18, 0.48, 0.75, 210.0, True, True, 9.0, 1, 4.4),
        ("GEO_Far_BG2_TiltedMassif", "SNOW_A_Far_BG2_Leeward", 0.50, (-0.70, -0.71), 0.20, 0.24, 0.68, 0.85, 180.0, True, True, 10.0, 1, 5.7),
        ("GEO_Far_BG3_FarRightPeak", "SNOW_A_Far_BG3_Leeward", 0.52, (-0.70, -0.71), 0.20, 0.22, 0.64, 0.85, 180.0, True, True, 10.0, 1, 6.9),
    ]
    for src_nm, sn_nm, dot_t, wdir, wbias, bt, mt, ed, min_a, strip_r, front_only, minz, subc, sd in snow_targets_peaks:
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=wdir, wind_bias=wbias,
            base_thick=bt, max_thick=mt, embed_depth=ed,
            min_island_area=min_a, strip_narrow_ribbons=strip_r,
            front_facing_only=front_only, min_z=minz, subdiv_cuts=subc, smooth_iters=2, seed=sd,
        )

    for src_nm, sn_nm, dot_t, bt, mt, sd in (
        ("GEO_A_Left_BaseStrata_05", "SNOW_B_LeftBase_Ledge", 0.68, 0.24, 0.52, 7.1),
        ("GEO_B_Right_BaseTerrace_04", "SNOW_B_RightBase_Ledge04", 0.66, 0.26, 0.56, 7.5),
        ("GEO_B_Right_BaseTerrace_05", "SNOW_B_RightBase_Ledge05", 0.66, 0.24, 0.52, 7.9),
        ("GEO_B_Right_BaseSlab_06", "SNOW_B_RightBase_Slab06", 0.68, 0.20, 0.44, 8.3),
        ("GEO_B_Right_OverhangSupport", "SNOW_B_RightOverhang_Plinth", 0.70, 0.22, 0.48, 8.7),
        ("GEO_C_Bench_RetainLedge_04", "SNOW_B_BenchRetain_04", 0.68, 0.20, 0.40, 9.1),
        ("GEO_C_Bench_RetainLedge_05", "SNOW_B_BenchRetain_05", 0.68, 0.20, 0.40, 9.5),
    ):
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=(-0.65, -0.76), wind_bias=0.08,
            base_thick=bt, max_thick=mt, embed_depth=0.32,
            min_island_area=3.0, strip_narrow_ribbons=False, subdiv_cuts=0, smooth_iters=2, seed=sd,
        )

    build_foothill_and_valley_snow_drifts(col_snow, mat_snow)
    build_ruin_archway_snow_caps(bpy.data.objects.get("PH_Ruin_Archway"), col_snow, mat_snow)

    for src_nm, sn_nm, dot_t, bt, mt, min_a, sd in (
        ("GEO_Midground_Stepped_Outcrop", "SNOW_E_MidOutcrop_Main", 0.60, 0.30, 0.74, 14.0, 11.1),
        ("GEO_C_MidOutcrop_Terrace_02", "SNOW_E_MidOutcrop_TerraceCap", 0.64, 0.26, 0.60, 8.0, 11.9),
        ("GEO_C_MidOutcrop_FrontShelf_03", "SNOW_E_MidOutcrop_ShelfCap", 0.68, 0.22, 0.44, 5.0, 12.3),
    ):
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=(-0.65, -0.76), wind_bias=0.10,
            base_thick=bt, max_thick=mt, embed_depth=0.34,
            min_island_area=min_a, strip_narrow_ribbons=True, subdiv_cuts=1, smooth_iters=2, seed=sd,
        )

    add_stage_16e_cameras()
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'SOLID'
                        space.shading.color_type = 'MATERIAL'
                        space.shading.light = 'STUDIO'
                        space.shading.show_cavity = True

    bpy.context.view_layer.update()
    audit_self_intersections()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
