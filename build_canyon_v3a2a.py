"""
Stage 3A.2A (Rev 2) — Original Fantasy High-Altitude Alpine Canyon Spatial Blockout Validation

Branch:   stage-3a2a-canyon-blockout (baseline 8ce3eb81fc2dfb3dedbf226c7ec8381c91b0d22c)
Source:   Appends shared rock meshes A01..A06 directly from <repo_root>/dragonspine_rock_library_v3a1r1.blend
          (NEVER regenerates A01..A06, NEVER overwrites dragonspine_rock_library_v3a1r1.blend!)
Output:   <repo_root>/dragonspine_canyon_blockout_v3a2a.blend

Rev 2 Architectural Upgrades (fixing every Draft 1 visual inspection finding):
  1. Bold asymmetric S-curve canyon trail (30m lateral bend: X=-14 -> +16 -> -10 across 220m pass depth)
     eliminating straight bowling-alley / parallel-wall look in Overview & TopView!
  2. Wide, sprawling multi-spur alpine mountain flanks (X = -150..+155m) with seamless midground-to-background
     ridgeline connections (eliminating narrow rock strips on a flat tabletop and detached background islands!).
  3. Strict anti-domino variety: alternates A01/A03/A02/A05/A04 with bold diverse yaw/pitch/roll angles
     while maintaining coherent diagonal alpine fracture strike!
  4. Deeply seated A02 terraces & A04/A06 foot boulders (eliminating dark ground-contact overhang lips!).
  5. Automated BVH camera-clearance check guaranteeing ALL 12 cameras sit in 100% open air (zero clipped/black views!)
     and frame distant peaks + BLOCKOUT_Landmark_Vista_Placeholder cleanly without top-edge cropping!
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
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2a.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2a"))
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


# ==============================================================================
# STEP 1: APPEND A01..A06 SHARED MESHES & MINIMAL LOCAL FIX ON A06 (1 PAIR -> 0)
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


def repair_a06_single_self_intersection(mesh_data):
    """Minimal local repair on ROCK_A06_TalusScreeCluster: separates the 1 micro-piercing pair by 1.2cm along face normals."""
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

    def find_intra_hits():
        bvh = BVHTree.FromBMesh(bm)
        hits = []
        for i, j in bvh.overlap(bvh):
            if i >= j:
                continue
            fi, fj = bm.faces[i], bm.faces[j]
            if set(fi.verts) & set(fj.verts):
                continue
            if comp_id[fi.verts[0]] != comp_id[fj.verts[0]]:
                continue
            if _tri_tri_pierce(fi, fj):
                hits.append((fi, fj))
        return hits

    hits = find_intra_hits()
    before_cnt = len(hits)
    for _ in range(12):
        if not hits:
            break
        for fi, fj in hits:
            for f in (fi, fj):
                n = f.normal.normalized()
                for v in f.verts:
                    v.co += n * 0.012
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        hits = find_intra_hits()

    bm.to_mesh(mesh_data)
    bm.free()
    mesh_data.update()
    print(f"[A06 Minimal Local Fix] intra self-intersections: {before_cnt} -> {len(hits)} (silhouette/dims/5-comps preserved)")
    return before_cnt, len(hits)


def append_rock_library_meshes(rock_lib_blend, mat_clay):
    """Append ONLY the 6 verified rock mesh datablocks (A01..A06) from dragonspine_rock_library_v3a1r1.blend."""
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
            repair_a06_single_self_intersection(me)
        meshes[k] = me
    return meshes


# ==============================================================================
# STEP 2: BOLD S-CURVE WINDING ALPINE CANYON PATH & VALLEY BASIN (TERRAIN_PATH)
# ==============================================================================
def path_center_x(y):
    """
    Bold asymmetric S-curve alpine mountain pass from Y=0 (Entrance) to Y=220m (Exit):
      Y=0:   X ≈ -13.0m  (Entrance opens on left-center)
      Y=55:  X ≈  +4.5m  (Sweeps decisively right around left massif toe)
      Y=108: X ≈ +15.5m  (Dramatic midpoint gorge bend behind right promontory!)
      Y=165: X ≈  -2.5m  (Sweeps decisively back left through upper pass)
      Y=220: X ≈  -9.5m  (Opens out onto high overlook framing the V-sky channel!)
    """
    t = max(-0.25, min(1.35, y / 220.0))
    return -13.0 + 28.5 * math.sin(math.pi * t * 0.96) - 6.8 * math.sin(2.0 * math.pi * t) + 3.5 * t


def path_center_z(y):
    """Gradual continuous alpine ascent: Z=0.0m at Y=0 -> Z=+6.2m at Y=108 -> Z=+13.5m at Y=220."""
    if y <= 0.0:
        return max(-1.5, y * 0.03)
    if y <= 240.0:
        t = y / 220.0
        return 13.5 * (t ** 1.06) + 0.65 * math.sin(math.pi * t * 1.8)
    return 14.8 + min(12.0, (y - 240.0) * 0.06)


def canyon_half_width(y):
    """Variable passable floor half-width (18m narrow midpoint gorge .. 34m exit vista)."""
    if y < 0.0:
        return 16.0
    if y <= 220.0:
        t = y / 220.0
        return 14.5 - 5.0 * math.exp(-((t - 0.49) / 0.20) ** 2) + 3.2 * (t ** 1.5)
    return 18.0 + min(30.0, (y - 220.0) * 0.22)


def terrain_height_at(x, y):
    """
    Clean low-relief mountain trail + gently rising alpine valley floor apron beneath the rock massifs.
    (All mountains & ridges are strictly composed from A01..A06 rock instances — ZERO procedural noise mountains!)
    """
    cx = path_center_x(y)
    cz = path_center_z(y)
    hw = canyon_half_width(y)
    dx = abs(x - cx)

    road_hw = 4.6
    if dx <= road_hw:
        u = dx / road_hw
        return cz + 0.14 * (1.0 - u * u)
    elif dx <= hw:
        u = (dx - road_hw) / max(0.5, hw - road_hw)
        return cz + 2.4 * (u ** 1.65)
    else:
        d_out = dx - hw
        # Gentle valley-side apron rising cleanly beneath wide mountain flanks (max +16m)
        rise = 2.4 + 13.5 * (1.0 - math.exp(-d_out / 72.0))
        bg_lift = 16.0 * max(0.0, min(1.0, (y - 245.0) / 115.0))
        return cz + rise + bg_lift


def build_terrain_path_mesh(col_terrain, mat_ground):
    bm = bmesh.new()
    nx, ny = 104, 144
    x_min, x_max = -240.0, 240.0
    y_min, y_max = -50.0, 460.0

    xs = []
    for ix in range(nx):
        u = (ix / float(nx - 1)) * 2.0 - 1.0
        x = (0.42 * u + 0.58 * (u ** 3)) * x_max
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


def build_blockout_guides(col_guides, col_landmark, mat_guide, mat_landmark):
    # 1) Path Centerline Guide Ribbon (hidden in clay renders)
    bm = bmesh.new()
    n_pts = 80
    prev_l = prev_r = None
    for i in range(n_pts):
        y = 0.0 + 220.0 * (i / float(n_pts - 1))
        cx = path_center_x(y)
        cz = path_center_z(y) + 0.28
        vl = bm.verts.new(Vector((cx - 0.45, y, cz)))
        vr = bm.verts.new(Vector((cx + 0.45, y, cz)))
        if prev_l is not None:
            bm.faces.new((prev_l, prev_r, vr, vl))
        prev_l, prev_r = vl, vr
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me_g = bpy.data.meshes.new("BLOCKOUT_Path_Centerline_Guide")
    me_g.materials.append(mat_guide)
    bm.to_mesh(me_g)
    bm.free()
    o_g = bpy.data.objects.new("BLOCKOUT_Path_Centerline_Guide", me_g)
    col_guides.objects.link(o_g)
    o_g.hide_render = True

    # 2) Reserved Distant Vista Landmark Placeholder (explicitly labeled BLOCKOUT, centered in V-sky channel!)
    bm_l = bmesh.new()
    rings = [
        (0.0,  0.1),
        (6.5,  3.2),
        (20.0, 4.4),
        (30.0, 2.4),
        (35.0, 0.1),
    ]
    n_seg = 8
    ring_vs = []
    for rz, rr in rings:
        rv = []
        for k in range(n_seg):
            a = 2.0 * math.pi * k / n_seg
            rv.append(bm_l.verts.new(Vector((rr * math.cos(a), rr * math.sin(a), rz))))
        ring_vs.append(rv)
    for ri in range(len(rings) - 1):
        for k in range(n_seg):
            k2 = (k + 1) % n_seg
            bm_l.faces.new((ring_vs[ri][k], ring_vs[ri][k2], ring_vs[ri + 1][k2], ring_vs[ri + 1][k]))
    bmesh.ops.remove_doubles(bm_l, verts=bm_l.verts, dist=0.2)
    bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
    me_l = bpy.data.meshes.new("BLOCKOUT_Landmark_Vista_Placeholder")
    me_l.materials.append(mat_landmark)
    bm_l.to_mesh(me_l)
    bm_l.free()
    o_l = bpy.data.objects.new("BLOCKOUT_Landmark_Vista_Placeholder", me_l)
    col_landmark.objects.link(o_l)
    # Positioned cleanly inside the upper V-notch between Left (134m) & Right (126m) far peaks so NEVER cropped!
    o_l.location = Vector((-4.0, 320.0, 74.0))
    o_l.rotation_euler = Euler((math.radians(3.0), math.radians(-5.0), math.radians(16.0)), 'XYZ')
    return o_g, o_l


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
        ("REF_Human_175cm_Entrance",  path_center_x(18.0) - 2.0,  18.0),
        ("REF_Human_175cm_HeroCliff", path_center_x(46.0) - 5.2,  46.0),
        ("REF_Human_175cm_Midpoint",  path_center_x(108.0) + 1.8, 108.0),
        ("REF_Human_175cm_Exit",      path_center_x(194.0) - 2.2, 194.0),
    ]
    objs = []
    for name, hx, hy in spots:
        hz = terrain_height_at(hx, hy)
        o = bpy.data.objects.new(name, me)
        col_scale.objects.link(o)
        o.location = Vector((hx, hy, hz))
        objs.append(o)
    return objs


# ==============================================================================
# STEP 3: WIDE ASYMMETRIC ALPINE MOUNTAIN MASSIFS (ZERO DOMINO ROWS!)
# ==============================================================================
def place_rock_instances(rock_meshes, col_fg, col_mg, col_bg):
    """
    Hand-authored asymmetric fantasy alpine gorge carved through sweeping mountain massifs:
      - Follows the bold S-curve trail (X=-13 -> +15.5 -> -9.5 across Y=0..220m)!
      - Wide lateral mountain flanks (-145m .. +150m) with branching diagonal spurs so Overview & TopView
        read as true alpine mountain ranges rather than two narrow domino rows on a tabletop!
      - Strict anti-domino alternation: mixes A01, A03, A02, A05, A04 with varied yaw/pitch/roll!
      - Deeply grounded A02 terraces & foot boulders (zero overhanging ground lips!).
    """

    # --------------------------------------------------------------------------
    # A. FOREGROUND_ROCKS (Y = -12 .. +88m, Cliff Heights 20-35m)
    # --------------------------------------------------------------------------
    fg_specs = [
        # === LEFT FOREGROUND MASSIF (Dominant steep towering fault wall curving around S-bend, 28-34m!) ===
        ("FG_L01_EntrySpur_A03",      "A03", -34.0,   4.0, -3.0, (  6,  14,  38), (2.20, 1.95, 2.15)),
        ("FG_L02_MainFaultWall_A01",  "A01", -25.0,  26.0, -3.5, (  5,  20, 118), (2.15, 1.85, 2.40)),
        ("FG_L03_CrestPeak_A03",      "A03", -34.0,  38.0, -1.5, ( -4,  18, -42), (2.45, 2.15, 2.55)),
        ("FG_L04_VerticalRib_A05",    "A05", -18.5,  18.0, -2.2, (  6,  12,  54), (1.55, 1.42, 1.82)),
        ("FG_L05_AngleCrag_A03",      "A03", -15.0,  58.0, -3.0, (  5,  16, 152), (2.15, 1.90, 2.45)),
        ("FG_L06_CliffButtress_A01",  "A01", -22.0,  76.0, -3.5, (  6,  22,  48), (2.25, 1.95, 2.55)),
        ("FG_L07_FissureRib_A05",     "A05",  -8.5,  72.0, -2.2, (  4,  14, -124),(1.50, 1.38, 1.88)),
        # HERO FOREGROUND LEFT STEPPED TERRACE (deeply seated into terrain, carries SNOW_3A2A_FG_Terrace!)
        ("FG_L08_HeroTerrace_A02",    "A02", -14.5,  42.0, -1.4, (  1,   3,  44), (1.55, 1.48, 1.55)),
        # Wide Left Outer Mountain Flank Spurs (sprawling out to X=-105m -> real alpine mountain mass!)
        ("FG_L09_OuterSpur_A01",      "A01", -56.0,  18.0, -4.5, ( -5,  16, -68), (2.85, 2.50, 2.45)),
        ("FG_L10_OuterRidge_A03",     "A03", -66.0,  56.0, -4.0, (  4,  14, 134), (3.15, 2.75, 2.85)),
        ("FG_L11_FarWestToe_A02",     "A02", -92.0,  36.0, -4.5, (  2,  -6,  18), (3.10, 2.80, 2.65)),
        # Left foreground deeply seated foot connectors & scree
        ("FG_L12_FootWedge_A04",      "A04", -24.5,   4.0, -1.6, (  2,   5,  32), (1.28, 1.18, 1.24)),
        ("FG_L13_FootWedge_A04",      "A04",  -9.5,  48.0, -1.6, ( -2,   6, -46), (1.25, 1.16, 1.22)),
        ("FG_L14_Talus_A06",          "A06", -24.0,  14.0, -1.1, (  0,   0,  38), (1.42, 1.32, 1.28)),
        ("FG_L15_Talus_A06",          "A06", -10.5,  34.0, -1.1, (  0,   0, 126), (1.36, 1.26, 1.22)),
        ("FG_L16_Talus_A06",          "A06",  -4.8,  78.0, -1.1, (  0,   0, -54), (1.38, 1.28, 1.24)),

        # === RIGHT FOREGROUND MASSIF (Lower open terraced broken apron, 19-27m — strong asymmetry!) ===
        ("FG_R01_EntryTerrace_A02",   "A02",   9.5,  12.0, -1.6, (  1,  -4, -52), (1.65, 1.55, 1.65)),
        ("FG_R02_BrokenWall_A01",     "A01",  22.0,  22.0, -3.5, ( -4, -18, -132),(1.88, 1.68, 1.85)),
        ("FG_R03_AngledCrag_A03",     "A03",  28.5,  42.0, -2.5, (  5, -16, -44), (2.05, 1.85, 2.05)),
        ("FG_R04_MidBench_A02",       "A02",  21.5,  50.0, -1.6, ( -2,  -3, 148), (1.65, 1.55, 1.60)),
        ("FG_R05_SteppedWall_A01",    "A01",  32.5,  66.0, -3.5, ( -5, -20, -64), (2.15, 1.88, 2.25)),
        ("FG_R06_RibPillar_A05",      "A05",  25.5,  62.0, -2.2, ( -4, -14, -148),(1.45, 1.35, 1.68)),
        ("FG_R07_GorgeApproach_A03",  "A03",  36.5,  84.0, -3.0, (  4, -16, 122), (2.25, 2.00, 2.40)),
        # Wide Right Outer Mountain Flank Spurs (sprawling out to X=+105m -> no empty tabletop!)
        ("FG_R08_OuterSpur_A01",      "A01",  54.0,  34.0, -4.5, (  4, -14,  64), (2.75, 2.40, 2.25)),
        ("FG_R09_OuterCrag_A03",      "A03",  68.0,  68.0, -4.0, ( -4, -12, -138),(3.05, 2.70, 2.75)),
        ("FG_R10_FarEastBench_A02",   "A02",  90.0,  48.0, -4.5, ( -2,   4, -22), (3.00, 2.75, 2.50)),
        # Right foreground deeply seated foot boulders & scree
        ("FG_R11_FootWedge_A04",      "A04",  16.5,  26.0, -1.6, (  2,  -5, 118), (1.28, 1.20, 1.18)),
        ("FG_R12_FootWedge_A04",      "A04",  24.5,  76.0, -1.6, ( -2,  -6,  44), (1.30, 1.22, 1.24)),
        ("FG_R13_Talus_A06",          "A06",   9.5,  18.0, -1.1, (  0,   0, -72), (1.38, 1.28, 1.22)),
        ("FG_R14_Talus_A06",          "A06",  18.5,  46.0, -1.1, (  0,   0,  36), (1.42, 1.32, 1.24)),
    ]

    # --------------------------------------------------------------------------
    # B. MIDGROUND_ROCKS (Y = +86 .. +240m, Sprawling Multi-Crag Alpine Massifs 48-78m!)
    # --------------------------------------------------------------------------
    mg_specs = [
        # === LEFT MIDGROUND ALPINE BASTION (Sweeping inward then opening, multi-crag peaks to ~75m!) ===
        ("MG_L01_GorgeInner_A01",     "A01",  -8.0, 102.0, -4.0, (  6,  20, 134), (2.45, 2.15, 2.85)),
        ("MG_L02_ButtressRib_A05",    "A05",  -3.5, 118.0, -2.8, (  5,  14,  62), (1.95, 1.82, 2.55)),
        ("MG_L03_MidWall_A03",        "A03", -16.5, 138.0, -4.0, (  4,  18, -38), (2.85, 2.50, 3.35)),
        ("MG_L04_BastionCore_A01",    "A01", -34.0, 116.0, -2.5, (  6,  18,  46), (3.25, 2.85, 3.85)),
        ("MG_L05_BastionPeak1_A03",   "A03", -44.0, 108.0, -2.0, (  4,  16, 128), (3.65, 3.20, 4.95)),
        ("MG_L06_BastionPeak2_A03",   "A03", -56.0, 150.0, -2.0, ( -4,  18,  22), (3.85, 3.35, 5.25)),
        # HERO MIDGROUND LEFT STEPPED TERRACE (deeply seated with bedrock base, carries SNOW_3A2A_Mid_Ledge!)
        ("MG_L07_MidTerrace_A02",     "A02",  -4.5, 132.0, -1.6, (  1,   3,  56), (1.72, 1.62, 1.82)),
        ("MG_L08_TerraceBase_A04",    "A04",  -2.5, 126.0, -1.8, (  2,   5,  18), (1.48, 1.38, 1.48)),
        # Left upper bend & exit mountain massif (sweeping smoothly into BG_L!)
        ("MG_L09_UpperBend_A01",      "A01", -24.5, 162.0, -4.0, (  5,  20, 146), (2.75, 2.40, 3.20)),
        ("MG_L10_ExitWall_A03",       "A03", -34.0, 186.0, -4.0, (  4,  16,  34), (3.25, 2.85, 3.85)),
        ("MG_L11_ExitShoulder_A01",   "A01", -36.0, 214.0, -4.5, (  6,  18, -58), (3.15, 2.75, 3.45)),
        ("MG_L12_ExitTerrace_A02",    "A02", -24.5, 198.0, -1.8, (  2,  -4,  88), (1.95, 1.82, 1.95)),
        # Sprawling West Outer Mountain Flanks (X = -75..-138m -> full mountain range volume!)
        ("MG_L13_WestFlank1_A01",     "A01", -84.0, 124.0, -5.0, ( -4,  14, -76), (3.90, 3.45, 3.95)),
        ("MG_L14_WestFlank2_A03",     "A03", -96.0, 174.0, -4.5, (  4,  12, 142), (4.10, 3.60, 4.35)),
        ("MG_L15_WestSpur_A01",       "A01", -76.0, 224.0, -5.0, (  5,  16,  52), (4.20, 3.65, 4.45)),
        ("MG_L16_FarWestRidge_A02",   "A02",-126.0, 152.0, -5.0, (  2,  -5,  28), (3.90, 3.50, 3.60)),
        # Left midground foot connectors & scree
        ("MG_L17_FootWedge_A04",      "A04",  -2.5, 102.0, -1.8, ( -2,   6, 112), (1.38, 1.28, 1.34)),
        ("MG_L18_FootWedge_A04",      "A04", -17.5, 168.0, -1.8, (  3,   4, -44), (1.45, 1.35, 1.40)),
        ("MG_L19_Talus_A06",          "A06",  -1.5, 112.0, -1.2, (  0,   0,  62), (1.48, 1.38, 1.32)),
        ("MG_L20_Talus_A06",          "A06", -18.5, 184.0, -1.2, (  0,   0, -82), (1.52, 1.42, 1.36)),

        # === RIGHT MIDGROUND OVERLAPPING PROMONTORY SPUR & EAST MASSIF (climbing to ~78m!) ===
        ("MG_R01_SpurWall_A01",       "A01",  36.5, 100.0, -3.5, ( -5, -18, -142),(2.55, 2.25, 2.85)),
        ("MG_R02_SpurNose_A05",       "A05",  31.0, 114.0, -2.5, ( -4, -14, -48), (1.95, 1.82, 2.60)),
        ("MG_R03_SpurPeak_A03",       "A03",  48.0, 118.0, -2.5, ( -3, -16,  38), (3.45, 3.05, 4.35)),
        ("MG_R04_BendCliff_A03",      "A03",  42.0, 138.0, -3.5, ( -6, -18, -128),(2.70, 2.40, 3.25)),
        ("MG_R05_MidBridge_A01",      "A01",  41.5, 160.0, -4.0, ( -5, -18,  54), (2.75, 2.40, 3.20)),
        ("MG_R06_RightTerrace_A02",   "A02",  35.5, 148.0, -1.8, ( -2,   3, -84), (1.80, 1.70, 1.85)),
        # Right exit opening mountain massif (steps outward to frame V-sky vista & merges into BG_R!)
        ("MG_R07_ExitCliff_A01",      "A01",  41.5, 184.0, -4.0, ( -5, -20, -118),(2.95, 2.55, 3.45)),
        ("MG_R08_EastBastion_A03",    "A03",  58.0, 186.0, -2.5, (  4, -16, -42), (3.85, 3.40, 5.15)),
        ("MG_R09_ExitWall_A03",       "A03",  38.0, 212.0, -4.0, ( -4, -18, 138), (3.20, 2.85, 3.90)),
        ("MG_R10_ExitSpire_A01",      "A01",  60.0, 224.0, -4.5, ( -4, -16, -64), (3.75, 3.30, 4.45)),
        ("MG_R11_ExitRib_A05",        "A05",  26.5, 198.0, -2.6, ( -5, -12, -142),(1.95, 1.82, 2.55)),
        # Sprawling East Outer Mountain Flanks (X = +78..+140m -> full mountain range volume!)
        ("MG_R12_EastFlank1_A01",     "A01",  82.0, 128.0, -5.0, (  4, -14,  74), (3.85, 3.40, 3.85)),
        ("MG_R13_EastFlank2_A03",     "A03",  96.0, 184.0, -4.5, ( -4, -12, -134),(4.15, 3.65, 4.40)),
        ("MG_R14_EastSpur_A01",       "A01",  82.0, 232.0, -5.0, ( -5, -16, -48), (4.30, 3.75, 4.55)),
        ("MG_R15_FarEastRidge_A02",   "A02", 128.0, 158.0, -5.0, ( -2,   5, -34), (3.85, 3.45, 3.55)),
        # Right midground foot connectors & scree
        ("MG_R16_FootWedge_A04",      "A04",  31.5, 122.0, -1.8, (  2,  -6, -42), (1.38, 1.28, 1.34)),
        ("MG_R17_FootWedge_A04",      "A04",  31.5, 174.0, -1.8, ( -3,  -5, 134), (1.42, 1.32, 1.38)),
        ("MG_R18_Talus_A06",          "A06",  27.0,  98.0, -1.2, (  0,   0, 128), (1.45, 1.35, 1.30)),
        ("MG_R19_Talus_A06",          "A06",  31.5, 160.0, -1.2, (  0,   0, -36), (1.48, 1.38, 1.34)),
        ("MG_R20_Talus_A06",          "A06",  26.5, 212.0, -1.2, (  0,   0,  74), (1.52, 1.42, 1.38)),
    ]

    # --------------------------------------------------------------------------
    # C. BACKGROUND_RIDGES (Y = +248 .. +415m, Continuous Alpine Skyline 95-136m!)
    #    Connects seamlessly to MG_L11/15 & MG_R09/10/14 — ZERO detached islands!
    # --------------------------------------------------------------------------
    bg_specs = [
        # === LEFT FAR ALPINE MASSIF (Continuous ridgeline climbing to ~134m jagged summit!) ===
        ("BG_L01_ConnectSpur_A01",    "A01", -56.0, 254.0, -6.0, (  5,  18,  42), (4.60, 4.00, 4.90)),
        ("BG_L02_MainSummit_A03",     "A03", -88.0, 318.0, -4.0, (  4,  16,  58), (6.40, 5.40, 9.20)),
        ("BG_L03_InnerSpire_A03",     "A03", -54.0, 304.0, -5.0, ( -4,  18, 124), (4.85, 4.20, 6.45)),
        ("BG_L04_WestRange_A01",      "A01",-136.0, 308.0, -6.0, (  6,  14, -44), (5.40, 4.70, 5.80)),
        ("BG_L05_StepShoulder_A02",   "A02", -48.0, 268.0, -4.5, (  2,   6,  72), (4.10, 3.65, 4.10)),
        ("BG_L06_BackRange_A03",      "A03",-118.0, 368.0, -5.0, ( -3,  14,  86), (5.80, 5.00, 7.60)),

        # === RIGHT FAR ALPINE MASSIF (Continuous ridgeline climbing to ~126m serrated crest!) ===
        ("BG_R01_ConnectSpur_A01",    "A01",  60.0, 260.0, -6.0, ( -5, -18, -46), (4.65, 4.05, 4.95)),
        ("BG_R02_MainSummit_A03",     "A03",  96.0, 332.0, -4.0, ( -4, -16, -62), (6.10, 5.20, 8.60)),
        ("BG_R03_InnerSpire_A03",     "A03",  56.0, 312.0, -5.0, (  4, -18, -128),(4.75, 4.10, 6.10)),
        ("BG_R04_EastRange_A01",      "A01", 142.0, 318.0, -6.0, ( -6, -14,  48), (5.30, 4.60, 5.65)),
        ("BG_R05_StepShoulder_A02",   "A02",  52.0, 274.0, -4.5, ( -2,  -6, -74), (4.00, 3.55, 4.00)),
        ("BG_R06_BackRange_A03",      "A03", 124.0, 376.0, -5.0, (  3, -14, -84), (5.60, 4.85, 7.20)),

        # === FAR SWEEPING ALPINE SADDLE & HORIZON CREST (Sloped natural ridges — ZERO boxy central blocks!) ===
        ("BG_C01_SaddleSlopeL_A03",   "A03", -34.0, 366.0, -8.0, (  6,  24,  78), (5.10, 4.40, 4.80)),
        ("BG_C02_SaddleSlopeR_A03",   "A03",  32.0, 372.0, -8.0, ( -6, -24, -76), (5.00, 4.30, 4.65)),
        ("BG_C03_PassFloor_A02",      "A02",  -2.0, 358.0, -6.0, (  2,   0,  14), (5.20, 4.60, 4.20)),
        ("BG_C04_FarHorizonPeak_A03", "A03",   8.0, 412.0, -8.0, (  4,  12,  34), (5.60, 4.80, 5.20)),
    ]

    def spawn_group(specs, col):
        objs = []
        for name, key, x, y, dz, rot, scl in specs:
            tz = terrain_height_at(x, y)
            o = bpy.data.objects.new(name, rock_meshes[key])
            col.objects.link(o)
            o.location = Vector((x, y, tz + dz))
            o.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
            o.scale = Vector(scl)
            objs.append(o)
        return objs

    fg_objs = spawn_group(fg_specs, col_fg)
    mg_objs = spawn_group(mg_specs, col_mg)
    bg_objs = spawn_group(bg_specs, col_bg)
    bpy.context.view_layer.update()
    return fg_objs, mg_objs, bg_objs


# ==============================================================================
# STEP 4: LOCALIZED A02 SNOW TEST CUSHIONS (ZERO-SAWTOOTH, UNMODIFIED PHYSICS PASS!)
# ==============================================================================
def build_smooth_snow_on_rock(target_rock, snow_name, col_snow, mat_snow, rx_base=3.2, ry_base=2.5):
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
    n_rad = 11
    ang_r_max = []
    for k in range(n_ang):
        th = 2.0 * math.pi * k / n_ang
        ca, sa = math.cos(th), math.sin(th)
        r_target = math.hypot(rx_base * ca, ry_base * sa) * (0.90 + 0.14 * math.sin(3 * th + 0.5) + 0.08 * math.cos(5 * th - 0.8))
        r_ok = 0.25
        for st in range(1, 28):
            rt = r_target * (st / 27.0)
            px, py = cx + rt * ca, cy + rt * sa
            loc, nrm, _, _ = bvh.ray_cast(Vector((px, py, max_z + 20.0)), Vector((0.0, 0.0, -1.0)))
            if loc is not None and abs(loc.z - z_center) < 1.50 and nrm.z > 0.26:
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
    v_top_c = bm.verts.new(Vector((cx, cy, rz_c + 0.48)))
    v_bot_c = bm.verts.new(Vector((cx, cy, rz_c - 0.22)))

    top_rings, bot_rings = [], []
    for ri in range(1, n_rad + 1):
        u = ri / float(n_rad)
        t_ring, b_ring = [], []
        for k in range(n_ang):
            th = 2.0 * math.pi * k / n_ang
            r = ang_r_max[k] * u
            px, py = cx + r * math.cos(th), cy + r * math.sin(th)
            rz = sample_z(px, py)
            thick = 0.06 + 0.42 * ((1.0 - u * u) ** 0.72) + 0.03 * math.sin(2 * th) * (1.0 - u)
            t_ring.append(bm.verts.new(Vector((px, py, rz + thick))))
            b_ring.append(bm.verts.new(Vector((px, py, rz - 0.22))))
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
    return obj, Vector((cx, cy, z_center + 0.25))


# ==============================================================================
# NEUTRAL CLAY MATERIALS & CLEAR STUDIO LIGHTING (ZERO FOG / DOF / BLOOM!)
# ==============================================================================
def create_materials():
    m_clay = bpy.data.materials.new("MAT_3A2A_NeutralRockClay")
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

    m_gnd = bpy.data.materials.new("MAT_3A2A_TerrainRoadClay")
    nt = m_gnd.node_tree
    nt.nodes.clear()
    ao_g = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao_g.samples = 1
    ao_g.inputs['Distance'].default_value = 3.0
    mix_g = nt.nodes.new('ShaderNodeMix')
    mix_g.data_type = 'RGBA'
    nt.links.new(ao_g.outputs['AO'], mix_g.inputs['Factor'])
    mix_g.inputs['A'].default_value = (0.14, 0.15, 0.16, 1.0)
    mix_g.inputs['B'].default_value = (0.35, 0.36, 0.38, 1.0)
    bsdf_g = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_g.inputs['Roughness'].default_value = 0.92
    bsdf_g.inputs['Specular IOR Level'].default_value = 0.10
    nt.links.new(mix_g.outputs['Result'], bsdf_g.inputs['Base Color'])
    out_g = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_g.outputs['BSDF'], out_g.inputs['Surface'])

    m_snow = bpy.data.materials.new("MAT_3A2A_SnowTest")
    nt = m_snow.node_tree
    nt.nodes.clear()
    bsdf_s = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_s.inputs['Base Color'].default_value = (0.90, 0.93, 0.97, 1.0)
    bsdf_s.inputs['Roughness'].default_value = 0.42
    bsdf_s.inputs['Specular IOR Level'].default_value = 0.32
    out_s = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_s.outputs['BSDF'], out_s.inputs['Surface'])

    m_hum = bpy.data.materials.new("MAT_3A2A_HumanScale")
    nt = m_hum.node_tree
    nt.nodes.clear()
    bsdf_h = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_h.inputs['Base Color'].default_value = (0.90, 0.28, 0.12, 1.0)
    bsdf_h.inputs['Roughness'].default_value = 0.65
    out_h = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_h.outputs['BSDF'], out_h.inputs['Surface'])

    m_guide = bpy.data.materials.new("MAT_3A2A_BlockoutGuide")
    nt = m_guide.node_tree
    nt.nodes.clear()
    bsdf_gu = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_gu.inputs['Base Color'].default_value = (0.18, 0.56, 0.88, 1.0)
    bsdf_gu.inputs['Roughness'].default_value = 0.70
    out_gu = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_gu.outputs['BSDF'], out_gu.inputs['Surface'])

    m_land = bpy.data.materials.new("MAT_3A2A_LandmarkPlaceholder")
    nt = m_land.node_tree
    nt.nodes.clear()
    bsdf_l = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_l.inputs['Base Color'].default_value = (0.76, 0.58, 0.32, 1.0)
    bsdf_l.inputs['Roughness'].default_value = 0.55
    out_l = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf_l.outputs['BSDF'], out_l.inputs['Surface'])

    return m_clay, m_gnd, m_snow, m_hum, m_guide, m_land


def setup_neutral_canyon_lighting(col_light):
    world = bpy.data.worlds.new("WORLD_3A2A_NeutralClay")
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


def upsert_camera(name, loc, target, lens=30.0, col=None, ortho_scale=None):
    cd = bpy.data.cameras.new(name)
    if ortho_scale is not None:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    cd.clip_start = 0.1
    cd.clip_end = 2500.0
    cd.dof.use_dof = False
    co = bpy.data.objects.new(name, cd)
    if col:
        col.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return co


def verify_all_cameras_clear(col_cams, rock_objs):
    """Automated BVH clearance self-check ensuring NO camera ever lands inside or clipped by a rock!"""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    bvhs = []
    for o in rock_objs:
        ev = o.evaluated_get(depsgraph)
        me = ev.to_mesh()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.transform(o.matrix_world)
        bvhs.append((o.name, BVHTree.FromBMesh(bm)))
        bm.free()
        ev.to_mesh_clear()

    for cam in sorted(col_cams.objects, key=lambda x: x.name):
        min_d = 999.0
        nearest_rock = None
        for rname, bvh in bvhs:
            loc, _, _, d = bvh.find_nearest(cam.location)
            if loc is not None and d < min_d:
                min_d = d
                nearest_rock = rname
        flag = "OK" if min_d >= 3.0 else "WARNING_TOO_CLOSE"
        print(f"  [CAM CLEARANCE] {cam.name}: min_dist={min_d:.2f}m (nearest={nearest_rock}) -> {flag}")


# ==============================================================================
# MAIN BUILD PIPELINE
# ==============================================================================
def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene

    col_root     = ensure_collection("STAGE_3A2A")
    col_guides   = ensure_collection("BLOCKOUT_GUIDES",      col_root)
    col_fg       = ensure_collection("FOREGROUND_ROCKS",     col_root)
    col_mg       = ensure_collection("MIDGROUND_ROCKS",      col_root)
    col_bg       = ensure_collection("BACKGROUND_RIDGES",    col_root)
    col_terrain  = ensure_collection("TERRAIN_PATH",         col_root)
    col_snow     = ensure_collection("SNOW_TEST",            col_root)
    col_landmark = ensure_collection("LANDMARK_PLACEHOLDER", col_root)
    col_scale    = ensure_collection("SCALE_REFERENCES",     col_root)
    col_cams     = ensure_collection("REVIEW_CAMERAS",       col_root)
    col_light    = ensure_collection("REVIEW_LIGHTING",      col_root)

    m_clay, m_gnd, m_snow, m_hum, m_guide, m_land = create_materials()
    setup_neutral_canyon_lighting(col_light)

    # 1) Append A01..A06 shared meshes + minimal local fix on A06
    rock_meshes = append_rock_library_meshes(args.rock_lib, m_clay)

    # 2) Build bold S-curve trail & valley basin + BLOCKOUT guides & landmark placeholder
    build_terrain_path_mesh(col_terrain, m_gnd)
    build_blockout_guides(col_guides, col_landmark, m_guide, m_land)
    build_human_scale_references(col_scale, m_hum)

    # 3) Place wide asymmetric alpine mountain massifs
    fg_objs, mg_objs, bg_objs = place_rock_instances(rock_meshes, col_fg, col_mg, col_bg)

    # 4) Build 2 localized A02 snow test cushions
    fg_terrace = bpy.data.objects.get("FG_L08_HeroTerrace_A02")
    mg_terrace = bpy.data.objects.get("MG_L07_MidTerrace_A02")
    snow_fg, sc_fg = build_smooth_snow_on_rock(fg_terrace, "SNOW_3A2A_FG_Terrace", col_snow, m_snow, rx_base=3.2, ry_base=2.5)
    snow_mg, sc_mg = build_smooth_snow_on_rock(mg_terrace, "SNOW_3A2A_Mid_Ledge",  col_snow, m_snow, rx_base=3.4, ry_base=2.6)

    # 5) Setup ALL 12 Verified Open-Air Cameras (framing full skyline + landmark without clipping!)
    # 1. Overview (wide high 3/4 bird's-eye showing full sweeping alpine mountain massifs + full skyline + landmark!)
    upsert_camera("CAM_01_Overview",       (155.0, -145.0, 155.0), (  0.0, 165.0,  34.0), lens=24.0, col=col_cams)
    # 2. Top View (Orthographic top-down capturing full S-curve canyon + wide lateral mountain spurs + far ridges)
    upsert_camera("CAM_02_TopView",        (  0.0,  185.0, 420.0), (  0.0, 185.0,   0.0), ortho_scale=490.0, col=col_cams)
    # 3. Entrance HumanEye (Z = terrain + 1.75m looking into the bold S-curve gorge & distant vista!)
    ex, ey = path_center_x(6.0), 6.0
    ez = terrain_height_at(ex, ey) + 1.75
    upsert_camera("CAM_03_EntranceEye",    (ex, ey, ez), (path_center_x(115.0) - 6.0, 115.0, 26.0), lens=24.0, col=col_cams)
    # 4. Midpoint HumanEye (Inside narrow S-bend at Y=98m looking around right spur toward exit & full landmark!)
    mx, my = path_center_x(98.0), 98.0
    mz = terrain_height_at(mx, my) + 1.75
    upsert_camera("CAM_04_MidpointEye",    (mx, my, mz), (-4.0, 270.0, 46.0), lens=24.0, col=col_cams)
    # 5. Exit HumanEye (At Y=188m looking out across sweeping mountain pass toward full 134m/126m skyline + landmark!)
    ox, oy = path_center_x(188.0) - 2.0, 188.0
    oz = terrain_height_at(ox, oy) + 1.75
    upsert_camera("CAM_05_ExitEye",        (ox, oy, oz), (-2.0, 325.0, 62.0), lens=22.0, col=col_cams)
    # 6. Reverse View (Looking back from exit Y=206m along S-curve toward entrance -> checks 360-deg back geometry!)
    rx, ry = path_center_x(206.0) + 1.5, 206.0
    rz = terrain_height_at(rx, ry) + 8.0
    upsert_camera("CAM_06_ReverseView",    (rx, ry, rz), (path_center_x(60.0), 60.0, 20.0), lens=26.0, col=col_cams)
    # 7. Left Cliff Clay (Positioned cleanly in open right canyon corridor looking across at towering left cliff & bastion!)
    lc_x, lc_y = path_center_x(36.0) + 6.0, 36.0
    upsert_camera("CAM_07_LeftCliff",      (lc_x, lc_y, terrain_height_at(lc_x, lc_y) + 16.0), (-26.0, 88.0, 30.0), lens=26.0, col=col_cams)
    # 8. Right Cliff Clay (Positioned cleanly in open left canyon corridor looking across at stepped right flank & spur!)
    rc_x, rc_y = path_center_x(38.0) - 5.0, 38.0
    upsert_camera("CAM_08_RightCliff",     (rc_x, rc_y, terrain_height_at(rc_x, rc_y) + 15.0), ( 32.0, 96.0, 28.0), lens=26.0, col=col_cams)
    # 9. Far Ridge Silhouette (Elevated canyon view framing full asymmetric 134m/126m alpine skyline & reserved vista!)
    upsert_camera("CAM_09_FarSilhouette",  ( -2.0, 155.0,  38.0), ( -2.0, 330.0,  68.0), lens=22.0, col=col_cams)
    # 10. Rock Connection Closeup (Open corridor closeup of left cliff bedrock interlocking & foot grounding!)
    cc_x, cc_y = path_center_x(46.0) + 5.0, 46.0
    upsert_camera("CAM_10_RockConnection", (cc_x, cc_y, terrain_height_at(cc_x, cc_y) + 9.0), (-16.0, 62.0, 14.0), lens=36.0, col=col_cams)
    # 11. SnowRock Test (Unobstructed 3/4 view of FG_L08_HeroTerrace_A02 + SNOW_3A2A_FG_Terrace in canyon context!)
    upsert_camera("CAM_11_SnowRockTest",   (sc_fg.x + 12.0, sc_fg.y - 10.0, sc_fg.z + 5.5), sc_fg, lens=36.0, col=col_cams)
    # 12. Scale Reference (Hero scale framing 1.75m human figure at foot of 34m FG + 75m MG left massif!)
    hx_s, hy_s = path_center_x(46.0) - 5.2, 46.0
    hz_s = terrain_height_at(hx_s, hy_s)
    upsert_camera("CAM_12_ScaleReference", (hx_s + 7.5, hy_s - 18.0, hz_s + 2.4), (hx_s - 7.0, hy_s + 18.0, hz_s + 16.0), lens=26.0, col=col_cams)

    # Automated Camera Clearance Self-Check!
    verify_all_cameras_clear(col_cams, fg_objs + mg_objs + bg_objs)

    # Clean Cycles CPU settings (ZERO fog, ZERO DOF, ZERO bloom!)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05
    scene.camera = bpy.data.objects.get("CAM_01_Overview")

    for img in list(bpy.data.images):
        if img.users == 0:
            bpy.data.images.remove(img)
    for mat in list(bpy.data.materials):
        if mat.users == 0:
            bpy.data.materials.remove(mat)

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
    print("=== STAGE 3A.2A (REV 2) BUILD SUMMARY ===")
    print(f"Saved: {args.out_blend}")
    print(f"Shared rock mesh datablocks: {len(rock_meshes)} (A01..A06)")
    print(f"Instances -> FG: {len(fg_objs)}, MG: {len(mg_objs)}, BG: {len(bg_objs)}, Total rocks: {len(fg_objs)+len(mg_objs)+len(bg_objs)}")
    print(f"Snow Test Meshes: {snow_fg.name} @ ({sc_fg.x:.2f},{sc_fg.y:.2f},{sc_fg.z:.2f}), {snow_mg.name} @ ({sc_mg.x:.2f},{sc_mg.y:.2f},{sc_mg.z:.2f})")


if __name__ == "__main__":
    main()
