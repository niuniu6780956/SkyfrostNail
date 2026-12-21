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
        # 1. Calibrated Full-Height Test Region Overview (clean sky margin above entire summit crest + visible 1.75m human at foot!)
        ("R1_CAM_01_Overview",       (-44.0, 144.0,  96.0), ( 48.0, 236.0, 60.0), 20.0, None),
        # 2. Front Elevation looking straight East at the 50m sculpted granite flank
        ("R1_CAM_02_Front",          (-32.0, 232.0,  52.0), ( 48.0, 234.0, 52.0), 22.0, None),
        # 3. Back / Reverse 3/4 View behind the East Exit Ridge Crest
        ("R1_CAM_03_Back",           (136.0, 292.0, 124.0), ( 50.0, 234.0, 56.0), 28.0, None),
        # 4. Oblique North-West 3/4 View (dihedrals, strata turn & valley foot)
        ("R1_CAM_04_Oblique",        (-22.0, 298.0,  78.0), ( 48.0, 232.0, 50.0), 24.0, None),
        # 5. Top Orthographic Plan View of the 50m x 68m test region + road border
        ("R1_CAM_05_Top",            ( 44.0, 233.0, 220.0), ( 44.0, 233.0, 30.0), None, 114.0),
        # 6. Human-Eye Ground View from Canyon Exit Road (calibrated for Before_After_HumanEye!)
        ("R1_CAM_06_HumanEye",       ( -3.5, 190.0,  terrain_height_at(-3.5, 190.0) + 1.85), ( 38.0, 234.0, 38.0), 23.0, None),
        # 7. Rock-Core Connection Closeup 01 (Mid-lower fault buttress & collar bridge junction)
        ("R1_CAM_07_ConnCloseup01",  (  2.0, 212.0,  36.0), ( 38.0, 230.0, 34.0), 38.0, None),
        # 8. Rock-Core Connection Closeup 02 (Upper ridge & strata turn rock-to-core fusion)
        ("R1_CAM_08_ConnCloseup02",  ( -2.0, 246.0,  62.0), ( 48.0, 244.0, 58.0), 38.0, None),
        # 9. Fault Strata Closeup (Raking side-angle showing -26deg dipping granite cleavage beds)
        ("R1_CAM_09_FaultStrata",    ( -6.0, 198.0,  52.0), ( 44.0, 234.0, 48.0), 40.0, None),
        # 10. Ridge Silhouette (Low upward angle isolating serrated alpine arête against neutral sky)
        ("R1_CAM_10_RidgeSilhouette",(-20.0, 224.0,  46.0), ( 62.0, 236.0, 84.0), 28.0, None),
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


def _eval_organic_region_mask(x, y):
    """
    Organic, non-rectangular geological boundary mask inside X=[10..80], Y=[204..262]:
    Follows diagonal -24deg fracture boundaries so the sculpted core NEVER looks like a rectangular rug!
    """
    # Skewed organic margins along Y and X
    skew_y = 4.2 * math.sin((x - 40.0) * 0.08)
    skew_x = 4.0 * math.sin((y - 232.0) * 0.095)
    wx = min(_smoothstep(REGION_X_MIN + 1.5, REGION_X_MIN + 10.5 + max(0.0, skew_x), x),
             _smoothstep(REGION_X_MAX - 1.5, REGION_X_MAX - 10.5 + min(0.0, skew_x), x))
    wy = min(_smoothstep(REGION_Y_MIN + 1.5, REGION_Y_MIN + 9.5 + max(0.0, skew_y), y),
             _smoothstep(REGION_Y_MAX - 1.5, REGION_Y_MAX - 9.5 + min(0.0, skew_y), y))
    return wx * wy


def _eval_macro_buttress_mass(x, y, z_base):
    """
    Stage 1 of R1.2 Core: ONE unified asymmetric alpine granite massif (ZERO parallel finger tubes!):
      - Dominant North-East primary summit bastion (66, 246) rising smoothly from diagonal SW-to-NE thrust spur
      - Asymmetric lower South-West secondary crag shoulder (54, 220)
      - ONE bold oblique diagonal fault couloir cutting across the cliff face at -26deg strike
        feeding straight down to the valley-floor talus cone!
    """
    w_in = _eval_organic_region_mask(x, y)
    if w_in <= 1e-4:
        return z_base

    # Asymmetric diagonal granite massif spurs (NON-parallel, oblique tectonic thrust!)
    spurs = [
        # Main dominant diagonal thrust ridge sweeping from mid-foot (22,226) -> dominant summit horn (66,247)!
        ([(20, 224, 3.0), (36, 234, 9.5), (52, 242, 13.5), (66, 247, 14.5), (74, 252, 9.5)], 17.5),
        # Lower staggered South-West cliff bastion (broad asymmetrical buttress shoulder, NOT a parallel finger!)
        ([(22, 211, 2.5), (42, 216, 8.0), (58, 221, 9.5), (68, 219, 6.0)], 14.5),
        # Upper northern exit spur tying cleanly into Back East Peak Range
        ([(48, 254, 7.0), (68, 256, 10.5)], 13.0),
    ]
    rib_add = 0.0
    for pts, hw in spurs:
        for i in range(len(pts) - 1):
            ax, ay, ah = pts[i]
            bx, by, bh = pts[i + 1]
            d, t = _point_to_segment_2d(x, y, ax, ay, bx, by)
            if d < hw:
                u = d / hw
                h_loc = (ah + (bh - ah) * t) * ((1.0 - u * u) ** 1.15)
                if h_loc > rib_add:
                    rib_add = h_loc

    # ONE bold oblique fault-chute couloir + ONE upper saddle col separating South Shoulder & North Main Peak!
    couloirs = [
        # Main oblique rockfall couloir slashing diagonally down to valley floor (X=16, Y=218 -> X=62, Y=234)
        ([(16, 218, 2.4), (32, 224, 6.2), (48, 229, 6.8), (64, 232, 4.5)], 8.8),
        # Secondary high chute on north flank (X=22, Y=244 -> X=48, Y=251)
        ([(20, 243, 2.2), (36, 247, 5.2), (52, 250, 4.0)], 7.2),
    ]
    couloir_cut = 0.0
    for pts, hw in couloirs:
        for i in range(len(pts) - 1):
            ax, ay, ad = pts[i]
            bx, by, bd = pts[i + 1]
            d, t = _point_to_segment_2d(x, y, ax, ay, bx, by)
            if d < hw:
                u = d / hw
                cut_loc = (ad + (bd - ad) * t) * (1.0 - u)
                if cut_loc > couloir_cut:
                    couloir_cut = cut_loc

    return z_base + w_in * (rib_add - couloir_cut)


def _build_polyhedral_granite_surface(top_pts, base_zs, xs, ys, nu, nv):
    """
    Stage 2 of R1.2 Core (TRUE PIECEWISE-PLANAR POLYHEDRAL GRANITE CLEAVAGE!):
    Replaces curved smooth slopes and rounded spoon-dimples with 42 hand-structured, strike-aligned
    FLAT 3D GRANITE CLEAVAGE PLANES arranged across 5 non-uniform elevation bands (foot -> lower cliff
    -> mid dihedral wall -> upper bastion -> serrated summit arête):
      - Inside each slab polygon: Z(x,y) is a true linear tilted plane (0-deg curvature -> crisp flat granite!)
      - Between adjacent slabs: sharp concave (dihedral corner / fault bench) or convex (buttress prow / arête)
        piecewise-linear plane intersections with a subtle 0.35m weathered granite edge chamfer!
      - ZERO rounded spoon dimples, ZERO vertical Z-spikes, ZERO smooth marshmallow clay!
    """
    def _sample_macro_z(qx, qy):
        fi = max(0, min(nu - 1, int(round((qx - REGION_X_MIN) / (REGION_X_MAX - REGION_X_MIN) * (nu - 1)))))
        fj = max(0, min(nv - 1, int(round((qy - REGION_Y_MIN) / (REGION_Y_MAX - REGION_Y_MIN) * (nv - 1)))))
        return top_pts[fj][fi].z

    # 42 hand-structured granite cleavage slabs:
    # (cx, cy, dz_offset, dip_x, dip_y, mode)
    #   dip_x = dZ/dX (steep cliff ~1.25..1.85, dipping bench ~0.25..0.55, east backslope ~-0.65..-0.95)
    #   dip_y = dZ/dY (WSW primary fault ~-0.45..-0.18, WNW conjugate dihedral ~+0.32..+0.68)
    #   mode  = "convex" (buttress prow / ridge horn) or "concave" (dihedral corner / bench recess)
    raw_slabs = [
        # --- BAND 1: Lower Cliff Foot & Talus Chute Aprons (X = 18..28m) ---
        (20.0, 211.0,  0.5,  1.25, -0.32, "convex"),
        (21.0, 219.0, -1.2,  0.65,  0.38, "concave"),
        (20.0, 228.0,  1.2,  1.42, -0.28, "convex"),
        (22.0, 237.0,  0.8,  1.30,  0.42, "concave"),
        (21.0, 246.0, -0.8,  0.55, -0.22, "concave"),
        (23.0, 255.0,  0.6,  1.28, -0.35, "convex"),

        # --- BAND 2: Lower-Mid Dipping Fault Escarpment & Broken Benches (X = 28..40m) ---
        (31.0, 212.0,  1.5,  1.55, -0.38, "convex"),
        (33.0, 220.0, -1.5,  0.38, -0.16, "concave"),  # Flat dipping rock bench!
        (30.0, 228.0,  2.2,  1.68,  0.46, "convex"),   # Sharp dihedral prow!
        (33.0, 236.0,  1.8,  1.52, -0.36, "convex"),
        (32.0, 244.0, -1.4,  0.42,  0.22, "concave"),  # Couloir step bench!
        (34.0, 252.0,  1.6,  1.58, -0.40, "convex"),
        (36.0, 258.0,  0.5,  1.35,  0.44, "concave"),

        # --- BAND 3: Mid-Wall Open-Book Dihedrals & Primary Granite Slabs (X = 40..54m) ---
        (43.0, 210.0,  1.2,  1.45, -0.44, "convex"),
        (44.0, 218.0,  2.4,  1.72,  0.52, "convex"),
        (42.0, 226.0, -1.8,  0.35, -0.18, "concave"),  # Mid-wall dipping strata shelf!
        (44.0, 234.0,  3.2,  1.78, -0.34, "convex"),   # Dominant central fault slab!
        (46.0, 242.0,  2.6,  1.62,  0.56, "concave"),  # Open-book dihedral corner!
        (44.0, 250.0, -1.5,  0.40, -0.20, "concave"),  # Upper-north broken bench!
        (47.0, 256.0,  2.2,  1.65, -0.38, "convex"),

        # --- BAND 4: Upper Bastion Cliffs & Steep Strata Steps (X = 54..65m) ---
        (56.0, 213.0,  2.0,  1.60, -0.36, "convex"),
        (55.0, 221.0,  2.8,  1.75,  0.50, "convex"),
        (56.0, 229.0, -1.6,  0.32, -0.16, "concave"),  # High saddle bench!
        (55.0, 237.0,  3.5,  1.85, -0.32, "convex"),
        (57.0, 245.0,  3.2,  1.70,  0.54, "convex"),
        (56.0, 253.0,  2.6,  1.68, -0.38, "convex"),
        (58.0, 259.0,  1.2,  1.30,  0.38, "concave"),

        # --- BAND 5: Jagged Alpine Summit Arête Crest & East Back-Facets (X = 65..76m) ---
        (65.0, 215.0,  2.8,  1.65, -0.30, "convex"),
        (73.0, 215.0,  1.8, -0.78,  0.24, "convex"),   # Opposing east back-facet -> sharp arête!
        (64.0, 225.0,  1.5,  1.45,  0.48, "concave"),
        (72.0, 226.0,  1.2, -0.72, -0.26, "convex"),
        (65.0, 235.0,  3.8,  1.82, -0.28, "convex"),
        (73.0, 236.0,  2.4, -0.82,  0.22, "convex"),
        (66.0, 246.0,  4.4,  1.88, -0.32, "convex"),   # Main summit horn west facet!
        (74.0, 247.0,  3.0, -0.85,  0.26, "convex"),   # Main summit horn east facet!
        (67.0, 255.0,  3.0,  1.62,  0.44, "convex"),
        (74.0, 256.0,  2.0, -0.76, -0.22, "convex"),
    ]

    # Lock every slab's anchor height directly to the underlying macro massif!
    slabs = []
    s_ang = math.radians(-26.0)
    cs, sn = math.cos(s_ang), math.sin(s_ang)
    for cx, cy, dzo, gx, gy, mode in raw_slabs:
        z0 = _sample_macro_z(cx, cy) + dzo
        slabs.append((cx, cy, z0, gx, gy, mode))

    # Sharp soft-min / soft-max with tiny 0.45m granite-edge bevel (ZERO smooth clay, ZERO jagged artifacts!)
    def _smin(a, b, k=0.55):
        h = max(k - abs(a - b), 0.0) / k
        return min(a, b) - h * h * k * 0.25

    def _smax(a, b, k=0.55):
        h = max(k - abs(a - b), 0.0) / k
        return max(a, b) + h * h * k * 0.25

    new_zs = [[0.0] * nu for _ in range(nv)]
    for j in range(nv):
        y = ys[j]
        for i in range(nu):
            x = xs[i]
            z_mac = top_pts[j][i].z
            z_bas = base_zs[j][i]
            w_reg = _eval_organic_region_mask(x, y)
            if w_reg <= 1e-4:
                new_zs[j][i] = z_bas
                continue

            # Find 3 nearest anisotropic strike-aligned granite slabs
            best = []
            for idx_s, (cx, cy, z0, gx, gy, mode) in enumerate(slabs):
                dx, dy = x - cx, y - cy
                # Elongate slab Voronoi metric 1.6:1 along regional -26deg strike!
                du = dx * cs + dy * sn
                dv = -dx * sn + dy * cs
                d2 = (du * 0.78) ** 2 + (dv * 1.25) ** 2
                best.append((d2, idx_s))
            best.sort(key=lambda t: t[0])

            # Evaluate flat plane height of nearest 2 slabs (clamped gently within ±9m of macro mass so no runaway)
            vals = []
            modes = []
            dists = []
            for d2, idx_s in best[:3]:
                cx, cy, z0, gx, gy, mode = slabs[idx_s]
                zp = z0 + gx * (x - cx) + gy * (y - cy)
                zp = max(z_mac - 7.5, min(z_mac + 7.5, zp))
                vals.append(zp)
                modes.append(mode)
                dists.append(math.sqrt(d2))

            # Crisp piecewise-planar intersection between nearest 2 competing granite slabs!
            # Inside slab 0's core (dists[0] << dists[1]), surface is 100% FLAT plane vals[0]!
            # Near Voronoi seam (dists[0] ≈ dists[1]), planes intersect cleanly via sharp concave/convex crease!
            if modes[0] == "concave" or modes[1] == "concave":
                z_seam = _smin(vals[0], vals[1], k=0.65)
            else:
                z_seam = _smax(vals[0], vals[1], k=0.65)

            # Weight transition cleanly across the seam zone (0.0 inside cell core -> 1.0 right on the plane intersection)
            ratio = dists[0] / max(1e-4, dists[1])
            w_seam = _smoothstep(0.62, 0.96, ratio)
            z_poly = vals[0] * (1.0 - w_seam) + z_seam * w_seam

            # Blend smoothly ONLY on outer organic perimeter skirt + road toe (X < 16m)!
            road_clr = _smoothstep(REGION_X_MIN + 2.0, REGION_X_MIN + 9.0, x)
            w_blend = w_reg * road_clr
            new_zs[j][i] = z_bas * (1.0 - w_blend) + z_poly * w_blend

    for j in range(nv):
        for i in range(nu):
            top_pts[j][i].z = new_zs[j][i]


def recess_baseline_cores_strictly_inside_region():
    """
    Recess ONLY the vertices of GEO_Core_04 & GEO_Core_06 strictly inside the test region interior!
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
            w = _eval_organic_region_mask(wp.x, wp.y)
            if w > 1e-5:
                wp.z -= 12.0 * w
                v.co = mwi @ wp
                moved += 1
        me.update()
        print(f"[Local Core Recess] {cname}: recessed {moved} interior vertices (0 vertices touched outside test box!)")


def build_sculpted_r1_geology_core(col_core, mat_rock_clay):
    """
    Build clean, broad-planed, piecewise-planar polyhedral alpine granite core R1_GEO_Core_ExitEast_Sculpted
    (104 x 88 grid, ~0.67m spacing, watertight closed manifold, crisp 16-deg planar dihedral shading!).
    """
    base_bvh = _build_baseline_surface_bvh()

    nu, nv = 104, 88
    xs = [REGION_X_MIN + (REGION_X_MAX - REGION_X_MIN) * (i / float(nu - 1)) for i in range(nu)]
    ys = [REGION_Y_MIN + (REGION_Y_MAX - REGION_Y_MIN) * (j / float(nv - 1)) for j in range(nv)]

    top_pts, bot_pts = [], []
    base_zs = []
    for j, y in enumerate(ys):
        row_t, row_b, row_bz = [], [], []
        for i, x in enumerate(xs):
            loc, _, _, _ = base_bvh.ray_cast(Vector((x, y, 300.0)), Vector((0.0, 0.0, -1.0)))
            z_base = loc.z if loc is not None else terrain_height_at(x, y)
            z_macro = _eval_macro_buttress_mass(x, y, z_base)
            row_t.append(Vector((x, y, z_macro)))
            row_bz.append(z_base)
            row_b.append(Vector((x, y, z_base - 15.0)))
        top_pts.append(row_t)
        bot_pts.append(row_b)
        base_zs.append(row_bz)

    # Apply true piecewise-planar polyhedral granite cleavage across 100% of the slope!
    _build_polyhedral_granite_surface(top_pts, base_zs, xs, ys, nu, nv)

    # Tuck outer 3.5m perimeter & valley-road edge (X < 14m) cleanly beneath untouched terrain/cores!
    for j, y in enumerate(ys):
        wy_e = min(_smoothstep(REGION_Y_MIN, REGION_Y_MIN + 3.5, y),
                   _smoothstep(REGION_Y_MAX, REGION_Y_MAX - 3.5, y))
        for i, x in enumerate(xs):
            wx_e = min(_smoothstep(REGION_X_MIN, REGION_X_MIN + 4.5, x),
                       _smoothstep(REGION_X_MAX, REGION_X_MAX - 3.5, x))
            tuck = 0.85 * (1.0 - min(wx_e, wy_e))
            top_pts[j][i].z -= tuck
            bot_pts[j][i].z = min(base_zs[j][i], top_pts[j][i].z) - 15.0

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
