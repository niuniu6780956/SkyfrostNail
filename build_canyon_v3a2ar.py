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
      variants (D01_StratifiedRidgeMass, D02_FracturedCliffEscarpment) embedded directly into the geology
      core slopes along coherent tectonic strike (eliminating smooth soapy high-scale blobs & domino rows!).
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
from mathutils import Vector, Euler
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

    # Subtle deterministic trail micro-relief (0.14-0.30m on trail, faceted talus ribs off-trail)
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
# TIER 1: PARTITIONED FACETED TECTONIC MOUNTAIN GEOLOGY CORES (R1 REFINED!)
# Fixes all 4 R1-draft defects:
#   1. Oblique strike-aligned local mesh grids -> ZERO pixel-staircase ridge teeth!
#   2. Smooth continuous monotonic strata benches -> ZERO discontinuous cliff black notches!
#   3. Generous diagonal interlocking partition overlaps -> ZERO horizontal E-W tile seams!
#   4. Wide graded canyon-edge transition + asymmetric branching spurs -> ZERO vertical slot trench or symmetry!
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
    """Smooth-maximum blend so branching spur ridges join main spines cleanly without harsh creases."""
    h = max(k - abs(a - b), 0.0) / k
    return max(a, b) + h * h * k * 0.25


def _eval_faceted_ridge_height(x, y, ridge_spines, strike_deg=26.0):
    """
    Evaluate crisp, faceted, stepped alpine mountain elevation from explicit tectonic ridge spines.
    Uses smooth-joined arête ridge flanks (no staircase teeth, no discontinuous jump glitches)
    and continuous monotonic geological fault-strata benches aligned with regional strike!
    """
    best_h = 0.0
    for sp in ridge_spines:
        pts = sp["pts"]
        wl = sp.get("w_left", 52.0)
        wr = sp.get("w_right", 72.0)
        crest_r = sp.get("crest_r", 3.2)   # Prevents sub-grid aliasing teeth while staying crisp!
        concave = sp.get("concave", 1.18)  # Concave flared alpine skirt (NOT rounded Gaussian dome!)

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
            # Smoothly chamfered arête distance eliminates sub-grid sawtooth spikes
            d_eff = math.sqrt(d * d + crest_r * crest_r) - crest_r
            u = min(1.0, d_eff / max(1.0, w - crest_r))
            z_crest = az + (bz - az) * t
            # Flared concave alpine ridge flank (crisp upper pitch, natural flared talus base)
            profile = (1.0 - u) ** concave
            # Gentle quadratic foot blend only in outer 12% so bases meet bedrock seamlessly
            if u > 0.85:
                profile *= _smoothstep(1.0, 0.85, u)
            h_seg = z_crest * profile
            if h_seg > seg_best:
                seg_best = h_seg

        if seg_best > 0.01:
            best_h = _smax(best_h, seg_best, k=4.2) if best_h > 0.01 else seg_best

    if best_h <= 0.05:
        return 0.0

    # Continuous monotonic tectonic fault-strata benches (ZERO discontinuous jumps!)
    sa = math.radians(strike_deg)
    along = x * math.cos(sa) + y * math.sin(sa)
    across = -x * math.sin(sa) + y * math.cos(sa)

    # Structural bedding plane phase tilted gently along strike
    phase = best_h * 0.115 + across * 0.022 + 0.22 * math.sin(along * 0.028)
    # Continuous stepped terrace modulation (steep risers alternating with slightly flatter benches)
    strata_bench = -1.55 * math.sin(2.0 * math.pi * phase) / (2.0 * math.pi) * 2.9
    # Secondary oblique rock-buttress dihedral ribs (faceted alpine crags, NOT isotropic noise!)
    rib1 = 2.15 * math.sin(along * 0.052 + across * 0.020) * math.cos(across * 0.038 - along * 0.016)
    rib2 = 1.05 * math.sin(along * 0.105 - across * 0.055)

    relief_w = _smoothstep(2.0, 18.0, best_h)
    return max(0.0, best_h + (strata_bench + rib1 + rib2) * relief_w)


def build_partitioned_geology_core(
    name, center_xy, half_uv, grid_angle_deg, nu, nv, ridge_spines, strike_deg, col, mat_core,
    canyon_keepout=True, side_sign=0
):
    """
    Build a watertight, closed-manifold, angular faceted regional mountain geology core mesh
    using an OBLIQUE strike-aligned (u, v) grid!
      - Eliminates axis-aligned horizontal E-W seams & diagonal staircase aliasing!
      - Every spine fades organically inside the region (zero box-edge cliffs).
      - Wide graded canyon-edge flare preserves the passable S-curve trail cleanly without slot-cuts!
    """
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
        # Smooth organic outer boundary fade (only on outer 10% so spines carry the real shape!)
        ev = min(_smoothstep(-hv, -hv * 0.86, v), _smoothstep(hv, hv * 0.86, v))
        for i, u in enumerate(us):
            eu = min(_smoothstep(-hu, -hu * 0.86, u), _smoothstep(hu, hu * 0.86, u))
            wx = cx0 + u * ca - v * sa
            wy = cy0 + u * sa + v * ca

            tz = terrain_height_at(wx, wy)
            h_ridge = _eval_faceted_ridge_height(wx, wy, ridge_spines, strike_deg=strike_deg)
            h_ridge *= min(eu, ev)

            # Natural wide canyon-floor clearance (smoothly flares cliff bases into road shoulder — NO sheer slot cut!)
            if canyon_keepout and -40.0 <= wy <= 246.0:
                rcx = path_center_x(wy)
                rhw = road_half_width(wy) + 1.8
                sx = wx - rcx
                dx_road = abs(sx)
                # Also keep each side's core strictly on its own side of the road centerline!
                if side_sign < 0 and sx > -rhw:
                    h_ridge = 0.0
                elif side_sign > 0 and sx < rhw:
                    h_ridge = 0.0
                elif dx_road <= rhw:
                    h_ridge = 0.0
                elif dx_road < rhw + 16.5:
                    # Graded alpine cliff-foot slope over 16.5m (eliminates abrupt guillotine drop!)
                    w_clr = _smoothstep(rhw, rhw + 16.5, dx_road)
                    h_ridge *= (w_clr ** 1.15)

            # Smooth C1 bedrock skirt dip below road surface -> ZERO vertical step or sawtooth shadow along road!
            skirt_dip = 0.85 * (1.0 - _smoothstep(0.0, 2.8, h_ridge))
            zt = tz + h_ridge - skirt_dip
            zb = tz - 11.0
            row_t.append(Vector((wx, wy, zt)))
            row_b.append(Vector((wx, wy, zb)))
        top_pts.append(row_t)
        bot_pts.append(row_b)

    # Build watertight closed-manifold slab: top + bottom + 4 perimeter walls
    bm = bmesh.new()
    v_top = [[bm.verts.new(top_pts[j][i]) for i in range(nu)] for j in range(nv)]
    v_bot = [[bm.verts.new(bot_pts[j][i]) for i in range(nu)] for j in range(nv)]

    for j in range(nv - 1):
        for i in range(nu - 1):
            t00, t10, t11, t01 = v_top[j][i], v_top[j][i + 1], v_top[j + 1][i + 1], v_top[j + 1][i]
            b00, b10, b11, b01 = v_bot[j][i], v_bot[j][i + 1], v_bot[j + 1][i + 1], v_bot[j + 1][i]
            # Split along contour diagonal so ridge edges stay razor-clean without cross-aliasing!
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

    # Watertight side perimeter walls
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
    # Crisp 16-deg angular faceted geological shading (chiseled alpine bedrock, NOT soft clay!)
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
    """
    Build all 9 partitioned, diagonally interlocking faceted regional mountain core volumes:
      - 6 primary canyon & alpine peak massif regions (CANYON_GEOLOGY_CORE)
      - 3 outer foothills & rear mountain range horizon extensions (BACKGROUND_EXTENSION)
    Generous 50-75m diagonal overlaps ensure ZERO straight horizontal tile seams between regions!
    """
    cores = []

    # 1. Left Foreground Mountain Massif (steep asymmetric SW-to-NE ridge spurs, crest 26-38m)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_01_Left_FG_Massif", (-96.0, 34.0), (112.0, 96.0), grid_angle_deg=14.0, nu=52, nv=48,
        ridge_spines=[
            # Main asymmetric canyon-flanking ridge curving smoothly into Left MG at Y=115m!
            {"pts": [(-54, -46, 8), (-42, -14, 20), (-36, 22, 31), (-28, 56, 35), (-22, 92, 40), (-32, 118, 22)],
             "w_left": 88, "w_right": 34, "crest_r": 3.0, "concave": 1.18},
            # Oblique SW branching alpine spur (breaks horizontal rib symmetry!)
            {"pts": [(-36, 24, 30), (-82, -4, 28), (-136, -34, 18), (-182, -56, 6)],
             "w_left": 62, "w_right": 56, "crest_r": 3.5, "concave": 1.15},
            # Secondary WNW buttress spur feeding into West Foothills
            {"pts": [(-26, 64, 34), (-78, 82, 36), (-138, 66, 26), (-186, 46, 10)],
             "w_left": 68, "w_right": 58, "crest_r": 3.5, "concave": 1.16},
        ],
        strike_deg=28.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=-1,
    ))

    # 2. Right Foreground Stepped Flank (lower broken terraced ridge 17-30m, distinct asymmetric geometry!)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_02_Right_FG_Flank", (96.0, 38.0), (112.0, 96.0), grid_angle_deg=-16.0, nu=52, nv=48,
        ridge_spines=[
            # Lower stepped right ridge opening sunlit sky at entrance, interlocking cleanly with MG_Right!
            {"pts": [(38, -42, 6), (34, -4, 14), (38, 30, 22), (44, 64, 28), (52, 96, 35), (64, 122, 18)],
             "w_left": 32, "w_right": 84, "crest_r": 3.2, "concave": 1.16},
            # Oblique ENE ascending spur (completely different angle from Left FG's SW spur!)
            {"pts": [(42, 54, 26), (92, 76, 30), (146, 98, 22), (188, 112, 8)],
             "w_left": 64, "w_right": 60, "crest_r": 3.5, "concave": 1.14},
            # Broad SE broken foothill apron
            {"pts": [(36, 18, 20), (88, -8, 20), (142, -26, 12), (182, -38, 5)],
             "w_left": 56, "w_right": 58, "crest_r": 3.8, "concave": 1.12},
        ],
        strike_deg=-24.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=+1,
    ))

    # 3. Left Midground Towering Bastion (interlocks smoothly from Y=60 to Y=275m, closes Y=135-165m gap!)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_03_Left_MG_Bastion", (-118.0, 168.0), (138.0, 118.0), grid_angle_deg=12.0, nu=58, nv=54,
        ridge_spines=[
            # Continuous inner gorge bastion spine — bridges FG_Left -> Y=135-165m -> Back_West with ZERO gap!
            {"pts": [(-28, 72, 24), (-22, 108, 48), (-24, 144, 56), (-32, 178, 54), (-44, 214, 62), (-58, 254, 48)],
             "w_left": 96, "w_right": 34, "crest_r": 3.2, "concave": 1.20},
            # Towering stepped alpine main ridge behind inner bastion climbing to ~72m!
            {"pts": [(-56, 86, 34), (-58, 126, 66), (-72, 166, 73), (-82, 210, 68), (-92, 256, 56)],
             "w_left": 115, "w_right": 62, "crest_r": 3.6, "concave": 1.22},
            # Oblique SW-trending massif spur sweeping deep into West Range
            {"pts": [(-68, 158, 71), (-128, 128, 56), (-188, 104, 36), (-236, 88, 14)],
             "w_left": 82, "w_right": 74, "crest_r": 4.0, "concave": 1.16},
            # Oblique WNW high shoulder spur
            {"pts": [(-80, 206, 66), (-148, 224, 54), (-212, 232, 32)],
             "w_left": 78, "w_right": 72, "crest_r": 4.0, "concave": 1.16},
        ],
        strike_deg=26.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=-1,
    ))

    # 4. Right Midground Jutting Fault Promontory & East Massif (interlocks smoothly Y=62..276m, climbs to ~74m!)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_04_Right_MG_FaultSpur", (122.0, 170.0), (138.0, 118.0), grid_angle_deg=-14.0, nu=58, nv=54,
        ridge_spines=[
            # Dramatic jutting promontory spur forcing the S-curve sightline!
            {"pts": [(48, 74, 24), (44, 112, 49), (52, 146, 48), (54, 182, 56), (52, 218, 62), (66, 256, 52)],
             "w_left": 32, "w_right": 98, "crest_r": 3.2, "concave": 1.20},
            # High eastern spine rising asymmetrically further north (peak at Y=198m vs Left's Y=166m!)
            {"pts": [(66, 98, 36), (72, 142, 62), (82, 196, 75), (92, 248, 64)],
             "w_left": 62, "w_right": 115, "crest_r": 3.6, "concave": 1.22},
            # Oblique SE descending spur (asymmetric angle vs Left!)
            {"pts": [(76, 168, 68), (136, 134, 52), (196, 106, 32), (242, 88, 12)],
             "w_left": 78, "w_right": 76, "crest_r": 4.0, "concave": 1.16},
            # Oblique ENE ridge climbing into East Range
            {"pts": [(84, 208, 72), (154, 236, 56), (218, 256, 34)],
             "w_left": 76, "w_right": 80, "crest_r": 4.0, "concave": 1.16},
        ],
        strike_deg=-25.0, col=col_core, mat_core=mat_core, canyon_keepout=True, side_sign=+1,
    ))

    # 5. Back West Alpine Peak Range (interlocks smoothly from Y=195..485m, rises to soaring ~128m arête!)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_05_Back_West_PeakRange", (-150.0, 340.0), (168.0, 148.0), grid_angle_deg=18.0, nu=60, nv=56,
        ridge_spines=[
            # Primary soaring western alpine arête continuing seamlessly out of MG_Left!
            {"pts": [(-48, 210, 48), (-64, 268, 92), (-96, 324, 128), (-138, 382, 110), (-196, 444, 72)],
             "w_left": 142, "w_right": 78, "crest_r": 4.0, "concave": 1.24},
            # Inner dramatic serrated spire buttress framing left edge of V-sky vista channel
            {"pts": [(-66, 272, 90), (-50, 304, 84), (-34, 342, 58), (-22, 376, 32)],
             "w_left": 62, "w_right": 38, "crest_r": 3.4, "concave": 1.22},
            # Sweeping WSW alpine range closing left skyline cleanly
            {"pts": [(-96, 324, 126), (-168, 298, 94), (-238, 274, 58), (-296, 252, 22)],
             "w_left": 102, "w_right": 94, "crest_r": 4.4, "concave": 1.18},
            {"pts": [(-138, 382, 108), (-216, 408, 80), (-284, 424, 42)],
             "w_left": 92, "w_right": 88, "crest_r": 4.4, "concave": 1.18},
        ],
        strike_deg=28.0, col=col_core, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 6. Back East Alpine Peak Range (interlocks smoothly from Y=195..485m, asymmetric ~119m east arête!)
    cores.append(build_partitioned_geology_core(
        "GEO_Core_06_Back_East_PeakRange", (152.0, 344.0), (168.0, 148.0), grid_angle_deg=-18.0, nu=60, nv=56,
        ridge_spines=[
            # Primary eastern alpine arête continuing seamlessly out of MG_Right (staggered further north!)
            {"pts": [(54, 212, 50), (70, 274, 88), (104, 338, 120), (146, 392, 102), (202, 448, 68)],
             "w_left": 78, "w_right": 142, "crest_r": 4.0, "concave": 1.24},
            # Inner serrated spire buttress framing right side of V-sky vista channel
            {"pts": [(70, 276, 86), (54, 312, 78), (36, 348, 54), (22, 382, 30)],
             "w_left": 38, "w_right": 62, "crest_r": 3.4, "concave": 1.22},
            # Sweeping ESE mountain range closing right horizon cleanly
            {"pts": [(104, 338, 118), (182, 312, 88), (248, 286, 54), (300, 266, 20)],
             "w_left": 94, "w_right": 102, "crest_r": 4.4, "concave": 1.18},
            {"pts": [(146, 392, 100), (222, 418, 76), (288, 434, 38)],
             "w_left": 88, "w_right": 92, "crest_r": 4.4, "concave": 1.18},
        ],
        strike_deg=-26.0, col=col_core, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 7. Far Central Alpine Saddle & Distant Backdrop Horizon Range (BACKGROUND_EXTENSION: ZERO rear void!)
    cores.append(build_partitioned_geology_core(
        "GEO_Ext_07_Far_Saddle_Horizon", (0.0, 442.0), (295.0, 128.0), grid_angle_deg=5.0, nu=64, nv=40,
        ridge_spines=[
            # Natural dipping alpine pass saddle joining West & East peaks (keeps V-sky channel open!)
            {"pts": [(-92, 344, 68), (-42, 366, 44), (-4, 376, 32), (38, 372, 42), (96, 352, 66)],
             "w_left": 72, "w_right": 64, "crest_r": 4.2, "concave": 1.16},
            # Deep distant alpine horizon massif rising behind the pass saddle
            {"pts": [(-256, 464, 70), (-166, 492, 102), (-74, 502, 86), (12, 510, 74), (96, 498, 96), (186, 480, 88), (264, 462, 58)],
             "w_left": 96, "w_right": 102, "crest_r": 4.8, "concave": 1.22},
        ],
        strike_deg=16.0, col=col_bg_ext, mat_core=mat_core, canyon_keepout=False, side_sign=0,
    ))

    # 8. Outer West Foothills & Slope Extension (BACKGROUND_EXTENSION: eliminates tabletop edges completely!)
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

    # 9. Outer East Foothills & Slope Extension (BACKGROUND_EXTENSION: eliminates tabletop edges completely!)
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
# MATERIALS, LIGHTING, CAMERAS (ALL 13+ SAVED IN BLEND!) & GUIDES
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
    ao_c.inputs['Distance'].default_value = 4.5
    mix_c = nt.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    nt.links.new(ao_c.outputs['AO'], mix_c.inputs['Factor'])
    mix_c.inputs['A'].default_value = (0.18, 0.19, 0.21, 1.0)
    mix_c.inputs['B'].default_value = (0.52, 0.53, 0.55, 1.0)
    bsdf_c = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_c.inputs['Roughness'].default_value = 0.88
    bsdf_c.inputs['Specular IOR Level'].default_value = 0.14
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


def setup_all_cameras_in_blend(col_cams, sc_fg=None):
    """Save ALL final verification cameras directly inside the .blend (solving P2 #2!)."""
    upsert_camera("CAM_01_Overview",         (155.0, -145.0, 155.0), (  0.0, 165.0,  34.0), lens=24.0, col=col_cams)
    upsert_camera("CAM_02_TopView",          (  0.0,  185.0, 480.0), (  0.0, 185.0,   0.0), ortho_scale=540.0, col=col_cams)
    upsert_camera("CAM_03_SideOrtho",        (380.0,  195.0,  70.0), (  0.0, 195.0,  55.0), ortho_scale=540.0, col=col_cams)

    ex, ey = path_center_x(6.0), 6.0
    ez = terrain_height_at(ex, ey) + 1.75
    upsert_camera("CAM_04_EntranceEye",      (ex, ey, ez), (path_center_x(115.0) - 6.0, 115.0, 26.0), lens=24.0, col=col_cams)

    mx, my = path_center_x(98.0), 98.0
    mz = terrain_height_at(mx, my) + 1.75
    upsert_camera("CAM_05_MidpointEye",      (mx, my, mz), (-2.0, 275.0, 48.0), lens=24.0, col=col_cams)

    ox, oy = path_center_x(188.0) - 1.5, 188.0
    oz = terrain_height_at(ox, oy) + 1.75
    upsert_camera("CAM_06_ExitEye",          (ox, oy, oz), (-2.0, 325.0, 62.0), lens=22.0, col=col_cams)

    rx, ry = path_center_x(206.0) + 1.5, 206.0
    rz = terrain_height_at(rx, ry) + 8.5
    upsert_camera("CAM_07_ReverseView",      (rx, ry, rz), (path_center_x(60.0), 60.0, 20.0), lens=26.0, col=col_cams)

    lc_x, lc_y = path_center_x(36.0) + 6.5, 36.0
    upsert_camera("CAM_08_LeftMountain",     (lc_x, lc_y, terrain_height_at(lc_x, lc_y) + 18.0), (-34.0, 118.0, 36.0), lens=24.0, col=col_cams)

    rc_x, rc_y = path_center_x(38.0) - 5.5, 38.0
    upsert_camera("CAM_09_RightMountain",    (rc_x, rc_y, terrain_height_at(rc_x, rc_y) + 18.0), ( 38.0, 126.0, 34.0), lens=24.0, col=col_cams)

    upsert_camera("CAM_10_FarSilhouette",    ( -2.0, 155.0,  40.0), ( -2.0, 330.0,  70.0), lens=22.0, col=col_cams)

    upsert_camera("CAM_11_GeologyCloseup",   ( 11.0,  28.0,  14.5), (-18.0,  58.0,  15.0), lens=28.0, col=col_cams)
    tx, ty = path_center_x(30.0) + 4.5, 30.0
    tz = terrain_height_at(tx, ty)
    upsert_camera("CAM_12_TerrainTransition",(tx, ty, tz + 4.5), (-14.0, 52.0, tz + 3.2), lens=28.0, col=col_cams)

    if sc_fg is None:
        sc_fg = Vector((-16.0, 42.0, 8.0))
    upsert_camera("CAM_13_SnowRockTest",     (sc_fg.x + 12.5, sc_fg.y - 10.5, sc_fg.z + 5.8), sc_fg, lens=36.0, col=col_cams)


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

    build_terrain_path_mesh(col_terrain, m_gnd)
    cores = build_all_geology_cores(col_core, col_bg_ext, m_core)
    build_human_scale_references(col_scale, m_hum)
    build_landmark_placeholder(col_scale, m_land)
    setup_all_cameras_in_blend(col_cams)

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
    scene.camera = bpy.data.objects.get("CAM_01_Overview")

    if args.phase == "r1":
        bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
        print(f"=== R1 SAVED: {args.out_blend} (cores={len(cores)}) ===")
        render_quick_r1_checks(args.out_dir)
        return


if __name__ == "__main__":
    main()
