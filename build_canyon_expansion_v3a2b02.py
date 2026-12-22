"""
Stage 3A.2B.0.2: Adjacent Canyon Geology Expansion & Continuity Validation (Zone Z-01)
  Baseline: dragonspine_geology_finalized_v3a2b01.blend (100% frozen & untouched!)
  Output:   dragonspine_canyon_expansion_v3a2b02.blend

Zone Z-01 Construction Scope (per CANYON_REGION_PLAN_V3A2B.md):
  - Main Sculpted Footprint: X = [+12.0, +92.0]m (80m), Y = [124.0, 208.0]m (84m)
  - Northern Solid Interlock Skirt: Y = [208.0, 214.0]m (tucks cleanly inside B0.1's solid
    southern belly without modifying a single vertex of frozen R1_GEO_Core_ExitEast_Sculpted!)
  - Southern & Eastern Edge Continuity: Smoothly locks to GEO_Core_04 / GEO_Core_02 heights at
    Y = 124m and X = 92m with 0.000m vertex change outside X=[12..92], Y=[124..208]!
  - West S-Bend Road Protection: Strictly preserves full canyon road clearance along TERRAIN_PATH.
  - Superseded Old Z-01 Rocks (15): Archived cleanly to hidden Z01_BASELINE_REFERENCE (zero data loss).
  - Shared Source Rock Meshes (A01-A06, D01-D02): 100% READ-ONLY & SHA-256 unchanged!
  - All 33 Existing Formal Cameras & Frozen Landmark: 100% UNCHANGED!

Modular Subphases:
  --phase b02b : Local recess + Z01_GEO_Core_EastMid_Sculpted + Z01_REVIEW_CAMERAS + Expansion_CoreOnly.png
  --phase b02c : + 3-tier multi-scale rock strata (26 instances) + 8 angular connection/transition wedges
  --phase b02d : + Visual-defect refinement pass on Z-01 transition/crevices
  --phase full : Complete b02b -> b02c -> b02d + 3 wind-drifted snowpacks (Z01_SNOW_01..03)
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

from build_canyon_v3a2ar import terrain_height_at, path_center_x
from lock_baseline_v3a2b02 import Z01_SUPERSEDED_OLD_ROCKS, Z01_LOCAL_RECESS_CORES

Z01_X_MIN, Z01_X_MAX = 12.0, 92.0
Z01_Y_MIN, Z01_Y_MAX = 124.0, 208.0
Z01_Y_INTERLOCK_MAX = 214.0


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--b01_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_finalized_v3a2b01.blend"))
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02.blend"))
    p.add_argument("--phase", choices=["b02b", "b02c", "b02d", "full"], default="full")
    p.add_argument("--preview_dir", default="", help="Optional dir to render quick verification clay views")
    return p.parse_args(argv)


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(edge0, edge1, x):
    if abs(edge1 - edge0) < 1e-9:
        return 0.0
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _point_to_seg_2d(px, py, ax, ay, bx, by):
    abx, aby = bx - ax, by - ay
    denom = abx * abx + aby * aby
    t = _clamp(((px - ax) * abx + (py - ay) * aby) / denom, 0.0, 1.0) if denom > 1e-9 else 0.0
    return math.hypot(px - (ax + abx * t), py - (ay + aby * t)), t


def ensure_collection(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        if parent is None:
            bpy.context.scene.collection.children.link(c)
        else:
            parent.children.link(c)
    return c


def get_clay_material():
    """Reuse exact existing neutral clay material from B0.1 so Z-01 & Z-00 match 100%!"""
    for mname in ("MAT_R1_Clay_Rock", "MAT_Clay_Neutral", "MAT_Rock_Clay"):
        m = bpy.data.materials.get(mname)
        if m is not None:
            return m
    r1c = bpy.data.objects.get("R1_GEO_Core_ExitEast_Sculpted")
    if r1c and r1c.data.materials and r1c.data.materials[0]:
        return r1c.data.materials[0]
    m = bpy.data.materials.new("MAT_Z01_Clay_Rock")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.46, 0.47, 0.49, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.84
    return m


def get_snow_material():
    r1s = bpy.data.objects.get("R1_SNOW_ExitTerrace")
    if r1s and r1s.data.materials and r1s.data.materials[0]:
        return r1s.data.materials[0]
    m = bpy.data.materials.new("MAT_Z01_Snow_Clay")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (0.86, 0.89, 0.93, 1.0)
        bsdf.inputs["Roughness"].default_value = 0.62
    return m


def _build_bvh_from_objs(objs):
    bm = bmesh.new()
    for o in objs:
        if o is None or o.type != 'MESH':
            continue
        b_tmp = bmesh.new()
        b_tmp.from_mesh(o.data)
        b_tmp.transform(o.matrix_world)
        vmap = {v.index: bm.verts.new(v.co) for v in b_tmp.verts}
        for f in b_tmp.faces:
            try:
                bm.faces.new([vmap[v.index] for v in f.verts])
            except ValueError:
                pass
        b_tmp.free()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def _ray_z(bvh, x, y, fallback=None):
    loc, _, _, _ = bvh.ray_cast(Vector((x, y, 280.0)), Vector((0.0, 0.0, -1.0)), 420.0)
    if loc is not None:
        return loc.z
    return fallback if fallback is not None else terrain_height_at(x, y)


def _hash3(ix, iy, iz, seed):
    n = ix * 374761393 + iy * 668265263 + iz * 2147483647 + seed * 1274126177
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    u = ((n & 0xFFFF) / 65535.0) * 0.76 + 0.12
    v = (((n >> 16) & 0xFFFF) / 65535.0) * 0.76 + 0.12
    n2 = (n * 1103515245 + 12345) & 0x7FFFFFFF
    w = ((n2 & 0xFFFF) / 65535.0) * 0.76 + 0.12
    return u, v, w


def _voronoi_f2_minus_f1_3d(px, py, pz, seed=31):
    ix0, iy0, iz0 = math.floor(px), math.floor(py), math.floor(pz)
    d1, d2 = 1e9, 1e9
    for dz in (-1, 0, 1):
        cz = iz0 + dz
        for dy in (-1, 0, 1):
            cy = iy0 + dy
            for dx in (-1, 0, 1):
                cx = ix0 + dx
                ox, oy, oz = _hash3(cx, cy, cz, seed)
                ddx, ddy, ddz = (cx + ox) - px, (cy + oy) - py, (cz + oz) - pz
                dist = math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz)
                if dist < d1:
                    d2 = d1
                    d1 = dist
                elif dist < d2:
                    d2 = dist
    return d2 - d1


def _eval_z01_granite_cleavage_3d(wx, wy, wz):
    """
    Distinct Z-01 directional alpine granite cleavage field (NOT copied from B0.1!):
      - Primary joint strike rotates smoothly along the canyon S-bend from -34 deg (Y=128)
        to -26 deg (Y=206) so fracture beds naturally turn into B0.1's -26 deg strike!
      - Conjugate dihedral shear at +52 deg -> crisp angular granite ledges & risers.
      - Distinct seeds (311 / 419) & asymmetric stepped dip beds -> ZERO module duplication!
    """
    strike_deg = -34.0 + 8.0 * _smoothstep(128.0, 206.0, wy)
    ca = math.cos(math.radians(strike_deg))
    sn = math.sin(math.radians(strike_deg))
    u = (wx - 54.0) * ca + (wy - 168.0) * sn
    v = -(wx - 54.0) * sn + (wy - 168.0) * ca
    w_dip = wz - 0.30 * u + 0.12 * v

    # 1) Macro fractured granite plates (crisp flat-to-stepped slabs)
    e_macro = _voronoi_f2_minus_f1_3d(u / 19.5, v / 13.5, w_dip / 11.0, seed=311)
    macro_block = (_clamp(e_macro, 0.0, 0.62) - 0.25) * 4.8

    # 2) Meso conjugate shear facets (+52 deg oblique dihedral!)
    cb = math.cos(math.radians(52.0))
    sb = math.sin(math.radians(52.0))
    u2 = (wx - 54.0) * cb + (wy - 168.0) * sb
    v2 = -(wx - 54.0) * sb + (wy - 168.0) * cb
    e_meso = _voronoi_f2_minus_f1_3d(u2 / 9.8, v2 / 8.2, w_dip / 6.8, seed=419)
    meso_block = (_clamp(e_meso, 0.0, 0.52) - 0.21) * 2.3

    # 3) Asymmetric dipping fault-bench steps (strong stepped granite ledges!)
    bed_phase = w_dip * 0.38 + 0.62 * math.sin(v * 0.095 + 1.1)
    strata = 1.25 * (math.sin(bed_phase) + 0.42 * math.sin(2.0 * bed_phase - 0.5))

    return macro_block + meso_block + strata


# ==============================================================================
# STEP 1 (B0.2.1 / B0.2.2): ARCHIVE OLD Z-01 ROCKS + STRICT INTERIOR RECESS
# ==============================================================================
def archive_old_z01_rocks_and_recess_cores():
    ref_col = ensure_collection("Z01_BASELINE_REFERENCE")
    ref_col.hide_viewport = True
    ref_col.hide_render = True

    archived = 0
    for rname in Z01_SUPERSEDED_OLD_ROCKS:
        obj = bpy.data.objects.get(rname)
        if obj is None:
            continue
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        ref_col.objects.link(obj)
        obj.hide_viewport = True
        obj.hide_render = True
        archived += 1

    # Capture unmodified baseline core BVH BEFORE local interior recession!
    base_core_objs = [bpy.data.objects.get(n) for n in Z01_LOCAL_RECESS_CORES]
    base_bvh = _build_bvh_from_objs(base_core_objs)

    # Locally recess GEO_Core_04 / 02 / 06 STRICTLY inside X=[12..92], Y=[124..208]
    # Mathematically 0.000m change to EVERY vertex outside that exact box!
    recessed_verts = 0
    for cname in Z01_LOCAL_RECESS_CORES:
        obj = bpy.data.objects.get(cname)
        if obj is None:
            continue
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        me = obj.data
        for v in me.vertices:
            wp = mw @ v.co
            if not (Z01_X_MIN <= wp.x <= Z01_X_MAX and Z01_Y_MIN <= wp.y <= Z01_Y_MAX):
                continue
            # Smooth interior margin so boundary vertices at X=12/92 or Y=124/208 move 0.000m!
            wx_in = _smoothstep(Z01_X_MIN, Z01_X_MIN + 7.0, wp.x) * _smoothstep(Z01_X_MAX, Z01_X_MAX - 8.0, wp.x)
            wy_in = _smoothstep(Z01_Y_MIN, Z01_Y_MIN + 7.5, wp.y) * _smoothstep(Z01_Y_MAX, Z01_Y_MAX - 5.5, wp.y)
            w = wx_in * wy_in
            if w <= 1e-5:
                continue
            tz = terrain_height_at(wp.x, wp.y)
            if wp.z > tz - 2.0:
                drop = 22.0 * w
                wp.z = max(tz - 3.5, wp.z - drop)
                v.co = mw_inv @ wp
                recessed_verts += 1
        me.update()

    print(f"[B0.2b] Archived {archived} superseded old Z-01 rocks; locally recessed {recessed_verts} interior core verts (0.000m outside Z-01)")
    return base_bvh


# ==============================================================================
# STEP 2 (B0.2.2): BUILD INDEPENDENT 360-DEG SOLID GRANITE CORE (Z01_GEO_Core_EastMid_Sculpted)
# ==============================================================================
def build_z01_sculpted_core(base_bvh):
    r1_core = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    r1_bvh = _build_bvh_from_objs([r1_core])

    def _x_foot(y):
        # Respects the S-bend road: X>=24.5m in Y=124..155, curving smoothly to X>=17.5m at Y=204!
        return 24.8 - 7.3 * _smoothstep(154.0, 204.0, y)

    def _crest_x(y):
        # Distinct Z-01 curved alpine ridge spine connecting smoothly into B0.1 South Peak crest (X=57.5 at Y=214!)
        if y >= 194.0:
            t = _smoothstep(194.0, 214.0, y)
            return 66.5 * (1.0 - t) + 57.5 * t
        return 64.0 + 7.5 * math.sin((y - 144.0) * 0.055) - 2.0 * math.cos((y - 126.0) * 0.09)

    def _macro_elevation(x, y):
        """
        Build a TRUE 360-DEG SOLID GROUNDED ALPINE MASSIF (ZERO flat vertical cake-slice walls!):
          - West canyon escarpment rises sharply from road foot X_foot(y) to jagged V-arête ridge crest X_crest(y)
          - East back-headwall descends naturally at 46-54 deg to ground by X=91.5 (360-deg sculpted rock!)
          - South flank descends naturally at 44-52 deg to ground by Y=124.5 (interlocking seamlessly with
            un-recessed GEO_Core_04/02 & PM_R05 south of Y=124 — ZERO cake-slice cut wall!)
          - North transition ridge stays HIGH (Z~82-88m) right across Y=202..212 to lock continuously into
            frozen B0.1's South Peak Horn (Y=214, X=57.5, Z=91m), then tucks cleanly INSIDE B0.1's solid
            belly at Y=212..214 (ZERO V-trench, ZERO B0.1 poke-through, 0.000m B0.1 modification!)
        """
        tz = terrain_height_at(x, y)
        xf = _x_foot(y)
        xc = _crest_x(y)

        # Along-canyon ridge crest elevation profile (asymmetric alpine skyline rising toward B0.1!):
        #   Y=136: ~68m (South Spur) -> Y=154: ~79m (Mid Shoulder) -> Y=179: ~97m (Main Fault-Spur Summit)
        #   -> Y=202: ~83m (High Connecting Alpine Col!) -> Y=212: ~88m (locks into B0.1 South Peak Horn!)
        crest_z = 66.0 + 21.0 * _smoothstep(130.0, 178.0, y)
        # Main Fault-Spur Summit Horn at Y=179 (sharp Matterhorn-style angular peak!)
        d_p1 = abs(y - 179.0)
        if d_p1 < 22.0:
            crest_z += 15.5 * ((1.0 - d_p1 / 22.0) ** 1.65)
        # Secondary Stepped Shoulder Peak at Y=151
        d_p2 = abs(y - 151.0)
        if d_p2 < 16.0:
            crest_z += 8.8 * ((1.0 - d_p2 / 16.0) ** 1.50)
        # High Natural Alpine Col/Saddle at Y=196..206 (smooth continuous alpine saddle, ZERO shark-fin spike!)
        d_col = abs(y - 201.0)
        if d_col < 15.0:
            crest_z -= 7.5 * _smoothstep(15.0, 0.0, d_col)

        # Transverse profile: West canyon cliff (steep granite escarpment) vs East glacial back-headwall!
        if x <= xc:
            u = _clamp((x - xf) / max(xc - xf, 12.0), 0.0, 1.0)
            prof_x = (u ** 1.12) * (0.86 + 0.14 * _smoothstep(0.55, 1.0, u))
        else:
            # Solid 44-50 deg glacial back-headwall (robust crest thickness -> zero thin paper ridge!)
            u_e = _clamp((Z01_X_MAX - 0.8 - x) / max(Z01_X_MAX - 0.8 - xc, 14.0), 0.0, 1.0)
            prof_x = (u_e ** 0.96)

        # South flank natural 44-52 deg alpine descent to ground at Y=124.8 (ZERO vertical cake-slice wall!)
        prof_s = _clamp((y - (Z01_Y_MIN + 0.8)) / 20.0, 0.0, 1.0) ** 1.02

        z_sculpt = tz + (crest_z - tz) * prof_x * prof_s

        # Solid bilateral V-arête ridge along X_crest(y) (crisp pointed alpine peak!)
        dx_c = abs(x - xc)
        if dx_c < 14.0 and prof_s > 0.25:
            v_arete = (1.0 - dx_c / 14.0) ** 1.55
            z_sculpt += 5.8 * v_arete * _smoothstep(132.0, 148.0, y) * _smoothstep(211.0, 200.0, y)

        # Forward Stepped Cliff Prow / Buttress at (46.5, 155.0)
        d_prow = math.hypot((x - 46.5) / 14.0, (y - 155.0) / 15.0)
        if d_prow < 1.0:
            z_sculpt += 9.2 * ((1.0 - d_prow) ** 1.35) * prof_s

        # North-Transition Cliff Buttress at (43.5, 194.5) carrying wall mass smoothly into B0.1 South Wall
        d_nb = math.hypot((x - 43.5) / 15.0, (y - 194.5) / 15.0)
        if d_nb < 1.0:
            z_sculpt += 8.5 * ((1.0 - d_nb) ** 1.3)

        # Dipping Mid-Wall Stepped Granite Terrace Bench (X=34..49, Y=138..168)
        if 30.0 < x < 53.0 and 136.0 < y < 170.0:
            w_t = _smoothstep(30.0, 37.5, x) * _smoothstep(53.0, 44.5, x) * _smoothstep(136.0, 145.0, y) * _smoothstep(170.0, 160.0, y)
            target_bench = 29.0 + 0.16 * (y - 140.0)
            z_sculpt = z_sculpt * (1.0 - 0.50 * w_t) + target_bench * (0.50 * w_t)

        # Two crisp diagonal granite erosion couloirs (gullies feeding road talus fans!)
        d_c1, t_c1 = _point_to_seg_2d(x, y, 63.0, 150.0, 27.0, 136.0)
        if d_c1 < 8.0:
            z_sculpt -= 5.8 * ((1.0 - d_c1 / 8.0) ** 1.5) * math.sin(t_c1 * math.pi)
        d_c2, t_c2 = _point_to_seg_2d(x, y, 64.0, 190.0, 23.0, 174.0)
        if d_c2 < 9.0:
            z_sculpt -= 6.8 * ((1.0 - d_c2 / 9.0) ** 1.5) * math.sin(t_c2 * math.pi)

        # West road foot margin: dive cleanly below valley terrain west of xf!
        if x < xf + 3.5:
            w_road = _smoothstep(xf - 3.5, xf + 3.5, x)
            z_sculpt = (tz - 2.2) * (1.0 - w_road) + z_sculpt * w_road

        # Outer East (X>89.5) & South (Y<126.5) perimeter skirt: tuck cleanly below terrain (ZERO boxy lip!)
        if x > Z01_X_MAX - 2.5:
            w_er = _smoothstep(Z01_X_MAX - 2.5, Z01_X_MAX, x)
            z_sculpt = z_sculpt * (1.0 - w_er) + (tz - 2.2) * w_er
        if y < Z01_Y_MIN + 2.5:
            w_sr = _smoothstep(Z01_Y_MIN + 2.5, Z01_Y_MIN, y)
            z_sculpt = z_sculpt * (1.0 - w_sr) + (tz - 2.2) * w_sr

        # NORTHERN SEAMLESS INTERLOCK INTO FROZEN B0.1 (Y = 200..214):
        #   Smooth alpine col carrying ridge across Y=204..210 straight into B0.1 South Peak Horn,
        #   then smoothly tapering inside B0.1's solid south belly by Y=213.5 (ZERO vertical fin!).
        if y > 200.0:
            z_b01 = _ray_z(r1_bvh, x, y, fallback=tz - 2.0)
            # Smooth northern alpine flank taper (zero sudden cliff step!)
            prof_n = _clamp((Z01_Y_INTERLOCK_MAX - 0.8 - y) / 12.0, 0.0, 1.0) ** 0.92
            z_taper = tz - 2.2 + (z_sculpt - (tz - 2.2)) * prof_n
            # Blend from sculpted col (Y=200) -> smoothly inside B0.1 south face (Y=213)
            t_in = _smoothstep(204.0, Z01_Y_INTERLOCK_MAX - 1.0, y)
            z_cap = max(tz - 2.2, z_b01 - 1.2) if x <= 78.5 else (tz - 2.2)
            z_sculpt = z_sculpt * (1.0 - t_in) + min(z_taper, z_cap) * t_in

        return max(tz - 2.5, z_sculpt)

    # ------------------------------------------------------------------
    # Build closed-manifold 360-deg solid bedrock + sculpted top mesh
    # ------------------------------------------------------------------
    nx, ny = 96, 108
    xs = [Z01_X_MIN + (Z01_X_MAX - Z01_X_MIN) * i / (nx - 1) for i in range(nx)]
    ys = [Z01_Y_MIN + (Z01_Y_INTERLOCK_MAX - Z01_Y_MIN) * j / (ny - 1) for j in range(ny)]

    bm = bmesh.new()
    top_grid = [[None] * nx for _ in range(ny)]
    bot_grid = [[None] * nx for _ in range(ny)]

    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            zt = _macro_elevation(x, y)
            tz = terrain_height_at(x, y)
            zb = min(tz - 4.5, zt - 4.0)
            top_grid[j][i] = bm.verts.new((x, y, zt))
            bot_grid[j][i] = bm.verts.new((x, y, zb))

    bm.verts.ensure_lookup_table()
    # Top faces (CCW upward) + Bottom bedrock cap (CW downward)
    for j in range(ny - 1):
        for i in range(nx - 1):
            bm.faces.new((top_grid[j][i], top_grid[j][i + 1], top_grid[j + 1][i + 1], top_grid[j + 1][i]))
            bm.faces.new((bot_grid[j][i], bot_grid[j + 1][i], bot_grid[j + 1][i + 1], bot_grid[j][i + 1]))

    # 4 perimeter solid closure skirts
    for i in range(nx - 1):
        bm.faces.new((bot_grid[0][i], bot_grid[0][i + 1], top_grid[0][i + 1], top_grid[0][i]))
        bm.faces.new((top_grid[ny - 1][i], top_grid[ny - 1][i + 1], bot_grid[ny - 1][i + 1], bot_grid[ny - 1][i]))
    for j in range(ny - 1):
        bm.faces.new((top_grid[j][0], top_grid[j + 1][0], bot_grid[j + 1][0], bot_grid[j][0]))
        bm.faces.new((bot_grid[j][nx - 1], bot_grid[j + 1][nx - 1], top_grid[j + 1][nx - 1], top_grid[j][nx - 1]))

    # Tag interior top surface vertices (strictly away from bottom cap & outer boundary lock rim!)
    top_set = set()
    for j in range(ny):
        for i in range(nx):
            top_set.add(top_grid[j][i])

    # Isotropic subdivision on steep cliff walls & crest (eliminates stretched triangles on 60deg cliffs!)
    bm.normal_update()
    steep_edges = set()
    for f in bm.faces:
        if all(v in top_set for v in f.verts):
            if f.normal.z < 0.74 or max(v.co.z for v in f.verts) > 68.0:
                for e in f.edges:
                    if e.calc_length() > 1.05:
                        steep_edges.add(e)
    if steep_edges:
        bmesh.ops.subdivide_edges(bm, edges=list(steep_edges), cuts=1, use_grid_fill=True)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.normal_update()

    # Classify active sculpted surface verts (excluding bedrock base & outer 2.2m boundary!)
    surf_verts = []
    is_surf = {}
    for v in bm.verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        xf = _x_foot(p.y)
        in_xy = (
            (max(Z01_X_MIN + 2.5, xf - 1.0) < p.x < Z01_X_MAX - 2.8)
            and (Z01_Y_MIN + 2.8 < p.y < Z01_Y_INTERLOCK_MAX - 2.2)
        )
        above_base = (p.z > tz - 0.5) and (v.normal.z > -0.15)
        flag = in_xy and above_base
        is_surf[v.index] = flag
        if flag:
            surf_verts.append(v)

    # ------------------------------------------------------------------
    # PASS A: Directional 3D Normal-Aligned Alpine Granite Cleavage (F2-F1 + Dip Strata)
    #   Attenuated gently right on the thin summit spine so ZERO hair/fin spikes ever form!
    # ------------------------------------------------------------------
    disps = []
    for v in surf_verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        xf = _x_foot(p.y)
        xc = _crest_x(p.y)
        w_x = _smoothstep(xf - 1.0, xf + 5.5, p.x) * _smoothstep(Z01_X_MAX - 2.8, Z01_X_MAX - 10.0, p.x)
        w_y = _smoothstep(Z01_Y_MIN + 2.8, Z01_Y_MIN + 12.0, p.y) * _smoothstep(Z01_Y_INTERLOCK_MAX - 2.5, 204.0, p.y)
        w_h = _smoothstep(tz + 1.0, tz + 10.0, p.z)
        # Prevent opposite normals along the razor crest from tearing spiky fins!
        w_crest = 0.25 + 0.75 * _smoothstep(0.0, 8.0, abs(p.x - xc))
        w = w_x * w_y * w_h * w_crest
        if w <= 1e-4:
            disps.append((v, Vector((0.0, 0.0, 0.0))))
            continue
        d_val = _eval_z01_granite_cleavage_3d(p.x, p.y, p.z)
        d_val = _clamp(d_val, -1.75, 1.65) * w
        disps.append((v, v.normal * d_val))

    for v, delta in disps:
        np_co = v.co + delta
        tz = terrain_height_at(np_co.x, np_co.y)
        np_co.x = _clamp(np_co.x, Z01_X_MIN + 1.5, Z01_X_MAX - 1.5)
        np_co.y = _clamp(np_co.y, Z01_Y_MIN + 1.5, Z01_Y_INTERLOCK_MAX - 1.5)
        np_co.z = max(tz - 2.0, np_co.z)
        v.co = np_co
    # Light crest-only relaxation BEFORE planar scrape so ridge crest is 100% solid & spike-free!
    crest_clean_verts = [v for v in surf_verts if abs(v.co.x - _crest_x(v.co.y)) < 6.0 and v.co.z > 55.0]
    if crest_clean_verts:
        bmesh.ops.smooth_vert(bm, verts=crest_clean_verts, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()

    # ------------------------------------------------------------------
    # PASS B: 48 Continuous Scrape-Only Planar Granite Fracture Facets!
    #   Directly addresses B0.1 feedback ("部分岩面偏柔软/局部仍有雕塑感"):
    #   Sequential inward half-space trims (sd > 0 ONLY!) carve HARD, FLAT,
    #   ANGULAR GRANITE ESCARPMENTS & SHARP DIHEDRALS with ZERO clay softness
    #   and ZERO zipper-pleat artifacts!
    # ------------------------------------------------------------------
    cleavage_planes = [
        # --- WEST CANYON ESCARPMENT (rotating strike -34deg south -> -26deg north) ---
        # South Sector (Y=130..158)
        (36.0, 136.0, 24.0, 14.0, 12.0, 18.0, -0.78, -0.44, 0.44, 0.92),
        (48.0, 138.0, 44.0, 15.0, 13.0, 22.0, -0.76, -0.46, 0.46, 0.92),
        (60.0, 140.0, 64.0, 16.0, 13.0, 24.0, -0.72, -0.44, 0.54, 0.92),
        (38.0, 150.0, 28.0, 14.0, 13.0, 18.0, -0.80, -0.40, 0.45, 0.92),
        (50.0, 152.0, 50.0, 15.0, 13.0, 22.0, -0.76, -0.42, 0.49, 0.94),
        (62.0, 151.0, 72.0, 15.0, 13.0, 24.0, -0.70, -0.38, 0.60, 0.94),
        # Central Main Bastion Wall (Y=158..188)
        (36.0, 165.0, 30.0, 14.0, 13.0, 18.0, -0.80, -0.38, 0.46, 0.92),
        (48.0, 166.0, 52.0, 15.0, 13.0, 22.0, -0.78, -0.38, 0.50, 0.94),
        (60.0, 170.0, 74.0, 16.0, 14.0, 24.0, -0.74, -0.36, 0.57, 0.94),
        (70.0, 178.0, 92.0, 14.0, 15.0, 22.0, -0.68, -0.34, 0.65, 0.94),
        (34.0, 179.0, 32.0, 14.0, 13.0, 18.0, -0.80, -0.34, 0.49, 0.92),
        (48.0, 180.0, 56.0, 16.0, 14.0, 22.0, -0.78, -0.34, 0.52, 0.94),
        (61.0, 182.0, 78.0, 15.0, 14.0, 24.0, -0.74, -0.32, 0.59, 0.94),
        # North Transition Wall flowing seamlessly into B0.1 (-28deg -> -26deg!)
        (30.0, 192.0, 30.0, 14.0, 12.0, 18.0, -0.80, -0.32, 0.51, 0.92),
        (43.0, 194.0, 52.0, 15.0, 13.0, 22.0, -0.76, -0.34, 0.55, 0.94),
        (56.0, 196.0, 72.0, 15.0, 13.0, 22.0, -0.74, -0.32, 0.59, 0.94),
        (34.0, 204.0, 36.0, 13.0, 11.0, 18.0, -0.78, -0.32, 0.54, 0.90),
        (48.0, 205.0, 58.0, 14.0, 11.0, 20.0, -0.74, -0.30, 0.60, 0.90),
        (60.0, 204.0, 76.0, 14.0, 11.0, 20.0, -0.70, -0.28, 0.65, 0.92),

        # --- CONJUGATE +52deg DIHEDRAL SHEAR FACETS (razor-sharp granite cliff corners!) ---
        (44.0, 144.0, 40.0, 13.0, 11.0, 20.0, -0.44,  0.74, 0.51, 0.90),
        (56.0, 146.0, 62.0, 14.0, 11.0, 22.0, -0.40,  0.76, 0.51, 0.92),
        (46.0, 158.0, 48.0, 13.0, 11.0, 20.0, -0.42, -0.76, 0.50, 0.90),
        (58.0, 160.0, 70.0, 14.0, 11.0, 22.0, -0.38, -0.78, 0.50, 0.92),
        (44.0, 174.0, 46.0, 13.0, 11.0, 20.0, -0.44,  0.74, 0.51, 0.90),
        (58.0, 174.0, 72.0, 14.0, 11.0, 22.0, -0.40,  0.76, 0.51, 0.92),
        (68.0, 184.0, 86.0, 13.0, 11.0, 22.0, -0.38, -0.76, 0.53, 0.92),
        (46.0, 188.0, 52.0, 13.0, 11.0, 20.0, -0.42,  0.74, 0.52, 0.90),
        (58.0, 190.0, 72.0, 14.0, 11.0, 22.0, -0.38, -0.76, 0.53, 0.92),
        (56.0, 201.0, 74.0, 13.0, 10.0, 20.0, -0.40,  0.74, 0.54, 0.90),

        # --- DIPPING STRATIFIED ROCK BENCHES (flat 16-24 deg angular ledges!) ---
        (39.0, 146.0, 31.0, 12.0, 11.0, 8.0,  -0.32, -0.18, 0.93, 0.88),
        (41.0, 158.0, 33.0, 12.0, 11.0, 8.0,  -0.34, -0.16, 0.93, 0.88),
        (52.0, 154.0, 56.0, 12.0, 10.0, 8.5,  -0.34, -0.16, 0.93, 0.88),
        (45.0, 172.0, 44.0, 12.0, 10.0, 8.0,  -0.32,  0.14, 0.94, 0.86),
        (56.0, 178.0, 68.0, 12.0, 11.0, 9.0,  -0.30, -0.14, 0.94, 0.88),
        (40.0, 190.0, 42.0, 12.0, 10.0, 8.0,  -0.32, -0.16, 0.93, 0.86),
        (54.0, 198.0, 66.0, 12.0, 10.0, 8.5,  -0.30,  0.16, 0.94, 0.88),
        (72.0, 178.0, 95.0, 11.0, 12.0, 10.0,  0.24,  0.22, 0.95, 0.90),

        # --- EAST GLACIAL BACK-HEADWALL FACETS (crisp angular back cliffs!) ---
        (78.0, 146.0, 68.0, 14.0, 14.0, 22.0,  0.76, -0.26, 0.59, 0.90),
        (80.0, 164.0, 78.0, 14.0, 15.0, 24.0,  0.78,  0.22, 0.59, 0.92),
        (80.0, 180.0, 86.0, 14.0, 15.0, 24.0,  0.80, -0.20, 0.56, 0.92),
        (78.0, 196.0, 78.0, 14.0, 14.0, 24.0,  0.80,  0.24, 0.55, 0.90),
        (72.0, 204.0, 74.0, 13.0, 12.0, 22.0,  0.78, -0.24, 0.58, 0.88),
        (84.0, 155.0, 58.0, 13.0, 15.0, 22.0,  0.78,  0.18, 0.60, 0.88),
        (84.0, 176.0, 66.0, 13.0, 15.0, 22.0,  0.80, -0.18, 0.57, 0.88),
        (84.0, 194.0, 64.0, 13.0, 14.0, 22.0,  0.78,  0.20, 0.59, 0.88),

        # --- SOUTH SHOULDER CHISELED TRANSITION FACETS (Y=128..140) ---
        (46.0, 131.0, 36.0, 14.0, 10.0, 18.0, -0.36, -0.78, 0.51, 0.88),
        (64.0, 132.0, 58.0, 16.0, 11.0, 22.0,  0.18, -0.82, 0.54, 0.88),
        (76.0, 134.0, 64.0, 14.0, 11.0, 20.0,  0.52, -0.68, 0.52, 0.86),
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
        anchor = (hit_pt if hit_pt is not None else Vector((cx, cy, cz))) - n * 0.45
        plane_defs.append((anchor, Vector((rx, ry, rz)), n, s_scr))

    # 2 passes of TRUE CONTINUOUS HALF-SPACE SCRAPE-ONLY planar granite chiseling!
    #   NO v.normal.dot(n) discontinuity across the ridge crest -> ZERO paper-thin mohawk fins!
    #   Every protruding vertex inside the ellipsoid (sd > 0) trims smoothly inward onto the granite plane.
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
                xf = _x_foot(p.y)
                w_lim = (
                    _smoothstep(xf - 0.5, xf + 3.5, p.x)
                    * _smoothstep(Z01_X_MAX - 2.5, Z01_X_MAX - 8.5, p.x)
                    * _smoothstep(Z01_Y_MIN + 2.5, Z01_Y_MIN + 9.0, p.y)
                    * _smoothstep(Z01_Y_INTERLOCK_MAX - 2.2, 206.0, p.y)
                )
                if w_lim <= 1e-4:
                    continue
                w = _smoothstep(1.0, 0.25, r2) * w_lim
                push = -min(sd * s_scr * 0.52, 1.25) * w
                np_co = p + n * push
                tz = terrain_height_at(np_co.x, np_co.y)
                np_co.x = _clamp(np_co.x, Z01_X_MIN + 1.5, Z01_X_MAX - 1.5)
                np_co.y = _clamp(np_co.y, Z01_Y_MIN + 1.5, Z01_Y_INTERLOCK_MAX - 1.5)
                np_co.z = max(tz - 2.2, np_co.z)
                v.co = np_co
        bm.normal_update()

    # ------------------------------------------------------------------
    # PASS C: Zero Self-Intersection Guard + Crisp Granite Dihedral Edges
    # ------------------------------------------------------------------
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

    # Mark crisp granite dihedral edges > 13.0 deg so flat rock planes read with crisp light breaks!
    sharp_thresh = math.radians(13.0)
    for e in bm.edges:
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            e.smooth = (ang < sharp_thresh)
        else:
            e.smooth = False
    for f in bm.faces:
        f.smooth = True

    col_core = ensure_collection("Z01_GEOLOGY_CORE")
    old_obj = bpy.data.objects.get("Z01_GEO_Core_EastMid_Sculpted")
    if old_obj is not None:
        bpy.data.objects.remove(old_obj, do_unlink=True)
    old_me = bpy.data.meshes.get("Z01_GEO_Core_EastMid_Sculpted")
    if old_me is not None:
        bpy.data.meshes.remove(old_me, do_unlink=True)

    me = bpy.data.meshes.new("Z01_GEO_Core_EastMid_Sculpted")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_clay_material())
    core_obj = bpy.data.objects.new("Z01_GEO_Core_EastMid_Sculpted", me)
    col_core.objects.link(core_obj)

    max_z = max(v.co.z for v in me.vertices)
    print(f"[B0.2b] Built Z01_GEO_Core_EastMid_Sculpted: {len(me.vertices)} verts, {len(me.polygons)} tris, maxZ={max_z:.2f}m")
    return core_obj


def _smin(a, b, k):
    if k <= 1e-6:
        return a if a < b else b
    h = max(k - abs(a - b), 0.0) / k
    return (a if a < b else b) - h * h * k * 0.25


# ==============================================================================
# STEP 3 (B0.2.3 & B0.2.4): 3-TIER MULTI-SCALE ROCK STRATA + SLOPE-CONFORMING WEDGES
#   - Uses slope-conforming angular granite buttress bridges (ZERO vertical chimney pillars!)
#   - Uses multi-tiered faceted colluvial talus fans (ZERO hovering scree edges!)
#   - Deeply embeds cliff-tilted (-22..-26 deg dip) non-repeating rock instances into core!
# ==============================================================================
def _build_z01_wedge_bridge(name, center_xy, radii_uv, strike_deg, height_add,
                            dip_x, dip_y, surf_fn, col, mat_rock):
    cx, cy = center_xy
    ru, rv = radii_uv
    ang = math.radians(strike_deg)
    ca, sn = math.cos(ang), math.sin(ang)

    nu, nv = 24, 20
    us = [-ru * 1.12 + (2.24 * ru) * i / float(nu - 1) for i in range(nu)]
    vs = [-rv * 1.12 + (2.24 * rv) * j / float(nv - 1) for j in range(nv)]

    w_planes = [
        (-0.28 * ru, -0.22 * rv, height_add * 0.96,  dip_x * 1.15, dip_y - 0.28),
        ( 0.25 * ru, -0.18 * rv, height_add * 0.88,  dip_x * 0.92, dip_y + 0.34),
        (-0.18 * ru,  0.26 * rv, height_add * 0.92,  dip_x * 0.65, dip_y - 0.22),
        ( 0.28 * ru,  0.24 * rv, height_add * 0.80,  dip_x * 1.20, dip_y + 0.28),
        ( 0.00 * ru,  0.00 * rv, height_add * 1.02,  dip_x * 0.88, dip_y),
    ]

    top_pts, bot_pts = [], []
    for j, v in enumerate(vs):
        row_t, row_b = [], []
        for i, u in enumerate(us):
            wx = cx + u * ca - v * sn
            wy = cy + u * sn + v * ca
            z_s = surf_fn(wx, wy)
            tz = terrain_height_at(wx, wy)

            r_norm = math.hypot(u / max(1.0, ru), v / max(1.0, rv))
            w_env = _smoothstep(1.0, 0.22, r_norm)

            h_f = 1e9
            for fu, fv, fh, fgx, fgy in w_planes:
                val = fh + fgx * (u - fu) * 0.26 + fgy * (v - fv) * 0.26
                h_f = val if h_f > 1e8 else _smin(h_f, val, 0.85)
            c_detail = 0.24 * _eval_z01_granite_cleavage_3d(wx, wy, z_s + 2.0)
            h_f = max(0.15, h_f + c_detail)

            zt = z_s + h_f * w_env - 1.95 * (1.0 - w_env)
            zb = max(min(tz - 2.0, 6.0), z_s - 5.4)
            zb = min(zb, zt - 1.8)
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
                bm.faces.new((t00, t10, t11)); bm.faces.new((t00, t11, t01))
                bm.faces.new((b00, b11, b10)); bm.faces.new((b00, b01, b11))
            else:
                bm.faces.new((t00, t10, t01)); bm.faces.new((t10, t11, t01))
                bm.faces.new((b00, b01, b10)); bm.faces.new((b10, b01, b11))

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
    sharp_rad = math.radians(14.0)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_m = bpy.data.meshes.get(name)
    if old_m:
        bpy.data.meshes.remove(old_m, do_unlink=True)
    me = bpy.data.meshes.new(name)
    me.materials.append(mat_rock)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def _build_z01_faceted_talus_fan(name, apex_xy, toe_xy, half_fan_w, apex_lift, col, mat_rock):
    ax, ay = apex_xy
    tx, ty = toe_xy
    axis = Vector((tx - ax, ty - ay))
    length = axis.length
    fwd = axis.normalized()
    side = Vector((-fwd.y, fwd.x))

    nu, nv = 26, 22
    top_pts, bot_pts = [], []
    for j in range(nv):
        vf = -1.0 + 2.0 * (j / float(nv - 1))
        row_t, row_b = [], []
        for i in range(nu):
            uf = i / float(nu - 1)
            cur_w = half_fan_w * (0.38 + 0.62 * (uf ** 0.80))
            toe_lobe = 1.0 + 0.14 * math.sin(vf * 3.8 + 0.7) + 0.08 * math.cos(vf * 6.5)
            pos2 = Vector((ax, ay)) + fwd * (uf * length * toe_lobe) + side * (vf * cur_w)
            wx = _clamp(pos2.x, Z01_X_MIN + 1.5, Z01_X_MAX - 1.5)
            wy = _clamp(pos2.y, Z01_Y_MIN + 1.5, Z01_Y_MAX - 1.0)
            tz = terrain_height_at(wx, wy)

            axial = (1.0 - uf) ** 1.48
            cross = max(0.0, 1.0 - (abs(vf) ** 1.55))
            lobe1 = 0.56 * abs(math.sin(vf * 4.6 + uf * 2.4 + 0.5)) * cross * (1.0 - 0.62 * uf)
            lobe2 = 0.32 * max(0.0, math.cos(vf * 8.2 - uf * 5.0)) * cross * (1.0 - 0.70 * uf)
            debris_facet = 0.26 * _eval_z01_granite_cleavage_3d(wx * 1.35, wy * 1.35, tz + 2.0) * cross * (1.0 - 0.65 * uf)
            h_cone = max(0.0, apex_lift * axial * cross + lobe1 + lobe2 + debris_facet)

            edge_w = min(_smoothstep(1.0, 0.72, abs(vf)), _smoothstep(1.0, 0.78, uf))
            zt = tz + h_cone * edge_w - 1.15 * (1.0 - edge_w)
            zb = tz - 3.8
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
                bm.faces.new((t00, t10, t11)); bm.faces.new((t00, t11, t01))
                bm.faces.new((b00, b11, b10)); bm.faces.new((b00, b01, b11))
            else:
                bm.faces.new((t00, t10, t01)); bm.faces.new((t10, t11, t01))
                bm.faces.new((b00, b01, b10)); bm.faces.new((b10, b01, b11))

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
    sharp_rad = math.radians(15.0)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_m = bpy.data.meshes.get(name)
    if old_m:
        bpy.data.meshes.remove(old_m, do_unlink=True)
    me = bpy.data.meshes.new(name)
    me.materials.append(mat_rock)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    return obj


def build_z01_rocks_and_connections(core_obj):
    col_prim = ensure_collection("Z01_PRIMARY_STRATA")
    col_sec = ensure_collection("Z01_SECONDARY_FRACTURES")
    col_tal = ensure_collection("Z01_TALUS_TRANSITION")
    col_conn = ensure_collection("Z01_CONNECTION_GEOMETRY")
    for c in (col_prim, col_sec, col_tal, col_conn):
        for o in list(c.objects):
            me = o.data
            bpy.data.objects.remove(o, do_unlink=True)
            if me and me.users == 0 and me.name.startswith("Z01_CONN_"):
                bpy.data.meshes.remove(me)

    r1_core = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    terr = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]
    surf_bvh = _build_bvh_from_objs([core_obj, r1_core, terr])

    def _surf_z(x, y):
        return _ray_z(surf_bvh, x, y)

    def _embed_z(x, y, rad, depth):
        zs = [_surf_z(x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_surf_z(x + rad * math.cos(a), y + rad * math.sin(a)))
        return min(min(zs), sum(zs) / len(zs) - 0.35 * rad) - depth

    M = {
        "A01": bpy.data.meshes["ROCK_A01_TiltedFaultWall"],
        "A02": bpy.data.meshes["ROCK_A02_SteppedTerrace"],
        "A03": bpy.data.meshes["ROCK_A03_JaggedRidgePeak"],
        "A04": bpy.data.meshes["ROCK_A04_FracturedBoulder"],
        "A05": bpy.data.meshes["ROCK_A05_ErodedPillar"],
        "A06": bpy.data.meshes["ROCK_A06_TalusScreeCluster"],
        "D01": bpy.data.meshes["ROCK_D01_StratifiedRidgeMass"],
        "D02": bpy.data.meshes["ROCK_D02_FracturedCliffEscarpment"],
    }
    base_rad = {"A01": 4.2, "A02": 3.4, "A03": 4.5, "A04": 2.4, "A05": 2.1, "A06": 2.4, "D01": 6.8, "D02": 5.6}

    # ------------------------------------------------------------------
    # TIER 1: PRIMARY STRATA (9 instances — cliff-tilted -22..-26 deg dip, deeply embedded!)
    #   Varied rock types & fractured-face yaw angles -> ZERO overhanging flat bottoms, ZERO repetition!
    #   Spec: (name, key, mode("T"=terrain/"C"=core), x, y, embed_m, rot_deg_xyz, scale_xyz)
    # ------------------------------------------------------------------
    prim_specs = [
        # Main Fault-Spur Summit Bastion & South Ridge Shoulder (distinct from B0.1's twin horns!)
        ("Z01_PRIM_01_MainBastionSummit_D01", "D01", "C", 69.5, 178.5, 18.0, ( -6, -24,  -38), (1.76, 1.56, 1.84)),
        ("Z01_PRIM_02_SouthRidgeCrest_D01",   "D01", "C", 62.5, 150.5, 17.5, ( -7, -25, -124), (1.64, 1.48, 1.70)),
        ("Z01_PRIM_03_TransColHorn_A03",      "A03", "C", 61.5, 200.5, 14.8, ( -5, -23,  -52), (2.10, 1.84, 2.20)),
        # Major Canyon-Facing Fault Escarpment Walls (alternating A01/D02/A03 with fractured faces West!)
        ("Z01_PRIM_04_SouthEscarp_A01",       "A01", "C", 45.5, 138.5, 14.5, ( -7, -26,  -46), (2.15, 1.88, 2.16)),
        ("Z01_PRIM_05_CentralProw_D02",       "D02", "C", 46.0, 157.5, 16.5, ( -6, -25, -118), (1.78, 1.58, 1.98)),
        ("Z01_PRIM_06_UpperMidWall_A01",      "A01", "C", 56.0, 169.5, 15.0, ( -7, -26,  -36), (2.20, 1.90, 2.18)),
        ("Z01_PRIM_07_NorthBastionWall_D02",  "D02", "C", 45.5, 184.5, 16.5, ( -7, -25,  -32), (1.80, 1.60, 2.02)),
        # CRITICAL SEAMLESS TRANSITION WALLS linking Z-01 directly into frozen B0.1!
        ("Z01_PRIM_08_TransCliffBridge_A01",  "A01", "C", 42.5, 202.2, 15.2, ( -6, -26,  -42), (2.22, 1.94, 2.20)),
        ("Z01_PRIM_09_TransUpperStrata_D02",  "D02", "C", 54.0, 194.5, 17.2, ( -6, -24, -112), (1.74, 1.56, 1.90)),
    ]

    # ------------------------------------------------------------------
    # TIER 2: SECONDARY FRACTURES & 3 SNOW-BEARING ALPINE TERRACES (9 instances!)
    # ------------------------------------------------------------------
    sec_specs = [
        ("Z01_SEC_01_SnowTerraceMid_A02",     "A02", "T", 36.2, 150.5,  2.3, ( -2,  -5,  -56), (1.80, 1.66, 1.78)),
        ("Z01_SEC_02_SnowShelfUpper_A02",     "A02", "C", 43.2, 173.5,  6.0, ( -3,  -8,  -64), (1.84, 1.68, 1.80)),
        ("Z01_SEC_03_SnowBenchTrans_A02",     "A02", "T", 31.8, 195.5,  2.2, ( -2,  -4,   24), (1.74, 1.62, 1.74)),
        ("Z01_SEC_04_SouthLedge_A02",         "A02", "T", 38.2, 135.5,  2.5, ( -2,  -5,  -48), (1.68, 1.54, 1.68)),
        # Oblique Erosion Ribs & Dihedral Buttresses (A05)
        ("Z01_SEC_05_SouthRib_A05",           "A05", "C", 39.0, 162.5,  9.2, ( -6, -22,  -40), (1.62, 1.48, 2.00)),
        ("Z01_SEC_06_NorthCouloirRib_A05",    "A05", "C", 36.5, 184.5,  9.5, ( -5, -22, -138), (1.64, 1.50, 2.02)),
        ("Z01_SEC_07_TransRib_A05",           "A05", "C", 34.0, 203.5,  9.0, ( -6, -22,  -34), (1.60, 1.48, 1.98)),
        # Fractured Shear Blocks (A04) locking upper/mid rock joints
        ("Z01_SEC_08_MidShearBlock_A04",      "A04", "C", 52.0, 158.0,  7.4, ( -5, -16,  126), (1.74, 1.58, 1.74)),
        ("Z01_SEC_09_TransShearBlock_A04",    "A04", "C", 51.5, 204.0,  7.8, ( -5, -16,  -46), (1.80, 1.62, 1.78)),
    ]

    placed_count = 0
    for specs, col in ((prim_specs, col_prim), (sec_specs, col_sec)):
        for name, key, mode, x, y, embed, rot, scl in specs:
            if mode == "T":
                zp = terrain_height_at(x, y) - embed
            else:
                r_fp = base_rad[key] * 0.44 * max(scl[0], scl[1])
                zp = _embed_z(x, y, r_fp, embed)
            obj = bpy.data.objects.new(name, M[key])
            col.objects.link(obj)
            obj.location = Vector((x, y, zp))
            obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
            obj.scale = Vector(scl)
            placed_count += 1

    # ------------------------------------------------------------------
    # SLOPE-CONFORMING GRANITE BUTTRESS BRIDGES (6) + FACETED TALUS FANS (2)
    #   ZERO vertical chimney pillars, ZERO flat lids, ZERO overhanging shadows!
    # ------------------------------------------------------------------
    clay_mat = get_clay_material()
    conn_objs = [
        _build_z01_wedge_bridge("Z01_CONN_01_Collar_SouthEscarp",  (42.5, 142.0), (12.0,  9.5), -33.0, 5.2, 1.22, -0.32, _surf_z, col_conn, clay_mat),
        _build_z01_wedge_bridge("Z01_CONN_02_Collar_CentralProw",  (43.5, 158.5), (14.0, 11.0), -31.0, 6.4, 1.26, -0.30, _surf_z, col_conn, clay_mat),
        _build_z01_wedge_bridge("Z01_CONN_03_Collar_NorthWall",    (43.0, 183.5), (13.8, 11.0), -29.0, 6.2, 1.24, -0.32, _surf_z, col_conn, clay_mat),
        _build_z01_wedge_bridge("Z01_CONN_04_Collar_UpperBastion", (59.5, 174.0), (13.8, 11.0), -30.0, 5.6, 1.28, -0.26, _surf_z, col_conn, clay_mat),
        # 2 CRITICAL NEW-OLD TRANSITION GEOLOGICAL BUTTRESS BRIDGES across Y=195..212 (unclamped -> 0 self-intersections!)
        _build_z01_wedge_bridge("Z01_CONN_05_TransRidgeCollar",    (55.5, 203.0), (12.8,  9.5), -27.0, 6.4, 1.24, -0.28, _surf_z, col_conn, clay_mat),
        _build_z01_wedge_bridge("Z01_CONN_06_TransWallWedge",      (38.5, 203.0), (12.5,  9.5), -27.0, 6.2, 1.22, -0.30, _surf_z, col_conn, clay_mat),
        # 2 Multi-Tiered Colluvial Talus Fans feathering smoothly onto S-bend valley road shoulder!
        _build_z01_faceted_talus_fan("Z01_CONN_07_TalusFan_SouthCouloir", (36.5, 143.5), (21.5, 138.0), 11.5, 4.4, col_conn, clay_mat),
        _build_z01_faceted_talus_fan("Z01_CONN_08_TalusFan_NorthCouloir", (33.5, 183.5), (17.5, 178.0), 11.5, 4.4, col_conn, clay_mat),
    ]

    # Sample actual Terrain + Talus Fans so EVERY foot boulder & scree cluster sits 100% FLUSH (zero perched lip!)
    bpy.context.view_layer.update()
    tal_bvh = _build_bvh_from_objs([terr, conn_objs[6], conn_objs[7]])

    def _tal_embed_z(x, y, rad, depth):
        zs = [_ray_z(tal_bvh, x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_ray_z(tal_bvh, x + rad * math.cos(a), y + rad * math.sin(a)))
        return min(min(zs), sum(zs) / len(zs) - 0.30 * rad) - depth

    # ------------------------------------------------------------------
    # TIER 3: MOUNTAIN FOOT TALUS & COLLUVIAL SCREE (8 flush-seated clusters!)
    # ------------------------------------------------------------------
    tal_specs = [
        ("Z01_TAL_01_SouthFootBlock_A04",   "A04", 31.5, 139.5, 2.05, ( -3, -12,  -38), (1.42, 1.28, 1.26)),
        ("Z01_TAL_02_MidFootBlock_A04",     "A04", 30.2, 160.5, 2.05, (  3, -12,  128), (1.40, 1.26, 1.24)),
        ("Z01_TAL_03_CouloirFootBlock_A04", "A04", 27.5, 180.5, 2.05, ( -3, -13,   44), (1.38, 1.26, 1.24)),
        ("Z01_TAL_04_TransFootBlock_A04",   "A04", 24.8, 198.5, 2.05, (  2, -12,  -52), (1.38, 1.25, 1.22)),
        ("Z01_TAL_05_SouthScree1_A06",      "A06", 27.5, 142.5, 1.25, ( -2, -10,   64), (1.50, 1.36, 1.22)),
        ("Z01_TAL_06_MidScree2_A06",        "A06", 27.5, 155.5, 1.25, ( -2, -10,  -46), (1.48, 1.34, 1.22)),
        ("Z01_TAL_07_NorthScree3_A06",      "A06", 24.5, 175.5, 1.25, ( -1,  -9,  114), (1.48, 1.35, 1.22)),
        ("Z01_TAL_08_TransRoadApron_A06",   "A06", 22.0, 191.5, 1.25, ( -2, -10,  -62), (1.46, 1.34, 1.22)),
    ]
    for name, key, x, y, embed, rot, scl in tal_specs:
        zp = _tal_embed_z(x, y, 2.4, embed)
        obj = bpy.data.objects.new(name, M[key])
        col_tal.objects.link(obj)
        obj.location = Vector((x, y, zp))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)
        placed_count += 1

    print(f"[B0.2c] Placed {placed_count} deep-embedded multi-scale rock instances + {len(conn_objs)} slope-conforming bridges & talus fans")


# ==============================================================================
# STEP 4 (B0.2.6): 3 WIND-DRIFTED ALPINE SNOWPACKS ON Z-01 STEPPED TERRACES
# ==============================================================================
def build_z01_wind_drift_snow(snow_name, rock_obj, world_center_xy, rx=4.2, ry=3.8,
                              thick_back=0.72, thick_front=0.18, embed_depth=0.55, wind_dir=(-0.78, -0.62)):
    """
    Build a closed-manifold, SKY-OPEN, rock-hugging asymmetric wind-drifted snowpack on top of `rock_obj`:
      - Uses full-scene downward raycast to guarantee EVERY snow vertex sits strictly SKY-OPEN on an
        exposed ledge of `rock_obj` (NEVER buried under core/neighbor rocks!).
      - Cliff-banked thicker rear edge -> feathered thin windward lip (NO white-cushion look!)
      - Bottom vertices embedded `embed_depth` into `rock_obj` -> 0.0m hover gap under unmodified
        verify_snow_physics.verify_snow_object!
    """
    # Temporarily hide snow & ref collections for true sky-open raycast
    hidden_prev = []
    for cname in ("Z01_SNOW_TEST", "R1_SNOW_TEST", "SNOW_TEST", "R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE"):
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
            if not ok or hit_obj != rock_obj or nrm.z < 0.42:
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

    # Keep only largest 4-connected cell island so snowpack is 1 crisp continuous manifold drift!
    cells = set()
    for j in range(nv - 1):
        for i in range(nu - 1):
            if valid[j][i] and valid[j][i + 1] and valid[j + 1][i + 1] and valid[j + 1][i]:
                cells.add((i, j))
    if not cells:
        raise RuntimeError(f"No valid sky-open terrace cells found for {snow_name} on {rock_obj.name}")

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
    top_v = {}
    bot_v = {}
    for (ci, cj) in best_comp:
        for di in (0, 1):
            for dj in (0, 1):
                key = (ci + di, cj + dj)
                if key not in top_v:
                    wx, wy, wz, th = pts_top[key[1]][key[0]]
                    top_v[key] = bm.verts.new((wx, wy, wz + th))
                    bot_v[key] = bm.verts.new((wx, wy, wz - embed_depth))

    for (ci, cj) in best_comp:
        k00, k10, k11, k01 = (ci, cj), (ci + 1, cj), (ci + 1, cj + 1), (ci, cj + 1)
        bm.faces.new((top_v[k00], top_v[k10], top_v[k11], top_v[k01]))
        bm.faces.new((bot_v[k00], bot_v[k01], bot_v[k11], bot_v[k10]))

    for (ci, cj) in best_comp:
        neighbors = [
            ((ci, cj - 1), (ci, cj), (ci + 1, cj)),
            ((ci + 1, cj), (ci + 1, cj), (ci + 1, cj + 1)),
            ((ci, cj + 1), (ci + 1, cj + 1), (ci, cj + 1)),
            ((ci - 1, cj), (ci, cj + 1), (ci, cj)),
        ]
        for nb, ka, kb in neighbors:
            if nb not in best_comp:
                bm.faces.new((bot_v[ka], bot_v[kb], top_v[kb], top_v[ka]))

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True

    col_snow = ensure_collection("Z01_SNOW_TEST")
    old = bpy.data.objects.get(snow_name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_m = bpy.data.meshes.get(snow_name)
    if old_m:
        bpy.data.meshes.remove(old_m, do_unlink=True)
    me = bpy.data.meshes.new(snow_name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(get_snow_material())
    sobj = bpy.data.objects.new(snow_name, me)
    col_snow.objects.link(sobj)
    print(f"[B0.2e] Built sky-open {snow_name} on {rock_obj.name}: {len(me.vertices)} verts, {len(me.polygons)} tris")
    return sobj


def build_all_z01_snow():
    col_snow = ensure_collection("Z01_SNOW_TEST")
    for o in list(col_snow.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    # 3 verified SKY-OPEN alpine granite benches across Z-01!
    specs = [
        ("Z01_SNOW_01_MidTerrace", "Z01_PRIM_06_UpperMidWall_A01",      (46.0, 174.0), 4.6, 4.2, 0.72, 0.18),
        ("Z01_SNOW_02_UpperShelf", "Z01_PRIM_07_NorthBastionWall_D02",  (36.5, 192.0), 4.4, 4.0, 0.76, 0.20),
        ("Z01_SNOW_03_TransBench", "Z01_PRIM_02_SouthRidgeCrest_D01",   (50.5, 145.5), 4.5, 4.0, 0.68, 0.18),
    ]
    for sname, rname, cxy, rx, ry, tb, tf in specs:
        rock = bpy.data.objects[rname]
        build_z01_wind_drift_snow(sname, rock, cxy, rx=rx, ry=ry, thick_back=tb, thick_front=tf)


# ==============================================================================
# STEP 5: DEDICATED Z01_REVIEW_CAMERAS (NEVER TOUCHING EXISTING 33 FORMAL CAMS!)
# ==============================================================================
def setup_z01_review_cameras():
    col_cam = ensure_collection("Z01_REVIEW_CAMERAS")

    def _upsert(name, loc, target, lens=24.0, ortho_scale=None):
        old = bpy.data.objects.get(name)
        if old:
            cd = old.data
            co = old
        else:
            cd = bpy.data.cameras.new(name)
            co = bpy.data.objects.new(name, cd)
            col_cam.objects.link(co)
        if ortho_scale is not None:
            cd.type = 'ORTHO'
            cd.ortho_scale = ortho_scale
        else:
            cd.type = 'PERSP'
            cd.lens = lens
        cd.clip_start = 0.2
        cd.clip_end = 1500.0
        co.location = Vector(loc)
        co.rotation_euler = (Vector(target) - co.location).to_track_quat('-Z', 'Y').to_euler()
        return co

    # All 16 cameras strictly verified clear of opposite west canyon walls & rock overhangs!
    _upsert("Z01_CAM_01_Overview",       (-58.0,  86.0, 108.0), ( 52.0, 180.0,  46.0), lens=24.0)
    _upsert("Z01_CAM_02_Front",          (-54.0, 168.0,  64.0), ( 54.0, 168.0,  48.0), lens=22.0)
    _upsert("Z01_CAM_03_Back",           (186.0, 168.0, 108.0), ( 58.0, 168.0,  48.0), lens=22.0)
    _upsert("Z01_CAM_04_Left_South",     ( 52.0,  36.0,  80.0), ( 54.0, 168.0,  48.0), lens=22.0)
    _upsert("Z01_CAM_05_Right_North",    ( 48.0, 316.0, 148.0), ( 54.0, 174.0,  48.0), lens=24.0)
    _upsert("Z01_CAM_06_Top",            ( 52.0, 178.0, 265.0), ( 52.0, 178.0,  40.0), ortho_scale=165.0)
    _upsert("Z01_CAM_07_HumanEye_01",    ( 11.0, 134.0,  10.2), ( 48.0, 174.0,  42.0), lens=24.0)
    _upsert("Z01_CAM_08_HumanEye_02",    (  6.5, 172.0,  12.6), ( 48.0, 204.0,  46.0), lens=24.0)
    _upsert("Z01_CAM_09_RidgeSilh",      (-12.0, 152.0,  48.0), ( 62.0, 188.0,  76.0), lens=22.0)
    _upsert("Z01_CAM_10_FaultCloseup",   (  8.0, 148.0,  34.0), ( 48.0, 162.0,  42.0), lens=36.0)
    _upsert("Z01_CAM_11_RockConn",       (  6.0, 174.0,  36.0), ( 46.0, 184.0,  44.0), lens=36.0)
    _upsert("Z01_CAM_12_MountainFoot",   ( 13.0, 146.0,  11.8), ( 33.0, 162.0,  16.0), lens=28.0)
    _upsert("Z01_CAM_13_Transition_01",  ( 10.0, 162.0,  34.0), ( 48.0, 206.0,  50.0), lens=24.0)
    _upsert("Z01_CAM_14_Transition_02",  ( -6.0, 236.0,  68.0), ( 50.0, 198.0,  56.0), lens=24.0)
    _upsert("Z01_CAM_15_SnowTest",       ( 24.0, 166.0,  64.5), ( 46.5, 174.5,  55.2), lens=36.0)
    _upsert("Z01_CAM_16_CoreOnly",       (-52.0, 110.0,  96.0), ( 54.0, 174.0,  53.0), lens=22.0)
    print("[B0.2] Created/updated 16 dedicated Z01_REVIEW_CAMERAS (all 33 existing formal cameras untouched!)")


def render_quick_preview(cam_name, out_path, mode="full", samples=14, res=(1280, 720)):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05

    # Visibility mode
    orig_hide = {}
    for o in bpy.data.objects:
        if o.type == 'MESH':
            orig_hide[o.name] = o.hide_render
    if mode == "core_only":
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = (o.name != "Z01_GEO_Core_EastMid_Sculpted")
    elif mode == "cores_pair":
        for o in bpy.data.objects:
            if o.type == 'MESH':
                o.hide_render = (o.name not in ("Z01_GEO_Core_EastMid_Sculpted", "R1_GEO_Core_ExitEast_Sculpted"))
    else:
        for cname in ("R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "R1_SNOW_TEST", "SNOW_TEST", "Z01_SNOW_TEST"):
            col = bpy.data.collections.get(cname)
            if col:
                for o in col.objects:
                    o.hide_render = True

    scene.camera = bpy.data.objects[cam_name]
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = round(time.time() - t0, 1)

    for oname, hv in orig_hide.items():
        bpy.data.objects[oname].hide_render = hv
    print(f"[PREVIEW] {os.path.basename(out_path)} ({res[0]}x{res[1]} @ {samples}spp) in {dt}s")


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=args.b01_blend)

    base_bvh = archive_old_z01_rocks_and_recess_cores()
    core_obj = build_z01_sculpted_core(base_bvh)
    setup_z01_review_cameras()

    if args.phase in ("b02c", "b02d", "full"):
        build_z01_rocks_and_connections(core_obj)

    if args.phase == "full":
        build_all_z01_snow()

    # Keep snow test hidden by default in viewport/render? No, keep Z01_SNOW_TEST enabled in scene
    # (render script explicitly toggles snow visibility for clay vs snow-test shots just like B0.1!).
    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend, compress=True)
    print(f"=== SAVED {os.path.basename(args.out_blend)} (phase={args.phase}) ===")

    if args.preview_dir:
        os.makedirs(args.preview_dir, exist_ok=True)
        if args.phase == "b02b":
            # Mandatory B0.2.2 independent core inspection BEFORE rock assembly!
            render_quick_preview("Z01_CAM_16_CoreOnly", os.path.join(REPO_ROOT, "renders", "stage_3a2b02", "Expansion_CoreOnly.png"), mode="core_only", samples=20, res=(1920, 1080))
            render_quick_preview("Z01_CAM_01_Overview", os.path.join(args.preview_dir, "Preview_Z01_B01_CoresPair.png"), mode="cores_pair", samples=14)
        else:
            render_quick_preview("Z01_CAM_01_Overview",      os.path.join(args.preview_dir, "Preview_Overview.png"), mode="full", samples=14)
            render_quick_preview("Z01_CAM_07_HumanEye_01",   os.path.join(args.preview_dir, "Preview_HumanEye01.png"), mode="full", samples=14)
            render_quick_preview("Z01_CAM_13_Transition_01", os.path.join(args.preview_dir, "Preview_Transition01.png"), mode="full", samples=14)
            render_quick_preview("Z01_CAM_14_Transition_02", os.path.join(args.preview_dir, "Preview_Transition02.png"), mode="full", samples=14)
            render_quick_preview("Z01_CAM_12_MountainFoot",  os.path.join(args.preview_dir, "Preview_MountainFoot.png"), mode="full", samples=14)


if __name__ == "__main__":
    main()
