import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Clean scene
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for mesh in list(bpy.data.meshes):
    bpy.data.meshes.remove(mesh)
for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)

col_nail = bpy.data.collections.new("Skyfrost_Nail_Detailed")
bpy.context.scene.collection.children.link(col_nail)
col_rig = bpy.data.collections.new("Studio_Rig")
bpy.context.scene.collection.children.link(col_rig)

def link_obj(obj, col=col_nail):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def shaft_radius(z):
    t = max(0.0, min(1.0, (z - 3.6) / (21.85 - 3.6)))
    flare = 0.34 * (max(0.0, (t - 0.55) / 0.45) ** 1.8)
    return 1.02 + 0.56 * t + flare

def cyl_pt(ang, z, dr=0.0, r_override=None):
    r_base = r_override if r_override is not None else shaft_radius(z)
    r = r_base + dr
    return Vector((r * math.cos(ang), r * math.sin(ang), z))

def add_surface_ribbon(bm, pts_az, width_tan=0.075, height_rad=0.105, r_override_fn=None, closed=False, base_embed=-0.045):
    n = len(pts_az)
    if n < 2:
        return
    rings = []
    for idx, (ang, z) in enumerate(pts_az):
        p_prev = pts_az[(idx - 1) % n] if (closed or idx > 0) else pts_az[idx]
        p_next = pts_az[(idx + 1) % n] if (closed or idx < n - 1) else pts_az[idx]
        r_c = r_override_fn(z) if r_override_fn else shaft_radius(z)
        da = p_next[0] - p_prev[0]
        dz = p_next[1] - p_prev[1]
        ds = da * r_c
        L = max(math.hypot(ds, dz), 1e-5)
        ns = -dz / L
        nz = ds / L
        hw = width_tan * 0.5
        hw_top = hw * 0.60

        a_l0 = ang + (ns * hw) / r_c
        z_l0 = z + nz * hw
        a_r0 = ang - (ns * hw) / r_c
        z_r0 = z - nz * hw
        a_l1 = ang + (ns * hw_top) / r_c
        z_l1 = z + nz * hw_top
        a_r1 = ang - (ns * hw_top) / r_c
        z_r1 = z - nz * hw_top

        r_l0 = r_override_fn(z_l0) if r_override_fn else shaft_radius(z_l0)
        r_r0 = r_override_fn(z_r0) if r_override_fn else shaft_radius(z_r0)
        r_l1 = r_override_fn(z_l1) if r_override_fn else shaft_radius(z_l1)
        r_r1 = r_override_fn(z_r1) if r_override_fn else shaft_radius(z_r1)

        v0 = bm.verts.new(cyl_pt(a_l0, z_l0, base_embed, r_l0))
        v1 = bm.verts.new(cyl_pt(a_r0, z_r0, base_embed, r_r0))
        v2 = bm.verts.new(cyl_pt(a_r1, z_r1, height_rad, r_r1))
        v3 = bm.verts.new(cyl_pt(a_l1, z_l1, height_rad, r_l1))
        rings.append((v0, v1, v2, v3))

    count = n if closed else n - 1
    for i in range(count):
        r0 = rings[i]
        r1 = rings[(i + 1) % n]
        for q in range(4):
            nq = (q + 1) % 4
            bm.faces.new((r0[q], r0[nq], r1[nq], r1[q]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])

# ==============================================================================
# 1. HIGH-RES 4-SIDED SHAFT WITH DUAL GROOVES & CHISELED LOWER FRACTURE
# ==============================================================================
def build_shaft():
    bm = bmesh.new()
    segs = 96
    n_z = 42

    def bottom_z_at(ang):
        base = 4.65 + 0.85 * math.cos(ang - 0.85)
        steps = 0.36 * math.sin(ang * 3.0 + 0.4) + 0.24 * math.cos(ang * 5.0 - 0.8) + 0.14 * math.sin(ang * 9.0)
        return base + steps

    rings = []
    for zi in range(n_z + 1):
        tz = zi / n_z
        ring = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            zb = bottom_z_at(ang)
            z = zb + (21.92 - zb) * tz
            ch_w = 1.0 if z < 14.8 else max(0.0, 1.0 - (z - 14.8) / 1.4)
            dr = 0.0

            # 4 recessed corner channels
            corner_dist = abs(math.cos(2.0 * ang))
            if corner_dist < 0.105:
                dr -= 0.085 * ch_w * ((1.0 - corner_dist / 0.105) ** 1.4)

            # Dual flanking vertical energy-vein grooves on each of the 4 broad faces
            local_ang = ((ang + math.pi / 4.0) % (math.pi / 2.0)) - math.pi / 4.0
            for g_off in (-0.42, 0.42):
                dg = abs(local_ang - g_off)
                if dg < 0.052 and z < 15.2:
                    g_fade = 1.0 if z < 14.3 else max(0.0, 1.0 - (z - 14.3) / 0.9)
                    dr -= 0.060 * g_fade * (1.0 - dg / 0.052)

            # Fine center vertical groove above & below small diamond
            dc = abs(local_ang)
            if dc < 0.030 and 5.2 < z < 14.6 and not (10.55 < z < 12.25):
                dr -= 0.035 * (1.0 - dc / 0.030)

            # Subtle organic stone weathering near bottom fracture
            if z < 8.5:
                w_n = mnoise.noise(Vector((math.cos(ang) * 2.5, math.sin(ang) * 2.5, z * 0.8)))
                dr += 0.018 * w_n * (1.0 - (z - 3.8) / 4.7)

            r = shaft_radius(z) + dr
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)

    for zi in range(n_z):
        r0, r1 = rings[zi], rings[zi + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(rings[-1])

    inner_bot = []
    for i in range(segs):
        v_out = rings[0][i]
        ang = 2.0 * math.pi * i / segs
        r_in = 0.62
        inner_bot.append(bm.verts.new((r_in * math.cos(ang), r_in * math.sin(ang), v_out.co.z + 0.28)))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((rings[0][ni], rings[0][i], inner_bot[i], inner_bot[ni]))
    bm.faces.new(list(reversed(inner_bot)))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Nail_Shaft_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("SM_Nail_Shaft", mesh)
    link_obj(obj)
    return obj, bottom_z_at

# ==============================================================================
# 2. COLLAR RING + DUAL ANTIQUE-GOLD TRIM BANDS
# ==============================================================================
def build_collar_ring():
    bm = bmesh.new()
    segs = 96
    profile = [
        (1.86, 21.76),
        (2.06, 21.86),
        (2.08, 21.98),
        (2.38, 22.14),
        (2.44, 22.30),
        (2.40, 22.48),
        (2.24, 22.62),
        (2.28, 22.74),
        (2.14, 22.86),
        (1.94, 22.96),
    ]
    rings = []
    for r, z in profile:
        rings.append([bm.verts.new((r * math.cos(2*math.pi*i/segs), r * math.sin(2*math.pi*i/segs), z)) for i in range(segs)])
    for zi in range(len(rings) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((rings[zi][i], rings[zi][ni], rings[zi+1][ni], rings[zi+1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Nail_CollarRing_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("SM_Nail_CollarRing", mesh)
    link_obj(obj)

# ==============================================================================
# 3. UNIFIED SOLID BROKEN FLARED-BELL CAPITAL WITH MICRO-FRACTURED STONE TOP
# ==============================================================================
def build_capital():
    bm = bmesh.new()
    segs = 96
    z_base = 22.78
    n_steps = 22

    def cap_r(z):
        u = max(0.0, (z - 22.88) / 4.25)
        return 1.98 + 1.82 * (u ** 1.70)

    def top_z_at(ang):
        ang_n = ((ang + math.pi) % (2.0 * math.pi)) - math.pi
        main_lip = 2.62 * math.exp(-((ang_n - 0.08) ** 2) / 0.44)
        mid_scallop = 1.05 * math.exp(-((ang_n + 0.78) ** 2) / 0.11)
        back_scallop = 0.85 * math.exp(-((ang_n - 0.92) ** 2) / 0.14)
        front_crest = 0.34 * math.exp(-((ang_n + 1.68) ** 2) / 0.18)
        base = 24.32 + 0.20 * math.cos(ang_n)
        return base + main_lip + mid_scallop + back_scallop + front_crest

    outer_rings = []
    for s in range(n_steps + 1):
        t = s / n_steps
        o_r = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            zt = top_z_at(ang)
            z = z_base + (zt - z_base) * t
            r_out = cap_r(z)
            if s == n_steps:
                r_out -= 0.06
            elif s == n_steps - 1:
                r_out -= 0.01
            o_r.append(bm.verts.new((r_out * math.cos(ang), r_out * math.sin(ang), z)))
        outer_rings.append(o_r)

    for s in range(n_steps):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((outer_rings[s][i], outer_rings[s][ni], outer_rings[s+1][ni], outer_rings[s+1][i]))
    bm.faces.new(list(reversed(outer_rings[0])))

    # Solid top cap with subtle natural stone fracture micro-relief (never flat CAD!)
    top_rings = [outer_rings[-1]]
    center_xy = Vector((0.32, 0.0))
    for ring_t, z_off in ((0.91, 0.04), (0.72, -0.04), (0.42, -0.14)):
        tr = []
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            zt = top_z_at(ang)
            p_outer = Vector((cap_r(zt) * math.cos(ang), cap_r(zt) * math.sin(ang)))
            p_xy = center_xy.lerp(p_outer, ring_t)
            z_plane = 25.10 + 0.44 * p_xy.x
            stone_rough = mnoise.noise(Vector((p_xy.x * 1.4, p_xy.y * 1.4, 2.3))) * 0.055 * (1.0 - ring_t)
            z_c = zt * (ring_t ** 1.35) + z_plane * (1.0 - (ring_t ** 1.35)) + z_off + stone_rough
            tr.append(bm.verts.new((p_xy.x, p_xy.y, z_c)))
        top_rings.append(tr)

    for ri in range(len(top_rings) - 1):
        r0, r1 = top_rings[ri], top_rings[ri + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    center_top = bm.verts.new((center_xy.x, center_xy.y, 24.98))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((top_rings[-1][i], top_rings[-1][ni], center_top))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Nail_UpperCapital_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new("SM_Nail_UpperCapital", mesh)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    link_obj(obj)
    return top_z_at, cap_r

# ==============================================================================
# 4. MULTI-FACETED CUT CRYSTAL INLAYS, DENSE FILIGREE LATTICE, COLLAR GOLD BANDS
#    & 3D GLOWING CRYO ENERGY VEINS ON LOWER SHAFT!
# ==============================================================================
def make_faceted_teardrop(bm_gem, ang_c, z_c, h_top, h_bot, w_half, r_fn, n_pts=24,
                          clip_top_fn=None, dome_rad=0.12):
    """2-tier chamfered gem-cut teardrop (outer bevel + crown table) for crisp crystal reflections!"""
    outer_pts, crown_pts = [], []
    for i in range(n_pts):
        theta = 2.0 * math.pi * i / n_pts
        ct, st = math.cos(theta), math.sin(theta)
        if ct >= 0:
            dz, dy = h_top * ct, w_half * st
        else:
            u = -ct
            dz = -h_bot * (u ** 0.92)
            dy = w_half * st * ((1.0 - u) ** 0.42)
        for scale, lst in ((1.0, outer_pts), (0.58, crown_pts)):
            z = z_c + dz * scale
            r = r_fn(z)
            a = ang_c + (dy * scale) / max(r, 0.5)
            if clip_top_fn is not None:
                z = min(z, clip_top_fn(a) - (0.08 if scale == 1.0 else 0.14))
            lst.append((a, z))

    v_out = [bm_gem.verts.new(cyl_pt(a, z, 0.005, r_fn(z))) for a, z in outer_pts]
    v_crn = [bm_gem.verts.new(cyl_pt(a, z, dome_rad * 0.78, r_fn(z))) for a, z in crown_pts]
    z_apex = z_c + (h_top - h_bot) * 0.15
    if clip_top_fn is not None:
        z_apex = min(z_apex, clip_top_fn(ang_c) - 0.18)
    v_apex = bm_gem.verts.new(cyl_pt(ang_c, z_apex, dome_rad, r_fn(z_apex)))
    v_back = bm_gem.verts.new(cyl_pt(ang_c, z_apex, -0.06, r_fn(z_apex)))

    for i in range(n_pts):
        ni = (i + 1) % n_pts
        bm_gem.faces.new((v_out[i], v_out[ni], v_crn[ni], v_crn[i]))  # crisp gem bevel facet
        bm_gem.faces.new((v_crn[i], v_crn[ni], v_apex))               # crown facet
        bm_gem.faces.new((v_out[ni], v_out[i], v_back))

def make_faceted_diamond(bm_gem, ang_c, z_c, h_half, w_half, r_fn, dome_rad=0.10):
    pts = [(0.0, h_half), (w_half, 0.0), (0.0, -h_half), (-w_half, 0.0)]
    v_out, v_crn = [], []
    for dy, dz in pts:
        z0 = z_c + dz
        r0 = r_fn(z0)
        v_out.append(bm_gem.verts.new(cyl_pt(ang_c + dy / max(r0, 0.5), z0, 0.005, r0)))
        z1 = z_c + dz * 0.55
        r1 = r_fn(z1)
        v_crn.append(bm_gem.verts.new(cyl_pt(ang_c + (dy * 0.55) / max(r1, 0.5), z1, dome_rad * 0.78, r1)))
    v_apex = bm_gem.verts.new(cyl_pt(ang_c, z_c, dome_rad, r_fn(z_c)))
    v_back = bm_gem.verts.new(cyl_pt(ang_c, z_c, -0.06, r_fn(z_c)))
    for i in range(4):
        ni = (i + 1) % 4
        bm_gem.faces.new((v_out[i], v_out[ni], v_crn[ni], v_crn[i]))
        bm_gem.faces.new((v_crn[i], v_crn[ni], v_apex))
        bm_gem.faces.new((v_out[ni], v_out[i], v_back))

def build_detailed_filigree_and_veins(top_z_fn, cap_r_fn, bottom_z_fn):
    bm_trim = bmesh.new()
    bm_gem = bmesh.new()
    bm_vein = bmesh.new()

    # 0. Dual antique-gold metallic molding bands hugging the upper & lower collar grooves!
    for z_band, r_band, wt, hr in ((22.74, 2.26, 0.085, 0.065), (21.92, 2.09, 0.085, 0.065)):
        ring_pts = [(2.0 * math.pi * i / 72, z_band) for i in range(72)]
        add_surface_ribbon(bm_trim, ring_pts, width_tan=wt, height_rad=hr,
                           r_override_fn=lambda z, rb=r_band: rb, closed=True)

    # A. UPPER CAPITAL (4 teardrops + double U-arches + dense woven diamond scale lattice)
    for k in range(4):
        ang_c = k * (math.pi / 2.0) - math.pi / 2.0
        make_faceted_teardrop(bm_gem, ang_c, z_c=24.35, h_top=1.05, h_bot=1.00, w_half=0.72,
                              r_fn=cap_r_fn, n_pts=24, clip_top_fn=top_z_fn, dome_rad=0.115)
        for dy_scale, dz_off, w_t, h_r in ((1.02, -1.12, 0.13, 0.105), (1.24, -1.34, 0.095, 0.075)):
            arch_pts = []
            for s in range(21):
                u = -1.0 + 2.0 * (s / 20.0)
                dy = u * dy_scale
                dz = dz_off + 2.05 * (u ** 2)
                z = 24.35 + dz
                r = cap_r_fn(z)
                a = ang_c + dy / r
                z = max(22.92, min(z, top_z_fn(a) - 0.08))
                arch_pts.append((a, z))
            add_surface_ribbon(bm_trim, arch_pts, width_tan=w_t, height_rad=h_r, r_override_fn=cap_r_fn)

        # Dense woven diagonal scale lattice in the capital spandrels (3 criss-crossing tiers!)
        ang_sp = ang_c + math.pi / 4.0
        for row_z, half_h, half_w in ((23.22, 0.30, 0.28), (23.78, 0.34, 0.30), (24.36, 0.36, 0.32)):
            for side in (-1, 1):
                zt = min(row_z + half_h, top_z_fn(ang_sp) - 0.10)
                zm = min(row_z, top_z_fn(ang_sp) - 0.10)
                zb = max(22.94, row_z - half_h)
                if zt > zb + 0.14:
                    a_m = ang_sp + side * half_w / cap_r_fn(zm)
                    add_surface_ribbon(bm_trim, [(ang_sp, zt), (a_m, zm), (ang_sp, zb)],
                                       width_tan=0.058, height_rad=0.052, r_override_fn=cap_r_fn)

    # B. MAIN UPPER FILIGREE BELOW COLLAR + SHAFT GOLD RAILS + 3D GLOWING CRYO VEINS
    for k in range(4):
        ang_c = k * (math.pi / 2.0) - math.pi / 2.0
        ang_diag = ang_c + math.pi / 4.0

        make_faceted_teardrop(bm_gem, ang_c, z_c=20.12, h_top=1.10, h_bot=1.52, w_half=0.72,
                              r_fn=shaft_radius, n_pts=24, dome_rad=0.135)
        make_faceted_diamond(bm_gem, ang_c, z_c=17.45, h_half=0.80, w_half=0.38, r_fn=shaft_radius, dome_rad=0.105)
        make_faceted_teardrop(bm_gem, ang_c, z_c=15.60, h_top=0.52, h_bot=0.64, w_half=0.25,
                              r_fn=shaft_radius, n_pts=16, dome_rad=0.085)

        # Interlaced double-X ribbons
        for side in (-1, 1):
            pts = []
            for s in range(15):
                t = s / 14.0
                z = 21.52 - t * 3.07
                dy = side * 0.85 * math.sin(t * math.pi)
                pts.append((ang_c + dy / shaft_radius(z), z))
            for s in range(1, 11):
                t = s / 10.0
                z = 18.45 - t * 2.05
                dy = -side * 0.45 * math.sin(t * math.pi)
                pts.append((ang_c + dy / shaft_radius(z), z))
            for s in range(1, 9):
                t = s / 8.0
                z = 16.40 - t * 1.58
                dy = side * 0.30 * math.sin(t * math.pi)
                pts.append((ang_c + dy / shaft_radius(z), z))
            add_surface_ribbon(bm_trim, pts, width_tan=0.125, height_rad=0.105, r_override_fn=shaft_radius)

        # Outer grand arch ending cleanly at 45° corner diamond apex
        for side in (-1, 1):
            arch_pts = []
            ang_end = ang_c + side * (math.pi / 4.0)
            for s in range(13):
                t = s / 12.0
                ang = ang_c + (ang_end - ang_c) * t
                z = 21.68 - 2.53 * (t ** 1.65)
                arch_pts.append((ang, z))
            add_surface_ribbon(bm_trim, arch_pts, width_tan=0.13, height_rad=0.095, r_override_fn=shaft_radius)

        # Dense woven diamond lattice in the lower-collar spandrels (3 tiers!)
        for row_z, half_h, half_w in ((21.35, 0.36, 0.36), (20.72, 0.38, 0.32), (20.06, 0.38, 0.26)):
            for side in (-1, 1):
                p_top = (ang_diag, min(21.74, row_z + half_h))
                p_mid = (ang_diag + side * half_w / shaft_radius(row_z), row_z)
                p_bot = (ang_diag, row_z - half_h)
                add_surface_ribbon(bm_trim, [p_top, p_mid, p_bot], width_tan=0.056, height_rad=0.048,
                                   r_override_fn=shaft_radius)

        # Tall slender 45° corner diamond + nested inner diamond frame
        make_faceted_diamond(bm_gem, ang_diag, z_c=17.55, h_half=1.42, w_half=0.39, r_fn=shaft_radius, dome_rad=0.095)
        for side in (-1, 1):
            d_pts = [(ang_diag, 19.15), (ang_diag + side * 0.46 / shaft_radius(17.55), 17.55), (ang_diag, 15.95)]
            add_surface_ribbon(bm_trim, d_pts, width_tan=0.105, height_rad=0.09, r_override_fn=shaft_radius)
            nd_pts = [(ang_diag, 18.18), (ang_diag + side * 0.19 / shaft_radius(17.55), 17.55), (ang_diag, 16.92)]
            add_surface_ribbon(bm_trim, nd_pts, width_tan=0.052, height_rad=0.105, r_override_fn=shaft_radius)

        # Lower shaft small diamond + double gold frame + top/bottom gold finials
        make_faceted_diamond(bm_gem, ang_c, z_c=11.40, h_half=0.62, w_half=0.28, r_fn=shaft_radius, dome_rad=0.08)
        for side in (-1, 1):
            sd_pts = [(ang_c, 12.14), (ang_c + side * 0.35 / shaft_radius(11.40), 11.40), (ang_c, 10.66)]
            add_surface_ribbon(bm_trim, sd_pts, width_tan=0.085, height_rad=0.075, r_override_fn=shaft_radius)
        # Tiny vertical gold spear finials above & below the small diamond
        add_surface_ribbon(bm_trim, [(ang_c, 12.14), (ang_c, 12.72)], width_tan=0.055, height_rad=0.055, r_override_fn=shaft_radius)
        add_surface_ribbon(bm_trim, [(ang_c, 10.66), (ang_c, 10.08)], width_tan=0.055, height_rad=0.055, r_override_fn=shaft_radius)

        # Slender vertical gold trim rails flanking the 2 glowing vertical cryo vein channels on the shaft!
        for g_off in (-0.42, 0.42):
            ang_g = ang_c + g_off
            z_bot_g = bottom_z_fn(ang_g) + 0.35
            # Glowing 3D cryo energy vein recessed cleanly inside each dual shaft groove!
            v_pts = [(ang_g, z_bot_g + (14.55 - z_bot_g) * (s / 14.0)) for s in range(15)]
            add_surface_ribbon(bm_vein, v_pts, width_tan=0.058, height_rad=0.015,
                               r_override_fn=shaft_radius, base_embed=-0.07)
            # Crisp thin gold edge rail right beside the outer edge of each vein
            ang_rail = ang_g + (0.068 if g_off > 0 else -0.068)
            z_bot_r = bottom_z_fn(ang_rail) + 0.45
            r_pts = [(ang_rail, z_bot_r + (15.10 - z_bot_r) * (s / 14.0)) for s in range(15)]
            add_surface_ribbon(bm_trim, r_pts, width_tan=0.045, height_rad=0.048, r_override_fn=shaft_radius)

    # C. ASYMMETRICAL 3D BRANCHING GLOWING CRYO FRACTURE VEINS ON LOWER SHAFT (matching zoom_full_nail.png!)
    crack_paths = [
        # Front-face branching horizontal + diagonal cracks around Z = 6.2 .. 9.6
        [(-2.05, 8.85), (-1.75, 8.70), (-1.52, 8.78), (-1.28, 8.55), (-1.05, 8.62)],
        [(-1.52, 8.78), (-1.45, 7.95), (-1.58, 7.20), (-1.40, 6.35), (-1.52, 5.40)],
        [(-1.75, 8.70), (-1.88, 7.65), (-1.72, 6.80)],
        # Right-side diagonal fracture web
        [(-0.35, 9.20), (-0.12, 8.85), (0.15, 8.95), (0.42, 8.40), (0.65, 8.15)],
        [(0.15, 8.95), (0.22, 7.80), (0.08, 6.95), (0.28, 6.10)],
        # Back & left-side branching fractures
        [(1.25, 8.40), (1.58, 8.10), (1.92, 8.25), (2.25, 7.75)],
        [(1.58, 8.10), (1.68, 7.15), (1.52, 6.20), (1.70, 5.55)],
        [(2.65, 9.05), (2.95, 8.65), (3.25, 8.80)],
    ]
    for path in crack_paths:
        # Filter points cleanly above bottom break
        valid = [(a, max(z, bottom_z_fn(a) + 0.15)) for a, z in path]
        add_surface_ribbon(bm_vein, valid, width_tan=0.048, height_rad=0.022,
                           r_override_fn=shaft_radius, base_embed=-0.05)

    bmesh.ops.recalc_face_normals(bm_trim, faces=bm_trim.faces)
    bmesh.ops.recalc_face_normals(bm_gem, faces=bm_gem.faces)
    bmesh.ops.recalc_face_normals(bm_vein, faces=bm_vein.faces)

    mt = bpy.data.meshes.new("SM_Nail_FiligreeTrim_Mesh")
    bm_trim.to_mesh(mt)
    bm_trim.free()
    for p in mt.polygons:
        p.use_smooth = True
    link_obj(bpy.data.objects.new("SM_Nail_FiligreeTrim", mt))

    mg = bpy.data.meshes.new("SM_Nail_CrystalInlays_Mesh")
    bm_gem.to_mesh(mg)
    bm_gem.free()
    link_obj(bpy.data.objects.new("SM_Nail_CrystalInlays", mg))

    mv = bpy.data.meshes.new("SM_Nail_CryoVeins_Mesh")
    bm_vein.to_mesh(mv)
    bm_vein.free()
    link_obj(bpy.data.objects.new("SM_Nail_CryoVeins", mv))

# ==============================================================================
# 5. HIGH-DETAIL MULTI-CLUSTER BOTTOM CRYSTAL TIP & DRIFTING SHARDS
# ==============================================================================
def build_bottom_crystal_tip():
    bm = bmesh.new()
    m_main = Matrix.Translation((0.05, -0.04, 3.15)) @ Euler((0.04, -0.04, 0.3), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0, radius2=0.98, depth=4.4, matrix=m_main)

    prong_specs = [
        ((0.48, 0.24, 3.95), 0.46, 3.0, (0.12, 0.14, 0.5)),
        ((-0.54, 0.16, 4.15), 0.42, 2.7, (-0.10, -0.15, 1.8)),
        ((0.10, -0.56, 3.75), 0.40, 3.2, (0.16, -0.08, 2.4)),
        ((-0.38, -0.42, 4.35), 0.34, 2.2, (-0.14, 0.10, 0.9)),
        ((0.68, -0.22, 4.65), 0.26, 1.8, (0.18, 0.22, -0.4)),
        ((-0.66, -0.25, 4.85), 0.24, 1.6, (-0.22, -0.14, 2.7)),
        ((0.22, 0.66, 4.55), 0.28, 1.9, (-0.16, 0.18, 1.2)),
    ]
    for pos, rad, dep, rot in prong_specs:
        m = Matrix.Translation(pos) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.0, radius2=rad, depth=dep, matrix=m)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Nail_BottomCrystalTip_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    link_obj(bpy.data.objects.new("SM_Nail_BottomCrystalTip", mesh))

    # Richer faceted drifting crystal shards around the bottom
    sbm = bmesh.new()
    random.seed(505)
    shard_positions = [
        (-2.0, -0.5, 2.4, 0.17, 0.40), (-2.5, 0.4, 3.6, 0.13, 0.30),
        (-1.6, -1.1, 1.5, 0.11, 0.26), (-2.3, -0.2, 5.0, 0.15, 0.35),
        (2.2, -0.5, 4.1, 0.19, 0.44),  (2.7, 0.5, 5.7, 0.14, 0.32),
        (1.7, -1.0, 2.1, 0.12, 0.28),  (1.9, 1.1, 3.0, 0.10, 0.24),
        (0.5, -2.0, 1.3, 0.13, 0.30),  (-0.8, 1.8, 2.8, 0.15, 0.36),
        (-1.2, -1.6, 4.4, 0.09, 0.22), (1.3, -1.5, 6.2, 0.11, 0.26),
        (-2.8, -0.8, 1.9, 0.08, 0.20), (2.4, -1.2, 2.6, 0.10, 0.24),
    ]
    for sx_p, sy_p, sz_p, r_xy, r_z in shard_positions:
        ret = bmesh.ops.create_icosphere(sbm, subdivisions=1, radius=1.0)
        rot = Euler((random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3))).to_matrix().to_4x4()
        for v in ret["verts"]:
            p = Vector((v.co.x * r_xy, v.co.y * r_xy, v.co.z * r_z))
            v.co = (rot @ p) + Vector((sx_p, sy_p, sz_p))
    bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
    smesh = bpy.data.meshes.new("SM_Nail_BottomShards_Mesh")
    sbm.to_mesh(smesh)
    sbm.free()
    link_obj(bpy.data.objects.new("SM_Nail_BottomShards", smesh))

# BUILD ALL PARTS
_, bottom_z_fn = build_shaft()
build_collar_ring()
top_z_fn, cap_r_fn = build_capital()
build_detailed_filigree_and_veins(top_z_fn, cap_r_fn, bottom_z_fn)
build_bottom_crystal_tip()

# Camera placeholder
cam_data = bpy.data.cameras.new("Hero_Camera")
cam_data.lens = 45.0
cam_data.clip_end = 500.0
cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
cam_obj.location = (1.5, -35.5, 13.5)
cam_obj.rotation_euler = (Vector((0.2, 0.0, 14.2)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend")
depsgraph = bpy.context.evaluated_depsgraph_get()
total_tris = 0
for obj in col_nail.objects:
    if obj.type == 'MESH':
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        ev.to_mesh_clear()
print(f"Detailed Hero Geometry saved! Objects: {len(col_nail.objects)}, Total Tris: {total_tris}")
