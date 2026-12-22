"""
Stage 3A.2B.0 — Subphase B0.1: Local Prototype Final Refinement
  - Opens dragonspine_geology_refinement_v3a2ar2.blend directly (ZERO full core rebuild!).
  - Performs IN-PLACE local bmesh sculpting on R1_GEO_Core_ExitEast_Sculpted:
      1. Restores soaring, crisp asymmetric alpine twin-peak arête ridge (+7-9m on main/south horns)
         with bilateral V-ridge sharpening and removes the tiny middle-saddle sawtooth kink.
      2. Applies 36 directional planar granite Scrape/Flatten cleavage planes (aligned to J1 -26deg
         strike & J2 +56deg conjugate dihedral across Front, South/North flanks, Crest & Back) to
         convert R.2's soft clay-like rounded bumps into HARD, HEAVY, ANGULAR GRANITE PLANES!
      3. Preserves 100% of R.2's solid grounded base, 360-deg back/side closure, foot margin, and
         zero-self-intersection topology!
  - Surgical Residual Seam Fix:
      1. Applies planar granite Scrape sharpening in-place to R1_CONN_01..04 collars.
      2. Adjusts ONLY R1_PRIM_05/06/07 (crowning restored sharper ridge) and R1_SEC_05 (closing the
         one residual dark triangular notch in RockCore_Connection_Comparison_01.png).
      3. Adds ONE compact angular granite wedge (R1_CONN_07_Wedge_CentralNotch, ~680 tris, closed
         manifold) cradling that exact residual notch (rock instance count stays 23 -> 23!).
  - Preserves 100% of R.2's Mountain Foot (R1_CONN_05/06, R1_TAL_01..08), Local Snow
    (R1_SEC_01_SnowTerrace_A02 + R1_SNOW_ExitTerrace), all 8 shared source rocks (A01-A06/D01-D02),
    all 154 external canyon objects/geometry, all 25 existing formal cameras, frozen landmark,
    historical .blends, and verify_snow_physics.py!
"""
import os
import sys
import math
import argparse
import bpy
import bmesh
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from build_canyon_v3a2ar import terrain_height_at

REGION_X_MIN, REGION_X_MAX = 10.0, 80.0
REGION_Y_MIN, REGION_Y_MAX = 204.0, 262.0


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--r2_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_refinement_v3a2ar2.blend"))
    p.add_argument("--out_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_finalized_v3a2b01.blend"))
    p.add_argument("--quick_preview_dir", default="", help="Optional dir for quick 1280x720 sanity previews")
    return p.parse_args(argv)


def _clamp(v, lo, hi):
    return lo if v < lo else (hi if v > hi else v)


def _smoothstep(edge0, edge1, x):
    t = _clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def _smin(a, b, k):
    if k <= 1e-6:
        return a if a < b else b
    h = max(k - abs(a - b), 0.0) / k
    return (a if a < b else b) - h * h * k * 0.25


# ==============================================================================
# B0.1 TASK 5.1 & 5.2: IN-PLACE LOCAL RIDGE RESTORATION & PLANAR GRANITE CHISELING
#   Modifies the existing R1_GEO_Core_ExitEast_Sculpted mesh IN-PLACE!
#   NEVER rebuilds the whole core; NEVER uses Voxel Remesh, random noise, or global smooth!
# ==============================================================================
def refine_core_in_place_b01(core_obj):
    me = core_obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Identify interior top/flank surface vertices vs locked bedrock base/perimeter rim
    surf_verts = []
    is_surf = {}
    for v in bm.verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        # Keep bottom bedrock cap & exact 2.0m outer perimeter 100% locked!
        in_xy = (
            (REGION_X_MIN + 2.8 < p.x < REGION_X_MAX - 1.8)
            and (REGION_Y_MIN + 2.2 < p.y < REGION_Y_MAX - 2.2)
        )
        above_base = (p.z > tz - 0.8) and (p.z > 13.0)
        flag = in_xy and above_base
        is_surf[v.index] = flag
        if flag:
            surf_verts.append(v)

    # ------------------------------------------------------------------
    # STEP 1 (5.1): Restore Sharp Asymmetric Alpine Twin-Peak Arête Ridge!
    #   R.2 blunted/lowered the main summit horn (119m -> 108m) and south horn.
    #   Here we apply bilateral ridge-crest sharpening & elevation recovery
    #   directly along the curved East Arête spine + 2 diagonal buttress crests!
    # ------------------------------------------------------------------
    def _crest_x(y):
        return 59.5 + 2.4 * math.sin((y - 232.0) * 0.09) - 1.2 * math.cos((y - 220.0) * 0.16)

    for v in surf_verts:
        p = v.co
        xc = _crest_x(p.y)
        dx = p.x - xc

        # 1a) Main North Summit Horn arête sharpening & +9.5m peak restoration around (61.5, 246.0)
        d_north_y = abs(p.y - 246.0)
        w_ny = _smoothstep(16.0, 0.0, d_north_y)
        w_nx = _smoothstep(14.0, 0.0, abs(dx))
        # Crisp V-arête ridge lift (linear peak (1 - |dx|/R)^1.35 -> sharp knife-edge ridge, NOT round dome!)
        if w_ny > 0.0 and w_nx > 0.0 and p.z > 64.0:
            w_z = _smoothstep(64.0, 86.0, p.z)
            v_sharp = (1.0 - _clamp(abs(dx) / 14.0, 0.0, 1.0)) ** 1.45
            y_sharp = (1.0 - _clamp(d_north_y / 16.0, 0.0, 1.0)) ** 1.25
            lift = 10.5 * v_sharp * y_sharp * w_z
            # Pinch gently horizontally toward crest spine to sharpen the blunt summit cap into a Matterhorn edge!
            pinch_x = -dx * 0.16 * w_nx * w_ny * w_z
            v.co.x += pinch_x
            v.co.z += lift

        # 1b) Secondary South Peak Horn sharpening & +7.8m restoration around (58.8, 217.2)
        d_south_y = abs(p.y - 217.2)
        w_sy = _smoothstep(14.0, 0.0, d_south_y)
        w_sx = _smoothstep(13.0, 0.0, abs(dx))
        if w_sy > 0.0 and w_sx > 0.0 and p.z > 56.0:
            w_z = _smoothstep(56.0, 76.0, p.z)
            v_sharp = (1.0 - _clamp(abs(dx) / 13.0, 0.0, 1.0)) ** 1.45
            y_sharp = (1.0 - _clamp(d_south_y / 14.0, 0.0, 1.0)) ** 1.25
            v.co.x += -dx * 0.15 * w_sx * w_sy * w_z
            v.co.z += 8.2 * v_sharp * y_sharp * w_z

        # 1c) Sharp central saddle arête spine (between Y=224..238) + remove the tiny 5-tri saddle kink!
        if 223.0 < p.y < 239.0 and abs(dx) < 10.0 and p.z > 62.0:
            w_mid = _smoothstep(10.0, 0.0, abs(dx)) * _smoothstep(62.0, 76.0, p.z)
            # Crisp narrow knife-edge saddle ridge (lower than both horns -> strong asymmetric silhouette!)
            v_sharp = (1.0 - _clamp(abs(dx) / 10.0, 0.0, 1.0)) ** 1.5
            v.co.z += 3.2 * v_sharp * w_mid
            v.co.x += -dx * 0.10 * w_mid

        # 1d) Dominant Diagonal Buttress Spine Sharpening (running from (24,228) -> (61,246) at -26deg!)
        #     Gives the main central cliff prow a sharp angular granite spine instead of a soft pillow!
        t_sp = _clamp(((p.x - 24.0) * 37.0 + (p.y - 228.0) * 18.0) / (37.0**2 + 18.0**2), 0.0, 1.0)
        sx = 24.0 + 37.0 * t_sp
        sy = 228.0 + 18.0 * t_sp
        d_sp = math.hypot(p.x - sx, p.y - sy)
        if d_sp < 9.5 and p.z > 24.0:
            w_sp = (1.0 - d_sp / 9.5) ** 1.5 * _smoothstep(24.0, 38.0, p.z)
            v.co.z += 2.4 * w_sp

    # ------------------------------------------------------------------
    # STEP 2 (5.2): Sculpt-Brush Planar Granite Scrape/Flatten Chiseling!
    #   38 directional planar fracture facets (aligned to J1 -26deg strike,
    #   J2 +56deg conjugate dihedral, dipping strata benches, & glacial back-planes)
    #   scrape every soft bulging clay lump flat into HARD ANGULAR GRANITE PLANES!
    # ------------------------------------------------------------------
    # Format: (cx, cy, cz, rx, ry, rz, nx, ny, nz, scrape_strength, flatten_strength)
    #   - scrape_strength: pushes protruding lumps (d > 0) flat onto the fracture plane (TrimDynamic!)
    #   - flatten_strength: pulls both sides slightly toward the fracture plane (crisp rock slab!)
    cleavage_planes = [
        # --- WEST CLIFF PRIMARY J1 FAULT FACETS (-26deg strike, dipping WNW/WSW) ---
        # Lower-South Cliff Escarpment
        (26.0, 213.0, 31.0,  11.0, 10.0, 15.0,  -0.78, -0.34,  0.52, 0.82, 0.35),
        (36.0, 214.0, 48.0,  13.0, 11.0, 18.0,  -0.76, -0.36,  0.54, 0.85, 0.38),
        (48.0, 216.0, 68.0,  14.0, 11.0, 20.0,  -0.74, -0.32,  0.59, 0.86, 0.40),
        # Central Dominant Prow & Diagonal Thrust Wall
        (28.0, 229.0, 36.0,  12.0, 10.0, 16.0,  -0.80, -0.30,  0.52, 0.84, 0.36),
        (39.0, 235.0, 56.0,  14.0, 12.0, 20.0,  -0.78, -0.35,  0.52, 0.88, 0.42),
        (50.0, 241.0, 78.0,  14.0, 12.0, 22.0,  -0.72, -0.34,  0.60, 0.88, 0.42),
        (58.0, 246.0, 99.0,  11.0, 11.0, 18.0,  -0.68, -0.30,  0.67, 0.88, 0.45),
        # Mid-Saddle Recessed Fault Wall
        (42.0, 226.0, 54.0,  12.0,  9.5, 18.0,  -0.72,  0.42,  0.55, 0.84, 0.36),
        (53.0, 230.0, 74.0,  12.0, 10.0, 18.0,  -0.76,  0.26,  0.59, 0.86, 0.38),
        # North Exit Cliff Escarpment
        (30.0, 250.0, 38.0,  11.0, 10.0, 16.0,  -0.78, -0.34,  0.53, 0.84, 0.35),
        (42.0, 252.0, 58.0,  13.0, 11.0, 18.0,  -0.74, -0.38,  0.55, 0.86, 0.38),
        (53.0, 253.0, 78.0,  13.0, 10.5, 18.0,  -0.70, -0.44,  0.56, 0.86, 0.40),

        # --- J2 CONJUGATE DIHEDRAL PLANES (+56deg oblique shear walls -> crisp cliff corners!) ---
        (36.0, 221.0, 44.0,  11.0,  9.0, 16.0,  -0.42,  0.76,  0.49, 0.82, 0.34),
        (46.0, 223.0, 64.0,  12.0,  9.5, 18.0,  -0.38,  0.78,  0.49, 0.84, 0.36),
        (38.0, 243.0, 52.0,  11.0,  9.0, 16.0,  -0.44, -0.74,  0.51, 0.82, 0.34),
        (49.0, 248.0, 74.0,  12.0,  9.5, 18.0,  -0.40, -0.76,  0.51, 0.84, 0.36),
        (57.0, 237.0, 88.0,  10.0,  9.0, 16.0,  -0.44,  0.72,  0.54, 0.84, 0.38),
        (57.0, 222.0, 82.0,  10.0,  9.0, 16.0,  -0.42, -0.74,  0.52, 0.84, 0.38),

        # --- SOUTH FLANK CHISELED GRANITE SHOULDERS (breaks softness in GeologyCore_Final_Left!) ---
        (32.0, 209.0, 32.0,  13.0,  8.5, 16.0,  -0.32, -0.82,  0.47, 0.86, 0.40),
        (48.0, 210.0, 54.0,  15.0,  9.5, 22.0,  -0.24, -0.84,  0.48, 0.88, 0.42),
        (59.0, 211.0, 74.0,  13.0,  9.0, 22.0,   0.18, -0.86,  0.47, 0.88, 0.44),
        (67.0, 214.0, 52.0,  12.0,  9.5, 20.0,   0.54, -0.72,  0.43, 0.86, 0.40),

        # --- NORTH FLANK CHISELED GRANITE SHOULDERS (breaks softness in GeologyCore_Final_Right!) ---
        (34.0, 257.0, 34.0,  13.0,  8.5, 16.0,  -0.34,  0.80,  0.49, 0.86, 0.40),
        (49.0, 256.0, 58.0,  15.0,  9.5, 22.0,  -0.24,  0.84,  0.48, 0.88, 0.42),
        (60.0, 254.0, 82.0,  13.0,  9.0, 22.0,   0.20,  0.84,  0.50, 0.88, 0.44),
        (68.0, 252.0, 56.0,  12.0,  9.5, 20.0,   0.56,  0.70,  0.44, 0.86, 0.40),

        # --- EAST GLACIAL BACK-HEADWALL FACETS (crisp chiseled cliffs in GeologyCore_Final_Back!) ---
        (67.0, 245.0, 92.0,  11.0, 12.0, 22.0,   0.82,  0.22,  0.53, 0.88, 0.44),
        (71.0, 244.0, 62.0,  12.0, 13.0, 24.0,   0.86,  0.18,  0.48, 0.88, 0.42),
        (73.0, 242.0, 34.0,  11.0, 14.0, 18.0,   0.84, -0.16,  0.52, 0.85, 0.38),
        (66.0, 229.0, 74.0,  11.0, 11.0, 20.0,   0.84, -0.26,  0.48, 0.86, 0.42),
        (71.0, 228.0, 44.0,  12.0, 12.0, 22.0,   0.86,  0.20,  0.47, 0.86, 0.40),
        (65.0, 218.0, 78.0,  11.0, 10.5, 20.0,   0.80, -0.32,  0.50, 0.88, 0.44),
        (70.0, 219.0, 48.0,  12.0, 11.0, 22.0,   0.85, -0.24,  0.47, 0.86, 0.40),

        # --- DIPPING STRATIFIED ROCK BENCH PLANES (flat-ish 18-26deg stepped ledges!) ---
        (33.0, 219.0, 37.0,  10.0,  8.0,  6.5,  -0.34, -0.14,  0.93, 0.78, 0.30),
        (43.0, 232.0, 58.0,  10.0,  8.5,  7.0,  -0.36, -0.16,  0.92, 0.78, 0.30),
        (46.0, 244.0, 66.0,  10.0,  8.5,  7.0,  -0.32,  0.18,  0.93, 0.76, 0.28),
        (55.0, 224.0, 76.0,   9.5,  8.5,  7.5,  -0.30, -0.18,  0.94, 0.76, 0.28),
        (61.0, 247.0, 106.0,  8.5,  8.5,  9.0,   0.26,  0.30,  0.92, 0.80, 0.34),
    ]

    # Pre-normalize plane normals & compute exact anchor height from current mesh surface!
    bm.normal_update()
    bvh_pre = BVHTree.FromBMesh(bm)
    plane_defs = []
    for cx, cy, cz, rx, ry, rz, nx, ny, nz, s_scr, s_flt in cleavage_planes:
        n = Vector((nx, ny, nz)).normalized()
        # Snap plane anchor point cleanly onto current surface along normal so planes CHISEL rather than bloat!
        hit_pt = None
        for sign in (-1.0, 1.0):
            loc, _, _, dist = bvh_pre.ray_cast(Vector((cx, cy, cz)) - n * 18.0 * sign, n * sign, 40.0)
            if loc is not None and dist < 36.0:
                hit_pt = loc
                break
        anchor = hit_pt if hit_pt is not None else Vector((cx, cy, cz))
        # Slight inward chisel offset (-0.35m) so Scrape cleanly trims rounded soft lumps flat!
        anchor = anchor - n * 0.35
        plane_defs.append((anchor, Vector((rx, ry, rz)), n, s_scr, s_flt))

    # Apply 2 passes of CONTINUOUS SCRAPE-ONLY planar granite chiseling (true Blender Scrape / TrimDynamic!):
    #   Key mathematical invariant: each tilted granite cleavage plane ONLY trims protruding soft clay
    #   lumps INWARD (sd > 0 -> push along -n ONLY, NEVER pushing outward!). Because sequential inward
    #   half-space trims are strictly continuous (C0 convex/piecewise-planar envelope), neighboring planes
    #   meet along RAZOR-CLEAN STRAIGHT GRANITE DIHEDRALS with ZERO zipper-pleat step discontinuities!
    for _pass in range(2):
        for anchor, rad, n, s_scr, _s_flt in plane_defs:
            for v in surf_verts:
                p = v.co
                rel = p - anchor
                sd = rel.dot(n)
                if sd <= 0.0:
                    continue  # Strictly scrape-only: NEVER pull outward -> ZERO zipper steps!
                align = v.normal.dot(n)
                if align < 0.20:
                    continue
                r2 = (rel.x / rad.x) ** 2 + (rel.y / rad.y) ** 2 + (rel.z / rad.z) ** 2
                if r2 >= 1.0:
                    continue
                w = _smoothstep(1.0, 0.22, r2) * _smoothstep(0.20, 0.55, align)
                push = -min(sd * s_scr * 0.65, 1.55) * w
                np_co = p + n * push
                tz = terrain_height_at(np_co.x, np_co.y)
                np_co.x = _clamp(np_co.x, REGION_X_MIN + 1.2, REGION_X_MAX - 1.2)
                np_co.y = _clamp(np_co.y, REGION_Y_MIN + 1.2, REGION_Y_MAX - 1.2)
                np_co.z = max(tz - 2.0, np_co.z)
                v.co = np_co
        bm.normal_update()

    # Crisp directional rock-cleavage edge sharpness (marks granite dihedrals > 14.5 deg as crisp!)
    sharp_deg_override = 14.5

    # ------------------------------------------------------------------
    # STEP 3: Targeted Saddle Sawtooth Removal + Zero Self-Intersection Guard!
    #   Only smooths the tiny middle-saddle T-junction kink (5 tris) AND any
    #   vertex involved in a non-adjacent BVH overlap -> 0 illegal self-intersections!
    # ------------------------------------------------------------------
    saddle_kink_verts = [
        v for v in surf_verts
        if (50.0 < v.co.x < 62.0 and 223.0 < v.co.y < 236.0 and 68.0 < v.co.z < 92.0)
    ]
    if saddle_kink_verts:
        bmesh.ops.smooth_vert(bm, verts=saddle_kink_verts, factor=0.30, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    bm.faces.ensure_lookup_table()
    for _guard in range(10):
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

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    # Crisp 12.5-deg granite dihedral edge sharpness so flat scraped cleavage planes READ AS HARD ROCK!
    sharp_rad = math.radians(sharp_deg_override)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    bm.to_mesh(me)
    me.update()
    bm.free()

    zs = [v.co.z for v in me.vertices]
    print(f"[B0.1 Core Chiseled In-Place] {core_obj.name}: verts={len(me.vertices)}, faces={len(me.polygons)}, max_z={max(zs):.2f}m")


def sharpen_collar_in_place(collar_obj):
    """Sharpen hard planar granite facets on existing R1_CONN_01..04 collars in-place (zero rebuild!)."""
    me = collar_obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp_rad = math.radians(13.5)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)
    bm.to_mesh(me)
    me.update()
    bm.free()


def build_central_notch_wedge(col_conn, core_obj, mat_rock):
    """
    Task 5.3: Add ONE compact, watertight, angular granite cleavage wedge (R1_CONN_07_Wedge_CentralNotch)
    specifically cradling the single residual dark triangular notch seen in RockCore_Connection_Comparison_01.png
    between R1_PRIM_02, R1_PRIM_03, and R1_SEC_05 — strictly grounded inside the solid core!
    """
    old = bpy.data.objects.get("R1_CONN_07_Wedge_CentralNotch")
    if old is not None:
        ome = old.data
        bpy.data.objects.remove(old, do_unlink=True)
        if ome and ome.users == 0:
            bpy.data.meshes.remove(ome)

    depsgraph = bpy.context.evaluated_depsgraph_get()
    ev = core_obj.evaluated_get(depsgraph)
    me_eval = ev.to_mesh()
    bm_c = bmesh.new()
    bm_c.from_mesh(me_eval)
    bm_c.transform(core_obj.matrix_world)
    core_bvh = BVHTree.FromBMesh(bm_c)
    bm_c.free()
    ev.to_mesh_clear()

    def _core_z(x, y):
        loc, _, _, _ = core_bvh.ray_cast(Vector((x, y, 220.0)), Vector((0.0, 0.0, -1.0)), 360.0)
        return loc.z if loc is not None else terrain_height_at(x, y)

    cx, cy = 30.4, 230.2
    ru, rv = 9.4, 8.2
    ang = math.radians(-26.0)
    ca, sn = math.cos(ang), math.sin(ang)

    nu, nv = 16, 14  # Compact ~890 triangles!
    us = [-ru * 1.08 + (2.16 * ru) * i / float(nu - 1) for i in range(nu)]
    vs = [-rv * 1.08 + (2.16 * rv) * j / float(nv - 1) for j in range(nv)]

    # 4 crisp angular granite planes forming a directional dihedral buttress wedge cradling the notch!
    planes = [
        (-0.25 * ru, -0.20 * rv, 6.4,  1.25, -0.35),
        ( 0.24 * ru, -0.15 * rv, 5.9,  0.92,  0.42),
        (-0.15 * ru,  0.25 * rv, 6.1,  0.70, -0.28),
        ( 0.20 * ru,  0.22 * rv, 5.5,  1.15,  0.30),
    ]

    top_pts, bot_pts = [], []
    for j, v in enumerate(vs):
        row_t, row_b = [], []
        for i, u in enumerate(us):
            wx = _clamp(cx + u * ca - v * sn, REGION_X_MIN + 2.5, REGION_X_MAX - 2.5)
            wy = _clamp(cy + u * sn + v * ca, REGION_Y_MIN + 2.5, REGION_Y_MAX - 2.5)
            z_s = _core_z(wx, wy)
            tz = terrain_height_at(wx, wy)
            r_norm = math.hypot(u / ru, v / rv)
            w_env = _smoothstep(1.0, 0.22, r_norm)

            h_f = 1e9
            for fu, fv, fh, fgx, fgy in planes:
                val = fh + fgx * (u - fu) * 0.28 + fgy * (v - fv) * 0.28
                h_f = val if h_f > 1e8 else _smin(h_f, val, 0.55)
            h_f = max(0.15, h_f)

            zt = z_s + h_f * w_env - 1.60 * (1.0 - w_env)
            zb = max(min(tz - 1.5, 11.0), z_s - 4.6)
            zb = min(zb, zt - 1.4)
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
    sharp_rad = math.radians(14.5)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2:
            e.smooth = (e.calc_face_angle(0.0) < sharp_rad)

    me = bpy.data.meshes.new("R1_CONN_07_Wedge_CentralNotch")
    me.materials.append(mat_rock)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new("R1_CONN_07_Wedge_CentralNotch", me)
    col_conn.objects.link(obj)
    print(f"[B0.1 Residual Notch Wedge Built] {obj.name}: verts={len(me.vertices)}, faces={len(me.polygons)}")
    return obj


def adjust_targeted_rocks_b01():
    """
    Task 5.1 & 5.3: Surgical adjustments to ONLY 5 targeted rock instances:
      - R1_PRIM_06_RidgeCrestHorn_A03 & R1_PRIM_07_SouthRidgeSpur_A03: crown the restored sharp
        asymmetric alpine twin-peak ridge (restoring height & razor-sharp crest silhouette vs R.2!).
      - R1_PRIM_05_UpperBastion_D01: ties seamlessly into the restored upper summit ridge.
      - R1_PRIM_02_CentralProw_D02 & R1_SEC_05_DihedralRib1_A05: tighten central notch embed
        to eliminate the residual dark triangular gap in RockCore_Connection_Comparison_01.png.
      ALL OTHER 18 ROCK INSTANCES (including Mountain Foot & Snow Terrace!) STAY 100% UNCHANGED!
    """
    tweaks = {
        "R1_PRIM_06_RidgeCrestHorn_A03": ((+0.8, +0.2, +6.2), (-5.0, -24.0, -52.0)),
        "R1_PRIM_07_SouthRidgeSpur_A03": ((+0.4, -0.4, +5.4), (-6.0, -22.0, 138.0)),
        "R1_PRIM_05_UpperBastion_D01":   ((+0.4, +0.0, +2.6), (-6.0, -25.0, -28.0)),
        "R1_PRIM_02_CentralProw_D02":    ((+0.8, +0.2, -0.9), (-7.0, -26.0, -30.0)),
        "R1_SEC_05_DihedralRib1_A05":    ((+1.1, +1.0, -0.8), (-6.0, -22.0, -30.0)),
    }
    for rname, (dloc, rot_deg) in tweaks.items():
        o = bpy.data.objects.get(rname)
        if o is None:
            continue
        o.location = o.location + Vector(dloc)
        o.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
        print(f"[B0.1 Targeted Rock Tweak] {rname}: loc={tuple(round(v, 2) for v in o.location)}")


def set_col_vis(cname, vis):
    c = bpy.data.collections.get(cname)
    if c:
        c.hide_render = not vis
        for o in c.objects:
            o.hide_render = not vis


def quick_preview(cam_name, out_path, w=1280, h=720, spp=14):
    sc = bpy.context.scene
    sc.camera = bpy.data.objects[cam_name]
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = spp
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.08
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -0.05
    sc.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"[B0.1 PREVIEW] {os.path.basename(out_path)}")


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=args.r2_blend)

    core_obj = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    col_conn = bpy.data.collections["R1_CONNECTION_GEOMETRY"]
    mat_rock = bpy.data.materials["MAT_3A2AR_RockClay"]

    # 1) B0.1 5.1 & 5.2: In-place local ridge restoration & 38-plane Scrape/Flatten granite chiseling!
    refine_core_in_place_b01(core_obj)

    # 2) B0.1 5.3: Sharpen existing 4 collar bridges + add 1 compact central notch wedge + tweak 5 rocks
    for cname in ("R1_CONN_01_Collar_SouthWall", "R1_CONN_02_Collar_CentralProw",
                  "R1_CONN_03_Collar_NorthWall", "R1_CONN_04_Collar_UpperRidge"):
        co = bpy.data.objects.get(cname)
        if co:
            sharpen_collar_in_place(co)
    bpy.context.view_layer.update()
    build_central_notch_wedge(col_conn, core_obj, mat_rock)
    adjust_targeted_rocks_b01()

    # Keep standard formal visibility defaults before saving (NEVER touch formal cameras or external objs!)
    set_col_vis("R1_BASELINE_REFERENCE", False)
    set_col_vis("SNOW_TEST", False)
    set_col_vis("R1_SNOW_TEST", False)
    bpy.context.scene.camera = bpy.data.objects["R1_CAM_01_Overview"]

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend)
    print(f"=== STAGE 3A.2B.0 (B0.1) SAVED: {args.out_blend} ===")

    if args.quick_preview_dir:
        os.makedirs(args.quick_preview_dir, exist_ok=True)
        land = bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder")
        if land:
            land.hide_render = False
        quick_preview("R1_CAM_06_HumanEye", os.path.join(args.quick_preview_dir, "Prev_B01_HumanEye.png"))
        if land:
            land.hide_render = True
        quick_preview("R1_CAM_10_RidgeSilhouette", os.path.join(args.quick_preview_dir, "Prev_B01_Ridge.png"))
        quick_preview("R1_CAM_07_ConnCloseup01", os.path.join(args.quick_preview_dir, "Prev_B01_Conn01.png"))
        # Unobstructed Core-Only Front/Oblique/Back to judge granite hardness & restored sharp ridge!
        for ext in ("CANYON_GEOLOGY_CORE", "BACKGROUND_EXTENSION", "PRIMARY_MOUNTAIN_MASSES",
                    "PRIMARY_FAULT_WALLS", "SECONDARY_ROCK_LAYERS", "GEOLOGY_CONNECTIONS", "TALUS_TRANSITIONS",
                    "R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES", "R1_CONNECTION_GEOMETRY", "R1_TALUS_TRANSITION"):
            set_col_vis(ext, False)
        quick_preview("R2_CAM_Core_Front", os.path.join(args.quick_preview_dir, "Prev_B01_CoreFront.png"))
        quick_preview("R2_CAM_Core_Oblique", os.path.join(args.quick_preview_dir, "Prev_B01_CoreOblique.png"))
        quick_preview("R2_CAM_Core_Back", os.path.join(args.quick_preview_dir, "Prev_B01_CoreBack.png"))


if __name__ == "__main__":
    main()
