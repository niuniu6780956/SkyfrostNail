import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# DRAGONSPINE V6 — HIGH-FIDELITY WHITE MODEL REBUILD
# Strictly calibrated to official Genshin Impact Dragonspine_Map.png & refs:
#   +Y = North (Mondstadt / Snow-Covered Path / Wyrmrest Valley)
#   -Y = South (Starglow Cavern / SE Coastal Headland)
#   +X = East  (Entombed City Ancient Palace / Statue of The Seven / Frostbearing Tree)
#   -X = West  (Entombed City Outskirts / Liyue-Wangshu Inn side)
#
# Preserves V5 untouched. Outputs: D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene_v6.blend
# ==============================================================================

CONFIG = {
    "SEED": 202606,
    "NAIL_BLEND": r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend",
    "OUT_BLEND":  r"D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene_v6.blend",

    # Grid terrain bounds (Cartesian asymmetric massif — NO radial volcano cone!)
    "GRID_NX": 190,
    "GRID_NY": 190,
    "X_MIN": -56.0, "X_MAX": 56.0,
    "Y_MIN": -50.0, "Y_MAX": 52.0,
    "BASE_Z": -2.5,

    # Calibrated Landmark Coordinates (verified from Dragonspine_Map.png)
    "SUMMIT_PLAT":      (-6.0, -6.0, 48.0),   # Peak of Vindagnyr circular plaza
    "SUMMIT_PLAT_R":    8.2,
    "MAIN_PEAK":        ( 3.0, -1.0, 63.5),   # Highest crag E/NE of summit platform
    "SW_PEAK":          (-15.5, -11.0, 53.5), # Secondary peak SW of summit platform
    "ANCIENT_PALACE":   (10.0,  8.0),         # Entombed City - Ancient Palace (NE)
    "STATUE_SEVEN":     (16.0, 15.0),         # Statue of The Seven overlook (NE)
    "OUTSKIRTS_PLAZA":  (-34.0, -6.0),        # Entombed City - Outskirts (W)
    "OUTSKIRTS_NORTH":  (-30.0,  7.0),        # Outskirts square sunken ruin (W-NW)
    "WYRMREST_CENTER":  (-18.0, 25.0),        # Wyrmrest Valley Durin Skeleton (NW)
    "STARGLOW_CENTER":  (-4.0, -25.0),        # Starglow Cavern true 3D hollow cave (S)
    "SNOW_PATH_GATE":   (12.0, 34.0),         # Snow-Covered Path archway (NNE)
    "SNOW_PATH_BRIDGE": (12.0, 44.0),         # Mondstadt entrance stone bridge (NNE)
    "FROST_TREE":       (18.0, 25.0),         # Frostbearing Tree rock alcove (NE)

    # Skyfrost Nail Hero Calibration (preserves 40,778-tri original mesh intact)
    "NAIL_LOC":         (-6.0, -6.0, 68.5),
    "NAIL_SCALE":       1.42,
    "NAIL_ROT_DEG":     (-2.0, 3.0, 12.0),
}

random.seed(CONFIG["SEED"])

# ==============================================================================
# 0. SCENE INITIALIZATION & CLEAN COLLECTION HIERARCHY
# ==============================================================================
bpy.ops.wm.open_mainfile(filepath=CONFIG["NAIL_BLEND"])

nail_objs = []
for obj in list(bpy.data.objects):
    if obj.type == 'MESH' and obj.name.startswith("SM_Nail_"):
        nail_objs.append(obj)
    else:
        bpy.data.objects.remove(obj, do_unlink=True)

for col in list(bpy.data.collections):
    bpy.data.collections.remove(col)

scene = bpy.context.scene

COLS = {}
for cname in [
    "01_Terrain",
    "02_Rocks_Library",
    "02_Rocks_Placed",
    "03_Roads",
    "04_Ruins_Landmarks",
    "05_Durin_Bones",
    "06_Skyfrost_Nail",
    "07_Vegetation",
    "08_Cameras_Lighting",
]:
    c = bpy.data.collections.new(cname)
    scene.collection.children.link(c)
    COLS[cname] = c

# Hide master rock library collection from viewport & render (kept cleanly for reference/reuse)
vl_lib = scene.view_layers[0].layer_collection.children["02_Rocks_Library"]
vl_lib.exclude = True

def link_to(obj, col_name):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    COLS[col_name].objects.link(obj)

# Unified Neutral White-Model Clay Materials (distinct subtle values for structural readability)
def make_clay(name, rgb, rough=0.80):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    mat.diffuse_color = (*rgb, 1.0)
    return mat

MAT_SNOW   = make_clay("M_Clay_SnowTerrain", (0.87, 0.88, 0.90), 0.85)
MAT_ROCK   = make_clay("M_Clay_CliffRock",   (0.70, 0.72, 0.76), 0.82)
MAT_RUIN   = make_clay("M_Clay_AncientRuin", (0.64, 0.66, 0.70), 0.76)
MAT_PLAT   = make_clay("M_Clay_SummitPlat",  (0.75, 0.77, 0.81), 0.72)
MAT_BONE   = make_clay("M_Clay_DurinBone",   (0.92, 0.90, 0.86), 0.70)
MAT_ICE    = make_clay("M_Clay_IceCrystal",  (0.80, 0.86, 0.92), 0.45)
MAT_NAIL   = make_clay("M_Clay_SkyfrostNail",(0.95, 0.96, 0.98), 0.55)
MAT_TREE   = make_clay("M_Clay_Vegetation",  (0.60, 0.63, 0.66), 0.86)

# ==============================================================================
# 1. MATH & GEOLOGICAL TERRAIN HELPERS (ASYMMETRIC RIDGES & VALLEYS)
# ==============================================================================
def smoothstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)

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

def fbm(x, y, octaves=3):
    v = 0.0; a = 0.5; f = 1.0
    for _ in range(octaves):
        v += vnoise(x * f, y * f) * a
        f *= 2.04; a *= 0.48
    return v

def point_to_seg_dist_t(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 < 1e-8:
        return math.hypot(px - ax, py - ay), 0.0
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy)), t

def point_in_poly(x, y, poly):
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
            inside = not inside
        j = i
    return inside

def poly_edge_dist(x, y, poly):
    best = 999.0
    n = len(poly)
    for i in range(n):
        ax, ay = poly[i]
        bx, by = poly[(i + 1) % n]
        d, _ = point_to_seg_dist_t(x, y, ax, ay, bx, by)
        if d < best:
            best = d
    return best

# Irregular Asymmetric Dragonspine Outer Silhouette Polygon (traced directly from Dragonspine_Map.png!)
# Completely eliminates any round volcano / circular disk pedestal look!
MASSIF_POLYGON = [
    (-48.0,  22.0), (-42.0,  34.0), (-26.0,  40.0), ( -6.0,  44.0),
    ( 12.0,  48.0), ( 26.0,  42.0), ( 34.0,  28.0), ( 32.0,  14.0),
    ( 26.0,   4.0), ( 38.0,  -4.0), ( 44.0, -16.0), ( 36.0, -32.0),
    ( 26.0, -44.0), ( 12.0, -38.0), ( -2.0, -42.0), (-16.0, -36.0),
    (-32.0, -32.0), (-44.0, -18.0), (-50.0,  -4.0), (-46.0,  10.0),
]

# Explicit Asymmetric Mountain Ridge Spines: list of (x, y, peak_height, half_width)
RIDGE_CHAINS = [
    # 1. Central Main Peak -> East-Northeast Cliff Ridge
    [(3.0, -1.0, 62.0, 17.0), (12.0, 4.0, 40.0, 14.0), (22.0, 12.0, 30.0, 13.0), (31.0, 23.0, 31.0, 12.0)],
    # 2. Central Main Peak -> North-Northeast Spine (divides Wyrmrest Valley from Snow-Covered Path)
    [(3.0, -1.0, 59.0, 16.0), (1.0, 14.0, 43.0, 13.0), (-1.0, 29.0, 34.0, 12.0), (-4.0, 39.0, 21.0, 10.0)],
    # 3. Main Peak -> Dramatic Southeast Coastal Headland Ridge
    [(3.0, -1.0, 58.0, 16.0), (15.0, -11.0, 44.0, 15.0), (25.0, -23.0, 33.5, 14.0), (26.0, -37.0, 19.0, 10.0)],
    # 4. Southwest Guard Peak -> West Entombed City North Wall
    [(-15.5, -11.0, 53.0, 16.0), (-24.0, -1.0, 35.0, 13.0), (-33.0, 12.0, 29.0, 12.0), (-36.0, 24.0, 35.0, 13.0)],
    # 5. Southwest Guard Peak -> Southwest Shoulder Ridge (Wangshu Inn silhouette left shoulder)
    [(-15.5, -11.0, 51.0, 15.0), (-24.0, -20.0, 31.0, 13.0), (-32.0, -26.0, 22.0, 11.0)],
    # 6. Northwest Outer Flanking Ridge (West wall of Wyrmrest Valley)
    [(-36.0, 24.0, 34.5, 13.0), (-28.0, 33.0, 25.0, 11.0)],
]

# Explicit Wide, Deep Carved Valleys: list of (x, y, depth, half_width)
VALLEY_CHAINS = [
    # 1. Wyrmrest Valley (NW broad glacial canyon for Durin's Skeleton)
    [(-24.0, 36.0, 22.0, 11.5), (-18.0, 25.0, 25.0, 12.5), (-11.0, 14.0, 16.0, 10.0)],
    # 2. Snow-Covered Path (NNE Mondstadt entry valley + Frostbearing Tree hollow)
    [(12.0, 46.0, 18.0, 10.0), (12.0, 34.0, 21.0, 11.5), (16.0, 24.0, 19.0, 11.0), (19.0, 14.0, 14.0, 9.5)],
    # 3. Entombed City - Outskirts Basin (W wide stepped ruin basin)
    [(-42.0, -10.0, 16.0, 12.0), (-33.0, -6.0, 19.0, 13.0), (-26.0, 4.0, 14.0, 10.5)],
    # 4. Starglow Cavern Southern Gorge & Hollow Floor (S deep cavern throat)
    [(-4.0, -39.0, 19.0, 11.0), (-4.0, -25.0, 28.0, 12.0), (-4.0, -18.0, 21.0, 9.5)],
    # 5. East Coastal Ravine (E cliff indentation)
    [(30.0, 4.0, 16.0, 10.0), (20.0, 2.0, 12.0, 8.5)],
]

def sample_catmull_rom(pts, n_samples):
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

def raw_terrain_height(x, y):
    # Base broad asymmetric landmass envelope (respects irregular polygon border)
    d_edge = poly_edge_dist(x, y, MASSIF_POLYGON)
    edge_env = smoothstep(0.0, 11.0, d_edge)

    # Combine explicit asymmetric ridge spines using crisp smooth-max blending
    h_ridge = 5.0
    for chain in RIDGE_CHAINS:
        for i in range(len(chain) - 1):
            ax, ay, ah, aw = chain[i]
            bx, by, bh, bw = chain[i + 1]
            d, t = point_to_seg_dist_t(x, y, ax, ay, bx, by)
            w = aw + (bw - aw) * t
            pk = ah + (bh - ah) * t
            if d < w * 1.45:
                # Crisp alpine ridge profile (triangular/chiseled rather than puffy dome)
                q = max(0.0, 1.0 - d / (w * 1.45))
                contrib = pk * (q ** 1.42)
                # Smooth-max blend preserves crisp ridge crests
                k_sm = 6.5
                h_diff = max(k_sm - abs(h_ridge - contrib), 0.0) / k_sm
                h_ridge = max(h_ridge, contrib) + h_diff * h_diff * k_sm * 0.25

    # Low-frequency geological plane variation ONLY (NO melted-candle high-freq noise!)
    macro_geo = (fbm(x * 0.032 + 2.3, y * 0.032 - 1.4, octaves=3) - 0.5) * 7.0
    # Subtle stepped horizontal geological strata ledges
    strata = math.sin(h_ridge * 0.34 + fbm(x * 0.04, y * 0.04, 2) * 1.6) * 0.75 * smoothstep(10.0, 26.0, h_ridge)

    h = h_ridge + macro_geo + strata

    # Carve wide, deep asymmetric valleys
    for chain in VALLEY_CHAINS:
        for i in range(len(chain) - 1):
            ax, ay, ad, aw = chain[i]
            bx, by, bd, bw = chain[i + 1]
            d, t = point_to_seg_dist_t(x, y, ax, ay, bx, by)
            w = aw + (bw - aw) * t
            dep = ad + (bd - ad) * t
            if d < w:
                q = 1.0 - smoothstep(0.0, w, d)
                h -= dep * (q ** 1.25)

    return max(1.2, h * (0.28 + 0.72 * edge_env))

# Authentic Dragonspine Main Road Network (traced from Dragonspine_Map.png):
# 1. North Entry (Snow-Covered Path) -> Statue of The Seven -> Ancient Palace -> West-North loop -> Outskirts
ROAD_LOOP_WP = [
    ( 12.0,  45.0),  # Snow-Covered Path North Bridge
    ( 12.0,  34.0),  # Snow-Covered Path Archway
    ( 15.5,  25.0),  # Past Frostbearing Tree
    ( 15.0,  15.0),  # Statue of The Seven overlook
    (  9.5,   9.5),  # Entombed City - Ancient Palace
    ( -2.0,  13.5),  # North-central pass
    (-13.5,  17.5),  # South rim of Wyrmrest Valley
    (-24.5,  11.0),  # West ridge pass
    (-32.0,  -4.0),  # Entombed City - Outskirts
    (-22.5, -18.5),  # Southwest flank toward Starglow
    ( -9.5, -24.5),  # Starglow Cavern west approach
]
# 2. Summit Ascent Trail (spiraling cleanly from NW pass up to Peak of Vindagnyr circular platform)
ROAD_SUMMIT_WP = [
    (-13.5,  17.5),
    (-17.0,   7.5),
    (-16.5,  -3.5),
    (-11.5, -13.5),
    ( -6.0, -14.5),  # South-front approach to Peak of Vindagnyr Platform
]

def build_road_samples(wp, n_pts):
    pts = sample_catmull_rom(wp, n_pts)
    zs = [raw_terrain_height(x, y) for (x, y) in pts]
    for _ in range(10):
        nxt = list(zs)
        for i in range(1, len(zs) - 1):
            nxt[i] = 0.25 * zs[i - 1] + 0.50 * zs[i] + 0.25 * zs[i + 1]
        zs = nxt
    return [(pts[i][0], pts[i][1], zs[i] - 0.15) for i in range(len(pts))]

ROAD_LOOP_SAMPLES   = build_road_samples(ROAD_LOOP_WP, 130)
ROAD_SUMMIT_SAMPLES = build_road_samples(ROAD_SUMMIT_WP, 55)
ALL_ROAD_SAMPLES    = ROAD_LOOP_SAMPLES + ROAD_SUMMIT_SAMPLES

def nearest_road_info(x, y):
    best_d2 = 9999.0
    best_z = 0.0
    for rx, ry, rz in ALL_ROAD_SAMPLES:
        dx = x - rx; dy = y - ry
        d2 = dx * dx + dy * dy
        if d2 < best_d2:
            best_d2 = d2
            best_z = rz
    return math.sqrt(best_d2), best_z

SUM_X, SUM_Y, SUM_Z = CONFIG["SUMMIT_PLAT"]
SUM_R = CONFIG["SUMMIT_PLAT_R"]
SG_X, SG_Y = CONFIG["STARGLOW_CENTER"]

def final_terrain_height(x, y):
    h = raw_terrain_height(x, y)

    # 1. Carve smooth natural mountain roads into terrain heightfield
    d_rd, z_rd = nearest_road_info(x, y)
    if d_rd < 5.0:
        t_r = 1.0 - smoothstep(1.3, 4.8, d_rd)
        h = h * (1.0 - t_r * 0.78) + z_rd * (t_r * 0.78)

    # 2. Carve Peak of Vindagnyr recessed summit bowl (organic blend — ZERO tin-can cylinder!)
    d_sum = math.hypot(x - SUM_X, y - SUM_Y)
    if d_sum < SUM_R + 7.5:
        t_s = 1.0 - smoothstep(SUM_R - 0.2, SUM_R + 7.2, d_sum)
        target_z = SUM_Z - (2.6 if d_sum < 4.5 else 0.0)
        h = h * (1.0 - t_s) + target_z * t_s

    # 3. Flatten Starglow Cavern deep floor basin so the 3D vaulted cavern roof arches cleanly overhead
    d_sg = math.hypot((x - SG_X) / 8.5, (y - SG_Y) / 10.5)
    if d_sg < 1.35:
        t_sg = 1.0 - smoothstep(0.55, 1.35, d_sg)
        h = h * (1.0 - t_sg) + 8.5 * t_sg

    # 4. Flatten Entombed City - Outskirts circular ruin plaza basin
    ox, oy = CONFIG["OUTSKIRTS_PLAZA"]
    d_out = math.hypot(x - ox, y - oy)
    if d_out < 9.5:
        t_o = 1.0 - smoothstep(5.5, 9.5, d_out)
        h = h * (1.0 - t_o) + 14.0 * t_o

    return max(0.8, h)

# ==============================================================================
# 2. BUILD ASYMMETRIC CARTESIAN TERRAIN MESH (IRREGULAR POLYGON CROPPED BASE)
# ==============================================================================
NX, NY = CONFIG["GRID_NX"], CONFIG["GRID_NY"]
X0, X1 = CONFIG["X_MIN"], CONFIG["X_MAX"]
Y0, Y1 = CONFIG["Y_MIN"], CONFIG["Y_MAX"]

bm_t = bmesh.new()
grid_v = [[None] * NX for _ in range(NY)]
in_mask = [[False] * NX for _ in range(NY)]

for iy in range(NY):
    y = Y0 + (iy / float(NY - 1)) * (Y1 - Y0)
    for ix in range(NX):
        x = X0 + (ix / float(NX - 1)) * (X1 - X0)
        if point_in_poly(x, y, MASSIF_POLYGON):
            in_mask[iy][ix] = True
            z = final_terrain_height(x, y)
            grid_v[iy][ix] = bm_t.verts.new((x, y, z))

for iy in range(NY - 1):
    for ix in range(NX - 1):
        v00 = grid_v[iy][ix]
        v10 = grid_v[iy][ix + 1]
        v11 = grid_v[iy + 1][ix + 1]
        v01 = grid_v[iy + 1][ix]
        if v00 and v10 and v11 and v01:
            bm_t.faces.new((v00, v10, v11, v01))

# Remove any isolated verts not used by faces
for v in list(bm_t.verts):
    if len(v.link_faces) == 0:
        bm_t.verts.remove(v)

# Targeted Laplacian smoothing ONLY on carved roadbed vertices to eliminate diagonal grid锯齿
road_verts = []
for v in bm_t.verts:
    d_rd, _ = nearest_road_info(v.co.x, v.co.y)
    if d_rd < 4.5 and math.hypot(v.co.x - SUM_X, v.co.y - SUM_Y) > SUM_R + 0.5:
        road_verts.append(v)
for _ in range(4):
    nz = {}
    for v in road_verts:
        nbrs = [e.other_vert(v).co.z for e in v.link_edges]
        if nbrs:
            nz[v] = 0.45 * v.co.z + 0.55 * (sum(nbrs) / len(nbrs))
    for v, znew in nz.items():
        v.co.z = znew

# Build clean vertical geological cut-away skirt along the irregular boundary loop down to BASE_Z
bm_t.edges.ensure_lookup_table()
boundary_edges = [e for e in bm_t.edges if len(e.link_faces) == 1]
skirt_map = {}
for e in boundary_edges:
    for v in e.verts:
        if v not in skirt_map:
            skirt_map[v] = bm_t.verts.new((v.co.x, v.co.y, CONFIG["BASE_Z"]))

for e in boundary_edges:
    v1, v2 = e.verts
    # Orient face outward consistently with adjacent top face
    f_adj = e.link_faces[0]
    verts_f = list(f_adj.verts)
    i1 = verts_f.index(v1)
    i2 = verts_f.index(v2)
    if (i1 + 1) % len(verts_f) == i2:
        bm_t.faces.new((v2, v1, skirt_map[v1], skirt_map[v2]))
    else:
        bm_t.faces.new((v1, v2, skirt_map[v2], skirt_map[v1]))

# Cap the bottom cleanly using a center anchor fan so the diorama is 100% solid/watertight
v_bot_center = bm_t.verts.new((0.0, 0.0, CONFIG["BASE_Z"]))
for e in boundary_edges:
    v1, v2 = e.verts
    f_adj = e.link_faces[0]
    verts_f = list(f_adj.verts)
    i1 = verts_f.index(v1)
    i2 = verts_f.index(v2)
    if (i1 + 1) % len(verts_f) == i2:
        bm_t.faces.new((v_bot_center, skirt_map[v1], skirt_map[v2]))
    else:
        bm_t.faces.new((v_bot_center, skirt_map[v2], skirt_map[v1]))

bmesh.ops.recalc_face_normals(bm_t, faces=bm_t.faces)
mesh_ter = bpy.data.meshes.new("SM_Dragonspine_Terrain_Mesh")
bm_t.to_mesh(mesh_ter)
bm_t.free()
for p in mesh_ter.polygons:
    p.use_smooth = True

obj_ter = bpy.data.objects.new("SM_Dragonspine_Terrain", mesh_ter)
obj_ter.data.materials.append(MAT_SNOW)

# Subtle low-amplitude Voronoi rock facet displacement ONLY on steep cliff slopes (NO melted-candle folds!)
vg_rock = obj_ter.vertex_groups.new(name="Terrain_CliffSubtle")
for v in mesh_ter.vertices:
    w_bot = smoothstep(CONFIG["BASE_Z"] + 1.5, 4.5, v.co.z)
    w_sum = smoothstep(SUM_R, SUM_R + 3.0, math.hypot(v.co.x - SUM_X, v.co.y - SUM_Y))
    d_rd, _ = nearest_road_info(v.co.x, v.co.y)
    w_rd = smoothstep(1.5, 4.2, d_rd)
    w_sg = smoothstep(7.5, 11.5, math.hypot(v.co.x - SG_X, v.co.y - SG_Y))
    w = w_bot * w_sum * w_rd * w_sg
    if w > 0.001:
        vg_rock.add([v.index], w, 'REPLACE')

tex_v = bpy.data.textures.new("T_V6_SubtleVoronoi", type='VORONOI')
tex_v.noise_scale = 8.5
tex_v.distance_metric = 'DISTANCE'
tex_v.weight_1 = -1.0; tex_v.weight_2 = 1.0
mod_d = obj_ter.modifiers.new("SubtleRockFacet", "DISPLACE")
mod_d.texture = tex_v
mod_d.texture_coords = 'OBJECT'
mod_d.direction = 'NORMAL'
mod_d.strength = 0.85  # Low-amplitude subtle secondary detail ONLY!
mod_d.mid_level = 0.35
mod_d.vertex_group = "Terrain_CliffSubtle"

mod_es = obj_ter.modifiers.new("CrispPlanes", "EDGE_SPLIT")
mod_es.split_angle = math.radians(38.0)
link_to(obj_ter, "01_Terrain")

# ==============================================================================
# 3. MODULAR GENSHIN-STYLE ROCK ASSET LIBRARY (13 DISTINCT GEOLOGICAL MODULES)
#    Built via planar bisection (flat chiseled stylized granite planes, zero blobby spheres!)
# ==============================================================================
def make_chiseled_rock_mesh(name, base_dims, cut_planes, bevel_w=0.04, seed=1):
    """Create a stylized Genshin-style planar-faceted rock module by bisecting a base prism."""
    rng = random.Random(seed)
    rb = bmesh.new()
    bmesh.ops.create_cube(rb, size=2.0, matrix=Matrix.Diagonal((*base_dims, 1.0)))
    # Subdivide slightly once so bisect cuts produce rich polygonal rock facets
    bmesh.ops.subdivide_edges(rb, edges=rb.edges, cuts=1, use_grid_fill=True)
    for plane_co, plane_no in cut_planes:
        n_v = Vector(plane_no).normalized()
        geom = list(rb.verts) + list(rb.edges) + list(rb.faces)
        bmesh.ops.bisect_plane(rb, geom=geom, plane_co=Vector(plane_co), plane_no=n_v,
                               clear_outer=True, clear_inner=False)
        # Fill any open boundary created by bisect
        b_edges = [e for e in rb.edges if len(e.link_faces) == 1]
        if b_edges:
            bmesh.ops.contextual_create(rb, geom=b_edges)
    # Subtle deterministic vertex jitter along planes for natural hand-sculpted rock feel
    for v in rb.verts:
        v.co.x += rng.uniform(-0.04, 0.04) * base_dims[0]
        v.co.y += rng.uniform(-0.04, 0.04) * base_dims[1]
        v.co.z += rng.uniform(-0.03, 0.03) * base_dims[2]
    bmesh.ops.recalc_face_normals(rb, faces=rb.faces)
    if bevel_w > 0:
        bmesh.ops.bevel(rb, geom=list(rb.edges), offset=bevel_w, segments=1, affect='EDGES', clamp_overlap=True)
    bmesh.ops.recalc_face_normals(rb, faces=rb.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    rb.to_mesh(me)
    rb.free()
    # Flat-shaded crisp rock facets!
    for p in me.polygons:
        p.use_smooth = False
    me.materials.append(MAT_ROCK)
    return me

ROCK_DEFS = {
    # 1. Giant Cliff A — tall sheer planar vertical granite slab
    "MOD_Rock_GiantCliff_A": ((3.2, 2.2, 6.5), [
        ((1.8, 0.0, 2.5), (0.85, 0.2, 0.35)), ((-1.9, 0.4, 3.0), (-0.8, 0.25, 0.4)),
        ((0.0, 1.4, 3.2), (0.1, 0.9, 0.35)),  ((0.2, -1.5, 2.0), (0.15, -0.85, 0.3)),
        ((0.0, 0.0, 5.4), (0.35, -0.25, 0.9)),
    ], 0.08, 101),
    # 2. Giant Cliff B — slanted stepped monumental cliff wall
    "MOD_Rock_GiantCliff_B": ((4.0, 2.6, 5.8), [
        ((2.2, 0.0, 1.5), (0.9, -0.1, 0.45)), ((-2.3, 0.0, 2.5), (-0.85, 0.15, 0.5)),
        ((0.0, 1.6, 2.8), (-0.2, 0.85, 0.45)),((0.0, -1.7, 1.8), (0.1, -0.9, 0.35)),
        ((0.5, 0.2, 4.6), (-0.45, 0.2, 0.85)),
    ], 0.08, 102),
    # 3. Wedge Rock A — sharp asymmetric triangular alpine wedge (iconic Genshin rock!)
    "MOD_Rock_Wedge_A": ((3.0, 2.4, 5.0), [
        ((0.9, 0.0, 1.2), (0.85, 0.15, 0.55)), ((-1.4, 0.2, 1.6), (-0.75, 0.1, 0.65)),
        ((0.0, 1.2, 1.4), (0.05, 0.8, 0.6)),   ((0.0, -1.4, 1.8), (-0.1, -0.85, 0.5)),
    ], 0.06, 103),
    # 4. Wedge Rock B — low broad tilted wedge buttress
    "MOD_Rock_Wedge_B": ((4.2, 3.0, 3.2), [
        ((1.6, 0.0, 0.8), (0.65, 0.1, 0.75)), ((-2.2, 0.3, 1.2), (-0.8, 0.2, 0.55)),
        ((0.0, 1.7, 1.1), (0.1, 0.75, 0.65)), ((0.0, -1.8, 0.9), (-0.15, -0.8, 0.55)),
    ], 0.07, 104),
    # 5. Stepped Strata A — horizontal layered snow-shelf granite block
    "MOD_Rock_SteppedStrata_A": ((4.4, 3.2, 2.8), [
        ((2.5, 0.0, 1.2), (0.9, 0.1, 0.4)),  ((-2.4, 0.0, 1.0), (-0.88, -0.15, 0.42)),
        ((0.0, 1.9, 1.3), (0.05, 0.92, 0.35)),((0.0, -1.9, 1.1), (-0.05, -0.9, 0.4)),
        ((0.0, 0.0, 2.1), (0.08, -0.06, 0.99)),
    ], 0.06, 105),
    # 6. Stepped Strata B — diagonally tilted sedimentary strata slab
    "MOD_Rock_SteppedStrata_B": ((4.6, 2.8, 3.4), [
        ((0.0, 0.0, 1.8), (0.38, -0.15, 0.91)), ((2.4, 0.0, 0.6), (0.85, 0.25, 0.45)),
        ((-2.5, 0.2, 1.4), (-0.9, -0.1, 0.4)),  ((0.0, 1.7, 1.0), (0.15, 0.88, 0.42)),
    ], 0.06, 106),
    # 7. Sharp Ridge A — razor-crested alpine arête fin
    "MOD_Rock_SharpRidge_A": ((5.0, 1.8, 5.2), [
        ((0.0, 0.55, 1.4), (0.0, 0.85, 0.52)), ((0.0, -0.55, 1.4), (0.0, -0.85, 0.52)),
        ((2.8, 0.0, 1.8), (0.8, 0.0, 0.6)),    ((-2.8, 0.0, 1.6), (-0.78, 0.0, 0.62)),
    ], 0.05, 107),
    # 8. Sharp Ridge B — twin-faceted jagged summit crest
    "MOD_Rock_SharpRidge_B": ((3.6, 2.2, 6.0), [
        ((1.2, 0.0, 2.0), (0.88, 0.2, 0.42)),  ((-1.3, 0.1, 2.2), (-0.85, -0.15, 0.5)),
        ((0.0, 1.0, 1.8), (0.1, 0.88, 0.46)),  ((0.0, -1.0, 1.9), (-0.1, -0.85, 0.5)),
    ], 0.05, 108),
    # 9. Overhang Cliff A — dramatic cantilevered cliff overhang
    "MOD_Rock_OverhangCliff_A": ((3.8, 3.4, 4.6), [
        ((0.0, -0.8, -1.2), (0.0, -0.65, -0.76)),  # Undercut overhang belly!
        ((2.2, 0.0, 1.6), (0.85, 0.15, 0.45)), ((-2.2, 0.0, 1.8), (-0.85, -0.15, 0.45)),
        ((0.0, 0.0, 3.6), (0.12, 0.22, 0.96)),
    ], 0.07, 109),
    # 10. Fractured Slab A — cracked angular flat rock plate
    "MOD_Rock_FracturedSlab_A": ((4.2, 3.4, 1.3), [
        ((2.4, 0.5, 0.0), (0.88, 0.45, 0.15)), ((-2.3, -0.4, 0.0), (-0.9, -0.35, 0.2)),
        ((0.0, 2.0, 0.0), (-0.2, 0.95, 0.2)),  ((0.0, -2.0, 0.0), (0.25, -0.94, 0.2)),
        ((0.0, 0.0, 0.95), (0.08, 0.06, 0.99)),
    ], 0.04, 110),
    # 11. Massive Block A — chunky faceted granite boulder
    "MOD_Rock_MassiveBlock_A": ((3.2, 3.0, 3.0), [
        ((1.8, 0.5, 1.0), (0.8, 0.35, 0.45)),  ((-1.9, -0.4, 0.8), (-0.82, -0.3, 0.48)),
        ((0.2, 1.8, 1.1), (0.2, 0.82, 0.52)),  ((-0.3, -1.7, 1.2), (-0.25, -0.8, 0.54)),
        ((0.0, 0.0, 2.3), (0.15, -0.12, 0.98)),
    ], 0.06, 111),
    # 12. Irregular Debris A — sharp angular talus scree rock
    "MOD_Rock_IrregularDebris_A": ((1.8, 1.4, 1.3), [
        ((0.9, 0.2, 0.4), (0.82, 0.3, 0.48)), ((-0.9, -0.3, 0.3), (-0.85, -0.35, 0.4)),
        ((0.1, 0.8, 0.5), (0.2, 0.8, 0.56)),  ((0.0, -0.8, 0.4), (-0.15, -0.85, 0.5)),
    ], 0.03, 112),
    # 13. Cavern Arch Rock A — massive curved overhanging cavern brow block
    "MOD_Rock_CavernArch_A": ((5.2, 3.6, 3.8), [
        ((0.0, 0.0, -1.3), (0.0, 0.15, -0.98)), ((0.0, 0.0, 2.9), (0.12, -0.18, 0.97)),
        ((3.2, 0.0, 1.0), (0.85, 0.1, 0.5)),    ((-3.2, 0.0, 1.0), (-0.85, -0.1, 0.5)),
    ], 0.08, 113),
}

ROCK_MESHES = {}
for idx_m, (rname, (dims, planes, bw, sd)) in enumerate(ROCK_DEFS.items()):
    me = make_chiseled_rock_mesh(rname, dims, planes, bw, sd)
    ROCK_MESHES[rname] = me
    # Archive clean master template object inside 02_Rocks_Library
    o_lib = bpy.data.objects.new(rname, me)
    o_lib.location = (-60.0 + idx_m * 10.0, 75.0, 0.0)
    link_to(o_lib, "02_Rocks_Library")

rock_counter = 0
def place_rock(mod_name, loc, scale=(1.0, 1.0, 1.0), rot_deg=(0.0, 0.0, 0.0), col="02_Rocks_Placed"):
    global rock_counter
    rock_counter += 1
    o = bpy.data.objects.new(f"Rock_{rock_counter:03d}_{mod_name.replace('MOD_Rock_', '')}", ROCK_MESHES[mod_name])
    o.location = loc
    o.scale = scale
    o.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_to(o, col)
    return o

# ==============================================================================
# 4. KITBASH GEOLOGICAL ROCK STRUCTURE ONTO THE ASYMMETRIC MASSIF
#    Creates bold Genshin Impact angular granite cliffs, crags, strata & overhangs!
# ==============================================================================
rng_r = random.Random(CONFIG["SEED"] + 10)

# 4A) Monumental Summit Crags framing the Peak of Vindagnyr (crisp layered proportion, keeps platform open!)
summit_rock_specs = [
    # Highest Main Peak East-Northeast Crag (+3, -1)
    ("MOD_Rock_SharpRidge_B",   ( 5.0,  0.0, 56.5), (1.75, 1.65, 1.95), ( 6, -12,  25)),
    ("MOD_Rock_GiantCliff_A",   ( 8.2,  3.2, 50.5), (1.65, 1.55, 1.85), (-5, -14, -15)),
    ("MOD_Rock_Wedge_A",        ( 2.8,  6.2, 50.5), (1.65, 1.50, 1.75), ( 8,  10,  60)),
    ("MOD_Rock_GiantCliff_B",   ( 9.5, -5.8, 47.0), (1.70, 1.55, 1.75), ( 4, -16, -42)),
    ("MOD_Rock_OverhangCliff_A",( 6.2, -8.8, 44.5), (1.55, 1.45, 1.55), (-8,  -6, -70)),
    # Southwest Guard Peak (-15.5, -11) — kept cleanly outside the summit platform rim!
    ("MOD_Rock_SharpRidge_B",   (-17.0,-12.5, 48.0), (1.65, 1.55, 1.70), (-6,  14,  38)),
    ("MOD_Rock_Wedge_A",        (-19.5, -7.5, 43.5), (1.55, 1.45, 1.60), ( 5,  16,  15)),
    ("MOD_Rock_GiantCliff_A",   (-14.0,-16.8, 42.5), (1.50, 1.40, 1.60), (-8,  10, -28)),
    # North-West Rim Crags cradling summit platform
    ("MOD_Rock_Wedge_B",        (-12.8,  4.2, 44.5), (1.45, 1.35, 1.40), ( 6,  12, 110)),
    ("MOD_Rock_SteppedStrata_B",( -2.5,  7.5, 45.5), (1.45, 1.35, 1.35), (-4,  -8,  80)),
]
for args in summit_rock_specs:
    place_rock(*args)

# 4B) Major Asymmetric Ridge Spine Cliffs & Stepped Strata Buttresses
ridge_modules = [
    "MOD_Rock_GiantCliff_A", "MOD_Rock_GiantCliff_B", "MOD_Rock_Wedge_A",
    "MOD_Rock_Wedge_B", "MOD_Rock_SteppedStrata_A", "MOD_Rock_SteppedStrata_B",
    "MOD_Rock_SharpRidge_A", "MOD_Rock_OverhangCliff_A", "MOD_Rock_MassiveBlock_A",
]
for c_idx, chain in enumerate(RIDGE_CHAINS):
    for i in range(len(chain) - 1):
        ax, ay, ah, aw = chain[i]
        bx, by, bh, bw = chain[i + 1]
        seg_ang = math.degrees(math.atan2(by - ay, bx - ax))
        for step in (0.30, 0.70):
            rx = ax + (bx - ax) * step + rng_r.uniform(-2.2, 2.2)
            ry = ay + (by - ay) * step + rng_r.uniform(-2.2, 2.2)
            if not point_in_poly(rx, ry, MASSIF_POLYGON):
                continue
            if math.hypot(rx - SUM_X, ry - SUM_Y) < SUM_R + 5.0:
                continue
            # Keep Wyrmrest Valley Durin skeleton & Ancient Palace clearly open!
            if math.hypot(rx - (-18.0), ry - 25.0) < 11.5:
                continue
            d_rd, _ = nearest_road_info(rx, ry)
            if d_rd < 4.5:
                continue
            rz = final_terrain_height(rx, ry)
            if rz < 8.0:
                continue
            mname = ridge_modules[(c_idx * 5 + i * 2 + int(step * 10)) % len(ridge_modules)]
            sc = rng_r.uniform(1.05, 1.65)
            place_rock(mname, (rx, ry, rz - 1.6), (sc, sc * rng_r.uniform(0.85, 1.15), sc * rng_r.uniform(0.95, 1.25)),
                       (rng_r.uniform(-10, 10), rng_r.uniform(-12, 12), seg_ang + rng_r.uniform(-35, 35)))

# 4C) Deep Valley Flanking Cliff Walls (Wyrmrest Valley, Snow-Covered Path, SE Coastal Headland)
valley_flank_specs = [
    # Wyrmrest Valley dramatic rocky walls (framing Durin's ribcage cleanly without blocking it!)
    ("MOD_Rock_GiantCliff_B",   (-34.0, 26.0, 25.5), (1.70, 1.50, 1.85), ( 5,  14,  18)),
    ("MOD_Rock_Wedge_A",        (-38.0, 21.0, 27.5), (1.65, 1.45, 1.75), (-6,  12, -22)),
    ("MOD_Rock_OverhangCliff_A",(-30.0, 32.5, 19.5), (1.50, 1.40, 1.45), ( 4,  10,  42)),
    ("MOD_Rock_GiantCliff_A",   ( -3.5, 32.0, 25.5), (1.65, 1.45, 1.80), (-5, -12, 155)),
    ("MOD_Rock_SharpRidge_A",   ( -0.5, 24.5, 30.5), (1.55, 1.35, 1.65), ( 4, -10, 120)),
    # Snow-Covered Path East Cliff Wall
    ("MOD_Rock_GiantCliff_B",   ( 29.0, 26.0, 22.5), (1.65, 1.45, 1.75), (-4, -14, -75)),
    ("MOD_Rock_SteppedStrata_A",( 25.5, 34.5, 17.0), (1.50, 1.35, 1.45), ( 3,  -8, -50)),
    # Southeast Coastal Headland Jagged Sea Cliffs
    ("MOD_Rock_SharpRidge_B",   ( 25.5,-24.5, 27.0), (1.65, 1.50, 1.75), (-6, -12, -40)),
    ("MOD_Rock_Wedge_A",        ( 31.5,-18.0, 20.5), (1.55, 1.45, 1.65), ( 5, -15, -18)),
    ("MOD_Rock_OverhangCliff_A",( 26.5,-34.5, 15.0), (1.45, 1.35, 1.45), (-6,  -8, -65)),
    # Southwest Shoulder Cliffs (Wangshu Inn & Mingyun Village silhouette!)
    ("MOD_Rock_Wedge_A",        (-28.5,-25.5, 20.5), (1.60, 1.45, 1.65), ( 4,  14,  30)),
    ("MOD_Rock_SteppedStrata_B",(-36.5,-19.5, 15.0), (1.45, 1.35, 1.40), (-5,  10,  55)),
    ("MOD_Rock_MassiveBlock_A", (-40.5,  6.5, 15.5), (1.45, 1.35, 1.40), ( 5,   8,  12)),
]
for args in valley_flank_specs:
    place_rock(*args)

# 4D) Fractured Base Perimeter Cliff Skirt Rocks (completely destroys any smooth pancake base!)
for i_p in range(len(MASSIF_POLYGON)):
    ax, ay = MASSIF_POLYGON[i_p]
    bx, by = MASSIF_POLYGON[(i_p + 1) % len(MASSIF_POLYGON)]
    mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
    # Slightly inset onto the mountain foot
    ix, iy = mx * 0.93, my * 0.93
    iz = final_terrain_height(ix, iy)
    ang_p = math.degrees(math.atan2(by - ay, bx - ax))
    m_pick = ("MOD_Rock_FracturedSlab_A", "MOD_Rock_Wedge_B", "MOD_Rock_MassiveBlock_A", "MOD_Rock_SteppedStrata_A")[i_p % 4]
    sc = rng_r.uniform(1.3, 2.0)
    place_rock(m_pick, (ix, iy, iz - 1.6), (sc * 1.15, sc * 0.9, sc * 0.85),
               (rng_r.uniform(-6, 6), rng_r.uniform(-8, 8), ang_p + rng_r.uniform(-18, 18)))

# ==============================================================================
# 5. ARCHITECTURAL HELPERS (SAL VINDAGNYR COLUMNS & ARCHWAYS)
# ==============================================================================
def add_sal_vindagnyr_pillar(bm_o, loc, height, radius=0.42, has_capital=True, tilt=(0, 0, 0)):
    rot_m = Euler(tilt, 'XYZ').to_matrix().to_4x4()
    base_m = Matrix.Translation(loc) @ rot_m
    bmesh.ops.create_cube(bm_o, size=1.0,
                          matrix=base_m @ Matrix.Translation((0, 0, -1.4)) @ Matrix.Diagonal((radius * 3.0, radius * 3.0, 3.2, 1.0)))
    bmesh.ops.create_cube(bm_o, size=1.0,
                          matrix=base_m @ Matrix.Translation((0, 0, 0.30)) @ Matrix.Diagonal((radius * 2.5, radius * 2.5, 0.36, 1.0)))
    bmesh.ops.create_cone(bm_o, cap_ends=True, segments=8, radius1=radius * 1.02, radius2=radius * 0.92, depth=height,
                          matrix=base_m @ Matrix.Translation((0, 0, 0.45 + height * 0.5)))
    bmesh.ops.create_cone(bm_o, cap_ends=True, segments=8, radius1=radius * 1.16, radius2=radius * 1.16, depth=0.22,
                          matrix=base_m @ Matrix.Translation((0, 0, 0.45 + height * 0.52)))
    if has_capital:
        tz = 0.45 + height
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=base_m @ Matrix.Translation((0, 0, tz + 0.16)) @ Matrix.Diagonal((radius * 2.4, radius * 2.4, 0.30, 1.0)))
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=base_m @ Matrix.Translation((0, 0, tz + 0.44)) @ Matrix.Diagonal((radius * 2.9, radius * 2.9, 0.28, 1.0)))

def add_ruin_archway(bm_o, loc, yaw, span=3.4, height=3.8, broken_right=False):
    m = Matrix.Translation(loc) @ Matrix.Rotation(yaw, 4, 'Z')
    for side in (-1, 1):
        hp = height * (0.72 if (broken_right and side == 1) else 1.0)
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=m @ Matrix.Translation((side * span * 0.5, 0, hp * 0.5 - 1.7))
                                     @ Matrix.Diagonal((0.88, 0.92, hp + 3.4, 1.0)))
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=m @ Matrix.Translation((side * span * 0.5, 0, hp + 0.18))
                                     @ Matrix.Diagonal((1.18, 1.18, 0.32, 1.0)))
    if not broken_right:
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=m @ Matrix.Translation((0, 0, height + 0.55))
                                     @ Matrix.Diagonal((span + 1.6, 1.15, 0.62, 1.0)))
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=m @ Matrix.Translation((0, 0, height + 1.00))
                                     @ Matrix.Diagonal((span + 2.0, 1.32, 0.32, 1.0)))
    else:
        bmesh.ops.create_cube(bm_o, size=1.0,
                              matrix=m @ Matrix.Translation((-span * 0.18, 0, height + 0.52))
                                     @ Matrix.Rotation(-0.08, 4, 'Y')
                                     @ Matrix.Diagonal((span * 0.72, 1.1, 0.58, 1.0)))

def finalize_mesh(bm_o, name, mat, col_name, bevel_w=0.03, smooth=False):
    bmesh.ops.recalc_face_normals(bm_o, faces=bm_o.faces)
    me = bpy.data.meshes.new(name + "_Mesh")
    bm_o.to_mesh(me)
    bm_o.free()
    for p in me.polygons:
        p.use_smooth = smooth
    ob = bpy.data.objects.new(name, me)
    ob.data.materials.append(mat)
    if bevel_w > 0:
        ob.modifiers.new("Bevel", "BEVEL").width = bevel_w
    link_to(ob, col_name)
    return ob

# ==============================================================================
# 6. RECONSTRUCT ALL AUTHENTIC DRAGONSPINE LANDMARKS (04_Ruins_Landmarks)
# ==============================================================================

# 6A) PEAK OF VINDAGNYR — Recessed Hollow Circular Summit Platform (-6, -6, Z=48.0)
sbm = bmesh.new()
N_R = 32
r_in, r_out_t, r_out_b = 4.0, 8.2, 9.1
z_t, z_p, z_b = SUM_Z + 0.12, SUM_Z - 1.55, SUM_Z - 4.8
rin_t  = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_R)*r_in,    SUM_Y + math.sin(2*math.pi*k/N_R)*r_in,    z_t)) for k in range(N_R)]
rout_t = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_R)*r_out_t, SUM_Y + math.sin(2*math.pi*k/N_R)*r_out_t, z_t)) for k in range(N_R)]
rout_b = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_R)*r_out_b, SUM_Y + math.sin(2*math.pi*k/N_R)*r_out_b, z_b)) for k in range(N_R)]
rin_p  = [sbm.verts.new((SUM_X + math.cos(2*math.pi*k/N_R)*r_in,    SUM_Y + math.sin(2*math.pi*k/N_R)*r_in,    z_p)) for k in range(N_R)]
for k in range(N_R):
    nk = (k + 1) % N_R
    sbm.faces.new((rin_t[k], rout_t[k], rout_t[nk], rin_t[nk]))
    sbm.faces.new((rout_t[k], rout_b[k], rout_b[nk], rout_t[nk]))
    sbm.faces.new((rin_p[k], rin_t[k], rin_t[nk], rin_p[nk]))
sbm.faces.new(rin_p)

# Center medallion ring & sunken Domain Gate + descending grand staircase
bmesh.ops.create_cone(sbm, cap_ends=True, segments=24, radius1=2.5, radius2=2.35, depth=0.22,
                      matrix=Matrix.Translation((SUM_X, SUM_Y, z_p + 0.11)))
for st in range(6):
    sy = SUM_Y - 4.2 + st * 0.36
    sz = z_t - st * 0.27
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((SUM_X, sy, sz - 0.55)) @ Matrix.Diagonal((2.2, 0.42, 1.15, 1.0)))

# Peak of Vindagnyr Domain Gate (recessed pointed portal + stepped pilasters)
gy, gz = SUM_Y + 3.1, z_p
bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((SUM_X, gy, gz + 0.25)) @ Matrix.Diagonal((3.8, 1.2, 0.5, 1.0)))
for side in (-1, 1):
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((SUM_X + side * 1.35, gy, gz + 2.3)) @ Matrix.Diagonal((0.85, 1.05, 4.1, 1.0)))
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((SUM_X + side * 1.35, gy, gz + 4.5)) @ Matrix.Diagonal((1.05, 1.25, 0.30, 1.0)))
bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((SUM_X, gy + 0.28, gz + 2.2)) @ Matrix.Diagonal((2.1, 0.45, 3.7, 1.0)))
bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((SUM_X, gy, gz + 4.3)) @ Matrix.Diagonal((3.8, 1.10, 0.65, 1.0)))
bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((SUM_X, gy, gz + 4.88)) @ Matrix.Diagonal((2.8, 0.90, 0.52, 1.0)))

# Outer broken parapet blocks + 8 Sal Vindagnyr columns + 2 perimeter archways + 4 brazier pedestals
rng_p = random.Random(CONFIG["SEED"] + 20)
for k in range(20):
    a0 = (k / 20.0) * 2.0 * math.pi
    if k in (4, 11, 14, 15, 16):
        continue
    bh = rng_p.uniform(0.55, 1.05)
    bmesh.ops.create_cube(sbm, size=1.0,
                          matrix=Matrix.Translation((SUM_X + math.cos(a0)*7.7, SUM_Y + math.sin(a0)*7.7, z_t + bh*0.5))
                                 @ Matrix.Rotation(a0, 4, 'Z') @ Matrix.Diagonal((0.82, 1.85, bh, 1.0)))

for ang_p, ph, hc, tlt in [
    (-0.25, 3.8, True, (0.02, 0, 0)),  (0.35, 2.6, False, (0, -0.05, 0)),
    ( 0.95, 4.5, True, (0, 0.03, 0)),  (1.75, 3.3, False, (0.04, 0, 0)),
    ( 2.45, 4.8, True, (-0.03, 0.02, 0)), (3.15, 2.9, False, (0, 0.06, 0)),
    (-2.25, 4.1, True, (0.03, -0.02, 0)), (-1.05, 2.4, False, (-0.05, 0, 0)),
]:
    add_sal_vindagnyr_pillar(sbm, (SUM_X + math.cos(ang_p)*6.8, SUM_Y + math.sin(ang_p)*6.8, z_t), ph, 0.36, hc, tlt)

add_ruin_archway(sbm, (SUM_X - 6.1, SUM_Y - 2.4, z_t), yaw=0.42, span=2.7, height=3.3, broken_right=False)
add_ruin_archway(sbm, (SUM_X + 6.0, SUM_Y - 2.0, z_t), yaw=-0.35, span=2.8, height=3.2, broken_right=True)
for kb in range(4):
    ab = kb * math.pi * 0.5 + 0.45
    bx, by = SUM_X + math.cos(ab)*4.9, SUM_Y + math.sin(ab)*4.9
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((bx, by, z_t + 0.42)) @ Matrix.Diagonal((0.72, 0.72, 0.78, 1.0)))
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Translation((bx, by, z_t + 0.88)) @ Matrix.Diagonal((0.88, 0.88, 0.22, 1.0)))

finalize_mesh(sbm, "LM_PeakOfVindagnyr_Platform", MAT_PLAT, "04_Ruins_Landmarks", bevel_w=0.03)

# 6B) ENTOMBED CITY — ANCIENT PALACE (NE slope: +10, +8)
#     Concentric circular stone rotunda + curved battlements + cantilevered broken bridge + viaduct arch
pbm = bmesh.new()
apx, apy = CONFIG["ANCIENT_PALACE"]
apz = final_terrain_height(apx, apy) + 0.5
bmesh.ops.create_cone(pbm, cap_ends=True, segments=24, radius1=6.2, radius2=5.5, depth=9.0,
                      matrix=Matrix.Translation((apx, apy, apz - 4.1)))
bmesh.ops.create_cone(pbm, cap_ends=True, segments=24, radius1=5.0, radius2=4.7, depth=1.0,
                      matrix=Matrix.Translation((apx, apy, apz + 0.7)))
for k in range(13):
    ar = 1.0 + (k / 12.0) * 3.8
    if k in (4, 9):
        continue
    wh = 2.4 + 0.9 * math.sin(k * 1.4)
    bmesh.ops.create_cube(pbm, size=1.0,
                          matrix=Matrix.Translation((apx + math.cos(ar)*4.4, apy + math.sin(ar)*4.4, apz + 1.0 + wh*0.5))
                                 @ Matrix.Rotation(ar, 4, 'Z') @ Matrix.Diagonal((0.82, 1.65, wh, 1.0)))
add_sal_vindagnyr_pillar(pbm, (apx - 3.2, apy + 1.5, apz + 1.1), 4.2, 0.36, True)
add_sal_vindagnyr_pillar(pbm, (apx + 2.8, apy - 2.2, apz + 1.1), 3.4, 0.36, False)
# Cantilevered broken stone bridge jutting NE outward (matches Entombed_City_Ancient_Palace.png!)
bmesh.ops.create_cube(pbm, size=1.0,
                      matrix=Matrix.Translation((apx + 4.8, apy + 4.2, apz + 1.55))
                             @ Matrix.Rotation(math.radians(40), 4, 'Z')
                             @ Matrix.Rotation(math.radians(-10), 4, 'Y')
                             @ Matrix.Diagonal((6.4, 2.2, 0.55, 1.0)))
finalize_mesh(pbm, "LM_EntombedCity_AncientPalace", MAT_RUIN, "04_Ruins_Landmarks", bevel_w=0.03)

# 6C) STATUE OF THE SEVEN (NE cliffside promontory: +16, +15)
stbm = bmesh.new()
stx, sty = CONFIG["STATUE_SEVEN"]
stz = final_terrain_height(stx, sty) + 0.6
bmesh.ops.create_cone(stbm, cap_ends=True, segments=16, radius1=3.2, radius2=2.8, depth=6.5,
                      matrix=Matrix.Translation((stx, sty, stz - 3.0)))
bmesh.ops.create_cone(stbm, cap_ends=True, segments=12, radius1=1.45, radius2=1.15, depth=0.85,
                      matrix=Matrix.Translation((stx, sty, stz + 0.65)))
# Stylized Statue of The Seven hooded silhouette + raised arms
bmesh.ops.create_cone(stbm, cap_ends=True, segments=8, radius1=0.68, radius2=0.32, depth=2.6,
                      matrix=Matrix.Translation((stx, sty, stz + 2.3)))
bmesh.ops.create_icosphere(stbm, subdivisions=2, radius=0.45,
                           matrix=Matrix.Translation((stx, sty, stz + 3.8)))
finalize_mesh(stbm, "LM_StatueOfTheSeven", MAT_PLAT, "04_Ruins_Landmarks", bevel_w=0.02)

# 6D) ENTOMBED CITY — OUTSKIRTS (W circular amphitheater plaza -34,-6 + N square sunken ruin -30,+7)
obm = bmesh.new()
ox, oy = CONFIG["OUTSKIRTS_PLAZA"]
oz = final_terrain_height(ox, oy)
bmesh.ops.create_cone(obm, cap_ends=True, segments=24, radius1=7.2, radius2=6.8, depth=4.5,
                      matrix=Matrix.Translation((ox, oy, oz - 2.1)))
# Heavy broken perimeter masonry walls (matches Entombed_City_-_Outskirts.png!)
for k in range(16):
    if k in (1, 2, 7, 12, 13):
        continue
    a0 = (k / 16.0) * 2.0 * math.pi
    wh = 2.5 + 1.8 * abs(math.sin(k * 1.1))
    bmesh.ops.create_cube(obm, size=1.0,
                          matrix=Matrix.Translation((ox + math.cos(a0)*6.3, oy + math.sin(a0)*6.3, oz + wh*0.5))
                                 @ Matrix.Rotation(a0, 4, 'Z') @ Matrix.Diagonal((1.15, 2.2, wh, 1.0)))
add_ruin_archway(obm, (ox + 5.8, oy + 2.0, oz + 0.1), yaw=0.35, span=3.2, height=3.8, broken_right=False)
# North square sunken ruin enclosure (-30, +7, visible on Dragonspine_Map.png!)
nx, ny = CONFIG["OUTSKIRTS_NORTH"]
nz = final_terrain_height(nx, ny)
for sx, sy, w_x, w_y, wh in [
    (0,  4.2, 8.6, 1.1, 3.0), (0, -4.2, 8.6, 1.1, 2.2),
    (4.2, 0,  1.1, 8.6, 3.4), (-4.2, 0, 1.1, 8.6, 2.6),
]:
    bmesh.ops.create_cube(obm, size=1.0,
                          matrix=Matrix.Translation((nx + sx, ny + sy, nz + wh*0.5 - 1.2))
                                 @ Matrix.Diagonal((w_x, w_y, wh + 2.4, 1.0)))
finalize_mesh(obm, "LM_EntombedCity_Outskirts", MAT_RUIN, "04_Ruins_Landmarks", bevel_w=0.03)

# 6E) SNOW-COVERED PATH — Mondstadt Entry Bridge (+12, +44) & Twin-Pillar Archway (+12, +34)
spbm = bmesh.new()
bx, by = CONFIG["SNOW_PATH_BRIDGE"]
bz = final_terrain_height(bx, by)
bmesh.ops.create_cube(spbm, size=1.0, matrix=Matrix.Translation((bx, by, bz + 0.4)) @ Matrix.Diagonal((4.0, 7.2, 0.75, 1.0)))
for side in (-1, 1):
    bmesh.ops.create_cube(spbm, size=1.0, matrix=Matrix.Translation((bx + side*1.85, by, bz + 1.05)) @ Matrix.Diagonal((0.45, 7.2, 0.75, 1.0)))
    bmesh.ops.create_cube(spbm, size=1.0, matrix=Matrix.Translation((bx, by + side*3.1, bz - 1.4)) @ Matrix.Diagonal((4.2, 1.2, 3.6, 1.0)))
gx, gy = CONFIG["SNOW_PATH_GATE"]
gz = final_terrain_height(gx, gy)
add_ruin_archway(spbm, (gx, gy, gz), yaw=0.08, span=3.8, height=4.4, broken_right=False)
finalize_mesh(spbm, "LM_SnowCoveredPath_Structures", MAT_RUIN, "04_Ruins_Landmarks", bevel_w=0.03)

# 6F) TRUE 3D HOLLOW STARGLOW CAVERN (-4, -25)
#     Real vaulted mountain cavern roof + dramatic south open arch mouth + interior natural stone bridge
#     + hanging cavern ceiling stalactites + giant crystal clusters (matches Starglow_Cavern.png!)
#     1. Modular massive vaulted rock roof arching over the carved cavern floor (leaves true open interior!)
cav_roof_specs = [
    ("MOD_Rock_CavernArch_A",    (SG_X,       SG_Y + 1.5, 22.0), (2.2, 2.2, 1.6), ( 8,  0,   0)),
    ("MOD_Rock_OverhangCliff_A", (SG_X - 7.5, SG_Y - 1.5, 16.5), (2.1, 2.2, 2.2), ( 5, 14,  18)),
    ("MOD_Rock_OverhangCliff_A", (SG_X + 7.5, SG_Y - 1.5, 17.0), (2.1, 2.2, 2.3), ( 5,-14, -18)),
    ("MOD_Rock_CavernArch_A",    (SG_X,       SG_Y - 5.2, 20.5), (2.0, 1.6, 1.3), (-12, 0,   5)),
    ("MOD_Rock_GiantCliff_B",    (SG_X - 9.2, SG_Y + 3.5, 21.0), (1.9, 1.9, 2.1), ( 6, 12,  25)),
    ("MOD_Rock_GiantCliff_B",    (SG_X + 9.2, SG_Y + 3.5, 21.5), (1.9, 1.9, 2.1), ( 6,-12, -25)),
]
for args in cav_roof_specs:
    place_rock(*args, col="04_Ruins_Landmarks")

#     2. Interior natural stone bridge spanning across the hollow cavern + hanging icicles + giant crystals
sgbm = bmesh.new()
# Iconic curved natural stone bridge crossing inside Starglow Cavern (Starglow_Cavern.png!)
prev_br = None
for ib in range(13):
    t = ib / 12.0
    x_b = SG_X - 7.8 + t * 15.6
    y_b = SG_Y - 1.2 + math.sin(t * math.pi) * 1.4
    z_b = 11.2 + math.sin(t * math.pi) * 3.8
    w_b = 1.6 + 0.6 * math.sin(t * math.pi)
    thick = 1.1 + 1.4 * math.sin(t * math.pi)
    ring = [
        sgbm.verts.new((x_b, y_b - w_b, z_b)),
        sgbm.verts.new((x_b, y_b + w_b, z_b)),
        sgbm.verts.new((x_b, y_b + w_b*0.7, z_b - thick)),
        sgbm.verts.new((x_b, y_b - w_b*0.7, z_b - thick)),
    ]
    if prev_br is not None:
        for k in range(4):
            nk = (k + 1) % 4
            sgbm.faces.new((prev_br[k], ring[k], ring[nk], prev_br[nk]))
    else:
        sgbm.faces.new(list(reversed(ring)))
    if ib == 12:
        sgbm.faces.new(ring)
    prev_br = ring
# Central hanging stalactite pillar below bridge & cavern ceiling icicles
bmesh.ops.create_cone(sgbm, cap_ends=True, segments=7, radius1=0.35, radius2=2.2, depth=4.5,
                      matrix=Matrix.Translation((SG_X, SG_Y + 0.1, 11.8)))
rng_sg = random.Random(CONFIG["SEED"] + 77)
for _ in range(14):
    ix = SG_X + rng_sg.uniform(-6.2, 6.2)
    iy = SG_Y + rng_sg.uniform(-5.5, 2.5)
    ih = rng_sg.uniform(2.0, 4.2)
    bmesh.ops.create_cone(sgbm, cap_ends=True, segments=5, radius1=0.0, radius2=rng_sg.uniform(0.30, 0.58), depth=ih,
                          matrix=Matrix.Translation((ix, iy, 19.2 - ih * 0.5)))
# Giant upturned ice crystal clusters on cavern floor
for cx, cy, ch, tx, ty in [
    (SG_X - 3.5, SG_Y - 4.5, 4.2, 0.18, -0.15), (SG_X + 3.8, SG_Y - 3.8, 3.8, -0.22, -0.12),
    (SG_X - 1.2, SG_Y - 6.0, 3.2, 0.10, -0.25), (SG_X + 1.8, SG_Y - 5.8, 2.9, -0.15, -0.20),
]:
    bmesh.ops.create_cone(sgbm, cap_ends=True, segments=6, radius1=0.72, radius2=0.04, depth=ch,
                          matrix=Matrix.Translation((cx, cy, 8.6 + ch*0.42)) @ Euler((tx, ty, 0), 'XYZ').to_matrix().to_4x4())
finalize_mesh(sgbm, "LM_StarglowCavern_Interior", MAT_ICE, "04_Ruins_Landmarks", bevel_w=0.0)

# 6G) FROSTBEARING TREE ALCOVE (+18, +25) — Twisted ancient tree ringed by jagged rock teeth!
ftx, fty = CONFIG["FROST_TREE"]
ftz = final_terrain_height(ftx, fty)
ftbm = bmesh.new()
# Sculpted twisted ancient tree trunk & 4 sweeping curved upward branches (Frostbearing_Tree.png!)
def add_twisted_branch(bm_o, pts, r_start, r_end, segs=7):
    prev_r = None
    n_p = len(pts)
    for i, p in enumerate(pts):
        t = i / float(n_p - 1)
        rad = r_start + (r_end - r_start) * (t ** 0.85)
        tang = (Vector(pts[min(n_p-1, i+1)]) - Vector(pts[max(0, i-1)])).normalized()
        up = Vector((0, 0, 1)) if abs(tang.z) < 0.9 else Vector((1, 0, 0))
        u_v = tang.cross(up).normalized()
        v_v = tang.cross(u_v).normalized()
        ring = [bm_o.verts.new(Vector(p) + (u_v*math.cos(2*math.pi*k/segs) + v_v*math.sin(2*math.pi*k/segs))*rad) for k in range(segs)]
        if prev_r is not None:
            for k in range(segs):
                nk = (k + 1) % segs
                bm_o.faces.new((prev_r[k], ring[k], ring[nk], prev_r[nk]))
        else:
            bm_o.faces.new(list(reversed(ring)))
        if i == n_p - 1:
            bm_o.faces.new(ring)
        prev_r = ring

trunk_pts = [(ftx, fty, ftz - 0.6), (ftx+0.2, fty-0.1, ftz+1.2), (ftx-0.3, fty+0.2, ftz+2.8), (ftx+0.3, fty+0.1, ftz+4.4), (ftx+0.1, fty-0.2, ftz+5.8)]
add_twisted_branch(ftbm, trunk_pts, 1.05, 0.16, 8)
for bx_o, by_o, bz_s, bz_e in [(1.2, 0.6, 2.0, 4.4), (-1.1, 0.8, 2.4, 4.6), (0.6, -1.1, 1.8, 3.9), (-0.8, -0.9, 2.8, 4.8)]:
    add_twisted_branch(ftbm, [(ftx, fty, ftz+bz_s), (ftx+bx_o*0.6, fty+by_o*0.6, ftz+(bz_s+bz_e)*0.5), (ftx+bx_o, fty+by_o, ftz+bz_e)], 0.36, 0.08, 6)
finalize_mesh(ftbm, "LM_FrostbearingTree", MAT_BONE, "04_Ruins_Landmarks", bevel_w=0.0, smooth=True)
# Ring of upright jagged rock teeth surrounding Frostbearing Tree (Frostbearing_Tree.png!)
for kt in range(7):
    at = (kt / 7.0) * 2.0 * math.pi
    if abs(at - 3.6) < 0.6:  # Front entrance gap
        continue
    place_rock("MOD_Rock_Wedge_A", (ftx + math.cos(at)*3.8, fty + math.sin(at)*3.8, ftz + 0.6),
               (0.55, 0.50, 0.68), (8, 10, math.degrees(at)), col="04_Ruins_Landmarks")

# ==============================================================================
# 7. ORGANIC ASYMMETRIC DURIN SKELETON IN WYRMREST VALLEY (05_Durin_Bones)
#    Curved 3D spline + varying elliptical bone cross-section + broken hollow rib ends
#    + curved vertebral spine + sculpted angular dragon skull (NO mechanical symmetry!)
# ==============================================================================
dbm = bmesh.new()
wx0, wy0 = CONFIG["WYRMREST_CENTER"]
spine_2d = [(-25.0, 32.0), (-21.0, 27.5), (-17.5, 24.0), (-14.5, 21.0), (-11.5, 18.0)]
spine_pts = [(x, y, final_terrain_height(x, y) + 0.5) for (x, y) in sample_catmull_rom(spine_2d, 18)]

# Curved segmented vertebral spine running along the Wyrmrest gorge floor
for i_sp in range(len(spine_pts) - 1):
    p0 = Vector(spine_pts[i_sp]); p1 = Vector(spine_pts[i_sp + 1])
    pm = (p0 + p1) * 0.5
    ang_s = math.atan2(p1.y - p0.y, p1.x - p0.x)
    sc_s = 1.25 - 0.35 * (i_sp / float(len(spine_pts)))
    bmesh.ops.create_cube(dbm, size=1.0,
                          matrix=Matrix.Translation(pm) @ Matrix.Rotation(ang_s, 4, 'Z')
                                 @ Matrix.Diagonal((1.05 * sc_s, 1.35 * sc_s, 1.05 * sc_s, 1.0)))

# Asymmetric giant curved ribs with varying spans, heights, twists & broken mid-shaft ends!
rib_configs = [
    # (spine_idx, side, span, arch_h, sweep_y, frac_len, twist_rad, rad_base)
    ( 2, -1, 13.5,  9.8,  1.6, 0.96,  0.14, 0.72),
    ( 2,  1, 12.2,  8.6, -0.8, 0.62, -0.18, 0.70),  # Snapped off halfway (like Wyrmrest_Valley.png!)
    ( 5, -1, 14.8, 11.4,  2.1, 1.00,  0.08, 0.78),
    ( 5,  1, 14.0, 10.6,  1.2, 0.92, -0.10, 0.76),
    ( 8, -1, 13.0, 10.2,  1.8, 0.74,  0.20, 0.72),  # Broken rib
    ( 8,  1, 13.6,  9.5,  0.9, 0.98, -0.12, 0.70),
    (11, -1, 10.8,  8.2,  1.4, 0.94,  0.11, 0.62),
    (11,  1, 10.2,  7.4,  0.5, 0.55, -0.22, 0.60),  # Short broken stump
    (14, -1,  8.6,  6.4,  1.0, 0.90,  0.09, 0.52),
    (14,  1,  8.2,  5.9,  0.4, 0.86, -0.15, 0.50),
]
for sp_i, side, span, arch_h, sweep, frac_l, tw, r_base in rib_configs:
    p_base = Vector(spine_pts[sp_i])
    p_next = Vector(spine_pts[min(len(spine_pts)-1, sp_i + 1)])
    tang_sp = (p_next - p_base).normalized()
    perp_sp = Vector((-tang_sp.y, tang_sp.x, 0.0)).normalized() * side
    n_seg = 14
    prev_r = None
    for s in range(n_seg):
        u = (s / float(n_seg - 1)) * frac_l
        # Organic curved rib trajectory arching outward & up, then curving back inward
        out_d = span * 0.58 * math.sin(u * math.pi * 0.78 + 0.15)
        up_d  = -1.2 + arch_h * math.sin(u * math.pi * 0.68)
        fwd_d = sweep * (u ** 1.2)
        pos = p_base + perp_sp * out_d + tang_sp * fwd_d + Vector((0, 0, up_d))
        # Varying flattened oval bone cross-section with flared base & tapered or broken tip
        rx = r_base * (1.0 - 0.65 * (u ** 1.15))
        ry = rx * (0.58 + 0.18 * math.sin(u * 4.0))
        ring = []
        for iv in range(8):
            a = 2.0 * math.pi * iv / 8.0 + tw * u
            off = perp_sp * (math.cos(a) * rx) + tang_sp * (math.sin(a) * ry) + Vector((0, 0, math.sin(a) * rx * 0.85))
            ring.append(dbm.verts.new(pos + off))
        if prev_r is not None:
            for iv in range(8):
                niv = (iv + 1) % 8
                dbm.faces.new((prev_r[iv], prev_r[niv], ring[niv], ring[iv]))
        else:
            dbm.faces.new(list(reversed(ring)))
        if s == n_seg - 1:
            dbm.faces.new(ring)
        prev_r = ring

# Sculpted angular Giant Dragon Skull at the NW head of Wyrmrest Valley (-26, +33)
sk_p = Vector(spine_pts[0]) + Vector((-1.8, 1.6, 1.2))
sk_m = Matrix.Translation(sk_p) @ Matrix.Rotation(math.radians(135), 4, 'Z') @ Matrix.Rotation(math.radians(14), 4, 'Y')
bmesh.ops.create_cone(dbm, cap_ends=True, segments=6, radius1=2.4, radius2=0.85, depth=5.2,
                      matrix=sk_m @ Matrix.Rotation(math.pi*0.5, 4, 'Y') @ Matrix.Diagonal((1.0, 0.82, 1.0, 1.0)))
for side in (-1, 1):
    # Swept back dragon horns
    bmesh.ops.create_cone(dbm, cap_ends=True, segments=6, radius1=0.62, radius2=0.10, depth=4.4,
                          matrix=sk_m @ Matrix.Translation((-2.8, side*1.3, 1.4))
                                 @ Matrix.Rotation(side*0.42, 4, 'X') @ Matrix.Rotation(-0.65, 4, 'Y'))
finalize_mesh(dbm, "LM_Durin_Skeleton_Wyrmrest", MAT_BONE, "05_Durin_Bones", bevel_w=0.0, smooth=True)

# ==============================================================================
# 8. ROADSIDE RUIN BRAZIERS & TRAIL-ALIGNED ARCHWAYS (03_Roads)
# ==============================================================================
rdbm = bmesh.new()
for samp, step_b in ((ROAD_LOOP_SAMPLES, 15), (ROAD_SUMMIT_SAMPLES, 12)):
    for i in range(6, len(samp) - 6, step_b):
        x, y, _ = samp[i]
        dx = samp[i+1][0] - samp[i-1][0]; dy = samp[i+1][1] - samp[i-1][1]
        sl = max(1e-4, math.hypot(dx, dy))
        nx, ny = -dy / sl, dx / sl
        bx, by = x + nx * 1.45, y + ny * 1.45
        bz = final_terrain_height(bx, by)
        bmesh.ops.create_cone(rdbm, cap_ends=True, segments=6, radius1=0.25, radius2=0.16, depth=1.35,
                              matrix=Matrix.Translation((bx, by, bz + 0.35)))
        bmesh.ops.create_cone(rdbm, cap_ends=True, segments=6, radius1=0.18, radius2=0.29, depth=0.26,
                              matrix=Matrix.Translation((bx, by, bz + 1.10)))

# 3 Trail-aligned ruined stone archways spanning cleanly across carved roads
for samp, idx_a, brk in ((ROAD_LOOP_SAMPLES, 52, False), (ROAD_LOOP_SAMPLES, 94, True), (ROAD_SUMMIT_SAMPLES, 34, False)):
    ax, ay, _ = samp[idx_a]
    dx = samp[idx_a+1][0] - samp[idx_a-1][0]; dy = samp[idx_a+1][1] - samp[idx_a-1][1]
    ryaw = math.atan2(dy, dx) + math.pi * 0.5
    add_ruin_archway(rdbm, (ax, ay, final_terrain_height(ax, ay)), ryaw, span=3.2, height=3.5, broken_right=brk)

finalize_mesh(rdbm, "SM_Roadside_Archways_And_Braziers", MAT_RUIN, "03_Roads", bevel_w=0.025)

# ==============================================================================
# 9. SKYFROST NAIL (40,778-TRI ORIGINAL PRESERVED) & NON-UNIFORM ORBITING DEBRIS
#    (NO mathematical spiral! Asymmetric gravity-rupture clusters matching Restored_Full.png)
# ==============================================================================
def make_carved_fractured_column(name, loc, length, width, rot_deg, has_capital=True, seed_val=1):
    cbm = bmesh.new()
    rng_c = random.Random(seed_val)
    hw, hl = width * 0.5, length * 0.5
    side_u      = [-1.0, -0.68, -0.62, -0.14, -0.08, 0.08, 0.14, 0.62, 0.68, 1.0]
    side_inward = [ 0.0,  0.0,   0.055, 0.055, 0.0,  0.0,  0.055,0.055,0.0,  0.0]
    perim_2d = []
    for idx in range(len(side_u) - 1): perim_2d.append((side_u[idx]*hw, -hw + side_inward[idx]*width))
    for idx in range(len(side_u) - 1): perim_2d.append((hw - side_inward[idx]*width, side_u[idx]*hw))
    for idx in range(len(side_u) - 1): perim_2d.append((-side_u[idx]*hw, hw - side_inward[idx]*width))
    for idx in range(len(side_u) - 1): perim_2d.append((-hw + side_inward[idx]*width, -side_u[idx]*hw))
    n_p = len(perim_2d)
    rings_c = []
    sx, sy = rng_c.uniform(-0.26, 0.26), rng_c.uniform(-0.24, 0.24)
    stx = 0.0 if has_capital else rng_c.uniform(-0.26, 0.26)
    for zs in range(9):
        t = zs / 8.0
        ring = []
        for px, py in perim_2d:
            zb = -hl + px*sx + py*sy + 0.08*math.sin(px*2.8 + py*2.5 + seed_val)
            zt = hl if has_capital else (hl + px*stx + 0.08*math.cos(px*2.6 - py*3.0))
            ring.append(cbm.verts.new((px, py, zb + (zt - zb)*t)))
        rings_c.append(ring)
    for zs in range(8):
        for i in range(n_p):
            ni = (i + 1) % n_p
            cbm.faces.new((rings_c[zs][i], rings_c[zs][ni], rings_c[zs+1][ni], rings_c[zs+1][i]))
    cbm.faces.new(list(reversed(rings_c[0]))); cbm.faces.new(rings_c[-1])
    if has_capital:
        for tz, tw, th in [(hl+width*0.06, width*1.12, width*0.12), (hl+width*0.19, width*1.24, width*0.14),
                           (hl+width*0.39, width*1.32, width*0.26), (hl+width*0.59, width*1.46, width*0.15)]:
            bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, 0, tz)) @ Matrix.Diagonal((tw, tw, th, 1.0)))
    bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
    cm = bpy.data.meshes.new(name + "_Mesh")
    cbm.to_mesh(cm); cbm.free()
    co = bpy.data.objects.new(name, cm)
    co.location = loc
    co.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    co.data.materials.append(MAT_RUIN)
    co.modifiers.new("Bevel", "BEVEL").width = 0.02
    link_to(co, "06_Skyfrost_Nail")

# Non-uniform asymmetric clustered orbiting carved columns (matches Restored_Full.png!)
orbit_cols = [
    ("SM_FloatingCol_EastMain",  (SUM_X + 7.2, SUM_Y - 3.4, 65.5), 2.5, 1.60, ( 26, -38,  20), True,  11),
    ("SM_FloatingCol_EastPair",  (SUM_X + 9.4, SUM_Y - 5.2, 62.8), 2.0, 1.35, ( 42, -24,  48), True,  19),
    ("SM_FloatingCol_WestHigh",  (SUM_X - 7.8, SUM_Y + 2.4, 70.5), 2.3, 1.48, (-32,  44, -18), True,  22),
    ("SM_FloatingCol_WestLow",   (SUM_X - 8.5, SUM_Y + 3.8, 66.2), 1.7, 1.18, (-18,  52,  14), False, 33),
    ("SM_FloatingCol_NorthFar",  (SUM_X + 1.8, SUM_Y + 8.6, 73.2), 1.9, 1.25, ( 48,  22,  35), False, 44),
]
for args in orbit_cols:
    make_carved_fractured_column(*args)

# Non-uniform asymmetric gravity-rupture debris shards (using modular angular rock debris, NOT spiral!)
debris_clusters = [
    # Cluster 1 (East-South mid)
    (SUM_X + 6.0, SUM_Y - 5.8, 61.5, 0.55), (SUM_X + 8.2, SUM_Y - 2.2, 68.0, 0.42),
    (SUM_X + 5.2, SUM_Y - 7.2, 64.2, 0.35), (SUM_X + 10.5, SUM_Y - 4.0, 60.5, 0.48),
    # Cluster 2 (West high)
    (SUM_X - 6.4, SUM_Y + 4.8, 72.5, 0.45), (SUM_X - 9.2, SUM_Y + 0.8, 68.4, 0.52),
    (SUM_X - 5.6, SUM_Y - 3.2, 63.0, 0.38), (SUM_X - 7.0, SUM_Y + 6.2, 64.5, 0.34),
    # Cluster 3 (North-East rim above peak)
    (SUM_X + 4.5, SUM_Y + 6.8, 75.0, 0.46), (SUM_X - 2.2, SUM_Y + 9.0, 71.2, 0.40),
    (SUM_X + 0.8, SUM_Y - 7.8, 66.8, 0.36), (SUM_X + 7.5, SUM_Y + 4.5, 69.5, 0.32),
]
rng_d = random.Random(CONFIG["SEED"] + 88)
for dx, dy, dz, sc in debris_clusters:
    place_rock("MOD_Rock_IrregularDebris_A", (dx, dy, dz),
               (sc * rng_d.uniform(0.8, 1.3), sc * rng_d.uniform(0.7, 1.1), sc * rng_d.uniform(0.5, 0.9)),
               (rng_d.uniform(-45, 45), rng_d.uniform(-45, 45), rng_d.uniform(0, 360)), col="06_Skyfrost_Nail")

# Preserve original 40,778-tri Skyfrost Nail untouched!
nail_rig = bpy.data.objects.new("SkyfrostNail_Rig", None)
nail_rig.location = CONFIG["NAIL_LOC"]
nail_rig.scale = (CONFIG["NAIL_SCALE"],) * 3
nail_rig.rotation_euler = tuple(math.radians(a) for a in CONFIG["NAIL_ROT_DEG"])
link_to(nail_rig, "06_Skyfrost_Nail")
for obj in nail_objs:
    obj.data.materials.clear()
    obj.data.materials.append(MAT_NAIL)
    obj.parent = nail_rig
    link_to(obj, "06_Skyfrost_Nail")

# ==============================================================================
# 10. ALPINE SNOW PINES ON LOWER LEDGES (07_Vegetation)
# ==============================================================================
tbm = bmesh.new()
rng_t = random.Random(CONFIG["SEED"] + 99)
placed_trees = 0; tries = 0
while placed_trees < 72 and tries < 1200:
    tries += 1
    tx = rng_t.uniform(X0 + 4, X1 - 4)
    ty = rng_t.uniform(Y0 + 4, Y1 - 4)
    if not point_in_poly(tx, ty, MASSIF_POLYGON):
        continue
    tz = final_terrain_height(tx, ty)
    if not (3.5 < tz < 21.5):
        continue
    if math.hypot(final_terrain_height(tx+1, ty)-tz, final_terrain_height(tx, ty+1)-tz) > 0.95:
        continue
    d_rd, _ = nearest_road_info(tx, ty)
    if d_rd < 3.6:
        continue
    if math.hypot(tx - SG_X, ty - SG_Y) < 11.0 or math.hypot(tx - ox, ty - oy) < 9.5 or math.hypot(tx - ftx, ty - fty) < 6.5:
        continue
    sc = rng_t.uniform(0.75, 1.45)
    for z_off, rb, ht in [(0.65, 0.62, 1.05), (1.28, 0.48, 0.92), (1.82, 0.32, 0.80)]:
        bmesh.ops.create_cone(tbm, cap_ends=True, segments=6, radius1=rb*sc, radius2=0.0, depth=ht*sc,
                              matrix=Matrix.Translation((tx, ty, tz - 0.15 + z_off*sc)))
    placed_trees += 1
finalize_mesh(tbm, "SM_AlpinePines", MAT_TREE, "07_Vegetation", bevel_w=0.0)

# ==============================================================================
# 11. 7 INDEPENDENT CAMERAS & NEUTRAL STUDIO LIGHTING (08_Cameras_Lighting)
# ==============================================================================
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1280
scene.render.resolution_y = 900
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'

world = bpy.data.worlds.new("W_V6_NeutralWhiteModel")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.15, 0.17, 0.21, 1.0)
bg.inputs["Strength"].default_value = 0.85

def add_sun(name, rot_deg, energy, angle_deg, color=(1.0, 1.0, 1.0)):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy; ld.angle = math.radians(angle_deg); ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    link_to(lo, "08_Cameras_Lighting")

add_sun("Key_Sun",  (48, 12, -38), 3.4, 2.2, (1.0, 0.99, 0.97))
add_sun("Fill_Sun", (60, -15, 132), 0.95, 20.0, (0.86, 0.92, 1.0))

def add_camera(name, loc, target, cam_type='ORTHO', ortho_scale=122.0, lens=35.0):
    cd = bpy.data.cameras.new(name)
    cd.type = cam_type
    cd.ortho_scale = ortho_scale
    cd.lens = lens
    cd.clip_end = 1500.0
    co = bpy.data.objects.new(name, cd)
    co.location = loc
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    link_to(co, "08_Cameras_Lighting")
    return co

# 5 Orthographic Verification Cameras (full Skyfrost Nail + full massif cleanly framed!)
cam_front  = add_camera("CAM_Front",  (  0.0, -170.0,  44.0), ( 0.0,  0.0, 44.0), 'ORTHO', 142.0)
cam_back   = add_camera("CAM_Back",   (  0.0,  170.0,  44.0), ( 0.0,  0.0, 44.0), 'ORTHO', 142.0)
cam_left   = add_camera("CAM_Left",   (-170.0,   0.0,  44.0), ( 0.0,  0.0, 44.0), 'ORTHO', 142.0)
cam_right  = add_camera("CAM_Right",  ( 170.0,   0.0,  44.0), ( 0.0,  0.0, 44.0), 'ORTHO', 142.0)
cam_top    = add_camera("CAM_Top",    (  0.0,    0.0, 195.0), ( 0.0,  0.0,  0.0), 'ORTHO', 120.0)
cam_top.rotation_euler = (0.0, 0.0, 0.0)
# Perspective Hero Camera (NW-North iconic view showing Wyrmrest Durin ribs + Main Peak + full Skyfrost Nail!)
cam_hero   = add_camera("CAM_Hero",   (-66.0,  142.0,  56.0), (-4.0,  0.0, 42.0), 'PERSP', lens=30.0)
# Perspective Summit Close-up (Peak of Vindagnyr + Skyfrost Nail + orbiting columns)
cam_summit = add_camera("CAM_Summit", (-22.0,  -38.0,  64.0), (-5.5, -5.5, 53.0), 'PERSP', lens=36.0)

scene.camera = cam_hero

# ==============================================================================
# 12. BAKE MODIFIERS FOR SILKY VIEWPORT & RUN AUTOMATED GEOMETRY QA AUDIT
# ==============================================================================
bpy.context.view_layer.update()
depsgraph = bpy.context.evaluated_depsgraph_get()
for col_name, col in COLS.items():
    if col_name in ("02_Rocks_Library", "08_Cameras_Lighting"):
        continue
    for obj in list(col.objects):
        if obj.type == 'MESH' and len(obj.modifiers) > 0:
            ev = obj.evaluated_get(depsgraph)
            new_me = bpy.data.meshes.new_from_object(ev)
            old_me = obj.data
            obj.modifiers.clear()
            obj.data = new_me
            bpy.data.meshes.remove(old_me)

# Safe SOLID + Studio + Cavity viewport shading (avoids EEVEE GPU crash on this machine)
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

bpy.ops.wm.save_as_mainfile(filepath=CONFIG["OUT_BLEND"])

# Automated QA Audit Report
print("\n=== DRAGONSPINE V6 GEOMETRY QA AUDIT ===")
grand_tris = 0
degen_total = 0
for cname in ["01_Terrain", "02_Rocks_Placed", "03_Roads", "04_Ruins_Landmarks", "05_Durin_Bones", "06_Skyfrost_Nail", "07_Vegetation"]:
    c_tris = 0; c_objs = 0; c_degen = 0
    for obj in COLS[cname].objects:
        if obj.type == 'MESH':
            c_objs += 1
            me = obj.data
            me.calc_loop_triangles()
            c_tris += len(me.loop_triangles)
            for p in me.polygons:
                if p.area < 1e-6:
                    c_degen += 1
    grand_tris += c_tris; degen_total += c_degen
    print(f"  {cname:20s} | Objects: {c_objs:3d} | Tris: {c_tris:7d} | DegenerateFaces: {c_degen}")
print(f"  ROCK LIBRARY MODULES : {len(COLS['02_Rocks_Library'].objects)} distinct master rock types")
print(f"  CAMERAS CREATED      : {len([o for o in COLS['08_Cameras_Lighting'].objects if o.type=='CAMERA'])}")
print(f"  TOTAL SCENE TRIS     : {grand_tris} | Total Degenerate Faces: {degen_total}")
print(f"  SAVED                : {CONFIG['OUT_BLEND']}")
print("========================================\n")
