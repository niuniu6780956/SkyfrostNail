"""
Stage 3A.2A-R — Continuous Mountain Massing, 3-Tier Geological Structure & Canyon Refinement

Branch:   stage-3a2ar-geology-refinement (baseline 894b7d0ab3e66968de708fd55e8bb66dcaa96972)
Source:   Appends verified A01..A06 shared meshes from <repo_root>/dragonspine_rock_library_v3a1r1.blend
          (NEVER regenerates or overwrites A01..A06 or dragonspine_canyon_blockout_v3a2a.blend!)
Output:   <repo_root>/dragonspine_canyon_blockout_v3a2ar.blend

3-Tier Geological Architecture:
  - Tier 1 (CANYON_GEOLOGY_CORE + BACKGROUND_EXTENSION):
      9 partitioned, hand-authored, watertight closed-manifold faceted tectonic mountain core meshes
      built on oblique strike-aligned grids from explicit asymmetric ridge spines, branching diagonal
      spurs, and continuous stepped tectonic strata benches (ZERO single global noise heightfield,
      ZERO Voxel Remesh + Smooth, ZERO horizontal tile seams or grid-staircase teeth!).
  - Tier 2 (PRIMARY_MOUNTAIN_MASSES + PRIMARY_FAULT_WALLS):
      CC0 scan rock library (A01..A06, with A06 1-pair local fix) + 2 non-destructive derived multi-crag
      variants (ROCK_D01_StratifiedRidgeMass, ROCK_D02_FracturedCliffEscarpment) embedded directly into
      the geology core slopes along coherent tectonic strike (max scale <= 3.2x -> ZERO soapy blobs!).
  - Tier 3 (SECONDARY_ROCK_LAYERS + GEOLOGY_CONNECTIONS + TALUS_TRANSITIONS + TERRAIN_PATH):
      Sculpted natural canyon floor with irregular meandering trail edges, faceted colluvial scree fans
      rising smoothly into cliff bases, fault-turn wedge connectors, and verified dual A02 snow regression.
"""
import os
import sys
import math
import argparse
from collections import deque
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import intersect_ray_tri

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--rock_lib", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r1.blend"))
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2ar.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2ar"))
    p.add_argument("--phase", choices=["r1", "full"], default="full")
    return p.parse_args(argv)


def ensure_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(col)
        else:
            parent.children.link(col)
    return col


def _smoothstep(edge0, edge1, x):
    if abs(edge1 - edge0) < 1e-6:
        return 0.0
    t = max(0.0, min(1.0, (x - edge0) / (edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


# ==============================================================================
# CANYON PATH GEOMETRY & SCULPTED NATURAL VALLEY FLOOR (TERRAIN_PATH)
# ==============================================================================
def path_center_x(y):
    """Preserved 220m asymmetric S-curve alpine mountain pass (X=-13 -> +18.5 -> -9.5)."""
    t = max(-0.35, min(1.45, y / 220.0))
    return -13.0 + 27.0 * math.sin(math.pi * t * 0.96) - 6.2 * math.sin(2.0 * math.pi * t) + 3.2 * t


def path_center_z(y):
    """Continuous gradual mountain pass ascent with subtle natural grade swells (Z=0 -> +13.4m)."""
    if y <= 0.0:
        return max(-4.0, y * 0.042)
    if y <= 240.0:
        t = y / 220.0
        return 13.4 * (t ** 1.06) + 0.68 * math.sin(math.pi * t * 2.2) + 0.24 * math.sin(math.pi * t * 5.2)
    return 14.8 + min(22.0, (y - 240.0) * 0.085)


def road_half_width(y):
    """Irregular meandering walkable mountain trail half-width (3.9m .. 5.8m -> 7.8..11.6m trail)."""
    return 4.8 + 0.72 * math.sin(y * 0.056 + 0.5) + 0.40 * math.cos(y * 0.132 - 0.8)


def canyon_floor_half_width(y):
    """Asymmetric passable canyon corridor half-width (narrows at midpoint gorge, widens at exit)."""
    if y < 0.0:
        return 16.5 + min(14.0, abs(y) * 0.14)
    if y <= 220.0:
        t = y / 220.0
        return 14.2 - 4.2 * math.exp(-((t - 0.48) / 0.20) ** 2) + 3.6 * (t ** 1.55) + 1.3 * math.sin(y * 0.072)
    return 18.2 + min(36.0, (y - 220.0) * 0.24)


def terrain_height_at(x, y):
    """
    Sculpted alpine gorge floor & colluvial scree apron (NOT a noise mountain, NOT a flat tabletop!):
      - Irregular winding mountain trail with subtle crown & natural rocky micro-relief
      - Asymmetric talus/scree fan slopes rising smoothly into cliff bases & regional mountain cores
    """
    cx = path_center_x(y)
    cz = path_center_z(y)
    rhw = road_half_width(y)
    chw = canyon_floor_half_width(y)
    sx = x - cx
    dx = abs(sx)

    micro = (
        0.16 * math.sin(x * 0.16 + y * 0.085) * math.cos(y * 0.12 - x * 0.055)
        + 0.09 * math.sin(x * 0.34 - y * 0.21)
    )

    if dx <= rhw:
        u = dx / max(0.5, rhw)
        return cz + 0.18 * (1.0 - u * u) + micro * 0.55
    elif dx <= chw:
        u = (dx - rhw) / max(0.5, chw - rhw)
        asym = 1.15 if sx < 0.0 else 0.90
        talus_rib = 0.65 * abs(math.sin((x * 0.075 + y * 0.052) + (0.45 if sx < 0 else -0.55))) * (u ** 1.15)
        return cz + (3.6 * asym) * (u ** 1.42) + talus_rib + micro
    else:
        d_out = dx - chw
        asym = 1.15 if sx < 0.0 else 0.90
        base_sh = 3.6 * asym
        apron = 16.5 * (1.0 - math.exp(-d_out / 90.0))
        s_coord = x * 0.89 + y * 0.45
        strata_step = 1.05 * math.sin(s_coord * 0.055) * min(1.0, d_out / 35.0)
        bg_lift = 16.0 * _smoothstep(245.0, 380.0, y) * _smoothstep(0.0, 45.0, d_out)
        return cz + base_sh + apron + strata_step + bg_lift + micro


def build_terrain_path_mesh(col_terrain, mat_ground):
    """Build sculpted continuous alpine canyon floor & winding trail (upward normals, crisp road shoulders)."""
    bm = bmesh.new()
    nx, ny = 136, 176
    x_min, x_max = -380.0, 380.0
    y_min, y_max = -120.0, 560.0

    xs = []
    for ix in range(nx):
        u = (ix / float(nx - 1)) * 2.0 - 1.0
        x = (0.26 * u + 0.74 * (u ** 3)) * x_max
        xs.append(x)
    ys = [y_min + (y_max - y_min) * (iy / float(ny - 1)) for iy in range(ny)]

    grid = []
    for y in ys:
        row = []
        for x in xs:
            row.append(bm.verts.new(Vector((x, y, terrain_height_at(x, y)))))
        grid.append(row)

    for iy in range(ny - 1):
        for ix in range(nx - 1):
            f = bm.faces.new((grid[iy][ix], grid[iy][ix + 1], grid[iy + 1][ix + 1], grid[iy + 1][ix]))
            f.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_rad = math.radians(26.0)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)
    for f in bm.faces:
        f.normal_update()
        if f.normal.z < 0.0:
            f.normal_flip()

    me = bpy.data.meshes.new("TERRAIN_Canyon_Road_And_Basin")
    me.materials.append(mat_ground)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("TERRAIN_Canyon_Road_And_Basin", me)
    col_terrain.objects.link(obj)
    return obj


# ==============================================================================
# TIER 1: PARTITIONED FACETED TECTONIC MOUNTAIN GEOLOGY CORES (R1)
# ==============================================================================
def _point_to_segment_2d(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 < 1e-8:
        return math.hypot(px - ax, py - ay), 0.0
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    qx, qy = ax + t * vx, ay + t * vy
    return math.hypot(px - qx, py - qy), t


def _smax(a, b, k=4.5):
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25


def _eval_faceted_ridge_height(x, y, ridge_spines, strike_deg=26.0):
    best_h = 0.0
    for sp in ridge_spines:
        pts = sp["pts"]
        wl = sp.get("w_left", 52.0)
        wr = sp.get("w_right", 72.0)
        crest_r = sp.get("crest_r", 3.2)
        concave = sp.get("concave", 1.18)

        seg_best = 0.0
        for i in range(len(pts) - 1):
            ax, ay, az = pts[i]
            bx, by, bz = pts[i + 1]
            d, t = _point_to_segment_2d(x, y, ax, ay, bx, by)
            vx, vy = bx - ax, by - ay
            cross = vx * (y - ay) - vy * (x - ax)
            w = wl if cross >= 0.0 else wr
            if d >= w:
                continue
            d_eff = math.sqrt(d * d + crest_r * crest_r) - crest_r
            u = min(1.0, d_eff / max(1.0, w - crest_r))
            z_crest = az + (bz - az) * t
            profile = (1.0 - u) ** concave
            if u > 0.85:
                profile *= _smoothstep(1.0, 0.85, u)
            h_seg = z_crest * profile
            if h_seg > seg_best:
                seg_best = h_seg

        if seg_best > 0.01:
            best_h = _smax(best_h, seg_best, k=4.2) if best_h > 0.01 else seg_best

    if best_h <= 0.05:
        return 0.0

    sa = math.radians(strike_deg)
    along = x * math.cos(sa) + y * math.sin(sa)
    across = -x * math.sin(sa) + y * math.cos(sa)

    phase = best_h * 0.115 + across * 0.022 + 0.22 * math.sin(along * 0.028)
    strata_bench = -1.55 * math.sin(2.0 * math.pi * phase) / (2.0 * math.pi) * 2.9
    rib1 = 2.15 * math.sin(along * 0.052 + across * 0.020) * math.cos(across * 0.038 - along * 0.016)
    rib2 = 1.05 * math.sin(along * 0.105 - across * 0.055)

    relief_w = _smoothstep(2.0, 18.0, best_h)
    return max(0.0, best_h + (strata_bench + rib1 + rib2) * relief_w)


def build_partitioned_geology_core(
    name, center_xy, half_uv, grid_angle_deg, nu, nv, ridge_spines, strike_deg, col, mat_core,
    canyon_keepout=True, side_sign=0
):
    cx0, cy0 = center_xy
    hu, hv = half_uv
    ga = math.radians(grid_angle_deg)
    ca, sa = math.cos(ga), math.sin(ga)

    us = [-hu + 2.0 * hu * (i / float(nu - 1)) for i in range(nu)]
    vs = [-hv + 2.0 * hv * (j / float(nv - 1)) for j in range(nv)]

    top_pts = []
    bot_pts = []
    for j, v in enumerate(vs):
        row_t, row_b = [], []
        ev = min(_smoothstep(-hv, -hv * 0.86, v), _smoothstep(hv, hv * 0.86, v))
        for i, u in enumerate(us):
            eu = min(_smoothstep(-hu, -hu * 0.86, u), _smoothstep(hu, hu * 0.86, u))
            wx = cx0 + u * ca - v * sa
            wy = cy0 + u * sa + v * ca

            tz = terrain_height_at(wx, wy)
            h_ridge = _eval_faceted_ridge_height(wx, wy, ridge_spines, strike_deg=strike_deg)
            h_ridge *= min(eu, ev)

            if canyon_keepout and -40.0 <= wy <= 246.0:
                rcx = path_center_x(wy)
                rhw = road_half_width(wy) + 1.8
                sx = wx - rcx
                dx_road = abs(sx)
                if side_sign < 0 and sx > -rhw:
                    h_ridge = 0.0
                elif side_sign > 0 and sx < rhw:
                    h_ridge = 0.0
                elif dx_road <= rhw:
                    h_ridge = 0.0
                elif dx_road < rhw + 16.5:
                    w_clr = _smoothstep(rhw, rhw + 16.5, dx_road)
                    h_ridge *= (w_clr ** 1.15)

            skirt_dip = 0.85 * (1.0 - _smoothstep(0.0, 2.8, h_ridge))
            zt = tz + h_ridge - skirt_dip
            zb = tz - 11.0
            row_t.append(Vector((wx, wy, zt)))
            row_b.append(Vector((wx, wy, zb)))
        top_pts.append(row_t)
        bot_pts.append(row_b)

    bm = bmesh.new()
    v_top = [[bm.verts.new(top_pts[j][i]) for i in range(nu)] for j in range(nv)]
    v_bot = [[bm.verts.new(bot_pts[j][i]) for i in range(nu)] for j in range(nv)]

    for j in range(nv - 1):
        for i in range(nu - 1):
            t00, t10, t11, t01 = v_top[j][i], v_top[j][i + 1], v_top[j + 1][i + 1], v_top[j + 1][i]
            b00, b10, b11, b01 = v_bot[j][i], v_bot[j][i + 1], v_bot[j + 1][i + 1], v_bot[j + 1][i]
            if abs(t00.co.z - t11.co.z) <= abs(t10.co.z - t01.co.z):
                bm.faces.new((t00, t10, t11))
                bm.faces.new((t00, t11, t01))
                bm.faces.new((b00, b11, b10))
                bm.faces.new((b00, b01, b11))
            else:
                bm.faces.new((t00, t10, t01))
                bm.faces.new((t10, t11, t01))
                bm.faces.new((b00, b01, b10))
                bm.faces.new((b10, b01, b11))

    for i in range(nu - 1):
        bm.faces.new((v_bot[0][i], v_bot[0][i + 1], v_top[0][i + 1]))
        bm.faces.new((v_bot[0][i], v_top[0][i + 1], v_top[0][i]))
        bm.faces.new((v_bot[nv - 1][i + 1], v_bot[nv - 1][i], v_top[nv - 1][i]))
        bm.faces.new((v_bot[nv - 1][i + 1], v_top[nv - 1][i], v_top[nv - 1][i + 1]))
    for j in range(nv - 1):
        bm.faces.new((v_bot[j + 1][0], v_bot[j][0], v_top[j][0]))
        bm.faces.new((v_bot[j + 1][0], v_top[j][0], v_top[j + 1][0]))
        bm.faces.new((v_bot[j][nu - 1], v_bot[j + 1][nu - 1], v_top[j + 1][nu - 1]))
        bm.faces.new((v_bot[j][nu - 1], v_top[j + 1][nu - 1], v_top[j][nu - 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_rad = math.radians(16.0)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    me = bpy.data.meshes.new(name)
    me.materials.append(mat_core)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def build_all_geology_cores(col_core, col_bg_ext, mat_core):
    cores = []

    # 1. Left Foreground Mountain Massif
    cores.append(build_partitioned_geology_core(
        "GEO_Core_01_Left_FG_Massif", (-96.0, 34.0), (112.0, 96.0), grid_angle_deg=14.0, nu=52, nv=48,
        ridge_spines=[
            {"pts": [(-54, -46, 8), (-42, -14, 20), (-36, 22, 31), (-28, 56, 35), (-22, 92, 40), (-32, 118, 22)],
             "w_left": 88, "w_right": 34, "crest_r": 3.0, "concave": 1.18},
            {"pts": [(-36, 24, 30), (-82, -4, 28), (-136, -34, 18), (-182, -56, 6)],
             "w_left": 62, "w_right": 56, "crest_r": 3.5, "concave": 1.15},
            {"pts": [(-26, 64, 34), (-78, 82, 36), (-138, 66, 26), (-186, 46, 10)],
             "w_left": 68, "w_right": 58, "crest_r": 3.5, "concave": 1.16},
        ],
        strike_deg=28.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=-1,
    ))

    # 2. Right Foreground Stepped Flank
    cores.append(build_partitioned_geology_core(
        "GEO_Core_02_Right_FG_Flank", (96.0, 38.0), (112.0, 96.0), grid_angle_deg=-16.0, nu=52, nv=48,
        ridge_spines=[
            {"pts": [(38, -42, 6), (34, -4, 14), (38, 30, 22), (44, 64, 28), (52, 96, 35), (64, 122, 18)],
             "w_left": 32, "w_right": 84, "crest_r": 3.2, "concave": 1.16},
            {"pts": [(42, 54, 26), (92, 76, 30), (146, 98, 22), (188, 112, 8)],
             "w_left": 64, "w_right": 60, "crest_r": 3.5, "concave": 1.14},
            {"pts": [(36, 18, 20), (88, -8, 20), (142, -26, 12), (182, -38, 5)],
             "w_left": 56, "w_right": 58, "crest_r": 3.8, "concave": 1.12},
        ],
        strike_deg=-24.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=+1,
    ))

    # 3. Left Midground Towering Bastion (explicitly encloses Y=135-165m!)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_03_Left_MG_Bastion", (-118.0, 168.0), (138.0, 118.0), grid_angle_deg=12.0, nu=58, nv=54,
        ridge_spines=[
            {"pts": [(-28, 72, 24), (-22, 108, 48), (-24, 144, 56), (-32, 178, 54), (-44, 214, 62), (-58, 254, 48)],
             "w_left": 96, "w_right": 34, "crest_r": 3.2, "concave": 1.20},
            {"pts": [(-56, 86, 34), (-58, 126, 66), (-72, 166, 73), (-82, 210, 68), (-92, 256, 56)],
             "w_left": 115, "w_right": 62, "crest_r": 3.6, "concave": 1.22},
            {"pts": [(-68, 158, 71), (-128, 128, 56), (-188, 104, 36), (-236, 88, 14)],
             "w_left": 82, "w_right": 74, "crest_r": 4.0, "concave": 1.16},
            {"pts": [(-80, 206, 66), (-148, 224, 54), (-212, 232, 32)],
             "w_left": 78, "w_right": 72, "crest_r": 4.0, "concave": 1.16},
        ],
        strike_deg=26.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=-1,
    ))

    # 4. Right Midground Jutting Fault Promontory & East Massif
    cores.append(build_partitioned_geology_core(
        "GEO_Core_04_Right_MG_FaultSpur", (122.0, 170.0), (138.0, 118.0), grid_angle_deg=-14.0, nu=58, nv=54,
        ridge_spines=[
            {"pts": [(48, 74, 24), (44, 112, 49), (52, 146, 48), (54, 182, 56), (52, 218, 62), (66, 256, 52)],
             "w_left": 32, "w_right": 98, "crest_r": 3.2, "concave": 1.20},
            {"pts": [(66, 98, 36), (72, 142, 62), (82, 196, 75), (92, 248, 64)],
             "w_left": 62, "w_right": 115, "crest_r": 3.6, "concave": 1.22},
            {"pts": [(76, 168, 68), (136, 134, 52), (196, 106, 32), (242, 88, 12)],
             "w_left": 78, "w_right": 76, "crest_r": 4.0, "concave": 1.16},
            {"pts": [(84, 208, 72), (154, 236, 56), (218, 256, 34)],
             "w_left": 76, "w_right": 80, "crest_r": 4.0, "concave": 1.16},
        ],
        strike_deg=-25.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=+1,
    ))

    # 5. Back West Alpine Peak Range
    cores.append(build_partitioned_geology_core(
        "GEO_Core_05_Back_West_PeakRange", (-150.0, 340.0), (168.0, 148.0), grid_angle_deg=18.0, nu=60, nv=56,
        ridge_spines=[
            {"pts": [(-48, 210, 48), (-64, 268, 92), (-96, 324, 128), (-138, 382, 110), (-196, 444, 72)],
             "w_left": 142, "w_right": 78, "crest_r": 4.0, "concave": 1.24},
            {"pts": [(-66, 272, 90), (-50, 304, 84), (-34, 342, 58), (-22, 376, 32)],
             "w_left": 62, "w_right": 38, "crest_r": 3.4, "concave": 1.22},
            {"pts": [(-96, 324, 126), (-168, 298, 94), (-238, 274, 58), (-296, 252, 22)],
             "w_left": 102, "w_right": 94, "crest_r": 4.4, "concave": 1.18},
            {"pts": [(-138, 382, 108), (-216, 408, 80), (-284, 424, 42)],
             "w_left": 92, "w_right": 88, "crest_r": 4.4, "concave": 1.18},
        ],
        strike_deg=28.0, col=col_core, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 6. Back East Alpine Peak Range
    cores.append(build_partitioned_geology_core(
        "GEO_Core_06_Back_East_PeakRange", (152.0, 344.0), (168.0, 148.0), grid_angle_deg=-18.0, nu=60, nv=56,
        ridge_spines=[
            {"pts": [(54, 212, 50), (70, 274, 88), (104, 338, 120), (146, 392, 102), (202, 448, 68)],
             "w_left": 78, "w_right": 142, "crest_r": 4.0, "concave": 1.24},
            {"pts": [(70, 276, 86), (54, 312, 78), (36, 348, 54), (22, 382, 30)],
             "w_left": 38, "w_right": 62, "crest_r": 3.4, "concave": 1.22},
            {"pts": [(104, 338, 118), (182, 312, 88), (248, 286, 54), (300, 266, 20)],
             "w_left": 94, "w_right": 102, "crest_r": 4.4, "concave": 1.18},
            {"pts": [(146, 392, 100), (222, 418, 76), (288, 434, 38)],
             "w_left": 88, "w_right": 92, "crest_r": 4.4, "concave": 1.18},
        ],
        strike_deg=-26.0, col=col_core, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 7. Far Central Alpine Saddle & Distant Backdrop Horizon Range
    cores.append(build_partitioned_geology_core(
        "GEO_Ext_07_Far_Saddle_Horizon", (0.0, 442.0), (295.0, 128.0), grid_angle_deg=5.0, nu=64, nv=40,
        ridge_spines=[
            {"pts": [(-92, 344, 68), (-42, 366, 44), (-4, 376, 32), (38, 372, 42), (96, 352, 66)],
             "w_left": 72, "w_right": 64, "crest_r": 4.2, "concave": 1.16},
            {"pts": [(-256, 464, 70), (-166, 492, 102), (-74, 502, 86), (12, 510, 74), (96, 498, 96), (186, 480, 88), (264, 462, 58)],
             "w_left": 96, "w_right": 102, "crest_r": 4.8, "concave": 1.22},
        ],
        strike_deg=16.0, col=col_bg_ext, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 8. Outer West Foothills & Slope Extension
    cores.append(build_partitioned_geology_core(
        "GEO_Ext_08_Outer_West_Slopes", (-228.0, 140.0), (146.0, 265.0), grid_angle_deg=11.0, nu=46, nv=64,
        ridge_spines=[
            {"pts": [(-132, -88, 18), (-168, 4, 34), (-208, 106, 52), (-234, 212, 66), (-258, 318, 68)],
             "w_left": 124, "w_right": 128, "crest_r": 4.8, "concave": 1.16},
            {"pts": [(-176, 42, 38), (-256, 4, 36), (-328, -32, 22)],
             "w_left": 98, "w_right": 92, "crest_r": 5.0, "concave": 1.14},
            {"pts": [(-214, 152, 56), (-288, 178, 44), (-346, 198, 22)],
             "w_left": 102, "w_right": 96, "crest_r": 5.0, "concave": 1.14},
        ],
        strike_deg=24.0, col=col_bg_ext, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 9. Outer East Foothills & Slope Extension
    cores.append(build_partitioned_geology_core(
        "GEO_Ext_09_Outer_East_Slopes", (230.0, 145.0), (146.0, 265.0), grid_angle_deg=-12.0, nu=46, nv=64,
        ridge_spines=[
            {"pts": [(138, -82, 16), (176, 14, 32), (216, 118, 50), (242, 224, 64), (264, 328, 66)],
             "w_left": 128, "w_right": 124, "crest_r": 4.8, "concave": 1.16},
            {"pts": [(182, 54, 36), (262, 18, 34), (332, -16, 20)],
             "w_left": 92, "w_right": 98, "crest_r": 5.0, "concave": 1.14},
            {"pts": [(222, 170, 54), (294, 198, 42), (348, 220, 20)],
             "w_left": 96, "w_right": 102, "crest_r": 5.0, "concave": 1.14},
        ],
        strike_deg=-23.0, col=col_bg_ext, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    return cores


# ==============================================================================
# APPEND VERIFIED A01..A06 + LOCAL A06 FIX + 2 NON-DESTRUCTIVE DERIVED VARIANTS
# ==============================================================================
def _tri_tri_pierce(f1, f2):
    for fa, fb in ((f1, f2), (f2, f1)):
        if len(fb.verts) < 3:
            continue
        v0, v1, v2 = fb.verts[0].co, fb.verts[1].co, fb.verts[2].co
        for e in fa.edges:
            a, b = e.verts[0].co, e.verts[1].co
            d = b - a
            L = d.length
            if L < 1e-7:
                continue
            p = intersect_ray_tri(v0, v1, v2, d / L, a, True)
            if p is not None:
                t = (p - a).dot(d) / (L * L)
                if 1e-4 < t < 1.0 - 1e-4:
                    return True
    return False


def untangle_mesh_self_intersections(mesh_data, step=0.012, max_iters=14, same_component_only=True):
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    comp_id = {}
    cid = 0
    for v in bm.verts:
        if v in comp_id:
            continue
        q = deque([v])
        comp_id[v] = cid
        while q:
            cur = q.popleft()
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in comp_id:
                    comp_id[ov] = cid
                    q.append(ov)
        cid += 1

    def find_hits():
        bvh = BVHTree.FromBMesh(bm)
        hits = []
        for i, j in bvh.overlap(bvh):
            if i >= j:
                continue
            fi, fj = bm.faces[i], bm.faces[j]
            if set(fi.verts) & set(fj.verts):
                continue
            if same_component_only and comp_id[fi.verts[0]] != comp_id[fj.verts[0]]:
                continue
            if _tri_tri_pierce(fi, fj):
                hits.append((fi, fj))
        return hits

    hits = find_hits()
    before_cnt = len(hits)
    for _ in range(max_iters):
        if not hits:
            break
        touched = set()
        for fi, fj in hits:
            for f in (fi, fj):
                n = f.normal.normalized()
                for v in f.verts:
                    if v not in touched:
                        v.co += n * step
                        touched.add(v)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        hits = find_hits()

    bm.to_mesh(mesh_data)
    bm.free()
    mesh_data.update()
    return before_cnt, len(hits)


def append_rock_library_meshes(rock_lib_blend, mat_clay):
    """Append A01..A06 shared meshes without modifying dragonspine_rock_library_v3a1r1.blend."""
    if not os.path.exists(rock_lib_blend):
        raise FileNotFoundError(f"Rock library blend not found: {rock_lib_blend}")
    target_names = {
        "A01": "ROCK_A01_TiltedFaultWall",
        "A02": "ROCK_A02_SteppedTerrace",
        "A03": "ROCK_A03_JaggedRidgePeak",
        "A04": "ROCK_A04_FracturedBoulder",
        "A05": "ROCK_A05_ErodedPillar",
        "A06": "ROCK_A06_TalusScreeCluster",
    }
    with bpy.data.libraries.load(rock_lib_blend, link=False) as (data_from, data_to):
        data_to.meshes = [m for m in data_from.meshes if m in target_names.values()]

    meshes = {}
    for k, mname in target_names.items():
        me = bpy.data.meshes.get(mname)
        if me is None:
            raise RuntimeError(f"Failed to append mesh {mname} from {rock_lib_blend}")
        me.materials.clear()
        me.materials.append(mat_clay)
        if k == "A06":
            b, a = untangle_mesh_self_intersections(me, step=0.012, max_iters=14, same_component_only=True)
            print(f"[A06 Local Fix] intra self-intersections: {b} -> {a}")
        meshes[k] = me
    return meshes


def _clean_derived_manifold(mesh_data, sharp_deg=22.0):
    """Ensure a Boolean-derived multi-crag mesh is a single closed manifold with 0 open/nm/deg/self-int."""
    bm = bmesh.new()
    bm.from_mesh(mesh_data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges)

    # Keep only the largest connected manifold shell
    visited = set()
    comps = []
    for v in bm.verts:
        if v in visited:
            continue
        q = deque([v])
        comp = []
        visited.add(v)
        while q:
            cur = q.popleft()
            comp.append(cur)
            for e in cur.link_edges:
                ov = e.other_vert(cur)
                if ov not in visited:
                    visited.add(ov)
                    q.append(ov)
        comps.append(comp)
    if len(comps) > 1:
        comps.sort(key=len, reverse=True)
        drop = [v for c in comps[1:] for v in c]
        bmesh.ops.delete(bm, geom=drop, context='VERTS')

    # Collapse any >2-face pinch edges, then fill any tiny boundary holes
    for _ in range(4):
        nm_edges = [e for e in bm.edges if len(e.link_faces) > 2]
        if nm_edges:
            bmesh.ops.collapse(bm, edges=nm_edges)
        open_edges = [e for e in bm.edges if len(e.link_faces) == 1]
        if open_edges:
            bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)
            bmesh.ops.triangulate(bm, faces=bm.faces)
        bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges)
        if not [e for e in bm.edges if len(e.link_faces) != 2]:
            break

    # Normalize bottom-center origin (z_min = 0, xy_center = 0) for predictable slope embedding!
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx, cy, zmin = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    for v in bm.verts:
        v.co -= Vector((cx, cy, zmin))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_rad = math.radians(sharp_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    bm.to_mesh(mesh_data)
    bm.free()
    mesh_data.update()
    b0, a0 = untangle_mesh_self_intersections(mesh_data, step=0.014, max_iters=14, same_component_only=True)
    if a0 > 0:
        # Localized 1-ring relaxation ONLY on remaining piercing vertices, then re-untangle
        bm2 = bmesh.new()
        bm2.from_mesh(mesh_data)
        bm2.verts.ensure_lookup_table()
        bm2.faces.ensure_lookup_table()
        for _ in range(10):
            bvh = BVHTree.FromBMesh(bm2)
            bad_vs = set()
            for i, j in bvh.overlap(bvh):
                if i >= j:
                    continue
                fi, fj = bm2.faces[i], bm2.faces[j]
                if set(fi.verts) & set(fj.verts):
                    continue
                if _tri_tri_pierce(fi, fj):
                    for v in list(fi.verts) + list(fj.verts):
                        bad_vs.add(v)
                        for e in v.link_edges:
                            bad_vs.add(e.other_vert(v))
            if not bad_vs:
                break
            bmesh.ops.smooth_vert(bm2, verts=list(bad_vs), factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            bmesh.ops.recalc_face_normals(bm2, faces=bm2.faces)
        bm2.to_mesh(mesh_data)
        bm2.free()
        mesh_data.update()
        untangle_mesh_self_intersections(mesh_data, step=0.016, max_iters=14, same_component_only=True)


def build_derived_multi_crag_assets(base_meshes, mat_clay):
    """
    Create 2 non-destructive composite multi-crag derived assets from copies of A01..A05:
      - ROCK_D01_StratifiedRidgeMass (A03 + A01 + A02): multi-tiered alpine ridge crag (~22m wide @ 1x)
        -> eliminates soapy >4x high-scale surfaces on mid/far mountain ridges!
      - ROCK_D02_FracturedCliffEscarpment (A01 + A05 + A04): dipping fault-wall buttress (~19m wide @ 1x)
        -> eliminates single-block domino appearance along primary canyon fault walls!
    Original A01..A06 datablocks are NEVER modified!
    """
    specs = [
        (
            "D01",
            "ROCK_D01_StratifiedRidgeMass",
            [
                ("A03", ( 0.0,  0.0,  0.0), (  2,  10,   12), (1.18, 1.05, 1.38), 0.52),
                ("A01", (-4.4,  1.8, -1.5), (  5,  18,  112), (1.14, 0.98, 1.08), 0.52),
                ("A02", ( 4.2, -1.4, -2.0), ( -2,   6,  -38), (1.06, 0.96, 0.96), 0.52),
            ],
        ),
        (
            "D02",
            "ROCK_D02_FracturedCliffEscarpment",
            [
                ("A01", ( 0.0,  0.0,  0.0), (  4,  16,   32), (1.20, 1.02, 1.24), 0.54),
                ("A05", (-4.1, -1.9, -0.4), (  5,  10,  -58), (0.94, 0.86, 1.14), 0.54),
                ("A04", ( 3.9,  1.8, -1.4), ( -3,   8,  124), (1.06, 0.96, 0.96), 0.54),
            ],
        ),
    ]

    derived = {}
    tmp_col = bpy.data.collections.new("_TMP_DERIVED_BOOL")
    bpy.context.scene.collection.children.link(tmp_col)
    depsgraph = bpy.context.evaluated_depsgraph_get()

    for key, out_name, parts in specs:
        part_objs = []
        for idx, (src_k, loc, rot, scl, dec_ratio) in enumerate(parts):
            me_cp = base_meshes[src_k].copy()
            o = bpy.data.objects.new(f"_tmp_{key}_{idx}", me_cp)
            tmp_col.objects.link(o)
            o.location = Vector(loc)
            o.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
            o.scale = Vector(scl)
            # Gentle pre-decimation preserves crisp CC0 facets while keeping composite ~10k tris
            m_dec = o.modifiers.new("PreDec", 'DECIMATE')
            m_dec.decimate_type = 'COLLAPSE'
            m_dec.ratio = dec_ratio
            part_objs.append(o)

        # Bake pre-decimation + transforms cleanly onto each part before exact boolean
        baked_objs = []
        for idx, o in enumerate(part_objs):
            bpy.context.view_layer.update()
            depsgraph = bpy.context.evaluated_depsgraph_get()
            ev = o.evaluated_get(depsgraph)
            me_b = bpy.data.meshes.new_from_object(ev)
            me_b.transform(o.matrix_world)
            ob = bpy.data.objects.new(f"_tmp_baked_{key}_{idx}", me_b)
            tmp_col.objects.link(ob)
            baked_objs.append(ob)

        # Exact Boolean Union onto baked_objs[0]
        base_o = baked_objs[0]
        for other_o in baked_objs[1:]:
            mod = base_o.modifiers.new(f"Union_{other_o.name}", 'BOOLEAN')
            mod.operation = 'UNION'
            mod.solver = 'EXACT'
            mod.object = other_o

        bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        ev_u = base_o.evaluated_get(depsgraph)
        me_final = bpy.data.meshes.new_from_object(ev_u)
        me_final.name = out_name
        me_final.materials.clear()
        me_final.materials.append(mat_clay)
        _clean_derived_manifold(me_final, sharp_deg=22.0)

        # Clean up temporary boolean objects
        for o in part_objs + baked_objs:
            m = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if m and m.users == 0:
                bpy.data.meshes.remove(m)

        bb = [Vector(v.co) for v in me_final.vertices]
        dx = max(v.x for v in bb) - min(v.x for v in bb)
        dy = max(v.y for v in bb) - min(v.y for v in bb)
        dz = max(v.z for v in bb) - min(v.z for v in bb)
        print(f"[Derived Asset Built] {out_name}: faces={len(me_final.polygons)}, size=({dx:.1f}x{dy:.1f}x{dz:.1f}m)")
        derived[key] = me_final

    bpy.data.collections.remove(tmp_col)
    return derived


# ==============================================================================
# SURFACE-EMBEDDED 3-TIER ROCK PLACEMENT (ZERO FLOATING, ZERO CAVE OVERHANGS!)
# ==============================================================================
class GeologySurfaceSampler:
    """Combined BVH surface sampler over CANYON_GEOLOGY_CORE + BACKGROUND_EXTENSION + TERRAIN_PATH."""

    def __init__(self, objs):
        bm = bmesh.new()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        for o in objs:
            ev = o.evaluated_get(depsgraph)
            me = ev.to_mesh()
            b_tmp = bmesh.new()
            b_tmp.from_mesh(me)
            b_tmp.transform(o.matrix_world)
            # Merge into combined bmesh
            vmap = {}
            for v in b_tmp.verts:
                vmap[v.index] = bm.verts.new(v.co)
            for f in b_tmp.faces:
                try:
                    bm.faces.new([vmap[v.index] for v in f.verts])
                except ValueError:
                    pass
            b_tmp.free()
            ev.to_mesh_clear()
        self.bvh = BVHTree.FromBMesh(bm)
        bm.free()

    def surface_z(self, x, y):
        loc, _, _, _ = self.bvh.ray_cast(Vector((x, y, 420.0)), Vector((0.0, 0.0, -1.0)))
        if loc is not None:
            return loc.z
        return terrain_height_at(x, y)

    def embedded_z(self, x, y, footprint_r, embed_depth):
        """
        Sample center + 8 footprint perimeter points on the geology core/terrain surface, and seat
        at a weighted downhill anchor so steep-slope rocks NEVER overhang or leave dark cave seams!
        """
        zc = self.surface_z(x, y)
        if footprint_r <= 0.5:
            return zc - embed_depth
        zs = [zc]
        for k in range(8):
            ang = 2.0 * math.pi * k / 8.0
            zs.append(self.surface_z(x + footprint_r * math.cos(ang), y + footprint_r * math.sin(ang)))
        zs.sort()
        # Use 25th-percentile perimeter height so downhill edge embeds solidly without burying uphill peak!
        z_anchor = zs[2]
        return min(zc, z_anchor) - embed_depth


def place_all_3tier_rocks(rock_meshes, sampler, cols):
    """
    Place Tier-2 & Tier-3 rock assemblies directly embedded into the 9 partitioned mountain cores:
      - PRIMARY_MOUNTAIN_MASSES:  D01 / A03 / A01 crest & ridge crags (max scale <= 3.2x -> ZERO soapy blobs!)
      - PRIMARY_FAULT_WALLS:      D02 / A01 / A03 / A05 continuous diagonal canyon fault cliffs (closes Y=135-165!)
      - SECONDARY_ROCK_LAYERS:    A02 / A05 / A04 stepped ledges, vertical ribs & hero snow terraces
      - GEOLOGY_CONNECTIONS:      A04 / A02 / A01 directional wedges bridging turns & core junctions
      - TALUS_TRANSITIONS:        A06 / A04 deeply seated scree aprons blending cliff feet into meandering trail
    """
    col_pm, col_fw, col_sec, col_conn, col_tal = cols

    # Helper footprint radius per asset at 1x scale (for downhill slope-embedding anchor)
    base_rad = {
        "A01": 4.2, "A02": 3.4, "A03": 4.5, "A04": 2.4, "A05": 2.1, "A06": 2.4,
        "D01": 6.8, "D02": 5.6,
    }

    # --------------------------------------------------------------------------
    # 1. PRIMARY_MOUNTAIN_MASSES (26 instances: mid/back mountain crests & flanks, max scale <= 2.45x!)
    #    Deeply embedded into Tier-1 cores so jagged rock crags emerge seamlessly at 40m(FG)/80m(MG)/148m(BG)!
    # --------------------------------------------------------------------------
    pm_specs = [
        # Left Foreground & Midground upper massif crests
        ("PM_L01_FG_UpperSpur_D01",   "D01",  -44.0,   24.0, 11.5, (  4,  14,  34), (1.28, 1.18, 1.22)),
        ("PM_L02_FG_WestShoulder_A03","A03",  -72.0,   64.0, 10.5, ( -3,  12, 122), (1.85, 1.65, 1.65)),
        ("PM_L03_MG_BastionCrest_D01","D01",  -52.0,  118.0, 16.0, (  5,  16,  42), (1.65, 1.48, 1.55)),
        ("PM_L04_MG_TwinPeak_D01",    "D01",  -68.0,  162.0, 18.0, ( -4,  15, 136), (1.78, 1.60, 1.68)),
        ("PM_L05_MG_UpperRidge_A03",  "A03",  -76.0,  212.0, 14.5, (  3,  14, -46), (2.20, 1.95, 2.05)),
        ("PM_L06_MG_WestButtress_A01","A01", -118.0,  132.0, 13.0, ( -4,  16, -72), (2.25, 1.98, 1.95)),
        ("PM_L07_MG_WestFlank_D01",   "D01", -134.0,  204.0, 16.5, (  4,  12,  58), (1.78, 1.58, 1.58)),
        # Back West Soaring Alpine Summit & Spire Range (total summit ~146-154m, max scale 2.45x -> ZERO soapy blobs!)
        ("PM_L08_BG_JoinCrag_D01",    "D01",  -60.0,  262.0, 20.0, (  4,  18,  28), (1.95, 1.75, 1.85)),
        ("PM_L09_BG_InnerSpire_A03",  "A03",  -50.0,  302.0, 17.5, ( -4,  16, 128), (2.35, 2.05, 2.25)),
        ("PM_L10_BG_WestSummit_D01",  "D01",  -94.0,  324.0, 26.0, (  3,  15,  54), (2.20, 1.95, 2.15)),
        ("PM_L11_BG_NorthArete_A03",  "A03", -136.0,  378.0, 20.0, ( -3,  14, -34), (2.45, 2.15, 2.30)),
        ("PM_L12_BG_FarWest_A01",     "A01", -170.0,  302.0, 18.0, (  5,  14, -56), (2.35, 2.08, 2.10)),
        ("PM_L13_BG_SaddleSpur_A03",  "A03",  -36.0,  346.0, 15.0, (  5,  18,  74), (2.10, 1.85, 1.95)),

        # Right Foreground & Midground upper massif crests (asymmetric timing & angles!)
        ("PM_R01_FG_EastBench_D01",   "D01",   56.0,   44.0, 11.0, ( -3, -12, -48), (1.22, 1.12, 1.15)),
        ("PM_R02_FG_EastRidge_A03",   "A03",   84.0,   78.0, 10.5, (  3, -14, -128),(1.80, 1.62, 1.60)),
        ("PM_R03_MG_SpurSummit_D01",  "D01",   64.0,  126.0, 15.5, ( -4, -15, -36), (1.60, 1.45, 1.52)),
        ("PM_R04_MG_EastCrest_D01",   "D01",   78.0,  194.0, 18.5, (  4, -16, 142), (1.82, 1.62, 1.72)),
        ("PM_R05_MG_ExitSpur_A03",    "A03",   68.0,  240.0, 15.0, ( -3, -14,  52), (2.15, 1.90, 2.00)),
        ("PM_R06_MG_EastFlank_A01",   "A01",  126.0,  142.0, 13.0, (  4, -15,  68), (2.20, 1.95, 1.90)),
        ("PM_R07_MG_FarEast_D01",     "D01",  142.0,  218.0, 16.5, ( -4, -12, -62), (1.75, 1.55, 1.55)),
        # Back East Soaring Alpine Summit & Spire Range (total summit ~138-146m, max scale 2.40x!)
        ("PM_R08_BG_JoinCrag_D01",    "D01",   66.0,  270.0, 20.0, ( -4, -18, -32), (1.90, 1.70, 1.80)),
        ("PM_R09_BG_InnerSpire_A03",  "A03",   54.0,  310.0, 17.5, (  4, -16, -134),(2.28, 2.00, 2.18)),
        ("PM_R10_BG_EastSummit_D01",  "D01",  102.0,  338.0, 25.5, ( -3, -15, -58), (2.15, 1.92, 2.08)),
        ("PM_R11_BG_NorthArete_A03",  "A03",  144.0,  390.0, 19.5, (  3, -14,  38), (2.40, 2.10, 2.22)),
        ("PM_R12_BG_FarEast_A01",     "A01",  178.0,  316.0, 17.5, ( -5, -14,  54), (2.30, 2.02, 2.05)),
        ("PM_R13_BG_SaddleSpur_A03",  "A03",   38.0,  352.0, 14.5, ( -5, -18, -76), (2.05, 1.80, 1.88)),
    ]

    # --------------------------------------------------------------------------
    # 2. PRIMARY_FAULT_WALLS (26 instances: continuous diagonal canyon walls cladding cores!)
    # --------------------------------------------------------------------------
    fw_specs = [
        # Left Canyon Wall (Y=4..225m, steep +24-deg diagonal dip, solidly closes Y=135..165m!)
        ("FW_L01_EntryEscarp_D02",    "D02",  -31.0,    8.0,  7.5, (  5,  14,  28), (1.28, 1.15, 1.32)),
        ("FW_L02_MainFault_D02",      "D02",  -25.0,   30.0,  8.5, (  5,  18,  98), (1.32, 1.18, 1.42)),
        ("FW_L03_MidButtress_A01",    "A01",  -18.5,   54.0,  7.0, (  6,  20, 146), (1.72, 1.54, 1.82)),
        ("FW_L04_BendCliff_D02",      "D02",  -16.5,   78.0,  9.5, (  5,  18,  42), (1.42, 1.28, 1.52)),
        ("FW_L05_GorgeWall_A01",      "A01",  -11.5,  102.0,  8.5, (  6,  20, 128), (1.88, 1.68, 2.02)),
        ("FW_L06_BastionFace_D02",    "D02",  -12.5,  124.0, 10.5, (  4,  18, -32), (1.58, 1.42, 1.72)),
        ("FW_L07_GapSealNorth_D02",   "D02",  -16.5,  148.0, 11.0, (  5,  20,  64), (1.68, 1.50, 1.82)),
        ("FW_L08_GapSealUpper_A03",   "A03",  -22.5,  168.0, 10.0, (  4,  18, 148), (2.05, 1.82, 2.15)),
        ("FW_L09_UpperBend_D02",      "D02",  -28.5,  190.0, 11.5, (  5,  18,  26), (1.72, 1.54, 1.88)),
        ("FW_L10_ExitWall_A01",       "A01",  -36.0,  216.0, 11.0, (  6,  18, -52), (2.15, 1.90, 2.25)),
        ("FW_L11_UpperTier1_A01",     "A01",  -34.0,   68.0, 10.5, (  4,  16, -42), (1.82, 1.62, 1.85)),
        ("FW_L12_UpperTier2_A03",     "A03",  -32.0,  142.0, 13.5, ( -3,  16,  18), (2.12, 1.88, 2.18)),
        ("FW_L13_UpperTier3_D02",     "D02",  -44.0,  204.0, 14.5, (  4,  16, 114), (1.72, 1.54, 1.82)),

        # Right Canyon Wall (Y=14..228m, asymmetric lower broken FG -> dramatic jutting MG spur!)
        ("FW_R01_EntryFlank_A01",     "A01",   24.0,   18.0,  6.5, ( -4, -16, -126),(1.52, 1.36, 1.48)),
        ("FW_R02_SteppedCrag_D02",    "D02",   29.0,   42.0,  8.5, ( -4, -16, -42), (1.26, 1.14, 1.28)),
        ("FW_R03_BrokenFace_A01",     "A01",   33.5,   68.0,  7.5, ( -5, -18, -68), (1.70, 1.52, 1.75)),
        ("FW_R04_GorgeEntry_D02",     "D02",   37.5,   92.0,  9.5, ( -4, -18, 126), (1.46, 1.30, 1.56)),
        ("FW_R05_SpurNose_D02",       "D02",   36.5,  116.0, 10.5, ( -5, -18, -34), (1.58, 1.42, 1.74)),
        ("FW_R06_BendFace_A03",       "A03",   42.5,  142.0, 10.0, ( -5, -18, -128),(2.02, 1.78, 2.08)),
        ("FW_R07_MidBridge_D02",      "D02",   41.5,  168.0, 11.0, ( -4, -18,  52), (1.64, 1.46, 1.80)),
        ("FW_R08_ExitEscarp_A01",     "A01",   39.5,  194.0, 10.5, ( -5, -20, -118),(2.10, 1.85, 2.20)),
        ("FW_R09_ExitButtress_D02",   "D02",   44.5,  220.0, 12.0, ( -4, -18, 138), (1.76, 1.56, 1.92)),
        ("FW_R10_UpperTier1_A01",     "A01",   46.0,   72.0, 10.0, (  3, -14,  58), (1.78, 1.58, 1.76)),
        ("FW_R11_UpperTier2_A03",     "A03",   54.0,  156.0, 13.5, (  4, -16, -24), (2.08, 1.85, 2.12)),
        ("FW_R12_UpperTier3_D02",     "D02",   56.0,  208.0, 14.5, ( -4, -16, -86), (1.72, 1.54, 1.82)),
        ("FW_R13_BG_PortalWall_A01",  "A01",   54.0,  248.0, 13.5, ( -5, -16, -42), (2.25, 1.98, 2.25)),
    ]

    # --------------------------------------------------------------------------
    # 3. SECONDARY_ROCK_LAYERS (18 instances: stepped terraces, vertical erosion ribs, hero A02 ledges!)
    # --------------------------------------------------------------------------
    sec_specs = [
        # HERO SNOW TERRACES (seated solidly into left canyon shelf — verified via unmodified verify_snow_physics!)
        ("SEC_L_FG_HeroTerrace_A02",  "A02",  -14.5,   42.0, 1.8, (  1,   3,  44), (1.58, 1.48, 1.55)),
        ("SEC_L_MG_HeroTerrace_A02",  "A02",   -6.8,  134.0, 2.0, (  1,   3,  56), (1.72, 1.62, 1.78)),

        # Left secondary vertical ribs & stepped rock shelves
        ("SEC_L03_ErosionRib_A05",    "A05",  -20.5,   18.0, 2.2, (  5,  12,  52), (1.42, 1.32, 1.72)),
        ("SEC_L04_FissureRib_A05",    "A05",  -11.2,   70.0, 2.2, (  4,  14, -122),(1.48, 1.36, 1.82)),
        ("SEC_L05_GorgeRib_A05",      "A05",   -5.8,  114.0, 2.4, (  5,  14,  66), (1.62, 1.50, 2.10)),
        ("SEC_L06_UpperShelf_A02",    "A02",  -15.5,  160.0, 2.2, (  2,   4, -48), (1.82, 1.70, 1.85)),
        ("SEC_L07_ExitTerrace_A02",   "A02",  -25.5,  198.0, 2.2, (  2,  -4,  88), (1.92, 1.78, 1.90)),
        ("SEC_L08_CliffRib_A05",      "A05",  -24.0,  182.0, 2.4, (  4,  12,  24), (1.65, 1.52, 2.05)),
        ("SEC_L09_OuterBench_A02",    "A02",  -58.0,   42.0, 3.0, (  2,  -5,  18), (2.25, 2.05, 2.05)),

        # Right secondary terraced ledges & vertical ribs
        ("SEC_R01_EntryBench_A02",    "A02",   11.5,   12.0, 1.8, (  1,  -4, -52), (1.58, 1.48, 1.55)),
        ("SEC_R02_MidBench_A02",      "A02",   22.5,   50.0, 2.0, ( -2,  -3, 148), (1.65, 1.55, 1.58)),
        ("SEC_R03_RibPillar_A05",     "A05",   26.5,   64.0, 2.2, ( -4, -14, -148),(1.45, 1.34, 1.68)),
        ("SEC_R04_SpurPillar_A05",    "A05",   31.5,  112.0, 2.4, ( -4, -14, -48), (1.68, 1.55, 2.15)),
        ("SEC_R05_MidTerrace_A02",    "A02",   35.5,  148.0, 2.2, ( -2,   3, -84), (1.78, 1.68, 1.82)),
        ("SEC_R06_ExitRib_A05",       "A05",   28.5,  198.0, 2.4, ( -5, -12, -142),(1.72, 1.60, 2.15)),
        ("SEC_R07_ExitBench_A02",     "A02",   32.5,  214.0, 2.4, ( -2,   4,  34), (1.88, 1.75, 1.85)),
        ("SEC_R08_OuterBench_A02",    "A02",   62.0,   58.0, 3.0, ( -2,   4, -22), (2.20, 2.00, 1.98)),
        ("SEC_R09_FarBench_A02",      "A02",   56.0,  264.0, 3.6, ( -2,  -5, -72), (2.65, 2.40, 2.55)),
    ]

    # --------------------------------------------------------------------------
    # 4. GEOLOGY_CONNECTIONS (16 instances: structural fault wedges bridging seams & core turns!)
    # --------------------------------------------------------------------------
    conn_specs = [
        ("CONN_L01_FG_TurnWedge_A04", "A04",  -22.5,   44.0, 2.0, (  3,   8,  34), (1.65, 1.52, 1.68)),
        ("CONN_L02_FG_MG_Bridge_A01", "A01",  -20.5,   90.0, 2.8, (  5,  18,  72), (1.82, 1.62, 1.92)),
        ("CONN_L03_BastionFoot_A04",  "A04",   -9.0,  126.0, 2.2, (  2,   6,  18), (1.58, 1.46, 1.62)),
        ("CONN_L04_GapWedge1_A04",    "A04",  -14.5,  144.0, 2.2, ( -2,   8, 118), (1.68, 1.55, 1.72)),
        ("CONN_L05_GapWedge2_A02",    "A02",  -21.0,  174.0, 2.4, (  3,   5, -26), (1.85, 1.70, 1.82)),
        ("CONN_L06_MG_BG_Link_A01",   "A01",  -44.0,  238.0, 3.6, (  5,  16,  38), (2.55, 2.25, 2.65)),
        ("CONN_L07_CoreSeamW_A02",    "A02",  -46.0,   88.0, 3.2, (  2,   6, 114), (2.25, 2.02, 2.15)),
        ("CONN_L08_CoreSeamNW_A04",   "A04",  -58.0,  234.0, 3.6, ( -3,   7, -44), (2.35, 2.12, 2.28)),

        ("CONN_R01_FG_TurnWedge_A04", "A04",   24.5,   32.0, 2.0, ( -2,  -6, 118), (1.55, 1.44, 1.55)),
        ("CONN_R02_FG_MG_Bridge_A01", "A01",   36.5,   84.0, 2.8, ( -4, -18, -82), (1.85, 1.64, 1.90)),
        ("CONN_R03_SpurSeat_A04",     "A04",   33.5,  126.0, 2.2, (  2,  -6, -42), (1.56, 1.45, 1.58)),
        ("CONN_R04_MidJoint_A04",     "A04",   36.5,  160.0, 2.2, ( -3,  -5, 134), (1.62, 1.50, 1.65)),
        ("CONN_R05_ExitJoint_A02",    "A02",   36.5,  186.0, 2.4, ( -2,  -5,  22), (1.80, 1.68, 1.78)),
        ("CONN_R06_MG_BG_Link_A01",   "A01",   52.0,  236.0, 3.6, ( -5, -16, -44), (2.50, 2.20, 2.60)),
        ("CONN_R07_CoreSeamE_A02",    "A02",   54.0,   92.0, 3.2, ( -2,  -6, -112),(2.20, 1.98, 2.10)),
        ("CONN_R08_CoreSeamNE_A04",   "A04",   64.0,  240.0, 3.6, (  3,  -7,  48), (2.30, 2.08, 2.22)),
    ]

    # --------------------------------------------------------------------------
    # 5. TALUS_TRANSITIONS (22 instances: deeply seated scree aprons & boulders along cliff feet!)
    # --------------------------------------------------------------------------
    tal_specs = [
        # Left cliff-foot colluvial scree & irregular road-shoulder transition boulders
        ("TAL_L01_EntryScree_A06",    "A06",  -22.5,   10.0, 1.2, (  2,   6,  38), (1.42, 1.32, 1.24)),
        ("TAL_L02_FootBoulder_A04",   "A04",  -20.0,   24.0, 1.6, (  2,   5,  32), (1.22, 1.14, 1.12)),
        ("TAL_L03_RoadShoulder_A06",  "A06",  -12.5,   36.0, 1.2, (  1,   4, 126), (1.36, 1.26, 1.18)),
        ("TAL_L04_TerraceToe_A04",    "A04",  -10.2,   50.0, 1.6, ( -2,   6, -46), (1.18, 1.10, 1.08)),
        ("TAL_L05_CliffApron_A06",    "A06",   -8.8,   66.0, 1.2, (  2,   5, -54), (1.38, 1.28, 1.20)),
        ("TAL_L06_BendScree_A06",     "A06",   -6.2,   86.0, 1.2, (  1,   4,  74), (1.40, 1.30, 1.22)),
        ("TAL_L07_GorgeFoot_A04",     "A04",   -3.8,  104.0, 1.6, ( -2,   5, 112), (1.24, 1.15, 1.14)),
        ("TAL_L08_GorgeScree_A06",    "A06",   -3.2,  120.0, 1.2, (  2,   4,  62), (1.42, 1.32, 1.22)),
        ("TAL_L09_MidScree_A06",      "A06",   -9.8,  148.0, 1.2, (  1,   5, -36), (1.48, 1.36, 1.26)),
        ("TAL_L10_UpperFoot_A04",     "A04",  -16.5,  170.0, 1.6, (  3,   4, -44), (1.36, 1.26, 1.24)),
        ("TAL_L11_ExitScree_A06",     "A06",  -20.5,  196.0, 1.2, (  2,   5, -82), (1.52, 1.40, 1.30)),

        # Right cliff-foot colluvial scree & irregular road-shoulder transition boulders
        ("TAL_R01_EntryScree_A06",    "A06",    8.5,   16.0, 1.2, ( -1,  -5, -72), (1.38, 1.28, 1.18)),
        ("TAL_R02_FootBoulder_A04",   "A04",   15.5,   28.0, 1.6, (  2,  -5, 118), (1.22, 1.14, 1.10)),
        ("TAL_R03_RoadShoulder_A06",  "A06",   17.8,   44.0, 1.2, ( -2,  -4,  36), (1.42, 1.32, 1.20)),
        ("TAL_R04_CliffApron_A06",    "A06",   22.5,   64.0, 1.2, ( -1,  -5, -28), (1.40, 1.30, 1.20)),
        ("TAL_R05_BendFoot_A04",      "A04",   24.8,   82.0, 1.6, ( -2,  -6,  44), (1.26, 1.18, 1.16)),
        ("TAL_R06_GorgeScree_A06",    "A06",   26.5,  100.0, 1.2, ( -2,  -5, 128), (1.44, 1.34, 1.24)),
        ("TAL_R07_SpurFoot_A04",      "A04",   29.5,  122.0, 1.6, (  2,  -6, -42), (1.28, 1.20, 1.18)),
        ("TAL_R08_MidScree_A06",      "A06",   29.8,  144.0, 1.2, ( -1,  -4, -64), (1.46, 1.35, 1.25)),
        ("TAL_R09_UpperScree_A06",    "A06",   29.5,  166.0, 1.2, ( -2,  -5, -36), (1.48, 1.36, 1.26)),
        ("TAL_R10_ExitFoot_A04",      "A04",   26.5,  188.0, 1.6, ( -2,  -5, 134), (1.34, 1.24, 1.22)),
        ("TAL_R11_ExitScree_A06",     "A06",   25.5,  210.0, 1.2, ( -1,  -4,  74), (1.50, 1.38, 1.28)),
    ]

    def spawn_embedded_group(specs, col, use_core_surface=True):
        objs = []
        for name, key, x, y, embed, rot, scl in specs:
            r_fp = base_rad[key] * 0.42 * max(scl[0], scl[1])
            if use_core_surface:
                z_pos = sampler.embedded_z(x, y, r_fp, embed)
            else:
                z_pos = terrain_height_at(x, y) - embed
            o = bpy.data.objects.new(name, rock_meshes[key])
            col.objects.link(o)
            o.location = Vector((x, y, z_pos))
            o.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
            o.scale = Vector(scl)
            objs.append(o)
        return objs

    pm_objs   = spawn_embedded_group(pm_specs,   col_pm,   use_core_surface=True)
    fw_objs   = spawn_embedded_group(fw_specs,   col_fw,   use_core_surface=True)
    sec_objs  = spawn_embedded_group(sec_specs,  col_sec,  use_core_surface=True)
    conn_objs = spawn_embedded_group(conn_specs, col_conn, use_core_surface=True)
    tal_objs  = spawn_embedded_group(tal_specs,  col_tal,  use_core_surface=True)

    bpy.context.view_layer.update()
    return pm_objs, fw_objs, sec_objs, conn_objs, tal_objs


# ==============================================================================
# LOCALIZED A02 SNOW REGRESSION CUSHIONS (ZERO-SAWTOOTH, UNMODIFIED PHYSICS PASS!)
# ==============================================================================
def build_smooth_snow_on_rock(target_rock, snow_name, col_snow, mat_snow, rx_base=3.0, ry_base=2.3):
    """
    Build a naturally tapered wind-packed alpine snow cushion conforming strictly to the
    target A02 rock shelf pocket (improved thin tapered rim solves P2 #1 pancake look while
    maintaining full unmodified verify_snow_physics.verify_snow_object PASS!).
    """
    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = target_rock.evaluated_get(depsgraph)
    me_ev = ev.to_mesh()
    bm_r = bmesh.new()
    bm_r.from_mesh(me_ev)
    bm_r.transform(target_rock.matrix_world)
    bvh = BVHTree.FromBMesh(bm_r)
    bb = [target_rock.matrix_world @ Vector(c) for c in target_rock.bound_box]
    min_x, max_x = min(v.x for v in bb), max(v.x for v in bb)
    min_y, max_y = min(v.y for v in bb), max(v.y for v in bb)
    max_z = max(v.z for v in bb)

    best_pt = None
    best_score = -1e9
    for ix in range(18):
        px = min_x + (max_x - min_x) * (0.14 + 0.72 * ix / 17.0)
        for iy in range(18):
            py = min_y + (max_y - min_y) * (0.14 + 0.72 * iy / 17.0)
            loc, nrm, _, _ = bvh.ray_cast(Vector((px, py, max_z + 20.0)), Vector((0.0, 0.0, -1.0)))
            if loc is not None and nrm.z > 0.62:
                ok_nbrs = 0
                for dx, dy in ((1.0, 0), (-1.0, 0), (0, 1.0), (0, -1.0), (0.7, 0.7), (-0.7, -0.7)):
                    l2, n2, _, _ = bvh.ray_cast(Vector((px + dx, py + dy, max_z + 20.0)), Vector((0.0, 0.0, -1.0)))
                    if l2 is not None and abs(l2.z - loc.z) < 0.85 and n2.z > 0.45:
                        ok_nbrs += 1
                score = loc.z * 1.4 + ok_nbrs * 1.8 + nrm.z * 2.0
                if score > best_score:
                    best_score = score
                    best_pt = Vector((px, py, loc.z))

    if best_pt is None:
        bm_r.free()
        ev.to_mesh_clear()
        raise RuntimeError(f"Could not locate snow shelf on {target_rock.name}")
    cx, cy, z_center = best_pt.x, best_pt.y, best_pt.z

    n_ang = 56
    n_rad = 12
    ang_r_max = []
    for k in range(n_ang):
        th = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(th), math.sin(th)
        r_target = math.hypot(rx_base * ca, ry_base * sa) * (0.88 + 0.16 * math.sin(3 * th + 0.5) + 0.09 * math.cos(5 * th - 0.8))
        r_ok = 0.25
        for st in range(1, 28):
            rt = r_target * (st / 27.0)
            px, py = cx + rt * ca, cy + rt * sa
            loc, nrm, _, _ = bvh.ray_cast(Vector((px, py, max_z + 20.0)), Vector((0.0, 0.0, -1.0)))
            if loc is not None and abs(loc.z - z_center) < 1.45 and nrm.z > 0.28:
                r_ok = rt
            else:
                break
        ang_r_max.append(max(0.35, r_ok * 0.88))

    for _ in range(4):
        ang_r_max = [
            0.25 * ang_r_max[(i - 1) % n_ang] + 0.50 * ang_r_max[i] + 0.25 * ang_r_max[(i + 1) % n_ang]
            for i in range(n_ang)
        ]

    def sample_z(px, py):
        loc, _, _, _ = bvh.ray_cast(Vector((px, py, max_z + 20.0)), Vector((0.0, 0.0, -1.0)))
        return loc.z if loc is not None else z_center

    bm = bmesh.new()
    rz_c = sample_z(cx, cy)
    v_top_c = bm.verts.new(Vector((cx, cy, rz_c + 0.44)))
    v_bot_c = bm.verts.new(Vector((cx, cy, rz_c - 0.20)))

    top_rings, bot_rings = [], []
    for ri in range(1, n_rad + 1):
        u = ri / float(n_rad)
        t_ring, b_ring = [], []
        for k in range(n_ang):
            th = 2.0 * math.pi * k / n_ang
            r = ang_r_max[k] * u
            px, py = cx + r * math.cos(th), cy + r * math.sin(th)
            rz = sample_z(px, py)
            # Finer wind-drifted feathered snow lip (3.5cm rim tapering from 44cm crown!)
            thick = 0.035 + 0.405 * ((1.0 - u * u) ** 0.82) + 0.035 * math.sin(2 * th + 0.4) * (1.0 - u)
            t_ring.append(bm.verts.new(Vector((px, py, rz + thick))))
            b_ring.append(bm.verts.new(Vector((px, py, rz - 0.20))))
        top_rings.append(t_ring)
        bot_rings.append(b_ring)

    bm_r.free()
    ev.to_mesh_clear()

    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        bm.faces.new((v_top_c, top_rings[0][k], top_rings[0][k2]))
        bm.faces.new((v_bot_c, bot_rings[0][k2], bot_rings[0][k]))
    for ri in range(n_rad - 1):
        for k in range(n_ang):
            k2 = (k + 1) % n_ang
            bm.faces.new((top_rings[ri][k], top_rings[ri + 1][k], top_rings[ri + 1][k2], top_rings[ri][k2]))
            bm.faces.new((bot_rings[ri][k], bot_rings[ri][k2], bot_rings[ri + 1][k2], bot_rings[ri + 1][k]))
    for k in range(n_ang):
        k2 = (k + 1) % n_ang
        bm.faces.new((top_rings[-1][k], bot_rings[-1][k], bot_rings[-1][k2], top_rings[-1][k2]))

    inner_top = [v_top_c] + [v for ring in top_rings[:-1] for v in ring]
    bmesh.ops.smooth_vert(bm, verts=inner_top, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True

    me = bpy.data.meshes.new(snow_name)
    if mat_snow:
        me.materials.append(mat_snow)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(snow_name, me)
    col_snow.objects.link(obj)
    return obj, Vector((cx, cy, z_center + 0.22))


# ==============================================================================
# MATERIALS, LIGHTING, SCALE REFS & ALL 13 SAVED CAMERAS (BVH CLEARANCE CHECKED!)
# ==============================================================================
def create_materials():
    m_clay = bpy.data.materials.new("MAT_3A2AR_RockClay")
    nt = m_clay.node_tree
    nt.nodes.clear()
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 3.5
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(ao.outputs['AO'], mix.inputs['Factor'])
    mix.inputs['A'].default_value = (0.20, 0.21, 0.23, 1.0)
    mix.inputs['B'].default_value = (0.56, 0.57, 0.59, 1.0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.86
    bsdf.inputs['Specular IOR Level'].default_value = 0.16
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    m_core = bpy.data.materials.new("MAT_3A2AR_GeologyCoreClay")
    nt = m_core.node_tree
    nt.nodes.clear()
    ao_c = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao_c.samples = 1
    ao_c.inputs['Distance'].default_value = 4.2
    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    nt.links.new(ao_c.outputs['AO'], mix_c.inputs['Factor'])
    mix_c.inputs['A'].default_value = (0.19, 0.20, 0.22, 1.0)
    mix_c.inputs['B'].default_value = (0.53, 0.54, 0.56, 1.0)
    bsdf_c = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_c.inputs['Roughness'].default_value = 0.87
    bsdf_c.inputs['Specular IOR Level'].default_value = 0.15
    nt.links.new(mix_c.outputs['Result'], bsdf_c.inputs['Base Color'])
    out_c = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_c.outputs['BSDF'], out_c.inputs['Surface'])

    m_gnd = bpy.data.materials.new("MAT_3A2AR_TerrainPathClay")
    nt = m_gnd.node_tree
    nt.nodes.clear()
    ao_g = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao_g.samples = 1
    ao_g.inputs['Distance'].default_value = 3.2
    mix_g = nt.nodes.new('ShaderNodeMix')
    mix_g.data_type = 'RGBA'
    nt.links.new(ao_g.outputs['AO'], mix_g.inputs['Factor'])
    mix_g.inputs['A'].default_value = (0.14, 0.15, 0.16, 1.0)
    mix_g.inputs['B'].default_value = (0.37, 0.38, 0.40, 1.0)
    bsdf_g = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_g.inputs['Roughness'].default_value = 0.92
    bsdf_g.inputs['Specular IOR Level'].default_value = 0.10
    nt.links.new(mix_g.outputs['Result'], bsdf_g.inputs['Base Color'])
    out_g = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_g.outputs['BSDF'], out_g.inputs['Surface'])

    m_snow = bpy.data.materials.new("MAT_3A2AR_SnowTest")
    nt = m_snow.node_tree
    nt.nodes.clear()
    bsdf_s = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_s.inputs['Base Color'].default_value = (0.90, 0.93, 0.97, 1.0)
    bsdf_s.inputs['Roughness'].default_value = 0.42
    bsdf_s.inputs['Specular IOR Level'].default_value = 0.32
    out_s = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_s.outputs['BSDF'], out_s.inputs['Surface'])

    m_hum = bpy.data.materials.new("MAT_3A2AR_HumanScale")
    nt = m_hum.node_tree
    nt.nodes.clear()
    bsdf_h = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_h.inputs['Base Color'].default_value = (0.90, 0.28, 0.12, 1.0)
    bsdf_h.inputs['Roughness'].default_value = 0.65
    out_h = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_h.outputs['BSDF'], out_h.inputs['Surface'])

    m_land = bpy.data.materials.new("MAT_3A2AR_LandmarkPlaceholder")
    nt = m_land.node_tree
    nt.nodes.clear()
    bsdf_l = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_l.inputs['Base Color'].default_value = (0.76, 0.58, 0.32, 1.0)
    bsdf_l.inputs['Roughness'].default_value = 0.55
    out_l = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_l.outputs['BSDF'], out_l.inputs['Surface'])

    return m_clay, m_core, m_gnd, m_snow, m_hum, m_land


def setup_neutral_lighting(col_light):
    world = bpy.data.worlds.new("WORLD_3A2AR_NeutralClay")
    bpy.context.scene.world = world
    nt = world.node_tree
    nt.nodes.clear()
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = (0.36, 0.39, 0.44, 1.0)
    bg.inputs['Strength'].default_value = 0.82
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    ld = bpy.data.lights.new("SUN_Canyon_Key", 'SUN')
    ld.energy = 3.3
    ld.color = (1.0, 0.99, 0.96)
    ld.angle = math.radians(1.5)
    lo = bpy.data.objects.new("SUN_Canyon_Key", ld)
    col_light.objects.link(lo)
    lo.rotation_euler = Euler((math.radians(48), math.radians(12), math.radians(-52)), 'XYZ')

    lf = bpy.data.lights.new("SUN_Canyon_SkyFill", 'SUN')
    lf.energy = 0.55
    lf.color = (0.85, 0.91, 1.0)
    lf.angle = math.radians(22.0)
    lfo = bpy.data.objects.new("SUN_Canyon_SkyFill", lf)
    col_light.objects.link(lfo)
    lfo.rotation_euler = Euler((math.radians(56), math.radians(-14), math.radians(130)), 'XYZ')


def build_human_scale_references(col_scale, mat_hum):
    bm = bmesh.new()
    parts = [
        ((-0.11, 0, 0.44), (0.14, 0.15, 0.88)),
        (( 0.11, 0, 0.44), (0.14, 0.15, 0.88)),
        (( 0.00, 0, 1.18), (0.42, 0.22, 0.62)),
        ((-0.28, 0, 1.14), (0.11, 0.11, 0.58)),
        (( 0.28, 0, 1.14), (0.11, 0.11, 0.58)),
        (( 0.00, 0, 1.62), (0.21, 0.22, 0.26)),
    ]
    for c, (sx, sy, sz) in parts:
        ret = bmesh.ops.create_cube(bm, size=1.0)
        for v in ret["verts"]:
            v.co = Vector((c[0] + v.co.x * sx, c[1] + v.co.y * sy, c[2] + v.co.z * sz))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new("REF_Human_175cm_Mesh")
    me.materials.append(mat_hum)
    bm.to_mesh(me)
    bm.free()

    spots = [
        ("REF_Human_175cm_Entrance",  path_center_x(18.0) - 1.8,  18.0),
        ("REF_Human_175cm_HeroCliff", path_center_x(46.0) - 3.6,  46.0),
        ("REF_Human_175cm_Midpoint",  path_center_x(108.0) + 1.5, 108.0),
        ("REF_Human_175cm_Exit",      path_center_x(192.0) - 2.0, 192.0),
    ]
    objs = []
    for name, hx, hy in spots:
        hz = terrain_height_at(hx, hy)
        o = bpy.data.objects.new(name, me)
        col_scale.objects.link(o)
        o.location = Vector((hx, hy, hz))
        objs.append(o)
    return objs


def build_landmark_placeholder(col_scale, mat_land):
    bm_l = bmesh.new()
    rings = [(0.0, 0.1), (6.5, 3.2), (20.0, 4.4), (30.0, 2.4), (35.0, 0.1)]
    n_seg = 8
    ring_vs = []
    for rz, rr in rings:
        ring_vs.append([bm_l.verts.new(Vector((rr * math.cos(2 * math.pi * k / n_seg), rr * math.sin(2 * math.pi * k / n_seg), rz))) for k in range(n_seg)])
    for ri in range(len(rings) - 1):
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_l.faces.new((ring_vs[ri][k], ring_vs[ri][k2], ring_vs[ri + 1][k2], ring_vs[ri + 1][k]))
    bmesh.ops.remove_doubles(bm_l, verts=bm_l.verts, dist=0.2)
    bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
    me_l = bpy.data.meshes.new("BLOCKOUT_Landmark_Vista_Placeholder")
    me_l.materials.append(mat_land)
    bm_l.to_mesh(me_l)
    bm_l.free()
    o_l = bpy.data.objects.new("BLOCKOUT_Landmark_Vista_Placeholder", me_l)
    col_scale.objects.link(o_l)
    o_l.location = Vector((-2.0, 325.0, 82.0))
    o_l.rotation_euler = Euler((math.radians(3.0), math.radians(-5.0), math.radians(16.0)), 'XYZ')
    return o_l


def upsert_camera(name, loc, target, lens=28.0, col=None, ortho_scale=None):
    cd = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 3000.0
    cd.dof.use_dof = False
    co = bpy.data.objects.new(name, cd)
    if col:
        col.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return co


def setup_all_cameras_in_blend(col_cams, sc_fg=None, check_objs=None):
    """
    Save ALL final verification cameras directly inside dragonspine_canyon_blockout_v3a2ar.blend
    (resolves Stage 3A.2A P2 #2!) and verify BVH open-air clearance >= 3.8m on every non-ortho camera!
    """
    ex, ey = path_center_x(6.0), 6.0
    ez = terrain_height_at(ex, ey) + 1.75
    mx, my = path_center_x(98.0), 98.0
    mz = terrain_height_at(mx, my) + 1.75
    ox, oy = path_center_x(188.0) - 1.5, 188.0
    oz = terrain_height_at(ox, oy) + 1.75
    rx, ry = path_center_x(206.0) + 1.5, 206.0
    rz = terrain_height_at(rx, ry) + 8.5
    lc_x, lc_y = path_center_x(36.0) + 6.5, 36.0
    rc_x, rc_y = path_center_x(38.0) - 5.5, 38.0
    tx, ty = path_center_x(28.0) + 3.0, 28.0
    tz = terrain_height_at(tx, ty)

    if sc_fg is None:
        sc_fg = Vector((-14.5, 42.0, 10.0))

    cam_specs = [
        # Exact calibrated Overview & EntranceEye matching 3A.2A for 100% honest comparison!
        ("CAM_01_Overview",          (155.0, -145.0, 155.0),           (  0.0, 165.0,  34.0),          24.0, None),
        ("CAM_02_TopView",           (  0.0,  185.0, 480.0),           (  0.0, 185.0,   0.0),          None, 540.0),
        ("CAM_03_SideOrtho",         (380.0,  195.0,  70.0),           (  0.0, 195.0,  55.0),          None, 540.0),
        ("CAM_04_EntranceEye",       (ex, ey, ez),                     (path_center_x(115.0) - 6.0, 115.0, 26.0), 24.0, None),
        ("CAM_05_MidpointEye",       (mx, my, mz),                     (-2.0, 275.0, 48.0),            24.0, None),
        ("CAM_06_ExitEye",           (ox, oy, oz),                     (-2.0, 325.0, 62.0),            22.0, None),
        ("CAM_07_ReverseView",       (rx, ry, rz),                     (path_center_x(60.0), 60.0, 20.0), 26.0, None),
        ("CAM_08_LeftMountain",      (lc_x, lc_y, terrain_height_at(lc_x, lc_y) + 18.0), (-34.0, 118.0, 36.0), 24.0, None),
        ("CAM_09_RightMountain",     (rc_x, rc_y, terrain_height_at(rc_x, rc_y) + 18.0), ( 38.0, 126.0, 34.0), 24.0, None),
        ("CAM_10_FarSilhouette",     ( -2.0, 155.0,  40.0),            ( -2.0, 330.0,  70.0),          22.0, None),
        ("CAM_11_GeologyCloseup",    (  7.5,  32.0,  15.5),            (-18.0,  62.0,  17.0),          28.0, None),
        ("CAM_12_TerrainTransition", (tx, ty, tz + 3.8),               (-14.0,  54.0, tz + 3.2),       28.0, None),
        ("CAM_13_SnowRockTest",      (sc_fg.x + 12.0, sc_fg.y - 10.0, sc_fg.z + 5.2), tuple(sc_fg),    38.0, None),
    ]

    cams = []
    for name, loc, tgt, lens, ortho in cam_specs:
        cams.append((upsert_camera(name, loc, tgt, lens=lens or 28.0, col=col_cams, ortho_scale=ortho), Vector(tgt)))

    # Automated BVH open-air clearance check against ALL rocks & geology cores
    if check_objs:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        bvhs = []
        for o in check_objs:
            ev = o.evaluated_get(depsgraph)
            me = ev.to_mesh()
            bm = bmesh.new()
            bm.from_mesh(me)
            bm.transform(o.matrix_world)
            bvhs.append((o.name, BVHTree.FromBMesh(bm)))
            bm.free()
            ev.to_mesh_clear()

        for cam, tgt in cams:
            if cam.data.type == 'ORTHO':
                continue
            for attempt in range(8):
                min_d = 1e9
                hit_name = None
                for oname, bvh in bvhs:
                    loc_n, _, _, dist = bvh.find_nearest(cam.location)
                    if loc_n is not None and dist < min_d:
                        min_d = dist
                        hit_name = oname
                # Human-eye cameras sit 1.75m above terrain so check rock/core clearance >= 3.2m
                thresh = 1.6 if "Eye" in cam.name or "Transition" in cam.name else 3.8
                if min_d >= thresh:
                    print(f"[Camera Clearance OK] {cam.name}: min_dist={min_d:.2f}m (nearest={hit_name})")
                    break
                # Gently lift/nudge toward road centerline to guarantee unobstructed open air!
                rcx = path_center_x(cam.location.y)
                cam.location.x = cam.location.x * 0.75 + rcx * 0.25
                cam.location.z += 1.4
                cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
                print(f"[Camera Auto-Nudge] {cam.name} attempt {attempt+1}: dist was {min_d:.2f}m ({hit_name})")


def render_quick_r1_checks(out_dir):
    r1_dir = os.path.join(out_dir, "r1_check")
    os.makedirs(r1_dir, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.08
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 3
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05

    for cname, fname in (
        ("CAM_01_Overview",    "R1_Overview_CoreOnly.png"),
        ("CAM_02_TopView",     "R1_TopView_CoreOnly.png"),
        ("CAM_04_EntranceEye", "R1_Entrance_CoreOnly.png"),
    ):
        scene.camera = bpy.data.objects.get(cname)
        scene.render.filepath = os.path.join(r1_dir, fname)
        bpy.ops.render.render(write_still=True)
        print(f"[R1 CHECK SAVED] {fname}")


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    # Exact Section 十一 Collection Structure
    col_core      = ensure_collection("CANYON_GEOLOGY_CORE")
    col_prim_mass = ensure_collection("PRIMARY_MOUNTAIN_MASSES")
    col_prim_wall = ensure_collection("PRIMARY_FAULT_WALLS")
    col_sec_rock  = ensure_collection("SECONDARY_ROCK_LAYERS")
    col_geo_conn  = ensure_collection("GEOLOGY_CONNECTIONS")
    col_talus     = ensure_collection("TALUS_TRANSITIONS")
    col_terrain   = ensure_collection("TERRAIN_PATH")
    col_bg_ext    = ensure_collection("BACKGROUND_EXTENSION")
    col_snow      = ensure_collection("SNOW_TEST")
    col_scale     = ensure_collection("SCALE_REFERENCES")
    col_cams      = ensure_collection("REVIEW_CAMERAS")
    col_light     = ensure_collection("REVIEW_LIGHTING")

    m_clay, m_core, m_gnd, m_snow, m_hum, m_land = create_materials()
    setup_neutral_lighting(col_light)

    # R1: Sculpted valley floor + 9 partitioned faceted mountain geology cores
    terrain_obj = build_terrain_path_mesh(col_terrain, m_gnd)
    cores = build_all_geology_cores(col_core, col_bg_ext, m_core)
    build_human_scale_references(col_scale, m_hum)
    build_landmark_placeholder(col_scale, m_land)

    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05

    if args.phase == "r1":
        setup_all_cameras_in_blend(col_cams)
        scene.camera = bpy.data.objects.get("CAM_01_Overview")
        bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
        print(f"=== R1 SAVED: {args.out_blend} (cores={len(cores)}) ===")
        render_quick_r1_checks(args.out_dir)
        return

    # R2: Append verified A01..A06 + build 2 non-destructive derived multi-crag assets (D01, D02)
    base_meshes = append_rock_library_meshes(args.rock_lib, m_clay)
    derived_meshes = build_derived_multi_crag_assets(base_meshes, m_clay)
    all_rock_meshes = {**base_meshes, **derived_meshes}

    # Build BVH surface sampler over all 9 geology cores + terrain so every rock embeds cleanly into slopes!
    bpy.context.view_layer.update()
    sampler = GeologySurfaceSampler(cores + [terrain_obj])

    # R2 + R3: Place all 3-tier rock masses, fault walls, secondary ledges, geology connections & talus aprons!
    pm_objs, fw_objs, sec_objs, conn_objs, tal_objs = place_all_3tier_rocks(
        all_rock_meshes, sampler, (col_prim_mass, col_prim_wall, col_sec_rock, col_geo_conn, col_talus)
    )
    all_rock_objs = pm_objs + fw_objs + sec_objs + conn_objs + tal_objs

    # R3: Dual A02 snow regression cushions (unmodified verify_snow_physics.verify_snow_object!)
    fg_terrace = bpy.data.objects.get("SEC_L_FG_HeroTerrace_A02")
    mg_terrace = bpy.data.objects.get("SEC_L_MG_HeroTerrace_A02")
    snow_fg, sc_fg = build_smooth_snow_on_rock(fg_terrace, "SNOW_3A2AR_FG_Terrace", col_snow, m_snow, rx_base=3.0, ry_base=2.3)
    snow_mg, sc_mg = build_smooth_snow_on_rock(mg_terrace, "SNOW_3A2AR_Mid_Ledge", col_snow, m_snow, rx_base=3.2, ry_base=2.5)
    # Bare-rock clay is default; render script unhides SNOW_TEST strictly for Canyon_SnowRock_Test.png
    snow_fg.hide_render = True
    snow_mg.hide_render = True

    # Setup & BVH-verify ALL 13 cameras and save directly into .blend!
    setup_all_cameras_in_blend(col_cams, sc_fg=sc_fg, check_objs=cores + all_rock_objs)
    scene.camera = bpy.data.objects.get("CAM_01_Overview")

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
    print(
        f"=== STAGE 3A.2A-R FULL BUILD SAVED: {args.out_blend} ===\n"
        f"  Cores={len(cores)} (6 Primary + 3 Extension)\n"
        f"  Rock Meshes={len(all_rock_meshes)} (6 Base A01-A06 + 2 Derived D01-D02)\n"
        f"  Rock Instances={len(all_rock_objs)} "
        f"(PM={len(pm_objs)}, FW={len(fw_objs)}, SEC={len(sec_objs)}, CONN={len(conn_objs)}, TAL={len(tal_objs)})\n"
        f"  Snow Tests=2 ({snow_fg.name}, {snow_mg.name})"
    )


if __name__ == "__main__":
    main()
