import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler

# Clean scene completely
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for mesh in list(bpy.data.meshes):
    bpy.data.meshes.remove(mesh)
for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)

col_nail = bpy.data.collections.new("Skyfrost_Nail_WhiteModel")
bpy.context.scene.collection.children.link(col_nail)
col_rig = bpy.data.collections.new("Studio_Rig")
bpy.context.scene.collection.children.link(col_rig)

def link_obj(obj, col=col_nail):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# --- Clean Clay / White Model Materials ---
def make_clay_mat(name, base_rgba, rough=0.68):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = base_rgba
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = rough
    return mat

mat_stone   = make_clay_mat("M_Clay_Stone",   (0.80, 0.81, 0.83, 1.0), 0.72)
mat_trim    = make_clay_mat("M_Clay_Trim",    (0.66, 0.68, 0.72, 1.0), 0.50)
mat_crystal = make_clay_mat("M_Clay_Crystal", (0.93, 0.95, 0.98, 1.0), 0.28)

# Smooth, graceful classical taper matching zoom_full_nail.png
def shaft_radius(z):
    t = max(0.0, min(1.0, (z - 3.6) / (21.85 - 3.6)))
    flare = 0.34 * (max(0.0, (t - 0.55) / 0.45) ** 1.8)
    return 1.02 + 0.56 * t + flare

def cyl_pt(ang, z, dr=0.0, r_override=None):
    r_base = r_override if r_override is not None else shaft_radius(z)
    r = r_base + dr
    return Vector((r * math.cos(ang), r * math.sin(ang), z))

def add_surface_ribbon(bm, pts_az, width_tan=0.075, height_rad=0.105, r_override_fn=None, closed=False):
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
        hw_top = hw * 0.62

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

        v0 = bm.verts.new(cyl_pt(a_l0, z_l0, -0.045, r_l0))
        v1 = bm.verts.new(cyl_pt(a_r0, z_r0, -0.045, r_r0))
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
# 1. SLEEK 4-SIDED SHAFT WITH DUAL VERTICAL VEIN GROOVES & ASYMMETRICAL CRACKS
# ==============================================================================
def build_shaft():
    bm = bmesh.new()
    segs = 80  # finer circumferential resolution for crisp vertical grooves
    n_z = 34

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

            # Fade shaft grooves smoothly into the upper filigree zone
            ch_w = 1.0 if z < 14.8 else max(0.0, 1.0 - (z - 14.8) / 1.4)
            dr = 0.0

            # 4 recessed corner channels at 45°, 135°, 225°, 315°
            corner_dist = abs(math.cos(2.0 * ang))
            if corner_dist < 0.11:
                dr -= 0.08 * ch_w * ((1.0 - corner_dist / 0.11) ** 1.4)

            # Dual flanking vertical energy-vein grooves on each of the 4 broad faces
            # (matches zoom_full_nail.png: two crisp blue vein channels flanking the central panel!)
            local_ang = ((ang + math.pi / 4.0) % (math.pi / 2.0)) - math.pi / 4.0  # [-pi/4, pi/4], 0 = face center
            for g_off in (-0.42, 0.42):
                dg = abs(local_ang - g_off)
                if dg < 0.055 and z < 15.2:
                    g_fade = 1.0 if z < 14.3 else max(0.0, 1.0 - (z - 14.3) / 0.9)
                    dr -= 0.055 * g_fade * (1.0 - dg / 0.055)

            # Fine center vertical groove above & below the small diamond (Z=11.4)
            dc = abs(local_ang)
            if dc < 0.032 and 5.2 < z < 14.6 and not (10.55 < z < 12.25):
                dr -= 0.032 * (1.0 - dc / 0.032)

            # Asymmetrical fine horizontal & diagonal fracture cracks on lower shaft
            ang_a = ((ang + 1.15 + math.pi) % (2.0 * math.pi)) - math.pi
            if abs(ang_a) < 0.55 and abs(z - (8.4 + 0.55 * ang_a)) < 0.18:
                dr -= 0.075 * (1.0 - abs(z - (8.4 + 0.55 * ang_a)) / 0.18)
            ang_b = ((ang - 0.55 + math.pi) % (2.0 * math.pi)) - math.pi
            if abs(ang_b) < 0.25 and 6.4 < z < 9.8:
                dr -= 0.065 * (1.0 - abs(ang_b) / 0.25) * math.sin((z - 6.4) / 3.4 * math.pi)
            ang_c = ((ang + 2.35 + math.pi) % (2.0 * math.pi)) - math.pi
            if abs(ang_c) < 0.42 and abs(z - (7.2 - 0.45 * ang_c)) < 0.16:
                dr -= 0.065 * (1.0 - abs(z - (7.2 - 0.45 * ang_c)) / 0.16)

            r = shaft_radius(z) + dr
            ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
        rings.append(ring)

    for zi in range(n_z):
        r0, r1 = rings[zi], rings[zi + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))
    bm.faces.new(rings[-1])

    # Thick broken stone bottom shell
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
    obj.data.materials.append(mat_stone)
    link_obj(obj)
    return obj

# ==============================================================================
# 2. CRISP 3-TIER CLASSICAL COLLAR RING (Z: 21.78 -> 22.94, zero hairline gap!)
# ==============================================================================
def build_collar_ring():
    bm = bmesh.new()
    segs = 80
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
        ring = [bm.verts.new((r * math.cos(2*math.pi*i/segs), r * math.sin(2*math.pi*i/segs), z)) for i in range(segs)]
        rings.append(ring)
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
    obj.data.materials.append(mat_trim)
    link_obj(obj)
    return obj

# ==============================================================================
# 3. UNIFIED SOLID BROKEN FLARED-BELL CAPITAL WITH SCALLOPED PETAL RIM
#    - Seated at z_base=22.78 inside collar top (ZERO hairline shadow gap!)
#    - Thickened, rounded stone overhanging lip on +X
#    - Authentic 2-step rounded scalloped wave silhouette matching Photo 2!
# ==============================================================================
def build_capital_and_smooth_wing():
    bm = bmesh.new()
    segs = 88
    z_base = 22.78  # seated cleanly inside collar top -> ZERO seam gap
    n_steps = 20

    def cap_r(z):
        u = max(0.0, (z - 22.88) / 4.25)
        return 1.98 + 1.82 * (u ** 1.70)

    # Scalloped/wavy broken rim matching Photo 2 (media_...69562ab9.jpg):
    # - Broad, thick rounded overhanging bell lip on +X (Z ~ 27.15)
    # - Gentle dip then distinct medium rounded scallop bump on front-right (ang ~ -0.78)
    # - Gentle dip then subtle arch crest on front-left (ang ~ -1.85), lowest on far-left (-X)
    def top_z_at(ang):
        ang_n = ((ang + math.pi) % (2.0 * math.pi)) - math.pi
        main_lip = 2.62 * math.exp(-((ang_n - 0.08) ** 2) / 0.44)
        # Distinct medium rounded scalloped lobe just to the left of the big flare (seen in Photo 2!)
        mid_scallop = 1.05 * math.exp(-((ang_n + 0.78) ** 2) / 0.11)
        # Back-side balancing scallop
        back_scallop = 0.85 * math.exp(-((ang_n - 0.92) ** 2) / 0.14)
        # Soft crest over front-left crystal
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
            # Round & thicken the overhanging stone rim slightly at the very top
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

    # Solid, gently rounded stone top cap with thicker stone lip (not paper-thin!)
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
            z_c = zt * (ring_t ** 1.35) + z_plane * (1.0 - (ring_t ** 1.35)) + z_off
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
    obj.data.materials.append(mat_stone)
    sub = obj.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    link_obj(obj)

    return top_z_at, cap_r

# ==============================================================================
# 4. 4-SIDED INTERLACED FILIGREE + SPANDREL DIAMOND LATTICE + NESTED DIAMONDS
# ==============================================================================
def make_smooth_teardrop_inlay(bm_gem, ang_c, z_c, h_top, h_bot, w_half, r_fn, n_pts=24,
                               clip_top_fn=None, dome_rad=0.11):
    ring_pts = []
    for i in range(n_pts):
        theta = 2.0 * math.pi * i / n_pts
        ct, st = math.cos(theta), math.sin(theta)
        if ct >= 0:
            dz = h_top * ct
            dy = w_half * st
        else:
            u = -ct
            dz = -h_bot * (u ** 0.92)
            dy = w_half * st * ((1.0 - u) ** 0.42)
        z = z_c + dz
        r = r_fn(z)
        a = ang_c + dy / max(r, 0.5)
        if clip_top_fn is not None:
            z = min(z, clip_top_fn(a) - 0.08)
        ring_pts.append((a, z))

    v_ring = [bm_gem.verts.new(cyl_pt(a, z, 0.01, r_fn(z))) for a, z in ring_pts]
    z_apex = z_c + (h_top - h_bot) * 0.15
    if clip_top_fn is not None:
        z_apex = min(z_apex, clip_top_fn(ang_c) - 0.16)
    v_apex = bm_gem.verts.new(cyl_pt(ang_c, z_apex, dome_rad, r_fn(z_apex)))
    v_back = bm_gem.verts.new(cyl_pt(ang_c, z_apex, -0.06, r_fn(z_apex)))
    for i in range(n_pts):
        ni = (i + 1) % n_pts
        bm_gem.faces.new((v_ring[i], v_ring[ni], v_apex))
        bm_gem.faces.new((v_ring[ni], v_ring[i], v_back))

def make_diamond_inlay(bm_gem, ang_c, z_c, h_half, w_half, r_fn, dome_rad=0.095):
    pts = [(0.0, h_half), (w_half, 0.0), (0.0, -h_half), (-w_half, 0.0)]
    v_ring = []
    for dy, dz in pts:
        z = z_c + dz
        r = r_fn(z)
        a = ang_c + dy / max(r, 0.5)
        v_ring.append(bm_gem.verts.new(cyl_pt(a, z, 0.01, r)))
    v_apex = bm_gem.verts.new(cyl_pt(ang_c, z_c, dome_rad, r_fn(z_c)))
    v_back = bm_gem.verts.new(cyl_pt(ang_c, z_c, -0.06, r_fn(z_c)))
    for i in range(4):
        ni = (i + 1) % 4
        bm_gem.faces.new((v_ring[i], v_ring[ni], v_apex))
        bm_gem.faces.new((v_ring[ni], v_ring[i], v_back))

def build_4sided_filigree(top_z_fn, cap_r_fn):
    bm_trim = bmesh.new()
    bm_gem = bmesh.new()

    # --- A. UPPER CAPITAL (above collar) ---
    for k in range(4):
        ang_c = k * (math.pi / 2.0) - math.pi / 2.0
        make_smooth_teardrop_inlay(bm_gem, ang_c, z_c=24.35, h_top=1.05, h_bot=1.00, w_half=0.72,
                                   r_fn=cap_r_fn, n_pts=24, clip_top_fn=top_z_fn, dome_rad=0.11)
        # Double braided U-arch cradling each capital teardrop
        for dy_scale, dz_off, w_t, h_r in ((1.02, -1.12, 0.13, 0.10), (1.24, -1.34, 0.10, 0.075)):
            arch_pts = []
            for s in range(21):
                u = -1.0 + 2.0 * (s / 20.0)
                dy = u * dy_scale
                dz = dz_off + 2.05 * (u ** 2)
                z = 24.35 + dz
                r = cap_r_fn(z)
                a = ang_c + dy / r
                z = max(22.94, min(z, top_z_fn(a) - 0.08))
                arch_pts.append((a, z))
            add_surface_ribbon(bm_trim, arch_pts, width_tan=w_t, height_rad=h_r, r_override_fn=cap_r_fn)

        # Woven diamond/scale lattice in the spandrels between the 4 capital arches (seen in zoom_full_nail.png!)
        ang_sp = ang_c + math.pi / 4.0
        for row_z, half_h, half_w in ((23.38, 0.38, 0.30), (24.08, 0.42, 0.34)):
            for side in (-1, 1):
                p_top = (ang_sp, min(row_z + half_h, top_z_fn(ang_sp) - 0.10))
                p_mid = (ang_sp + side * half_w / cap_r_fn(row_z), min(row_z, top_z_fn(ang_sp) - 0.10))
                p_bot = (ang_sp, max(22.96, row_z - half_h))
                if p_top[1] > p_bot[1] + 0.15:
                    add_surface_ribbon(bm_trim, [p_top, p_mid, p_bot], width_tan=0.065, height_rad=0.055,
                                       r_override_fn=cap_r_fn)

    # --- B. MAIN UPPER FILIGREE BELOW COLLAR ---
    for k in range(4):
        ang_c = k * (math.pi / 2.0) - math.pi / 2.0
        ang_diag = ang_c + math.pi / 4.0

        # Large teardrop (Z=18.6..21.3), medium diamond (Z=16.6..18.3), small teardrop (Z=14.9..16.2)
        make_smooth_teardrop_inlay(bm_gem, ang_c, z_c=20.12, h_top=1.10, h_bot=1.52, w_half=0.72,
                                   r_fn=shaft_radius, n_pts=24, dome_rad=0.13)
        make_diamond_inlay(bm_gem, ang_c, z_c=17.45, h_half=0.80, w_half=0.38, r_fn=shaft_radius, dome_rad=0.10)
        make_smooth_teardrop_inlay(bm_gem, ang_c, z_c=15.60, h_top=0.52, h_bot=0.64, w_half=0.25,
                                   r_fn=shaft_radius, n_pts=16, dome_rad=0.08)

        # Continuous interlaced X-crossing ribbons framing the 3 vertical inlays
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

        # Outer grand arch terminating CLEANLY into the 45° corner diamond top vertices (no messy tails!)
        for side in (-1, 1):
            arch_pts = []
            ang_end = ang_c + side * (math.pi / 4.0)
            for s in range(13):
                t = s / 12.0
                ang = ang_c + (ang_end - ang_c) * t
                z = 21.68 - 2.53 * (t ** 1.65)  # ends cleanly at Z = 19.15 (corner diamond top!)
                arch_pts.append((ang, z))
            add_surface_ribbon(bm_trim, arch_pts, width_tan=0.13, height_rad=0.095, r_override_fn=shaft_radius)

        # Woven diamond/scale lattice in the triangular spandrels right below the collar (seen in zoom_full_nail.png!)
        for row_z, half_h, half_w in ((21.15, 0.45, 0.34), (20.30, 0.46, 0.32)):
            for side in (-1, 1):
                p_top = (ang_diag, min(21.74, row_z + half_h))
                p_mid = (ang_diag + side * half_w / shaft_radius(row_z), row_z)
                p_bot = (ang_diag, row_z - half_h)
                add_surface_ribbon(bm_trim, [p_top, p_mid, p_bot], width_tan=0.06, height_rad=0.05,
                                   r_override_fn=shaft_radius)

        # Tall slender 45° corner diamond + nested inner diamond relief (seen in zoom_full_nail.png!)
        make_diamond_inlay(bm_gem, ang_diag, z_c=17.55, h_half=1.42, w_half=0.39, r_fn=shaft_radius, dome_rad=0.09)
        for side in (-1, 1):
            d_pts = [
                (ang_diag, 19.15),
                (ang_diag + side * 0.46 / shaft_radius(17.55), 17.55),
                (ang_diag, 15.95),
            ]
            add_surface_ribbon(bm_trim, d_pts, width_tan=0.105, height_rad=0.09, r_override_fn=shaft_radius)
            # Nested inner smaller diamond frame inside the tall corner diamond
            nd_pts = [
                (ang_diag, 18.18),
                (ang_diag + side * 0.19 / shaft_radius(17.55), 17.55),
                (ang_diag, 16.92),
            ]
            add_surface_ribbon(bm_trim, nd_pts, width_tan=0.055, height_rad=0.105, r_override_fn=shaft_radius)

        # Lower shaft small diamond accent (Z = 11.40)
        make_diamond_inlay(bm_gem, ang_c, z_c=11.40, h_half=0.62, w_half=0.28, r_fn=shaft_radius, dome_rad=0.075)
        for side in (-1, 1):
            sd_pts = [
                (ang_c, 12.12),
                (ang_c + side * 0.34 / shaft_radius(11.40), 11.40),
                (ang_c, 10.68),
            ]
            add_surface_ribbon(bm_trim, sd_pts, width_tan=0.085, height_rad=0.075, r_override_fn=shaft_radius)

    bmesh.ops.recalc_face_normals(bm_trim, faces=bm_trim.faces)
    bmesh.ops.recalc_face_normals(bm_gem, faces=bm_gem.faces)

    mt = bpy.data.meshes.new("SM_Nail_FiligreeTrim_Mesh")
    bm_trim.to_mesh(mt)
    bm_trim.free()
    for p in mt.polygons:
        p.use_smooth = True
    ot = bpy.data.objects.new("SM_Nail_FiligreeTrim", mt)
    ot.data.materials.append(mat_trim)
    link_obj(ot)

    mg = bpy.data.meshes.new("SM_Nail_CrystalInlays_Mesh")
    bm_gem.to_mesh(mg)
    bm_gem.free()
    og = bpy.data.objects.new("SM_Nail_CrystalInlays", mg)
    og.data.materials.append(mat_crystal)
    link_obj(og)

# ==============================================================================
# 5. CHUNKY FACETED BOTTOM CRYSTAL TIP & DRIFTING SHARDS
# ==============================================================================
def build_bottom_crystal_tip():
    bm = bmesh.new()
    m_main = Matrix.Translation((0.05, -0.04, 3.15)) @ Euler((0.04, -0.04, 0.3), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.0, radius2=0.96, depth=4.3, matrix=m_main)

    prong_specs = [
        ((0.46, 0.24, 3.95), 0.46, 2.9, (0.12, 0.14, 0.5)),
        ((-0.52, 0.16, 4.15), 0.42, 2.6, (-0.10, -0.15, 1.8)),
        ((0.10, -0.54, 3.75), 0.40, 3.1, (0.16, -0.08, 2.4)),
        ((-0.36, -0.40, 4.35), 0.34, 2.1, (-0.14, 0.10, 0.9)),
    ]
    for pos, rad, dep, rot in prong_specs:
        m = Matrix.Translation(pos) @ Euler(rot, 'XYZ').to_matrix().to_4x4()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.0, radius2=rad, depth=dep, matrix=m)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("SM_Nail_BottomCrystalTip_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("SM_Nail_BottomCrystalTip", mesh)
    obj.data.materials.append(mat_crystal)
    link_obj(obj)

    sbm = bmesh.new()
    random.seed(505)
    shard_positions = [
        (-2.0, -0.5, 2.4, 0.16, 0.38), (-2.5, 0.4, 3.6, 0.13, 0.30),
        (-1.6, -1.1, 1.5, 0.11, 0.26), (-2.3, -0.2, 5.0, 0.15, 0.34),
        (2.2, -0.5, 4.1, 0.18, 0.42),  (2.7, 0.5, 5.7, 0.14, 0.32),
        (1.7, -1.0, 2.1, 0.12, 0.28),  (1.9, 1.1, 3.0, 0.10, 0.24),
        (0.5, -2.0, 1.3, 0.13, 0.30),  (-0.8, 1.8, 2.8, 0.14, 0.36),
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
    sobj = bpy.data.objects.new("SM_Nail_BottomShards", smesh)
    sobj.data.materials.append(mat_crystal)
    link_obj(sobj)

# ==============================================================================
# BUILD ALL PARTS
# ==============================================================================
build_shaft()
build_collar_ring()
top_z_fn, cap_r_fn = build_capital_and_smooth_wing()
build_4sided_filigree(top_z_fn, cap_r_fn)
build_bottom_crystal_tip()

# ==============================================================================
# STUDIO LIGHTING & HERO CAMERA
# ==============================================================================
world = bpy.context.scene.world or bpy.data.worlds.new("WhiteModel_World")
bpy.context.scene.world = world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
bg.inputs["Strength"].default_value = 0.85
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

def add_sun(name, rot_deg, energy, color):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(4.0)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

add_sun("Key_Studio",  (50, 12, -32), 2.9, (1.0, 0.99, 0.97))
add_sun("Fill_Studio", (68, -10, 128), 1.1, (0.86, 0.92, 1.0))
add_sun("Rim_Studio",  (32, 0, 175), 1.5, (0.92, 0.96, 1.0))

cam_data = bpy.data.cameras.new("Hero_Camera")
cam_data.lens = 45.0
cam_data.clip_end = 500.0
cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
cam_obj.location = (0.0, -37.0, 13.8)
cam_obj.rotation_euler = (Vector((0.0, 0.0, 14.0)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 20
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 1200
scene.view_settings.view_transform = 'AgX'

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.region_3d.view_perspective = 'CAMERA'
                    space.shading.type = 'SOLID'
                    space.shading.color_type = 'MATERIAL'
                    space.shading.light = 'STUDIO'
                    space.shading.show_cavity = True

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_whitemodel.blend")

depsgraph = bpy.context.evaluated_depsgraph_get()
total_tris = 0
for obj in col_nail.objects:
    if obj.type == 'MESH':
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        ev.to_mesh_clear()
print(f"V7 Detailed White Model saved! Objects: {len(col_nail.objects)}, Total Tris: {total_tris}")
