import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Load our 40,778-tri high-detail Skyfrost Nail geometry
bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend")

col_nail = bpy.data.collections["Skyfrost_Nail_Detailed"]
col_env = bpy.data.collections.new("Dragonspine_WhiteModel_Scene")
bpy.context.scene.collection.children.link(col_env)
col_rig = bpy.data.collections["Studio_Rig"]

def link_obj(obj, col=col_env):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# ==============================================================================
# CLEAN, CRISP SCULPTURAL WHITE-MODEL CLAY MATERIALS (Zero clutter, pure form!)
# ==============================================================================
def make_clay_mat(name, base_rgba, rough=0.68):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = base_rgba
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = rough
    # Subtle Cycles Ambient Occlusion in clay shader so every carved ridge & crevice pops!
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.8
    ao.inputs["Color"].default_value = base_rgba
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.20
    ao_r.color_ramp.elements[0].color = (0.45, 0.47, 0.52, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90
    ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.65
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao_r.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

mat_clay_mtn     = make_clay_mat("M_Clay_Mountain", (0.76, 0.78, 0.81, 1.0), 0.76)
mat_clay_ruin    = make_clay_mat("M_Clay_Ruin",     (0.68, 0.71, 0.75, 1.0), 0.64)
mat_clay_nail    = make_clay_mat("M_Clay_Nail",     (0.84, 0.86, 0.89, 1.0), 0.62)
mat_clay_trim    = make_clay_mat("M_Clay_Trim",     (0.66, 0.69, 0.73, 1.0), 0.50)
mat_clay_crystal = make_clay_mat("M_Clay_Crystal",  (0.94, 0.96, 0.99, 1.0), 0.30)

# Assign clean clay materials to the Skyfrost Nail & position it high above the summit
NAIL_SCALE = 1.15
old_pivot = Vector((0.0, 0.0, 1.0))
new_base  = Vector((0.0, 0.0, 56.0))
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
# 1. UNIFIED HIGH-RES SCULPTED DRAGONSPINE PEAK (260x260 single seamless mesh!)
#    Knife-edge arêtes, secondary craggy sub-peaks, cliff ledges & summit crater
#    sculpted 100% continuously with ZERO separate pasted rock cones!
# ==============================================================================
def mountain_height(x, y):
    r = math.hypot(x, y)
    ang = math.atan2(y, x)

    # Steep pyramidal central peak rising toward Z ~ 46m (matching Dragonspine_Preview.png!)
    main_horn = max(0.0, 46.5 - (r ** 0.96) * 0.88)

    # Flanking craggy sub-peaks / mountain shoulders fused seamlessly into the massif
    sub_peaks = (
        29.5 * math.exp(-(((x + 34.0) ** 2) / 260.0 + ((y - 2.0) ** 2) / 300.0))   # Left main shoulder peak
        + 21.0 * math.exp(-(((x + 54.0) ** 2) / 210.0 + ((y - 10.0) ** 2) / 240.0)) # Far-left crag
        + 27.0 * math.exp(-(((x - 36.0) ** 2) / 280.0 + ((y - 4.0) ** 2) / 310.0))  # Right main shoulder peak
        + 19.0 * math.exp(-(((x - 55.0) ** 2) / 210.0 + ((y - 12.0) ** 2) / 240.0)) # Far-right crag
        + 22.0 * math.exp(-(((x - 17.0) ** 2) / 140.0 + ((y + 24.0) ** 2) / 160.0)) # Front-right jagged buttress
        + 19.5 * math.exp(-(((x + 15.0) ** 2) / 130.0 + ((y + 26.0) ** 2) / 150.0)) # Front-left jagged buttress
    )

    # 7 sharp knife-edge radial mountain arêtes (curving naturally as they descend)
    ridge_ang = ang + 0.25 * math.sin(r * 0.06)
    arete = (1.0 - abs(math.sin(ridge_ang * 3.5))) ** 2.8
    radial_ridges = arete * 10.5 * math.exp(-((r - 20.0) ** 2) / 850.0)

    # Multi-scale ridged-multifractal rock crags + sharp cliff gullies
    p1 = Vector((x * 0.045, y * 0.045, 1.4))
    p2 = Vector((x * 0.115, y * 0.115, 3.8))
    p3 = Vector((x * 0.280, y * 0.280, 6.5))
    rn1 = (1.0 - abs(mnoise.noise(p1))) ** 2.8
    rn2 = (1.0 - abs(mnoise.noise(p2))) ** 2.4
    rn3 = (1.0 - abs(mnoise.noise(p3))) ** 2.0
    crags = (rn1 * 11.0 + rn2 * 4.2 + rn3 * 1.35) * min(1.0, (r + 2.0) / 10.0)

    z = max(main_horn, sub_peaks * 1.08) + radial_ridges + crags * 0.85

    # Carve Wyrmrest Valley saddle on the left-front slope (-25, -20)
    gully_dist = ((x + 25.0) ** 2) / 85.0 + ((y + 20.0) ** 2) / 95.0
    if gully_dist < 2.5:
        z -= 3.2 * math.exp(-gully_dist)

    # Carve sunken circular "Peak of Vindagnyr" summit crater at the apex (r < 8.5)
    if r < 8.5:
        z -= 4.8 * math.exp(-(r ** 2) / 22.0)

    # Stepped horizontal geological rock strata ledges
    if z > 5.0:
        z += 0.42 * math.sin(z * 1.15 + mnoise.noise(Vector((x * 0.09, y * 0.09, 0.2))) * 2.2)

    return max(0.0, z)

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=260, y_segments=260, size=155.0)
for v in bm.verts:
    v.co.z = mountain_height(v.co.x, v.co.y)

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_peak = bpy.data.meshes.new("SM_Dragonspine_MainPeak_Mesh")
bm.to_mesh(mesh_peak)
bm.free()
for p in mesh_peak.polygons:
    p.use_smooth = True
peak_obj = bpy.data.objects.new("SM_Dragonspine_MainPeak", mesh_peak)
peak_obj.data.materials.append(mat_clay_mtn)
link_obj(peak_obj)

# ==============================================================================
# 2. EXPOSED DRAGONSPINE LANDMARKS:
#    - Wyrmrest Giant Curved Dragon Ribcage (proudly arching OUT of the left gully!)
#    - Summit Circular "Peak of Vindagnyr" Domain Arena, Ruin Archway & Stairways
# ==============================================================================
# A) Bold Overarching Curved Dragon Ribs (Durin's colossal ribcage in Wyrmrest Valley, matching Dragonspine_Preview.png!)
rbm = bmesh.new()
for k in range(4):
    cx0 = -25.0
    cy0 = -24.0 + k * 3.8
    zg = mountain_height(cx0, cy0)
    span = 14.0 - k * 1.1
    arch_h = 10.5 - k * 0.9
    for side in (-1, 1):
        prev_ring = None
        for s in range(16):
            t = s / 15.0
            # Bold gothic rib arch curving high out of the valley sides and arching inward over the gully!
            rx = cx0 + side * (span * 0.52 * (1.0 - 0.85 * (t ** 1.35)))
            ry = cy0 + t * 1.4
            rz = zg - 1.0 + math.sin(t * math.pi * 0.68) * arch_h
            rad = 0.65 * (1.0 - 0.62 * (t ** 1.3))
            ring = []
            for iv in range(8):
                phi = 2.0 * math.pi * iv / 8.0
                ring.append(rbm.verts.new((rx + rad * math.cos(phi), ry + rad * math.sin(phi) * 0.75, rz + rad * math.sin(phi))))
            if prev_ring is not None:
                for iv in range(8):
                    niv = (iv + 1) % 8
                    rbm.faces.new((prev_ring[iv], prev_ring[niv], ring[niv], ring[iv]))
            else:
                rbm.faces.new(list(reversed(ring)))
            if s == 15:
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

# B) Detailed Summit "Peak of Vindagnyr" Circular Domain Platform + Broken Archway on Peak Rim
dbm = bmesh.new()
z_summit = mountain_height(0.0, 0.0) + 0.6
# Outer stepped ring + sunken inner portal ring
bmesh.ops.create_cone(dbm, cap_ends=True, segments=32, radius1=6.4, radius2=6.0, depth=1.4,
                      matrix=Matrix.Translation((0, 0, z_summit)))
bmesh.ops.create_cone(dbm, cap_ends=True, segments=32, radius1=4.4, radius2=4.2, depth=1.7,
                      matrix=Matrix.Translation((0, 0, z_summit + 0.25)))
dm = bpy.data.meshes.new("SM_Summit_DomainPlatform_Mesh")
dbm.to_mesh(dm); dbm.free()
do = bpy.data.objects.new("SM_Summit_DomainPlatform", dm)
do.data.materials.append(mat_clay_ruin)
link_obj(do)

# Summit ruin columns & twin-pillar archway perched visibly on the snowy peak rim!
def add_ruin_col(name, x, y, h, w=0.95):
    z_g = mountain_height(x, y)
    pbm = bmesh.new()
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 0.35)) @ Matrix.Diagonal((w*1.5, w*1.5, 0.7, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 0.7 + h*0.5)) @ Matrix.Diagonal((w, w, h, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 0.7 + h + 0.25)) @ Matrix.Diagonal((w*1.4, w*1.4, 0.5, 1.0)))
    pm = bpy.data.meshes.new(name + "_Mesh")
    pbm.to_mesh(pm); pbm.free()
    po = bpy.data.objects.new(name, pm)
    po.location = (x, y, z_g - 0.3)
    po.data.materials.append(mat_clay_ruin)
    po.modifiers.new("Bevel", "BEVEL").width = 0.04
    link_obj(po)
    return z_g - 0.3 + 0.7 + h + 0.5

z_a1 = add_ruin_col("SM_SummitArch_L", -5.8, -6.5, 4.6, 0.9)
z_a2 = add_ruin_col("SM_SummitArch_R", -2.2, -7.2, 4.6, 0.9)
# Lintel across summit archway
lbm = bmesh.new()
bmesh.ops.create_cube(lbm, size=1.0, matrix=Matrix.Diagonal((4.4, 1.2, 0.75, 1.0)))
lm = bpy.data.meshes.new("SM_SummitArch_Lintel_Mesh")
lbm.to_mesh(lm); lbm.free()
lo = bpy.data.objects.new("SM_SummitArch_Lintel", lm)
lo.location = (-4.0, -6.85, (z_a1 + z_a2) * 0.5 + 0.2)
lo.rotation_euler = Euler((0, 0, -0.18), 'XYZ')
lo.data.materials.append(mat_clay_ruin)
lo.modifiers.new("Bevel", "BEVEL").width = 0.04
link_obj(lo)

add_ruin_col("SM_SummitCol_R1",  5.6, -6.2, 4.2, 0.85)
add_ruin_col("SM_SummitCol_R2", 12.5, -13.5, 4.8, 0.95)
add_ruin_col("SM_SummitCol_L2",-13.5, -12.0, 3.9, 0.90)

# ==============================================================================
# 3. INTRICATELY CARVED, DIAGONALLY FRACTURED SAL VINDAGNYR FLOATING COLUMNS!
#    (Replaces simple Lego boxes with true fluted, cornice-carved, jaggedly
#    broken ancient column segments matching Restored_Full.png!)
# ==============================================================================
def make_carved_fractured_column(name, loc, length, width, rot_deg, has_capital=True, seed_val=1):
    cbm = bmesh.new()
    random.seed(seed_val)
    hw = width * 0.5
    hl = length * 0.5

    # Solid classical square pilaster shaft with 2 crisp shallow recessed flutes on each of the 4 sides!
    # (Shallow 0.055*width inward recess -> solid heavy stone architecture, never comb-like!)
    side_u     = [-1.0, -0.68, -0.62, -0.14, -0.08, 0.08, 0.14, 0.62, 0.68, 1.0]
    side_inward= [ 0.0,  0.0,   0.055, 0.055, 0.0,  0.0,  0.055,0.055,0.0,  0.0]

    perim_2d = []
    # Bottom (-Y: inward is +Y), Right (+X: inward is -X), Top (+Y: inward is -Y), Left (-X: inward is +X)
    for idx in range(len(side_u) - 1):
        u, inw = side_u[idx], side_inward[idx] * width
        perim_2d.append((u * hw, -hw + inw))
    for idx in range(len(side_u) - 1):
        u, inw = side_u[idx], side_inward[idx] * width
        perim_2d.append((hw - inw, u * hw))
    for idx in range(len(side_u) - 1):
        u, inw = -side_u[idx], side_inward[idx] * width
        perim_2d.append((u * hw, hw - inw))
    for idx in range(len(side_u) - 1):
        u, inw = -side_u[idx], side_inward[idx] * width
        perim_2d.append((-hw + inw, u * hw))

    n_p = len(perim_2d)
    n_z_steps = 8
    rings = []
    slope_x = random.uniform(-0.28, 0.28)
    slope_y = random.uniform(-0.24, 0.24)
    slope_top_x = 0.0 if has_capital else random.uniform(-0.26, 0.26)

    for zs in range(n_z_steps + 1):
        t = zs / n_z_steps
        ring = []
        for px, py in perim_2d:
            zb = -hl + px * slope_x + py * slope_y + 0.10 * math.sin(px * 2.8 + py * 2.5 + seed_val)
            zt = hl if has_capital else (hl + px * slope_top_x + 0.10 * math.cos(px * 2.6 - py * 3.0))
            z = zb + (zt - zb) * t
            ring.append(cbm.verts.new((px, py, z)))
        rings.append(ring)

    for zs in range(n_z_steps):
        for i in range(n_p):
            ni = (i + 1) % n_p
            cbm.faces.new((rings[zs][i], rings[zs][ni], rings[zs+1][ni], rings[zs+1][i]))
    bm_bot = list(reversed(rings[0]))
    cbm.faces.new(bm_bot)
    cbm.faces.new(rings[-1])

    # Multi-tiered classical Sal Vindagnyr capital cornice + carved knotwork frieze!
    if has_capital:
        tiers = [
            (hl + width * 0.06, width * 1.12, width * 0.12),
            (hl + width * 0.19, width * 1.24, width * 0.14),
            (hl + width * 0.39, width * 1.32, width * 0.26),  # main frieze block
            (hl + width * 0.59, width * 1.46, width * 0.15),  # overhanging abacus cornice
        ]
        for tz, tw, th in tiers:
            bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, 0, tz)) @ Matrix.Diagonal((tw, tw, th, 1.0)))

        # Carved geometric diamond relief ribs on all 4 frieze faces!
        fz = hl + width * 0.39
        fw = width * 0.67
        for rot_k in range(4):
            rm = Matrix.Rotation(rot_k * math.pi * 0.5, 4, 'Z')
            for dx in (-width * 0.30, 0.0, width * 0.30):
                m_d = rm @ Matrix.Translation((dx, fw, fz)) @ Matrix.Rotation(math.pi * 0.25, 4, 'Y') @ Matrix.Diagonal((width * 0.15, width * 0.05, width * 0.15, 1.0))
                bmesh.ops.create_cube(cbm, size=1.0, matrix=m_d)

    bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
    cm = bpy.data.meshes.new(name + "_Mesh")
    cbm.to_mesh(cm); cbm.free()
    co = bpy.data.objects.new(name, cm)
    co.location = loc
    co.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    co.data.materials.append(mat_clay_ruin)
    bev = co.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.035
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    link_obj(co)

orbit_chunks = [
    ("SM_OrbitColumn_01_Cap",    ( 12.2,  -6.5, 59.5), 3.8, 1.75, ( 66,  24, -35), True,  1),
    ("SM_OrbitColumn_02_Shaft",  (  7.8,  -3.8, 65.5), 3.4, 1.50, ( 82, -14,  18), False, 2),
    ("SM_OrbitColumn_03_LeftCap",(-10.8,  -2.8, 63.2), 3.2, 1.55, ( 58, -28,  42), True,  3),
    ("SM_OrbitColumn_04_LeftLo", ( -9.2,  -2.0, 57.5), 2.5, 1.30, ( 74,  18,  25), False, 4),
    ("SM_OrbitColumn_05_High",   (  6.8,   4.8, 72.5), 2.9, 1.35, (-62,  24, -20), True,  5),
    ("SM_OrbitColumn_06_Back",   ( -5.8,   6.8, 69.0), 2.6, 1.25, ( 48,  35,  60), False, 6),
]
for spec in orbit_chunks:
    make_carved_fractured_column(*spec)

# Small irregular fractured stone chips along the spiral orbit
random.seed(404)
for i in range(12):
    sbm = bmesh.new()
    bmesh.ops.create_icosphere(sbm, subdivisions=1, radius=1.0)
    sx, sy, sz = random.uniform(0.45, 1.15), random.uniform(0.35, 0.85), random.uniform(0.25, 0.65)
    for v in sbm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    sm = bpy.data.meshes.new(f"SM_SkyDebris_{i+1:02d}_Mesh")
    sbm.to_mesh(sm); sbm.free()
    so = bpy.data.objects.new(f"SM_SkyDebris_{i+1:02d}", sm)
    ang = random.uniform(0, 2 * math.pi)
    dist = random.uniform(7.0, 21.0)
    so.location = (dist * math.cos(ang), dist * math.sin(ang), random.uniform(50.0, 77.0))
    so.rotation_euler = Euler((random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3)), 'XYZ')
    so.data.materials.append(mat_clay_ruin)
    link_obj(so)

# ==============================================================================
# 4. CRISP ARCHITECTURAL WHITE-MODEL STUDIO LIGHTING & DUAL CAMERAS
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
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

# Strong grazing side key light to reveal every chiseled ridge, dragon rib & carved column flute!
add_sun("Key_WhiteModel",  (56, -20, -54), 3.4, (1.0, 0.99, 0.97), 1.8)
add_sun("Fill_WhiteModel", (68,  12,  45), 1.0, (0.86, 0.92, 1.0), 6.0)
add_sun("Rim_WhiteModel",  (38,   0, 168), 1.5, (0.94, 0.97, 1.0), 3.0)

# Camera 1: Scheme 2 Full Dragonspine Peak + Floating Skyfrost Nail
cam = bpy.data.objects["Hero_Camera"]
cam.data.lens = 28.0
cam.data.clip_end = 1000.0
cam.location = (2.0, -124.0, 44.0)
cam.rotation_euler = (Vector((0.0, 0.0, 52.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

# Camera 2: High-Altitude Close-up showing the carved floating Sal Vindagnyr columns & Skyfrost Nail
cam2_data = bpy.data.cameras.new("Sky_Closeup_Camera")
cam2_data.lens = 32.0
cam2_data.clip_end = 1000.0
cam2_obj = bpy.data.objects.new("Sky_Closeup_Camera", cam2_data)
cam2_obj.location = (6.5, -42.0, 68.5)
cam2_obj.rotation_euler = (Vector((0.5, 0.0, 66.5)) - cam2_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam2_obj)

scene = bpy.context.scene
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 22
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
print(f"Refined Dragonspine White Model saved! Total Tris: {total_tris}")
