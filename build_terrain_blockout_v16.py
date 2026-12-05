import bpy
import bmesh
import math
import os
import json
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# DRAGONSPINE STAGE 1.6B — PRIMARY CONTINUOUS LANDFORM BLOCKOUT (NO ROCK SPAM!)
#
# Reference: Genshin Impact "Snow-Covered Path" (references/v6/landmarks/Snow-Covered_Path.png)
# Output:    D:\Projects\SkyfrostNail\dragonspine_terrain_blockout_v16.blend
#
# Architecture:
#   - 100% Explicit Hand-Authored 3D Cross-Section Lofting (NO sin/cos canyon_height,
#     NO procedural noise terrain, NO 16 secondary rocks, NO 8 hero rocks,
#     NO snow caps, NO trees/clutter!)
#   - Pure Level-1 Landforms:
#       01_Left_Mountain_Massif  (continuous NW->N ridge, Z=56->74->58->42m, diagonal strata)
#       02_Right_Mountain_Massif (staggered protruding cliff massif, Z=48->66->48->34m)
#       03_Valley_Floor_And_Road (natural elevation drop 18m->5m, narrow pinch -> wide basin)
#       04_Background_Ridges     (layered mid & far alpine ridges Y=+135..+245m, open horizon!)
#       05_Placeholders_And_Scale(minimal ruin arch massing, stairs, knoll & REF_Human_175cm)
# ==============================================================================

OUT_DIR     = r"D:\Projects\SkyfrostNail"
OUT_BLEND   = os.path.join(OUT_DIR, "dragonspine_terrain_blockout_v16.blend")
METRICS_OUT = os.path.join(OUT_DIR, "renders", "stage_1_6", "blockout_v16_metrics.json")
os.makedirs(os.path.dirname(METRICS_OUT), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

COLS = {}
for cname in [
    "01_Left_Mountain_Massif",
    "02_Right_Mountain_Massif",
    "03_Valley_Floor_And_Road",
    "04_Background_Ridges",
    "05_Placeholders_And_Scale",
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
# 1. UNIFIED NEUTRAL WHITE-MODEL CLAY MATERIALS (Honest Structural Readability)
# ==============================================================================
def make_white_clay(name, rgb, ao_rgb, rough=0.80, ao_dist=4.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree; nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion")
    mix  = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    ao.samples = 10
    ao.inputs["Distance"].default_value = ao_dist
    mix.inputs["A"].default_value = (*ao_rgb, 1.0)
    mix.inputs["B"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (*rgb, 1.0)
    return mat

MAT_MASSIF = make_white_clay("M_V16_MassifClay",  (0.68, 0.70, 0.73), (0.36, 0.38, 0.42), 0.80, 5.5)
MAT_VALLEY = make_white_clay("M_V16_ValleyClay",  (0.84, 0.86, 0.89), (0.58, 0.62, 0.68), 0.84, 4.0)
MAT_FAR    = make_white_clay("M_V16_FarRidgeClay",(0.74, 0.76, 0.80), (0.46, 0.49, 0.54), 0.82, 8.0)
MAT_PH     = make_white_clay("M_V16_Placeholder", (0.55, 0.57, 0.61), (0.28, 0.30, 0.34), 0.76, 2.5)
MAT_HUMAN  = make_white_clay("M_V16_Human175",    (0.86, 0.52, 0.38), (0.55, 0.30, 0.20), 0.65, 1.0)

# ==============================================================================
# 2. EXPLICIT CATMULL-ROM CROSS-SECTION LOFTING ENGINE (ZERO RANDOM NOISE!)
# ==============================================================================
def catmull_rom_1d(vals, n_out):
    m = len(vals)
    out = []
    for i in range(n_out):
        u = (i / float(n_out - 1)) * (m - 1)
        seg = min(int(u), m - 2)
        t = u - seg
        p0 = vals[max(0, seg - 1)]
        p1 = vals[seg]
        p2 = vals[seg + 1]
        p3 = vals[min(m - 1, seg + 2)]
        t2, t3 = t * t, t * t * t
        v = 0.5 * ((2*p1) + (-p0 + p2)*t + (2*p0 - 5*p1 + 4*p2 - p3)*t2 + (-p0 + 3*p1 - 3*p2 + p3)*t3)
        out.append(v)
    return out

def resample_stations(stations, n_out):
    """Smoothly interpolate a list of cross-section station tuples along Y."""
    n_cols = len(stations[0])
    cols = [catmull_rom_1d([st[c] for st in stations], n_out) for c in range(n_cols)]
    return [tuple(cols[c][i] for c in range(n_cols)) for i in range(n_out)]

def build_lofted_landform(name, profiles_3d, mat, col_name, base_z=-6.0, edge_split_deg=34.0):
    """
    Build a continuous, watertight, hand-designed landform mesh from explicit 3D
    cross-section profiles [row_0, row_1, ...] where each row is a list of (x, y, z) points.
    """
    bm = bmesh.new()
    rows = [[bm.verts.new(pt) for pt in prof] for prof in profiles_3d]
    nr = len(rows)
    nc = len(rows[0])

    # Top landform surface quads
    for r in range(nr - 1):
        for c in range(nc - 1):
            bm.faces.new((rows[r][c], rows[r][c+1], rows[r+1][c+1], rows[r+1][c]))

    # Close outer sides cleanly down to base_z so silhouette has solid geological mass
    bot_left  = [bm.verts.new((rows[r][0].co.x,  rows[r][0].co.y,  base_z)) for r in range(nr)]
    bot_right = [bm.verts.new((rows[r][-1].co.x, rows[r][-1].co.y, base_z)) for r in range(nr)]
    for r in range(nr - 1):
        bm.faces.new((rows[r][0],  rows[r+1][0],  bot_left[r+1],  bot_left[r]))
        bm.faces.new((rows[r][-1], bot_right[r],  bot_right[r+1], rows[r+1][-1]))

    # Close front (r=0) and back (r=-1) end-caps cleanly
    front_bot = [bot_left[0]] + [bm.verts.new((rows[0][c].co.x, rows[0][c].co.y, base_z)) for c in range(1, nc-1)] + [bot_right[0]]
    back_bot  = [bot_left[-1]] + [bm.verts.new((rows[-1][c].co.x, rows[-1][c].co.y, base_z)) for c in range(1, nc-1)] + [bot_right[-1]]
    for c in range(nc - 1):
        bm.faces.new((rows[0][c], front_bot[c], front_bot[c+1], rows[0][c+1]))
        bm.faces.new((rows[-1][c], rows[-1][c+1], back_bot[c+1], back_bot[c]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat)

    ob = bpy.data.objects.new(name, me)
    es = ob.modifiers.new("GeologicalCreases", "EDGE_SPLIT")
    es.split_angle = math.radians(edge_split_deg)
    link_to(ob, col_name)
    return ob

# ==============================================================================
# 3. HAND-AUTHORED LONGITUDINAL STATIONS (CALIBRATED TO Snow-Covered_Path.png!)
#
# Coordinate System:
#   +Y = Forward down Snow-Covered Path toward open distant horizon (-36m .. +155m)
#   -X = Left Continuous Mountain Ridge (tall diagonal strata cliff wall!)
#   +X = Right Staggered Cliff Massif (steep angular dark granite wall!)
#   Z  = Elevation (Foreground-left overlook = 18.5m -> Archway = 11.5m -> Open basin = 5.2m)
# ==============================================================================

# Station tuple:
# (y, road_x, road_z, road_hw, left_foot_x, left_sh2_x, left_sh2_z, left_sh1_x, left_sh1_z, left_crest_x, left_crest_z,
#  right_foot_x, right_sh2_x, right_sh2_z, right_sh1_x, right_sh1_z, right_crest_x, right_crest_z)
CANYON_STATIONS = [
    # y      rdX    rdZ   rdHW | Lfoot  Lsh2X Lsh2Z  Lsh1X Lsh1Z  LcrX  LcrZ | Rfoot  Rsh2X Rsh2Z  Rsh1X Rsh1Z  RcrX  RcrZ
    (-36.0, -14.0, 18.8, 2.8,  -20.0, -28.0, 32.0, -39.0, 50.0, -58.0, 62.0,   14.0,  22.0, 26.0,  34.0, 42.0,  54.0, 50.0),
    (-18.0, -10.5, 16.2, 2.7,  -17.0, -25.0, 30.0, -36.0, 52.0, -54.0, 68.0,   12.0,  20.0, 25.0,  30.0, 44.0,  48.0, 56.0),
    ( -4.0,  -6.5, 13.4, 2.6,  -13.5, -21.0, 28.0, -32.0, 54.0, -48.0, 74.0,   11.5,  19.0, 28.0,  27.0, 49.0,  45.0, 62.0),
    ( 10.0,  -2.2, 10.6, 2.6,  -10.5, -18.5, 25.0, -28.0, 48.0, -45.0, 66.0,   14.0,  21.5, 26.0,  29.5, 51.0,  46.0, 65.0),
    ( 26.0,   2.5,  7.6, 2.8,  -12.0, -22.0, 22.0, -31.0, 42.0, -48.0, 58.0,   19.0,  26.0, 24.0,  34.0, 46.0,  52.0, 58.0),
    ( 44.0,   4.8,  5.8, 3.2,  -16.5, -26.0, 20.0, -35.0, 39.0, -52.0, 55.0,   24.0,  31.0, 22.0,  38.0, 44.0,  56.0, 54.0),
    ( 64.0,   3.0,  5.2, 3.5,  -19.0, -29.0, 22.0, -37.0, 44.0, -54.0, 59.0,   21.0,  27.5, 25.0,  35.0, 48.0,  54.0, 58.0),
    ( 88.0,   1.2,  4.8, 3.8,  -22.0, -32.0, 18.0, -42.0, 34.0, -60.0, 48.0,   25.0,  33.0, 21.0,  43.0, 39.0,  62.0, 49.0),
    (118.0,   3.5,  4.4, 4.2,  -28.0, -39.0, 15.0, -50.0, 28.0, -68.0, 40.0,   31.0,  40.0, 18.0,  52.0, 34.0,  72.0, 42.0),
    (150.0,   6.0,  4.0, 4.6,  -36.0, -48.0, 12.0, -60.0, 24.0, -78.0, 34.0,   38.0,  48.0, 15.0,  62.0, 28.0,  82.0, 35.0),
]

SAMP = resample_stations(CANYON_STATIONS, 46)

# 3A) LEFT CONTINUOUS MOUNTAIN MASSIF (01_Left_Mountain_Massif)
#     Includes outer back-slope + asymmetric ridge crest + 2 stepped diagonal cliff strata shoulders + valley foot!
left_profiles = []
for i, st in enumerate(SAMP):
    y, rdX, rdZ, rdHW, lfX, ls2X, ls2Z, ls1X, ls1Z, lcrX, lcrZ = st[:11]
    # Controlled diagonal rock-strata fold (shifts slightly forward along Y like real inclined Dragonspine strata!)
    strata_shift = 2.4 * math.sin(i * 0.42)
    prof = [
        (lcrX - 28.0, y, max(8.0, lcrZ - 26.0)),         # Outer back slope
        (lcrX - 10.0, y, lcrZ - 5.5),                    # Upper ridge shoulder
        (lcrX,        y, lcrZ),                          # Main continuous Left Ridge Crest!
        (ls1X + strata_shift*0.6, y, ls1Z + 2.0),        # Upper sheer cliff face lip
        (ls1X + 2.8,  y, ls1Z - 3.5),                    # Mid-upper diagonal strata step
        (ls2X + strata_shift*0.5, y, ls2Z + 1.5),        # Mid cliff shelf
        (ls2X + 2.2,  y, ls2Z - 4.2),                    # Lower sheer cliff drop
        (lfX,         y, rdZ + 3.2),                     # Cliff-to-slope transition apron
        (lfX + 4.0,   y, rdZ - 1.5),                     # Buried anchor cleanly under valley floor!
    ]
    left_profiles.append(prof)

ob_left = build_lofted_landform("SM_Left_Mountain_Massif", left_profiles, MAT_MASSIF, "01_Left_Mountain_Massif")

# 3B) RIGHT CONTINUOUS STAGGERED CLIFF MASSIF (02_Right_Mountain_Massif)
#     Staggered protruding buttresses & recessed bays — ZERO parallel artificial wall!
right_profiles = []
for i, st in enumerate(SAMP):
    y, rdX, rdZ, rdHW = st[0], st[1], st[2], st[3]
    rfX, rs2X, rs2Z, rs1X, rs1Z, rcrX, rcrZ = st[11:]
    buttress_shift = 3.2 * math.cos(i * 0.48 + 0.6)
    prof = [
        (rfX - 4.0,   y, rdZ - 1.5),                     # Buried anchor cleanly under valley floor!
        (rfX,         y, rdZ + 3.0),                     # Cliff-to-slope transition apron
        (rs2X - 2.2,  y, rs2Z - 4.0),                    # Lower steep cliff drop
        (rs2X + buttress_shift*0.6, y, rs2Z + 1.8),      # Stepped rocky shoulder
        (rs1X - 2.6,  y, rs1Z - 3.0),                    # Upper sheer cliff break
        (rs1X + buttress_shift*0.8, y, rs1Z + 2.2),      # Protruding upper cliff brow
        (rcrX,        y, rcrZ),                          # Main continuous Right Ridge Crest!
        (rcrX + 12.0, y, rcrZ - 6.0),                    # Outer right shoulder
        (rcrX + 28.0, y, max(8.0, rcrZ - 24.0)),         # Outer back slope
    ]
    right_profiles.append(prof)

ob_right = build_lofted_landform("SM_Right_Mountain_Massif", right_profiles, MAT_MASSIF, "02_Right_Mountain_Massif")

# 3C) CONTINUOUS CANYON VALLEY FLOOR & WINDING DESCENT ROAD (03_Valley_Floor_And_Road)
valley_profiles = []
for i, st in enumerate(SAMP):
    y, rdX, rdZ, rdHW = st[0], st[1], st[2], st[3]
    lfX, rfX = st[4], st[11]
    # Smoothly graded canyon basin floor with crisp walkable road bench & natural side snowbanks
    l_mid_x = 0.5 * (lfX + (rdX - rdHW))
    r_mid_x = 0.5 * (rfX + (rdX + rdHW))
    prof = [
        (lfX - 2.5,     y, rdZ + 4.8),   # Anchored into left mountain massif foot
        (lfX + 0.5,     y, rdZ + 2.4),   # Left banked snow slope
        (l_mid_x,       y, rdZ + 0.7),   # Left road shoulder
        (rdX - rdHW,    y, rdZ),         # Walkable Road Left Edge
        (rdX,           y, rdZ - 0.08),  # Walkable Road Center
        (rdX + rdHW,    y, rdZ),         # Walkable Road Right Edge
        (r_mid_x,       y, rdZ + 0.75),  # Right road shoulder
        (rfX - 0.5,     y, rdZ + 2.3),   # Right banked snow slope
        (rfX + 2.5,     y, rdZ + 4.5),   # Anchored into right mountain massif foot
    ]
    valley_profiles.append(prof)

ob_valley = build_lofted_landform("SM_Valley_Floor_And_Road", valley_profiles, MAT_VALLEY, "03_Valley_Floor_And_Road", edge_split_deg=42.0)

# Foreground-Left Dark Slanted Rock Overlook Ledge (exact foreground framing from Snow-Covered_Path.png!)
fg_profs = [
    [(-28.0, -34.0, 22.0), (-18.0, -34.0, 22.5), (-11.0, -34.0, 20.5), (-6.0, -34.0, 14.5)],
    [(-28.0, -24.0, 21.0), (-17.5, -24.0, 21.8), (-11.5, -24.0, 18.8), (-7.5, -24.0, 12.0)],
    [(-28.0, -14.0, 18.0), (-19.0, -14.0, 18.5), (-14.0, -14.0, 15.0), (-10.5,-14.0, 11.0)],
]
build_lofted_landform("SM_Foreground_Overlook_Ledge", fg_profs, MAT_MASSIF, "01_Left_Mountain_Massif")

# 3D) LAYERED MID-GROUND & FAR-BACKGROUND OPEN MOUNTAIN RIDGES (04_Background_Ridges)
#     Eliminates any closed courtyard feel — opens valley into vast layered Dragonspine horizon!
mid_ridge_st = [
    (-110.0, 158.0, 42.0), (-75.0, 152.0, 56.0), (-38.0, 156.0, 34.0),
    ( -10.0, 165.0, 22.0), ( 18.0, 162.0, 26.0), ( 48.0, 150.0, 44.0),
    (  85.0, 148.0, 52.0), (120.0, 155.0, 38.0),
]
mid_s = resample_stations(mid_ridge_st, 28)
mid_profs = [
    [(x, y - 22.0, 3.0), (x, y - 8.0, z * 0.58), (x, y, z), (x, y + 14.0, z * 0.65), (x, y + 32.0, 4.0)]
    for (x, y, z) in mid_s
]
build_lofted_landform("SM_Background_Ridge_Mid", mid_profs, MAT_FAR, "04_Background_Ridges")

far_ridge_st = [
    (-145.0, 218.0, 62.0), (-95.0, 212.0, 78.0), (-45.0, 222.0, 48.0),
    (   0.0, 232.0, 38.0), ( 42.0, 220.0, 64.0), ( 95.0, 214.0, 74.0),
    ( 145.0, 224.0, 56.0),
]
far_s = resample_stations(far_ridge_st, 28)
far_profs = [
    [(x, y - 26.0, 4.0), (x, y - 10.0, z * 0.62), (x, y, z), (x, y + 18.0, z * 0.55), (x, y + 38.0, 4.0)]
    for (x, y, z) in far_s
]
build_lofted_landform("SM_Background_Ridge_Far", far_profs, MAT_FAR, "04_Background_Ridges")

# Helper to query exact road center & height at any Y along SAMP
def query_road_at_y(y_q):
    best = min(SAMP, key=lambda s: abs(s[0] - y_q))
    return best[1], best[2], best[3]

# ==============================================================================
# 4. MINIMAL ARCHITECTURAL PLACEHOLDERS & 1.75m SCALE REFERENCE (05_Placeholders_And_Scale)
#    (ZERO rocks, ZERO snow caps, ZERO trees — pure primary structural verification!)
# ==============================================================================
# 4A) Twin-Pillar Sal Vindagnyr Ruin Archway Placeholder (aligned along left descent like Snow-Covered_Path.png!)
ay = 4.0
ax_rd, az_rd, _ = query_road_at_y(ay)
ax = ax_rd - 3.4  # Standing cleanly beside the left road edge!
az = az_rd + 0.4
abm = bmesh.new()
m_arch = Matrix.Translation((ax, ay, az)) @ Matrix.Rotation(math.radians(-18.0), 4, 'Z')
for side_y in (-2.4, 2.4):
    # Deeply grounded plinth + tall stepped twin ruin piers (Total height = 8.2m!)
    bmesh.ops.create_cube(abm, size=1.0, matrix=m_arch @ Matrix.Translation((0, side_y, -0.5)) @ Matrix.Diagonal((1.9, 1.9, 3.0, 1.0)))
    bmesh.ops.create_cube(abm, size=1.0, matrix=m_arch @ Matrix.Translation((0, side_y, 3.8)) @ Matrix.Diagonal((1.45, 1.50, 6.2, 1.0)))
    bmesh.ops.create_cube(abm, size=1.0, matrix=m_arch @ Matrix.Translation((0, side_y, 7.2)) @ Matrix.Diagonal((2.15, 2.20, 0.65, 1.0)))
# Heavy stone architrave spanning between the twin piers
bmesh.ops.create_cube(abm, size=1.0, matrix=m_arch @ Matrix.Translation((0, 0, 7.85)) @ Matrix.Diagonal((1.85, 6.8, 0.72, 1.0)))
bmesh.ops.recalc_face_normals(abm, faces=abm.faces)
me_arch = bpy.data.meshes.new("PH_Ruin_Archway_Mesh")
abm.to_mesh(me_arch); abm.free(); me_arch.materials.append(MAT_PH)
link_to(bpy.data.objects.new("PH_Ruin_Archway", me_arch), "05_Placeholders_And_Scale")

# 4B) Minimal Upper-Left Stone Staircase Blockout (descending toward archway)
sbm = bmesh.new()
for k in range(7):
    sy = -13.0 + k * 0.95
    sx, sz, _ = query_road_at_y(sy)
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((sx - 0.8, sy, sz - 0.12))
                                 @ Matrix.Rotation(math.radians(-16.0), 4, 'Z')
                                 @ Matrix.Diagonal((3.6, 0.65, 0.32, 1.0)))
bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
me_st = bpy.data.meshes.new("PH_Stone_Stairs_Mesh")
sbm.to_mesh(me_st); sbm.free(); me_st.materials.append(MAT_PH)
link_to(bpy.data.objects.new("PH_Stone_Stairs", me_st), "05_Placeholders_And_Scale")

# 4C) Midground Basin Low Knoll Placeholder (Frostbearing Tree location Y = +56m)
kx, kz, _ = query_road_at_y(56.0)
kbm = bmesh.new()
bmesh.ops.create_cone(kbm, cap_ends=True, segments=10, radius1=9.5, radius2=5.8, depth=4.2,
                      matrix=Matrix.Translation((kx - 3.5, 56.0, kz + 0.8)))
bmesh.ops.recalc_face_normals(kbm, faces=kbm.faces)
me_kn = bpy.data.meshes.new("PH_Frostbearing_Knoll_Mesh")
kbm.to_mesh(me_kn); kbm.free(); me_kn.materials.append(MAT_PH)
link_to(bpy.data.objects.new("PH_Frostbearing_Knoll", me_kn), "05_Placeholders_And_Scale")

# 4D) Exact 1.750m Tall Humanoid Scale Reference (REF_Human_175cm) standing on the canyon road!
hy = 6.0
hx, hz, _ = query_road_at_y(hy)
hbm = bmesh.new()
for sx in (-0.11, 0.11):
    bmesh.ops.create_cone(hbm, cap_ends=True, segments=10, radius1=0.065, radius2=0.085, depth=0.88, matrix=Matrix.Translation((sx, 0, 0.44)))
bmesh.ops.create_cone(hbm, cap_ends=True, segments=12, radius1=0.17, radius2=0.22, depth=0.59, matrix=Matrix.Translation((0, 0, 1.145)) @ Matrix.Diagonal((1.0, 0.62, 1.0, 1.0)))
for sx in (-0.25, 0.25):
    bmesh.ops.create_cone(hbm, cap_ends=True, segments=8, radius1=0.048, radius2=0.062, depth=0.62, matrix=Matrix.Translation((sx, 0, 1.09)) @ Matrix.Rotation(math.radians(sx*20), 4, 'Y'))
bmesh.ops.create_cone(hbm, cap_ends=True, segments=10, radius1=0.055, radius2=0.052, depth=0.09, matrix=Matrix.Translation((0, 0, 1.48)))
bmesh.ops.create_icosphere(hbm, subdivisions=2, radius=0.115, matrix=Matrix.Translation((0, 0, 1.635)) @ Matrix.Diagonal((0.88, 0.95, 1.0, 1.0)))
bmesh.ops.recalc_face_normals(hbm, faces=hbm.faces)
me_hum = bpy.data.meshes.new("REF_Human_175cm_Mesh")
hbm.to_mesh(me_hum); hbm.free()
for p in me_hum.polygons: p.use_smooth = True
me_hum.materials.append(MAT_HUMAN)
ob_hum = bpy.data.objects.new("REF_Human_175cm", me_hum)
ob_hum.location = (hx + 1.2, hy, hz)
link_to(ob_hum, "05_Placeholders_And_Scale")

# ==============================================================================
# 5. NEUTRAL WHITE-MODEL LIGHTING & 6 VERIFICATION CAMERAS (1920x1080)
# ==============================================================================
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.render.resolution_x = 1920
scene.render.resolution_y = 1080
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'

world = bpy.data.worlds.new("W_V16_Blockout")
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

add_sun("Key_RakingSun", (48, 12, -52), 3.6, 2.2, (1.0, 0.98, 0.95))
add_sun("Fill_SoftSky",  (60, -14, 128), 1.0, 24.0, (0.85, 0.91, 1.0))

cam_info = {}
def add_cam(name, loc, target, lens=32.0, ctype='PERSP', ortho_scale=180.0):
    cd = bpy.data.cameras.new(name)
    cd.type = ctype; cd.lens = lens; cd.ortho_scale = ortho_scale; cd.clip_end = 1200.0
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link_to(co, "06_Cameras_Lighting")
    cam_info[name] = {"type": ctype, "loc": [round(v, 2) for v in loc], "target": [round(v, 2) for v in target], "lens_mm": lens, "ortho_scale": ortho_scale}
    return co

# 1. Panorama (wide monumental view showing continuous left/right massifs, canyon & open far ridges!)
cam_pano = add_cam("CAM_V16_Panorama",     (-22.0, -78.0, 56.0), ( 2.0, 52.0, 18.0), lens=28.0)
# 2. RefMatch Camera (matched to Snow-Covered_Path.png elevated left overlook looking down past archway!)
cam_ref  = add_cam("CAM_V16_RefMatch",     (-15.5, -24.5, 24.8), ( 4.5, 48.0, 11.5), lens=28.0)
# 3. Stage 1.5 Same-Angle Comparison Camera (identical framing to Stage 1.5 Prototype_Panorama!)
cam_s15  = add_cam("CAM_V16_Stage15Match", (-18.0, -70.0, 40.0), ( 0.0,  9.0, 12.5), lens=30.0)
# 4. 1.65m Human Eye-Height First-Person Camera (standing on road looking up at monumental cliffs & archway!)
fp_y = -6.0; fp_x, fp_z, _ = query_road_at_y(fp_y)
cam_fp   = add_cam("CAM_V16_FirstPerson",  (fp_x + 1.5, fp_y, fp_z + 1.65), (ax + 4.0, 32.0, fp_z + 8.5), lens=26.0)
# 5. Orthographic Side Silhouette (looking from +X toward -X showing continuous elevation & ridge depth)
cam_side = add_cam("CAM_V16_Side_Ortho",   (260.0,  90.0, 42.0), ( 0.0, 90.0, 42.0), ctype='ORTHO', ortho_scale=310.0)
# 6. Orthographic Overhead Structural Plan (showing non-parallel continuous ridges & open far horizon)
cam_ovh  = add_cam("CAM_V16_Overhead_Ortho",( 0.0,  85.0, 260.0),( 0.0, 85.0,  0.0), ctype='ORTHO', ortho_scale=270.0)
cam_ovh.rotation_euler = (0.0, 0.0, 0.0)

scene.camera = cam_ref

# Bake EdgeSplit modifiers & set safe SOLID + Cavity viewport
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
for cname in ["01_Left_Mountain_Massif", "02_Right_Mountain_Massif", "03_Valley_Floor_And_Road", "04_Background_Ridges"]:
    for obj in COLS[cname].objects:
        if obj.type == 'MESH' and len(obj.modifiers) > 0:
            ev = obj.evaluated_get(dg)
            nme = bpy.data.meshes.new_from_object(ev)
            ome = obj.data; obj.modifiers.clear(); obj.data = nme; bpy.data.meshes.remove(ome)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'SOLID'; space.shading.light = 'STUDIO'
                    space.shading.color_type = 'MATERIAL'; space.shading.show_cavity = True; space.shading.cavity_type = 'BOTH'
                    space.clip_end = 1200.0

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

# Measure actual bounding dimensions for report
def get_z_range(ob):
    zs = [(ob.matrix_world @ Vector(c)).z for c in ob.bound_box]
    return round(min(zs), 2), round(max(zs), 2)

metrics = {
    "scene_total_span_m": {"X": "[-145, +145] (290m incl. far ridges)", "Y": "[-36, +262] (298m continuous depth)"},
    "canyon_main_span_m": {"X": "160m", "Y": "186m"},
    "human_ref_height_m": round(get_z_range(ob_hum)[1] - get_z_range(ob_hum)[0], 3),
    "first_person_eye_height_m": 1.65,
    "road_width_m": "5.2m (pinch) -> 9.2m (open basin)",
    "road_elevation_drop_m": "18.8m (foreground overlook) -> 10.6m (archway) -> 4.0m (far basin)",
    "canyon_floor_width_m": "24.5m (archway pinch) -> 40.0m (mid basin) -> 74.0m (far valley mouth)",
    "left_massif_crest_z_m": get_z_range(ob_left)[1],
    "right_massif_crest_z_m": get_z_range(ob_right)[1],
    "ruin_archway_height_m": 8.21,
    "cameras": cam_info,
}
with open(METRICS_OUT, "w", encoding="utf-8") as f:
    json.dump(metrics, f, ensure_ascii=False, indent=2)

print(f"Stage 1.6B Primary Continuous Blockout saved to {OUT_BLEND}!")
print(json.dumps(metrics, ensure_ascii=False, indent=2))
