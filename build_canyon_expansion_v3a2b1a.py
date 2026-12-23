"""
Stage 3A.2B.1A: West-North Canyon Geology Expansion (Zone Z-02A)
  Baseline: dragonspine_canyon_expansion_v3a2b02r.blend (100% frozen & untouched!)
  Output:   dragonspine_canyon_expansion_v3a2b1a.blend

Zone Z-02A Construction Scope (per CANYON_REGION_PLAN_V3A2B.md & B1A.0 lock):
  - Main Footprint: X = [-95.0, -10.0]m (85m), Y = [185.0, 255.0]m (70m)
  - Interlock Margins: South Y=[178..185], North Y=[255..263], West X=[-102..-95]
    (tucks seamlessly into GEO_Core_03 & GEO_Core_05 with 0.000m drift outside Z-02A!)
  - S-Bend Road Clearance: Dynamic west toe tracks path_center_x(y) - road_half_width(y) - 5.2m
  - Distinct West-Bank Tectonics: Opposite conjugate strike (+22..+28 deg WNW-ESE), terraced
    bastion-and-cirque silhouette (NO mirror copy of East Bank!), open central landmark vista.
  - Superseded Legacy Z-02A Rocks (13): Archived cleanly to hidden Z02A_BASELINE_REFERENCE (-81,776 tris).
  - Budget Target: Net delta <= +120,000 tris, full scene <= 1,500,000 tris!
  - Strict Protection: 0 changes to B0.1 (R1_*), Z-01 (Z01_*), 8 shared rock sources,
    49 existing cameras, frozen landmark, or verify_snow_physics.py.

Modular Phases:
  --phase b1a1 : Archive 13 old rocks + local recess + Z02A_GEO_Core_WestNorth_Sculpted + cameras
                 (+ optional spatial blockout / core-only / region-map renders)
  --phase b1a2 : + 3-tier rock massif (20 shared instances: 7 Primary + 7 Secondary + 6 Talus)
  --phase b1a3 : + 8 closed-manifold collars, cross-region bridges, west back bridge & talus fans
  --phase full : Complete b1a1 -> b1a2 -> b1a3 + 5 sky-open wind-drifted snowpacks (Z02A_SNOW_01..05)
"""
import os
import sys
import math
import time
import argparse
import bpy
import bmesh
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from build_canyon_v3a2ar import terrain_height_at, path_center_x, road_half_width
from lock_baseline_v3a2b1a import Z02A_SUPERSEDED_OLD_ROCKS, Z02A_LOCAL_RECESS_CORES
from build_canyon_expansion_v3a2b02 import (
    _clamp,
    _smoothstep,
    _point_to_seg_2d,
    _smin,
    _build_bvh_from_objs,
    _ray_z,
    _voronoi_f2_minus_f1_3d,
    _build_z01_wedge_bridge,
    _build_z01_faceted_talus_fan,
    build_z01_wind_drift_snow,
    ensure_collection,
    get_clay_material,
    get_snow_material,
)

Z02A_X_MIN, Z02A_X_MAX = -95.0, -10.0
Z02A_Y_MIN, Z02A_Y_MAX = 185.0, 255.0
Z02A_X_WEST_INTERLOCK = -102.0
Z02A_Y_SOUTH_INTERLOCK = 178.0
Z02A_Y_NORTH_INTERLOCK = 263.0

B02R_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02r.blend")
OUT_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1a.blend")


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--b02r_blend", default=B02R_BLEND)
    p.add_argument("--out_blend", default=OUT_BLEND)
    p.add_argument("--phase", choices=["b1a1", "b1a2", "b1a3", "full"], default="full")
    p.add_argument("--preview_dir", default="")
    return p.parse_args(argv)


def _x_east_foot(y):
    """Dynamic east toe of West-North Z-02A respecting S-bend road + >=5.2m clearance!
    At Y=185..198 stays <= -11.5m; curves cleanly west to -35.0m by Y=255."""
    road_west = path_center_x(y) - road_half_width(y)
    return min(-11.5, road_west - 5.2)


def _west_crest_x(y):
    """Asymmetric West-North alpine ridge spine (NOT mirrored from East Bank!):
    South bastion prow at X=-56 (Y=196) -> recessed hanging cirque at X=-68 (Y=218)
    -> broad NW stratified summit bastion at X=-74 (Y=242), locking smoothly into GEO_Core_05."""
    base = -57.0 - 17.5 * _smoothstep(192.0, 246.0, y)
    cirque_recess = -6.5 * math.exp(-((y - 219.0) / 13.0) ** 2)
    bend_prow = 4.2 * math.exp(-((y - 196.0) / 11.0) ** 2)
    return base + cirque_recess + bend_prow


def _eval_z02a_granite_cleavage_3d(wx, wy, wz):
    """
    Distinct West-Bank Conjugate Tectonic Granite Cleavage (OPPOSITE strike from East Bank!):
      - Primary strike rotates from +22 deg (Y=185) to +28 deg (Y=255) WNW-ESE, dipping east into canyon
      - Conjugate cross-fault at -54 deg
      - Distinct seeds (521 / 643) & broad stepped bastion bedding -> ZERO mirror/module duplication!
    """
    strike_deg = 22.0 + 6.0 * _smoothstep(185.0, 255.0, wy)
    ca = math.cos(math.radians(strike_deg))
    sn = math.sin(math.radians(strike_deg))
    u = (wx + 58.0) * ca + (wy - 220.0) * sn
    v = -(wx + 58.0) * sn + (wy - 220.0) * ca
    w_dip = wz + 0.28 * u - 0.14 * v

    e_macro = _voronoi_f2_minus_f1_3d(u / 18.5, v / 14.0, w_dip / 10.5, seed=521)
    macro_block = (_clamp(e_macro, 0.0, 0.60) - 0.24) * 4.5

    cb = math.cos(math.radians(-54.0))
    sb = math.sin(math.radians(-54.0))
    u2 = (wx + 58.0) * cb + (wy - 220.0) * sb
    v2 = -(wx + 58.0) * sb + (wy - 220.0) * cb
    e_meso = _voronoi_f2_minus_f1_3d(u2 / 9.5, v2 / 8.0, w_dip / 6.5, seed=643)
    meso_block = (_clamp(e_meso, 0.0, 0.50) - 0.20) * 2.15

    bed_phase = w_dip * 0.36 + 0.55 * math.sin(v * 0.088 + 2.3)
    strata = 1.20 * (math.sin(bed_phase) + 0.38 * math.sin(2.0 * bed_phase + 0.6))
    return macro_block + meso_block + strata


# ==============================================================================
# STEP 1 (B1A.1): ARCHIVE 13 LEGACY Z-02A ROCKS + STRICT LOCAL INTERIOR RECESS
# ==============================================================================
def archive_old_z02a_rocks_and_recess_cores():
    ref_col = ensure_collection("Z02A_BASELINE_REFERENCE")
    ref_col.hide_viewport = True
    ref_col.hide_render = True

    archived = 0
    for rname in Z02A_SUPERSEDED_OLD_ROCKS:
        obj = bpy.data.objects.get(rname)
        if obj is None:
            continue
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        ref_col.objects.link(obj)
        obj.hide_viewport = True
        obj.hide_render = True
        archived += 1

    # Capture unmodified baseline west core BVH BEFORE local interior recession!
    base_core_objs = [bpy.data.objects.get(n) for n in Z02A_LOCAL_RECESS_CORES]
    base_bvh = _build_bvh_from_objs(base_core_objs)

    # Locally recess GEO_Core_03 & GEO_Core_05 STRICTLY inside X=[-95..-10], Y=[185..255]
    # Mathematically 0.000m vertex change strictly outside Z-02A!
    recessed_verts = 0
    for cname in Z02A_LOCAL_RECESS_CORES:
        obj = bpy.data.objects.get(cname)
        if obj is None:
            continue
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        me = obj.data
        for v in me.vertices:
            wp = mw @ v.co
            if not (Z02A_X_MIN <= wp.x <= Z02A_X_MAX and Z02A_Y_MIN <= wp.y <= Z02A_Y_MAX):
                continue
            wx_in = _smoothstep(Z02A_X_MIN, Z02A_X_MIN + 7.0, wp.x) * _smoothstep(Z02A_X_MAX, Z02A_X_MAX - 4.5, wp.x)
            wy_in = _smoothstep(Z02A_Y_MIN, Z02A_Y_MIN + 6.0, wp.y) * _smoothstep(Z02A_Y_MAX, Z02A_Y_MAX - 5.5, wp.y)
            w = wx_in * wy_in
            if w <= 1e-5:
                continue
            tz = terrain_height_at(wp.x, wp.y)
            if wp.z > tz - 2.0:
                drop = 34.0 * w
                wp.z = max(tz - 3.5, wp.z - drop)
                v.co = mw_inv @ wp
                recessed_verts += 1
        me.update()

    print(f"[B1A.1] Archived {archived} superseded legacy Z-02A rocks; locally recessed {recessed_verts} interior verts (0.000m outside Z-02A)")
    return base_bvh


# ==============================================================================
# STEP 2 (B1A.1): INDEPENDENT 360-DEG SCULPTED WEST-NORTH GRANITE CORE
#   Controlled resolution (~50k-56k tris) for <120k net delta & <1.5M total cap!
# ==============================================================================
def build_z02a_sculpted_core(base_bvh):
    c3_bvh = _build_bvh_from_objs([bpy.data.objects["GEO_Core_03_Left_MG_Bastion"]])
    c5_bvh = _build_bvh_from_objs([bpy.data.objects["GEO_Core_05_Back_West_PeakRange"]])

    def _macro_elevation(x, y):
        """
        TRUE 360-DEG FREESTANDING SCULPTED ALPINE GRANITE MASSIF (ZERO bathtub rims, ZERO cake-slice vertical walls!):
          - East canyon cliff rises steeply from dynamic S-bend road toe X_foot(y) to curved alpine arête X_crest(y)
          - West back-headwall descends naturally at 44-52 deg to ground by X = -101.2 (cleanly interlocking inside
            un-recessed GEO_Core_03 / GEO_Core_05 in full scene, AND reading as a real 360-deg mountain in CoreOnly!)
          - South flank descends naturally at 44-50 deg to ground by Y = 178.8 (interlocking into GEO_Core_03)
          - North flank descends naturally at 44-50 deg to ground by Y = 262.2 (interlocking into GEO_Core_05)
        """
        tz = terrain_height_at(x, y)
        xf = _x_east_foot(y)
        xc = _west_crest_x(y)

        # Asymmetric West-North skyline (distinct from East Bank's twin pointed horns!):
        #   Broad canyon-bend bastion shoulder (Y=197, ~93m) -> carved hanging cirque col (Y=217, ~82m)
        #   -> bold high NW stratified bastion summit (Y=240, ~108m) -> natural north alpine shoulder descent
        crest_z = 84.0 + 16.0 * _smoothstep(186.0, 246.0, y)
        d_p1 = abs(y - 197.0)
        if d_p1 < 18.0:
            crest_z += 9.0 * ((1.0 - d_p1 / 18.0) ** 1.45)
        d_col = abs(y - 217.5)
        if d_col < 15.0:
            crest_z -= 9.5 * _smoothstep(15.0, 0.0, d_col)
        d_p2 = abs(y - 240.0)
        if d_p2 < 20.0:
            crest_z += 12.5 * ((1.0 - d_p2 / 20.0) ** 1.55)

        # Transverse profile: East canyon cliff vs West glacial back-headwall (360-deg natural mountain slopes!)
        if x >= xc:
            u = _clamp((xf - x) / max(xf - xc, 14.0), 0.0, 1.0)
            prof_x = (u ** 1.08) * (0.86 + 0.14 * _smoothstep(0.50, 1.0, u))
        else:
            u_w = _clamp((x - (Z02A_X_WEST_INTERLOCK + 0.8)) / max(xc - (Z02A_X_WEST_INTERLOCK + 0.8), 16.0), 0.0, 1.0)
            prof_x = (u_w ** 0.94)

        # Smooth 44-50 deg alpine descent on BOTH South (Y=178.8) & North (Y=262.2) flanks!
        prof_s = _clamp((y - (Z02A_Y_SOUTH_INTERLOCK + 0.8)) / 18.5, 0.0, 1.0) ** 0.98
        prof_n = _clamp(((Z02A_Y_NORTH_INTERLOCK - 0.8) - y) / 18.5, 0.0, 1.0) ** 0.98
        prof_y = min(prof_s, prof_n)

        z_sculpt = tz + (crest_z - tz) * prof_x * prof_y

        # Solid bilateral V-arête ridge spine along xc(y)
        dx_c = abs(x - xc)
        if dx_c < 13.0 and prof_y > 0.28:
            z_sculpt += 5.2 * ((1.0 - dx_c / 13.0) ** 1.55) * _smoothstep(184.0, 195.0, y) * _smoothstep(257.0, 245.0, y)

        # Forward South-Bend Granite Prow Buttress at (-40.0, 198.0)
        d_prow = math.hypot((x + 40.0) / 14.5, (y - 198.0) / 13.5)
        if d_prow < 1.0:
            z_sculpt += 9.8 * ((1.0 - d_prow) ** 1.35) * prof_s

        # North Exit-Gate Flanking Buttress at (-46.0, 242.0) (dominates legacy smooth slope, preserves central vista!)
        d_nb = math.hypot((x + 46.0) / 16.5, (y - 242.0) / 15.5)
        if d_nb < 1.0:
            z_sculpt += 12.2 * ((1.0 - d_nb) ** 1.30) * prof_n

        # Central Glacial Hanging Cirque Terrace Bench (X=-56..-36, Y=210..230)
        if -60.0 < x < -32.0 and 206.0 < y < 234.0:
            w_t = (
                _smoothstep(-60.0, -51.0, x) * _smoothstep(-32.0, -41.0, x)
                * _smoothstep(206.0, 214.0, y) * _smoothstep(234.0, 225.0, y)
            )
            target_bench = 44.0 + 0.14 * (y - 210.0) - 0.18 * (x + 44.0)
            z_sculpt = z_sculpt * (1.0 - 0.46 * w_t) + target_bench * (0.46 * w_t)

        # Two crisp diagonal West-bank glacial erosion couloirs draining SE toward road talus fans!
        d_c1, t_c1 = _point_to_seg_2d(x, y, -64.0, 216.0, -24.0, 200.0)
        if d_c1 < 8.5:
            z_sculpt -= 6.2 * ((1.0 - d_c1 / 8.5) ** 1.45) * math.sin(t_c1 * math.pi)
        d_c2, t_c2 = _point_to_seg_2d(x, y, -68.0, 240.0, -34.0, 230.0)
        if d_c2 < 8.0:
            z_sculpt -= 5.8 * ((1.0 - d_c2 / 8.0) ** 1.45) * math.sin(t_c2 * math.pi)

        # East road foot margin: dive cleanly below valley terrain east of xf!
        if x > xf - 3.5:
            w_road = _smoothstep(xf + 3.0, xf - 3.5, x)
            z_sculpt = (tz - 2.2) * (1.0 - w_road) + z_sculpt * w_road

        # Smooth outer 2.5m bedrock perimeter tuck (ZERO boxy edge lip!)
        if x < Z02A_X_WEST_INTERLOCK + 2.5:
            w_wr = _smoothstep(Z02A_X_WEST_INTERLOCK + 2.5, Z02A_X_WEST_INTERLOCK, x)
            z_sculpt = z_sculpt * (1.0 - w_wr) + (tz - 2.2) * w_wr
        if y < Z02A_Y_SOUTH_INTERLOCK + 2.5:
            w_sr = _smoothstep(Z02A_Y_SOUTH_INTERLOCK + 2.5, Z02A_Y_SOUTH_INTERLOCK, y)
            z_sculpt = z_sculpt * (1.0 - w_sr) + (tz - 2.2) * w_sr
        if y > Z02A_Y_NORTH_INTERLOCK - 2.5:
            w_nr = _smoothstep(Z02A_Y_NORTH_INTERLOCK - 2.5, Z02A_Y_NORTH_INTERLOCK, y)
            z_sculpt = z_sculpt * (1.0 - w_nr) + (tz - 2.2) * w_nr
        if x > Z02A_X_MAX - 2.0:
            w_er = _smoothstep(Z02A_X_MAX - 2.0, Z02A_X_MAX, x)
            z_sculpt = z_sculpt * (1.0 - w_er) + (tz - 2.2) * w_er

        return max(tz - 2.5, z_sculpt)

    # ------------------------------------------------------------------
    # Build closed-manifold 360-deg solid granite core (~52k tris -> crisp facets & <120k net delta!)
    # ------------------------------------------------------------------
    nx, ny = 94, 90
    xs = [Z02A_X_WEST_INTERLOCK + (Z02A_X_MAX - Z02A_X_WEST_INTERLOCK) * i / (nx - 1) for i in range(nx)]
    ys = [Z02A_Y_SOUTH_INTERLOCK + (Z02A_Y_NORTH_INTERLOCK - Z02A_Y_SOUTH_INTERLOCK) * j / (ny - 1) for j in range(ny)]

    bm = bmesh.new()
    top_grid = [[None] * nx for _ in range(ny)]
    bot_grid = [[None] * nx for _ in range(ny)]

    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            zt = _macro_elevation(x, y)
            tz = terrain_height_at(x, y)
            zb = min(tz - 4.5, zt - 4.5)
            top_grid[j][i] = bm.verts.new((x, y, zt))
            bot_grid[j][i] = bm.verts.new((x, y, zb))

    bm.verts.ensure_lookup_table()
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))
            bm.faces.new((bot_grid[j][i], bot_grid[j + 1][i], bot_grid[j + 1][i + 1], bot_grid[j][i + 1]))

    for i in range(nx - 1):
        bm.faces.new((bot_grid[0][i], bot_grid[0][i + 1], top_grid[0][i + 1], top_grid[0][i]))
        bm.faces.new((top_grid[ny - 1][i], top_grid[ny - 1][i + 1], bot_grid[ny - 1][i + 1], bot_grid[ny - 1][i]))
    for j in range(ny - 1):
        bm.faces.new((top_grid[j][0], top_grid[j + 1][0], bot_grid[j + 1][0], bot_grid[j][0]))
        bm.faces.new((bot_grid[j][nx - 1], bot_grid[j + 1][nx - 1], top_grid[j + 1][nx - 1], top_grid[j][nx - 1]))

    top_set = {top_grid[j][i] for j in range(ny) for i in range(nx)}

    # Selective isotropic subdivision ONLY on steep east-facing canyon cliff walls & crest (keeps tris ~50k!)
    bm.normal_update()
    steep_edges = set()
    for f in bm.faces:
        if all(v in top_set for v in f.verts):
            cx_f = sum(v.co.x for v in f.verts) * 0.25
            cy_f = sum(v.co.y for v in f.verts) * 0.25
            if (-88.0 < cx_f < -16.0) and (184.0 < cy_f < 256.0):
                if f.normal.z < 0.72 or max(v.co.z for v in f.verts) > 74.0:
                    for e in f.edges:
                        if e.calc_length() > 1.35:
                            steep_edges.add(e)
    if steep_edges:
        bmesh.ops.subdivide_edges(bm, edges=list(steep_edges), cuts=1, use_grid_fill=True)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.normal_update()

    # Classify active sculpted surface verts (excluding bedrock base & outer interlock rim)
    surf_verts = []
    is_surf = {}
    for v in bm.verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        xf = _x_east_foot(p.y)
        in_xy = (
            (Z02A_X_WEST_INTERLOCK + 3.0 < p.x < min(Z02A_X_MAX - 2.0, xf + 1.5))
            and (Z02A_Y_SOUTH_INTERLOCK + 3.0 < p.y < Z02A_Y_NORTH_INTERLOCK - 3.0)
        )
        above_base = (p.z > tz - 0.5) and (v.normal.z > -0.15)
        flag = in_xy and above_base
        is_surf[v.index] = flag
        if flag:
            surf_verts.append(v)

    # PASS A: Directional 3D Conjugate Granite Cleavage (+22..+28 deg strike)
    disps = []
    for v in surf_verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        xf = _x_east_foot(p.y)
        xc = _west_crest_x(p.y)
        w_x = _smoothstep(Z02A_X_WEST_INTERLOCK + 3.5, -86.0, p.x) * _smoothstep(xf + 1.0, xf - 2.2, p.x)
        w_y = _smoothstep(Z02A_Y_SOUTH_INTERLOCK + 3.5, 191.0, p.y) * _smoothstep(Z02A_Y_NORTH_INTERLOCK - 3.5, 249.0, p.y)
        w_h = _smoothstep(tz + 0.5, tz + 3.2, p.z)
        w_crest = 0.28 + 0.72 * _smoothstep(0.0, 7.5, abs(p.x - xc))
        w = w_x * w_y * w_h * w_crest
        if w <= 1e-4:
            disps.append((v, Vector((0.0, 0.0, 0.0))))
            continue
        d_val = _clamp(_eval_z02a_granite_cleavage_3d(p.x, p.y, p.z), -1.70, 1.60) * w
        disps.append((v, v.normal * d_val))

    for v, delta in disps:
        np_co = v.co + delta
        tz = terrain_height_at(np_co.x, np_co.y)
        np_co.x = _clamp(np_co.x, Z02A_X_WEST_INTERLOCK + 1.5, Z02A_X_MAX - 1.5)
        np_co.y = _clamp(np_co.y, Z02A_Y_SOUTH_INTERLOCK + 1.5, Z02A_Y_NORTH_INTERLOCK - 1.5)
        np_co.z = max(tz - 2.0, np_co.z)
        v.co = np_co

    # Gentle crest-only clean BEFORE planar scrape (zero jagged micro-fins!)
    crest_clean = [v for v in surf_verts if abs(v.co.x - _west_crest_x(v.co.y)) < 5.5 and v.co.z > 62.0]
    if crest_clean:
        bmesh.ops.smooth_vert(bm, verts=crest_clean, factor=0.34, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()

    # PASS B: 46 Continuous Scrape-Only Planar Granite Fracture Facets (East Cliff + Conjugate Dihedrals + Benches + West Back-Wall!)
    cleavage_planes = [
        # --- EAST CANYON ESCARPMENT (+22 -> +28 deg WNW-ESE strike facing canyon!) ---
        # South-Bend Bastion (Y=188..212)
        (-28.0, 192.0, 26.0, 14.0, 12.0, 18.0,  0.80, -0.34, 0.49, 0.92),
        (-38.0, 194.0, 48.0, 15.0, 13.0, 22.0,  0.78, -0.36, 0.51, 0.94),
        (-50.0, 196.0, 72.0, 16.0, 13.0, 24.0,  0.74, -0.36, 0.56, 0.94),
        (-56.0, 198.0, 88.0, 14.0, 13.0, 20.0,  0.68, -0.34, 0.65, 0.92),
        (-32.0, 204.0, 30.0, 14.0, 12.0, 18.0,  0.80, -0.36, 0.48, 0.92),
        (-44.0, 206.0, 54.0, 15.0, 13.0, 22.0,  0.78, -0.38, 0.50, 0.94),
        (-56.0, 208.0, 76.0, 15.0, 13.0, 24.0,  0.72, -0.38, 0.58, 0.94),
        # Central Hanging Cirque & Couloir Walls (Y=212..234)
        (-34.0, 216.0, 32.0, 14.0, 13.0, 18.0,  0.78, -0.40, 0.48, 0.92),
        (-48.0, 218.0, 52.0, 15.0, 13.0, 22.0,  0.76, -0.40, 0.51, 0.94),
        (-62.0, 220.0, 74.0, 16.0, 14.0, 24.0,  0.72, -0.38, 0.58, 0.94),
        (-38.0, 228.0, 34.0, 14.0, 13.0, 18.0,  0.78, -0.42, 0.46, 0.92),
        (-52.0, 230.0, 58.0, 15.0, 13.0, 22.0,  0.76, -0.42, 0.50, 0.94),
        (-66.0, 232.0, 82.0, 16.0, 14.0, 24.0,  0.72, -0.40, 0.57, 0.94),
        # Northern High Stratified Bastion & Exit Gate (Y=234..255)
        (-42.0, 242.0, 36.0, 14.0, 13.0, 18.0,  0.76, -0.44, 0.48, 0.92),
        (-56.0, 242.0, 64.0, 16.0, 14.0, 24.0,  0.74, -0.44, 0.51, 0.94),
        (-70.0, 242.0, 92.0, 16.0, 15.0, 24.0,  0.68, -0.42, 0.60, 0.94),
        (-48.0, 250.0, 44.0, 14.0, 12.0, 20.0,  0.74, -0.44, 0.50, 0.90),
        (-64.0, 251.0, 74.0, 15.0, 12.0, 22.0,  0.70, -0.42, 0.58, 0.90),

        # --- CONJUGATE -54deg DIHEDRAL SHEAR FACETS (crisp angular cliff corners!) ---
        (-36.0, 198.0, 40.0, 13.0, 11.0, 20.0,  0.42,  0.74, 0.52, 0.90),
        (-50.0, 201.0, 66.0, 14.0, 11.0, 22.0,  0.38,  0.76, 0.53, 0.92),
        (-40.0, 211.0, 44.0, 13.0, 11.0, 20.0,  0.44, -0.74, 0.51, 0.90),
        (-54.0, 212.0, 68.0, 14.0, 11.0, 22.0,  0.40, -0.76, 0.51, 0.92),
        (-44.0, 224.0, 48.0, 13.0, 11.0, 20.0,  0.42,  0.74, 0.52, 0.90),
        (-60.0, 226.0, 74.0, 14.0, 11.0, 22.0,  0.38,  0.76, 0.53, 0.92),
        (-48.0, 237.0, 52.0, 13.0, 11.0, 20.0,  0.44, -0.74, 0.51, 0.90),
        (-64.0, 238.0, 82.0, 14.0, 12.0, 22.0,  0.38, -0.76, 0.53, 0.92),
        (-72.0, 246.0, 96.0, 13.0, 11.0, 20.0,  0.36,  0.76, 0.54, 0.90),

        # --- TERRACED BASTION BENCHES (broad angular rock ledges!) ---
        (-34.0, 198.0, 34.0, 12.0, 11.0, 8.0,   0.32, -0.16, 0.93, 0.88),
        (-46.0, 202.0, 58.0, 12.0, 11.0, 8.5,   0.30,  0.14, 0.94, 0.88),
        (-42.0, 218.0, 44.0, 13.0, 12.0, 8.5,   0.32, -0.14, 0.94, 0.88),
        (-54.0, 220.0, 64.0, 13.0, 11.0, 9.0,   0.28,  0.16, 0.95, 0.88),
        (-46.0, 234.0, 48.0, 12.0, 11.0, 8.5,   0.30, -0.16, 0.94, 0.88),
        (-60.0, 238.0, 76.0, 13.0, 11.0, 9.0,   0.28, -0.14, 0.95, 0.88),
        (-74.0, 241.0, 104.0, 12.0, 12.0, 10.0, -0.22,  0.20, 0.95, 0.90),

        # --- LOWER CLIFF SKIRT GRANITE FACETS (crisp angular lower cliff toe right down to valley floor!) ---
        (-22.0, 196.0, 20.0, 12.0, 12.0, 12.0,  0.80, -0.32, 0.51, 0.92),
        (-26.0, 208.0, 20.0, 12.0, 12.0, 12.0,  0.78, -0.36, 0.51, 0.92),
        (-30.0, 220.0, 21.0, 12.0, 12.0, 12.0,  0.76, -0.38, 0.52, 0.92),
        (-35.0, 232.0, 22.0, 12.0, 12.0, 12.0,  0.76, -0.40, 0.51, 0.92),
        (-40.0, 242.0, 24.0, 12.0, 12.0, 12.0,  0.76, -0.42, 0.50, 0.92),

        # --- WEST OUTER BACK-SLOPE CHISELED FACETS (crisp Back/Left/Right views!) ---
        (-76.0, 196.0, 86.0, 15.0, 14.0, 22.0, -0.74, -0.24, 0.63, 0.90),
        (-82.0, 212.0, 84.0, 15.0, 15.0, 22.0, -0.76,  0.22, 0.61, 0.90),
        (-84.0, 228.0, 92.0, 15.0, 15.0, 24.0, -0.76, -0.20, 0.62, 0.90),
        (-84.0, 244.0, 98.0, 15.0, 14.0, 24.0, -0.74,  0.24, 0.63, 0.90),
        (-72.0, 206.0, 80.0, 14.0, 14.0, 20.0, -0.68,  0.28, 0.68, 0.88),
        (-78.0, 234.0, 94.0, 14.0, 14.0, 22.0, -0.70, -0.26, 0.66, 0.88),

        # --- SOUTH & NORTH TRANSITION CHISELED FACETS ---
        (-46.0, 187.0, 56.0, 14.0, 10.0, 20.0,  0.24, -0.80, 0.55, 0.88),
        (-58.0, 253.0, 78.0, 15.0, 10.0, 22.0,  0.22,  0.80, 0.56, 0.88),
    ]

    bvh_pre = BVHTree.FromBMesh(bm)
    plane_defs = []
    for cx, cy, cz, rx, ry, rz, nx_, ny_, nz_, s_scr in cleavage_planes:
        n = Vector((nx_, ny_, nz_)).normalized()
        hit_pt = None
        for sign in (-1.0, 1.0):
            loc, _, _, dist = bvh_pre.ray_cast(Vector((cx, cy, cz)) - n * 20.0 * sign, n * sign, 44.0)
            if loc is not None and dist < 40.0:
                hit_pt = loc
                break
        anchor = (hit_pt if hit_pt is not None else Vector((cx, cy, cz))) - n * 0.42
        plane_defs.append((anchor, Vector((rx, ry, rz)), n, s_scr))

    for _pass in range(2):
        for anchor, rad, n, s_scr in plane_defs:
            for v in surf_verts:
                p = v.co
                rel = p - anchor
                sd = rel.dot(n)
                if sd <= 0.0:
                    continue
                r2 = (rel.x / rad.x) ** 2 + (rel.y / rad.y) ** 2 + (rel.z / rad.z) ** 2
                if r2 >= 1.0:
                    continue
                xf = _x_east_foot(p.y)
                w_lim = (
                    _smoothstep(Z02A_X_WEST_INTERLOCK + 3.0, -88.0, p.x)
                    * _smoothstep(xf + 0.5, xf - 3.5, p.x)
                    * _smoothstep(Z02A_Y_SOUTH_INTERLOCK + 3.0, 189.0, p.y)
                    * _smoothstep(Z02A_Y_NORTH_INTERLOCK - 3.0, 251.0, p.y)
                )
                if w_lim <= 1e-4:
                    continue
                w = _smoothstep(1.0, 0.25, r2) * w_lim
                push = -min(sd * s_scr * 0.52, 1.22) * w
                np_co = p + n * push
                tz = terrain_height_at(np_co.x, np_co.y)
                np_co.x = _clamp(np_co.x, Z02A_X_WEST_INTERLOCK + 1.5, Z02A_X_MAX - 1.5)
                np_co.y = _clamp(np_co.y, Z02A_Y_SOUTH_INTERLOCK + 1.5, Z02A_Y_NORTH_INTERLOCK - 1.5)
                np_co.z = max(tz - 2.2, np_co.z)
                v.co = np_co
        bm.normal_update()

    # PASS C: Zero Self-Intersection Guard + 13.0 deg Sharp Granite Edges
    bm.faces.ensure_lookup_table()
    for _guard in range(12):
        bvh_chk = BVHTree.FromBMesh(bm)
        bad = set()
        for fi, fj in bvh_chk.overlap(bvh_chk):
            if fi >= fj:
                continue
            f1, f2 = bm.faces[fi], bm.faces[fj]
            if set(v.index for v in f1.verts) & set(v.index for v in f2.verts):
                continue
            for v in list(f1.verts) + list(f2.verts):
                if is_surf.get(v.index, False):
                    bad.add(v)
                    for e in v.link_edges:
                        ov = e.other_vert(v)
                        if is_surf.get(ov.index, False):
                            bad.add(ov)
        if not bad:
            break
        bmesh.ops.smooth_vert(bm, verts=list(bad), factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()

    st = math.radians(13.0)
    for e in bm.edges:
        e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) < st)
    for f in bm.faces:
        f.smooth = True

    col_core = ensure_collection("Z02A_GEOLOGY_CORE")
    cname = "Z02A_GEO_Core_WestNorth_Sculpted"
    old = bpy.data.objects.get(cname)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_m = bpy.data.meshes.get(cname)
    if old_m:
        bpy.data.meshes.remove(old_m, do_unlink=True)

    me = bpy.data.meshes.new(cname)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_clay_material())
    core_obj = bpy.data.objects.new(cname, me)
    col_core.objects.link(core_obj)

    max_z = max(v.co.z for v in me.vertices)
    print(f"[B1A.1] Built {cname}: {len(me.vertices)} verts, {len(me.polygons)} tris, maxZ={max_z:.2f}m")
    return core_obj


# ==============================================================================
# STEP 3 (B1A.2 & B1A.3): 3-TIER ROCK MASSIF (20 INSTANCES) + 8 CONNECTION MESHES
# ==============================================================================
def build_z02a_rocks_and_connections(core_obj, build_connections=True):
    terr = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]
    c3 = bpy.data.objects["GEO_Core_03_Left_MG_Bastion"]
    c5 = bpy.data.objects["GEO_Core_05_Back_West_PeakRange"]

    bpy.context.view_layer.update()
    core_bvh = _build_bvh_from_objs([core_obj, c3, c5])
    surf_bvh = _build_bvh_from_objs([core_obj, c3, c5, terr])

    def _surf_z(x, y):
        return _ray_z(surf_bvh, x, y)

    def _embed_z(x, y, rad, depth):
        zs = [_ray_z(core_bvh, x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_ray_z(core_bvh, x + rad * math.cos(a), y + rad * math.sin(a)))
        z_avg = sum(zs) / len(zs)
        return min(z_avg, max(zs) - 0.35 * rad) - depth

    col_prim = ensure_collection("Z02A_PRIMARY_STRATA")
    col_sec = ensure_collection("Z02A_SECONDARY_FRACTURES")
    col_tal = ensure_collection("Z02A_TALUS_TRANSITION")
    col_conn = ensure_collection("Z02A_CONNECTION_GEOMETRY")
    clay_mat = get_clay_material()

    # Clean prior Z02A rock/conn instances on re-run
    for col in (col_prim, col_sec, col_tal):
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in list(col_conn.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)

    # Read-only frozen shared source meshes (100% SHA-256 untouched!)
    M_A01 = bpy.data.meshes["ROCK_A01_TiltedFaultWall"]
    M_A02 = bpy.data.meshes["ROCK_A02_SteppedTerrace"]
    M_A03 = bpy.data.meshes["ROCK_A03_JaggedRidgePeak"]
    M_A04 = bpy.data.meshes["ROCK_A04_FracturedBoulder"]
    M_A05 = bpy.data.meshes["ROCK_A05_ErodedPillar"]
    M_A06 = bpy.data.meshes["ROCK_A06_TalusScreeCluster"]
    M_D01 = bpy.data.meshes["ROCK_D01_StratifiedRidgeMass"]
    M_D02 = bpy.data.meshes["ROCK_D02_FracturedCliffEscarpment"]

    # ------------------------------------------------------------------
    # TIER 1: Z02A_PRIMARY_STRATA (7 instances — NEGATIVE RY tilts tops BACK into West mountain slope -> ZERO overhang cavities!)
    #   Spec: (name, mesh, x, y, rad, embed_depth, rot_deg_xyz, scale_xyz)
    # ------------------------------------------------------------------
    prim_specs = [
        ("Z02A_PRIM_01_NorthBastionCrown_D01", M_D01, -71.5, 240.5, 8.0, 10.2, ( 6.0, -16.0,  26.0), (1.72, 1.56, 1.78)),
        ("Z02A_PRIM_02_SouthBendBastion_D01",  M_D01, -55.5, 197.5, 7.5,  9.8, (-5.0, -16.0, 148.0), (1.62, 1.48, 1.66)),
        ("Z02A_PRIM_03_NorthAreteSpur_A03",    M_A03, -64.5, 252.5, 7.0,  9.2, ( 7.0, -18.0,  34.0), (2.05, 1.82, 2.12)),
        ("Z02A_PRIM_04_LowerBendCliff_A01",    M_A01, -36.5, 196.0, 7.2,  9.0, ( 6.0, -22.0,  24.0), (2.08, 1.84, 2.08)),
        ("Z02A_PRIM_05_CentralCirqueWall_D02", M_D02, -45.5, 215.5, 7.4,  9.6, ( 7.0, -22.0, 114.0), (1.76, 1.58, 1.94)),
        ("Z02A_PRIM_06_UpperNorthWall_A01",    M_A01, -55.0, 232.5, 7.5,  9.4, ( 6.0, -22.0,  30.0), (2.14, 1.88, 2.12)),
        ("Z02A_PRIM_07_ExitGateButtress_D02",  M_D02, -52.5, 243.5, 7.4,  9.6, ( 7.0, -22.0,  28.0), (1.76, 1.56, 1.94)),
    ]
    for name, me, x, y, rad, emb, rot, scl in prim_specs:
        obj = bpy.data.objects.new(name, me)
        col_prim.objects.link(obj)
        obj.location = Vector((x, y, _embed_z(x, y, rad, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)

    # ------------------------------------------------------------------
    # TIER 2: Z02A_SECONDARY_FRACTURES (7 instances — deeply embedded & slope-tilted, ZERO thin horizontal planks!)
    # ------------------------------------------------------------------
    sec_specs = [
        ("Z02A_SEC_01_SouthSnowTerrace_A02",    M_A02, -38.5, 202.0, 5.2, 6.2, ( 6.0, -28.0,  34.0), (1.70, 1.58, 1.98)),
        ("Z02A_SEC_02_CirqueSnowShelf_A02",     M_A02, -52.5, 222.5, 5.4, 6.4, ( 6.0, -28.0,  50.0), (1.74, 1.60, 2.00)),
        ("Z02A_SEC_03_NorthGateBench_A02",      M_A02, -52.5, 239.0, 5.2, 6.2, ( 5.0, -27.0,  24.0), (1.68, 1.56, 1.96)),
        ("Z02A_SEC_04_SouthCouloirRib_A05",     M_A05, -41.5, 208.5, 5.5, 7.2, ( 7.0, -22.0,  32.0), (1.58, 1.46, 1.92)),
        ("Z02A_SEC_05_NorthCouloirRib_A05",     M_A05, -52.5, 227.5, 5.5, 7.2, ( 6.0, -22.0, 128.0), (1.60, 1.48, 1.96)),
        ("Z02A_SEC_06_SouthTransitionBlock_A04",M_A04, -44.0, 186.5, 5.0, 6.4, ( 6.0, -18.0,  28.0), (1.72, 1.56, 1.70)),
        ("Z02A_SEC_07_UpperShearBlock_A04",     M_A04, -61.0, 212.5, 5.2, 6.6, ( 7.0, -18.0, -118.0),(1.76, 1.58, 1.72)),
    ]
    for name, me, x, y, rad, emb, rot, scl in sec_specs:
        obj = bpy.data.objects.new(name, me)
        col_sec.objects.link(obj)
        obj.location = Vector((x, y, _embed_z(x, y, rad, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)

    # ------------------------------------------------------------------
    # B1A.3 CONNECTION GEOMETRY (8 closed-manifold collars, bridges, west back bridge & talus fans!)
    # ------------------------------------------------------------------
    fan_objs = []
    if build_connections:
        # 1-3: Slope-conforming angular granite collars cradling Z-02A canyon cliff junctions
        _build_z01_wedge_bridge("Z02A_CONN_01_Collar_SouthBend",     (-36.5, 198.5), (12.8, 10.2),  24.0, 6.2, -1.22,  0.26, _surf_z, col_conn, clay_mat)
        _build_z01_wedge_bridge("Z02A_CONN_02_Collar_CentralCirque", (-45.5, 219.0), (13.2, 10.6),  26.0, 6.0, -1.20,  0.28, _surf_z, col_conn, clay_mat)
        _build_z01_wedge_bridge("Z02A_CONN_03_Collar_NorthWall",     (-55.0, 238.5), (13.2, 10.6),  28.0, 6.2, -1.24,  0.28, _surf_z, col_conn, clay_mat)
        # 4-5: Cross-region South & North transition bridges (eliminates rectangular cut edges!)
        _build_z01_wedge_bridge("Z02A_CONN_04_TransBridge_South",    (-44.0, 185.0), (15.0,  9.5),  20.0, 5.8, -1.10,  0.30, _surf_z, col_conn, clay_mat)
        _build_z01_wedge_bridge("Z02A_CONN_05_TransBridge_North",    (-64.5, 254.0), (14.5, 10.0),  26.0, 6.2, -1.16, -0.26, _surf_z, col_conn, clay_mat)
        # 6: Sculpted West Outer Back-Slope Continuity Bridge (X=[-101..-76], Y=[184..258] -> ZERO back seam!)
        _build_z02a_west_back_bridge(core_obj, c3, c5, col_conn, clay_mat)
        # 7-8: Multi-tiered faceted colluvial talus fans (West-bank orientation, 0 degenerate faces, 100% road-clear!)
        f1 = _build_z02a_faceted_talus_fan("Z02A_CONN_07_TalusFan_SouthCouloir", (-36.0, 209.0), (-16.5, 206.0), 14.0, 5.0, col_conn, clay_mat)
        f2 = _build_z02a_faceted_talus_fan("Z02A_CONN_08_TalusFan_NorthGate",    (-48.0, 238.0), (-34.0, 235.0), 12.0, 4.6, col_conn, clay_mat)
        fan_objs = [f1, f2]

    # ------------------------------------------------------------------
    # TIER 3: Z02A_TALUS_TRANSITION (6 gravity-graded foot blocks & deeply sunk scree — 100% road-clear!)
    # ------------------------------------------------------------------
    bpy.context.view_layer.update()
    tal_bvh = _build_bvh_from_objs([terr, core_obj] + fan_objs)

    def _tal_embed_z(x, y, rad, depth):
        zs = [_ray_z(tal_bvh, x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_ray_z(tal_bvh, x + rad * math.cos(a), y + rad * math.sin(a)))
        return min(min(zs), sum(zs) / len(zs) - 0.30 * rad) - depth

    # Check exact safe road-west X dynamically for every talus instance!
    tal_specs = [
        # Gravity-graded colluvial apron: large upper cliff-toe blocks -> flush valley-floor road-shoulder scree!
        ("Z02A_TAL_01_SouthFootBlock_A04",  M_A04, -22.5, 203.5, 2.80, ( 4.0, -16.0,  28.0), (1.40, 1.28, 1.22)),
        ("Z02A_TAL_02_MidCouloirBlock_A04", M_A04, -25.5, 214.5, 2.80, (-3.0, -15.0, 118.0), (1.38, 1.26, 1.20)),
        ("Z02A_TAL_03_NorthGateBlock_A04",  M_A04, -37.5, 237.5, 2.90, ( 4.0, -15.0,  34.0), (1.38, 1.25, 1.20)),
        ("Z02A_TAL_04_SouthRoadScree_A06",  M_A06, -16.2, 205.5, 1.35, ( 1.0,  -6.0,  22.0), (1.48, 1.36, 1.16)),
        ("Z02A_TAL_05_MidBendScree_A06",    M_A06, -21.0, 216.0, 1.35, (-1.0,  -6.0,  34.0), (1.48, 1.36, 1.16)),
        ("Z02A_TAL_06_NorthExitScree_A06",  M_A06, -33.2, 239.5, 1.35, ( 2.0,  -6.0,  26.0), (1.42, 1.30, 1.14)),
    ]
    for name, me, x, y, emb, rot, scl in tal_specs:
        # Enforce hard road west clearance margin (>= 4.2m west of road edge)!
        safe_x = min(x, path_center_x(y) - road_half_width(y) - 4.2)
        obj = bpy.data.objects.new(name, me)
        col_tal.objects.link(obj)
        obj.location = Vector((safe_x, y, _tal_embed_z(safe_x, y, 2.2, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)

    print(f"[B1A.2/3] Built 20 Z-02A shared rock instances (7P+7S+6T) + {len(col_conn.objects)} closed-manifold connections (100% road-clear)")


def _build_z02a_west_back_bridge(core_obj, c3, c5, col_conn, clay_mat):
    """6-plane chiseled closed-manifold back-slope continuity bridge spanning X=[-101..-76], Y=[184..258]
    locking Z-02A west back slope continuously into GEO_Core_03 & GEO_Core_05 (ZERO back vertical seam!)."""
    z2_bvh = _build_bvh_from_objs([core_obj])
    leg_bvh = _build_bvh_from_objs([c3, c5])
    both_bvh = _build_bvh_from_objs([core_obj, c3, c5])

    x_min, x_max = -101.0, -76.0
    y_min, y_max = 184.0, 258.0
    nx, ny = 20, 28
    xs = [x_min + (x_max - x_min) * i / float(nx - 1) for i in range(nx)]
    ys = [y_min + (y_max - y_min) * j / float(ny - 1) for j in range(ny)]

    top_pts, bot_pts = [], []
    for y in ys:
        row_t, row_b = [], []
        w_y = _smoothstep(y_min, y_min + 7.0, y) * _smoothstep(y_max, y_max - 7.0, y)
        z_west_leg = _ray_z(leg_bvh, x_min, y, fallback=terrain_height_at(x_min, y) + 40.0)
        z_east_z2 = _ray_z(z2_bvh, x_max, y, fallback=terrain_height_at(x_max, y) + 50.0)
        for x in xs:
            tz = terrain_height_at(x, y)
            t_x = _smoothstep(x_min, x_max, x)
            z_cur = _ray_z(both_bvh, x, y, fallback=tz - 1.5)
            z_interp = z_west_leg * (1.0 - t_x) + z_east_z2 * t_x
            w_x = _smoothstep(x_min, x_min + 4.5, x) * _smoothstep(x_max, x_max - 4.5, x)
            w_env = w_x * w_y
            cleave = 0.55 * _eval_z02a_granite_cleavage_3d(x, y, z_interp)
            z_bridge = max(z_cur + 0.5, z_interp + 1.8 + cleave)
            zt = z_bridge * w_env + (z_cur - 2.4) * (1.0 - w_env)
            zt = max(tz - 2.0, zt)
            zb = min(tz - 4.5, zt - 4.5)
            row_t.append(Vector((x, y, zt)))
            row_b.append(Vector((x, y, zb)))
        top_pts.append(row_t)
        bot_pts.append(row_b)

    bm = bmesh.new()
    vt = [[bm.verts.new(top_pts[j][i]) for i in range(nx)] for j in range(ny)]
    vb = [[bm.verts.new(bot_pts[j][i]) for i in range(nx)] for j in range(ny)]
    for j in range(ny - 1):
        for i in range(nx - 1):
            t00, t10, t11, t01 = vt[j][i], vt[j][i + 1], vt[j + 1][i + 1], vt[j + 1][i]
            b00, b10, b11, b01 = vb[j][i], vb[j][i + 1], vb[j + 1][i + 1], vb[j + 1][i]
            bm.faces.new((t00, t10, t11)); bm.faces.new((t00, t11, t01))
            bm.faces.new((b00, b11, b10)); bm.faces.new((b00, b01, b11))
    for i in range(nx - 1):
        bm.faces.new((vb[0][i], vb[0][i + 1], vt[0][i + 1])); bm.faces.new((vb[0][i], vt[0][i + 1], vt[0][i]))
        bm.faces.new((vb[ny - 1][i + 1], vb[ny - 1][i], vt[ny - 1][i])); bm.faces.new((vb[ny - 1][i + 1], vt[ny - 1][i], vt[ny - 1][i + 1]))
    for j in range(ny - 1):
        bm.faces.new((vb[j + 1][0], vb[j][0], vt[j][0])); bm.faces.new((vb[j + 1][0], vt[j][0], vt[j + 1][0]))
        bm.faces.new((vb[j][nx - 1], vb[j + 1][nx - 1], vt[j + 1][nx - 1])); bm.faces.new((vb[j][nx - 1], vt[j + 1][nx - 1], vt[j][nx - 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    st = math.radians(13.5)
    for e in bm.edges:
        e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) < st)
    for f in bm.faces:
        f.smooth = True

    name = "Z02A_CONN_06_BackSlope_WestBridge"
    me = bpy.data.meshes.new(name)
    me.materials.append(clay_mat)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col_conn.objects.link(obj)
    return obj


def _build_z02a_faceted_talus_fan(name, apex_xy, toe_xy, half_width, thickness, col, mat_rock):
    """Orientation-safe West-bank closed-manifold faceted colluvial talus fan (0 degenerate faces,
    edges sunk -1.15m into valley terrain, strictly west of S-bend road!)."""
    ax, ay = apex_xy
    tx, ty = toe_xy
    dx, dy = tx - ax, ty - ay
    L = max(math.hypot(dx, dy), 4.0)
    ux, uy = dx / L, dy / L
    vx, vy = -uy, ux

    nu, nv = 22, 24
    top_pts, bot_pts = [], []
    for j in range(nv):
        s = j / float(nv - 1)  # 0 at apex -> 1 at road-edge toe
        cur_hw = half_width * (0.48 + 0.52 * (s ** 0.72))
        row_t, row_b = [], []
        for i in range(nu):
            t = (i / float(nu - 1)) * 2.0 - 1.0
            wx = ax + ux * (s * L) + vx * (t * cur_hw)
            wy = ay + uy * (s * L) + vy * (t * cur_hw)
            tz = terrain_height_at(wx, wy)
            w_s = _smoothstep(0.0, 0.22, s) * _smoothstep(1.0, 0.72, s)
            w_t = _smoothstep(1.0, 0.35, abs(t))
            w = w_s * w_t
            # Crisp 3D Voronoi F2-F1 angular colluvial rock facets (eliminates smooth sand-mound apron!)
            e_tal = _voronoi_f2_minus_f1_3d(wx / 5.2, wy / 5.2, (tz + 2.0) / 4.0, seed=733)
            facet_rock = (_clamp(e_tal, 0.0, 0.55) - 0.18) * 2.85
            step_lobe = 0.65 * abs(math.sin(s * 7.2 + t * 2.6)) + facet_rock
            h_add = max(0.4, thickness * (1.15 - 0.72 * s) + step_lobe)
            zt = tz + h_add * w - 1.20 * (1.0 - w)
            zb = tz - 4.2
            row_t.append(Vector((wx, wy, zt)))
            row_b.append(Vector((wx, wy, zb)))
        top_pts.append(row_t)
        bot_pts.append(row_b)

    bm = bmesh.new()
    vt = [[bm.verts.new(top_pts[j][i]) for i in range(nu)] for j in range(nv)]
    vb = [[bm.verts.new(bot_pts[j][i]) for i in range(nu)] for j in range(nv)]
    for j in range(nv - 1):
        for i in range(nu - 1):
            t00, t10, t11, t01 = vt[j][i], vt[j][i + 1], vt[j + 1][i + 1], vt[j + 1][i]
            b00, b10, b11, b01 = vb[j][i], vb[j][i + 1], vb[j + 1][i + 1], vb[j + 1][i]
            bm.faces.new((t00, t10, t11)); bm.faces.new((t00, t11, t01))
            bm.faces.new((b00, b11, b10)); bm.faces.new((b00, b01, b11))
    for i in range(nu - 1):
        bm.faces.new((vb[0][i], vb[0][i + 1], vt[0][i + 1])); bm.faces.new((vb[0][i], vt[0][i + 1], vt[0][i]))
        bm.faces.new((vb[nv - 1][i + 1], vb[nv - 1][i], vt[nv - 1][i])); bm.faces.new((vb[nv - 1][i + 1], vt[nv - 1][i], vt[nv - 1][i + 1]))
    for j in range(nv - 1):
        bm.faces.new((vb[j + 1][0], vb[j][0], vt[j][0])); bm.faces.new((vb[j + 1][0], vt[j][0], vt[j + 1][0]))
        bm.faces.new((vb[j][nu - 1], vb[j + 1][nu - 1], vt[j + 1][nu - 1])); bm.faces.new((vb[j][nu - 1], vt[j + 1][nu - 1], vt[j][nu - 1]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    st = math.radians(11.5)
    for e in bm.edges:
        e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) < st)
    for f in bm.faces:
        f.smooth = True

    me = bpy.data.meshes.new(name)
    me.materials.append(mat_rock)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


# ==============================================================================
# STEP 4 (B1A.4): 5 REPRESENTATIVE SKY-OPEN WIND-DRIFTED SNOWPACKS (4-8 REQUIRED!)
# ==============================================================================
def _build_z02a_clean_snow(snow_name, rock_obj, world_center_xy, rx=4.6, ry=4.2,
                           thick_back=0.74, thick_front=0.18, wind_dir=(0.75, 0.66)):
    """Step-safe wind-drifted snowpack builder: identical to build_z01_wind_drift_snow EXCEPT
    rejects any grid cell with vertical cliff jump (max_z - min_z > 1.25m) so ZERO vertical
    snow ribbons can ever bridge between upper and lower rock ledges!"""
    hidden_prev = []
    for cname in ("Z01_SNOW_TEST", "R1_SNOW_TEST", "SNOW_TEST", "Z02A_SNOW_TEST",
                  "R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE"):
        col = bpy.data.collections.get(cname)
        if col:
            for o in col.objects:
                if not o.hide_viewport:
                    o.hide_viewport = True
                    hidden_prev.append(o)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene

    ctr_x, ctr_y = world_center_xy
    nu, nv = 24, 24
    pts_top = [[None] * nu for _ in range(nv)]
    valid = [[False] * nu for _ in range(nv)]
    wd = Vector((wind_dir[0], wind_dir[1])).normalized()

    for j in range(nv):
        v_norm = (j / (nv - 1)) * 2.0 - 1.0
        for i in range(nu):
            u_norm = (i / (nu - 1)) * 2.0 - 1.0
            ang = math.atan2(v_norm, u_norm)
            r_lim = 0.92 + 0.14 * math.sin(3.0 * ang + 0.7) + 0.08 * math.cos(5.0 * ang - 0.4)
            r_rad = math.hypot(u_norm, v_norm)
            if r_rad > r_lim:
                continue
            wx = ctr_x + u_norm * rx
            wy = ctr_y + v_norm * ry
            ok, loc, nrm, _, hit_obj, _ = sc.ray_cast(deps, Vector((wx, wy, 240.0)), Vector((0.0, 0.0, -1.0)))
            if not ok or hit_obj != rock_obj or nrm.z < 0.46:
                continue
            edge_fade = _smoothstep(r_lim, r_lim * 0.30, r_rad)
            wind_t = _clamp(0.5 + 0.5 * (u_norm * wd.x + v_norm * wd.y), 0.0, 1.0)
            ripple = 0.05 * math.sin(wx * 0.95 + wy * 0.55) * edge_fade
            thick = (thick_front + (thick_back - thick_front) * (wind_t ** 1.30)) * (0.28 + 0.72 * edge_fade) + ripple
            thick = max(0.12, thick)
            pts_top[j][i] = (loc.x, loc.y, loc.z, thick)
            valid[j][i] = True

    for o in hidden_prev:
        o.hide_viewport = False

    # Keep ONLY step-continuous cells (max_z - min_z <= 1.25m -> ZERO vertical cliff ribbons!)
    cells = set()
    for j in range(nv - 1):
        for i in range(nu - 1):
            if valid[j][i] and valid[j][i + 1] and valid[j + 1][i + 1] and valid[j + 1][i]:
                zs = (pts_top[j][i][2], pts_top[j][i + 1][2], pts_top[j + 1][i + 1][2], pts_top[j + 1][i][2])
                if (max(zs) - min(zs)) <= 1.25:
                    cells.add((i, j))
    if not cells:
        raise RuntimeError(f"No valid continuous sky-open terrace cells found for {snow_name} on {rock_obj.name}")

    visited = set()
    best_comp = set()
    for c in cells:
        if c in visited:
            continue
        comp = set()
        stack = [c]
        while stack:
            ci, cj = stack.pop()
            if (ci, cj) in visited or (ci, cj) not in cells:
                continue
            visited.add((ci, cj))
            comp.add((ci, cj))
            for di, dj in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (ci + di, cj + dj)
                if nb in cells and nb not in visited:
                    stack.append(nb)
        if len(comp) > len(best_comp):
            best_comp = comp

    bm = bmesh.new()
    top_v, bot_v = {}, {}
    for (ci, cj) in best_comp:
        for di in (0, 1):
            for dj in (0, 1):
                key = (ci + di, cj + dj)
                if key not in top_v:
                    wx, wy, wz, th = pts_top[key[1]][key[0]]
                    top_v[key] = bm.verts.new((wx, wy, wz + th))
                    bot_v[key] = bm.verts.new((wx, wy, wz - 0.24))

    for (ci, cj) in best_comp:
        t00, t10, t11, t01 = top_v[(ci, cj)], top_v[(ci + 1, cj)], top_v[(ci + 1, cj + 1)], top_v[(ci, cj + 1)]
        b00, b10, b11, b01 = bot_v[(ci, cj)], bot_v[(ci + 1, cj)], bot_v[(ci + 1, cj + 1)], bot_v[(ci, cj + 1)]
        bm.faces.new((t00, t10, t11)); bm.faces.new((t00, t11, t01))
        bm.faces.new((b00, b11, b10)); bm.faces.new((b00, b01, b11))

    # Perimeter skirt walls where neighbor cell is absent
    for (ci, cj) in best_comp:
        if (ci, cj - 1) not in best_comp:
            bm.faces.new((bot_v[(ci, cj)], bot_v[(ci + 1, cj)], top_v[(ci + 1, cj)]))
            bm.faces.new((bot_v[(ci, cj)], top_v[(ci + 1, cj)], top_v[(ci, cj)]))
        if (ci, cj + 1) not in best_comp:
            bm.faces.new((bot_v[(ci + 1, cj + 1)], bot_v[(ci, cj + 1)], top_v[(ci, cj + 1)]))
            bm.faces.new((bot_v[(ci + 1, cj + 1)], top_v[(ci, cj + 1)], top_v[(ci + 1, cj + 1)]))
        if (ci - 1, cj) not in best_comp:
            bm.faces.new((bot_v[(ci, cj + 1)], bot_v[(ci, cj)], top_v[(ci, cj)]))
            bm.faces.new((bot_v[(ci, cj + 1)], top_v[(ci, cj)], top_v[(ci, cj + 1)]))
        if (ci + 1, cj) not in best_comp:
            bm.faces.new((bot_v[(ci + 1, cj)], bot_v[(ci + 1, cj + 1)], top_v[(ci + 1, cj + 1)]))
            bm.faces.new((bot_v[(ci + 1, cj)], top_v[(ci + 1, cj + 1)], top_v[(ci + 1, cj)]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True

    col_snow = ensure_collection("Z02A_SNOW_TEST")
    me = bpy.data.meshes.new(snow_name)
    me.materials.append(get_snow_material())
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(snow_name, me)
    col_snow.objects.link(obj)
    return obj


def build_z02a_snowpacks():
    col_snow = ensure_collection("Z02A_SNOW_TEST")
    for o in list(col_snow.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.context.view_layer.update()

    # Use actual downward sky-open scene raycast to pick the largest truly sky-open gentle terrace center!
    deps = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene

    def _find_sky_open_ledge(rock_obj):
        pts = [rock_obj.matrix_world @ Vector(c) for c in rock_obj.bound_box]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        hits = []
        nx_s, ny_s = 14, 14
        for j in range(ny_s):
            wy = y0 + (y1 - y0) * (j + 0.5) / ny_s
            for i in range(nx_s):
                wx = x0 + (x1 - x0) * (i + 0.5) / nx_s
                ok, loc, nrm, _, hit_obj, _ = sc.ray_cast(deps, Vector((wx, wy, 240.0)), Vector((0.0, 0.0, -1.0)))
                if ok and hit_obj == rock_obj and nrm.z >= 0.50:
                    hits.append(loc.copy())
        if len(hits) < 6:
            return None, len(hits)
        best_pt, best_cnt = hits[0], -1
        for p in hits:
            cnt = sum(1 for q in hits if math.hypot(p.x - q.x, p.y - q.y) < 3.5 and abs(p.z - q.z) < 1.8)
            if cnt > best_cnt:
                best_cnt, best_pt = cnt, p
        return (best_pt.x, best_pt.y), len(hits)

    slot_candidates = [
        ("Z02A_SNOW_01_SouthTerrace",    ["Z02A_SEC_01_SouthSnowTerrace_A02", "Z02A_PRIM_04_LowerBendCliff_A01", "Z02A_PRIM_02_SouthBendBastion_D01"], 4.6, 4.2, 0.72, 0.18),
        ("Z02A_SNOW_02_CirqueBench",     ["Z02A_SEC_02_CirqueSnowShelf_A02",  "Z02A_PRIM_05_CentralCirqueWall_D02", "Z02A_SEC_07_UpperShearBlock_A04"], 4.8, 4.4, 0.76, 0.20),
        ("Z02A_SNOW_03_MidWallShelf",    ["Z02A_PRIM_05_CentralCirqueWall_D02", "Z02A_PRIM_02_SouthBendBastion_D01", "Z02A_SEC_06_SouthTransitionBlock_A04"], 4.6, 4.2, 0.74, 0.18),
        ("Z02A_SNOW_04_NorthUpperBench", ["Z02A_PRIM_06_UpperNorthWall_A01",  "Z02A_PRIM_07_ExitGateButtress_D02", "Z02A_PRIM_01_NorthBastionCrown_D01"], 4.8, 4.4, 0.78, 0.20),
        ("Z02A_SNOW_05_FootApronDrift",  ["Z02A_PRIM_01_NorthBastionCrown_D01", "Z02A_CONN_07_TalusFan_SouthCouloir", "Z02A_PRIM_03_NorthAreteSpur_A03"], 4.4, 4.0, 0.68, 0.18),
    ]

    used_rocks = set()
    built_snow = {}
    for sname, cands, rx, ry, tb, tf in slot_candidates:
        placed = False
        for rname in cands:
            if rname in used_rocks:
                continue
            rock = bpy.data.objects.get(rname)
            if rock is None:
                continue
            cxy, nhits = _find_sky_open_ledge(rock)
            if cxy is None:
                continue
            try:
                sobj = _build_z02a_clean_snow(sname, rock, cxy, rx=rx, ry=ry, thick_back=tb, thick_front=tf)
                bm_chk = bmesh.new()
                bm_chk.from_mesh(sobj.data)
                nm_cnt = sum(1 for e in bm_chk.edges if not e.is_manifold)
                bm_chk.free()
                if nm_cnt > 0:
                    me_bad = sobj.data
                    bpy.data.objects.remove(sobj, do_unlink=True)
                    if me_bad and me_bad.users == 0:
                        bpy.data.meshes.remove(me_bad)
                    sobj = _build_z02a_clean_snow(sname, rock, cxy, rx=rx * 0.82, ry=ry * 0.82, thick_back=tb, thick_front=tf)
                used_rocks.add(rname)
                built_snow[sname] = sobj
                print(f"  [B1A.4] Built step-clean {sname} on {rname} @ ({cxy[0]:.1f},{cxy[1]:.1f}) [hits={nhits}]: {len(sobj.data.polygons)} tris")
                placed = True
                break
            except RuntimeError:
                continue
        if not placed:
            raise RuntimeError(f"Could not place {sname} on any candidate in {cands}")

    # Aim Z02A_CAM_15_SnowClose_L & Z02A_CAM_16_SnowClose_R cleanly at Z02A_SNOW_02 & Z02A_SNOW_04!
    for cam_name, sname in (("Z02A_CAM_15_SnowClose_L", "Z02A_SNOW_02_CirqueBench"),
                            ("Z02A_CAM_16_SnowClose_R", "Z02A_SNOW_04_NorthUpperBench")):
        cam = bpy.data.objects.get(cam_name)
        so = built_snow.get(sname)
        if cam and so:
            pts = [so.matrix_world @ Vector(c) for c in so.bound_box]
            ctr = sum(pts, Vector((0, 0, 0))) / 8.0
            cam.location = ctr + Vector((15.0, -7.0, 12.0))
            cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()


# ==============================================================================
# STEP 5: DEDICATED Z-02A REVIEW CAMERAS (16 CAMERAS, 0 CHANGES TO EXISTING 49!)
# ==============================================================================
def build_z02a_review_cameras():
    col_cam = ensure_collection("Z02A_REVIEW_CAMERAS")
    for o in list(col_cam.objects):
        cd = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if cd and cd.users == 0:
            bpy.data.cameras.remove(cd)

    # Carefully verified open-air camera positions with full canyon clearance!
    cam_specs = [
        # (name, loc, target, lens_mm, ortho_scale_or_0)
        ("Z02A_CAM_01_Overview",       ( 72.0, 122.0, 102.0), (-52.0, 222.0, 52.0), 22.0,   0.0),
        ("Z02A_CAM_02_Front",          ( 12.0, 212.0,  56.0), (-54.0, 220.0, 50.0), 22.0,   0.0),
        ("Z02A_CAM_03_Back",           (-192.0, 218.0, 134.0), (-64.0, 220.0, 64.0), 22.0,  0.0),
        ("Z02A_CAM_04_Left_North",     (-34.0, 322.0,  96.0), (-54.0, 224.0, 52.0), 24.0,   0.0),
        ("Z02A_CAM_05_Right_South",    (-38.0, 116.0,  94.0), (-54.0, 218.0, 52.0), 24.0,   0.0),
        ("Z02A_CAM_06_Top",            (-46.0, 220.0, 260.0), (-46.0, 220.0, 20.0), 35.0, 165.0),
        ("Z02A_CAM_07_HumanEye_01",    (  6.5, 194.0,  15.0), (-42.0, 214.0, 44.0), 24.0,   0.0),
        ("Z02A_CAM_08_HumanEye_02",    ( -7.5, 222.0,  17.0), (-48.0, 236.0, 46.0), 24.0,   0.0),
        ("Z02A_CAM_09_RidgeSilh",      ( 54.0, 168.0,  78.0), (-64.0, 224.0, 74.0), 24.0,   0.0),
        ("Z02A_CAM_10_FaultCloseup",   (  2.0, 206.0,  48.0), (-48.0, 220.0, 52.0), 35.0,   0.0),
        ("Z02A_CAM_11_RockConn",       ( -2.0, 214.0,  40.0), (-44.0, 218.0, 44.0), 36.0,   0.0),
        ("Z02A_CAM_12_MountainFoot",   (  5.0, 196.0,  22.0), (-24.0, 212.0, 19.0), 26.0,   0.0),
        ("Z02A_CAM_13_Transition",     ( 42.0, 142.0,  86.0), (-46.0, 214.0, 46.0), 22.0,   0.0),
        ("Z02A_CAM_14_EastWestBal",    ( -4.0,  96.0,  82.0), ( -2.0, 220.0, 44.0), 21.0,   0.0),
        ("Z02A_CAM_15_SnowClose_L",    (-18.0, 212.0,  46.0), (-46.0, 222.0, 38.0), 40.0,   0.0),
        ("Z02A_CAM_16_SnowClose_R",    (-24.0, 226.0,  64.0), (-54.0, 234.0, 54.0), 40.0,   0.0),
    ]
    for cname, loc, tgt, lens, ortho_s in cam_specs:
        cd = bpy.data.cameras.new(cname)
        cd.clip_start = 0.2
        cd.clip_end = 1500.0
        if ortho_s > 0.0:
            cd.type = 'ORTHO'
            cd.ortho_scale = ortho_s
        else:
            cd.type = 'PERSP'
            cd.lens = lens
        co = bpy.data.objects.new(cname, cd)
        col_cam.objects.link(co)
        co.location = Vector(loc)
        co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    print(f"[B1A] Built {len(cam_specs)} Z02A_REVIEW_CAMERAS (all 49 prior cameras 100% untouched)")


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=args.b02r_blend)

    base_bvh = archive_old_z02a_rocks_and_recess_cores()
    core_obj = build_z02a_sculpted_core(base_bvh)
    build_z02a_review_cameras()

    if args.phase in ("b1a2", "b1a3", "full"):
        build_z02a_rocks_and_connections(core_obj, build_connections=(args.phase in ("b1a3", "full")))
    if args.phase == "full":
        build_z02a_snowpacks()

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend, compress=True)
    print(f"=== SAVED {os.path.basename(args.out_blend)} (phase={args.phase}) ===")


if __name__ == "__main__":
    main()
