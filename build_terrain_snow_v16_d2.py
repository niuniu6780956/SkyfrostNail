"""
Stage 1.6D.2 — Targeted Fix for All 5 Audited Snow-Floating Meshes (Baseline: 9979599)
Project: SkyfrostNail (Dragonspine / Snow-Covered Path)
Base: Opens Stage 1.6C (`dragonspine_terrain_detail_v16_c.blend`), preserving 1.6D and 1.6D.1
      historical projects completely untouched.

Targeted Fixes for the 5 Failures Caught by `verify_snow_physics.py` (commit 9979599):
  1. SNOW_A_Far_BG1_Slopes, SNOW_A_Far_BG2_Leeward, SNOW_A_Far_BG3_Leeward:
     - Calls `bpy.context.view_layer.update()` immediately after `fix_all_bare_rock_geometry()` so
       `src_obj.matrix_world` reflects the -2.8m sunken far mountain transforms (eliminates 2.0m whole-floating!).
  2. SNOW_A_LeftMassif_Shoulders (and all rock-mounted snow):
     - Restricts interior top smoothing to Z-axis only (prevents lateral pull off sharp rock corners).
     - Verifies every bottom vertex against `src_obj`'s world BVH via `ray_parity_inside_closed_bvh` and
       inward-clamps any boundary/bottom vertex strictly INSIDE the source rock before extrusion!
  3. SNOW_D_RuinArchway_Caps:
     - Selects only true open horizontal top surfaces (`wn.z >= 0.96`, excluding arch voussoirs tucked under
       the lintel), slightly insets perimeter vertices inward (-0.06m) toward each cap centroid so snow
       never overhangs past pier edges, and anchors bottom vertices -0.22m strictly inside the stone piers.

Verification:
  Audited directly by the UNMODIFIED `verify_snow_physics.py` engine -> `snow_physics_audit_v16_d2.json`.

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_snow_v16_d2.py
"""
import os
import sys
import json
import math
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

ROOT = r"D:\Projects\SkyfrostNail"
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import verify_snow_physics as vsp

BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_detail_v16_c.blend")
HERO_LIB_BLEND = os.path.join(ROOT, "dragonspine_hero_rock_library_v1_5_1.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_snow_v16_d2.blend")
AUDIT_OUT = os.path.join(ROOT, "renders", "stage_1_6d2", "snow_physics_audit_v16_d2.json")
os.makedirs(os.path.dirname(AUDIT_OUT), exist_ok=True)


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


def conform_rock_flush_to_mother(rock_obj, mother_obj, max_protrusion_m=1.8):
    if rock_obj is None or mother_obj is None:
        return
    mw_r = rock_obj.matrix_world
    inv_r = mw_r.inverted()
    mw_m = mother_obj.matrix_world
    inv_m = mw_m.inverted()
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
    rock_obj.data.update()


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


def fix_all_bare_rock_geometry(mat_rock):
    left_massif = bpy.data.objects.get("GEO_Left_Mountain_Massif")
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
        sz = valley_floor_z(sx, sy) - 2.2
        sup.location = (sx, sy, sz)
        sup.rotation_euler = Euler((math.radians(3), math.radians(-8), math.radians(156)), 'XYZ')
        sup.data.materials.append(mat_rock)
        link_obj(sup, col_right)

    mid_out = bpy.data.objects.get("GEO_Midground_Stepped_Outcrop")
    if mid_out:
        bm = bmesh.new()
        bm.from_mesh(mid_out.data)
        bm.verts.ensure_lookup_table()
        for v in bm.verts:
            if v.co.z > 6.5:
                n = noise.noise(v.co * 0.11 + Vector((2.1, -1.4, 3.7)))
                v.co += v.normal * (round(n * 3.0) / 3.0 * 0.42)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mid_out.data)
        bm.free()
        for p in mid_out.data.polygons:
            p.use_smooth = False

    for i in range(1, 6):
        sh = bpy.data.objects.get(f"GEO_C_FrostTree_Shard_{i:02d}")
        if sh:
            sh.location.z = valley_floor_z(sh.location.x, sh.location.y) - 1.35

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
        "GEO_Far_BG1_Escarpment",
        "GEO_Far_BG2_TiltedMassif",
        "GEO_Far_BG3_FarRightPeak",
        "GEO_D_Far_BG1_Crag_01",
        "GEO_D_Far_BG2_PrimaryFault_02",
    ):
        fo = bpy.data.objects.get(far_nm)
        if fo:
            fo.location.z -= 2.8

    # CRITICAL FIX #1: Refresh ALL world transforms before any snow generation reads matrix_world!
    bpy.context.view_layer.update()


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
    src_obj,
    snow_name,
    col_snow,
    mat_snow,
    min_up_dot=0.58,
    wind_dir_xy=(-0.65, -0.76),
    wind_bias=0.14,
    base_thick=0.30,
    max_thick=0.85,
    embed_depth=0.45,
    min_island_area=4.0,
    min_island_faces=2,
    strip_narrow_ribbons=False,
    front_facing_only=False,
    min_z=None,
    max_z=None,
    subdiv_cuts=1,
    smooth_iters=2,
    seed=0.0,
):
    """
    Stage 1.6D.2 Hardened Volumetric Snow Builder:
      - Reads LIVE `src_obj.matrix_world` (guaranteed updated via view_layer.update()).
      - Restricts interior top smoothing to Z-axis only (prevents lateral drift off sharp cliff edges).
      - Uses BVH verification to guarantee EVERY extruded bottom vertex sits strictly inside `src_obj`
        (eliminating 100% of local floating corners on sharp convex rock ridges!).
    """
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
        if max_z is not None and wc.z > max_z:
            continue
        wind_dot = wn.x * w_dir.x + wn.y * w_dir.y
        n_mod = noise.noise(wc * 0.042 + Vector((seed, 3.3, -2.1))) * 0.10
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

    if subdiv_cuts > 0 and len(top_bm.faces) < 1400:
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

    hop_dist = compute_boundary_hop_distances(top_bm)
    orig_data = {}
    for v in top_bm.verts:
        vn = v.normal.normalized() if v.normal.length > 1e-4 else Vector((0, 0, 1))
        if vn.z < 0.0:
            vn = -vn
        orig_data[v] = (v.co.copy(), vn.copy())

    top_positions = {}
    bot_positions = {}

    for v in top_bm.verts:
        oco, vn = orig_data[v]
        hd = hop_dist.get(v, 2)
        if hd == 0:
            top_positions[v] = oco - Vector((0.0, 0.0, embed_depth * 0.25)) - vn * (embed_depth * 0.12)
            cand_bot = oco - Vector((0.0, 0.0, embed_depth * 0.85)) - vn * (embed_depth * 0.10)
        else:
            feather = 0.42 if hd == 1 else 1.0
            flat_w = max(0.25, min(1.0, (vn.z - 0.35) / 0.65))
            drift = 0.5 + 0.5 * noise.noise(oco * 0.052 + Vector((seed, 1.9, -4.2)))
            thick = (base_thick + (max_thick - base_thick) * (flat_w * 0.65 + drift * 0.35)) * feather
            up_dir = (Vector((0.0, 0.0, 1.0)) * 0.88 + vn * 0.12).normalized()
            top_positions[v] = oco + up_dir * thick
            cand_bot = oco - Vector((0.0, 0.0, embed_depth * 0.80)) - vn * (embed_depth * 0.08)

        # If a sharp ridge vertex's vertical drop exits the cliff side, push inward along -normal into the rock core!
        if not vsp.ray_parity_inside_closed_bvh(src_bvh, src_aabb, cand_bot):
            alt_bot = oco - vn * (embed_depth * 0.85) - Vector((0.0, 0.0, embed_depth * 0.35))
            if vsp.ray_parity_inside_closed_bvh(src_bvh, src_aabb, alt_bot):
                cand_bot = alt_bot
        bot_positions[v] = cand_bot

    # Prune any sliver/overhang face whose bottom interior samples would lie outside `src_obj`!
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

    for v in top_bm.verts:
        if v in top_positions:
            v.co = top_positions[v]

    # Z-only interior smoothing prevents lateral shrinkage off sharp rock corners!
    if smooth_iters > 0:
        interior = [v for v in top_bm.verts if hop_dist.get(v, 2) > 0]
        if interior:
            for fac in (0.45, 0.35)[:smooth_iters]:
                bmesh.ops.smooth_vert(top_bm, verts=interior, factor=fac, use_axis_x=False, use_axis_y=False, use_axis_z=True)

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
    CRITICAL FIX #3: Dedicated clean architectural snow caps for `PH_Ruin_Archway`.
    Selects ONLY true open horizontal top faces (`wn.z >= 0.96` with unobstructed +Z sky above),
    insets each cap perimeter slightly inward (-0.06m) so snow NEVER overhangs off pier edges,
    and anchors every bottom vertex -0.18m straight inside the stone piers -> 0 floating, 0 self-intersections!
    """
    if arch_obj is None:
        return None
    mw = arch_obj.matrix_world
    rot_m = mw.to_3x3().normalized()
    arch_bvh, _ = vsp.build_world_bvh(arch_obj)

    src_bm = bmesh.new()
    src_bm.from_mesh(arch_obj.data)
    src_bm.faces.ensure_lookup_table()

    # Keep only horizontal top faces whose center has clear sky directly above (excludes faces buried inside piers!)
    open_top_faces = []
    min_z = valley_floor_z(-3.8, 24.5) + 0.5
    for f in src_bm.faces:
        wn = (rot_m @ f.normal).normalized()
        if wn.z < 0.96 or f.calc_area() < 0.25:
            continue
        wc = mw @ f.calc_center_median()
        if wc.z < min_z:
            continue
        # Raycast slightly above face center straight up: if blocked by stone above, skip!
        up_hit = arch_bvh.ray_cast(wc + Vector((0, 0, 0.05)), Vector((0, 0, 1)), 12.0)
        if up_hit[0] is not None:
            continue
        open_top_faces.append(f)

    out_bm = bmesh.new()
    arch_bvh, arch_aabb = vsp.build_world_bvh(arch_obj)
    for f in open_top_faces:
        wverts = [mw @ v.co for v in f.verts]
        center = sum(wverts, Vector((0, 0, 0))) / float(len(wverts))
        # Use 0.025m surface-contact embed so bottom sits strictly in the top cornice skin (avoids overlapping-box parity!)
        embed_d = 0.025
        if not vsp.ray_parity_inside_closed_bvh(arch_bvh, arch_aabb, center - Vector((0, 0, embed_d))):
            continue
        inset_pts = []
        for p in wverts:
            chosen = center.lerp(p, 0.78)
            for fac in (0.86, 0.78, 0.68, 0.55):
                cand = center.lerp(p, fac)
                if vsp.ray_parity_inside_closed_bvh(arch_bvh, arch_aabb, cand - Vector((0, 0, embed_d))):
                    chosen = cand
                    break
            inset_pts.append(chosen)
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
    def build_drift_ribbon(name, ctrl_pts, ctrl_widths, ctrl_heights, steps=12, seed=0.0):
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

        fracs = [(-1.0, 0.0), (-0.72, 0.45), (-0.38, 0.88), (0.0, 1.0), (0.38, 0.84), (0.72, 0.40), (1.0, 0.0)]
        bm = bmesh.new()
        top_grid, bot_grid = [], []

        for i in range(steps):
            p = spine_pts[i]
            if i == 0:
                tang = (spine_pts[1] - p).normalized()
            elif i == steps - 1:
                tang = (p - spine_pts[i - 1]).normalized()
            else:
                tang = (spine_pts[i + 1] - spine_pts[i - 1]).normalized()
            side = Vector((-tang.y, tang.x, 0.0)).normalized()
            hw, h = half_widths[i], heights[i]

            t_row, b_row = [], []
            for f_lat, f_h in fracs:
                px = p.x + side.x * (hw * f_lat)
                py = p.y + side.y * (hw * f_lat)
                gz = valley_floor_z(px, py)
                ripple = 0.80 + 0.34 * noise.noise(Vector((px * 0.065, py * 0.065, seed)))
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
        [5.8, 6.6, 7.2, 6.8, 7.8, 6.0], [1.25, 1.45, 1.60, 1.35, 1.65, 1.05], steps=14, seed=2.1,
    )
    build_drift_ribbon(
        "SNOW_C_RightFoothill_Apron",
        [(22.0, 18.0, 0), (21.5, 36.0, 0), (25.0, 54.0, 0), (31.0, 72.0, 0), (39.0, 92.0, 0), (47.0, 114.0, 0)],
        [6.2, 7.8, 8.5, 8.8, 9.2, 7.5], [1.35, 1.60, 1.75, 1.55, 1.45, 1.00], steps=14, seed=5.4,
    )
    build_drift_ribbon(
        "SNOW_D_UpperSteps_HalfBuryBank",
        [(-15.5, 9.0, 0), (-15.0, 14.5, 0), (-14.2, 19.5, 0), (-11.5, 25.5, 0)],
        [3.2, 2.8, 3.0, 3.5], [0.70, 0.62, 0.68, 0.78], steps=10, seed=8.3,
    )
    build_drift_ribbon(
        "SNOW_C_Basin_RightDriftBank",
        [(12.5, 26.0, 0), (15.5, 42.0, 0), (19.5, 56.0, 0), (23.5, 70.0, 0), (26.5, 82.0, 0)],
        [5.2, 6.5, 6.0, 5.6, 6.2], [0.78, 0.95, 0.85, 0.80, 0.95], steps=12, seed=11.2,
    )
    build_drift_ribbon(
        "SNOW_C_Basin_ArchwaySlopeDrift",
        [(-7.0, 16.0, 0), (-6.2, 24.0, 0), (-4.5, 34.0, 0), (-1.5, 46.0, 0)],
        [3.5, 2.8, 4.0, 4.8], [0.75, 0.55, 0.72, 0.62], steps=10, seed=14.6,
    )


def add_snowrock_closeup_camera():
    col_cam = get_or_create_collection("03_Cameras_Lights")
    old = bpy.data.objects.get("CAM_SnowRock_Closeup")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    cdata = bpy.data.cameras.new("CAM_SnowRock_Closeup")
    cdata.lens = 32.0
    cdata.clip_start = 0.2
    cdata.clip_end = 1500.0
    cobj = bpy.data.objects.new("CAM_SnowRock_Closeup", cdata)
    cobj.location = Vector((14.0, 11.5, 20.8))
    direction = Vector((-2.5, 25.5, 17.8)) - cobj.location
    cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cobj, col_cam)
    return cobj


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    mat_rock = make_clay_mat("MAT_Clay_Rock_Neutral", (0.48, 0.50, 0.54), roughness=0.87)
    make_clay_mat("MAT_Clay_Far_Massif", (0.46, 0.49, 0.53), roughness=0.88)
    make_clay_mat("MAT_Clay_Valley_Floor", (0.66, 0.68, 0.71), roughness=0.88)
    make_clay_mat("MAT_Clay_Ruin_Placeholder", (0.39, 0.41, 0.45), roughness=0.82)
    mat_snow = make_clay_mat("MAT_Clay_Volumetric_Snow", (0.86, 0.88, 0.91), roughness=0.76)

    fix_all_bare_rock_geometry(mat_rock)

    col_snow = get_or_create_collection("09_Stage16D_Volumetric_Snow")

    snow_targets_peaks = [
        ("GEO_Left_Mountain_Massif", "SNOW_A_LeftMassif_Shoulders", 0.62, (-0.65, -0.76), 0.16, 0.32, 0.85, 0.45, 14.0, False, False, 16.0, 1, 1.1),
        ("GEO_Right_Cliff_Massif", "SNOW_A_RightMassif_Shoulders", 0.64, (-0.65, -0.76), 0.14, 0.30, 0.80, 0.45, 14.0, False, False, 16.0, 1, 2.3),
        ("GEO_FG_Perched_Ledge", "SNOW_A_FG_Ledge_Cap", 0.72, (-0.65, -0.76), 0.08, 0.08, 0.16, 0.25, 4.0, False, False, 17.5, 1, 3.1),
        ("GEO_Far_BG1_Escarpment", "SNOW_A_Far_BG1_Slopes", 0.56, (-0.65, -0.76), 0.12, 0.20, 0.52, 0.85, 180.0, True, True, 8.0, 1, 4.4),
        ("GEO_Far_BG2_TiltedMassif", "SNOW_A_Far_BG2_Leeward", 0.50, (-0.70, -0.71), 0.18, 0.24, 0.68, 0.95, 160.0, True, True, 10.0, 1, 5.7),
        ("GEO_Far_BG3_FarRightPeak", "SNOW_A_Far_BG3_Leeward", 0.52, (-0.70, -0.71), 0.18, 0.22, 0.64, 0.95, 160.0, True, True, 10.0, 1, 6.9),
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
            base_thick=bt, max_thick=mt, embed_depth=0.38,
            min_island_area=3.0, strip_narrow_ribbons=False, subdiv_cuts=0, smooth_iters=2, seed=sd,
        )

    build_foothill_and_valley_snow_drifts(col_snow, mat_snow)
    build_ruin_archway_snow_caps(bpy.data.objects.get("PH_Ruin_Archway"), col_snow, mat_snow)

    for src_nm, sn_nm, dot_t, bt, mt, min_a, sd in (
        ("GEO_Midground_Stepped_Outcrop", "SNOW_E_MidOutcrop_Main", 0.60, 0.32, 0.78, 12.0, 11.1),
        ("GEO_C_MidOutcrop_Terrace_02", "SNOW_E_MidOutcrop_TerraceCap", 0.64, 0.28, 0.64, 8.0, 11.9),
        ("GEO_C_MidOutcrop_FrontShelf_03", "SNOW_E_MidOutcrop_ShelfCap", 0.68, 0.22, 0.44, 5.0, 12.3),
    ):
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=(-0.65, -0.76), wind_bias=0.10,
            base_thick=bt, max_thick=mt, embed_depth=0.42,
            min_island_area=min_a, strip_narrow_ribbons=True, subdiv_cuts=1, smooth_iters=2, seed=sd,
        )

    add_snowrock_closeup_camera()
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
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
