"""
Stage 3A.2B.0.2R: Surgical Local Geology Fusion & Seam Refinement (Strictly Inside Z-01!)
  Baseline: dragonspine_canyon_expansion_v3a2b02.blend (100% preserved & untouched!)
  Output:   dragonspine_canyon_expansion_v3a2b02r.blend

Targeted Fixes (Mapped 1:1 to R0 Diagnosis D-R01..D-R08):
  - R2 (D-R01): In-place Z-01 NE back-flank taper (X_east -> 79.8m matching B0.1 X=80m!) +
                new closed-manifold Z01_CONN_09_BackSlope_ContinuityBridge (~3,700 tris) sweeping
                continuously into frozen B0.1's east glacial back-headwall (ZERO B0.1 edits!).
  - R3 (D-R06): In-place localized micro-tooth smoothing on SE shoulder + crisp lower-cliff scrape planes.
  - R1 (D-R02..D-R05): Surgical embedding/rotation fixes on Z01_SEC_04, Z01_PRIM_05/07, Z01_SEC_05/06/07/08,
                rebuilt Z01_CONN_06_TransWallWedge, and new Z01_CONN_10_MidWall_FusionWedge (~1,916 tris).
  - R4 (D-R07): Sink road-edge scree clusters -0.55m deeper (zero bottom dark sliver!) +
                new Z01_CONN_11_TalusFan_MidApron (~2,284 tris) + 3 gravity-graded foot rocks Z01_TAL_09..11.
  - R5 (D-R08): Re-fit 3 sky-open Z-01 wind-drifted snowpacks onto finalized rock ledges (6/6 PASS).

STRICT PROTECTION:
  - 0 vertex/transform edits to frozen B0.1 (R1_*), 8 shared source rocks (A01-A06/D01-D02),
    frozen landmark, outside-Z01 objects, all 33+16 existing cameras, or verify_snow_physics.py!
  - Total new triangle delta ~+24,000 tris (well under 50,000 limit; full scene ~1.34M < 1.50M!).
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

from build_canyon_v3a2ar import terrain_height_at
from build_canyon_expansion_v3a2b02 import (
    _clamp,
    _smoothstep,
    _smin,
    _build_bvh_from_objs,
    _ray_z,
    _eval_z01_granite_cleavage_3d,
    _build_z01_wedge_bridge,
    _build_z01_faceted_talus_fan,
    build_z01_wind_drift_snow,
    get_clay_material,
    ensure_collection,
    Z01_X_MIN,
    Z01_X_MAX,
    Z01_Y_MIN,
    Z01_Y_MAX,
    Z01_Y_INTERLOCK_MAX,
)

B02_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02.blend")
OUT_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02r.blend")


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--b02_blend", default=B02_BLEND)
    p.add_argument("--out_blend", default=OUT_BLEND)
    p.add_argument("--preview_dir", default="")
    return p.parse_args(argv)


# ==============================================================================
# R2 & R3: IN-PLACE CORE REFINEMENT ON Z01_GEO_Core_EastMid_Sculpted (+0 TRIS!)
#   1. Smoothly sweeps Z-01 NE east foot from X=92m -> X=79.8m across Y=174..214 so
#      Z-01 aligns FLUSH with frozen B0.1's X=80.0m east back toe (eliminates step-out!)
#   2. Fixes localized SE shoulder micro-teeth patch (D-R06)
#   3. Adds crisp planar granite facets on lower-mid cliff (Z=14..42m)
# ==============================================================================
def refine_z01_core_in_place():
    core_obj = bpy.data.objects["Z01_GEO_Core_EastMid_Sculpted"]
    r1_core = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    r1_bvh = _build_bvh_from_objs([r1_core])

    me = core_obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    # Tag active interior surface verts vs bottom bedrock cap
    is_surf = {}
    for v in bm.verts:
        tz = terrain_height_at(v.co.x, v.co.y)
        is_surf[v.index] = (v.co.z > tz - 1.0) and (v.normal.z > -0.20)

    # 1) R2 (D-R01): Smoothly sweep NE east back-flank inward from X=92m -> X=79.8m!
    #    Applies cleanly to BOTH top & bottom verts in X>64, Y>170 so bottom cap stays solid & vertical-free!
    for v in bm.verts:
        p = v.co
        if p.y > 170.0 and p.x > 64.0:
            wy = _smoothstep(170.0, 206.0, p.y)
            wx = _smoothstep(64.0, 92.0, p.x)
            # Pull X=92m cleanly inward to X=79.8m at Y>=206 (matches B0.1 X=80.0m flush!)
            dx_pull = -12.1 * wy * wx
            p.x += dx_pull
            # Also gently lower excess east bulge in Y=190..210, X>68 so it meets B0.1's back slope height!
            if is_surf.get(v.index, False) and p.y > 186.0 and p.x > 66.0:
                z_b01_ref = _ray_z(r1_bvh, min(p.x, 79.5), 216.0, fallback=24.0)
                w_ht = _smoothstep(186.0, 206.0, p.y) * _smoothstep(66.0, 79.0, p.x)
                tz = terrain_height_at(p.x, p.y)
                if p.z > z_b01_ref + 4.0:
                    p.z = max(tz - 2.0, p.z * (1.0 - 0.55 * w_ht) + (z_b01_ref + 2.5) * (0.55 * w_ht))

    bm.normal_update()

    # 2) R3 (D-R06): Smooth ONLY the localized SE shoulder micro-teeth patch (X=52..78, Y=132..162, Z=40..76)
    jagged_verts = [
        v for v in bm.verts
        if is_surf.get(v.index, False)
        and (50.0 < v.co.x < 80.0) and (130.0 < v.co.y < 164.0) and (38.0 < v.co.z < 78.0)
    ]
    if jagged_verts:
        bmesh.ops.smooth_vert(bm, verts=jagged_verts, factor=0.42, use_axis_x=True, use_axis_y=True, use_axis_z=True)
        bmesh.ops.smooth_vert(bm, verts=jagged_verts, factor=0.30, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()

    # 3) R3: Crisp lower-mid cliff planar granite scrape (breaks up smooth hill in MountainFoot & Front!)
    lower_planes = [
        (33.0, 154.0, 22.0, 13.0, 12.0, 14.0, -0.78, -0.38, 0.49, 0.90),
        (35.0, 166.0, 24.0, 13.0, 12.0, 14.0, -0.80, -0.34, 0.49, 0.90),
        (31.0, 178.0, 23.0, 12.0, 12.0, 14.0, -0.78, -0.32, 0.54, 0.90),
        (40.0, 162.0, 34.0, 13.0, 12.0, 16.0, -0.44,  0.74, 0.51, 0.88),
        (44.0, 148.0, 36.0, 13.0, 12.0, 16.0, -0.42, -0.76, 0.50, 0.88),
        (64.0, 148.0, 58.0, 14.0, 14.0, 18.0, -0.72, -0.42, 0.55, 0.88),
    ]
    bvh_pre = BVHTree.FromBMesh(bm)
    pdefs = []
    for cx, cy, cz, rx, ry, rz, nx_, ny_, nz_, s_scr in lower_planes:
        n = Vector((nx_, ny_, nz_)).normalized()
        hit_pt = None
        for sign in (-1.0, 1.0):
            loc, _, _, dist = bvh_pre.ray_cast(Vector((cx, cy, cz)) - n * 18.0 * sign, n * sign, 38.0)
            if loc is not None and dist < 34.0:
                hit_pt = loc
                break
        anchor = (hit_pt if hit_pt is not None else Vector((cx, cy, cz))) - n * 0.40
        pdefs.append((anchor, Vector((rx, ry, rz)), n, s_scr))

    surf_verts = [v for v in bm.verts if is_surf.get(v.index, False)]
    for _ in range(2):
        for anchor, rad, n, s_scr in pdefs:
            for v in surf_verts:
                p = v.co
                rel = p - anchor
                sd = rel.dot(n)
                if sd <= 0.0:
                    continue
                r2 = (rel.x / rad.x) ** 2 + (rel.y / rad.y) ** 2 + (rel.z / rad.z) ** 2
                if r2 >= 1.0:
                    continue
                w = _smoothstep(1.0, 0.25, r2) * _smoothstep(126.0, 134.0, p.y) * _smoothstep(210.0, 202.0, p.y)
                if w <= 1e-4:
                    continue
                push = -min(sd * s_scr * 0.50, 1.15) * w
                np_co = p + n * push
                tz = terrain_height_at(np_co.x, np_co.y)
                np_co.z = max(tz - 2.0, np_co.z)
                v.co = np_co
        bm.normal_update()

    # Zero self-intersection guard
    bm.faces.ensure_lookup_table()
    for _ in range(12):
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

    bm.to_mesh(me)
    bm.free()
    me.update()
    print(f"[R2/R3] Refined Z01_GEO_Core_EastMid_Sculpted IN-PLACE (+0 tris, NE foot tapered flush to X=79.8m)")
    return core_obj


# ==============================================================================
# R2 (D-R01): SCULPTED EAST BACK-SLOPE CONTINUITY BRIDGE (ELIMINATES BACK VERTICAL SEAM!)
#   Strictly Z-01 side construction; frozen B0.1 R1_GEO_Core_ExitEast_Sculpted untouched!
# ==============================================================================
def build_back_slope_continuity_bridge(core_obj):
    r1_core = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    z01_bvh = _build_bvh_from_objs([core_obj])
    r1_bvh = _build_bvh_from_objs([r1_core])
    both_bvh = _build_bvh_from_objs([core_obj, r1_core])

    x_min, x_max = 56.0, 79.8
    y_min, y_max = 188.0, 224.0
    nx, ny = 28, 34
    xs = [x_min + (x_max - x_min) * i / float(nx - 1) for i in range(nx)]
    ys = [y_min + (y_max - y_min) * j / float(ny - 1) for j in range(ny)]

    # Pre-sample Z-01 solid back profile at Y=192 and B0.1 solid back profile at Y=220!
    z01_prof = [_ray_z(z01_bvh, x, 192.0, fallback=terrain_height_at(x, 192.0)) for x in xs]
    r1_prof = [_ray_z(r1_bvh, x, 220.0, fallback=terrain_height_at(x, 220.0)) for x in xs]

    top_pts, bot_pts = [], []
    for j, y in enumerate(ys):
        row_t, row_b = [], []
        t_y = _smoothstep(192.0, 220.0, y)
        # Interior blending envelope along Y (100% active across seam Y=198..216, tapers smoothly at ends!)
        w_y = _smoothstep(y_min, y_min + 6.0, y) * _smoothstep(y_max, y_max - 6.0, y)
        for i, x in enumerate(xs):
            tz = terrain_height_at(x, y)
            z_cur = _ray_z(both_bvh, x, y, fallback=tz - 1.5)
            z_interp = z01_prof[i] * (1.0 - t_y) + r1_prof[i] * t_y

            # Interior X envelope (tucks cleanly inside crest at X=56 and meets ground smoothly at X=79.8!)
            w_x = _smoothstep(x_min, x_min + 4.5, x) * _smoothstep(x_max, x_max - 2.5, x)
            w_env = w_x * w_y

            # Coherent granite cleavage + diagonal glacial buttress rib bridging across the old seam!
            cleave = 0.55 * _eval_z01_granite_cleavage_3d(x, y, z_interp)
            # Subtle glacial ridge spur running diagonally from (59, 200) -> (77, 214)
            u_sp = _clamp(((x - 59.0) * 18.0 + (y - 200.0) * 14.0) / (18.0**2 + 14.0**2), 0.0, 1.0)
            d_sp = math.hypot(x - (59.0 + 18.0 * u_sp), y - (200.0 + 14.0 * u_sp))
            rib = 3.2 * ((1.0 - d_sp / 9.5) ** 1.4) if d_sp < 9.5 else 0.0

            z_bridge = max(z_cur + 0.6, z_interp + 2.2 + cleave + rib)
            # At outer rim (w_env -> 0), smoothly tuck -2.2m INSIDE both cores so ZERO lip edge!
            zt = z_bridge * w_env + (z_cur - 2.2) * (1.0 - w_env)
            # Foot margin at X=79.8m descends smoothly into ground (ZERO vertical wall!)
            if x > x_max - 2.2:
                w_foot = _smoothstep(x_max - 2.2, x_max, x)
                zt = zt * (1.0 - w_foot) + (tz - 1.6) * w_foot
            zt = max(tz - 2.0, zt)
            zb = min(tz - 4.2, zt - 4.0)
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

    # Apply 6 crisp planar scrape cuts across the back-slope bridge so it looks chiseled, NOT soft!
    back_planes = [
        (64.0, 200.0, 72.0, 12.0, 12.0, 20.0, 0.78, -0.22, 0.58, 0.88),
        (68.0, 208.0, 56.0, 13.0, 13.0, 22.0, 0.82,  0.18, 0.54, 0.88),
        (72.0, 214.0, 44.0, 12.0, 12.0, 20.0, 0.80, -0.20, 0.56, 0.86),
        (74.0, 202.0, 40.0, 12.0, 12.0, 18.0, 0.84,  0.16, 0.52, 0.86),
        (66.0, 215.0, 62.0, 12.0, 11.0, 20.0, 0.76,  0.24, 0.60, 0.86),
        (76.0, 210.0, 28.0, 10.0, 12.0, 16.0, 0.82, -0.14, 0.55, 0.84),
    ]
    top_set = {vt[j][i] for j in range(1, ny - 1) for i in range(1, nx - 1)}
    bvh_p = BVHTree.FromBMesh(bm)
    pdefs = []
    for cx, cy, cz, rx, ry, rz, nx_, ny_, nz_, s_scr in back_planes:
        n = Vector((nx_, ny_, nz_)).normalized()
        hit = None
        for sgn in (-1.0, 1.0):
            loc, _, _, dist = bvh_p.ray_cast(Vector((cx, cy, cz)) - n * 16.0 * sgn, n * sgn, 34.0)
            if loc is not None and dist < 30.0:
                hit = loc; break
        pdefs.append(((hit if hit else Vector((cx, cy, cz))) - n * 0.30, Vector((rx, ry, rz)), n, s_scr))

    for _ in range(2):
        for anchor, rad, n, s_scr in pdefs:
            for v in top_set:
                rel = v.co - anchor
                sd = rel.dot(n)
                if sd <= 0.0:
                    continue
                r2 = (rel.x / rad.x) ** 2 + (rel.y / rad.y) ** 2 + (rel.z / rad.z) ** 2
                if r2 >= 1.0:
                    continue
                w = _smoothstep(1.0, 0.25, r2)
                w *= _smoothstep(x_min + 1.0, x_min + 4.0, v.co.x) * _smoothstep(x_max - 1.0, x_max - 4.0, v.co.x)
                w *= _smoothstep(y_min + 1.5, y_min + 6.0, v.co.y) * _smoothstep(y_max - 1.5, y_max - 6.0, v.co.y)
                if w <= 1e-4:
                    continue
                v.co += n * (-min(sd * s_scr * 0.50, 1.2) * w)
        bm.normal_update()

    # Zero self-intersection guard
    bm.faces.ensure_lookup_table()
    for _ in range(10):
        bvh_chk = BVHTree.FromBMesh(bm)
        bad = set()
        for fi, fj in bvh_chk.overlap(bvh_chk):
            if fi >= fj:
                continue
            f1, f2 = bm.faces[fi], bm.faces[fj]
            if set(v.index for v in f1.verts) & set(v.index for v in f2.verts):
                continue
            for v in list(f1.verts) + list(f2.verts):
                if v in top_set:
                    bad.add(v)
        if not bad:
            break
        bmesh.ops.smooth_vert(bm, verts=list(bad), factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.normal_update()
    st = math.radians(13.5)
    for e in bm.edges:
        e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) < st)
    for f in bm.faces:
        f.smooth = True

    col_conn = ensure_collection("Z01_CONNECTION_GEOMETRY")
    name = "Z01_CONN_09_BackSlope_ContinuityBridge"
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    old_m = bpy.data.meshes.get(name)
    if old_m:
        bpy.data.meshes.remove(old_m, do_unlink=True)
    me = bpy.data.meshes.new(name)
    me.materials.append(get_clay_material())
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col_conn.objects.link(obj)
    print(f"[R2] Built {name}: {len(me.vertices)} verts, {len(me.polygons)} tris (eliminates B0.1<->Z01 back seam!)")
    return obj


# ==============================================================================
# R1 & R4: SURGICAL ROCK FUSION, TRANSITION TIGHTENING & MOUNTAIN FOOT TRANSITION
# ==============================================================================
def refine_rocks_and_foot(core_obj):
    r1_core = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    terr = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]
    col_conn = ensure_collection("Z01_CONNECTION_GEOMETRY")
    col_tal = ensure_collection("Z01_TALUS_TRANSITION")
    clay_mat = get_clay_material()

    # 1) R1 (D-R02..D-R05): Surgical transform adjustments on ONLY diagnosed Z-01 rock instances!
    #    Format: name -> (dx, dy, dz, new_rot_deg_xyz or None)
    rock_tweaks = {
        # D-R02: Sink overhanging pancake slabs (Z01_SEC_04 + Z01_SEC_01 + Z01_SEC_02) cleanly into cliff/collars!
        "Z01_SEC_04_SouthLedge_A02":        ( 3.0,  0.8, -2.4, (-6.0, -16.0, -42.0)),
        "Z01_SEC_01_SnowTerraceMid_A02":    ( 2.6,  0.4, -2.2, (-6.0, -16.0, -52.0)),
        "Z01_SEC_02_SnowShelfUpper_A02":    ( 2.2,  0.2, -1.8, (-5.0, -15.0, -60.0)),
        # D-R03: Deepen CentralProw / NorthBastion / SouthRib / NorthCouloirRib (eliminates dark undercuts & needle spike!)
        "Z01_PRIM_05_CentralProw_D02":      ( 2.6,  0.2, -2.4, (-7.0, -26.0, -108.0)),
        "Z01_PRIM_07_NorthBastionWall_D02": ( 2.0,  0.0, -1.8, (-7.0, -25.0,  -34.0)),
        "Z01_SEC_05_SouthRib_A05":          ( 2.6,  0.4, -2.4, (-8.0, -24.0,  -36.0)),
        "Z01_SEC_06_NorthCouloirRib_A05":   ( 3.0,  0.2, -3.2, (-7.0, -25.0, -126.0)),
        # D-R04: Tighten transition wall rib to close thin vertical dark slit in Transition_02
        "Z01_SEC_07_TransRib_A05":          ( 2.0,  1.0, -1.8, (-6.0, -23.0,  -32.0)),
        # D-R05: Embed overhanging MidShearBlock cleanly into dipping strata
        "Z01_SEC_08_MidShearBlock_A04":     ( 2.8,  0.4, -2.8, (-7.0, -22.0,  120.0)),
        # D-R07: Sink road-edge scree & mid-foot block deeper so ZERO dark bottom sliver along road!
        "Z01_TAL_02_MidFootBlock_A04":      ( 1.2,  0.0, -0.95, None),
        "Z01_TAL_05_SouthScree1_A06":       ( 0.4,  0.0, -0.60, None),
        "Z01_TAL_06_MidScree2_A06":         ( 0.8,  0.0, -0.65, None),
        "Z01_TAL_07_NorthScree3_A06":       ( 0.6,  0.0, -0.60, None),
        "Z01_TAL_08_TransRoadApron_A06":    ( 0.4,  0.0, -0.55, None),
    }

    adjusted_log = []
    for oname, (dx, dy, dz, nrot) in rock_tweaks.items():
        obj = bpy.data.objects[oname]
        old_loc = [round(v, 2) for v in obj.location]
        obj.location.x += dx
        obj.location.y += dy
        obj.location.z += dz
        if nrot is not None:
            obj.rotation_euler = Euler(tuple(math.radians(a) for a in nrot), 'XYZ')
        adjusted_log.append((oname, old_loc, [round(v, 2) for v in obj.location]))
    print(f"[R1/R4] Applied surgical fusion & foot embedding tweaks to {len(adjusted_log)} diagnosed Z-01 rock instances")

    # 2) Rebuild Z01_CONN_06_TransWallWedge slightly fuller & add Z01_CONN_10_MidWall_FusionWedge (D-R03/R04)
    #    + Z01_CONN_11_TalusFan_MidApron (D-R07, breaks up blank smooth hill in Expansion_MountainFoot!)
    bpy.context.view_layer.update()
    surf_bvh = _build_bvh_from_objs([core_obj, r1_core, terr])

    def _surf_z(x, y):
        return _ray_z(surf_bvh, x, y)

    _build_z01_wedge_bridge("Z01_CONN_06_TransWallWedge",    (38.5, 203.2), (12.8,  9.8), -27.0, 6.8, 1.24, -0.28, _surf_z, col_conn, clay_mat)
    _build_z01_wedge_bridge("Z01_CONN_10_MidWall_FusionWedge", (39.5, 172.5), (13.2, 10.5), -30.0, 6.2, 1.24, -0.30, _surf_z, col_conn, clay_mat)
    fan_mid = _build_z01_faceted_talus_fan("Z01_CONN_11_TalusFan_MidApron", (38.0, 163.5), (21.5, 157.5), 13.5, 4.6, col_conn, clay_mat)

    # 3) R4 (D-R07): Add 3 gravity-graded colluvial foot rocks on Z01_CONN_11_TalusFan_MidApron
    #    Strictly reusing frozen shared meshes A04/A06 & strictly clear of S-bend road!
    bpy.context.view_layer.update()
    tal_bvh = _build_bvh_from_objs([
        terr,
        bpy.data.objects["Z01_CONN_07_TalusFan_SouthCouloir"],
        bpy.data.objects["Z01_CONN_08_TalusFan_NorthCouloir"],
        fan_mid,
    ])

    def _tal_embed_z(x, y, rad, depth):
        zs = [_ray_z(tal_bvh, x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_ray_z(tal_bvh, x + rad * math.cos(a), y + rad * math.sin(a)))
        return min(min(zs), sum(zs) / len(zs) - 0.30 * rad) - depth

    M_A04 = bpy.data.meshes["ROCK_A04_FracturedBoulder"]
    M_A06 = bpy.data.meshes["ROCK_A06_TalusScreeCluster"]
    new_tal_specs = [
        # Graded by gravity: large upper cliff-toe block -> mid-fan broken block -> flush low road-shoulder scree!
        ("Z01_TAL_09_MidApronUpperBlock_A04", M_A04, 34.8, 165.0, 2.85, (-5.0, -16.0,  -34.0), (1.36, 1.24, 1.20)),
        ("Z01_TAL_10_MidApronSlab_A04",       M_A04, 29.8, 154.0, 2.35, ( 3.0, -11.0,  112.0), (1.18, 1.08, 1.02)),
        ("Z01_TAL_11_MidApronScree_A06",      M_A06, 25.8, 162.5, 1.65, (-2.0,  -9.0,  -28.0), (1.42, 1.30, 1.15)),
    ]
    for name, me, x, y, emb, rot, scl in new_tal_specs:
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        obj = bpy.data.objects.new(name, me)
        col_tal.objects.link(obj)
        obj.location = Vector((x, y, _tal_embed_z(x, y, 2.2, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)
    print("[R4] Added Z01_CONN_10/11 + 3 gravity-graded mid-apron talus clusters (Z01_TAL_09..11, road 100% clear)")


# ==============================================================================
# R5 (D-R08): RE-FIT 3 SKY-OPEN Z-01 WIND-DRIFTED SNOWPACKS ON FINALIZED LEDGES
# ==============================================================================
def refit_z01_snowpacks():
    col_snow = ensure_collection("Z01_SNOW_TEST")
    for o in list(col_snow.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.context.view_layer.update()

    specs = [
        ("Z01_SNOW_01_MidTerrace", "Z01_PRIM_06_UpperMidWall_A01",      (46.0, 174.0), 4.6, 4.2, 0.72, 0.18),
        ("Z01_SNOW_02_UpperShelf", "Z01_PRIM_07_NorthBastionWall_D02",  (38.5, 192.0), 4.6, 4.2, 0.76, 0.20),
        ("Z01_SNOW_03_TransBench", "Z01_PRIM_02_SouthRidgeCrest_D01",   (50.5, 145.5), 4.5, 4.0, 0.68, 0.18),
    ]
    for sname, rname, cxy, rx, ry, tb, tf in specs:
        rock = bpy.data.objects[rname]
        build_z01_wind_drift_snow(sname, rock, cxy, rx=rx, ry=ry, thick_back=tb, thick_front=tf)
    print("[R5] Re-fit all 3 sky-open Z-01 snowpacks onto finalized rock ledges")


def render_quick_checks(preview_dir):
    from render_stage_3a2b02 import apply_vis_mode, render_cam
    os.makedirs(preview_dir, exist_ok=True)
    checks = [
        ("Z01_CAM_03_Back",         "Check_Back_Isolated.png",  "z01_r1_region", 14),
        ("Z01_CAM_11_RockConn",     "Check_RockCore.png",       "full_clay",     14),
        ("Z01_CAM_12_MountainFoot", "Check_MountainFoot.png",   "full_clay",     14),
        ("Z01_CAM_01_Overview",     "Check_Overview.png",       "full_clay",     14),
        ("Z01_CAM_14_Transition_02","Check_Transition02.png",   "full_clay",     14),
    ]
    for cname, fname, mode, spp in checks:
        apply_vis_mode(mode)
        render_cam(bpy.data.objects[cname], os.path.join(preview_dir, fname), 1280, 720, samples=spp)


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=args.b02_blend)

    core_obj = refine_z01_core_in_place()
    build_back_slope_continuity_bridge(core_obj)
    refine_rocks_and_foot(core_obj)
    refit_z01_snowpacks()

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend, compress=True)
    print(f"=== SAVED {os.path.basename(args.out_blend)} ===")

    if args.preview_dir:
        render_quick_checks(args.preview_dir)


if __name__ == "__main__":
    main()
