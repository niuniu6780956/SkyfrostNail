import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Load our 40,778-tri high-detail Skyfrost Nail
bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend")

col_nail = bpy.data.collections["Skyfrost_Nail_Detailed"]
col_env = bpy.data.collections.new("Dragonspine_HD_WhiteModel")
bpy.context.scene.collection.children.link(col_env)
col_rig = bpy.data.collections["Studio_Rig"]

def link_obj(obj, col=col_env):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# ==============================================================================
# CLEAN SCULPTURAL WHITE-MODEL CLAY MATERIALS WITH AO CREVICE READABILITY
# ==============================================================================
def make_clay_mat(name, base_rgba, rough=0.70, ao_dist=2.2):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = base_rgba
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist
    ao.inputs["Color"].default_value = base_rgba
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.22
    ao_r.color_ramp.elements[0].color = (0.42, 0.45, 0.50, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90
    ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.68
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao_r.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

mat_clay_mtn     = make_clay_mat("M_Clay_Mountain", (0.76, 0.78, 0.81, 1.0), 0.76, 3.2)
mat_clay_ruin    = make_clay_mat("M_Clay_Ruin",     (0.65, 0.68, 0.72, 1.0), 0.62, 1.4)
mat_clay_tree    = make_clay_mat("M_Clay_PineTree", (0.58, 0.61, 0.66, 1.0), 0.82, 0.9)
mat_clay_nail    = make_clay_mat("M_Clay_Nail",     (0.86, 0.88, 0.91, 1.0), 0.58, 1.2)
mat_clay_trim    = make_clay_mat("M_Clay_Trim",     (0.64, 0.67, 0.72, 1.0), 0.48, 1.0)
mat_clay_crystal = make_clay_mat("M_Clay_Crystal",  (0.95, 0.97, 1.00, 1.0), 0.28, 0.8)

# Position floating Skyfrost Nail cleanly above & slightly left of the sharp summit horn
NAIL_SCALE = 1.02
old_pivot = Vector((0.0, 0.0, 1.0))
new_base  = Vector((-0.5, 0.0, 58.5))
for obj in col_nail.objects:
    if obj.type != 'MESH':
        continue
    obj.scale = (NAIL_SCALE, NAIL_SCALE, NAIL_SCALE)
    obj.location = new_base + (obj.location - old_pivot) * NAIL_SCALE
    obj.data.materials.clear()
    if "Trim" in obj.name:
        obj.data.materials.append(mat_clay_trim)
    elif "Crystal" in obj.name or "Shard" in obj.name or "Vein" in obj.name:
        obj.data.materials.append(mat_clay_crystal)
    else:
        obj.data.materials.append(mat_clay_nail)

# ==============================================================================
# 1. ULTRA-DETAILED STANDALONE DRAGONSPINE MASSIF (180x260 POLAR + EROSION GULLIES)
#    Zero outer ripple terrain; clean vertical pedestal base at Z = -1.5!
# ==============================================================================
def dragonspine_height(x, y):
    rx = x / (63.0 if x < 0 else 51.0)
    ry = y / 49.0
    r_ell = math.hypot(rx, ry)
    if r_ell >= 1.0:
        return 0.0
    footprint_mask = 1.0 if r_ell < 0.72 else max(0.0, 1.0 - ((r_ell - 0.72) / 0.28) ** 1.8)

    # 1) Main sharp asymmetric Dragonspine summit peak (+3.5, +1.5, steep right cliff!)
    dx_m = (x - 3.5) / (1.0 if x < 3.5 else 0.60)
    dy_m = (y - 1.5) / 0.84
    r_main = math.hypot(dx_m, dy_m)
    main_peak = max(0.0, 52.5 * (1.0 - (r_main / 52.0) ** 0.82))

    def sharp_peak(px, py, h, rx_s, ry_s, skew_x=1.0):
        dx = (x - px) / (rx_s * (1.0 if x < px else skew_x))
        dy = (y - py) / ry_s
        d_ang = math.hypot(dx, dy) * 0.70 + (abs(dx) + abs(dy)) * 0.30
        return max(0.0, h * (1.0 - (d_ang ** 0.84)))

    # 2) Verified Dragonspine sub-peaks & jagged flanking ridges
    left_spur1 = sharp_peak(-13.5, -2.0, 37.5, 21.0, 22.0, 0.74)
    left_spur2 = sharp_peak(-28.0, -3.0, 29.0, 20.0, 22.0, 0.74)
    left_spur3 = sharp_peak(-44.5,  2.0, 17.5, 18.0, 19.0, 0.78)
    right_crag = sharp_peak( 34.0,  3.0, 27.0, 16.5, 19.0, 0.70)
    front_b1   = sharp_peak( -6.5, -21.5, 24.5, 19.0, 18.0, 0.84)
    front_b2   = sharp_peak( 15.0, -18.5, 22.0, 17.5, 17.0, 0.78)
    back_b     = sharp_peak( -2.0,  22.0, 27.5, 24.0, 20.0, 0.85)

    peaks = [main_peak, left_spur1, left_spur2, left_spur3, right_crag, front_b1, front_b2, back_b]
    base_z = max(peaks) + 0.12 * sorted(peaks)[-2]

    # 3) Realistic Glacial Erosion Couloirs (branching V-shaped drainage gullies & sharp knife-edge arêtes!)
    ang = math.atan2(y - 1.5, x - 3.5)
    # Warp angle with noise so erosion channels snake organically down the cliffs!
    ang_warp = ang + 0.24 * mnoise.noise(Vector((x * 0.035, y * 0.035, 2.1)))
    chute1 = (1.0 - abs(math.sin(ang_warp * 3.5))) ** 2.6
    chute2 = (1.0 - abs(math.sin(ang_warp * 7.5 + 0.7))) ** 2.2
    # Carve deep V-gullies between raised rocky arêtes
    erosion = (chute1 * 6.4 + chute2 * 2.8 - 1.6) * min(1.0, r_main / 9.0) * (1.0 - min(1.0, r_main / 58.0))

    # 4) Multi-scale chiseled alpine granite crags (macro + medium + crisp fine fracture detail)
    n1 = (1.0 - abs(mnoise.noise(Vector((x * 0.045, y * 0.045, 1.2))))) ** 2.5
    n2 = (1.0 - abs(mnoise.noise(Vector((x * 0.105, y * 0.105, 4.1))))) ** 2.2
    n3 = (1.0 - abs(mnoise.noise(Vector((x * 0.230, y * 0.230, 7.3))))) ** 1.9
    hw = min(1.0, (base_z / 10.0) ** 0.60)
    rock_detail = (n1 * 6.6 + n2 * 3.1 + n3 * 1.15) * hw

    # 5) Stepped cliffside geological rock strata (horizontal/slanted granite shelves)
    strata_phase = (base_z + rock_detail) * 0.82 + 0.15 * x
    strata = 0.58 * (math.sin(strata_phase) + 0.35 * math.sin(strata_phase * 2.0)) * min(1.0, base_z / 10.0)

    # 6) Carve distinct Wyrmrest Valley gully on front-left (-23, -18) for Durin's Dragon Ribs
    wyrm_d = ((x + 23.0) ** 2) / 72.0 + ((y + 18.0) ** 2) / 85.0
    wyrm_carve = -3.4 * math.exp(-wyrm_d) if wyrm_d < 2.5 else 0.0

    # 7) Carve a flat terraced cliff shelf on front-center (-2, -23) for Entombed City - Ancient Palace!
    palace_d = ((x + 2.0) ** 2) / 48.0 + ((y + 23.5) ** 2) / 36.0
    palace_blend = math.exp(-(palace_d ** 1.6)) if palace_d < 2.2 else 0.0

    raw_z = max(0.0, (base_z + erosion + rock_detail + strata + wyrm_carve)) * footprint_mask
    if palace_blend > 0.01:
        raw_z = raw_z * (1.0 - 0.55 * palace_blend) + 21.5 * (0.55 * palace_blend)

    return max(0.0, raw_z)

bm = bmesh.new()
n_rings = 165
n_segs  = 240

center_v = bm.verts.new((0.0, 0.0, dragonspine_height(0.0, 0.0)))
rings = []
for ri in range(1, n_rings + 1):
    t = ri / n_rings
    r_frac = t ** 1.06
    ring = []
    for si in range(n_segs):
        ang = 2.0 * math.pi * si / n_segs
        ca, sa = math.cos(ang), math.sin(ang)
        coast_jit = 1.0 + 0.08 * math.sin(ang * 3.0 + 0.6) + 0.05 * math.cos(ang * 5.0 - 0.4)
        rx_max = (63.0 if ca < 0 else 51.0) * coast_jit
        ry_max = 49.0 * coast_jit
        x = ca * rx_max * r_frac
        y = sa * ry_max * r_frac
        z = 0.0 if ri == n_rings else dragonspine_height(x, y)
        ring.append(bm.verts.new((x, y, z)))
    rings.append(ring)

for si in range(n_segs):
    nsi = (si + 1) % n_segs
    bm.faces.new((center_v, rings[0][si], rings[0][nsi]))
for ri in range(n_rings - 1):
    r0, r1 = rings[ri], rings[ri + 1]
    for si in range(n_segs):
        nsi = (si + 1) % n_segs
        bm.faces.new((r0[si], r1[si], r1[nsi], r0[nsi]))

# Clean solid vertical pedestal skirt + flat bottom at Z = -1.5 (zero black rim!)
skirt_ring = [bm.verts.new((v.co.x, v.co.y, -1.5)) for v in rings[-1]]
for si in range(n_segs):
    nsi = (si + 1) % n_segs
    bm.faces.new((rings[-1][si], skirt_ring[si], skirt_ring[nsi], rings[-1][nsi]))
bot_center = bm.verts.new((0.0, 0.0, -1.5))
for si in range(n_segs):
    nsi = (si + 1) % n_segs
    bm.faces.new((bot_center, skirt_ring[nsi], skirt_ring[si]))

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_mtn = bpy.data.meshes.new("SM_Dragonspine_Massif_Mesh")
bm.to_mesh(mesh_mtn); bm.free()
for p in mesh_mtn.polygons:
    p.use_smooth = True

mtn_obj = bpy.data.objects.new("SM_Dragonspine_Massif", mesh_mtn)
mtn_obj.data.materials.append(mat_clay_mtn)

# Vertex group protecting the bottom skirt from displacement
vg = mtn_obj.vertex_groups.new(name="Mountain_Body")
for v in mesh_mtn.vertices:
    w = min(1.0, max(0.0, (v.co.z - 1.0) / 6.0))
    if w > 0.0:
        vg.add([v.index], w, 'REPLACE')

# Dual-stage geological displacement:
# 1) Macro Voronoi F2-F1 angular rock cleavage planes
tex_vor = bpy.data.textures.new("T_RockCleavage_Voronoi", type='VORONOI')
tex_vor.noise_scale = 7.2
tex_vor.distance_metric = 'DISTANCE'
tex_vor.weight_1 = -1.0
tex_vor.weight_2 = 1.0
disp1 = mtn_obj.modifiers.new("RockCleavage_Voronoi", "DISPLACE")
disp1.texture = tex_vor
disp1.texture_coords = 'OBJECT'
disp1.direction = 'NORMAL'
disp1.strength = 1.85
disp1.mid_level = 0.35
disp1.vertex_group = "Mountain_Body"

# 2) Fine crisp alpine rock crag texture (Musgrave/Clouds)
tex_crag = bpy.data.textures.new("T_AlpineCrag_Detail", type='CLOUDS')
tex_crag.noise_scale = 2.6
tex_crag.noise_depth = 4
tex_crag.noise_type = 'HARD_NOISE'
disp2 = mtn_obj.modifiers.new("RockCrag_Fine", "DISPLACE")
disp2.texture = tex_crag
disp2.texture_coords = 'OBJECT'
disp2.direction = 'NORMAL'
disp2.strength = 0.65
disp2.mid_level = 0.5
disp2.vertex_group = "Mountain_Body"

es = mtn_obj.modifiers.new("CrispRockEdges", "EDGE_SPLIT")
es.split_angle = math.radians(36.0)
link_obj(mtn_obj)

# ==============================================================================
# 2. REAL DRAGONSPINE LANDMARK MICRO-ARCHITECTURE ON THE MASSIF:
#    A) Entombed City - Ancient Palace (front-center cliffside archway + stepped terrace)
#    B) Wyrmrest Valley Giant Dragon Ribcage (front-left gully)
#    C) Peak of Vindagnyr Summit Ruin Rim (below floating Skyfrost Nail)
#    D) ~95 Tiny Sculpted Alpine Pine Trees dotting lower snow ledges for epic scale!
# ==============================================================================
# A) Entombed City - Ancient Palace cliffside ruin complex (front-center mid-slope!)
pbm = bmesh.new()
px0, py0 = -2.0, -23.5
pz0 = dragonspine_height(px0, py0) + 0.5
# Semi-circular / stepped retaining fortress terrace firmly grounded into the mountain wall
bmesh.ops.create_cone(pbm, cap_ends=True, segments=16, radius1=5.9, radius2=5.0, depth=7.5,
                      matrix=Matrix.Translation((px0, py0, pz0 - 3.35)))
# Stepped grand stone staircase with solid grounded masonry base descending into the slope
for st in range(8):
    step_y = py0 - 4.35 - st * 0.50
    step_z = pz0 - 0.15 - st * 0.42
    # Each step extends solidly down into the mountain slope so there is never an overhang
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((px0, step_y, step_z - 1.5))
                                 @ Matrix.Diagonal((2.8, 0.62, 3.4, 1.0)))
# Twin ancient stone gate pillars + broken arch lintel on the terrace (clearly visible in Wangshu_Inn.png!)
for side in (-1, 1):
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((px0 + side * 2.1, py0 - 1.5, pz0 + 2.4))
                                 @ Matrix.Diagonal((1.05, 1.05, 4.4, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((px0 + side * 2.1, py0 - 1.5, pz0 + 4.75))
                                 @ Matrix.Diagonal((1.45, 1.45, 0.45, 1.0)))
bmesh.ops.create_cube(pbm, size=1.0,
                      matrix=Matrix.Translation((px0, py0 - 1.5, pz0 + 5.2))
                             @ Matrix.Diagonal((5.8, 1.35, 0.75, 1.0)))
# Flanking curved low ruin walls
for side in (-1, 1):
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((px0 + side * 4.2, py0 - 0.2, pz0 + 1.1))
                                 @ Matrix.Rotation(side * 0.35, 4, 'Z')
                                 @ Matrix.Diagonal((2.4, 0.7, 1.8, 1.0)))
bmesh.ops.recalc_face_normals(pbm, faces=pbm.faces)
pm_pal = bpy.data.meshes.new("SM_EntombedCity_Palace_Mesh")
pbm.to_mesh(pm_pal); pbm.free()
po_pal = bpy.data.objects.new("SM_EntombedCity_Palace", pm_pal)
po_pal.data.materials.append(mat_clay_ruin)
po_pal.modifiers.new("Bevel", "BEVEL").width = 0.04
link_obj(po_pal)

# B) Wyrmrest Valley Giant Curved Dragon Ribcage (front-left gully)
rbm = bmesh.new()
for k in range(5):
    cx0 = -23.0 - k * 1.1
    cy0 = -21.5 + k * 2.8
    zg = dragonspine_height(cx0, cy0)
    span = 11.5 - k * 0.8
    arch_h = 8.4 - k * 0.65
    for side in (-1, 1):
        prev_ring = None
        for s in range(14):
            t = s / 13.0
            rx = cx0 + side * (span * 0.50 * (1.0 - 0.84 * (t ** 1.35)))
            ry = cy0 + t * 1.2
            rz = zg - 0.6 + math.sin(t * math.pi * 0.68) * arch_h
            rad = 0.54 * (1.0 - 0.64 * (t ** 1.3))
            ring = [rbm.verts.new((rx + rad * math.cos(2*math.pi*iv/7), ry + rad * math.sin(2*math.pi*iv/7)*0.7, rz + rad * math.sin(2*math.pi*iv/7))) for iv in range(7)]
            if prev_ring is not None:
                for iv in range(7):
                    niv = (iv + 1) % 7
                    rbm.faces.new((prev_ring[iv], prev_ring[niv], ring[niv], ring[iv]))
            else:
                rbm.faces.new(list(reversed(ring)))
            if s == 13:
                rbm.faces.new(ring)
            prev_ring = ring
bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
rm_bone = bpy.data.meshes.new("SM_Wyrmrest_DragonRibs_Mesh")
rbm.to_mesh(rm_bone); rbm.free()
for p in rm_bone.polygons:
    p.use_smooth = True
bone_obj = bpy.data.objects.new("SM_Wyrmrest_DragonRibs", rm_bone)
bone_obj.data.materials.append(mat_clay_nail)
link_obj(bone_obj)

# C) Summit Rim tiny ancient ruin pillars right below the floating Skyfrost Nail
sbm = bmesh.new()
for rx, ry, rh in ((-3.5, -4.5, 3.2), (1.2, -5.2, 2.8), (-6.8, -2.5, 3.6)):
    zg = dragonspine_height(rx, ry)
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((rx, ry, zg + rh*0.45)) @ Matrix.Diagonal((0.75, 0.75, rh, 1.0)))
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((rx, ry, zg + rh*0.95)) @ Matrix.Diagonal((1.1, 1.1, 0.35, 1.0)))
bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
sm_sum = bpy.data.meshes.new("SM_Summit_RuinPillars_Mesh")
sbm.to_mesh(sm_sum); sbm.free()
so_sum = bpy.data.objects.new("SM_Summit_RuinPillars", sm_sum)
so_sum.data.materials.append(mat_clay_ruin)
link_obj(so_sum)

# D) ~95 Tiny Sculpted Alpine Pine Trees scattered on lower slopes & ledges (Z = 2.5..24m)
#    Gives INSTANT realistic monumental mountain scale (like Wangshu_Inn.png & Mingyun_Village.png!)
tbm = bmesh.new()
random.seed(2026)
placed = 0
attempts = 0
while placed < 95 and attempts < 900:
    attempts += 1
    ang = random.uniform(0, 2.0 * math.pi)
    rad = random.uniform(16.0, 52.0)
    tx = math.cos(ang) * rad * (1.05 if math.cos(ang) < 0 else 0.90)
    ty = math.sin(ang) * rad * 0.85
    tz = dragonspine_height(tx, ty)
    if not (2.2 < tz < 23.5):
        continue
    # Check local slope so trees only grow on flatter snowy ledges, not vertical cliffs!
    dz_dx = abs(dragonspine_height(tx + 1.0, ty) - tz)
    dz_dy = abs(dragonspine_height(tx, ty + 1.0) - tz)
    if math.hypot(dz_dx, dz_dy) > 1.15:
        continue
    # Keep clear of the Entombed City terrace and front staircase
    if math.hypot(tx - px0, ty - (py0 - 2.5)) < 9.5:
        continue
    sc = random.uniform(0.75, 1.55)
    # 3-tier stylized alpine fir/pine tree
    for tier, (z_off, r_b, h_t) in enumerate([(0.65, 0.65, 1.1), (1.30, 0.50, 0.95), (1.85, 0.34, 0.85)]):
        bmesh.ops.create_cone(tbm, cap_ends=True, segments=6, radius1=r_b * sc, radius2=0.0, depth=h_t * sc,
                              matrix=Matrix.Translation((tx, ty, tz - 0.15 + z_off * sc)))
    placed += 1

bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
tm_pines = bpy.data.meshes.new("SM_AlpinePines_Mesh")
tbm.to_mesh(tm_pines); tbm.free()
to_pines = bpy.data.objects.new("SM_AlpinePines", tm_pines)
to_pines.data.materials.append(mat_clay_tree)
link_obj(to_pines)

# ==============================================================================
# 3. FLOATING CARVED SAL VINDAGNYR COLUMN FRAGMENTS ORBITING THE NAIL
# ==============================================================================
def make_carved_fractured_column(name, loc, length, width, rot_deg, has_capital=True, seed_val=1):
    cbm = bmesh.new()
    random.seed(seed_val)
    hw, hl = width * 0.5, length * 0.5
    side_u      = [-1.0, -0.68, -0.62, -0.14, -0.08, 0.08, 0.14, 0.62, 0.68, 1.0]
    side_inward = [ 0.0,  0.0,   0.055, 0.055, 0.0,  0.0,  0.055,0.055,0.0,  0.0]
    perim_2d = []
    for idx in range(len(side_u) - 1):
        perim_2d.append((side_u[idx] * hw, -hw + side_inward[idx] * width))
    for idx in range(len(side_u) - 1):
        perim_2d.append((hw - side_inward[idx] * width, side_u[idx] * hw))
    for idx in range(len(side_u) - 1):
        perim_2d.append((-side_u[idx] * hw, hw - side_inward[idx] * width))
    for idx in range(len(side_u) - 1):
        perim_2d.append((-hw + side_inward[idx] * width, -side_u[idx] * hw))

    n_p = len(perim_2d)
    rings_c = []
    slope_x = random.uniform(-0.28, 0.28)
    slope_y = random.uniform(-0.24, 0.24)
    slope_top_x = 0.0 if has_capital else random.uniform(-0.26, 0.26)
    for zs in range(9):
        t = zs / 8.0
        ring = []
        for px, py in perim_2d:
            zb = -hl + px * slope_x + py * slope_y + 0.10 * math.sin(px * 2.8 + py * 2.5 + seed_val)
            zt = hl if has_capital else (hl + px * slope_top_x + 0.10 * math.cos(px * 2.6 - py * 3.0))
            ring.append(cbm.verts.new((px, py, zb + (zt - zb) * t)))
        rings_c.append(ring)
    for zs in range(8):
        for i in range(n_p):
            ni = (i + 1) % n_p
            cbm.faces.new((rings_c[zs][i], rings_c[zs][ni], rings_c[zs+1][ni], rings_c[zs+1][i]))
    cbm.faces.new(list(reversed(rings_c[0])))
    cbm.faces.new(rings_c[-1])

    if has_capital:
        for tz, tw, th in [
            (hl + width * 0.06, width * 1.12, width * 0.12),
            (hl + width * 0.19, width * 1.24, width * 0.14),
            (hl + width * 0.39, width * 1.32, width * 0.26),
            (hl + width * 0.59, width * 1.46, width * 0.15),
        ]:
            bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, 0, tz)) @ Matrix.Diagonal((tw, tw, th, 1.0)))
        fz, fw = hl + width * 0.39, width * 0.67
        for rot_k in range(4):
            rm = Matrix.Rotation(rot_k * math.pi * 0.5, 4, 'Z')
            for dx in (-width * 0.30, 0.0, width * 0.30):
                bmesh.ops.create_cube(cbm, size=1.0, matrix=rm @ Matrix.Translation((dx, fw, fz)) @ Matrix.Rotation(math.pi * 0.25, 4, 'Y') @ Matrix.Diagonal((width * 0.15, width * 0.05, width * 0.15, 1.0)))

    bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
    cm = bpy.data.meshes.new(name + "_Mesh")
    cbm.to_mesh(cm); cbm.free()
    co = bpy.data.objects.new(name, cm)
    co.location = loc
    co.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    co.data.materials.append(mat_clay_ruin)
    bev = co.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.035; bev.segments = 2; bev.limit_method = 'ANGLE'
    link_obj(co)

for spec in [
    ("SM_OrbitColumn_01_Cap",    ( 10.8,  -5.5, 62.0), 3.4, 1.55, ( 66,  24, -35), True,  1),
    ("SM_OrbitColumn_02_Shaft",  (  7.0,  -3.5, 67.8), 3.0, 1.35, ( 82, -14,  18), False, 2),
    ("SM_OrbitColumn_03_LeftCap",( -9.8,  -2.5, 65.5), 2.9, 1.40, ( 58, -28,  42), True,  3),
    ("SM_OrbitColumn_04_LeftLo", ( -8.5,  -1.8, 60.0), 2.3, 1.20, ( 74,  18,  25), False, 4),
    ("SM_OrbitColumn_05_High",   (  6.0,   4.2, 74.0), 2.6, 1.25, (-62,  24, -20), True,  5),
]:
    make_carved_fractured_column(*spec)

# ==============================================================================
# 4. STUDIO WHITE-MODEL LIGHTING & DUAL CAMERAS
# ==============================================================================
world = bpy.context.scene.world or bpy.data.worlds.new("WhiteModel_World")
bpy.context.scene.world = world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
bg.inputs["Strength"].default_value = 0.90
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

for obj in list(col_rig.objects):
    if obj.type in ('LIGHT', 'CAMERA') and obj.name != "Hero_Camera":
        bpy.data.objects.remove(obj, do_unlink=True)

def add_sun(name, rot_deg, energy, color, angle_deg=2.0):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy; ld.color = color; ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

add_sun("Key_WhiteModel",  (56, -20, -54), 3.4, (1.0, 0.99, 0.97), 1.6)
add_sun("Fill_WhiteModel", (68,  12,  45), 1.0, (0.86, 0.92, 1.0), 6.0)
add_sun("Rim_WhiteModel",  (38,   0, 168), 1.5, (0.94, 0.97, 1.0), 3.0)

cam = bpy.data.objects["Hero_Camera"]
cam.data.lens = 32.0
cam.data.clip_end = 1000.0
cam.location = (-3.0, -148.0, 40.0)
cam.rotation_euler = (Vector((-2.0, 0.0, 44.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

cam2_data = bpy.data.cameras.new("SlopeDetail_Camera")
cam2_data.lens = 36.0
cam2_data.clip_end = 1000.0
cam2_obj = bpy.data.objects.new("SlopeDetail_Camera", cam2_data)
cam2_obj.location = (-16.0, -82.0, 32.0)
cam2_obj.rotation_euler = (Vector((-8.0, -14.0, 24.0)) - cam2_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam2_obj)

scene = bpy.context.scene
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 18
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = 0.0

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

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene.blend")
depsgraph = bpy.context.evaluated_depsgraph_get()
total_tris = 0
for obj in bpy.data.objects:
    if obj.type == 'MESH':
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        ev.to_mesh_clear()
print(f"V4 Ultra-Detailed Dragonspine White Model saved! Pines: {placed}, Total Tris: {total_tris}")
