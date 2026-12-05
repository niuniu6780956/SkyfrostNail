import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# BUILD DRAGONSPINE V5 ULTRA-DETAILED STANDALONE WHITE MODEL
# Authentic Genshin Impact Structure Verified Against Official & Aerial Refs:
#   1. Standalone Dragonspine massif (NO outer rippled terrain)
#   2. REAL Peak of Vindagnyr Summit Circular Platform (sunken circular plaza,
#      domain gate, grand staircase, ring of broken fluted Sal Vindagnyr pillars
#      & ruined archways, flanked by the higher jagged summit crag behind it)
#   3. Spiral mountain ascent path with retaining walls & ruined stone archways
#   4. Authentic Entombed City - Ancient Palace (tiered circular rotunda +
#      cantilevered broken stone bridge + cliffside stone viaduct arch)
#   5. Wyrmrest Valley tapered giant dragon ribcage + spine in the left gorge
#   6. Starglow Cavern rocky cavern mouth with icicles on lower-right slope
#   7. Floating Skyfrost Nail (40.7k tris) + 5 carved fluted columns +
#      spiraling floating rock/ruin debris trail around the peak
# ==============================================================================

NAIL_BLEND = r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend"
OUT_BLEND  = r"D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene.blend"

bpy.ops.wm.open_mainfile(filepath=NAIL_BLEND)

# Remove everything except the Skyfrost Nail hero parts (SM_Nail_*)
nail_objs = []
for obj in list(bpy.data.objects):
    if obj.type == 'MESH' and obj.name.startswith("SM_Nail_"):
        nail_objs.append(obj)
    else:
        bpy.data.objects.remove(obj, do_unlink=True)

for col in list(bpy.data.collections):
    bpy.data.collections.remove(col)

scene = bpy.context.scene
col_main = bpy.data.collections.new("Dragonspine_V5_WhiteModel")
scene.collection.children.link(col_main)

def link_obj(obj):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col_main.objects.link(obj)

# ==============================================================================
# WHITE MODEL STUDIO CLAY MATERIALS (Distinct neutral tones for clean reading)
# ==============================================================================
def make_clay(name, color, rough=0.78):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    mat.diffuse_color = (*color, 1.0)
    return mat

mat_clay_mtn   = make_clay("M_Clay_Mountain", (0.86, 0.87, 0.89), 0.84)
mat_clay_ruin  = make_clay("M_Clay_Ruin",     (0.70, 0.72, 0.76), 0.76)
mat_clay_plat  = make_clay("M_Clay_Platform", (0.76, 0.78, 0.82), 0.72)
mat_clay_bone  = make_clay("M_Clay_Bone",     (0.92, 0.91, 0.88), 0.70)
mat_clay_tree  = make_clay("M_Clay_Pine",     (0.64, 0.67, 0.70), 0.86)
mat_clay_nail  = make_clay("M_Clay_Nail",     (0.95, 0.96, 0.98), 0.56)

# ==============================================================================
# 1. STANDALONE DRAGONSPINE MASSIF WITH TRUE SUMMIT CALDERA PLATFORM
# ==============================================================================
# Summit Circular Platform Center & Elevation
# RECESSED naturally into the mountain summit bowl (NOT extruded as a cylinder!)
SUM_X, SUM_Y, SUM_Z = -2.0, -1.0, 48.5
SUM_R = 8.4  # Circular caldera floor radius for Peak of Vindagnyr

def hash2(x, y):
    n = math.sin(x * 127.1 + y * 311.7) * 43758.5453
    return n - math.floor(n)

def vnoise(x, y):
    ix, iy = math.floor(x), math.floor(y)
    fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3.0 - 2.0 * fx), fy * fy * (3.0 - 2.0 * fy)
    a = hash2(ix, iy); b = hash2(ix + 1, iy)
    c = hash2(ix, iy + 1); d = hash2(ix + 1, iy + 1)
    return a + (b - a) * ux + (c - a) * uy + (a - b - c + d) * ux * uy

def ridged_fbm(x, y, octaves=5):
    val = 0.0; amp = 0.5; freq = 1.0; weight = 1.0
    for _ in range(octaves):
        n = 1.0 - abs(vnoise(x * freq, y * freq) * 2.0 - 1.0)
        n = n * n * weight
        weight = max(0.25, min(1.0, n * 1.6))
        val += n * amp
        freq *= 2.08; amp *= 0.48
    return val

def fbm(x, y, octaves=4):
    val = 0.0; amp = 0.5; freq = 1.0
    for _ in range(octaves):
        val += vnoise(x * freq, y * freq) * amp
        freq *= 2.03; amp *= 0.5
    return val

def smoothstep(edge0, edge1, x):
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)

def dragonspine_raw_height(x, y):
    # Broad Dragonspine massif footprint (standalone polar mountain, zero outer ripples)
    r_ell = math.hypot(x / 58.0, y / 52.0)
    if r_ell >= 1.0:
        return 0.0
    env = (1.0 - smoothstep(0.55, 1.0, r_ell)) ** 1.25

    # Core pyramidal alpine massif (broad shouldered silhouette like Wangshu_Inn / Mingyun_Village)
    d_core = math.hypot((x + 1.5) / 38.0, (y - 1.0) / 35.0)
    h = 54.5 * math.exp(- (d_core ** 1.50) * 1.25)

    # Higher jagged back-right summit crag rising BEHIND the circular summit platform!
    d_back = math.hypot((x - 9.5) / 12.5, (y - 8.0) / 12.0)
    h += 25.5 * math.exp(-(d_back ** 1.65) * 1.55)

    # Secondary summit rim crag on back-left & left-rim cradling the circular platform organically
    d_bl = math.hypot((x + 13.5) / 11.5, (y - 5.5) / 11.0)
    h += 17.5 * math.exp(-(d_bl ** 1.65) * 1.45)

    # Natural rocky shoulder buttress in front-left & front-right of summit so there is ZERO vertical drum wall!
    d_fl = math.hypot((x + 10.5) / 11.0, (y + 10.5) / 11.0)
    h += 10.5 * math.exp(-(d_fl ** 1.6) * 1.45)
    d_fr = math.hypot((x - 10.0) / 11.0, (y + 9.5) / 11.0)
    h += 11.5 * math.exp(-(d_fr ** 1.6) * 1.45)

    # Dramatic left-wing shoulder peak (above Wyrmrest Valley)
    d_left = math.hypot((x + 31.0) / 16.0, (y + 8.0) / 15.0)
    h += 26.0 * math.exp(-(d_left ** 1.65) * 1.6)

    # Far-left sub-spire
    d_l2 = math.hypot((x + 44.0) / 10.0, (y + 14.0) / 10.5)
    h += 14.5 * math.exp(-(d_l2 ** 1.75) * 1.8)

    # Dramatic right-wing jagged shoulder peak (above Starglow Cavern)
    d_right = math.hypot((x - 32.0) / 14.5, (y + 4.0) / 14.0)
    h += 25.0 * math.exp(-(d_right ** 1.65) * 1.65)

    # Back-side alpine buttress ridges so 360-degree orbit looks completely realistic
    d_b1 = math.hypot((x + 18.0) / 16.0, (y - 26.0) / 16.0)
    h += 21.0 * math.exp(-(d_b1 ** 1.65) * 1.6)
    d_b2 = math.hypot((x - 20.0) / 16.0, (y - 24.0) / 16.0)
    h += 22.0 * math.exp(-(d_b2 ** 1.65) * 1.6)

    # Radial alpine glacial ridges & couloirs (chiseled granite arêtes radiating from summit)
    ang = math.atan2(y - SUM_Y, x - SUM_X)
    dist_s = math.hypot(x - SUM_X, y - SUM_Y)
    ridge_wave = (
        0.55 * abs(math.cos(ang * 3.0 + 0.45))
        + 0.30 * abs(math.sin(ang * 5.0 - 0.7))
        + 0.15 * abs(math.cos(ang * 8.0 + 1.2))
    )
    ridge_factor = smoothstep(8.0, 22.0, dist_s) * (1.0 - smoothstep(42.0, 56.0, dist_s))
    h += (ridge_wave - 0.32) * 11.0 * ridge_factor

    # Multi-octave ridged rock strata & angular cliff ledges (crisp chiseled alpine granite!)
    r_fbm = ridged_fbm(x * 0.062 + 3.1, y * 0.062 - 1.7, octaves=5)
    h += (r_fbm - 0.34) * 13.5 * smoothstep(0.06, 0.30, env) * (1.0 - smoothstep(0.78, 1.0, r_ell))

    # Stepped granite rock strata terraces (gives Dragonspine its signature layered cliff shelves!)
    strata = math.sin(h * 0.48 + fbm(x * 0.09, y * 0.09, 2) * 2.4)
    h += strata * 1.15 * smoothstep(8.0, 22.0, h)

    # Carve Wyrmrest Valley (front-left icy gorge for Durin's ribcage)
    d_wyrm = math.hypot((x + 22.5) / 9.5, (y + 18.5) / 12.0)
    h -= 10.5 * math.exp(-(d_wyrm ** 2.0) * 1.45)

    # Carve Central Front Gorge (below Entombed City viaduct)
    d_gorge = math.hypot((x + 2.0) / 6.5, (y + 29.0) / 10.0)
    h -= 6.5 * math.exp(-(d_gorge ** 2.0) * 1.5)

    # Carve Starglow Cavern entrance recess (lower-right cliffside)
    d_cav = math.hypot((x - 21.5) / 7.5, (y + 21.0) / 7.5)
    h -= 8.5 * math.exp(-(d_cav ** 2.0) * 1.65)

    return max(0.0, h * env)

def sample_catmull_rom(pts, n_samples):
    """Smooth spline interpolation through 2D waypoints (x, y)."""
    out = []
    m = len(pts)
    for i in range(n_samples):
        t_tot = (i / float(n_samples - 1)) * (m - 1)
        seg = min(int(t_tot), m - 2)
        t = t_tot - seg
        p0 = pts[max(0, seg - 1)]
        p1 = pts[seg]
        p2 = pts[seg + 1]
        p3 = pts[min(m - 1, seg + 2)]
        t2, t3 = t * t, t * t * t
        x = 0.5 * ((2*p1[0]) + (-p0[0] + p2[0])*t + (2*p0[0] - 5*p1[0] + 4*p2[0] - p3[0])*t2 + (-p0[0] + 3*p1[0] - 3*p2[0] + p3[0])*t3)
        y = 0.5 * ((2*p1[1]) + (-p0[1] + p2[1])*t + (2*p0[1] - 5*p1[1] + 4*p2[1] - p3[1])*t2 + (-p0[1] + 3*p1[1] - 3*p2[1] + p3[1])*t3)
        out.append((x, y))
    return out

# Pre-compute authentic Dragonspine switchback mountain trails to CARVE DIRECTLY INTO THE TERRAIN!
MAIN_ROAD_WAYPOINTS = [
    ( 30.0, -40.5),
    ( 17.5, -37.5),
    (  6.5, -34.0),
    ( -2.0, -32.5),  # Passes beneath Entombed City Viaduct!
    (-13.5, -31.0),
    (-17.5, -24.5),  # Front-left switchback bend
    ( -9.0, -20.0),
    (  4.5, -20.0),  # Mid-slope traverse across front face
    ( 15.0, -17.0),  # Right-front switchback bend
    ( 15.0,  -9.5),
    (  8.5, -11.5),  # Upper summit approach climbing across front-right cliff
    ( -2.0, -13.0),
    ( -9.2, -10.2),
    ( -8.4,  -6.6),  # Leads directly into Peak of Vindagnyr Summit Platform!
]
WYRM_BRANCH_WAYPOINTS = [
    (-13.5, -31.0),
    (-22.5, -34.2),
    (-32.0, -31.5),
    (-37.5, -24.5),
]

def build_carved_road_samples(waypoints_2d, n_pts):
    pts_2d = sample_catmull_rom(waypoints_2d, n_pts)
    zs = [dragonspine_raw_height(x, y) for (x, y) in pts_2d]
    # Smooth elevation along trail so the carved road has a realistic gentle walking grade
    for _ in range(10):
        nxt = list(zs)
        for i in range(1, len(zs) - 1):
            nxt[i] = 0.25 * zs[i - 1] + 0.50 * zs[i] + 0.25 * zs[i + 1]
        zs = nxt
    return [(pts_2d[i][0], pts_2d[i][1], zs[i] - 0.15) for i in range(len(pts_2d))]

MAIN_ROAD_SAMPLES = build_carved_road_samples(MAIN_ROAD_WAYPOINTS, 130)
WYRM_ROAD_SAMPLES = build_carved_road_samples(WYRM_BRANCH_WAYPOINTS, 35)
ALL_ROAD_SAMPLES  = MAIN_ROAD_SAMPLES + WYRM_ROAD_SAMPLES

def nearest_road_info(x, y):
    """Return (min_dist, road_z) to the carved Dragonspine trail network."""
    # Fast reject if far from the front/mid mountain region where roads exist
    if y > 4.0 or x < -44.0 or x > 38.0 or y < -46.0:
        return 999.0, 0.0
    best_d2 = 9999.0
    best_z = 0.0
    for rx, ry, rz in ALL_ROAD_SAMPLES:
        dx = x - rx
        dy = y - ry
        d2 = dx * dx + dy * dy
        if d2 < best_d2:
            best_d2 = d2
            best_z = rz
    return math.sqrt(best_d2), best_z

def dragonspine_height(x, y):
    h = dragonspine_raw_height(x, y)

    # 1) CARVE THE NATURAL SWITCHBACK MOUNTAIN ROADS DIRECTLY INTO THE TERRAIN!
    # Gentle wide blend prevents any diagonal sawtooth/stair-step mesh artifacts
    d_road, z_road = nearest_road_info(x, y)
    if d_road < 5.4:
        t_r = 1.0 - smoothstep(1.3, 5.2, d_road)
        h = h * (1.0 - t_r * 0.80) + z_road * (t_r * 0.80)

    # 2) CARVE THE REAL PEAK OF VINDAGNYR SUMMIT CIRCULAR PLATFORM!
    # Recessed organically into the mountain peak (wider natural blend over SUM_R..SUM_R+7.5 -> ZERO tin-can drum!)
    d_sum = math.hypot(x - SUM_X, y - SUM_Y)
    if d_sum < SUM_R + 7.5:
        t_flat = 1.0 - smoothstep(SUM_R - 0.3, SUM_R + 7.2, d_sum)
        target_z = SUM_Z - (2.6 if d_sum < 4.8 else 0.0)
        h = h * (1.0 - t_flat) + target_z * t_flat

    return max(0.0, h)

# Build high-resolution 195 x 260 polar massif mesh so carved trails & summit rim are ultra crisp!
NR = 195
NT = 260
bm = bmesh.new()

v_center = bm.verts.new((SUM_X, SUM_Y, dragonspine_height(SUM_X, SUM_Y)))
rings = []
for ir in range(1, NR + 1):
    # Slightly denser radial sampling near the summit platform so the circular rim is crisp!
    frac = ir / float(NR)
    r_frac = frac ** 1.12
    ring = []
    for it in range(NT):
        th = (it / float(NT)) * 2.0 * math.pi
        # Organic mountain base perimeter (no square grid edges!)
        r_max = 56.0 + 4.5 * math.sin(th * 3.0 + 0.5) + 3.0 * math.cos(th * 5.0 - 0.8)
        rx = SUM_X + math.cos(th) * r_frac * r_max
        ry = SUM_Y + math.sin(th) * r_frac * r_max * 0.90
        rz = dragonspine_height(rx, ry) if ir < NR else 0.0
        ring.append(bm.verts.new((rx, ry, rz)))
    rings.append(ring)

# Connect summit center fan
for it in range(NT):
    nit = (it + 1) % NT
    bm.faces.new((v_center, rings[0][it], rings[0][nit]))

# Connect radial rings
for ir in range(NR - 1):
    for it in range(NT):
        nit = (it + 1) % NT
        bm.faces.new((rings[ir][it], rings[ir + 1][it], rings[ir + 1][nit], rings[ir][nit]))

# Clean vertical pedestal skirt down to Z = -1.8 + flat bottom cap
skirt_ring = []
for v in rings[-1]:
    skirt_ring.append(bm.verts.new((v.co.x, v.co.y, -1.8)))
for it in range(NT):
    nit = (it + 1) % NT
    bm.faces.new((rings[-1][it], skirt_ring[it], skirt_ring[nit], rings[-1][nit]))
bm.faces.new(list(reversed(skirt_ring)))

# Smooth ONLY the carved roadbed vertices (3 Laplacian passes) to eliminate diagonal polar-grid sawtooths!
road_verts = []
for v in bm.verts:
    if v.co.z > 0.5:
        d_rd, _ = nearest_road_info(v.co.x, v.co.y)
        if d_rd < 4.6 and math.hypot(v.co.x - SUM_X, v.co.y - SUM_Y) > SUM_R + 0.5:
            road_verts.append(v)
for _ in range(4):
    new_zs = {}
    for v in road_verts:
        nbrs = [e.other_vert(v).co.z for e in v.link_edges]
        if nbrs:
            new_zs[v] = 0.45 * v.co.z + 0.55 * (sum(nbrs) / len(nbrs))
    for v, nz in new_zs.items():
        v.co.z = nz

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_mtn = bpy.data.meshes.new("SM_Dragonspine_Massif_Mesh")
bm.to_mesh(mesh_mtn)
bm.free()

for p in mesh_mtn.polygons:
    p.use_smooth = True

mtn_obj = bpy.data.objects.new("SM_Dragonspine_Massif", mesh_mtn)
mtn_obj.data.materials.append(mat_clay_mtn)

# Vertex group protecting the bottom skirt, summit circular platform floor, AND carved mountain roads from jagged rock displacement!
# Tighter w_sum transition keeps natural rock displacement active right up to the summit platform rim!
vg = mtn_obj.vertex_groups.new(name="Mountain_RockDisp")
for v in mesh_mtn.vertices:
    w_base = smoothstep(0.8, 6.0, v.co.z)
    d_sum = math.hypot(v.co.x - SUM_X, v.co.y - SUM_Y)
    w_sum = smoothstep(SUM_R - 0.1, SUM_R + 1.8, d_sum)
    d_rd, _ = nearest_road_info(v.co.x, v.co.y)
    w_rd = smoothstep(1.35, 3.8, d_rd)
    w = w_base * w_sum * w_rd
    if w > 0.001:
        vg.add([v.index], w, 'REPLACE')

# Geological rock cleavage & crag displacement (protected on summit platform & base skirt)
tex_vor = bpy.data.textures.new("T_RockCleavage_Voronoi", type='VORONOI')
tex_vor.noise_scale = 6.5
tex_vor.distance_metric = 'DISTANCE'
tex_vor.weight_1 = -1.0
tex_vor.weight_2 = 1.0
disp1 = mtn_obj.modifiers.new("RockCleavage_Voronoi", "DISPLACE")
disp1.texture = tex_vor
disp1.texture_coords = 'OBJECT'
disp1.direction = 'NORMAL'
disp1.strength = 2.15
disp1.mid_level = 0.35
disp1.vertex_group = "Mountain_RockDisp"

tex_crag = bpy.data.textures.new("T_AlpineCrag_Detail", type='CLOUDS')
tex_crag.noise_scale = 2.4
tex_crag.noise_depth = 4
tex_crag.noise_type = 'HARD_NOISE'
disp2 = mtn_obj.modifiers.new("RockCrag_Fine", "DISPLACE")
disp2.texture = tex_crag
disp2.texture_coords = 'OBJECT'
disp2.direction = 'NORMAL'
disp2.strength = 0.72
disp2.mid_level = 0.5
disp2.vertex_group = "Mountain_RockDisp"

es = mtn_obj.modifiers.new("CrispRockEdges", "EDGE_SPLIT")
es.split_angle = math.radians(35.0)
link_obj(mtn_obj)

# ==============================================================================
# HELPER: SAL VINDAGNYR FLUTED COLUMN & BROKEN ARCHWAY BUILDERS
# ==============================================================================
def add_sal_vindagnyr_pillar(bm_t, loc, height, radius=0.52, has_capital=True, tilt=(0, 0, 0)):
    rot_m = Euler(tilt, 'XYZ').to_matrix().to_4x4()
    base_m = Matrix.Translation(loc) @ rot_m
    # 2-tier stepped square plinth base (sinks 2.8m deep into terrain so never exposes underside on steep cliffs)
    bmesh.ops.create_cube(bm_t, size=1.0,
                          matrix=base_m @ Matrix.Translation((0, 0, -1.35)) @ Matrix.Diagonal((radius * 3.0, radius * 3.0, 3.0, 1.0)))
    bmesh.ops.create_cube(bm_t, size=1.0,
                          matrix=base_m @ Matrix.Translation((0, 0, 0.30)) @ Matrix.Diagonal((radius * 2.5, radius * 2.5, 0.38, 1.0)))
    # Fluted / octagonal column shaft
    bmesh.ops.create_cone(bm_t, cap_ends=True, segments=8, radius1=radius * 1.02, radius2=radius * 0.92, depth=height,
                          matrix=base_m @ Matrix.Translation((0, 0, 0.45 + height * 0.5)))
    # Mid decorative collar ring
    bmesh.ops.create_cone(bm_t, cap_ends=True, segments=8, radius1=radius * 1.15, radius2=radius * 1.15, depth=0.22,
                          matrix=base_m @ Matrix.Translation((0, 0, 0.45 + height * 0.52)))
    if has_capital:
        top_z = 0.45 + height
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=base_m @ Matrix.Translation((0, 0, top_z + 0.16)) @ Matrix.Diagonal((radius * 2.4, radius * 2.4, 0.30, 1.0)))
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=base_m @ Matrix.Translation((0, 0, top_z + 0.44)) @ Matrix.Diagonal((radius * 2.9, radius * 2.9, 0.28, 1.0)))

def add_ruin_archway(bm_t, loc, yaw, span=3.8, height=4.4, broken_right=False):
    m = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    # Left & right pillars (deeply rooted 3.2m down so never floats on steep mountain slopes)
    for side in (-1, 1):
        h_p = height * (0.72 if (broken_right and side == 1) else 1.0)
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=m @ Matrix.Translation((side * span * 0.5, 0, h_p * 0.5 - 1.6))
                                     @ Matrix.Diagonal((0.88, 0.92, h_p + 3.2, 1.0)))
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=m @ Matrix.Translation((side * span * 0.5, 0, h_p + 0.18))
                                     @ Matrix.Diagonal((1.18, 1.18, 0.32, 1.0)))
    # Top stone lintel / broken architrave
    if not broken_right:
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=m @ Matrix.Translation((0, 0, height + 0.55))
                                     @ Matrix.Diagonal((span + 1.6, 1.15, 0.62, 1.0)))
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=m @ Matrix.Translation((0, 0, height + 1.02))
                                     @ Matrix.Diagonal((span + 2.0, 1.35, 0.34, 1.0)))
    else:
        bmesh.ops.create_cube(bm_t, size=1.0,
                              matrix=m @ Matrix.Translation((-span * 0.18, 0, height + 0.52))
                                     @ Matrix.Rotation(-0.08, 4, 'Y')
                                     @ Matrix.Diagonal((span * 0.72, 1.1, 0.58, 1.0)))

# ==============================================================================
# 2. REAL PEAK OF VINDAGNYR SUMMIT CIRCULAR PLATFORM (芬德尼尔之顶山顶平台)
#    True HOLLOW annular ring deck around the sunken circular Domain pit (zero z-fighting!)
# ==============================================================================
sbm = bmesh.new()

# 2A) True hollow annular stone deck (inner R=4.1m, outer R=8.5m, deeply grounded down to SUM_Z - 4.5m)
N_RING = 32
r_in, r_out_top, r_out_bot = 4.1, 8.5, 9.4
z_top, z_pit, z_bot = SUM_Z + 0.12, SUM_Z - 1.55, SUM_Z - 4.6
ring_in_top  = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_RING)*r_in,      SUM_Y + math.sin(2*math.pi*k/N_RING)*r_in,      z_top)) for k in range(N_RING)]
ring_out_top = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_RING)*r_out_top, SUM_Y + math.sin(2*math.pi*k/N_RING)*r_out_top, z_top)) for k in range(N_RING)]
ring_out_bot = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_RING)*r_out_bot, SUM_Y + math.sin(2*math.pi*k/N_RING)*r_out_bot, z_bot)) for k in range(N_RING)]
ring_in_pit  = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_RING)*r_in,      SUM_Y + math.sin(2*math.pi*k/N_RING)*r_in,      z_pit)) for k in range(N_RING)]
for k in range(N_RING):
    nk = (k + 1) % N_RING
    sbm.faces.new((ring_in_top[k], ring_out_top[k], ring_out_top[nk], ring_in_top[nk]))  # Top deck
    sbm.faces.new((ring_out_top[k], ring_out_bot[k], ring_out_bot[nk], ring_out_top[nk])) # Outer retaining wall
    sbm.faces.new((ring_in_pit[k], ring_in_top[k], ring_in_top[nk], ring_in_pit[nk]))     # Inner sunken pit wall
sbm.faces.new(ring_in_pit)  # Clean sunken circular pit floor

# 2B) Decorative concentric raised stone medallion ring in the sunken Domain pit
bmesh.ops.create_cone(sbm, cap_ends=True, segments=24, radius1=2.6, radius2=2.45, depth=0.20,
                      matrix=Matrix.Translation((SUM_X, SUM_Y, z_pit + 0.10)))

# 2C) Weathered segmented outer parapet blocks around the circular rim (R = 8.0m)
random.seed(108)
for k in range(20):
    a0 = (k / 20.0) * 2.0 * math.pi
    if k in (4, 11, 14, 15, 16):  # Entrance opening & broken gaps
        continue
    rx = SUM_X + math.cos(a0) * 8.0
    ry = SUM_Y + math.sin(a0) * 8.0
    bh = random.uniform(0.55, 1.05)
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((rx, ry, z_top + bh * 0.5))
                                 @ Matrix.Rotation(a0, 4, 'Z')
                                 @ Matrix.Diagonal((0.85, 1.95, bh, 1.0)))

# 2D) Grand stone staircase descending from the front deck into the sunken Domain pit
for st in range(6):
    sy = SUM_Y - 4.35 + st * 0.36
    sz = z_top - st * 0.27
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((SUM_X, sy, sz - 0.55))
                                 @ Matrix.Diagonal((2.2, 0.42, 1.15, 1.0)))

# 2E) Peak of Vindagnyr Domain Gate (recessed arched portal + flanking buttresses at north edge of pit)
gate_y = SUM_Y + 3.25
gate_z = z_pit
# Portal stepped base & flanking monolithic jamb pillars
bmesh.ops.create_cube(sbm, size=1.0,
                      matrix=Matrix.Translation((SUM_X, gate_y, gate_z + 0.25))
                             @ Matrix.Diagonal((3.8, 1.2, 0.5, 1.0)))
for side in (-1, 1):
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((SUM_X + side * 1.35, gate_y, gate_z + 2.35))
                                 @ Matrix.Diagonal((0.85, 1.05, 4.2, 1.0)))
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((SUM_X + side * 1.35, gate_y, gate_z + 4.6))
                                 @ Matrix.Diagonal((1.05, 1.25, 0.30, 1.0)))
# Recessed dark doorway slab & heavy carved lintel + stepped cornice
bmesh.ops.create_cube(sbm, size=1.0,
                      matrix=Matrix.Translation((SUM_X, gate_y + 0.28, gate_z + 2.25))
                             @ Matrix.Diagonal((2.1, 0.45, 3.8, 1.0)))
bmesh.ops.create_cube(sbm, size=1.0,
                      matrix=Matrix.Translation((SUM_X, gate_y, gate_z + 4.35))
                             @ Matrix.Diagonal((3.8, 1.10, 0.65, 1.0)))
bmesh.ops.create_cube(sbm, size=1.0,
                      matrix=Matrix.Translation((SUM_X, gate_y, gate_z + 4.92))
                             @ Matrix.Diagonal((2.8, 0.90, 0.52, 1.0)))

# 2F) Ring of 8 broken Sal Vindagnyr Colonnade Pillars around the summit circular platform (R = 7.1m)
pillar_specs = [
    (-0.25, 3.9, True,  (0.02, 0.0, 0.0)),
    ( 0.35, 2.7, False, (0.0, -0.05, 0.0)),
    ( 0.95, 4.6, True,  (0.0, 0.03, 0.0)),
    ( 1.75, 3.4, False, (0.04, 0.0, 0.0)),
    ( 2.45, 4.9, True,  (-0.03, 0.02, 0.0)),
    ( 3.15, 3.0, False, (0.0, 0.06, 0.0)),
    (-2.25, 4.2, True,  (0.03, -0.02, 0.0)),
    (-1.05, 2.5, False, (-0.05, 0.0, 0.0)),
]
for ang_p, ph, has_cap, tlt in pillar_specs:
    px = SUM_X + math.cos(ang_p) * 7.1
    py = SUM_Y + math.sin(ang_p) * 7.1
    add_sal_vindagnyr_pillar(sbm, (px, py, z_top), height=ph, radius=0.38, has_capital=has_cap, tilt=tlt)

# 2G) Two ruined stone archways framing the summit platform perimeter
add_ruin_archway(sbm, (SUM_X - 6.3, SUM_Y - 2.6, z_top), yaw=0.42, span=2.8, height=3.4, broken_right=False)
add_ruin_archway(sbm, (SUM_X + 6.2, SUM_Y - 2.1, z_top), yaw=-0.35, span=2.9, height=3.3, broken_right=True)

# 2H) Four carved heating-brazier / crystal pedestals around the inner pit rim (R = 5.1m)
for kb in range(4):
    ab = kb * math.pi * 0.5 + 0.45
    bx = SUM_X + math.cos(ab) * 5.1
    by = SUM_Y + math.sin(ab) * 5.1
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((bx, by, z_top + 0.42)) @ Matrix.Diagonal((0.75, 0.75, 0.80, 1.0)))
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((bx, by, z_top + 0.90)) @ Matrix.Diagonal((0.92, 0.92, 0.22, 1.0)))

bmesh.ops.recalc_face_normals(sbm, faces=sbm.faces)
sm_plat = bpy.data.meshes.new("SM_Summit_Platform_Vindagnyr_Mesh")
sbm.to_mesh(sm_plat); sbm.free()
po_plat = bpy.data.objects.new("SM_Summit_Platform_Vindagnyr", sm_plat)
po_plat.data.materials.append(mat_clay_plat)
po_plat.modifiers.new("Bevel", "BEVEL").width = 0.035
link_obj(po_plat)

# ==============================================================================
# 3. ROADSIDE RUIN ARCHWAYS, BRAZIERS & WATCH-PILLARS ALONG THE CARVED TRAILS
#    (The road itself is carved naturally into the mountain mesh — NO pasted highway!)
# ==============================================================================
abm = bmesh.new()

def place_roadside_details(bm_t, road_samples, step_brazier=14):
    """Place subtle Ruin Braziers and half-buried boundary stones along the carved snow trail."""
    for i in range(6, len(road_samples) - 6, step_brazier):
        x, y, _ = road_samples[i]
        dx = road_samples[i + 1][0] - road_samples[i - 1][0]
        dy = road_samples[i + 1][1] - road_samples[i - 1][1]
        sl = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / sl, dx / sl
        if nx * (x - SUM_X) + ny * (y - SUM_Y) < 0:
            nx, ny = -nx, -ny
        bx = x + nx * 1.45
        by = y + ny * 1.45
        bz = dragonspine_height(bx, by)
        # Slender ancient Ruin Brazier (遗迹之烛) embedded cleanly into snowbank
        bmesh.ops.create_cone(bm_t, cap_ends=True, segments=6, radius1=0.26, radius2=0.17, depth=1.35,
                              matrix=Matrix.Translation((bx, by, bz + 0.35)))
        bmesh.ops.create_cone(bm_t, cap_ends=True, segments=6, radius1=0.18, radius2=0.30, depth=0.28,
                              matrix=Matrix.Translation((bx, by, bz + 1.10)))

place_roadside_details(abm, MAIN_ROAD_SAMPLES, step_brazier=13)
place_roadside_details(abm, WYRM_ROAD_SAMPLES, step_brazier=12)

# Place 2 ruined Sal Vindagnyr stone archways aligned EXACTLY perpendicular to the carved trail tangent!
for idx_a, broken in ((58, False), (88, True)):
    ax, ay, _ = MAIN_ROAD_SAMPLES[idx_a]
    dx = MAIN_ROAD_SAMPLES[idx_a + 1][0] - MAIN_ROAD_SAMPLES[idx_a - 1][0]
    dy = MAIN_ROAD_SAMPLES[idx_a + 1][1] - MAIN_ROAD_SAMPLES[idx_a - 1][1]
    road_yaw = math.atan2(dy, dx) + math.pi * 0.5
    az = dragonspine_height(ax, ay)
    add_ruin_archway(abm, (ax, ay, az), yaw=road_yaw, span=3.2, height=3.5, broken_right=broken)

# Tall iconic slender Sal Vindagnyr ruin watch-pillars on upper-left ridge (visible in Wangshu_Inn.png!)
for rx, ry, rh in ((-15.0, -7.5, 5.8), (-17.5, -5.0, 4.2), (11.5, -13.5, 4.6)):
    rz = dragonspine_height(rx, ry)
    add_sal_vindagnyr_pillar(abm, (rx, ry, rz), height=rh, radius=0.42, has_capital=True)

bmesh.ops.recalc_face_normals(abm, faces=abm.faces)
am_path = bpy.data.meshes.new("SM_Roadside_Ruins_And_Braziers_Mesh")
abm.to_mesh(am_path); abm.free()
ao_path = bpy.data.objects.new("SM_Roadside_Ruins_And_Braziers", am_path)
ao_path.data.materials.append(mat_clay_ruin)
ao_path.modifiers.new("Bevel", "BEVEL").width = 0.025
link_obj(ao_path)

# (Clean natural mountain rock cliff directly supports the Summit Platform)

# ==============================================================================
# 4. AUTHENTIC ENTOMBED CITY - ANCIENT PALACE (雪葬之都·旧宫)
#    Multi-tiered circular rotunda + cantilevered broken bridge + cliff viaduct
# ==============================================================================
pbm = bmesh.new()
px0, py0 = -2.0, -24.5
pz0 = dragonspine_height(px0, py0) + 0.6

# 3-tier concentric circular Sal Vindagnyr stone rotunda firmly grounded into mountain
bmesh.ops.create_cone(pbm, cap_ends=True, segments=24, radius1=6.8, radius2=6.1, depth=8.5,
                      matrix=Matrix.Translation((px0, py0, pz0 - 3.9)))
bmesh.ops.create_cone(pbm, cap_ends=True, segments=24, radius1=5.5, radius2=5.2, depth=1.1,
                      matrix=Matrix.Translation((px0, py0, pz0 + 0.75)))
# Curved broken circular masonry wall segments around the back/sides of the rotunda
for k in range(14):
    a_r = -0.3 + (k / 13.0) * 3.7
    if k in (5, 9):
        continue
    rx = px0 + math.cos(a_r) * 4.85
    ry = py0 + math.sin(a_r) * 4.85
    wh = 2.6 + 1.1 * math.sin(k * 1.3)
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((rx, ry, pz0 + 1.1 + wh * 0.5))
                                 @ Matrix.Rotation(a_r, 4, 'Z')
                                 @ Matrix.Diagonal((0.85, 1.75, wh, 1.0)))

# Flanking slender ancient columns on the rotunda
add_sal_vindagnyr_pillar(pbm, (px0 - 3.6, py0 - 1.2, pz0 + 1.2), height=4.4, radius=0.38, has_capital=True)
add_sal_vindagnyr_pillar(pbm, (px0 + 3.6, py0 - 1.2, pz0 + 1.2), height=3.5, radius=0.38, has_capital=False)

# Dramatic cantilevered broken stone bridge jutting out smoothly from the rotunda (single continuous slab!)
bmesh.ops.create_cube(pbm, size=1.0,
                      matrix=Matrix.Translation((px0 + 0.5, py0 - 7.4, pz0 + 1.65))
                             @ Matrix.Rotation(0.16, 4, 'X')
                             @ Matrix.Diagonal((2.35, 6.2, 0.58, 1.0)))

# Massive cliffside stone viaduct archway spanning the front-central gorge below the rotunda
# (Directly matches the prominent dark stone bridge/archway in Dragonspine_from_Wangshu_Inn.png!)
vx, vy = -2.0, -32.5
vz = dragonspine_height(vx, vy)
add_ruin_archway(pbm, (vx, vy, vz + 0.2), yaw=0.05, span=6.8, height=5.8, broken_right=False)
# Stone retaining abutment wings of the viaduct
for side in (-1, 1):
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((vx + side * 5.2, vy, vz + 2.2))
                                 @ Matrix.Diagonal((3.2, 1.6, 7.5, 1.0)))

bmesh.ops.recalc_face_normals(pbm, faces=pbm.faces)
pm_pal = bpy.data.meshes.new("SM_EntombedCity_Palace_Mesh")
pbm.to_mesh(pm_pal); pbm.free()
po_pal = bpy.data.objects.new("SM_EntombedCity_Palace", pm_pal)
po_pal.data.materials.append(mat_clay_ruin)
po_pal.modifiers.new("Bevel", "BEVEL").width = 0.035
link_obj(po_pal)

# ==============================================================================
# 5. WYRMREST VALLEY GIANT DRAGON RIBCAGE + SPINE (眠龙谷巨龙骸骨)
# ==============================================================================
rbm = bmesh.new()
for k in range(6):
    cx0 = -21.5 - k * 1.25
    cy0 = -23.0 + k * 2.55
    zg = dragonspine_height(cx0, cy0)
    span = 11.8 - k * 0.78
    arch_h = 8.6 - k * 0.62
    # Tapered organic curved ribs on both sides (cleanly embedded into snow gorge)
    for side in (-1, 1):
        prev_ring = None
        for s in range(15):
            t = s / 14.0
            rx = cx0 + side * (span * 0.50 * (1.0 - 0.86 * (t ** 1.32)))
            ry = cy0 + t * 1.35
            rz = zg - 0.9 + math.sin(t * math.pi * 0.68) * arch_h
            # Flattened oval cross-section tapering cleanly to a sharp bone tip
            rad_x = 0.56 * (1.0 - 0.78 * (t ** 1.25))
            rad_y = rad_x * 0.62
            ring = [
                rbm.verts.new((
                    rx + rad_x * math.cos(2 * math.pi * iv / 8),
                    ry + rad_y * math.sin(2 * math.pi * iv / 8),
                    rz + rad_x * math.sin(2 * math.pi * iv / 8),
                ))
                for iv in range(8)
            ]
            if prev_ring is not None:
                for iv in range(8):
                    niv = (iv + 1) % 8
                    rbm.faces.new((prev_ring[iv], prev_ring[niv], ring[niv], ring[iv]))
            else:
                rbm.faces.new(list(reversed(ring)))
            if s == 14:
                rbm.faces.new(ring)
            prev_ring = ring

bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
rm_bone = bpy.data.meshes.new("SM_Wyrmrest_DragonRibs_Mesh")
rbm.to_mesh(rm_bone); rbm.free()
for p in rm_bone.polygons:
    p.use_smooth = True
bone_obj = bpy.data.objects.new("SM_Wyrmrest_DragonRibs", rm_bone)
bone_obj.data.materials.append(mat_clay_bone)
link_obj(bone_obj)

# ==============================================================================
# 6. STARGLOW CAVERN ENTRANCE RUIN MARKER (星荧洞窟洞口残柱)
# ==============================================================================
cvx, cvy = 21.5, -21.0
cvz = dragonspine_height(cvx, cvy)
cbm_cav = bmesh.new()
# Ruined stone archway framing the carved Starglow Cavern cliff recess
add_ruin_archway(cbm_cav, (cvx, cvy - 1.5, cvz + 0.4), yaw=-0.45, span=4.2, height=4.2, broken_right=True)
bmesh.ops.recalc_face_normals(cbm_cav, faces=cbm_cav.faces)
cm_cav = bpy.data.meshes.new("SM_Starglow_Cavern_Arch_Mesh")
cbm_cav.to_mesh(cm_cav); cbm_cav.free()
co_cav = bpy.data.objects.new("SM_Starglow_Cavern_Arch", cm_cav)
co_cav.data.materials.append(mat_clay_ruin)
link_obj(co_cav)

# ==============================================================================
# 7. ALPINE SNOW PINES ON LOWER LEDGES (Scale Cues)
# ==============================================================================
tbm = bmesh.new()
random.seed(2026)
placed = 0; attempts = 0
while placed < 85 and attempts < 1000:
    attempts += 1
    ang = random.uniform(0, 2.0 * math.pi)
    rad = random.uniform(18.0, 52.0)
    tx = SUM_X + math.cos(ang) * rad
    ty = SUM_Y + math.sin(ang) * rad * 0.90
    tz = dragonspine_height(tx, ty)
    if not (2.5 < tz < 23.0):
        continue
    dz_dx = abs(dragonspine_height(tx + 1.0, ty) - tz)
    dz_dy = abs(dragonspine_height(tx, ty + 1.0) - tz)
    if math.hypot(dz_dx, dz_dy) > 1.15:
        continue
    if math.hypot(tx - px0, ty - (py0 - 4.0)) < 11.0:
        continue
    if math.hypot(tx - cvx, ty - cvy) < 7.5:
        continue
    sc = random.uniform(0.75, 1.50)
    for z_off, r_b, h_t in [(0.65, 0.65, 1.1), (1.30, 0.50, 0.95), (1.85, 0.34, 0.85)]:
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
# 8. FLOATING CARVED SAL VINDAGNYR COLUMNS + SPIRALING FLOATING DEBRIS TRAIL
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
    co.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    co.data.materials.append(mat_clay_ruin)
    co.modifiers.new("Bevel", "BEVEL").width = 0.025
    link_obj(co)

# 5 Hero carved orbiting Sal Vindagnyr column fragments proportionally scaled to the refined Skyfrost Nail
orbit_columns = [
    ("SM_FloatingCol_1", (SUM_X + 7.6, SUM_Y - 4.8,  67.5), 2.5, 1.65, (28, -40, 22), True,  11),
    ("SM_FloatingCol_2", (SUM_X - 7.4, SUM_Y - 3.6,  71.0), 2.3, 1.50, (-34, 46, -18), True, 22),
    ("SM_FloatingCol_3", (SUM_X + 6.2, SUM_Y + 5.5,  74.5), 2.0, 1.35, (48, 28, 35),  False, 33),
    ("SM_FloatingCol_4", (SUM_X - 6.5, SUM_Y + 5.0,  65.0), 1.9, 1.25, (-25, -45, 15),False, 44),
    ("SM_FloatingCol_5", (SUM_X + 5.2, SUM_Y - 7.4,  73.0), 1.8, 1.20, (18, 52, -30), True,  55),
]
for args in orbit_columns:
    make_carved_fractured_column(*args)

# Spiraling floating rock & broken stone debris ring around the summit (refined proportional scale)
dbm = bmesh.new()
random.seed(505)
for idb in range(18):
    t_db = idb / 17.0
    ang_db = t_db * 3.8 * math.pi
    rad_db = 12.2 - t_db * 3.8 + random.uniform(-1.0, 1.0)
    z_db = 58.0 + t_db * 20.5 + random.uniform(-0.9, 0.9)
    dx = SUM_X + math.cos(ang_db) * rad_db
    dy = SUM_Y + math.sin(ang_db) * rad_db
    sc_x = random.uniform(0.45, 1.15)
    sc_y = random.uniform(0.35, 0.90)
    sc_z = random.uniform(0.25, 0.60)
    rot_m = Euler((random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5), random.uniform(0, 6.28)), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.create_icosphere(dbm, subdivisions=1, radius=1.0,
                               matrix=Matrix.Translation((dx, dy, z_db)) @ rot_m @ Matrix.Diagonal((sc_x, sc_y, sc_z, 1.0)))
bmesh.ops.recalc_face_normals(dbm, faces=dbm.faces)
dm_deb = bpy.data.meshes.new("SM_Summit_FloatingDebris_Mesh")
dbm.to_mesh(dm_deb); dbm.free()
do_deb = bpy.data.objects.new("SM_Summit_FloatingDebris", dm_deb)
do_deb.data.materials.append(mat_clay_ruin)
link_obj(do_deb)

# ==============================================================================
# 9. POSITION THE 40,778-TRI HERO SKYFROST NAIL AT TRUE IN-GAME PROPORTION
# ==============================================================================
nail_parent = bpy.data.objects.new("SkyfrostNail_Rig", None)
nail_parent.location = (SUM_X, SUM_Y, 68.5)
nail_parent.scale = (1.50, 1.50, 1.50)
link_obj(nail_parent)

for obj in nail_objs:
    obj.data.materials.clear()
    obj.data.materials.append(mat_clay_nail)
    obj.parent = nail_parent
    link_obj(obj)

# ==============================================================================
# 10. STUDIO WHITE-MODEL LIGHTING, CAMERA & SAFE SOLID VIEWPORT
# ==============================================================================
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 36
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 860
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'

world = bpy.data.worlds.new("W_WhiteModel_Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.14, 0.16, 0.20, 1.0)
bg.inputs["Strength"].default_value = 0.85

def add_sun(name, rot_deg, energy, angle_deg, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy
    ld.angle = math.radians(angle_deg)
    ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_obj(lo)

add_sun("Key_Sun",  (50, 14, -40), 3.6, 2.0, (1.0, 0.99, 0.97))
add_sun("Fill_Sun", (58, -18, 125), 0.95, 18.0, (0.86, 0.92, 1.0))

cam_data = bpy.data.cameras.new("Cam_Dragonspine_V5")
cam_data.lens = 35.0
cam_data.clip_end = 1500.0
cam_obj = bpy.data.objects.new("Cam_Dragonspine_V5", cam_data)
cam_obj.location = (-10.0, -138.0, 56.0)
cam_obj.rotation_euler = (Vector((-2.0, 0.0, 44.0)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
link_obj(cam_obj)
scene.camera = cam_obj

# Safe SOLID + Studio lighting + Cavity shading in Blender viewport (avoids EEVEE GPU crash)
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
                    space.clip_end = 1500.0

# Bake/apply all modifiers before saving so Blender 5.2 viewport orbiting is silky-smooth & never lags!
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for obj in list(col_main.objects):
    if obj.type == 'MESH' and len(obj.modifiers) > 0:
        ev = obj.evaluated_get(depsgraph)
        new_me = bpy.data.meshes.new_from_object(ev)
        old_me = obj.data
        obj.modifiers.clear()
        obj.data = new_me
        bpy.data.meshes.remove(old_me)

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

depsgraph = bpy.context.evaluated_depsgraph_get()
total_tris = 0
for obj in col_main.objects:
    if obj.type == 'MESH':
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        ev.to_mesh_clear()

print(f"V5 Authentic Dragonspine White Model saved! Pines: {placed}, Total Tris: {total_tris}")
