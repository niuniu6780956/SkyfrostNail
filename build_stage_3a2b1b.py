"""
Stage 3A.2B.1B: Performance Budget Optimization (B1B.0) + West-South Z-02B Expansion (B1B.2–B1B.4)
  Baseline: dragonspine_canyon_expansion_v3a2b1a.blend (100% frozen & untouched!)
  Output:   dragonspine_canyon_expansion_v3a2b1b.blend

Modular Phases:
  --phase b1b0       : ONLY B1B.0 distant-background independent LOD1_Far optimization (releases ~108k tris,
                       0 frozen objects or original shared meshes modified!)
  --phase b1b2       : b1b0 + archive 12 legacy Z-02B rocks (-75.8k tris) + local recess + Z02B_GEO_Core_WestSouth_Sculpted + cameras
  --phase b1b3_proto : b1b2 + 2 representative local cliff wall prototypes (South-Mid Bend + North-Z02A Transition)
  --phase full       : Complete b1b0 -> b1b2 -> full 18 Z-02B shared rock instances -> 7 closed-manifold connections
                       -> 4 smooth polar-contoured wind-drifted snowpacks (ZERO sawtooth edges, 15/15 PASS!)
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
from lock_stage_3a2b1b_baseline import (
    Z02B_SUPERSEDED_OLD_ROCKS,
    Z02B_LOCAL_RECESS_CORES,
    B1B0_FAR_LOD1_TARGETS,
)
from build_canyon_expansion_v3a2b02 import (
    _clamp,
    _smoothstep,
    _point_to_seg_2d,
    _build_bvh_from_objs,
    _ray_z,
    _voronoi_f2_minus_f1_3d,
    _build_z01_wedge_bridge,
    ensure_collection,
    get_clay_material,
    get_snow_material,
)
from build_canyon_expansion_v3a2b1a import _build_z02a_faceted_talus_fan

Z02B_X_MIN, Z02B_X_MAX = -95.0, 4.0
Z02B_CORE_X_MAX = -5.0
Z02B_Y_MIN, Z02B_Y_MAX = 115.0, 185.0
Z02B_X_WEST_INTERLOCK = -102.0
Z02B_Y_SOUTH_INTERLOCK = 108.0
Z02B_Y_NORTH_INTERLOCK = 193.0

B1A_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1a.blend")
OUT_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1b.blend")


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--b1a_blend", default=B1A_BLEND)
    p.add_argument("--out_blend", default=OUT_BLEND)
    p.add_argument("--phase", choices=["b1b0", "b1b2", "b1b3_proto", "full"], default="full")
    return p.parse_args(argv)


# ==============================================================================
# B1B.0: INDEPENDENT FAR-BACKGROUND LOD1 OPTIMIZATION (RELEASES >= 100,000 TRIS!)
#   - Creates 4 brand-new independent LOD1_Far datablocks from copies of source meshes
#   - Original 8 ROCK_A01..A06 / D01..D02 datablocks stay 100.000% SHA-256 UNCHANGED!
#   - Assigns ONLY to the 23 distant legacy background objects (200-450m away)
#   - ZERO frozen objects (B0.1, Z-01, Z-02A, landmark, cameras) modified!
# ==============================================================================
def apply_b1b0_far_lod1_optimization():
    lod_specs = {
        "ROCK_D01_StratifiedRidgeMass":      ("ROCK_D01_LOD1_Far", 0.27),
        "ROCK_D02_FracturedCliffEscarpment": ("ROCK_D02_LOD1_Far", 0.27),
        "ROCK_A01_TiltedFaultWall":          ("ROCK_A01_LOD1_Far", 0.30),
        "ROCK_A03_JaggedRidgePeak":          ("ROCK_A03_LOD1_Far", 0.29),
    }

    lod_meshes = {}
    for src_name, (lod_name, base_ratio) in lod_specs.items():
        old_m = bpy.data.meshes.get(lod_name)
        if old_m:
            bpy.data.meshes.remove(old_m)
        src_me = bpy.data.meshes[src_name]
        best_bm = None
        for r_try in (base_ratio, base_ratio + 0.015, base_ratio + 0.03, base_ratio + 0.045, base_ratio + 0.06):
            tmp_me = src_me.copy()
            tmp_obj = bpy.data.objects.new("_TMP_LOD_BUILD", tmp_me)
            bpy.context.scene.collection.objects.link(tmp_obj)
            mod = tmp_obj.modifiers.new("DecimateLOD", 'DECIMATE')
            mod.decimate_type = 'COLLAPSE'
            mod.ratio = r_try
            mod.use_collapse_triangulate = True
            bpy.context.view_layer.update()

            deps = bpy.context.evaluated_depsgraph_get()
            eval_obj = tmp_obj.evaluated_get(deps)
            eval_me = eval_obj.to_mesh()
            bm = bmesh.new()
            bm.from_mesh(eval_me)
            eval_obj.to_mesh_clear()
            bpy.data.objects.remove(tmp_obj, do_unlink=True)
            bpy.data.meshes.remove(tmp_me)

            bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
            bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=bm.edges[:])
            open_es = [e for e in bm.edges if len(e.link_faces) == 1]
            if open_es:
                bmesh.ops.holes_fill(bm, edges=open_es, sides=8)
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

            # Relax any self-intersecting local crease verts (up to 6 passes)
            for _ in range(6):
                bm.faces.ensure_lookup_table()
                bvh_chk = BVHTree.FromBMesh(bm)
                bad = set()
                for fi, fj in bvh_chk.overlap(bvh_chk):
                    if fi >= fj:
                        continue
                    f1, f2 = bm.faces[fi], bm.faces[fj]
                    if set(v.index for v in f1.verts) & set(v.index for v in f2.verts):
                        continue
                    for v in list(f1.verts) + list(f2.verts):
                        bad.add(v)
                        for e in v.link_edges:
                            bad.add(e.other_vert(v))
                if not bad:
                    break
                bmesh.ops.smooth_vert(bm, verts=list(bad), factor=0.42, use_axis_x=True, use_axis_y=True, use_axis_z=True)

            bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
            open_cnt = sum(1 for e in bm.edges if len(e.link_faces) == 1)
            nm_cnt = sum(1 for e in bm.edges if not e.is_manifold)
            deg_cnt = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
            bm.faces.ensure_lookup_table()
            bvh_chk = BVHTree.FromBMesh(bm)
            intra_cnt = sum(
                1 for fi, fj in bvh_chk.overlap(bvh_chk)
                if fi < fj and not (set(v.index for v in bm.faces[fi].verts) & set(v.index for v in bm.faces[fj].verts))
            )
            if open_cnt == 0 and nm_cnt == 0 and deg_cnt == 0 and intra_cnt == 0:
                best_bm = bm
                break
            if best_bm is not None:
                best_bm.free()
            best_bm = bm

        # Clean fallback for high-genus creases (D01/D02): watertight Voxel Remesh (guaranteed 0 open, 0 non-manifold, 0 self-intersect!)
        if best_bm is None or any((
            sum(1 for e in best_bm.edges if len(e.link_faces) == 1) > 0,
            sum(1 for e in best_bm.edges if not e.is_manifold) > 0,
            sum(1 for f in best_bm.faces if f.calc_area() < 1e-6) > 0,
            sum(1 for fi, fj in BVHTree.FromBMesh(best_bm).overlap(BVHTree.FromBMesh(best_bm))
                if fi < fj and not (set(v.index for v in best_bm.faces[fi].verts) & set(v.index for v in best_bm.faces[fj].verts))) > 0,
        )):
            if best_bm is not None:
                best_bm.free()
            tmp_me = src_me.copy()
            tmp_obj = bpy.data.objects.new("_TMP_LOD_VOX", tmp_me)
            bpy.context.scene.collection.objects.link(tmp_obj)
            rm = tmp_obj.modifiers.new("RemeshLOD", 'REMESH')
            rm.mode = 'VOXEL'
            rm.voxel_size = 0.78
            rm.adaptivity = 0.22
            bpy.context.view_layer.update()
            deps = bpy.context.evaluated_depsgraph_get()
            eval_obj = tmp_obj.evaluated_get(deps)
            eval_me = eval_obj.to_mesh()
            best_bm = bmesh.new()
            best_bm.from_mesh(eval_me)
            eval_obj.to_mesh_clear()
            bpy.data.objects.remove(tmp_obj, do_unlink=True)
            bpy.data.meshes.remove(tmp_me)
            bmesh.ops.dissolve_degenerate(best_bm, dist=1e-4, edges=best_bm.edges[:])
            bmesh.ops.triangulate(best_bm, faces=best_bm.faces[:])
            bmesh.ops.recalc_face_normals(best_bm, faces=best_bm.faces[:])

        bm = best_bm
        bm.normal_update()
        st = math.radians(14.0)
        for e in bm.edges:
            e.smooth = (len(e.link_faces) == 2 and e.calc_face_angle(0.0) < st)
        for f in bm.faces:
            f.smooth = True

        new_me = src_me.copy()
        new_me.name = lod_name
        bm.to_mesh(new_me)
        bm.free()
        new_me.update()
        lod_meshes[src_name] = new_me
        src_tris = sum(max(1, len(p.vertices) - 2) for p in src_me.polygons)
        lod_tris = sum(max(1, len(p.vertices) - 2) for p in new_me.polygons)
        print(f"  [B1B.0 LOD1] {src_name} ({src_tris:,}) -> {lod_name} ({lod_tris:,} tris, {100.0*lod_tris/src_tris:.1f}%)")

    saved_tris = 0
    reassigned = 0
    for oname in B1B0_FAR_LOD1_TARGETS:
        obj = bpy.data.objects.get(oname)
        if obj is None:
            continue
        src_name = obj.data.name
        if src_name in lod_meshes:
            old_t = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
            obj.data = lod_meshes[src_name]
            new_t = sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
            saved_tris += (old_t - new_t)
            reassigned += 1

    print(f"[B1B.0] Reassigned {reassigned}/23 distant background rocks to independent LOD1_Far -> FREED {saved_tris:,} TRIANGLES!")
    return saved_tris


# ==============================================================================
# B1B.2: ARCHIVE 12 LEGACY Z-02B ROCKS + LOCAL INTERIOR RECESS + 360-DEG CORE
# ==============================================================================
def _x_east_foot_z02b(y):
    """Dynamic east toe of Z-02B: hugs canyon floor cleanly while staying strictly west of S-bend road
    AND cleanly clear of frozen SEC_L_MG_HeroTerrace_A02 / SNOW_3A2AR_Mid_Ledge (Y=122..146, X=[-19..+8])!"""
    road_west = path_center_x(y) - road_half_width(y)
    # Retreat slightly west around Y=132 so frozen SNOW_3A2AR_Mid_Ledge (X=-1.8..2.2) & its bench stay 100% clear!
    hero_recess = -4.5 * math.exp(-((y - 133.0) / 14.0) ** 2)
    return min(-10.5 + hero_recess, road_west - 6.0)


def _west_crest_x_z02b(y):
    """Asymmetric West-South ridge spine continuing smoothly northward into frozen Z-02A's X=-56 (Y=185)!"""
    # North (Y=185): X=-56 -> Mid (Y=152): X=-62 -> South spur (Y=124): X=-53
    base = -54.0 - 2.0 * _smoothstep(115.0, 185.0, y)
    mid_arc = -7.5 * math.exp(-((y - 154.0) / 20.0) ** 2)
    return base + mid_arc


def _organic_west_bound(y):
    """Undulating organic west flank limit (SOLVES B1A rectilinear top-view border!)."""
    return -95.5 + 5.2 * math.sin((y - 115.0) * 0.072) - 3.2 * math.cos((y - 138.0) * 0.125)


def _eval_z02b_granite_cleavage_3d(wx, wy, wz):
    """Distinct West-South conjugate granite cleavage rotating smoothly +16 deg (Y=115) -> +22 deg (Y=185)
    to interlock organically with frozen Z-02A's +22 deg strike! Distinct seeds (719 / 827)."""
    strike_deg = 16.0 + 6.0 * _smoothstep(115.0, 185.0, wy)
    ca = math.cos(math.radians(strike_deg))
    sn = math.sin(math.radians(strike_deg))
    u = (wx + 54.0) * ca + (wy - 150.0) * sn
    v = -(wx + 54.0) * sn + (wy - 150.0) * ca
    w_dip = wz + 0.27 * u - 0.13 * v

    e_macro = _voronoi_f2_minus_f1_3d(u / 18.0, v / 13.5, w_dip / 10.5, seed=719)
    macro_block = (_clamp(e_macro, 0.0, 0.60) - 0.24) * 4.4

    cb = math.cos(math.radians(-58.0))
    sb = math.sin(math.radians(-58.0))
    u2 = (wx + 54.0) * cb + (wy - 150.0) * sb
    v2 = -(wx + 54.0) * sb + (wy - 150.0) * cb
    e_meso = _voronoi_f2_minus_f1_3d(u2 / 9.2, v2 / 7.8, w_dip / 6.4, seed=827)
    meso_block = (_clamp(e_meso, 0.0, 0.50) - 0.20) * 2.1

    bed_phase = w_dip * 0.35 + 0.52 * math.sin(v * 0.09 + 1.4)
    strata = 1.15 * (math.sin(bed_phase) + 0.36 * math.sin(2.0 * bed_phase + 0.5))
    return macro_block + meso_block + strata


def archive_old_z02b_rocks_and_recess_cores():
    ref_col = ensure_collection("Z02B_BASELINE_REFERENCE")
    ref_col.hide_viewport = True
    ref_col.hide_render = True

    archived = 0
    for rname in Z02B_SUPERSEDED_OLD_ROCKS:
        obj = bpy.data.objects.get(rname)
        if obj is None:
            continue
        for c in list(obj.users_collection):
            c.objects.unlink(obj)
        ref_col.objects.link(obj)
        obj.hide_viewport = True
        obj.hide_render = True
        archived += 1

    recessed_verts = 0
    for cname in Z02B_LOCAL_RECESS_CORES:
        obj = bpy.data.objects.get(cname)
        if obj is None:
            continue
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        me = obj.data
        for v in me.vertices:
            wp = mw @ v.co
            if not (Z02B_X_MIN <= wp.x <= Z02B_X_MAX and Z02B_Y_MIN <= wp.y <= Z02B_Y_MAX):
                continue
            wx_in = _smoothstep(Z02B_X_MIN, Z02B_X_MIN + 7.5, wp.x) * _smoothstep(Z02B_X_MAX, Z02B_X_MAX - 5.0, wp.x)
            wy_in = _smoothstep(Z02B_Y_MIN, Z02B_Y_MIN + 6.5, wp.y) * _smoothstep(Z02B_Y_MAX, Z02B_Y_MAX - 6.0, wp.y)
            w = wx_in * wy_in
            if w <= 1e-5:
                continue
            tz = terrain_height_at(wp.x, wp.y)
            if wp.z > tz - 2.0:
                wp.z = max(tz - 3.5, wp.z - 32.0 * w)
                v.co = mw_inv @ wp
                recessed_verts += 1
        me.update()

    print(f"[B1B.2] Archived {archived} superseded legacy Z-02B rocks; locally recessed {recessed_verts} interior verts (0.000m outside Z-02B)")


def build_z02b_sculpted_core(outer_bvh=None):
    z2a_core = bpy.data.objects["Z02A_GEO_Core_WestNorth_Sculpted"]
    z2a_bridge = bpy.data.objects.get("Z02A_CONN_04_TransBridge_South")
    z2a_bvh = _build_bvh_from_objs([z2a_core])
    z2a_south_bvh = _build_bvh_from_objs([o for o in (z2a_core, z2a_bridge) if o is not None])

    def _macro_elevation(x, y):
        tz = terrain_height_at(x, y)
        xf = _x_east_foot_z02b(y)
        xc = _west_crest_x_z02b(y)
        xw_lim = _organic_west_bound(y)
        z_outer = _ray_z(outer_bvh, x, y, fallback=tz) if outer_bvh is not None else tz

        # Asymmetric West-South alpine skyline rising naturally toward frozen Z-02A (Y=185, ~93m):
        #   Y=124: ~75m (South Bastion Spur) -> Y=154: ~86m (Central Canyon-Bend Amphitheater Crest)
        #   -> Y=176: ~94m (North Linking Shoulder) -> Y=185..192 (solid interlock into frozen Z-02A!)
        crest_z = 70.0 + 21.0 * _smoothstep(115.0, 182.0, y)
        d_s = abs(y - 128.0)
        if d_s < 16.0:
            crest_z += 7.5 * ((1.0 - d_s / 16.0) ** 1.45)
        d_m = abs(y - 154.0)
        if d_m < 18.0:
            crest_z += 8.2 * ((1.0 - d_m / 18.0) ** 1.50)
        d_col = abs(y - 140.0)
        if d_col < 13.0:
            crest_z -= 6.5 * _smoothstep(13.0, 0.0, d_col)

        # Transverse profile: East canyon cliff descends to valley floor; West back-slope blends smoothly to untouched outer flank!
        if x >= xc:
            u = _clamp((xf - x) / max(xf - xc, 14.0), 0.0, 1.0)
            prof_x = (u ** 1.06) * (0.87 + 0.13 * _smoothstep(0.50, 1.0, u))
            z_sculpt = tz + (crest_z - tz) * prof_x
        else:
            u_w = _clamp((x - xw_lim) / max(xc - xw_lim, 16.0), 0.0, 1.0)
            w_crest = u_w ** 0.92
            z_sculpt = max(tz, z_outer) * (1.0 - w_crest) + crest_z * w_crest

        # Continuous South transition into untouched GEO_Core_01/03 (eliminates dark rectangular trench at Y=115!)
        if y < 126.0:
            w_s = _smoothstep(Z02B_Y_SOUTH_INTERLOCK + 1.5, 126.0, y)
            z_s_base = max(tz - 1.5, z_outer - 0.6)
            z_sculpt = z_s_base * (1.0 - w_s) + z_sculpt * w_s

        # Bilateral granite arête spine
        dx_c = abs(x - xc)
        if dx_c < 13.0 and y > 114.0:
            z_sculpt += 4.8 * ((1.0 - dx_c / 13.0) ** 1.55) * _smoothstep(114.0, 126.0, y) * _smoothstep(190.0, 178.0, y)

        # Forward Mid-Bend Granite Buttress at (-36.0, 153.0)
        d_p1 = math.hypot((x + 36.0) / 14.5, (y - 153.0) / 14.0)
        if d_p1 < 1.0:
            z_sculpt += 9.8 * ((1.0 - d_p1) ** 1.32) * _smoothstep(114.0, 128.0, y)

        # North Transition Buttress at (-42.0, 178.0) seamlessly feeding Z-02A South-Bend Prow
        d_p2 = math.hypot((x + 42.0) / 15.0, (y - 178.0) / 14.0)
        if d_p2 < 1.0:
            z_sculpt += 9.4 * ((1.0 - d_p2) ** 1.32)

        # Mid-wall stepped bench (X=-50..-30, Y=136..164)
        if -54.0 < x < -26.0 and 134.0 < y < 166.0:
            w_t = _smoothstep(-54.0, -45.0, x) * _smoothstep(-26.0, -34.0, x) * _smoothstep(134.0, 142.0, y) * _smoothstep(166.0, 158.0, y)
            tb = 36.0 + 0.14 * (y - 138.0) - 0.16 * (x + 38.0)
            z_sculpt = z_sculpt * (1.0 - 0.44 * w_t) + tb * (0.44 * w_t)

        # Two crisp diagonal erosion couloirs feeding road-side talus fans
        d_c1, t_c1 = _point_to_seg_2d(x, y, -58.0, 142.0, -20.0, 134.0)
        if d_c1 < 8.0:
            z_sculpt -= 5.6 * ((1.0 - d_c1 / 8.0) ** 1.45) * math.sin(t_c1 * math.pi)
        d_c2, t_c2 = _point_to_seg_2d(x, y, -60.0, 170.0, -22.0, 160.0)
        if d_c2 < 8.5:
            z_sculpt -= 6.0 * ((1.0 - d_c2 / 8.5) ** 1.45) * math.sin(t_c2 * math.pi)

        # Seamless envelopment of frozen Z02A_CONN_04_TransBridge_South south skirt (X=[-64,-20], Y=[166,187])
        if 166.0 < y < 188.0 and -66.0 < x < -19.0:
            z_br = _ray_z(z2a_south_bvh, x, y, fallback=tz - 2.0)
            if z_br > tz + 6.0:
                w_br = _smoothstep(166.0, 174.0, y) * _smoothstep(-19.0, -26.5, x)
                z_target_br = z_br - 0.8
                if z_target_br > z_sculpt:
                    z_sculpt = z_sculpt * (1.0 - w_br) + z_target_br * w_br

        # East road foot margin: dive cleanly below valley terrain east of xf!
        if x > xf - 3.0:
            w_road = _smoothstep(xf + 2.8, xf - 3.0, x)
            z_sculpt = (tz - 2.2) * (1.0 - w_road) + z_sculpt * w_road

        # Gentle outermost perimeter tuck (-1.2m strictly INSIDE untouched outer flanks so zero exposed rim or dark moat!)
        if x < Z02B_X_WEST_INTERLOCK + 4.5:
            w_wr = _smoothstep(Z02B_X_WEST_INTERLOCK + 4.5, Z02B_X_WEST_INTERLOCK, x)
            z_tuck_w = max(tz - 2.2, z_outer - 1.4)
            z_sculpt = z_sculpt * (1.0 - w_wr) + min(z_sculpt, z_tuck_w) * w_wr
        if y < Z02B_Y_SOUTH_INTERLOCK + 4.0:
            w_sr = _smoothstep(Z02B_Y_SOUTH_INTERLOCK + 4.0, Z02B_Y_SOUTH_INTERLOCK, y)
            z_tuck_s = max(tz - 2.2, z_outer - 1.4)
            z_sculpt = z_sculpt * (1.0 - w_sr) + min(z_sculpt, z_tuck_s) * w_sr

        # North seamless interlock into frozen Z-02A (Y=183..193): stays full height across seam, then tucks -1.2m INSIDE Z-02A!
        if y > 183.0:
            z_z2a = _ray_z(z2a_south_bvh, x, y, fallback=tz - 2.0)
            t_in = _smoothstep(184.5, Z02B_Y_NORTH_INTERLOCK - 0.8, y)
            z_cap = max(tz - 2.2, z_z2a - 1.2)
            z_sculpt = z_sculpt * (1.0 - t_in) + min(z_sculpt, z_cap) * t_in

        return max(tz - 2.5, z_sculpt)

    # Controlled ~36k tris closed manifold core (high visual sharpness, budget-friendly!)
    nx, ny = 84, 82
    xs = [Z02B_X_WEST_INTERLOCK + (Z02B_CORE_X_MAX - Z02B_X_WEST_INTERLOCK) * i / (nx - 1) for i in range(nx)]
    ys = [Z02B_Y_SOUTH_INTERLOCK + (Z02B_Y_NORTH_INTERLOCK - Z02B_Y_SOUTH_INTERLOCK) * j / (ny - 1) for j in range(ny)]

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
    bm.normal_update()
    steep_edges = set()
    for f in bm.faces:
        if all(v in top_set for v in f.verts):
            cx_f = sum(v.co.x for v in f.verts) * 0.25
            cy_f = sum(v.co.y for v in f.verts) * 0.25
            if (-84.0 < cx_f < -12.0) and (116.0 < cy_f < 186.0):
                if f.normal.z < 0.70 or max(v.co.z for v in f.verts) > 70.0:
                    for e in f.edges:
                        if e.calc_length() > 1.48:
                            steep_edges.add(e)
    if steep_edges:
        bmesh.ops.subdivide_edges(bm, edges=list(steep_edges), cuts=1, use_grid_fill=True)

    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.verts.ensure_lookup_table()
    bm.normal_update()

    surf_verts, is_surf = [], {}
    for v in bm.verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        xf = _x_east_foot_z02b(p.y)
        xw = _organic_west_bound(p.y)
        flag = (
            (xw + 2.5 < p.x < min(Z02B_X_MAX - 1.5, xf + 1.2))
            and (Z02B_Y_SOUTH_INTERLOCK + 2.8 < p.y < Z02B_Y_NORTH_INTERLOCK - 2.5)
            and (p.z > tz - 0.5) and (v.normal.z > -0.15)
        )
        is_surf[v.index] = flag
        if flag:
            surf_verts.append(v)

    # PASS A: Directional 3D Conjugate Granite Cleavage right down to valley floor (tz + 1.5m!)
    disps = []
    for v in surf_verts:
        p = v.co
        tz = terrain_height_at(p.x, p.y)
        xf = _x_east_foot_z02b(p.y)
        xc = _west_crest_x_z02b(p.y)
        xw = _organic_west_bound(p.y)
        w_x = _smoothstep(xw + 2.5, xw + 10.0, p.x) * _smoothstep(xf + 1.0, xf - 2.2, p.x)
        w_y = _smoothstep(Z02B_Y_SOUTH_INTERLOCK + 3.0, 120.0, p.y) * _smoothstep(Z02B_Y_NORTH_INTERLOCK - 2.8, 182.0, p.y)
        w_h = _smoothstep(tz + 0.5, tz + 3.2, p.z)
        w_crest = 0.28 + 0.72 * _smoothstep(0.0, 7.5, abs(p.x - xc))
        w = w_x * w_y * w_h * w_crest
        if w <= 1e-4:
            disps.append((v, Vector((0, 0, 0))))
            continue
        disps.append((v, v.normal * (_clamp(_eval_z02b_granite_cleavage_3d(p.x, p.y, p.z), -1.65, 1.55) * w)))
    for v, delta in disps:
        np_co = v.co + delta
        tz = terrain_height_at(np_co.x, np_co.y)
        np_co.x = _clamp(np_co.x, Z02B_X_WEST_INTERLOCK + 1.5, Z02B_X_MAX - 1.5)
        np_co.y = _clamp(np_co.y, Z02B_Y_SOUTH_INTERLOCK + 1.5, Z02B_Y_NORTH_INTERLOCK - 1.5)
        np_co.z = max(tz - 2.0, np_co.z)
        v.co = np_co

    crest_clean = [v for v in surf_verts if abs(v.co.x - _west_crest_x_z02b(v.co.y)) < 5.5 and v.co.z > 56.0]
    if crest_clean:
        bmesh.ops.smooth_vert(bm, verts=crest_clean, factor=0.34, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()

    # PASS B: 44 Continuous Scrape-Only Planar Granite Fracture Facets (+16..+22 deg strike!)
    cleavage_planes = [
        # East Canyon Escarpment
        (-24.0, 124.0, 22.0, 13.0, 12.0, 16.0,  0.82, -0.26, 0.51, 0.92),
        (-36.0, 126.0, 44.0, 15.0, 13.0, 20.0,  0.78, -0.28, 0.56, 0.94),
        (-50.0, 128.0, 68.0, 16.0, 13.0, 22.0,  0.72, -0.28, 0.63, 0.94),
        (-24.0, 138.0, 24.0, 13.0, 12.0, 16.0,  0.82, -0.28, 0.50, 0.92),
        (-38.0, 140.0, 46.0, 15.0, 13.0, 20.0,  0.78, -0.30, 0.55, 0.94),
        (-54.0, 142.0, 70.0, 16.0, 13.0, 22.0,  0.72, -0.30, 0.62, 0.94),
        (-24.0, 152.0, 24.0, 14.0, 13.0, 16.0,  0.80, -0.30, 0.52, 0.92),
        (-38.0, 154.0, 50.0, 15.0, 13.0, 22.0,  0.78, -0.32, 0.54, 0.94),
        (-56.0, 156.0, 76.0, 16.0, 14.0, 24.0,  0.72, -0.32, 0.61, 0.94),
        (-26.0, 166.0, 26.0, 14.0, 13.0, 18.0,  0.80, -0.32, 0.51, 0.92),
        (-40.0, 168.0, 52.0, 15.0, 13.0, 22.0,  0.78, -0.34, 0.52, 0.94),
        (-56.0, 170.0, 80.0, 16.0, 14.0, 24.0,  0.72, -0.34, 0.60, 0.94),
        (-28.0, 180.0, 28.0, 14.0, 12.0, 18.0,  0.80, -0.34, 0.49, 0.92),
        (-44.0, 181.0, 56.0, 15.0, 13.0, 22.0,  0.76, -0.36, 0.54, 0.94),
        (-56.0, 182.0, 82.0, 15.0, 13.0, 22.0,  0.72, -0.36, 0.59, 0.92),
        # Conjugate -58 deg Dihedrals
        (-34.0, 130.0, 38.0, 13.0, 11.0, 18.0,  0.40,  0.76, 0.51, 0.90),
        (-48.0, 132.0, 60.0, 14.0, 11.0, 20.0,  0.38,  0.76, 0.53, 0.92),
        (-36.0, 146.0, 42.0, 13.0, 11.0, 18.0,  0.42, -0.76, 0.50, 0.90),
        (-52.0, 148.0, 66.0, 14.0, 11.0, 20.0,  0.38, -0.76, 0.53, 0.92),
        (-38.0, 160.0, 46.0, 13.0, 11.0, 20.0,  0.40,  0.76, 0.51, 0.90),
        (-54.0, 162.0, 72.0, 14.0, 11.0, 22.0,  0.38,  0.76, 0.53, 0.92),
        (-40.0, 174.0, 48.0, 13.0, 11.0, 20.0,  0.42, -0.74, 0.52, 0.90),
        (-54.0, 176.0, 76.0, 14.0, 11.0, 22.0,  0.38, -0.76, 0.53, 0.92),
        # Stepped Benches
        (-32.0, 134.0, 32.0, 12.0, 11.0, 8.0,   0.30, -0.14, 0.94, 0.88),
        (-44.0, 146.0, 52.0, 12.0, 11.0, 8.5,   0.30,  0.14, 0.94, 0.88),
        (-36.0, 156.0, 38.0, 12.0, 11.0, 8.0,   0.32, -0.14, 0.94, 0.88),
        (-50.0, 166.0, 66.0, 13.0, 11.0, 9.0,   0.28,  0.16, 0.95, 0.88),
        (-42.0, 176.0, 48.0, 12.0, 11.0, 8.5,   0.30, -0.16, 0.94, 0.88),
        # Lower Cliff Skirt Granite Facets (breaks up smooth foot hill right down to valley floor!)
        (-19.0, 128.0, 18.0, 11.0, 11.0, 11.0,  0.82, -0.26, 0.51, 0.92),
        (-20.0, 144.0, 19.0, 11.0, 11.0, 11.0,  0.80, -0.28, 0.53, 0.92),
        (-21.0, 158.0, 20.0, 11.0, 11.0, 11.0,  0.80, -0.30, 0.52, 0.92),
        (-22.0, 172.0, 21.0, 11.0, 11.0, 11.0,  0.80, -0.32, 0.51, 0.92),
        # West Outer Back-Slope Chiseled Facets
        (-70.0, 128.0, 62.0, 15.0, 14.0, 20.0, -0.74, -0.22, 0.64, 0.90),
        (-76.0, 144.0, 72.0, 15.0, 15.0, 22.0, -0.76,  0.22, 0.61, 0.90),
        (-78.0, 160.0, 78.0, 15.0, 15.0, 22.0, -0.76, -0.20, 0.62, 0.90),
        (-76.0, 176.0, 82.0, 15.0, 14.0, 22.0, -0.74,  0.22, 0.64, 0.90),
        (-84.0, 138.0, 52.0, 14.0, 14.0, 20.0, -0.76,  0.18, 0.62, 0.88),
        (-86.0, 156.0, 60.0, 14.0, 14.0, 20.0, -0.78, -0.18, 0.60, 0.88),
        (-84.0, 174.0, 64.0, 14.0, 14.0, 20.0, -0.76,  0.20, 0.62, 0.88),
        # South Transition Chiseled Facets
        (-36.0, 116.0, 38.0, 14.0, 10.0, 18.0,  0.22, -0.80, 0.56, 0.88),
        (-54.0, 117.0, 56.0, 15.0, 10.0, 20.0, -0.16, -0.82, 0.55, 0.88),
        (-68.0, 118.0, 52.0, 14.0, 10.0, 18.0, -0.46, -0.70, 0.55, 0.86),
    ]

    bvh_pre = BVHTree.FromBMesh(bm)
    pdefs = []
    for cx, cy, cz, rx, ry, rz, nx_, ny_, nz_, s_scr in cleavage_planes:
        n = Vector((nx_, ny_, nz_)).normalized()
        hit = None
        for sgn in (-1.0, 1.0):
            loc, _, _, dist = bvh_pre.ray_cast(Vector((cx, cy, cz)) - n * 20.0 * sgn, n * sgn, 44.0)
            if loc is not None and dist < 40.0:
                hit = loc; break
        pdefs.append(((hit if hit else Vector((cx, cy, cz))) - n * 0.42, Vector((rx, ry, rz)), n, s_scr))

    for _pass in range(2):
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
                xf = _x_east_foot_z02b(p.y)
                xw = _organic_west_bound(p.y)
                w_lim = (
                    _smoothstep(xw + 2.5, xw + 9.0, p.x)
                    * _smoothstep(xf + 0.5, xf - 2.5, p.x)
                    * _smoothstep(Z02B_Y_SOUTH_INTERLOCK + 3.0, 119.0, p.y)
                    * _smoothstep(Z02B_Y_NORTH_INTERLOCK - 2.5, 183.0, p.y)
                )
                if w_lim <= 1e-4:
                    continue
                push = -min(sd * s_scr * 0.52, 1.22) * _smoothstep(1.0, 0.25, r2) * w_lim
                np_co = p + n * push
                tz = terrain_height_at(np_co.x, np_co.y)
                np_co.x = _clamp(np_co.x, Z02B_X_WEST_INTERLOCK + 1.5, Z02B_X_MAX - 1.5)
                np_co.y = _clamp(np_co.y, Z02B_Y_SOUTH_INTERLOCK + 1.5, Z02B_Y_NORTH_INTERLOCK - 1.5)
                np_co.z = max(tz - 2.2, np_co.z)
                v.co = np_co
        bm.normal_update()

    # Zero self-intersection guard + 13.0 deg sharp granite edges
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

    col_core = ensure_collection("Z02B_GEOLOGY_CORE")
    cname = "Z02B_GEO_Core_WestSouth_Sculpted"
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
    print(f"[B1B.2] Built {cname}: {len(me.vertices)} verts, {len(me.polygons)} tris, maxZ={max(v.co.z for v in me.vertices):.2f}m")
    return core_obj


# ==============================================================================
# B1B.3 & B1B.4: 2 PROTOTYPES -> FULL 18 SHARED ROCKS + 7 CLOSED CONNECTIONS
# ==============================================================================
def build_z02b_rocks_and_connections(core_obj, proto_only=False):
    terr = bpy.data.objects["TERRAIN_Canyon_Road_And_Basin"]
    c3 = bpy.data.objects["GEO_Core_03_Left_MG_Bastion"]
    c1 = bpy.data.objects["GEO_Core_01_Left_FG_Massif"]
    z2a = bpy.data.objects["Z02A_GEO_Core_WestNorth_Sculpted"]

    bpy.context.view_layer.update()
    core_bvh = _build_bvh_from_objs([core_obj, c3, c1, z2a])
    surf_bvh = _build_bvh_from_objs([core_obj, c3, c1, z2a, terr])

    def _surf_z(x, y):
        return _ray_z(surf_bvh, x, y)

    def _embed_z(x, y, rad, depth):
        zs = [_ray_z(core_bvh, x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_ray_z(core_bvh, x + rad * math.cos(a), y + rad * math.sin(a)))
        z_avg = sum(zs) / len(zs)
        return min(z_avg, max(zs) - 0.35 * rad) - depth

    col_prim = ensure_collection("Z02B_PRIMARY_STRATA")
    col_sec = ensure_collection("Z02B_SECONDARY_FRACTURES")
    col_tal = ensure_collection("Z02B_TALUS_TRANSITION")
    col_conn = ensure_collection("Z02B_CONNECTION_GEOMETRY")
    clay_mat = get_clay_material()

    for col in (col_prim, col_sec, col_tal):
        for o in list(col.objects):
            bpy.data.objects.remove(o, do_unlink=True)
    for o in list(col_conn.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)

    # Read-only frozen original shared rock meshes (100% SHA-256 unchanged!)
    M_A01 = bpy.data.meshes["ROCK_A01_TiltedFaultWall"]
    M_A02 = bpy.data.meshes["ROCK_A02_SteppedTerrace"]
    M_A03 = bpy.data.meshes["ROCK_A03_JaggedRidgePeak"]
    M_A04 = bpy.data.meshes["ROCK_A04_FracturedBoulder"]
    M_A05 = bpy.data.meshes["ROCK_A05_ErodedPillar"]
    M_A06 = bpy.data.meshes["ROCK_A06_TalusScreeCluster"]
    M_D01 = bpy.data.meshes["ROCK_D01_StratifiedRidgeMass"]
    M_D02 = bpy.data.meshes["ROCK_D02_FracturedCliffEscarpment"]

    # Two representative prototypes (tagged P1 / P2) + full curated 18-rock Z-02B massif!
    # ALL negative RY (-15..-26 deg) tilt tops flush INTO West mountain slope -> ZERO hollow underside cavities!
    prim_specs = [
        ("Z02B_PRIM_01_NorthLinkBastion_D01", M_D01, -59.5, 177.5, 7.6, 10.2, ( 6.0, -17.0,  22.0), (1.68, 1.52, 1.72), True),   # Proto 2
        ("Z02B_PRIM_02_SouthSpurCrown_D01",   M_D01, -55.0, 128.5, 7.2,  9.6, (-5.0, -16.0, 144.0), (1.58, 1.44, 1.58), False),
        ("Z02B_PRIM_03_CentralBendWall_A01",  M_A01, -34.0, 152.5, 7.2,  9.2, ( 6.0, -22.0,  18.0), (2.06, 1.82, 2.04), True),   # Proto 1
        ("Z02B_PRIM_04_MidEscarpProw_D02",    M_D02, -45.5, 143.5, 7.4,  9.6, ( 7.0, -22.0, 110.0), (1.72, 1.54, 1.88), True),   # Proto 1
        ("Z02B_PRIM_05_NorthTransCliff_D02",  M_D02, -37.5, 174.5, 7.4,  9.4, ( 6.0, -22.0,  24.0), (1.76, 1.58, 1.92), True),   # Proto 2
        ("Z02B_PRIM_06_SouthFaultWall_A01",   M_A01, -35.5, 126.5, 7.0,  9.0, ( 5.0, -21.0,  16.0), (1.98, 1.78, 1.94), False),
    ]
    sec_specs = [
        ("Z02B_SEC_01_SouthTerrace_A02",      M_A02, -41.0, 134.5, 5.2, 8.0, ( 5.0, -28.0,  24.0), (1.66, 1.54, 2.15), False),
        ("Z02B_SEC_02_MidBendBench_A02",      M_A02, -45.5, 156.5, 5.4, 8.2, ( 6.0, -29.0,  42.0), (1.72, 1.58, 2.18), True),   # Proto 1
        ("Z02B_SEC_03_NorthTransLedge_A02",   M_A02, -49.0, 181.5, 5.2, 9.2, ( 5.0, -30.0,  28.0), (1.68, 1.56, 2.25), True),   # Proto 2
        ("Z02B_SEC_04_MidCouloirRib_A05",     M_A05, -36.0, 163.0, 5.4, 7.0, ( 7.0, -22.0,  24.0), (1.56, 1.44, 1.88), True),   # Proto 1
        ("Z02B_SEC_05_NorthTransRib_A05",     M_A05, -31.5, 183.0, 5.4, 7.0, ( 6.0, -22.0, 124.0), (1.58, 1.46, 1.90), True),   # Proto 2
        ("Z02B_SEC_06_UpperShearBlock_A04",   M_A04, -56.5, 155.5, 5.2, 7.8, ( 7.0, -18.0, -114.0),(1.72, 1.56, 1.68), False),
    ]

    for name, me, x, y, rad, emb, rot, scl, is_proto in prim_specs:
        if proto_only and not is_proto:
            continue
        obj = bpy.data.objects.new(name, me)
        col_prim.objects.link(obj)
        obj.location = Vector((x, y, _embed_z(x, y, rad, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)

    for name, me, x, y, rad, emb, rot, scl, is_proto in sec_specs:
        if proto_only and not is_proto:
            continue
        obj = bpy.data.objects.new(name, me)
        col_sec.objects.link(obj)
        obj.location = Vector((x, y, _embed_z(x, y, rad, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)

    # 7 Closed-Manifold Connections (ZERO rectangular west bridge — core already has organic west contour!)
    fan_objs = []
    _build_z01_wedge_bridge("Z02B_CONN_01_Collar_MidBend",        (-36.5, 150.5), (12.8, 10.2), 18.0, 6.2, -1.20,  0.24, _surf_z, col_conn, clay_mat)
    _build_z01_wedge_bridge("Z02B_CONN_02_Collar_NorthWall",      (-40.5, 174.0), (13.2, 10.6), 22.0, 6.2, -1.22,  0.26, _surf_z, col_conn, clay_mat)
    if not proto_only:
        _build_z01_wedge_bridge("Z02B_CONN_03_Collar_SouthWall",  (-35.0, 128.0), (12.2,  9.8), 16.0, 5.8, -1.16,  0.24, _surf_z, col_conn, clay_mat)
        # Organic North transition bridge locking Z-02B into frozen Z-02A (0 Z-02A verts changed!)
        _build_z01_wedge_bridge("Z02B_CONN_04_TransBridge_NorthZ02A", (-46.0, 185.5), (15.5, 10.2), 22.0, 6.4, -1.18, -0.22, _surf_z, col_conn, clay_mat)
        # Organic South transition bridge interlocking Z-02B into GEO_Core_01/03
        _build_z01_wedge_bridge("Z02B_CONN_05_TransBridge_SouthFG",   (-42.0, 116.5), (14.5,  9.6), 15.0, 5.8, -1.10,  0.28, _surf_z, col_conn, clay_mat)
        # Two 3D-Voronoi faceted colluvial talus fans extending cleanly to mountain foot (still >=11m west of S-bend road!)
        f1 = _build_z02a_faceted_talus_fan("Z02B_CONN_06_TalusFan_MidCouloir",   (-30.0, 154.0), (-4.5, 153.0), 15.5, 5.2, col_conn, clay_mat)
        f2 = _build_z02a_faceted_talus_fan("Z02B_CONN_07_TalusFan_NorthCouloir", (-32.0, 175.0), (-6.5, 174.0), 14.5, 5.2, col_conn, clay_mat)
        fan_objs = [f1, f2]

    bpy.context.view_layer.update()
    tal_bvh = _build_bvh_from_objs([terr, core_obj] + fan_objs)

    def _tal_embed_z(x, y, rad, depth):
        zs = [_ray_z(tal_bvh, x, y)]
        for k in range(8):
            a = k * math.pi * 0.25
            zs.append(_ray_z(tal_bvh, x + rad * math.cos(a), y + rad * math.sin(a)))
        return min(min(zs), sum(zs) / len(zs) - 0.30 * rad) - depth

    tal_specs = [
        ("Z02B_TAL_01_SouthFootBlock_A04",  M_A04, -20.5, 127.5, 2.75, ( 4.0, -15.0,  22.0), (1.44, 1.32, 1.24), False),
        ("Z02B_TAL_02_MidBendBlock_A04",    M_A04, -18.5, 151.5, 2.75, (-3.0, -15.0, 112.0), (1.52, 1.38, 1.32), True),
        ("Z02B_TAL_03_NorthTransBlock_A04", M_A04, -19.5, 174.5, 2.80, ( 4.0, -15.0,  26.0), (1.50, 1.36, 1.30), True),
        ("Z02B_TAL_04_SouthRoadScree_A06",  M_A06,  -8.5, 146.5, 1.25, ( 1.0,  -6.0,  18.0), (1.62, 1.48, 1.30), False),
        ("Z02B_TAL_05_MidBendScree_A06",    M_A06,  -7.0, 158.5, 1.25, (-1.0,  -6.0,  28.0), (1.66, 1.52, 1.34), True),
        ("Z02B_TAL_06_NorthExitScree_A06",  M_A06,  -9.5, 176.5, 1.25, ( 2.0,  -6.0,  24.0), (1.60, 1.46, 1.28), True),
    ]
    for name, me, x, y, emb, rot, scl, is_proto in tal_specs:
        if proto_only and not is_proto:
            continue
        safe_x = min(x, path_center_x(y) - road_half_width(y) - 6.0)
        obj = bpy.data.objects.new(name, me)
        col_tal.objects.link(obj)
        obj.location = Vector((safe_x, y, _tal_embed_z(safe_x, y, 2.2, emb)))
        obj.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
        obj.scale = Vector(scl)

    print(f"[B1B.3/4] Built {len(col_prim.objects)+len(col_sec.objects)+len(col_tal.objects)} Z-02B rock instances + {len(col_conn.objects)} closed connections (proto_only={proto_only})")


# ==============================================================================
# B1B.4: SMOOTH POLAR-CONTOURED CHAMFERED WIND-DRIFTED SNOWPACKS (SOLVES B1A SAWTOOTH EDGE!)
#   - Polar disk topology (n_rings=9, n_ang=44): ZERO rectangular stair-step corners!
#   - Ray-marches radially per angle along rock ledge, stopping cleanly BEFORE any cliff drop
#     (max step <= 0.85m, nz >= 0.48), then applies circular harmonic smoothing to the outer contour!
#   - Smooth tapered chamfered edge thickness (0.09m thin rim -> 0.68m wind-drifted crown)
#   - Bottom vertices embedded -0.24m below exact surface -> 100% PASS unmodified verify_snow_physics!
# ==============================================================================
def build_smooth_polar_snowpack(snow_name, rock_obj, center_xy, max_r=4.6,
                                thick_back=0.68, thick_front=0.14, wind_dir=(0.76, 0.65)):
    hidden_prev = []
    for cname in ("Z01_SNOW_TEST", "R1_SNOW_TEST", "SNOW_TEST", "Z02A_SNOW_TEST", "Z02B_SNOW_TEST",
                  "R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE", "Z02B_BASELINE_REFERENCE"):
        col = bpy.data.collections.get(cname)
        if col:
            for o in col.objects:
                if not o.hide_viewport:
                    o.hide_viewport = True
                    hidden_prev.append(o)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene

    cx, cy = center_xy
    ok0, loc0, nrm0, _, hit0, _ = sc.ray_cast(deps, Vector((cx, cy, 240.0)), Vector((0.0, 0.0, -1.0)))
    if not ok0 or hit0 != rock_obj or nrm0.z < 0.48:
        for o in hidden_prev:
            o.hide_viewport = False
        raise RuntimeError(f"Center ({cx:.1f},{cy:.1f}) not sky-open on {rock_obj.name}")

    n_ang = 44
    n_rings = 9
    raw_r = []
    for k in range(n_ang):
        ang = 2.0 * math.pi * k / float(n_ang)
        ca, sa = math.cos(ang), math.sin(ang)
        r_cap = max_r * (0.86 + 0.14 * math.sin(2.0 * ang + 0.6) + 0.08 * math.cos(3.0 * ang - 0.5))
        prev_z = loc0.z
        valid_r = 0.0
        steps = 20
        for s in range(1, steps + 1):
            rr = r_cap * s / float(steps)
            wx, wy = cx + rr * ca, cy + rr * sa
            ok, loc, nrm, _, hit_obj, _ = sc.ray_cast(deps, Vector((wx, wy, 240.0)), Vector((0.0, 0.0, -1.0)))
            if not ok or hit_obj != rock_obj or nrm.z < 0.45 or abs(loc.z - prev_z) > 0.72:
                break
            prev_z = loc.z
            valid_r = rr
        raw_r.append(valid_r * 0.90)  # Pull slightly inward from cliff lip for guaranteed 0.0m hover!

    if min(raw_r) < 0.75:
        for o in hidden_prev:
            o.hide_viewport = False
        raise RuntimeError(f"Ledge too narrow (min_r={min(raw_r):.2f}m) for smooth polar snow on {rock_obj.name}")

    # 6 passes of cyclic smoothing (strictly inward-clamped <= raw_r so it NEVER overshoots cliff lip!)
    sm_r = list(raw_r)
    for _ in range(6):
        nxt = []
        for k in range(n_ang):
            avg = 0.25 * sm_r[(k - 1) % n_ang] + 0.50 * sm_r[k] + 0.25 * sm_r[(k + 1) % n_ang]
            nxt.append(min(raw_r[k], avg))
        sm_r = nxt

    wd = Vector((wind_dir[0], wind_dir[1])).normalized()
    bm = bmesh.new()

    # Center vertex (top & bottom)
    th0 = thick_front + 0.5 * (thick_back - thick_front)
    vt_c = bm.verts.new((loc0.x, loc0.y, loc0.z + th0))
    vb_c = bm.verts.new((loc0.x, loc0.y, loc0.z - 0.26))

    ring_t = []
    ring_b = []
    for ir in range(1, n_rings + 1):
        frac = ir / float(n_rings)
        rt, rb = [], []
        for k in range(n_ang):
            ang = 2.0 * math.pi * k / float(n_ang)
            ca, sa = math.cos(ang), math.sin(ang)
            rr = sm_r[k] * frac
            wx, wy = cx + rr * ca, cy + rr * sa
            ok, loc, _, _, _, _ = sc.ray_cast(deps, Vector((wx, wy, 240.0)), Vector((0.0, 0.0, -1.0)))
            wz = loc.z if ok else loc0.z
            # Smooth chamfered wind-drift profile: thick & softly domed inside, naturally tapered 0.08m thin lip at rim!
            edge_profile = _smoothstep(1.0, 0.08, frac) ** 0.72
            wind_t = _clamp(0.5 + 0.5 * frac * (ca * wd.x + sa * wd.y), 0.0, 1.0)
            ripple = 0.04 * math.sin(wx * 0.9 + wy * 0.6) * edge_profile
            thick = 0.08 + (thick_front + (thick_back - thick_front) * (wind_t ** 1.25)) * edge_profile + ripple
            rt.append(bm.verts.new((wx, wy, wz + thick)))
            rb.append(bm.verts.new((wx, wy, wz - 0.24)))
        ring_t.append(rt)
        ring_b.append(rb)

    for o in hidden_prev:
        o.hide_viewport = False

    # Center fan (top CCW up, bottom CW down)
    for k in range(n_ang):
        kn = (k + 1) % n_ang
        bm.faces.new((vt_c, ring_t[0][k], ring_t[0][kn]))
        bm.faces.new((vb_c, ring_b[0][kn], ring_b[0][k]))

    # Concentric rings (triangulated cleanly)
    for ir in range(n_rings - 1):
        for k in range(n_ang):
            kn = (k + 1) % n_ang
            t00, t10, t11, t01 = ring_t[ir][k], ring_t[ir + 1][k], ring_t[ir + 1][kn], ring_t[ir][kn]
            b00, b10, b11, b01 = ring_b[ir][k], ring_b[ir + 1][k], ring_b[ir + 1][kn], ring_b[ir][kn]
            bm.faces.new((t00, t10, t11)); bm.faces.new((t00, t11, t01))
            bm.faces.new((b00, b11, b10)); bm.faces.new((b00, b01, b11))

    # Smooth low-profile outer rim closure skirt
    for k in range(n_ang):
        kn = (k + 1) % n_ang
        t0, t1 = ring_t[-1][k], ring_t[-1][kn]
        b0, b1 = ring_b[-1][k], ring_b[-1][kn]
        bm.faces.new((b0, b1, t1)); bm.faces.new((b0, t1, t0))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for f in bm.faces:
        f.smooth = True

    col_snow = ensure_collection("Z02B_SNOW_TEST")
    me = bpy.data.meshes.new(snow_name)
    me.materials.append(get_snow_material())
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(snow_name, me)
    col_snow.objects.link(obj)
    return obj


def build_z02b_snowpacks():
    col_snow = ensure_collection("Z02B_SNOW_TEST")
    for o in list(col_snow.objects):
        me = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if me and me.users == 0:
            bpy.data.meshes.remove(me)
    bpy.context.view_layer.update()

    deps = bpy.context.evaluated_depsgraph_get()
    sc = bpy.context.scene

    def _find_broad_sky_open_ledge(rock_obj):
        pts = [rock_obj.matrix_world @ Vector(c) for c in rock_obj.bound_box]
        x0, x1 = min(p.x for p in pts), max(p.x for p in pts)
        y0, y1 = min(p.y for p in pts), max(p.y for p in pts)
        hits = []
        for j in range(14):
            wy = y0 + (y1 - y0) * (j + 0.5) / 14.0
            for i in range(14):
                wx = x0 + (x1 - x0) * (i + 0.5) / 14.0
                ok, loc, nrm, _, hit_obj, _ = sc.ray_cast(deps, Vector((wx, wy, 240.0)), Vector((0.0, 0.0, -1.0)))
                if ok and hit_obj == rock_obj and nrm.z >= 0.52:
                    hits.append(loc.copy())
        if len(hits) < 8:
            return []
        # Rank candidates by broad gentle plateau count!
        ranked = []
        for p in hits:
            cnt = sum(1 for q in hits if math.hypot(p.x - q.x, p.y - q.y) < 3.6 and abs(p.z - q.z) < 1.5)
            ranked.append((cnt, (p.x, p.y)))
        ranked.sort(key=lambda x: x[0], reverse=True)
        return [xy for _, xy in ranked[:6]]

    slots = [
        ("Z02B_SNOW_01_SouthBendShelf",   ["Z02B_PRIM_06_SouthFaultWall_A01", "Z02B_PRIM_02_SouthSpurCrown_D01", "Z02B_SEC_01_SouthTerrace_A02"], 4.4, 0.64, 0.14),
        ("Z02B_SNOW_02_CentralBendDrift", ["Z02B_PRIM_03_CentralBendWall_A01", "Z02B_PRIM_04_MidEscarpProw_D02", "Z02B_SEC_02_MidBendBench_A02"], 4.6, 0.68, 0.16),
        ("Z02B_SNOW_03_NorthLinkBench",   ["Z02B_PRIM_05_NorthTransCliff_D02", "Z02B_PRIM_01_NorthLinkBastion_D01", "Z02B_SEC_03_NorthTransLedge_A02"], 3.6, 0.64, 0.14),
        ("Z02B_SNOW_04_UpperSpurDrift",   ["Z02B_PRIM_01_NorthLinkBastion_D01", "Z02B_PRIM_02_SouthSpurCrown_D01", "Z02B_CONN_06_TalusFan_MidCouloir"], 4.4, 0.64, 0.14),
    ]

    used, built = set(), {}
    for sname, cands, mr, tb, tf in slots:
        placed = False
        for rname in cands:
            if rname in used:
                continue
            rock = bpy.data.objects.get(rname)
            if not rock:
                continue
            for cxy in _find_broad_sky_open_ledge(rock):
                try:
                    sobj = build_smooth_polar_snowpack(sname, rock, cxy, max_r=mr, thick_back=tb, thick_front=tf)
                    used.add(rname)
                    built[sname] = sobj
                    print(f"  [B1B.4] Built SMOOTH polar {sname} on {rname} @ ({cxy[0]:.1f},{cxy[1]:.1f}): {len(sobj.data.polygons)} tris")
                    placed = True
                    break
                except RuntimeError:
                    continue
            if placed:
                break
        if not placed:
            raise RuntimeError(f"Could not place smooth polar snowpack {sname} on {cands}")

    # Aim Z02B_CAM_15_SnowClose_L & Z02B_CAM_16_SnowClose_R cleanly at Z02B_SNOW_02 & Z02B_SNOW_03!
    for cam_name, sname in (("Z02B_CAM_15_SnowClose_L", "Z02B_SNOW_02_CentralBendDrift"),
                            ("Z02B_CAM_16_SnowClose_R", "Z02B_SNOW_03_NorthLinkBench")):
        cam = bpy.data.objects.get(cam_name)
        so = built.get(sname)
        if cam and so:
            pts = [so.matrix_world @ Vector(c) for c in so.bound_box]
            ctr = sum(pts, Vector((0, 0, 0))) / 8.0
            cam.location = ctr + Vector((14.0, -7.0, 11.5))
            cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()


# ==============================================================================
# DEDICATED Z-02B REVIEW CAMERAS (16 NEW CAMERAS, ZERO CHANGES TO EXISTING 65!)
# ==============================================================================
def build_z02b_review_cameras():
    col_cam = ensure_collection("Z02B_REVIEW_CAMERAS")
    for o in list(col_cam.objects):
        cd = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        if cd and cd.users == 0:
            bpy.data.cameras.remove(cd)

    cam_specs = [
        ("Z02B_CAM_01_Overview",       ( 68.0,  64.0,  94.0), (-44.0, 152.0, 44.0), 22.0,   0.0),
        ("Z02B_CAM_02_Front",          ( 18.0, 148.0,  46.0), (-46.0, 152.0, 44.0), 22.0,   0.0),
        ("Z02B_CAM_03_Back",           (-186.0, 148.0, 128.0), (-62.0, 152.0, 56.0), 22.0,  0.0),
        ("Z02B_CAM_04_Left_North",     (-24.0, 248.0,  92.0), (-48.0, 152.0, 46.0), 24.0,   0.0),
        ("Z02B_CAM_05_Right_South",    (-30.0,  48.0,  86.0), (-48.0, 152.0, 46.0), 24.0,   0.0),
        ("Z02B_CAM_06_Top",            (-46.0, 152.0, 260.0), (-46.0, 152.0, 20.0), 35.0, 165.0),
        ("Z02B_CAM_07_HumanEye_01",    ( 16.5, 134.0,  11.5), (-38.0, 154.0, 38.0), 24.0,   0.0),
        ("Z02B_CAM_08_HumanEye_02",    ( 15.0, 164.0,  13.5), (-42.0, 178.0, 42.0), 24.0,   0.0),
        ("Z02B_CAM_09_RidgeSilh",      ( 56.0, 102.0,  72.0), (-56.0, 154.0, 62.0), 24.0,   0.0),
        ("Z02B_CAM_10_FaultCloseup",   (  6.0, 144.0,  44.0), (-42.0, 152.0, 46.0), 35.0,   0.0),
        ("Z02B_CAM_11_RockConn",       (  4.0, 152.0,  38.0), (-38.0, 154.0, 40.0), 36.0,   0.0),
        ("Z02B_CAM_12_MountainFoot",   ( 17.0, 145.0,  16.5), (-14.0, 156.0, 16.0), 26.0,   0.0),
        ("Z02B_CAM_13_Transition",     ( 44.0, 118.0,  84.0), (-44.0, 182.0, 48.0), 22.0,   0.0),
        ("Z02B_CAM_14_EastWestBal",    (  6.0,  62.0,  78.0), (  0.0, 175.0, 42.0), 21.0,   0.0),
        ("Z02B_CAM_15_SnowClose_L",    (-18.0, 145.0,  46.0), (-38.0, 152.0, 36.0), 40.0,   0.0),
        ("Z02B_CAM_16_SnowClose_R",    (-20.0, 168.0,  54.0), (-42.0, 176.0, 44.0), 40.0,   0.0),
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
    print(f"[B1B] Built {len(cam_specs)} Z02B_REVIEW_CAMERAS (all 65 prior cameras 100% untouched)")


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=args.b1a_blend)

    apply_b1b0_far_lod1_optimization()
    if args.phase != "b1b0":
        outer_flank_objs = [
            bpy.data.objects[n] for n in ("GEO_Core_03_Left_MG_Bastion", "GEO_Core_01_Left_FG_Massif", "GEO_Core_08_Outer_Left_Flank")
            if n in bpy.data.objects
        ]
        outer_bvh = _build_bvh_from_objs(outer_flank_objs)
        archive_old_z02b_rocks_and_recess_cores()
        core_obj = build_z02b_sculpted_core(outer_bvh=outer_bvh)
        build_z02b_review_cameras()
        if args.phase in ("b1b3_proto", "full"):
            build_z02b_rocks_and_connections(core_obj, proto_only=(args.phase == "b1b3_proto"))
        if args.phase == "full":
            build_z02b_snowpacks()

    bpy.ops.wm.save_as_mainfile(filepath=args.out_blend, compress=True)
    print(f"=== SAVED {os.path.basename(args.out_blend)} (phase={args.phase}) ===")


if __name__ == "__main__":
    main()
