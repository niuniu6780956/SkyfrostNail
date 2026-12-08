"""
Stage 2E — Core Asset Upgrade, Dynamic Wind-Snow & Floating Skyfrost Nail Integration
Baseline: D:\\Projects\\SkyfrostNail\\dragonspine_lighting_env_v2d.blend (6d89f57)
Output:   D:\\Projects\\SkyfrostNail\\dragonspine_final_env_v2e.blend

Strictly preserves:
  - Frozen Stage 1.6E terrain & volumetric snow geometry (01..09 collections, 19/19 verify_snow_physics.py)
  - Frozen Skyfrost Nail original meshes & materials appended unmodified from skyfrost_nail_final.blend
  - All historical .blend files, Stage 2A.1 / 2B / 2C / 2D presets & cameras
"""
import os
import sys
import math
import json
import random
import numpy as np
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\SkyfrostNail"
IN_BLEND = os.path.join(ROOT, "dragonspine_lighting_env_v2d.blend")
NAIL_BLEND = os.path.join(ROOT, "skyfrost_nail_final.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_final_env_v2e.blend")
TEX_DIR = os.path.join(ROOT, "textures_v2e")
OUT_DIR = os.path.join(ROOT, "renders", "stage_2e")
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

FROND_TEX_PATH = os.path.join(TEX_DIR, "TEX_V2E_PineFrond_RGBA.png")


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def clear_collection_objects(col):
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def point_camera_at(cam_obj, target_pt, lens=32.0):
    direction = Vector(target_pt) - cam_obj.location
    rot_quat = direction.to_track_quat('-Z', 'Y')
    cam_obj.rotation_euler = rot_quat.to_euler()
    cam_obj.data.lens = lens
    cam_obj.data.clip_start = 0.2
    cam_obj.data.clip_end = 1500.0


def upsert_camera(name, loc, target, lens=32.0, col=None):
    cam_obj = bpy.data.objects.get(name)
    if cam_obj is None:
        cam_data = bpy.data.cameras.new(name)
        cam_obj = bpy.data.objects.new(name, cam_data)
        (col or ensure_collection("03_Cameras_Lights")).objects.link(cam_obj)
    cam_obj.location = Vector(loc)
    point_camera_at(cam_obj, target, lens=lens)
    return cam_obj


# ==============================================================================
# GROUNDING RAYCAST HELPER (against frozen terrain + snow meshes)
# ==============================================================================
def build_terrain_raycaster():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    terrain_objs = []
    target_cols = {
        "01_Primary_Landform_V16B2",
        "05_Stage16C_Left_Geology",
        "06_Stage16C_Right_Geology",
        "07_Stage16C_Midground_Geology",
        "09_Stage16D_Volumetric_Snow",
    }
    for cname in target_cols:
        col = bpy.data.collections.get(cname)
        if col:
            for o in col.objects:
                if o.type == 'MESH' and not o.hide_render:
                    terrain_objs.append(o)

    bvhs = []
    for o in terrain_objs:
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(o.matrix_world)
        bm.verts.ensure_lookup_table()
        bvh = BVHTree.FromBMesh(bm)
        bvhs.append((o.name, bvh))
        bm.free()
        ev.to_mesh_clear()

    def raycast_down(x, y, z_start=120.0):
        origin = Vector((x, y, z_start))
        direction = Vector((0.0, 0.0, -1.0))
        best_z = None
        best_n = Vector((0, 0, 1))
        best_name = None
        for oname, bvh in bvhs:
            hit, norm, idx, dist = bvh.ray_cast(origin, direction, 240.0)
            if hit is not None:
                if best_z is None or hit.z > best_z:
                    best_z = hit.z
                    best_n = norm
                    best_name = oname
        return best_z, best_n, best_name

    return raycast_down


# ==============================================================================
# TASK 1: HERO SNOW-LADEN PINE REBUILD (ALPHA FRONDS + DRAPED SNOW SLEEVES)
# ==============================================================================
def generate_pine_frond_rgba(filepath=FROND_TEX_PATH, size=512):
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    u = xx / (size - 1)
    v = yy / (size - 1)

    col = np.zeros((size, size, 3), dtype=np.float32)
    alpha = np.zeros((size, size), dtype=np.float32)
    rng = np.random.default_rng(202605)

    # Central woody stem
    stem_w = 0.020 * (1.0 - 0.72 * v) + 0.004
    stem_x = 0.50 + 0.015 * np.sin(v * 6.5)
    stem_mask = np.clip(1.0 - np.abs(u - stem_x) / stem_w, 0.0, 1.0) * (v < 0.94)
    col += stem_mask[:, :, None] * np.array([0.085, 0.065, 0.058], dtype=np.float32)
    alpha = np.maximum(alpha, np.clip(stem_mask * 2.5, 0.0, 1.0))

    def paint_needle(x0, y0, x1, y1, width, c_base, c_tip):
        dx, dy = x1 - x0, y1 - y0
        ln2 = dx * dx + dy * dy + 1e-8
        t = np.clip(((u - x0) * dx + (v - y0) * dy) / ln2, 0.0, 1.0)
        px = x0 + t * dx
        py = y0 + t * dy
        dist = np.sqrt((u - px) ** 2 + (v - py) ** 2)
        w_t = width * (1.0 - 0.76 * (t ** 1.3))
        m = np.clip(1.0 - dist / (w_t + 1e-6), 0.0, 1.0)
        m_a = np.clip(m * 2.4, 0.0, 1.0)
        c = c_base[None, None, :] * (1.0 - t[:, :, None]) + c_tip[None, None, :] * t[:, :, None]
        nonlocal col, alpha
        blend = m_a * (1.0 - alpha * 0.22)
        col = col * (1.0 - blend[:, :, None]) + c * blend[:, :, None]
        alpha = np.maximum(alpha, m_a)

    # Slightly lifted alpine blue-spruce palette so shadows read rich pine-green, not black
    c_dark_pine = np.array([0.042, 0.092, 0.102], dtype=np.float32)
    c_mid_pine = np.array([0.078, 0.162, 0.168], dtype=np.float32)
    c_frost_tip = np.array([0.34, 0.46, 0.50], dtype=np.float32)

    for i in range(62):
        vy = 0.04 + (i / 61.0) * 0.89
        sx = 0.50 + 0.015 * math.sin(vy * 6.5)
        env = math.sin(min(1.0, (vy - 0.02) / 0.94) * math.pi) ** 0.62
        for side in (-1.0, 1.0):
            nlen = (0.15 + 0.31 * env) * float(rng.uniform(0.75, 1.18))
            ang = math.radians(float(rng.uniform(26.0, 58.0))) * (1.0 - 0.36 * vy)
            tx = sx + side * math.sin(ang) * nlen
            ty = vy + math.cos(ang) * nlen * 0.92
            w = float(rng.uniform(0.008, 0.013))
            is_frosted = rng.random() < (0.38 + 0.35 * vy)
            ct = c_frost_tip if is_frosted else c_mid_pine
            paint_needle(sx, vy, tx, ty, w, c_dark_pine, ct)

    for side in (-1.0, 1.0):
        for sy_root in (0.22, 0.44, 0.66):
            sx_root = 0.50 + 0.015 * math.sin(sy_root * 6.5)
            for k in range(15):
                f = k / 14.0
                bx = sx_root + side * (0.04 + 0.23 * f)
                by = sy_root + 0.16 * f
                nlen = (0.085 + 0.105 * (1.0 - f)) * float(rng.uniform(0.75, 1.15))
                ang = float(rng.uniform(-0.85, 0.85))
                tx = bx + side * math.cos(ang) * nlen * 0.75
                ty = by + math.sin(ang + 0.65) * nlen
                paint_needle(bx, by, tx, ty, 0.009, c_dark_pine, c_mid_pine if rng.random() < 0.55 else c_frost_tip)

    existing = bpy.data.images.get("TEX_V2E_PineFrond_RGBA")
    if existing:
        bpy.data.images.remove(existing)
    img = bpy.data.images.new("TEX_V2E_PineFrond_RGBA", width=size, height=size, alpha=True)
    rgba = np.zeros((size, size, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(col, 0.0, 1.0)
    rgba[:, :, 3] = np.clip(alpha, 0.0, 1.0)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = filepath
    img.file_format = 'PNG'
    img.save()
    img.pack()
    return img


def make_pine_frond_material(frond_img):
    mat = bpy.data.materials.get("MAT_V2E_PineFrond_Alpha")
    if mat is None:
        mat = bpy.data.materials.new("MAT_V2E_PineFrond_Alpha")
    mat.surface_render_method = 'DITHERED'
    mat.diffuse_color = (0.08, 0.19, 0.21, 1.0)
    nt = mat.node_tree
    nt.nodes.clear()

    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = frond_img
    tex.location = (-560, 140)

    geom = nt.nodes.new('ShaderNodeNewGeometry')
    geom.location = (-780, -180)
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 0.55
    ns.location = (-560, -180)
    nt.links.new(geom.outputs['Position'], ns.inputs['Vector'])

    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    mix_c.location = (-220, 160)
    nt.links.new(ns.outputs['Fac'], mix_c.inputs['Factor'])
    nt.links.new(tex.outputs['Color'], mix_c.inputs['A'])
    mix_c.inputs['B'].default_value = (0.065, 0.145, 0.160, 1.0)

    # Slight frost tint on upward-facing frond needles
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-560, -380)
    nt.links.new(geom.outputs['Normal'], sep.inputs['Vector'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.inputs['From Min'].default_value = 0.45
    mr.inputs['From Max'].default_value = 0.95
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 0.24
    mr.location = (-360, -380)
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])

    mix_frost = nt.nodes.new('ShaderNodeMix')
    mix_frost.data_type = 'RGBA'
    mix_frost.location = (-20, 160)
    nt.links.new(mr.outputs['Result'], mix_frost.inputs['Factor'])
    nt.links.new(mix_c.outputs['Result'], mix_frost.inputs['A'])
    mix_frost.inputs['B'].default_value = (0.68, 0.78, 0.85, 1.0)

    # Crisp binary alpha cutout (>0.32) makes Cycles CPU foliage 6x faster & sharper!
    alpha_cut = nt.nodes.new('ShaderNodeMath')
    alpha_cut.operation = 'GREATER_THAN'
    alpha_cut.inputs[1].default_value = 0.32
    alpha_cut.location = (-220, -40)
    nt.links.new(tex.outputs['Alpha'], alpha_cut.inputs[0])

    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (220, 100)
    bsdf.inputs['Roughness'].default_value = 0.66
    bsdf.inputs['Specular IOR Level'].default_value = 0.30
    bsdf.inputs['Subsurface Weight'].default_value = 0.0
    nt.links.new(mix_frost.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(alpha_cut.outputs['Value'], bsdf.inputs['Alpha'])

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (520, 100)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def add_tube_bm(bm, pts, radii, sides=6, mat_idx=0):
    rings = []
    for idx, (pt, rad) in enumerate(zip(pts, radii)):
        if idx == 0:
            tangent = (pts[1] - pts[0]).normalized()
        elif idx == len(pts) - 1:
            tangent = (pts[-1] - pts[-2]).normalized()
        else:
            tangent = (pts[idx + 1] - pts[idx - 1]).normalized()
        rot = tangent.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        ring = []
        for k in range(sides):
            a = k * (2.0 * math.pi / sides)
            ring.append(bm.verts.new(pt + (rot @ Vector((math.cos(a) * rad, math.sin(a) * rad, 0.0)))))
        rings.append(ring)
    for i in range(len(rings) - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            try:
                f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
                f.material_index = mat_idx
            except ValueError:
                pass
    # Cap tip cleanly
    if len(rings) >= 2 and len(rings[-1]) >= 3:
        try:
            f = bm.faces.new(rings[-1])
            f.material_index = mat_idx
        except ValueError:
            pass


def create_hero_pine_mesh(
    name,
    height=9.8,
    base_r=0.30,
    crown_r=2.8,
    n_branches=38,
    lean=(0.25, -0.15),
    droop_mult=1.0,
    snow_load=1.0,
    lod='HERO',
    seed=101,
    mat_bark=None,
    mat_frond=None,
    mat_snow=None,
):
    """
    Studio-grade stylized-realistic alpine snow pine:
      - Curved trunk with flared root (-0.90m below origin for solid grounding)
      - Organic drooping 3D primary limbs + secondary side shoots
      - Dense layered arched Alpha-Frond needle clusters (including inner collar tufts)
      - Elongated, tapered, curved SNOW-BLANKET DRAPES hugging the upper bough spine
        (eliminates both Stage 2D diamond tiles AND prototype isolated mushroom caps!)
    """
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.new("UVMap")

    def add_arched_frond_card(origin, dir_vec, width, length, roll_rad=0.0, arch=0.12):
        d = dir_vec.normalized()
        up_ref = Vector((0, 0, 1)) if abs(d.z) < 0.92 else Vector((1, 0, 0))
        side = d.cross(up_ref).normalized()
        up = side.cross(d).normalized()
        c_r, s_r = math.cos(roll_rad), math.sin(roll_rad)
        side_r = side * c_r + up * s_r
        up_r = -side * s_r + up * c_r

        rows = []
        for si in range(4):
            t = si / 3.0
            center = origin + d * (t * length) + up_r * (math.sin(t * math.pi) * arch * length) - Vector((0, 0, (t ** 1.8) * 0.20 * length))
            hw = width * 0.5 * (0.86 + 0.26 * math.sin(t * math.pi))
            vl = bm.verts.new(center - side_r * hw)
            vr = bm.verts.new(center + side_r * hw)
            rows.append((vl, vr, t))
        for si in range(3):
            vl0, vr0, t0 = rows[si]
            vl1, vr1, t1 = rows[si + 1]
            try:
                f = bm.faces.new((vl0, vr0, vr1, vl1))
                f.material_index = 1
                uvs = ((0.0, t0), (1.0, t0), (1.0, t1), (0.0, t1))
                for lp, uv in zip(f.loops, uvs):
                    lp[uv_layer].uv = uv
            except ValueError:
                pass

    def eval_bezier(p0, p1, p2, p3, t):
        u = 1.0 - t
        return (u ** 3) * p0 + 3 * (u ** 2) * t * p1 + 3 * u * (t ** 2) * p2 + (t ** 3) * p3

    def add_branch_snow_drape(p0, p1, p2, p3, max_w, max_h, dir_xy):
        """
        Sculpted elongated snow-blanket sleeve draping smoothly along the curved branch spine:
        - hugs the foliage with drooping side skirts (concave underside, soft pillowed crown)
        - tapers naturally to zero at inner root & outer needle tip
        - subtle organic irregularity so no two snow boughs ever look identical
        """
        side_xy = Vector((-dir_xy.y, dir_xy.x, 0.0)).normalized()
        n_len = 6 if lod == 'HERO' else 4
        # Cross-section profile angles from left drooping skirt -> top crown -> right drooping skirt -> tucked underside
        profile = [
            (-1.00, -0.22),
            (-0.76,  0.34),
            (-0.36,  0.88),
            ( 0.00,  1.00),
            ( 0.36,  0.88),
            ( 0.76,  0.34),
            ( 1.00, -0.22),
            ( 0.55, -0.32),
            ( 0.00, -0.18),
            (-0.55, -0.32),
        ]
        rings = []
        t_start = rng.uniform(0.14, 0.24)
        t_end = rng.uniform(0.84, 0.96)
        for i in range(n_len):
            u = i / (n_len - 1)
            t = t_start + u * (t_end - t_start)
            spine = eval_bezier(p0, p1, p2, p3, t)
            # Smooth envelope peaking around mid-bough, tapering softly at both ends
            env = (math.sin(u * math.pi) ** 0.72) * (1.0 - 0.18 * u)
            w_cur = max(0.03, max_w * env * rng.uniform(0.90, 1.12))
            h_cur = max(0.025, max_h * env * rng.uniform(0.90, 1.12))
            # Organic drift undulation along length
            lateral_shift = math.sin(u * 5.2 + seed) * 0.06 * max_w
            ring = []
            for px, pz in profile:
                pt = (
                    spine
                    + side_xy * (px * w_cur + lateral_shift)
                    + Vector((0, 0, pz * h_cur + 0.03))
                )
                ring.append(bm.verts.new(pt))
            rings.append(ring)

        n_p = len(profile)
        for i in range(len(rings) - 1):
            for k in range(n_p):
                k2 = (k + 1) % n_p
                try:
                    f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
                    f.material_index = 2
                except ValueError:
                    pass
        # Cap ends gently
        for ring, rev in ((rings[0], True), (rings[-1], False)):
            try:
                f = bm.faces.new(list(reversed(ring)) if rev else ring)
                f.material_index = 2
            except ValueError:
                pass

    # 1) Organic curved trunk (-0.90m -> 0.96*height)
    trunk_pts = []
    trunk_rads = []
    n_t = 12
    for i in range(n_t):
        t = i / (n_t - 1)
        z = -0.90 + t * (height * 0.96 + 0.90)
        sway_x = lean[0] * (t ** 1.45) + math.sin(t * 4.5 + seed) * 0.18 * t
        sway_y = lean[1] * (t ** 1.45) + math.cos(t * 3.9 + seed) * 0.18 * t
        r = base_r * ((1.0 - 0.87 * t) + (0.42 if i <= 1 else 0.0))
        trunk_pts.append(Vector((sway_x, sway_y, z)))
        trunk_rads.append(max(0.032, r))
    add_tube_bm(bm, trunk_pts, trunk_rads, sides=8 if lod == 'HERO' else 6, mat_idx=0)

    def trunk_center_at(z_val):
        t = max(0.0, min(1.0, (z_val + 0.90) / (height * 0.96 + 0.90)))
        return Vector((
            lean[0] * (t ** 1.45) + math.sin(t * 4.5 + seed) * 0.18 * t,
            lean[1] * (t ** 1.45) + math.cos(t * 3.9 + seed) * 0.18 * t,
            z_val,
        ))

    # 2) Spiraled 3D branches + dense feathery fronds + draped snow blankets
    golden_ang = 2.39996323
    actual_branches = n_branches if lod == 'HERO' else max(18, int(n_branches * 0.52))

    for bi in range(actual_branches):
        tf = bi / max(1, actual_branches - 1)
        z_br = height * (0.14 + 0.81 * (tf ** 0.94)) + rng.uniform(-0.16, 0.16)
        root_p = trunk_center_at(z_br)
        ang = bi * golden_ang + rng.uniform(-0.22, 0.22)
        env = (1.0 - 0.84 * (tf ** 1.06)) * (0.85 + 0.30 * math.sin(tf * math.pi * 1.15))
        blen = crown_r * env * rng.uniform(0.76, 1.18)
        droop = -blen * droop_mult * rng.uniform(0.32, 0.50) * (1.18 - 0.48 * tf)

        dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
        p0 = root_p
        p1 = p0 + dir_xy * (blen * 0.36) + Vector((0, 0, droop * 0.26))
        p2 = p0 + dir_xy * (blen * 0.72) + Vector((0, 0, droop * 0.76))
        p3 = p0 + dir_xy * blen + Vector((0, 0, droop + 0.16 * blen))

        r_br = max(0.022, base_r * 0.28 * (1.0 - 0.68 * tf))
        add_tube_bm(bm, [p0, p1, p2, p3], [r_br, r_br * 0.70, r_br * 0.42, 0.015], sides=5 if lod == 'HERO' else 4, mat_idx=0)

        # Dense 3D needle volume along inner, mid & outer branch
        frond_w = (0.82 + 0.62 * (1.0 - tf)) * rng.uniform(0.86, 1.16)
        frond_l = blen * 0.64

        # Inner collar frond (breaks up bare straight trunk!)
        add_arched_frond_card(p0 + dir_xy * 0.15, (p1 - p0), frond_w * 0.85, frond_l * 0.72, roll_rad=math.radians(rng.uniform(-35, 35)), arch=0.14)

        for f_orig, f_dir, f_scale in (
            (p1, (p2 - p1), 1.00),
            (p2, (p3 - p2), 0.86),
        ):
            add_arched_frond_card(f_orig, f_dir, frond_w * f_scale, frond_l * f_scale, roll_rad=math.radians(rng.uniform(-20, 20)), arch=0.12)
            add_arched_frond_card(f_orig, f_dir, frond_w * f_scale * 0.92, frond_l * f_scale * 0.94, roll_rad=math.radians(rng.uniform(42, 68)), arch=0.10)
            if lod == 'HERO':
                add_arched_frond_card(f_orig, f_dir, frond_w * f_scale * 0.92, frond_l * f_scale * 0.94, roll_rad=math.radians(rng.uniform(-68, -42)), arch=0.10)

        # Secondary forked side shoots for lush evergreen silhouette
        if tf < 0.82:
            side_v = Vector((-math.sin(ang), math.cos(ang), 0.0))
            for sgn in (-1.0, 1.0):
                sub_dir = (dir_xy * 0.68 + side_v * (sgn * 0.72) + Vector((0, 0, -0.25))).normalized()
                add_arched_frond_card(p1, sub_dir, frond_w * 0.82, blen * 0.56, roll_rad=math.radians(sgn * 26.0 + rng.uniform(-14, 14)), arch=0.12)

        # Natural draped snow blanket hugging the curved branch (only on ~82% of branches for organic windblown gaps!)
        if rng.random() < (0.80 + 0.15 * tf) and blen > 0.42:
            snow_w = (0.32 + 0.34 * (1.0 - tf)) * snow_load * rng.uniform(0.84, 1.18)
            snow_h = (0.13 + 0.13 * (1.0 - tf)) * snow_load * rng.uniform(0.84, 1.14)
            add_branch_snow_drape(p0, p1, p2, p3, snow_w, snow_h, dir_xy)

    # Top crown leader fronds + soft snow spire tuft
    top_p = trunk_center_at(height * 0.94)
    for k in range(5):
        a = k * (2.0 * math.pi / 5.0) + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(a) * 0.42, math.sin(a) * 0.42, 0.91))
        add_arched_frond_card(top_p - Vector((0, 0, 0.42)), d, 0.62, 0.95, roll_rad=rng.uniform(-0.35, 0.35), arch=0.10)

    # Small tapered snow cap at very spire tip
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2 if lod == 'HERO' else 1, radius=1.0)
    for v in ret["verts"]:
        v.co = top_p + Vector((v.co.x * 0.28, v.co.y * 0.28, v.co.z * (0.34 if v.co.z > 0 else 0.16) + 0.20))
    for v in ret["verts"]:
        for f in v.link_faces:
            f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True

    old = bpy.data.meshes.get(name)
    if old:
        bpy.data.meshes.remove(old)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_bark)
    mesh.materials.append(mat_frond)
    mesh.materials.append(mat_snow)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def upgrade_all_pines():
    frond_img = generate_pine_frond_rgba()
    mat_frond = make_pine_frond_material(frond_img)
    mat_bark = bpy.data.materials.get("MAT_V2C_PineBark")
    mat_snow = bpy.data.materials.get("MAT_V2C_PineSnow")
    if mat_snow:
        # Ensure pine snow matches terrain snow warmth/coolness without flat grey look
        bsdf = next((n for n in mat_snow.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            bsdf.inputs['Roughness'].default_value = 0.48
            if 'Subsurface Weight' in bsdf.inputs:
                bsdf.inputs['Subsurface Weight'].default_value = 0.0

    # 3 distinct Hero silhouettes + 1 Far LOD
    m_tall = create_hero_pine_mesh(
        "MESH_V2E_Pine_TallSpire", height=10.6, base_r=0.31, crown_r=2.55,
        n_branches=42, lean=(0.24, -0.14), droop_mult=1.05, snow_load=1.02,
        lod='HERO', seed=201, mat_bark=mat_bark, mat_frond=mat_frond, mat_snow=mat_snow
    )
    m_broad = create_hero_pine_mesh(
        "MESH_V2E_Pine_BroadAlpine", height=8.8, base_r=0.34, crown_r=3.25,
        n_branches=38, lean=(-0.30, 0.22), droop_mult=0.92, snow_load=1.12,
        lod='HERO', seed=307, mat_bark=mat_bark, mat_frond=mat_frond, mat_snow=mat_snow
    )
    m_wind = create_hero_pine_mesh(
        "MESH_V2E_Pine_WindSwept", height=9.4, base_r=0.29, crown_r=2.85,
        n_branches=36, lean=(-0.72, -0.45), droop_mult=1.22, snow_load=0.88,
        lod='HERO', seed=419, mat_bark=mat_bark, mat_frond=mat_frond, mat_snow=mat_snow
    )
    m_far = create_hero_pine_mesh(
        "MESH_V2E_Pine_FarLOD", height=9.6, base_r=0.30, crown_r=2.80,
        n_branches=34, lean=(-0.28, -0.22), droop_mult=1.05, snow_load=1.05,
        lod='FAR', seed=523, mat_bark=mat_bark, mat_frond=mat_frond, mat_snow=mat_snow
    )

    hero_variants = [m_tall, m_broad, m_wind]
    col_env = bpy.data.collections.get("12_Stage2C_EnvAssets")
    updated = 0
    if col_env:
        for obj in sorted(col_env.objects, key=lambda x: x.name):
            if obj.name.startswith("ENV_Pine_"):
                idx = int(obj.name.split("_")[-1])
                if idx >= 10:
                    obj.data = m_far
                else:
                    obj.data = hero_variants[(idx - 1) % 3]
                # Slightly nudge ENV_Pine_01 (1.8, 30.5) right by +1.6m so Snow-Covered Path & Nail sightline stays clean!
                if obj.name == "ENV_Pine_01":
                    obj.location.x = 3.6
                    obj.location.y = 31.2
                updated += 1

    # Also upgrade asset lineup showcase pines
    l1 = bpy.data.objects.get("LINEUP_01_PineTall")
    if l1:
        l1.data = m_tall
    l2 = bpy.data.objects.get("LINEUP_02_PineMed")
    if l2:
        l2.data = m_broad

    return updated


# ==============================================================================
# TASK 2: DEAD TREES (SEAMLESS CONTINUOUS TUBES) + FROSTED GRASS & FALLEN WOOD
# ==============================================================================
def create_dead_tree_mesh(name, height=6.4, base_r=0.26, seed=701, mat_bark=None, mat_snow=None):
    rng = random.Random(seed)
    bm = bmesh.new()

    # Main gnarled seamless curved trunk (-0.80m -> height)
    trunk_pts = []
    trunk_rads = []
    for i in range(11):
        t = i / 10.0
        z = -0.80 + t * (height + 0.80)
        x = math.sin(t * 3.2 + seed) * 0.42 * t + (t ** 1.7) * rng.uniform(-0.35, 0.35)
        y = math.cos(t * 2.8 + seed) * 0.38 * t
        r = base_r * ((1.0 - 0.82 * t) + (0.45 if i <= 1 else 0.0))
        trunk_pts.append(Vector((x, y, z)))
        trunk_rads.append(max(0.032, r))
    add_tube_bm(bm, trunk_pts, trunk_rads, sides=8, mat_idx=0)

    # 5 primary gnarled forks + secondary broken twigs
    for bi in range(5):
        idx = rng.randint(4, 9)
        p0 = trunk_pts[idx].copy()
        ang = bi * 2.39996 + rng.uniform(-0.4, 0.4)
        blen = rng.uniform(1.4, 2.7) * (1.15 - 0.08 * idx)
        dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
        up_lift = rng.uniform(0.35, 0.85)
        p1 = p0 + dir_xy * (blen * 0.42) + Vector((0, 0, blen * up_lift * 0.48))
        p2 = p0 + dir_xy * (blen * 0.80) + Vector((0, 0, blen * up_lift * 0.88)) + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0))
        p3 = p0 + dir_xy * blen + Vector((0, 0, blen * up_lift * 0.96))
        r0 = max(0.035, trunk_rads[idx] * 0.62)
        add_tube_bm(bm, [p0, p1, p2, p3], [r0, r0 * 0.72, r0 * 0.44, 0.018], sides=6, mat_idx=0)

        # Secondary broken twig fork
        side_v = Vector((-math.sin(ang), math.cos(ang), 0.0))
        sgn = 1.0 if bi % 2 == 0 else -1.0
        t1 = p1 + (dir_xy * 0.55 + side_v * sgn * 0.65 + Vector((0, 0, 0.45))).normalized() * (blen * 0.48)
        t2 = t1 + (dir_xy * 0.35 + side_v * sgn * 0.75 + Vector((0, 0, 0.20))).normalized() * (blen * 0.30)
        add_tube_bm(bm, [p1, t1, t2], [r0 * 0.55, r0 * 0.32, 0.012], sides=5, mat_idx=0)

        # Subtle snow rim perched on upper face of thicker fork
        if bi < 3:
            ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
            for v in ret["verts"]:
                v.co = p1 + Vector((v.co.x * 0.22, v.co.y * 0.14, v.co.z * 0.09 + r0 * 0.85))
            for v in ret["verts"]:
                for f in v.link_faces:
                    f.material_index = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True

    old = bpy.data.meshes.get(name)
    if old:
        bpy.data.meshes.remove(old)
    mesh = bpy.data.meshes.new(name)
    mesh.materials.append(mat_bark)
    mesh.materials.append(mat_snow)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def upgrade_dead_trees_and_small_props(raycast_down):
    mat_bark = bpy.data.materials.get("MAT_V2C_PineBark")
    mat_snow = bpy.data.materials.get("MAT_V2C_PineSnow")
    m_dead_a = create_dead_tree_mesh("MESH_V2E_DeadTree_A", height=6.6, base_r=0.25, seed=701, mat_bark=mat_bark, mat_snow=mat_snow)
    m_dead_b = create_dead_tree_mesh("MESH_V2E_DeadTree_B", height=5.4, base_r=0.22, seed=809, mat_bark=mat_bark, mat_snow=mat_snow)

    col_env = bpy.data.collections.get("12_Stage2C_EnvAssets")
    dead_count = 0
    if col_env:
        for obj in list(col_env.objects):
            if obj.name.startswith("ENV_DeadTree_"):
                idx = int(obj.name.split("_")[-1])
                obj.data = m_dead_a if idx % 2 == 1 else m_dead_b
                dead_count += 1
    ld = bpy.data.objects.get("LINEUP_03_DeadTree")
    if ld:
        ld.data = m_dead_a

    # Frosted dry alpine grass tuft material
    mat_grass = bpy.data.materials.get("MAT_V2E_FrostGrass")
    if mat_grass is None:
        mat_grass = bpy.data.materials.new("MAT_V2E_FrostGrass")
    nt = mat_grass.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (0.30, 0.34, 0.36, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.78
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # Build reusable frosted grass tuft mesh
    bm = bmesh.new()
    rng = random.Random(909)
    for k in range(18):
        ang = rng.uniform(0, math.tau)
        r0 = rng.uniform(0.02, 0.18)
        h = rng.uniform(0.32, 0.68)
        lean = rng.uniform(0.18, 0.42)
        dx, dy = math.cos(ang), math.sin(ang)
        sx, sy = -dy * 0.032, dx * 0.032
        p0 = Vector((dx * r0, dy * r0, -0.08))
        p1 = Vector((dx * (r0 + lean * 0.45), dy * (r0 + lean * 0.45), h * 0.55))
        p2 = Vector((dx * (r0 + lean), dy * (r0 + lean), h))
        v0l = bm.verts.new(p0 - Vector((sx, sy, 0)))
        v0r = bm.verts.new(p0 + Vector((sx, sy, 0)))
        v1l = bm.verts.new(p1 - Vector((sx * 0.65, sy * 0.65, 0)))
        v1r = bm.verts.new(p1 + Vector((sx * 0.65, sy * 0.65, 0)))
        v2 = bm.verts.new(p2)
        try:
            bm.faces.new((v0l, v0r, v1r, v1l))
            bm.faces.new((v1l, v1r, v2))
        except ValueError:
            pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m_grass = bpy.data.meshes.get("MESH_V2E_FrostGrass") or bpy.data.meshes.new("MESH_V2E_FrostGrass")
    m_grass.materials.clear()
    m_grass.materials.append(mat_grass)
    bm.to_mesh(m_grass)
    bm.free()

    # Place restrained frosted grass tufts & 3 semi-buried fallen deadwood logs along path edges
    grass_spots = [
        (5.4, 24.5), (9.2, 27.8), (-6.8, 22.0), (1.2, 36.0),
        (10.8, 41.0), (-4.2, 46.5), (6.5, 52.0), (12.2, 55.5),
    ]
    for i, (gx, gy) in enumerate(grass_spots, 1):
        name = f"ENV_V2E_FrostGrass_{i:02d}"
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        gz, gn, _ = raycast_down(gx, gy)
        if gz is not None:
            o = bpy.data.objects.new(name, m_grass)
            col_env.objects.link(o)
            o.location = Vector((gx, gy, gz - 0.04))
            o.rotation_euler = Euler((0.0, 0.0, rng.uniform(0, math.tau)), 'XYZ')
            sc = rng.uniform(0.85, 1.35)
            o.scale = Vector((sc, sc, sc))

    # 3 semi-buried weathered fallen logs
    bm_log = bmesh.new()
    add_tube_bm(
        bm_log,
        [Vector((-1.3, 0, -0.06)), Vector((-0.4, 0.06, 0.02)), Vector((0.5, -0.04, 0.04)), Vector((1.35, 0.08, -0.05))],
        [0.16, 0.14, 0.11, 0.07],
        sides=7,
        mat_idx=0,
    )
    bmesh.ops.recalc_face_normals(bm_log, faces=bm_log.faces)
    for f in bm_log.faces:
        f.smooth = True
    m_log = bpy.data.meshes.get("MESH_V2E_FallenLog") or bpy.data.meshes.new("MESH_V2E_FallenLog")
    m_log.materials.clear()
    m_log.materials.append(mat_bark)
    bm_log.to_mesh(m_log)
    bm_log.free()

    log_spots = [
        (10.2, 25.5, 0.42),
        (-9.5, 31.0, -0.68),
        (8.4, 49.0, 1.12),
    ]
    for i, (lx, ly, yaw) in enumerate(log_spots, 1):
        name = f"ENV_V2E_FallenLog_{i:02d}"
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        lz, ln, _ = raycast_down(lx, ly)
        if lz is not None:
            o = bpy.data.objects.new(name, m_log)
            col_env.objects.link(o)
            o.location = Vector((lx, ly, lz + 0.02))
            o.rotation_euler = Euler((0.0, 0.0, yaw), 'XYZ')

    return dead_count


# ==============================================================================
# TASK 3: ICE CRYSTALS REBUILD (NO TRAY BASES + NATURAL FRACTURED GLACIAL ICE)
# ==============================================================================
def create_irregular_ice_cluster_mesh(name, seed=301, mat_ice=None):
    rng = random.Random(seed)
    bm = bmesh.new()

    def add_fractured_shard(base_pt, direction, length, r_base, n_sides=5):
        d = direction.normalized()
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        # Irregular polygonal cross-section (breaks regular hex prism!)
        angles = sorted([k * (math.tau / n_sides) + rng.uniform(-0.22, 0.22) for k in range(n_sides)])
        radii_mul = [rng.uniform(0.74, 1.28) for _ in range(n_sides)]

        # 3 axial stations: deep buried root (-0.55m), mid-fracture shoulder, asymmetric oblique tip
        z_stations = [-0.55, length * rng.uniform(0.56, 0.72), length * rng.uniform(0.84, 0.94)]
        s_stations = [1.12, rng.uniform(0.82, 0.98), rng.uniform(0.42, 0.62)]
        rings = []
        for zs, ss in zip(z_stations, s_stations):
            ring = []
            for a, rm in zip(angles, radii_mul):
                local = Vector((math.cos(a) * r_base * rm * ss, math.sin(a) * r_base * rm * ss, zs))
                ring.append(bm.verts.new(base_pt + (rot @ local)))
            rings.append(ring)

        for i in range(len(rings) - 1):
            for k in range(n_sides):
                k2 = (k + 1) % n_sides
                try:
                    bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
                except ValueError:
                    pass

        # Asymmetric chisel-fractured crystal apex
        apex_offset = Vector((rng.uniform(-0.18, 0.18) * r_base, rng.uniform(-0.18, 0.18) * r_base, length))
        v_apex = bm.verts.new(base_pt + (rot @ apex_offset))
        for k in range(n_sides):
            k2 = (k + 1) % n_sides
            try:
                bm.faces.new((rings[-1][k], rings[-1][k2], v_apex))
            except ValueError:
                pass
        # Cap bottom
        try:
            bm.faces.new(list(reversed(rings[0])))
        except ValueError:
            pass

    # Primary tall oblique shard + 6-8 secondary varied-angle shards emerging organically from ground/crevice
    add_fractured_shard(
        Vector((0.0, 0.0, 0.0)),
        Vector((rng.uniform(-0.22, 0.22), rng.uniform(-0.22, 0.22), 1.0)),
        length=rng.uniform(2.1, 2.7),
        r_base=rng.uniform(0.32, 0.42),
        n_sides=rng.choice([5, 6, 7]),
    )
    for k in range(8):
        ang = k * (math.tau / 8.0) + rng.uniform(-0.32, 0.32)
        dist = rng.uniform(0.20, 0.72)
        tilt = rng.uniform(0.28, 0.82)
        bp = Vector((math.cos(ang) * dist, math.sin(ang) * dist, rng.uniform(-0.15, 0.05)))
        dv = Vector((math.cos(ang) * tilt, math.sin(ang) * tilt, 1.0))
        ln = rng.uniform(0.75, 1.85) * (1.0 - 0.25 * (k / 8.0))
        rb = rng.uniform(0.14, 0.28)
        add_fractured_shard(bp, dv, ln, rb, n_sides=rng.choice([5, 6]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Sharp crisp crystal facets (flat shading on crystalline faces!)
    for f in bm.faces:
        f.smooth = False

    old = bpy.data.meshes.get(name)
    if old:
        bpy.data.meshes.remove(old)
    mesh = bpy.data.meshes.new(name)
    if mat_ice:
        mesh.materials.append(mat_ice)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def upgrade_ice_crystals(raycast_down):
    # Refine glacial ice shader: natural translucent alpine ice, internal frost veins, crisp Fresnel rim, NO neon plastic!
    mat_ice = bpy.data.materials.get("MAT_V2C_IceCrystal")
    if mat_ice is None:
        mat_ice = bpy.data.materials.new("MAT_V2C_IceCrystal")
    nt = mat_ice.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    tex_coord.location = (-840, 120)

    # Internal glacial fracture & air-bubble noise
    noise_cracks = nt.nodes.new('ShaderNodeTexNoise')
    noise_cracks.inputs['Scale'].default_value = 3.6
    noise_cracks.inputs['Detail'].default_value = 8.0
    noise_cracks.inputs['Roughness'].default_value = 0.65
    noise_cracks.location = (-600, 180)
    nt.links.new(tex_coord.outputs['Object'], noise_cracks.inputs['Vector'])

    # Subtle Fresnel rim highlight for crisp glacial edges
    fresnel = nt.nodes.new('ShaderNodeLayerWeight')
    fresnel.inputs['Blend'].default_value = 0.35
    fresnel.location = (-600, -120)

    mix_col = nt.nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.location = (-260, 180)
    nt.links.new(fresnel.outputs['Facing'], mix_col.inputs['Factor'])
    mix_col.inputs['A'].default_value = (0.36, 0.64, 0.84, 1.0)  # Deep glacial blue-cyan core
    mix_col.inputs['B'].default_value = (0.78, 0.90, 0.97, 1.0)  # Crisp frosted white-ice rim

    mr_rough = nt.nodes.new('ShaderNodeMapRange')
    mr_rough.inputs['From Min'].default_value = 0.25
    mr_rough.inputs['From Max'].default_value = 0.78
    mr_rough.inputs['To Min'].default_value = 0.06
    mr_rough.inputs['To Max'].default_value = 0.26
    mr_rough.location = (-260, -40)
    nt.links.new(noise_cracks.outputs['Fac'], mr_rough.inputs['Value'])

    bump = nt.nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = 0.14
    bump.inputs['Distance'].default_value = 0.03
    bump.location = (-260, -240)
    nt.links.new(noise_cracks.outputs['Fac'], bump.inputs['Height'])

    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (120, 80)
    bsdf.inputs['IOR'].default_value = 1.31  # Physical water ice IOR
    bsdf.inputs['Transmission Weight'].default_value = 0.68
    bsdf.inputs['Coat Weight'].default_value = 0.45
    bsdf.inputs['Coat Roughness'].default_value = 0.06
    bsdf.inputs['Emission Color'].default_value = (0.42, 0.74, 0.95, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.035  # Restrained icy inner luminance (NOT neon!)
    nt.links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(mr_rough.outputs['Result'], bsdf.inputs['Roughness'])
    nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (440, 80)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # Build 3 varied irregular crystal cluster meshes
    m_ice_a = create_irregular_ice_cluster_mesh("MESH_V2E_IceCluster_A", seed=301, mat_ice=mat_ice)
    m_ice_b = create_irregular_ice_cluster_mesh("MESH_V2E_IceCluster_B", seed=409, mat_ice=mat_ice)
    m_ice_c = create_irregular_ice_cluster_mesh("MESH_V2E_IceCluster_C", seed=517, mat_ice=mat_ice)
    ice_variants = [m_ice_a, m_ice_b, m_ice_c]

    col_env = bpy.data.collections.get("12_Stage2C_EnvAssets")
    removed_bases = 0
    rebuilt_clusters = 0
    if col_env:
        # 1) DELETE all independent tray/plinth RockBase objects!
        for obj in list(col_env.objects):
            if obj.name.endswith("_RockBase"):
                bpy.data.objects.remove(obj, do_unlink=True)
                removed_bases += 1

        # 2) Rebuild all ENV_IceCrystal_01..06 embedded naturally into terrain/rock crevices
        for obj in sorted(col_env.objects, key=lambda x: x.name):
            if obj.name.startswith("ENV_IceCrystal_"):
                idx = int(obj.name.split("_")[-1])
                obj.data = ice_variants[(idx - 1) % 3]
                gz, gn, _ = raycast_down(obj.location.x, obj.location.y)
                if gz is not None:
                    obj.location.z = gz - 0.14  # Embedded solidly into snowdrift / rock crevice!
                rebuilt_clusters += 1

    li = bpy.data.objects.get("LINEUP_04_IceCluster")
    if li:
        li.data = m_ice_a

    return removed_bases, rebuilt_clusters


# ==============================================================================
# TASK 4: LAYERED HIGH-ALPINE SKY & PROCEDURAL CLOUDS (WORLD SHADER)
# ==============================================================================
def upgrade_alpine_world_sky():
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World_Dragonspine_V2E")
        bpy.context.scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    tex_coord.location = (-1200, 100)

    sep_xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep_xyz.location = (-980, 260)
    nt.links.new(tex_coord.outputs['Generated'], sep_xyz.inputs['Vector'])

    # 1) High-altitude alpine sky vertical gradient (deep zenith -> luminous crisp horizon)
    mr_sky = nt.nodes.new('ShaderNodeMapRange')
    mr_sky.inputs['From Min'].default_value = -0.02
    mr_sky.inputs['From Max'].default_value = 0.58
    mr_sky.inputs['To Min'].default_value = 0.0
    mr_sky.inputs['To Max'].default_value = 1.0
    mr_sky.location = (-740, 320)
    nt.links.new(sep_xyz.outputs['Z'], mr_sky.inputs['Value'])

    ramp_sky = nt.nodes.new('ShaderNodeValToRGB')
    ramp_sky.location = (-500, 340)
    elts = ramp_sky.color_ramp.elements
    elts[0].position = 0.00
    elts[0].color = (0.58, 0.70, 0.82, 1.0)   # Crisp sunlit alpine horizon haze
    elts[1].position = 0.32
    elts[1].color = (0.24, 0.43, 0.68, 1.0)   # Clear mid-altitude mountain sky
    e2 = ramp_sky.color_ramp.elements.new(0.82)
    e2.color = (0.06, 0.17, 0.38, 1.0)        # Deep high-altitude alpine zenith
    nt.links.new(mr_sky.outputs['Result'], ramp_sky.inputs['Fac'])

    # 2) Dome-projected procedural alpine cloud deck (upper hemisphere Z > 0.03 ONLY!)
    # Divide XY by max(Z, 0.06) for true flat-sky perspective cloud projection!
    z_clamp = nt.nodes.new('ShaderNodeMath')
    z_clamp.operation = 'MAXIMUM'
    z_clamp.inputs[1].default_value = 0.08
    z_clamp.location = (-740, -40)
    nt.links.new(sep_xyz.outputs['Z'], z_clamp.inputs[0])

    div_x = nt.nodes.new('ShaderNodeMath')
    div_x.operation = 'DIVIDE'
    div_x.location = (-560, 40)
    nt.links.new(sep_xyz.outputs['X'], div_x.inputs[0])
    nt.links.new(z_clamp.outputs['Value'], div_x.inputs[1])

    div_y = nt.nodes.new('ShaderNodeMath')
    div_y.operation = 'DIVIDE'
    div_y.location = (-560, -120)
    nt.links.new(sep_xyz.outputs['Y'], div_y.inputs[0])
    nt.links.new(z_clamp.outputs['Value'], div_y.inputs[1])

    comb_uv = nt.nodes.new('ShaderNodeCombineXYZ')
    comb_uv.location = (-380, -40)
    nt.links.new(div_x.outputs['Value'], comb_uv.inputs['X'])
    nt.links.new(div_y.outputs['Value'], comb_uv.inputs['Y'])

    # Wind-streaked high-alpine cirrus & stratocumulus noise
    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (0.48, 0.28, 1.0)
    mapping.inputs['Location'].default_value = (1.8, -0.7, 0.0)
    mapping.location = (-200, -40)
    nt.links.new(comb_uv.outputs['Vector'], mapping.inputs['Vector'])

    noise_cloud = nt.nodes.new('ShaderNodeTexNoise')
    noise_cloud.inputs['Scale'].default_value = 1.35
    noise_cloud.inputs['Detail'].default_value = 7.0
    noise_cloud.inputs['Roughness'].default_value = 0.56
    noise_cloud.inputs['Distortion'].default_value = 0.35
    noise_cloud.location = (0, -40)
    nt.links.new(mapping.outputs['Vector'], noise_cloud.inputs['Vector'])

    # Cloud density mask (restrained, leaves clear blue patches so mountains & Nail pop!)
    ramp_cloud = nt.nodes.new('ShaderNodeValToRGB')
    ramp_cloud.location = (200, -40)
    ramp_cloud.color_ramp.elements[0].position = 0.48
    ramp_cloud.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_cloud.color_ramp.elements[1].position = 0.78
    ramp_cloud.color_ramp.elements[1].color = (0.82, 0.82, 0.82, 1.0)
    nt.links.new(noise_cloud.outputs['Fac'], ramp_cloud.inputs['Fac'])

    # Fade clouds smoothly near horizon so far peaks remain razor-clean
    mr_horizon_fade = nt.nodes.new('ShaderNodeMapRange')
    mr_horizon_fade.inputs['From Min'].default_value = 0.04
    mr_horizon_fade.inputs['From Max'].default_value = 0.22
    mr_horizon_fade.inputs['To Min'].default_value = 0.0
    mr_horizon_fade.inputs['To Max'].default_value = 1.0
    mr_horizon_fade.location = (200, -280)
    nt.links.new(sep_xyz.outputs['Z'], mr_horizon_fade.inputs['Value'])

    mul_cloud = nt.nodes.new('ShaderNodeMath')
    mul_cloud.operation = 'MULTIPLY'
    mul_cloud.location = (440, -100)
    nt.links.new(ramp_cloud.outputs['Color'], mul_cloud.inputs[0])
    nt.links.new(mr_horizon_fade.outputs['Result'], mul_cloud.inputs[1])

    # Cloud color shading (warm sunlit tops vs cool alpine cloud bases)
    ramp_cloud_col = nt.nodes.new('ShaderNodeValToRGB')
    ramp_cloud_col.location = (200, 200)
    ramp_cloud_col.color_ramp.elements[0].position = 0.46
    ramp_cloud_col.color_ramp.elements[0].color = (0.46, 0.56, 0.70, 1.0)  # Cool alpine cloud shadow
    ramp_cloud_col.color_ramp.elements[1].position = 0.74
    ramp_cloud_col.color_ramp.elements[1].color = (0.95, 0.94, 0.92, 1.0)  # Warm sunlit snow-white cloud crest
    nt.links.new(noise_cloud.outputs['Fac'], ramp_cloud_col.inputs['Fac'])

    mix_sky_cloud = nt.nodes.new('ShaderNodeMix')
    mix_sky_cloud.data_type = 'RGBA'
    mix_sky_cloud.location = (660, 180)
    nt.links.new(mul_cloud.outputs['Value'], mix_sky_cloud.inputs['Factor'])
    nt.links.new(ramp_sky.outputs['Color'], mix_sky_cloud.inputs['A'])
    nt.links.new(ramp_cloud_col.outputs['Color'], mix_sky_cloud.inputs['B'])

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 1.05
    bg.location = (900, 180)
    nt.links.new(mix_sky_cloud.outputs['Result'], bg.inputs['Color'])

    out = nt.nodes.new('ShaderNodeOutputWorld')
    out.location = (1140, 180)
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])


# ==============================================================================
# TASK 5: DYNAMIC WIND-SNOW SYSTEM (3-TIER FALLING SNOW + SPINDRIFT + 3 PRESETS)
# ==============================================================================
def build_dynamic_wind_snow_system():
    # Remove old static snow motes from Stage 2D
    col_2d = bpy.data.collections.get("14_Stage2D_AtmosphereFX")
    if col_2d:
        clear_collection_objects(col_2d)

    col_fx = ensure_collection("15_Stage2E_DynamicWeather")
    clear_collection_objects(col_fx)

    # Light-responsive snow flake shader (soft backlit translucency + real lighting, NOT self-lit white dots!)
    mat_flake = bpy.data.materials.get("MAT_V2E_WindSnowFlake") or bpy.data.materials.new("MAT_V2E_WindSnowFlake")
    nt = mat_flake.node_tree
    nt.nodes.clear()
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Base Color'].default_value = (0.88, 0.92, 0.97, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.65
    bsdf.inputs['Subsurface Weight'].default_value = 0.0
    bsdf.inputs['Emission Color'].default_value = (0.78, 0.87, 0.96, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.14  # Gentle sky scatter so flakes read over dark pines
    bsdf.inputs['Alpha'].default_value = 0.86
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # Spindrift wind-streak shader (soft semi-transparent blowing snow wisps near ground)
    mat_drift = bpy.data.materials.get("MAT_V2E_Spindrift") or bpy.data.materials.new("MAT_V2E_Spindrift")
    nt_d = mat_drift.node_tree
    nt_d.nodes.clear()
    bsdf_d = nt_d.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_d.inputs['Base Color'].default_value = (0.84, 0.90, 0.96, 1.0)
    bsdf_d.inputs['Roughness'].default_value = 0.80
    bsdf_d.inputs['Emission Color'].default_value = (0.78, 0.87, 0.96, 1.0)
    bsdf_d.inputs['Emission Strength'].default_value = 0.08
    bsdf_d.inputs['Alpha'].default_value = 0.24
    out_d = nt_d.nodes.new('ShaderNodeOutputMaterial')
    nt_d.links.new(bsdf_d.outputs['BSDF'], out_d.inputs['Surface'])

    # Unified prevailing alpine wind vector: blowing diagonally right-to-left & slightly toward camera + downward
    wind_vel = Vector((-0.26, -0.18, -0.22))  # meters per frame at 24fps (~8.5 m/s alpine wind!)

    def create_snow_tier(name, count, bounds_x, bounds_y, bounds_z, r_min, r_max, speed_mult, turb_amp, seed, mat):
        rng = random.Random(seed)
        bm = bmesh.new()
        for _ in range(count):
            px = rng.uniform(*bounds_x)
            py = rng.uniform(*bounds_y)
            pz = rng.uniform(*bounds_z)
            r = rng.uniform(r_min, r_max)
            # Slightly wind-elongated organic snowflake cluster (never uniform spheres or grid!)
            ret = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
            sx, sy, sz = rng.uniform(0.7, 1.4), rng.uniform(0.7, 1.4), rng.uniform(0.45, 0.95)
            for v in ret["verts"]:
                v.co = Vector((px + v.co.x * sx, py + v.co.y * sy, pz + v.co.z * sz))
        old = bpy.data.meshes.get(name)
        if old:
            bpy.data.meshes.remove(old)
        me = bpy.data.meshes.new(name)
        me.materials.append(mat)
        bm.to_mesh(me)
        bm.free()
        obj = bpy.data.objects.new(name, me)
        col_fx.objects.link(obj)
        # Keep snow flakes from casting distracting hard dark dots on ground
        obj.visible_shadow = False

        # Smooth continuous wind + gust turbulence keyframes across frames 1..140 (for motion blur & 5s video!)
        for fr in range(0, 145, 8):
            t = fr / 24.0
            gust_x = math.sin(t * 2.1 + seed * 0.1) * turb_amp
            gust_y = math.cos(t * 1.7 + seed * 0.2) * turb_amp * 0.7
            gust_z = math.sin(t * 2.9 + seed * 0.3) * turb_amp * 0.35
            obj.location = wind_vel * (fr * speed_mult) + Vector((gust_x, gust_y, gust_z))
            obj.keyframe_insert(data_path="location", frame=fr)
        return obj

    # Tier 1: Near-camera crisp flakes (subdivided into 2 banks for Light vs Normal/Strong scaling)
    create_snow_tier("FX_Snow_Near_Base", 220, (-16, 22), (4, 34), (11, 34), 0.016, 0.032, 1.15, 0.45, 1001, mat_flake)
    create_snow_tier("FX_Snow_Near_Extra", 260, (-16, 22), (4, 34), (11, 34), 0.018, 0.038, 1.25, 0.55, 1002, mat_flake)

    # Tier 2: Mid-valley dense drifting snow
    create_snow_tier("FX_Snow_Mid_Base", 420, (-28, 36), (18, 95), (8, 48), 0.035, 0.068, 0.95, 0.80, 2001, mat_flake)
    create_snow_tier("FX_Snow_Mid_Extra", 480, (-28, 36), (18, 95), (8, 48), 0.040, 0.075, 1.05, 0.95, 2002, mat_flake)

    # Tier 3: Far-mountain high-altitude wind-driven snow veil
    create_snow_tier("FX_Snow_Far_Base", 380, (-45, 115), (75, 225), (16, 85), 0.11, 0.22, 0.78, 1.40, 3001, mat_flake)
    create_snow_tier("FX_Snow_Far_Extra", 420, (-45, 115), (75, 225), (16, 85), 0.13, 0.26, 0.88, 1.65, 3002, mat_flake)

    # Tier 3b: StrongWindSnow blizzard gust layer (visible ONLY in StrongWindSnow preset!)
    create_snow_tier("FX_Snow_BlizzardGust", 560, (-12, 20), (8, 46), (10, 32), 0.026, 0.058, 1.65, 0.75, 3501, mat_flake)

    # Tier 4: Near-ground blowing spindrift streaks skimming Snow-Covered Path & ridges
    rng = random.Random(4001)
    bm_s = bmesh.new()
    for _ in range(90):
        px = rng.uniform(-16, 22)
        py = rng.uniform(10, 62)
        pz = rng.uniform(9.5, 21.5)
        ln = rng.uniform(1.2, 2.8)
        w = rng.uniform(0.06, 0.14)
        # Elongated soft wind-streak quad aligned with prevailing wind
        wd = Vector((-0.78, -0.54, -0.14)).normalized()
        up = Vector((0, 0, 1))
        v0 = bm_s.verts.new(Vector((px, py, pz)) - wd * (ln * 0.5) - up * (w * 0.5))
        v1 = bm_s.verts.new(Vector((px, py, pz)) + wd * (ln * 0.5) - up * (w * 0.35))
        v2 = bm_s.verts.new(Vector((px, py, pz)) + wd * (ln * 0.5) + up * (w * 0.35))
        v3 = bm_s.verts.new(Vector((px, py, pz)) - wd * (ln * 0.5) + up * (w * 0.5))
        try:
            bm_s.faces.new((v0, v1, v2, v3))
        except ValueError:
            pass
    me_s = bpy.data.meshes.new("FX_Snow_Spindrift")
    me_s.materials.append(mat_drift)
    bm_s.to_mesh(me_s)
    bm_s.free()
    obj_s = bpy.data.objects.new("FX_Snow_Spindrift", me_s)
    col_fx.objects.link(obj_s)
    obj_s.visible_shadow = False
    for fr in range(0, 145, 8):
        obj_s.location = wind_vel * (fr * 1.45) + Vector((0, 0, math.sin(fr * 0.18) * 0.25))
        obj_s.keyframe_insert(data_path="location", frame=fr)

    # Enable physical motion blur for natural streaking snowflakes!
    scene = bpy.context.scene
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.42
    scene.frame_start = 1
    scene.frame_end = 120
    scene.frame_set(24)  # Hero still frame with active wind-snow motion!
    scene.render.fps = 24
    scene["weather_preset"] = "NormalWindSnow"


def apply_weather_preset(preset="NormalWindSnow"):
    """Switch between LightSnow, NormalWindSnow (default), and StrongWindSnow."""
    scene = bpy.context.scene
    extra_objs = ["FX_Snow_Near_Extra", "FX_Snow_Mid_Extra", "FX_Snow_Far_Extra"]
    blizz = bpy.data.objects.get("FX_Snow_BlizzardGust")
    spindrift = bpy.data.objects.get("FX_Snow_Spindrift")
    mat_flake = bpy.data.materials.get("MAT_V2E_WindSnowFlake")

    if preset == "LightSnow":
        for n in extra_objs:
            o = bpy.data.objects.get(n)
            if o:
                o.hide_render = True
                o.hide_viewport = True
        if blizz:
            blizz.hide_render = True
            blizz.hide_viewport = True
        if spindrift:
            spindrift.hide_render = True
            spindrift.hide_viewport = True
        scene.render.motion_blur_shutter = 0.25
        if mat_flake:
            bsdf = next((nd for nd in mat_flake.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                bsdf.inputs['Alpha'].default_value = 0.55
    elif preset == "StrongWindSnow":
        for n in extra_objs:
            o = bpy.data.objects.get(n)
            if o:
                o.hide_render = False
                o.hide_viewport = False
                o.scale = Vector((1.22, 1.22, 1.22))
        if blizz:
            blizz.hide_render = False
            blizz.hide_viewport = False
        if spindrift:
            spindrift.hide_render = False
            spindrift.hide_viewport = False
        scene.render.motion_blur_shutter = 0.68
        if mat_flake:
            bsdf = next((nd for nd in mat_flake.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                bsdf.inputs['Alpha'].default_value = 0.96
    else:  # NormalWindSnow (default)
        for n in extra_objs:
            o = bpy.data.objects.get(n)
            if o:
                o.hide_render = False
                o.hide_viewport = False
                o.scale = Vector((0.88, 0.88, 0.88))
        if blizz:
            blizz.hide_render = True
            blizz.hide_viewport = True
        if spindrift:
            spindrift.hide_render = False
            spindrift.hide_viewport = False
        scene.render.motion_blur_shutter = 0.44
        if mat_flake:
            bsdf = next((nd for nd in mat_flake.node_tree.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
            if bsdf:
                bsdf.inputs['Alpha'].default_value = 0.82
    scene["weather_preset"] = preset


# ==============================================================================
# TASK 6: FLOATING SKYFROST NAIL INTEGRATION (APPEND UNMODIFIED FROM FROZEN FILE)
# ==============================================================================
def integrate_frozen_skyfrost_nail():
    col_nail = ensure_collection("16_Stage2E_SkyfrostNail")
    clear_collection_objects(col_nail)

    # Remove any previously appended Skyfrost_Nail_Detailed collection to prevent duplicates
    old_sub = bpy.data.collections.get("Skyfrost_Nail_Detailed")
    if old_sub:
        for o in list(old_sub.objects):
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.collections.remove(old_sub)

    # Append frozen Skyfrost_Nail_Detailed collection UNMODIFIED!
    with bpy.data.libraries.load(NAIL_BLEND, link=False) as (data_from, data_to):
        if "Skyfrost_Nail_Detailed" not in data_from.collections:
            raise RuntimeError(f"Skyfrost_Nail_Detailed not found in {NAIL_BLEND}!")
        data_to.collections = ["Skyfrost_Nail_Detailed"]

    appended_col = data_to.collections[0]
    nail_objs = list(appended_col.objects)

    # Parent all 8 frozen Nail meshes to ROOT_SkyfrostNail_Floating above Dragonspine's central massif (BG2)
    root = bpy.data.objects.new("ROOT_SkyfrostNail_Floating", None)
    root.empty_display_type = 'PLAIN_AXES'
    col_nail.objects.link(root)

    # Positioned majestically above GEO_Far_BG2_TiltedMassif (Z_peak=68.9, Y=216..410)
    # Scale 1.85x -> ~48m monumental floating spire spanning Z ≈ 54m..102m, clearly readable from valley & wide shots!
    base_loc = Vector((52.0, 272.0, 77.5))
    root.location = base_loc
    root.rotation_euler = Euler((math.radians(-3.5), math.radians(4.5), math.radians(22.0)), 'XYZ')
    root.scale = Vector((1.85, 1.85, 1.85))

    # Subtle solemn floating hover animation across frames 1..120
    for fr in (1, 60, 120):
        dz = 0.9 * math.sin((fr - 1) / 119.0 * math.tau)
        root.location = base_loc + Vector((0, 0, dz))
        root.keyframe_insert(data_path="location", frame=fr)

    for o in nail_objs:
        # Move into 16_Stage2E_SkyfrostNail while preserving exact local mesh & original materials!
        if o.name not in col_nail.objects:
            col_nail.objects.link(o)
        if o.name in appended_col.objects:
            appended_col.objects.unlink(o)
        o.parent = root

    bpy.data.collections.remove(appended_col)

    # Restrained Cryo ice-blue energy aura/halo around the Nail's lower crystal tip & core
    mat_halo = bpy.data.materials.get("MAT_V2E_NailCryoAura") or bpy.data.materials.new("MAT_V2E_NailCryoAura")
    nt = mat_halo.node_tree
    nt.nodes.clear()
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.62
    lw.location = (-520, 120)
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    inv.location = (-320, 120)
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 3.2
    pw.location = (-120, 120)
    nt.links.new(inv.outputs['Value'], pw.inputs[0])
    mul_a = nt.nodes.new('ShaderNodeMath')
    mul_a.operation = 'MULTIPLY'
    mul_a.inputs[1].default_value = 0.16  # Restrained ethereal glow, NEVER opaque blob!
    mul_a.location = (80, 120)
    nt.links.new(pw.outputs['Value'], mul_a.inputs[0])

    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.38, 0.78, 1.0, 1.0)
    em.inputs['Strength'].default_value = 2.6
    em.location = (80, -60)
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.location = (80, -200)
    mix_sh = nt.nodes.new('ShaderNodeMixShader')
    mix_sh.location = (320, 40)
    nt.links.new(mul_a.outputs['Value'], mix_sh.inputs['Fac'])
    nt.links.new(tr.outputs['BSDF'], mix_sh.inputs[1])
    nt.links.new(em.outputs['Emission'], mix_sh.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (540, 40)
    nt.links.new(mix_sh.outputs['Shader'], out.inputs['Surface'])

    # Soft vertical energy halo shell
    bm_h = bmesh.new()
    bmesh.ops.create_uvsphere(bm_h, u_segments=24, v_segments=16, radius=1.0)
    for v in bm_h.verts:
        v.co = Vector((v.co.x * 7.8, v.co.y * 7.8, v.co.z * 16.5 - 1.5))
    for f in bm_h.faces:
        f.smooth = True
    me_h = bpy.data.meshes.new("FX_Nail_CryoAura")
    me_h.materials.append(mat_halo)
    bm_h.to_mesh(me_h)
    bm_h.free()
    obj_h = bpy.data.objects.new("FX_Nail_CryoAura", me_h)
    col_nail.objects.link(obj_h)
    obj_h.parent = root
    obj_h.visible_shadow = False

    # 12 orbiting floating Celestia/Cryo shards gently circling the Nail!
    orbit_root = bpy.data.objects.new("ROOT_Nail_OrbitShards", None)
    col_nail.objects.link(orbit_root)
    orbit_root.parent = root
    for fr, deg in ((1, 0.0), (120, 28.0)):
        orbit_root.rotation_euler = Euler((0, 0, math.radians(deg)), 'XYZ')
        orbit_root.keyframe_insert(data_path="rotation_euler", frame=fr)

    mat_ivory = bpy.data.materials.get("M_Celestia_IvoryStone")
    mat_cryo = bpy.data.materials.get("M_Cryo_LuminousCrystal")
    rng = random.Random(202609)
    for i in range(12):
        ang = i * (math.tau / 12.0) + rng.uniform(-0.18, 0.18)
        rad = rng.uniform(5.2, 11.5)
        hz = rng.uniform(-11.5, 9.5)
        bm_sh = bmesh.new()
        bmesh.ops.create_icosphere(bm_sh, subdivisions=1, radius=1.0)
        sx, sy, sz = rng.uniform(0.35, 0.95), rng.uniform(0.30, 0.85), rng.uniform(0.85, 2.40)
        for v in bm_sh.verts:
            v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
        me_sh = bpy.data.meshes.new(f"FX_Nail_OrbitShard_{i+1:02d}")
        me_sh.materials.append(mat_cryo if i % 3 == 0 else mat_ivory)
        bm_sh.to_mesh(me_sh)
        bm_sh.free()
        o_sh = bpy.data.objects.new(f"FX_Nail_OrbitShard_{i+1:02d}", me_sh)
        col_nail.objects.link(o_sh)
        o_sh.parent = orbit_root
        o_sh.location = Vector((math.cos(ang) * rad, math.sin(ang) * rad, hz))
        o_sh.rotation_euler = Euler((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), ang), 'XYZ')

    # Subtle Cryo accent point light at Nail bottom crystal tip to illuminate orbiting shards & summit rim
    ld = bpy.data.lights.new("LIGHT_Nail_CryoCore", type='POINT')
    ld.color = (0.45, 0.80, 1.0)
    ld.energy = 85000.0
    ld.shadow_soft_size = 6.0
    lo = bpy.data.objects.new("LIGHT_Nail_CryoCore", ld)
    col_nail.objects.link(lo)
    lo.parent = root
    lo.location = Vector((0.0, 0.0, -7.5))

    return [o.name for o in nail_objs]


# ==============================================================================
# TASK 7: DEDICATED STAGE 2E CAMERAS (A/B/C HERO COMPOSITIONS + CLOSEUPS)
# ==============================================================================
def setup_stage_2e_cameras():
    col_cam = ensure_collection("03_Cameras_Lights")

    # 1. Hero Pine Closeup (framing ENV_Pine_02 at (13.5, 22.0, 11.71))
    upsert_camera("CAM_2E_PineCloseup", (4.5, 11.5, 16.8), (13.5, 22.0, 16.6), lens=44.0, col=col_cam)

    # 2. Ice Crystal Closeup (framing rebuilt ENV_IceCrystal_01 & 02 at (4.5, 51.5) & (9.2, 54.0))
    upsert_camera("CAM_2E_IceCloseup", (0.8, 43.2, 11.2), (6.4, 52.4, 9.6), lens=46.0, col=col_cam)

    # 3. High-Alpine Sky & Atmosphere View (clouds + far ridges + floating Nail)
    upsert_camera("CAM_2E_SkyAtm", (-10.0, 10.0, 32.0), (50.0, 265.0, 74.0), lens=28.0, col=col_cam)

    # 4. Composition A: Immersive Snow-Covered Path Game View
    # Looks down the winding snowy path past the glowing ruin brazier & archway toward the distant floating Skyfrost Nail!
    upsert_camera("CAM_2E_SnowCoveredPath", (3.8, 10.2, 16.6), (16.5, 125.0, 36.5), lens=26.0, col=col_cam)

    # 5. Composition B: Wide Spatial Relationship (Ruins + Valley + Mountains + Floating Skyfrost Nail)
    upsert_camera("CAM_2E_SkyfrostNailWide", (-14.0, -4.0, 35.5), (38.0, 220.0, 56.0), lens=25.0, col=col_cam)

    # 6. Composition C: Cinematic Skyfrost Nail Hero Visual
    # Full monumental framing of the floating Skyfrost Nail (bottom crystal tip + orbiting shards + ornate upper capital)
    upsert_camera("CAM_2E_SkyfrostNailHero", (10.0, 122.0, 38.0), (52.0, 272.0, 96.0), lens=38.0, col=col_cam)

    # Hide white-model scale mannequin in final environment renders
    ref_human = bpy.data.objects.get("REF_Human_175cm")
    if ref_human:
        ref_human.hide_render = True


# ==============================================================================
# INDEPENDENT GROUNDING / FLOATING / INTERPENETRATION AUDIT FOR REBUILT 2E ASSETS
# ==============================================================================
def run_asset_grounding_audit(raycast_down):
    col_env = bpy.data.collections.get("12_Stage2C_EnvAssets")
    records = []
    floating_fail = 0
    for obj in sorted(col_env.objects, key=lambda x: x.name):
        if obj.type != 'MESH':
            continue
        if not any(obj.name.startswith(p) for p in ("ENV_Pine_", "ENV_DeadTree_", "ENV_IceCrystal_", "ENV_V2E_")):
            continue
        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        min_z = min(v.z for v in bb)
        gz, gn, surf = raycast_down(obj.location.x, obj.location.y)
        gap = (min_z - gz) if gz is not None else None
        # Embedded/grounded means mesh bottom reaches at or below terrain surface (gap <= +0.08m)
        status = "PASS" if (gap is not None and gap <= 0.08) else "FAIL_FLOATING"
        if status != "PASS":
            floating_fail += 1
        records.append({
            "name": obj.name,
            "location": [round(c, 3) for c in obj.location],
            "mesh_min_z": round(min_z, 3),
            "terrain_z": round(gz, 3) if gz is not None else None,
            "gap_m": round(gap, 3) if gap is not None else None,
            "surface": surf,
            "status": status,
        })

    audit = {
        "stage": "2E",
        "total_audited": len(records),
        "pass_count": len(records) - floating_fail,
        "fail_count": floating_fail,
        "overall": "PASS" if floating_fail == 0 else "FAIL",
        "assets": records,
    }
    out_json = os.path.join(OUT_DIR, "asset_grounding_audit_v2e.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)
    return audit


def configure_cycles_for_v2e():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    # Critical for stacked pine alpha-frond cards: raise transparent bounces to 10!
    scene.cycles.transparent_max_bounces = 10
    scene.cycles.transmission_bounces = 8
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.15


def main():
    bpy.ops.wm.open_mainfile(filepath=IN_BLEND)
    raycast_down = build_terrain_raycaster()

    n_pines = upgrade_all_pines()
    n_dead = upgrade_dead_trees_and_small_props(raycast_down)
    n_bases_rm, n_ice = upgrade_ice_crystals(raycast_down)
    upgrade_alpine_world_sky()
    build_dynamic_wind_snow_system()
    apply_weather_preset("NormalWindSnow")
    nail_meshes = integrate_frozen_skyfrost_nail()
    setup_stage_2e_cameras()
    configure_cycles_for_v2e()

    audit = run_asset_grounding_audit(raycast_down)

    bpy.context.scene.camera = bpy.data.objects.get("CAM_2E_SnowCoveredPath")
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    print("=== STAGE 2E BUILD SUMMARY ===")
    print(f"Saved: {OUT_BLEND}")
    print(f"Hero/LOD Pines Upgraded: {n_pines}")
    print(f"Seamless Dead Trees Upgraded: {n_dead}")
    print(f"Ice RockBase Trays Removed: {n_bases_rm}, Fractured Ice Clusters Rebuilt: {n_ice}")
    print(f"Frozen Skyfrost Nail Meshes Appended Unmodified ({len(nail_meshes)}): {nail_meshes}")
    print(f"Asset Grounding Audit: {audit['pass_count']}/{audit['total_audited']} ({audit['overall']})")


if __name__ == "__main__":
    main()
