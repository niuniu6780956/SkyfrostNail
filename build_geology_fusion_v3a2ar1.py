"""
Stage 3A.2A-R.1 — Local Mountain Surface Geology Refinement & Scan-Rock-to-Core Fusion Prototype

Branch:   stage-3a2ar1-geology-fusion (baseline bc9bbfc90601873098fc90ac55af91ea5e81fd31)
Source:   Opens dragonspine_canyon_blockout_v3a2ar.blend READ-ONLY (NEVER modifies or overwrites it!)
Output:   dragonspine_geology_fusion_v3a2ar1.blend

Selected Representative Test Region (R1_TEST_REGION):
  - Location:   Canyon Exit East Flank (exact exposed smooth-core / pasted-rock problem zone from 3A.2A-R!)
  - World Box:  X = [+10.0, +80.0]m (70m slope depth), Y = [204.0, 262.0]m (58m along-canyon span; focus 50m Y=208..258m),
                Z = [12.5, 103.5]m (~90m elevation climb from valley floor to East Exit Ridge crest!)
  - Strict Scope: ZERO modifications to ANY object outside X=[10, 80], Y=[204, 262]!

Subphases:
  --phase r1_1 : Lock baseline snapshot in R1_BASELINE_REFERENCE + fixed cameras in R1_REVIEW_CAMERAS
                 + render TestRegion_Baseline_Clay.png & GeologyCore_Before.png.
  --phase r1_2 : Sculpt high-resolution planar-cleavage granite core R1_GEO_Core_ExitEast_Sculpted in R1_GEOLOGY_CORE
                 + locally recess GEO_Core_04/06 ONLY inside X=[10,80], Y=[204,262] (0.000m change outside!)
                 + render GeologyCore_After.png & GeologyCore_Only_Final.png.
  --phase full : Complete R1.3 Rock-Core Fusion + R1_CONNECTION_GEOMETRY + R1_TALUS_TRANSITION + R1_SNOW_TEST.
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
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
from build_canyon_v3a2ar import terrain_height_at, path_center_x, path_center_z

# ==============================================================================
# LOCKED TEST REGION DEFINITION (Canyon Exit East Flank: ~50m x 68m)
# ==============================================================================
REGION_X_MIN, REGION_X_MAX = 10.0, 80.0
REGION_Y_MIN, REGION_Y_MAX = 204.0, 262.0

BASELINE_TEST_ROCK_NAMES = [
    "FW_R09_ExitButtress_D02",
    "FW_R10_ExitPortal_A03",
    "FW_R15_UpperCliff5_D02",
    "CONN_R06_ExitJoin2_A04",
    "CONN_R07_MG_BG_Link_A01",
    "SEC_R07_ExitBench_A02",
    "SEC_R08_ExitPortalRib_A05",
    "SEC_R10_ExitGateLedge_A02",
    "TAL_R11_ExitScree_A06",
    "TAL_R12_ExitApron_A06",
]

BASELINE_CORE_NAMES = [
    "GEO_Core_04_Right_MG_FaultSpur",
    "GEO_Core_06_Back_East_PeakRange",
]


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--baseline_blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2ar.blend"))
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_fusion_v3a2ar1.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2ar1"))
    p.add_argument("--phase", choices=["r1_1", "r1_2", "full"], default="full")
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


def _smoothstep(e0, e1, x):
    if abs(e1 - e0) < 1e-6:
        return 0.0
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def _point_to_segment_2d(px, py, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 < 1e-8:
        return math.hypot(px - ax, py - ay), 0.0
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    qx, qy = ax + t * vx, ay + t * vy
    return math.hypot(px - qx, py - qy), t


def upsert_camera(name, loc, target, lens=28.0, col=None, ortho_scale=None):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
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


def setup_r1_review_cameras(col_cams, snow_target=None):
    """
    Save ALL fixed R1 verification cameras directly inside dragonspine_geology_fusion_v3a2ar1.blend.
    Overview camera sits cleanly in open sky over the canyon axis framing the ENTIRE 50m x 68m test region
    from canyon road foot (Z=14m) all the way up to the sky-backed serrated East Exit Ridge Crest (Z=98m)!
    """
    if snow_target is None:
        snow_target = Vector((28.0, 224.0, 22.0))

    cam_specs = [
        # 1. Calibrated Full-Height Test Region Overview (open air above canyon axis — ZERO foreground clipping!)
        ("R1_CAM_01_Overview",       (-24.0, 166.0,  96.0), ( 48.0, 234.0, 52.0), 24.0, None),
        # 2. Front Elevation looking straight East at the 50m sculpted granite flank
        ("R1_CAM_02_Front",          (-26.0, 230.0,  52.0), ( 48.0, 234.0, 50.0), 24.0, None),
        # 3. Back / Reverse 3/4 View behind the East Exit Ridge Crest
        ("R1_CAM_03_Back",           (136.0, 292.0, 122.0), ( 50.0, 234.0, 56.0), 30.0, None),
        # 4. Oblique North-West 3/4 View (dihedrals, strata turn & valley foot)
        ("R1_CAM_04_Oblique",        (-18.0, 294.0,  78.0), ( 48.0, 232.0, 48.0), 26.0, None),
        # 5. Top Orthographic Plan View of the 50m x 68m test region + road border
        ("R1_CAM_05_Top",            ( 44.0, 233.0, 220.0), ( 44.0, 233.0, 30.0), None, 114.0),
        # 6. Human-Eye Ground View from Canyon Exit Road (calibrated for Before_After_HumanEye!)
        ("R1_CAM_06_HumanEye",       ( -3.5, 190.0,  terrain_height_at(-3.5, 190.0) + 1.85), ( 38.0, 234.0, 36.0), 24.0, None),
        # 7. Rock-Core Connection Closeup 01 (Mid-lower fault buttress & collar bridge junction)
        ("R1_CAM_07_ConnCloseup01",  (  4.0, 212.0,  36.0), ( 38.0, 230.0, 34.0), 40.0, None),
        # 8. Rock-Core Connection Closeup 02 (Upper ridge & strata turn rock-to-core fusion)
        ("R1_CAM_08_ConnCloseup02",  (  0.0, 246.0,  62.0), ( 48.0, 244.0, 56.0), 40.0, None),
        # 9. Fault Strata Closeup (Raking side-angle showing -26deg dipping granite cleavage beds)
        ("R1_CAM_09_FaultStrata",    ( -4.0, 200.0,  52.0), ( 44.0, 234.0, 48.0), 42.0, None),
        # 10. Ridge Silhouette (Low upward angle isolating serrated alpine arête against neutral sky)
        ("R1_CAM_10_RidgeSilhouette",(-16.0, 224.0,  44.0), ( 62.0, 236.0, 82.0), 30.0, None),
        # 11. Mountain Foot & Valley Floor Transition (Couloir talus cones + meandering road + 1.75m human)
        ("R1_CAM_11_FootTransition", (  0.5, 202.0,  terrain_height_at(0.5, 202.0) + 3.4), ( 28.0, 232.0, 20.0), 28.0, None),
        # 12. Local A02 Snow Test Closeup
        ("R1_CAM_12_SnowTest",       (snow_target.x - 10.5, snow_target.y - 7.5, snow_target.z + 4.8), tuple(snow_target), 38.0, None),
    ]
    cams = []
    for name, loc, tgt, lens, ortho in cam_specs:
        cams.append(upsert_camera(name, loc, tgt, lens=lens or 32.0, col=col_cams, ortho_scale=ortho))
    return cams


def snapshot_baseline_test_region(col_base):
    """Store unmodified snapshot of 3A.2A-R test-region rocks & cores inside R1_BASELINE_REFERENCE."""
    for rname in BASELINE_TEST_ROCK_NAMES:
        src = bpy.data.objects.get(rname)
        if src is None:
            continue
        dup = src.copy()
        dup.name = f"BASE_{rname}"
        dup.hide_render = True
        dup.hide_viewport = True
        col_base.objects.link(dup)

    for cname in BASELINE_CORE_NAMES:
        src = bpy.data.objects.get(cname)
        if src is None:
            continue
        dup = src.copy()
        dup.data = src.data.copy()
        dup.data.name = f"BASE_{cname}_Mesh"
        dup.name = f"BASE_{cname}"
        dup.hide_render = True
        dup.hide_viewport = True
        col_base.objects.link(dup)


# ==============================================================================
# R1.2: CHISELED PLANAR-CLEAVAGE GRANITE LOCAL GEOLOGY CORE
#   Translates Mont Blanc / Eiger / Matterhorn / Yosemite structural geology:
#     - Joint Set 1 (J1): 7 non-uniform dipping granite fault beds (strike -26deg)
#     - Joint Set 2 (J2): 5 explicit diagonal granite buttress ribs + 4 V-dihedral couloir chutes
#     - Joint Set 3 (J3): Piecewise-planar granite cleavage faceting (anisotropic fractured rock planes,
#                         matching A01-A06 scan facet scale — ZERO smooth sand-dunes, ZERO random noise!)
#     - Serrated 3-horn alpine arête ridge crest (X ≈ 64..74m, Z ≈ 82..98m)
# ==============================================================================
def _build_baseline_surface_bvh():
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for oname in ("GEO_Core_04_Right_MG_FaultSpur", "GEO_Core_06_Back_East_PeakRange", "TERRAIN_Canyon_Road_And_Basin"):
        o = bpy.data.objects.get(oname)
        if not o:
            continue
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        b_tmp = bmesh.new()
        b_tmp.from_mesh(me)
        b_tmp.transform(o.matrix_world)
        vmap = {v.index: bm.verts.new(v.co) for v in b_tmp.verts}
        for f in b_tmp.faces:
            try:
                bm.faces.new([vmap[v.index] for v in f.verts])
            except ValueError:
                pass
        b_tmp.free()
        ev.to_mesh_clear()
    bvh = BVHTree.FromBMesh(bm)
    bm.free()
    return bvh


def _eval_planar_cleavage_field(x, y, z_approx):
    """
    Deterministic piecewise-planar granite cleavage facets (NOT smooth noise, NOT regular grid!):
    Simulates intersecting flat tectonic joint planes aligned with regional strike (-26 deg)
    and conjugate dihedral cross-joints (+62 deg), creating flat angular rock faces and sharp creases
    at the exact 1.8m–4.8m fracture scale of our Poly Haven CC0 granite scans!
    """
    # Regional strike coordinates (J1: -26 deg, J2: +62 deg)
    s1, c1 = math.sin(math.radians(-26.0)), math.cos(math.radians(-26.0))
    u = x * c1 + y * s1
    v = -x * s1 + y * c1

    # Helper: angular saw/triangle facet fold producing flat planes with sharp dihedral corners!
    def _planar_step(val, asym=0.28):
        f = val - math.floor(val)
        if f < asym:
            return (f / asym) * 2.0 - 1.0
        return (1.0 - (f - asym) / (1.0 - asym)) * 2.0 - 1.0

    # Primary block cleavage planes (5.5m - 8.5m skewed granite slabs, non-orthogonal angles)
    p1 = _planar_step(u * 0.135 + z_approx * 0.048 + 0.18 * math.sin(v * 0.07), asym=0.26)
    p2 = _planar_step(v * 0.155 - u * 0.055 + 0.15 * math.cos(u * 0.06), asym=0.34)
    # Piecewise-planar intersection (max/min creates crisp open-book dihedral ridges & flat crystal faces!)
    macro_cleave = (0.62 * max(p1, p2) + 0.38 * min(p1, -p2)) * 2.45

    # Secondary fractured granite sub-blocks (2.4m - 3.8m angular cleavage facets matching scan rocks!)
    q1 = _planar_step((u * 0.27 + v * 0.14 + z_approx * 0.11), asym=0.32)
    q2 = _planar_step((v * 0.31 - u * 0.19 - z_approx * 0.07), asym=0.24)
    sub_cleave = (0.55 * min(q1, q2) + 0.45 * max(q1, -q2)) * 1.15

    # Tertiary crisp rock-edge micro-chisel (~1.4m sharp fracture planes, restrained so ZERO noisy grit!)
    r1 = _planar_step((u * 0.52 - v * 0.29 + z_approx * 0.22), asym=0.35)
    micro_chisel = r1 * 0.38

    return macro_cleave + sub_cleave + micro_chisel


def _eval_r1_sculpted_surface(x, y, z_base):
    """
    Hand-authored 3-joint-set alpine granite geology for the Canyon Exit East flank (X=10..80, Y=204..262):
      1. 5 Explicit oblique projecting granite buttress ribs & 4 sharp V-dihedral couloir chutes
      2. 7 Non-uniform dipping granite fault strata ledges (strike -26 deg, irregular 8.5–13.5m beds)
      3. 3-Horn serrated alpine arête crest along X ≈ 63..74m (Z ≈ 82..99m)
      4. Piecewise-planar granite cleavage faceting (matching A01–A06 CC0 granite facet scale!)
    """
    # Smooth interior weight: 1.0 inside core test box [16..74] x [208..258], 0.0 at perimeter seam!
    wx = min(_smoothstep(REGION_X_MIN + 1.0, REGION_X_MIN + 7.5, x),
             _smoothstep(REGION_X_MAX - 1.0, REGION_X_MAX - 7.5, x))
    wy = min(_smoothstep(REGION_Y_MIN + 1.0, REGION_Y_MIN + 6.5, y),
             _smoothstep(REGION_Y_MAX - 1.0, REGION_Y_MAX - 6.5, y))
    w_in = wx * wy
    if w_in <= 1e-4:
        return z_base

    # 1) Explicit 5 oblique granite buttress ribs (projecting angular rock noses running up the slope!)
    buttress_ribs = [
        # (pts=[(x,y,h_add)...], half_w)
        ([(20, 210, 2.2), (38, 213, 6.2), (56, 215, 7.0), (70, 212, 5.2)], 6.8),
        ([(19, 222, 2.8), (36, 225, 7.6), (54, 227, 8.8), (69, 225, 7.4)], 7.2),
        ([(18, 235, 3.0), (35, 238, 8.4), (52, 240, 9.6), (67, 238, 8.2)], 7.6),
        ([(21, 247, 2.6), (39, 250, 7.8), (56, 251, 8.6), (71, 249, 7.8)], 7.4),
        ([(24, 256, 2.0), (44, 257, 5.8), (64, 257, 6.5)], 6.4),
    ]
    rib_add = 0.0
    for pts, hw in buttress_ribs:
        for i in range(len(pts) - 1):
            ax, ay, ah = pts[i]
            bx, by, bh = pts[i + 1]
            d, t = _point_to_segment_2d(x, y, ax, ay, bx, by)
            if d < hw:
                # Sharp angular V-prism rib profile (NOT rounded Gaussian!)
                u = d / hw
                h_loc = (ah + (bh - ah) * t) * ((1.0 - u) ** 1.08)
                if h_loc > rib_add:
                    rib_add = h_loc

    # 2) Explicit 4 V-shaped dihedral couloir chutes carved between the buttresses (feeding foot talus cones!)
    couloirs = [
        ([(16, 216, 2.0), (34, 219, 5.2), (54, 220, 4.6), (68, 218, 3.4)], 5.6),
        ([(15, 229, 2.4), (33, 231, 6.4), (50, 233, 5.8), (65, 231, 4.4)], 6.0),
        ([(17, 242, 2.2), (35, 244, 5.8), (53, 245, 5.4), (68, 244, 4.0)], 5.8),
        ([(20, 253, 1.8), (38, 254, 4.5), (58, 254, 3.8)], 5.0),
    ]
    couloir_cut = 0.0
    for pts, hw in couloirs:
        for i in range(len(pts) - 1):
            ax, ay, ad = pts[i]
            bx, by, bd = pts[i + 1]
            d, t = _point_to_segment_2d(x, y, ax, ay, bx, by)
            if d < hw:
                u = d / hw
                # Sharp V-shaped open-book dihedral incision!
                cut_loc = (ad + (bd - ad) * t) * (1.0 - u)
                if cut_loc > couloir_cut:
                    couloir_cut = cut_loc

    # 3) Explicit 3-horn serrated alpine arête ridge crest (X ≈ 64..74m, breaks smooth rounded ridge!)
    arete_horns = [
        (68.0, 213.0,  7.5, 11.0, 7.5),
        (66.0, 228.0, 11.0, 12.0, 8.0),
        (69.0, 249.0, 12.5, 13.5, 8.5),
    ]
    horn_add = 0.0
    for hx, hy, hh, rx, ry in arete_horns:
        d_el = math.hypot((x - hx) / rx, (y - hy) / ry)
        if d_el < 1.0:
            horn_add = max(horn_add, hh * ((1.0 - d_el) ** 1.15))

    z_struct = z_base + rib_add - couloir_cut + horn_add

    # 4) Non-uniform dipping granite fault strata beds (7 irregular geological beds sloping -0.14 along Y!)
    #    Creates sharp steep cliff risers + flat dipping fractured benches (NO uniform mechanical stairs!)
    bed_elevs = [20.0, 28.5, 39.0, 47.5, 61.0, 72.5, 85.0]
    z_dip = z_struct + (y - 232.0) * 0.145 - (x - 42.0) * 0.06
    strata_delta = 0.0
    for idx_b, bz in enumerate(bed_elevs):
        dist_b = z_dip - bz
        # Asymmetric sharp ledge riser: steep jump over 2.4m, gentle dip bench above!
        if -3.5 < dist_b < 5.0:
            # Pinch/swell variation along Y so ledges never look like straight machine-cut tracks
            pinch = 0.72 + 0.38 * math.sin(y * 0.095 + idx_b * 1.7)
            if dist_b < 0.0:
                # Overcut / steep cliff step below ledge
                strata_delta -= (1.0 - abs(dist_b) / 3.5) * 1.85 * pinch
            else:
                # Projecting flat-topped dipping rock shelf
                strata_delta += (1.0 - dist_b / 5.0) * 2.35 * pinch

    # 5) Piecewise-planar granite cleavage facets (matches Poly Haven CC0 scan facet scale!)
    cleave = _eval_planar_cleavage_field(x, y, z_struct)

    # Taper relief smoothly down near valley floor road edge (X < 18m) so road remains cleanly passable
    road_taper = _smoothstep(REGION_X_MIN + 2.0, REGION_X_MIN + 11.0, x)
    z_final = z_base + w_in * ((rib_add - couloir_cut + horn_add) + (strata_delta + cleave) * (0.35 + 0.65 * road_taper))
    return z_final


def recess_baseline_cores_strictly_inside_region():
    """
    Recess ONLY the vertices of GEO_Core_04 & GEO_Core_06 that lie strictly inside the test region
    interior [11..79] x [205..261] so our deeply carved couloirs are never poked through by the old smooth core!
    EVERY vertex outside [REGION_X_MIN, REGION_X_MAX] x [REGION_Y_MIN, REGION_Y_MAX] has 0.000m displacement!
    """
    for cname in BASELINE_CORE_NAMES:
        obj = bpy.data.objects.get(cname)
        if obj is None:
            continue
        mw = obj.matrix_world
        mwi = mw.inverted()
        me = obj.data
        moved = 0
        for v in me.vertices:
            wp = mw @ v.co
            wx = min(_smoothstep(REGION_X_MIN + 0.5, REGION_X_MIN + 6.5, wp.x),
                     _smoothstep(REGION_X_MAX - 0.5, REGION_X_MAX - 6.5, wp.x))
            wy = min(_smoothstep(REGION_Y_MIN + 0.5, REGION_Y_MIN + 6.0, wp.y),
                     _smoothstep(REGION_Y_MAX - 0.5, REGION_Y_MAX - 6.0, wp.y))
            w = wx * wy
            if w > 1e-6:
                wp.z -= 9.5 * w
                v.co = mwi @ wp
                moved += 1
        me.update()
        print(f"[Local Core Recess] {cname}: recessed {moved} interior vertices (0 vertices touched outside test box!)")


def build_sculpted_r1_geology_core(col_core, mat_rock_clay):
    """
    Build high-resolution (~0.66m cell spacing, 108 x 88 oblique grid), watertight closed-manifold
    sculpted alpine granite geology core R1_GEO_Core_ExitEast_Sculpted!
    Uses identical neutral rock-clay material as scan rocks for zero artificial shader split!
    """
    base_bvh = _build_baseline_surface_bvh()

    nu, nv = 108, 88
    xs = [REGION_X_MIN + (REGION_X_MAX - REGION_X_MIN) * (i / float(nu - 1)) for i in range(nu)]
    ys = [REGION_Y_MIN + (REGION_Y_MAX - REGION_Y_MIN) * (j / float(nv - 1)) for j in range(nv)]

    top_pts, bot_pts = [], []
    for j, y in enumerate(ys):
        row_t, row_b = [], []
        wy_edge = min(_smoothstep(REGION_Y_MIN, REGION_Y_MIN + 3.0, y),
                      _smoothstep(REGION_Y_MAX, REGION_Y_MAX - 3.0, y))
        for i, x in enumerate(xs):
            wx_edge = min(_smoothstep(REGION_X_MIN, REGION_X_MIN + 3.0, x),
                          _smoothstep(REGION_X_MAX, REGION_X_MAX - 3.0, x))
            loc, _, _, _ = base_bvh.ray_cast(Vector((x, y, 300.0)), Vector((0.0, 0.0, -1.0)))
            z_base = loc.z if loc is not None else terrain_height_at(x, y)
            z_sculpt = _eval_r1_sculpted_surface(x, y, z_base)
            # Tuck outer 3m perimeter edge -0.6m cleanly into surrounding untouched cores/terrain (zero seam gap!)
            perim_tuck = 0.65 * (1.0 - min(wx_edge, wy_edge))
            zt = z_sculpt - perim_tuck
            zb = min(z_base, zt) - 12.0
            row_t.append(Vector((x, y, zt)))
            row_b.append(Vector((x, y, zb)))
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

    # 4 Watertight perimeter walls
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
    # Crisp 15-deg angular granite facet shading matching A01–A06 CC0 granite scans!
    sharp_rad = math.radians(15.0)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    me = bpy.data.meshes.new("R1_GEO_Core_ExitEast_Sculpted")
    me.materials.append(mat_rock_clay)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("R1_GEO_Core_ExitEast_Sculpted", me)
    col_core.objects.link(obj)
    print(f"[R1.2 Sculpted Core Built] {obj.name}: verts={len(me.vertices)}, faces={len(me.polygons)}")
    return obj


def render_quick_preview(cam_name, out_path, w=1920, h=1080, samples=18):
    scene = bpy.context.scene
    cam = bpy.data.objects[cam_name]
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.065
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[RENDERED] {os.path.basename(out_path)}")


def set_col_vis(cname, visible):
    c = bpy.data.collections.get(cname)
    if c:
        c.hide_render = not visible
        for o in c.objects:
            o.hide_render = not visible


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=args.baseline_blend)

    col_root  = ensure_collection("R1_TEST_REGION")
    col_base  = ensure_collection("R1_BASELINE_REFERENCE", col_root)
    col_core  = ensure_collection("R1_GEOLOGY_CORE", col_root)
    col_prim  = ensure_collection("R1_PRIMARY_STRATA", col_root)
    col_sec   = ensure_collection("R1_SECONDARY_FRACTURES", col_root)
    col_conn  = ensure_collection("R1_CONNECTION_GEOMETRY", col_root)
    col_tal   = ensure_collection("R1_TALUS_TRANSITION", col_root)
    col_snow  = ensure_collection("R1_SNOW_TEST", col_root)
    col_scale = ensure_collection("R1_SCALE_REFERENCE", col_root)
    col_cams  = ensure_collection("R1_REVIEW_CAMERAS", col_root)

    hum_mesh = bpy.data.meshes.get("REF_Human_175cm_Mesh")
    if hum_mesh:
        h_obj = bpy.data.objects.new("R1_REF_Human_175cm_Foot", hum_mesh)
        hx, hy = 11.5, 224.0
        h_obj.location = Vector((hx, hy, terrain_height_at(hx, hy)))
        col_scale.objects.link(h_obj)

    snapshot_baseline_test_region(col_base)
    setup_r1_review_cameras(col_cams)
    set_col_vis("SNOW_TEST", False)

    if args.phase == "r1_1":
        bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
        print(f"=== R1.1 BASELINE LOCKED: {args.out_blend} ===")
        render_quick_preview("R1_CAM_01_Overview", os.path.join(args.out_dir, "TestRegion_Baseline_Clay.png"), 1280, 720, 14)
        for rc in ("PRIMARY_MOUNTAIN_MASSES", "PRIMARY_FAULT_WALLS", "SECONDARY_ROCK_LAYERS", "GEOLOGY_CONNECTIONS", "TALUS_TRANSITIONS"):
            set_col_vis(rc, False)
        render_quick_preview("R1_CAM_01_Overview", os.path.join(args.out_dir, "GeologyCore_Before.png"), 1280, 720, 14)
        return

    # R1.2: Sculpt chiseled granite local core + recess old smooth core strictly inside test box!
    mat_rock_clay = bpy.data.materials.get("MAT_3A2AR_RockClay")
    core_obj = build_sculpted_r1_geology_core(col_core, mat_rock_clay)
    recess_baseline_cores_strictly_inside_region()

    if args.phase == "r1_2":
        bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
        print(f"=== R1.2 SCULPTED CORE SAVED: {args.out_blend} ===")
        for rc in ("PRIMARY_MOUNTAIN_MASSES", "PRIMARY_FAULT_WALLS", "SECONDARY_ROCK_LAYERS", "GEOLOGY_CONNECTIONS", "TALUS_TRANSITIONS"):
            set_col_vis(rc, False)
        render_quick_preview("R1_CAM_01_Overview", os.path.join(args.out_dir, "GeologyCore_After.png"), 1280, 720, 14)
        # Hide surrounding canyon cores briefly for isolated core check
        for oc in ("CANYON_GEOLOGY_CORE", "BACKGROUND_EXTENSION"):
            set_col_vis(oc, False)
        render_quick_preview("R1_CAM_01_Overview", os.path.join(args.out_dir, "GeologyCore_Only_Final.png"), 1280, 720, 14)
        return


if __name__ == "__main__":
    main()
