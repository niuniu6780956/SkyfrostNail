import bpy
import bmesh
import math
import os
import random
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# DRAGONSPINE STAGE 1.5 — LOCAL CANYON & CLIFF TERRAIN PROTOTYPE
# Reference: Genshin Impact "Snow-Covered Path" Canyon & Cliff Overlook
#
# Combines:
#   - Appended 8 Hero Rock Formations (Bare + Volumetric Snow) from dragonspine_hero_rock_library.blend
#   - Appended Secondary Rocks from dragonspine_rock_asset_library.blend
#   - Sculpted glacial canyon floor, walkable S-curve snow path, natural cliff-base snowbanks
#   - Embedded stone steps, Sal Vindagnyr twin-pillar ruin archway & Ruin Braziers
#   - Exact 1.75m tall stylized humanoid scale reference (REF_Human_175cm)
#
# Output: D:\Projects\SkyfrostNail\dragonspine_terrain_prototype.blend
# ==============================================================================

OUT_DIR     = r"D:\Projects\SkyfrostNail"
HERO_BLEND  = os.path.join(OUT_DIR, "dragonspine_hero_rock_library.blend")
SEC_BLEND   = os.path.join(OUT_DIR, "dragonspine_rock_asset_library.blend")
OUT_BLEND   = os.path.join(OUT_DIR, "dragonspine_terrain_prototype.blend")

SEED = 202616
random.seed(SEED)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

COLS = {}
for cname in [
    "01_Canyon_Terrain",
    "02_Hero_Cliffs",
    "03_Secondary_Rocks",
    "04_Road_And_Ruins",
    "05_Scale_Reference",
    "06_Cameras_Lighting",
]:
    c = bpy.data.collections.new(cname)
    scene.collection.children.link(c)
    COLS[cname] = c

def link_to(obj, cname):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COLS[cname].objects.link(obj)

# ==============================================================================
# 1. NEUTRAL AO STUDIO WHITE-MODEL MATERIALS
# ==============================================================================
def make_ao_clay(name, base_rgb, ao_rgb, rough=0.78, ao_dist=2.4):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion")
    mix  = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    ao.samples = 12
    ao.inputs["Distance"].default_value = ao_dist
    mix.inputs["A"].default_value = (*ao_rgb, 1.0)
    mix.inputs["B"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (*base_rgb, 1.0)
    return mat

MAT_TERRAIN_SNOW = make_ao_clay("M_Proto_SnowGround", (0.89, 0.91, 0.94), (0.64, 0.69, 0.76), rough=0.84, ao_dist=2.8)
MAT_HERO_ROCK    = make_ao_clay("M_Proto_HeroRock",   (0.54, 0.56, 0.60), (0.24, 0.26, 0.30), rough=0.74, ao_dist=2.6)
MAT_HERO_SNOW    = make_ao_clay("M_Proto_HeroSnow",   (0.92, 0.94, 0.97), (0.70, 0.75, 0.82), rough=0.82, ao_dist=1.8)
MAT_RUIN         = make_ao_clay("M_Proto_RuinStone",  (0.62, 0.64, 0.68), (0.30, 0.32, 0.36), rough=0.78, ao_dist=2.0)
MAT_PINE         = make_ao_clay("M_Proto_Pine",       (0.48, 0.52, 0.54), (0.24, 0.27, 0.30), rough=0.88, ao_dist=1.6)
MAT_HUMAN        = make_ao_clay("M_Proto_Human175",   (0.84, 0.56, 0.42), (0.52, 0.32, 0.22), rough=0.65, ao_dist=0.8)

# ==============================================================================
# 2. APPEND HERO & SECONDARY ROCK MESHES FROM LIBRARIES (DO NOT MODIFY ORIGINALS)
# ==============================================================================
HERO_MESHS = {}
with bpy.data.libraries.load(HERO_BLEND, link=False) as (data_from, data_to):
    data_to.objects = [n for n in data_from.objects if n.startswith("DS_Hero_")]

hero_tmp_objs = list(data_to.objects)
for o in hero_tmp_objs:
    if o is not None and o.type == 'MESH':
        HERO_MESHS[o.name] = o.data.copy()
        bpy.data.objects.remove(o, do_unlink=True)

SEC_MESHS = {}
with bpy.data.libraries.load(SEC_BLEND, link=False) as (data_from, data_to):
    data_to.objects = [n for n in data_from.objects if n.startswith("DS_Rock_")]

for o in list(data_to.objects):
    if o is not None and o.type == 'MESH':
        SEC_MESHS[o.name] = o.data.copy()
        bpy.data.objects.remove(o, do_unlink=True)

# Assign unified prototype materials to imported meshes
for k, me in list(HERO_MESHS.items()) + list(SEC_MESHS.items()):
    me.materials.clear()
    me.materials.append(MAT_HERO_SNOW if k.endswith("_Snow") else MAT_HERO_ROCK)

def place_rock_pair(mesh_dict, base_id, loc, scale=(1,1,1), rot_deg=(0,0,0), col_name="02_Hero_Cliffs", with_snow=True):
    me_b = mesh_dict[base_id + "_Bare"]
    ob_b = bpy.data.objects.new(f"{base_id}_Inst_{len(COLS[col_name].objects)+1:02d}", me_b)
    ob_b.location = loc
    ob_b.scale = scale
    ob_b.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_to(ob_b, col_name)
    if with_snow and (base_id + "_Snow") in mesh_dict:
        me_s = mesh_dict[base_id + "_Snow"]
        ob_s = bpy.data.objects.new(ob_b.name + "_Snow", me_s)
        ob_s.parent = ob_b
        link_to(ob_s, col_name)
    return ob_b

# ==============================================================================
# 3. SCULPTED CANYON FLOOR, WALKABLE S-CURVE SNOW PATH & NATURAL SNOWBANKS
#    Local Diorama: 64m (X: -32..+32) x 62m (Y: -28..+34), ascending gently toward +Y
# ==============================================================================
def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)

def road_center_x(y):
    """Natural S-curve walkable mountain canyon trail winding from south (-26) to north (+32)."""
    return -2.8 * math.sin(y * 0.085 + 0.35) + 1.4 * math.cos(y * 0.045)

def road_base_z(y):
    """Gentle natural mountain ascent along the canyon floor (Z = 1.2m -> 10.5m)."""
    t = (y + 28.0) / 62.0
    return 1.2 + 9.2 * (t ** 1.18) + 0.45 * math.sin(y * 0.14)

def canyon_height(x, y):
    rcx = road_center_x(y)
    rz  = road_base_z(y)
    dx  = abs(x - rcx)

    # Walkable canyon trail bed (width ~4.4m, flat & smooth)
    # Transitions organically into banked snowdrifts rising up toward left & right cliff walls!
    bank_rise = 0.0
    if dx > 2.2:
        t_b = smoothstep(2.2, 16.5, dx)
        # Asymmetric canyon walls: steeper on left (-X), slightly wider alcove on right (+X)
        wall_h = 11.5 if x < rcx else 10.2
        bank_rise = wall_h * (t_b ** 1.45)

    # Gentle low-frequency wind-swept snowdrift undulation (NO high-freq noise!)
    drift = 0.38 * math.sin(x * 0.18 + y * 0.12) * math.cos(y * 0.11) * smoothstep(2.0, 7.0, dx)

    # Slight terraced shelf on left canyon bank & right cave mouth apron
    cav_d = math.hypot(x - 13.5, y - 4.0)
    if cav_d < 6.5:
        t_c = 1.0 - smoothstep(2.5, 6.5, cav_d)
        bank_rise *= (1.0 - 0.55 * t_c)

    return rz + bank_rise + drift

NX, NY = 130, 130
X0, X1 = -30.0, 30.0
Y0, Y1 = -26.0, 34.0
BASE_Z = -2.2

bm_g = bmesh.new()
verts = [[None] * NX for _ in range(NY)]
for iy in range(NY):
    y = Y0 + (iy / float(NY - 1)) * (Y1 - Y0)
    for ix in range(NX):
        x = X0 + (ix / float(NX - 1)) * (X1 - X0)
        verts[iy][ix] = bm_g.verts.new((x, y, canyon_height(x, y)))

for iy in range(NY - 1):
    for ix in range(NX - 1):
        bm_g.faces.new((verts[iy][ix], verts[iy][ix+1], verts[iy+1][ix+1], verts[iy+1][ix]))

# Clean cutaway diorama skirt down to BASE_Z + bottom cap
bm_g.edges.ensure_lookup_table()
b_edges = [e for e in bm_g.edges if len(e.link_faces) == 1]
sk_map = {}
for e in b_edges:
    for v in e.verts:
        if v not in sk_map:
            sk_map[v] = bm_g.verts.new((v.co.x, v.co.y, BASE_Z))
for e in b_edges:
    v1, v2 = e.verts
    f_adj = e.link_faces[0]
    vf = list(f_adj.verts)
    if (vf.index(v1) + 1) % len(vf) == vf.index(v2):
        bm_g.faces.new((v2, v1, sk_map[v1], sk_map[v2]))
    else:
        bm_g.faces.new((v1, v2, sk_map[v2], sk_map[v1]))

v_bc = bm_g.verts.new((0.0, 4.0, BASE_Z))
for e in b_edges:
    v1, v2 = e.verts
    f_adj = e.link_faces[0]
    vf = list(f_adj.verts)
    if (vf.index(v1) + 1) % len(vf) == vf.index(v2):
        bm_g.faces.new((v_bc, sk_map[v1], sk_map[v2]))
    else:
        bm_g.faces.new((v_bc, sk_map[v2], sk_map[v1]))

bmesh.ops.recalc_face_normals(bm_g, faces=bm_g.faces)
me_g = bpy.data.meshes.new("SM_Canyon_Terrain_Mesh")
bm_g.to_mesh(me_g); bm_g.free()
for p in me_g.polygons:
    p.use_smooth = True
me_g.materials.append(MAT_TERRAIN_SNOW)
ob_g = bpy.data.objects.new("SM_Canyon_Terrain", me_g)
link_to(ob_g, "01_Canyon_Terrain")

# ==============================================================================
# 4. ASSEMBLE HERO CLIFF WALLS + SECONDARY TRANSITION ROCKS
#    Cohesive geological canyon composition (NOT disconnected scattered blocks!)
# ==============================================================================
# Left Canyon Wall (-X): towering continuous multi-tier cliff + stepped strata + canyon flank wall
place_rock_pair(HERO_MESHS, "DS_Hero_07_CanyonSidewall",   (-15.5, -10.0, canyon_height(-15.5,-10.0)-2.5), (1.35, 1.25, 1.35), (0, 0, -82))
place_rock_pair(HERO_MESHS, "DS_Hero_01_MultiTierCliff",   (-17.0,   4.5, canyon_height(-17.0,  4.5)-2.8), (1.40, 1.30, 1.45), (0, 0, -68))
place_rock_pair(HERO_MESHS, "DS_Hero_04_SteppedStrataWall",(-16.0,  18.5, canyon_height(-16.0, 18.5)-2.4), (1.45, 1.35, 1.40), (0, 0, -52))

# Right Canyon Wall (+X): tilted fault wall + concave overhang + hollowed cavern portal + towering wedge peak!
place_rock_pair(HERO_MESHS, "DS_Hero_02_TiltedFaultWall",  ( 15.5, -11.5, canyon_height( 15.5,-11.5)-2.5), (1.35, 1.25, 1.35), (0, 0,  95))
place_rock_pair(HERO_MESHS, "DS_Hero_08_CavernPortalRock", ( 16.5,   4.0, canyon_height( 16.5,  4.0)-1.8), (1.25, 1.20, 1.25), (0, 0,  86))
place_rock_pair(HERO_MESHS, "DS_Hero_05_ConcaveOverhang",  ( 16.0,  17.5, canyon_height( 16.0, 17.5)-2.5), (1.35, 1.25, 1.35), (0, 0, 112))

# Dramatic Background Alpine Horizon Framing (Upper Canyon Pass + Giant Matterhorn Wedge Peak!)
place_rock_pair(HERO_MESHS, "DS_Hero_06_GiantWedgePeak",   ( -7.5,  29.5, canyon_height( -7.5, 29.5)-3.0), (1.75, 1.65, 1.85), (0, 0,  18))
place_rock_pair(HERO_MESHS, "DS_Hero_03_BladeRidge",       ( 12.5,  29.0, canyon_height( 12.5, 29.0)-2.8), (1.60, 1.50, 1.65), (0, 0, -24))

# Secondary Rocks (from Stage 1 library) naturally anchoring cliff bases & transitioning into snowbanks!
sec_placements = [
    ("DS_Rock_04_StrataWall_Horizontal", (-10.2, -14.0), (1.05, 1.0, 0.95), (0, 0, -75)),
    ("DS_Rock_12_FracturedSlab_Flat",    ( -8.5,  -4.5), (1.10, 1.0, 0.85), (4, -6, -45)),
    ("DS_Rock_08_Wedge_BroadProw",       (-10.8,   9.5), (1.05, 1.0, 1.05), (0, 0, -60)),
    ("DS_Rock_16_MassiveBlock_Boulder",  ( -9.5,  19.0), (0.95, 0.95, 0.90),(0, 0,  22)),
    ("DS_Rock_06_StrataWall_Terrace",    (  9.8, -15.5), (1.05, 1.0, 0.95), (0, 0,  88)),
    ("DS_Rock_13_FracturedSlab_Tilted",  (  9.2,  -4.2), (1.00, 0.95, 0.90),(0, 0, 105)),
    ("DS_Rock_09_Wedge_TwinTooth",       ( 10.5,  12.5), (0.95, 0.95, 1.05),(0, 0,  70)),
    ("DS_Rock_07_Wedge_TallBlade",       (  8.8,  23.0), (1.05, 1.0, 1.10), (0, 0, 130)),
    ("DS_Rock_12_FracturedSlab_Flat",    ( -6.8, -19.5), (0.90, 0.85, 0.75),(0, 0,  15)),
    ("DS_Rock_16_MassiveBlock_Boulder",  (  7.6, -20.5), (0.85, 0.85, 0.80),(0, 0, -30)),
]
for sid, (sx, sy), sc, rot in sec_placements:
    sz = canyon_height(sx, sy) - 1.1
    place_rock_pair(SEC_MESHS, sid, (sx, sy, sz), sc, rot, col_name="03_Secondary_Rocks", with_snow=True)

# ==============================================================================
# 5. WALKABLE STONE STEPS, SAL VINDAGNYR TWIN-PILLAR ARCHWAY, BRAZIERS & PINES
# ==============================================================================
rbm = bmesh.new()
# Weathered stone steps embedded cleanly into the walkable snow trail (Y = -8 .. -2, like Snow-Covered_Path.png!)
for st in range(9):
    sy = -8.5 + st * 0.68
    sx = road_center_x(sy)
    sz = canyon_height(sx, sy)
    dx_t = road_center_x(sy + 0.5) - road_center_x(sy - 0.5)
    ryaw = math.atan2(1.0, dx_t) - math.pi * 0.5
    bmesh.ops.create_cube(rbm, size=1.0,
                          matrix=Matrix.Translation((sx, sy, sz - 0.14))
                                 @ Matrix.Rotation(ryaw, 4, 'Z')
                                 @ Matrix.Diagonal((3.2, 0.58, 0.36, 1.0)))

# Iconic Sal Vindagnyr Twin-Pillar Ruin Archway spanning the walkable trail at Y = +2.5 (Snow-Covered_Path.png!)
ay = 2.5
ax = road_center_x(ay)
az = canyon_height(ax, ay)
dx_a = road_center_x(ay + 0.5) - road_center_x(ay - 0.5)
ayaw = math.atan2(1.0, dx_a) - math.pi * 0.5
m_a = Matrix.Translation((ax, ay, az)) @ Matrix.Rotation(ayaw, 4, 'Z')
for side in (-1, 1):
    # Stepped plinth + tall fluted ruin pier + capital
    bmesh.ops.create_cube(rbm, size=1.0, matrix=m_a @ Matrix.Translation((side*2.35, 0, 0.1)) @ Matrix.Diagonal((1.45, 1.45, 2.2, 1.0)))
    bmesh.ops.create_cube(rbm, size=1.0, matrix=m_a @ Matrix.Translation((side*2.35, 0, 2.8)) @ Matrix.Diagonal((1.08, 1.12, 4.6, 1.0)))
    bmesh.ops.create_cube(rbm, size=1.0, matrix=m_a @ Matrix.Translation((side*2.35, 0, 5.25)) @ Matrix.Diagonal((1.48, 1.48, 0.42, 1.0)))
# Heavy stone architrave lintel spanning overhead
bmesh.ops.create_cube(rbm, size=1.0, matrix=m_a @ Matrix.Translation((0, 0, 5.75)) @ Matrix.Diagonal((6.5, 1.38, 0.72, 1.0)))
bmesh.ops.create_cube(rbm, size=1.0, matrix=m_a @ Matrix.Translation((0, 0, 6.28)) @ Matrix.Diagonal((7.0, 1.58, 0.38, 1.0)))

# 3 Roadside Ruin Braziers (遗迹之烛) along the trail
for by in (-13.0, -2.5, 11.5):
    bx = road_center_x(by) + (2.35 if by < 0 else -2.35)
    bz = canyon_height(bx, by)
    bmesh.ops.create_cone(rbm, cap_ends=True, segments=6, radius1=0.28, radius2=0.18, depth=1.35, matrix=Matrix.Translation((bx, by, bz + 0.55)))
    bmesh.ops.create_cone(rbm, cap_ends=True, segments=6, radius1=0.20, radius2=0.34, depth=0.30, matrix=Matrix.Translation((bx, by, bz + 1.32)))

bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
me_ruin = bpy.data.meshes.new("SM_Canyon_RoadRuins_Mesh")
rbm.to_mesh(me_ruin); rbm.free()
me_ruin.materials.append(MAT_RUIN)
ob_ruin = bpy.data.objects.new("SM_Canyon_RoadRuins", me_ruin)
ob_ruin.modifiers.new("Bevel", "BEVEL").width = 0.035
link_to(ob_ruin, "04_Road_And_Ruins")

# Stylized Alpine Snow Pines along canyon benches for realistic scale cues
pbm = bmesh.new()
pine_locs = [
    (-7.2, -16.5, 1.25), (-8.8, -11.5, 1.45), (-6.8, 7.5, 1.30), (-8.5, 15.5, 1.50),
    ( 7.0, -17.5, 1.35), ( 7.8,  -8.5, 1.20), ( 6.8, 9.5, 1.40), ( 7.2, 19.5, 1.55),
]
for px, py, psc in pine_locs:
    pz = canyon_height(px, py) - 0.15
    # Trunk + 4-tier stylized alpine fir foliage
    bmesh.ops.create_cone(pbm, cap_ends=True, segments=6, radius1=0.18*psc, radius2=0.12*psc, depth=1.8*psc, matrix=Matrix.Translation((px, py, pz + 0.9*psc)))
    for z_o, rb, ht in [(1.6, 1.15, 1.8), (2.7, 0.92, 1.6), (3.7, 0.68, 1.4), (4.5, 0.42, 1.2)]:
        bmesh.ops.create_cone(pbm, cap_ends=True, segments=7, radius1=rb*psc, radius2=0.02, depth=ht*psc, matrix=Matrix.Translation((px, py, pz + z_o*psc)))
bmesh.ops.recalc_face_normals(pbm, faces=pbm.faces)
me_pine = bpy.data.meshes.new("SM_Canyon_Pines_Mesh")
pbm.to_mesh(me_pine); pbm.free()
me_pine.materials.append(MAT_PINE)
ob_pine = bpy.data.objects.new("SM_Canyon_Pines", me_pine)
link_to(ob_pine, "04_Road_And_Ruins")

# ==============================================================================
# 6. EXACT 1.75m TALL HUMANOID SCALE REFERENCE FIGURE (REF_Human_175cm)
#    Standing cleanly on the walkable canyon path at Y = -11.0 (Z_foot = ground)
# ==============================================================================
hy = -11.0
hx = road_center_x(hy) - 0.35
hz = canyon_height(hx, hy)
hbm = bmesh.new()
# Feet & Legs (0.00m -> 0.88m)
for sx in (-0.11, 0.11):
    bmesh.ops.create_cone(hbm, cap_ends=True, segments=10, radius1=0.065, radius2=0.085, depth=0.88, matrix=Matrix.Translation((sx, 0, 0.44)))
# Pelvis & Torso (0.85m -> 1.44m)
bmesh.ops.create_cone(hbm, cap_ends=True, segments=12, radius1=0.17, radius2=0.22, depth=0.59, matrix=Matrix.Translation((0, 0, 1.145)) @ Matrix.Diagonal((1.0, 0.62, 1.0, 1.0)))
# Arms (0.78m -> 1.40m)
for sx in (-0.25, 0.25):
    bmesh.ops.create_cone(hbm, cap_ends=True, segments=8, radius1=0.048, radius2=0.062, depth=0.62, matrix=Matrix.Translation((sx, 0, 1.09)) @ Matrix.Rotation(math.radians(sx*20), 4, 'Y'))
# Neck (1.44m -> 1.52m) & Head (1.52m -> 1.75m, top of head at EXACT 1.750m!)
bmesh.ops.create_cone(hbm, cap_ends=True, segments=10, radius1=0.055, radius2=0.052, depth=0.09, matrix=Matrix.Translation((0, 0, 1.48)))
bmesh.ops.create_icosphere(hbm, subdivisions=2, radius=0.115, matrix=Matrix.Translation((0, 0, 1.635)) @ Matrix.Diagonal((0.88, 0.95, 1.0, 1.0)))
bmesh.ops.recalc_face_normals(hbm, faces=hbm.faces)
me_hum = bpy.data.meshes.new("REF_Human_175cm_Mesh")
hbm.to_mesh(me_hum); hbm.free()
for p in me_hum.polygons:
    p.use_smooth = True
me_hum.materials.append(MAT_HUMAN)
ob_hum = bpy.data.objects.new("REF_Human_175cm", me_hum)
ob_hum.location = (hx, hy, hz)
link_to(ob_hum, "05_Scale_Reference")

# ==============================================================================
# 7. STUDIO LIGHTING & 3 PROTOTYPE VERIFICATION CAMERAS (1920x1080)
# ==============================================================================
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'

world = bpy.data.worlds.new("W_Proto_Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
bg.inputs["Strength"].default_value = 0.78

def add_sun(name, rot_deg, energy, angle_deg, color):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy; ld.angle = math.radians(angle_deg); ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_to(lo, "06_Cameras_Lighting")

add_sun("Key_RakingSide", (48, 12, -54), 3.6, 2.0, (1.0, 0.98, 0.95))
add_sun("Fill_SoftCool",  (60, -14, 126), 1.0, 22.0, (0.84, 0.90, 1.0))

def add_cam(name, loc, target, lens=35.0):
    cd = bpy.data.cameras.new(name)
    cd.type = 'PERSP'; cd.lens = lens; cd.clip_end = 600.0
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link_to(co, "06_Cameras_Lighting")
    return co

# 1. Full Local Canyon & Cliff Panorama (generous headroom so entire peaks stay 100% in frame!)
cam_pano = add_cam("CAM_Proto_Panorama", (-18.0, -70.0, 40.0), (0.0, 9.0, 12.5), lens=30.0)
# 2. First-Person Human Eye-Height (1.65m above ground on the walkable path behind the 1.75m figure!)
fp_y = -15.5
fp_x = road_center_x(fp_y) + 0.6
fp_z = canyon_height(fp_x, fp_y) + 1.65
cam_fp   = add_cam("CAM_Proto_FirstPerson", (fp_x, fp_y, fp_z), (ax, 12.0, az + 6.5), lens=28.0)
# 3. Close-up of Hero Cliff Facets, Volumetric Snow Edge & Terrain Snowbank Transition
cam_cls  = add_cam("CAM_Proto_Closeup", (-2.0, -13.5, 9.5), (-14.5, 4.0, 11.5), lens=44.0)

scene.camera = cam_pano

# Bake Bevel on ruins so viewport is 100% static & fast
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
ev_r = ob_ruin.evaluated_get(dg)
me_rb = bpy.data.meshes.new_from_object(ev_r)
ob_ruin.modifiers.clear()
old_rm = ob_ruin.data
ob_ruin.data = me_rb
bpy.data.meshes.remove(old_rm)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'SOLID'
                    space.shading.light = 'STUDIO'
                    space.shading.color_type = 'MATERIAL'
                    space.shading.show_cavity = True
                    space.shading.cavity_type = 'BOTH'

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print(f"Stage 1.5 Local Canyon Prototype saved cleanly to {OUT_BLEND}!")
