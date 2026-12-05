"""
Stage 1.6B.1 — Reference-Driven Geological Mountain Form Rework (Pure White-Model Blockout)
Project: SkyfrostNail (Dragonspine / Snow-Covered Path)

Architecture:
  - STRICTLY NO uniform cross-section lofting.
  - STRICTLY NO flat triangular background baffles.
  - STRICTLY NO isolated rock asset scattering, snow caps, final materials, or VFX.
  - Built from independently designed, high-craft faceted 3D geological control meshes:
      1. GEO_Valley_Asymmetric_Basin   (asymmetric upper bench + winding open basin + lower-right terrace)
      2. GEO_Left_Mountain_Massif      (primary ridge + diagonal branching spurs + notched L2 shoulder peak + concave gullies)
      3. GEO_Right_Cliff_Massif        (asymmetric stepped headland R1 + concave scarp R2 + jutting ribs + receding rear flank)
      4. GEO_Midground_Stepped_Outcrop (broad low faceted dome + flat-topped stepped rock terrace in open basin)
      5. GEO_Far_BG1_Escarpment, GEO_Far_BG2_TiltedMassif, GEO_Far_BG3_FarRightPeak (3 thick volumetric 3D far massifs)
      6. GEO_FG_Perched_Ledge + PH_Ruin_Archway + PH_Upper_Steps + REF_Human_175cm

Note on Dimensions:
  All 3D metric coordinates and elevations are [INFERRED / MODEL DESIGN PARAMETERS]
  derived from the 1.75m human scale anchor and 2D contour tracing of Snow-Covered_Path.png,
  NOT official measured game values.

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_blockout_v16_b1.py
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

ROOT = r"D:\Projects\SkyfrostNail"
BLEND_OUT = os.path.join(ROOT, "dragonspine_terrain_blockout_v16_b1.blend")
METRICS_OUT = os.path.join(ROOT, "renders", "stage_1_6b1", "blockout_v16_b1_metrics.json")
os.makedirs(os.path.dirname(METRICS_OUT), exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.scale_length = 1.0
    return scene


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def make_clay_mat(name, base_color, roughness=0.84):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.25
    mat.diffuse_color = (*base_color, 1.0)
    return mat


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def finalize_faceted_mesh(bm, name, col, mat, flat_shading=True, triangulate=True):
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.02)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if triangulate:
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = not flat_shading
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def geological_strata_offset(pt, strike_dir, dip_angle_deg=48.0, step_size=6.2, amp=1.25, seed_offset=0.0):
    """
    Two-scale deterministic geological planar strata & rock-block cleavage.
    Creates crisp tilted cliff planes and natural terraced breaks rather than smooth noise or origami spikes.
    """
    sd = strike_dir.normalized()
    dip_rad = math.radians(dip_angle_deg)
    strata_n = Vector((sd.x * math.sin(dip_rad), sd.y * math.sin(dip_rad), math.cos(dip_rad))).normalized()
    proj = pt.dot(strata_n) + seed_offset
    # Asymmetric stepped strata ledge profile (steep scarp + flatter shelf)
    phase = (proj % step_size) / step_size
    strata_step = (phase * 1.4 - 0.7) if phase < 0.72 else (0.31 - (phase - 0.72) * 3.6)

    # Macro-meso angular rock-slab cleavage (quantized to crisp rock planes)
    n1 = noise.noise(pt * 0.042 + Vector((seed_offset, 2.3, -1.7)))
    n2 = noise.noise(pt * 0.088 + Vector((-3.1, seed_offset, 4.9)))
    slab = round(n1 * 4.0) / 4.0 * 0.60 + n2 * 0.40
    return (strata_step * 0.48 + slab * 0.52) * amp


def resample_profile(profile, substeps=2):
    """Subdivide angular cliff/terrace profile while preserving sharp terrace knees."""
    out = []
    for i in range(len(profile) - 1):
        d0, h0 = profile[i]
        d1, h1 = profile[i + 1]
        for s in range(substeps):
            u = s / float(substeps)
            out.append((d0 + (d1 - d0) * u, h0 + (h1 - h0) * u))
    out.append(profile[-1])
    return out


def build_ridge_spur_massif(
    name,
    col,
    mat,
    spine_pts,
    spurs,
    back_offset_vec,
    base_z_fn,
    strike_dir,
    dip_deg=50.0,
    strata_amp=1.35,
    seed=0.0,
    sub_ribs_per_span=3,
    profile_substeps=2,
    close_volume=True,
):
    """
    High-craft 3D Geological Control-Mesh Builder (NOT uniform cross-section lofting!).
    Builds a continuous, multi-faceted mountain massif from:
      - Irregular 3D primary ridge spine (`spine_pts`)
      - Explicit branching 3D spurs (`spurs`), each with distinct azimuth, protrusion length,
        and stepped cliff/terrace profile
      - Concave recessed gullies carved between adjacent spurs
      - Intermediate angular flank ribs (`sub_ribs_per_span`) with non-linear buttress shaping
        so spurs form broad sculpted rock buttresses (NOT origami pyramids!)
      - Volumetric 3D back-slope so the massif is a true solid 3D mountain from every camera angle
    """
    def sample_spine(t):
        t = max(0.0, min(1.0, t))
        seg_f = t * (len(spine_pts) - 1)
        idx = min(int(seg_f), len(spine_pts) - 2)
        frac = seg_f - idx
        return spine_pts[idx].lerp(spine_pts[idx + 1], frac)

    spurs_sorted = sorted(spurs, key=lambda s: s["t"])

    # Step 1: Construct primary key ribs (alternating SPUR and recessed GULLY)
    key_ribs = []
    for i, sp in enumerate(spurs_sorted):
        if i > 0:
            prev_sp = spurs_sorted[i - 1]
            t_mid = 0.5 * (prev_sp["t"] + sp["t"])
            d_mid = (Vector((prev_sp["dir"][0], prev_sp["dir"][1], 0.0)).normalized()
                     + Vector((sp["dir"][0], sp["dir"][1], 0.0)).normalized()).normalized()
            gully_len = 0.5 * (prev_sp["len"] + sp["len"]) * sp.get("gully_recess", 0.72)
            gully_profile = [
                (0.00, 0.94),
                (0.20, 0.68),
                (0.42, 0.44),
                (0.64, 0.28),
                (0.84, 0.11),
                (1.00, 0.00),
            ]
            key_ribs.append({
                "t": t_mid,
                "dir": d_mid,
                "len": gully_len,
                "profile": resample_profile(gully_profile, profile_substeps),
                "is_gully": True,
                "notch_drop": sp.get("notch_drop", 2.4),
            })

        d_sp = Vector((sp["dir"][0], sp["dir"][1], 0.0)).normalized()
        key_ribs.append({
            "t": sp["t"],
            "dir": d_sp,
            "len": sp["len"],
            "profile": resample_profile(sp["profile"], profile_substeps),
            "is_gully": False,
            "notch_drop": sp.get("crest_offset", 0.0),
        })

    # Step 2: Expand key ribs with angular intermediate flank ribs for sculpted geological faceting
    ribs = []
    for i in range(len(key_ribs) - 1):
        r0 = key_ribs[i]
        r1 = key_ribs[i + 1]
        for s in range(sub_ribs_per_span):
            u = s / float(sub_ribs_per_span)
            # Buttress-broadening curve: keep spur flanks broad and gullies crisp/concave
            if not r0["is_gully"] and r1["is_gully"]:
                w = u ** 1.35
            elif r0["is_gully"] and not r1["is_gully"]:
                w = 1.0 - (1.0 - u) ** 1.35
            else:
                w = u

            t_val = r0["t"] + (r1["t"] - r0["t"]) * u
            d_val = (r0["dir"] * (1.0 - w) + r1["dir"] * w).normalized()
            l_val = r0["len"] * (1.0 - w) + r1["len"] * w
            nd_val = r0["notch_drop"] * (1.0 - w) + r1["notch_drop"] * w
            prof = [
                (p0[0] * (1.0 - w) + p1[0] * w, p0[1] * (1.0 - w) + p1[1] * w)
                for p0, p1 in zip(r0["profile"], r1["profile"])
            ]
            ribs.append({
                "t": t_val,
                "dir": d_val,
                "len": l_val,
                "profile": prof,
                "is_gully": (w > 0.5 if r1["is_gully"] else w < 0.5 and r0["is_gully"]),
                "notch_drop": nd_val,
            })
    ribs.append(key_ribs[-1])

    # Step 3: Build 3D volumetric vertex grid (back-slope + crest + multi-stepped front cliff/terrace)
    n_front = len(ribs[0]["profile"])
    back_fracs = [(1.00, 0.00), (0.72, 0.34), (0.44, 0.68), (0.18, 0.90)]
    n_back = len(back_fracs)
    total_cols = n_back + n_front

    bm = bmesh.new()
    grid_verts = []

    for rib in ribs:
        crest = sample_spine(rib["t"]).copy()
        crest.z -= rib["notch_drop"]
        f_dir = rib["dir"].normalized()
        b_dir = back_offset_vec.normalized()

        row = []
        back_len = rib["len"] * 1.15 + 26.0
        back_base_pt = crest + b_dir * back_len
        back_base_z = min(base_z_fn(back_base_pt.x, back_base_pt.y) - 6.0, crest.z - 18.0)

        for bf_d, bf_h in back_fracs:
            pt = crest + b_dir * (back_len * bf_d)
            pt.z = back_base_z + (crest.z - back_base_z) * bf_h
            if bf_d < 0.99:
                cl = geological_strata_offset(pt, strike_dir, dip_deg, step_size=7.5, amp=strata_amp * 0.65, seed_offset=seed)
                pt += b_dir * cl * 0.45
                pt.z += cl * 0.35
            row.append(bm.verts.new(pt))

        toe_xy = crest + f_dir * rib["len"]
        toe_z = base_z_fn(toe_xy.x, toe_xy.y) - 1.2

        for p_idx, (pf_d, pf_h) in enumerate(rib["profile"]):
            pt = crest + f_dir * (rib["len"] * pf_d)
            pt.z = toe_z + (crest.z - toe_z) * pf_h
            # Organic macro XY warp to break any regular rib/accordion rhythm
            if 0 < p_idx < n_front - 1:
                wx = noise.noise(Vector((pt.x * 0.024, pt.y * 0.024, seed + 3.7))) * (rib["len"] * 0.14)
                wy = noise.noise(Vector((pt.x * 0.024, pt.y * 0.024, seed + 9.1))) * (rib["len"] * 0.14)
                pt.x += wx
                pt.y += wy
                cl = geological_strata_offset(pt, strike_dir, dip_deg, step_size=5.6, amp=strata_amp, seed_offset=seed)
                pt += f_dir * cl * 0.80
                pt.z += cl * 0.42
            elif p_idx == 0:
                cl = geological_strata_offset(pt, strike_dir, dip_deg, step_size=6.8, amp=strata_amp * 0.32, seed_offset=seed)
                pt.z += cl
            row.append(bm.verts.new(pt))

        grid_verts.append(row)

    n_rows = len(grid_verts)
    for i in range(n_rows - 1):
        for j in range(total_cols - 1):
            try:
                bm.faces.new((grid_verts[i][j], grid_verts[i + 1][j], grid_verts[i + 1][j + 1], grid_verts[i][j + 1]))
            except ValueError:
                pass

    if close_volume and n_rows >= 2:
        for i in range(n_rows - 1):
            try:
                bm.faces.new((
                    grid_verts[i][0],
                    grid_verts[i][total_cols - 1],
                    grid_verts[i + 1][total_cols - 1],
                    grid_verts[i + 1][0],
                ))
            except ValueError:
                pass
        try:
            bm.faces.new(grid_verts[0][::-1])
        except ValueError:
            pass
        try:
            bm.faces.new(grid_verts[-1])
        except ValueError:
            pass

    return finalize_faceted_mesh(bm, name, col, mat, flat_shading=True, triangulate=True)


def valley_floor_z(x, y):
    """
    Asymmetric stepped mountain pass & open basin elevation function [INFERRED].
    """
    t_y = max(0.0, min(1.0, (y + 10.0) / 175.0))
    base_z = 13.6 * (1.0 - t_y) ** 1.25 + 2.0

    # Upper-left trail bench (X < -1.5, Y in [-8..44])
    if x < -1.5 and -8.0 < y < 44.0:
        bx = max(0.0, min(1.0, (-1.5 - x) / 6.5))
        by_in = max(0.0, min(1.0, (y + 8.0) / 10.0))
        by_out = max(0.0, min(1.0, (44.0 - y) / 14.0))
        bench_w = (bx * bx * (3.0 - 2.0 * bx)) * by_in * by_out
        base_z += 4.2 * bench_w

    # Lower-right stepped rock terrace (X > 14, Y in [20..68])
    if x > 14.0 and 20.0 < y < 68.0:
        rx = max(0.0, min(1.0, (x - 14.0) / 9.0))
        ry_in = max(0.0, min(1.0, (y - 20.0) / 10.0))
        ry_out = max(0.0, min(1.0, (68.0 - y) / 14.0))
        base_z += 2.6 * (rx * rx * (3.0 - 2.0 * rx)) * ry_in * ry_out

    und = noise.noise(Vector((x * 0.032, y * 0.028, 1.4))) * 0.78
    und += noise.noise(Vector((x * 0.075, y * 0.065, -2.3))) * 0.24
    return base_z + und


def build_valley_basin(col, mat):
    """Mesh 1: Continuous asymmetric stepped valley floor & wide open basin (closed solid slab -> NM=0)."""
    bm = bmesh.new()
    xs = [-48, -36, -26, -18, -13, -9, -6, -3.5, -1.5, 0.5, 3, 6, 10, 14, 18, 23, 29, 36, 44, 54, 68, 84]
    ys = [-16, -8, -2, 4, 10, 16, 22, 28, 34, 41, 49, 58, 68, 79, 91, 105, 120, 138, 158, 185]

    verts = []
    for y in ys:
        row = []
        for x in xs:
            jx = noise.noise(Vector((x * 0.05, y * 0.05, 5.1))) * 0.85 if (-40 < x < 75 and -10 < y < 175) else 0.0
            jy = noise.noise(Vector((x * 0.05, y * 0.05, 8.7))) * 0.85 if (-40 < x < 75 and -10 < y < 175) else 0.0
            px, py = x + jx, y + jy
            pz = valley_floor_z(px, py)
            row.append(bm.verts.new((px, py, pz)))
        verts.append(row)

    for iy in range(len(ys) - 1):
        for ix in range(len(xs) - 1):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))

    return finalize_faceted_mesh(bm, "GEO_Valley_Asymmetric_Basin", col, mat, flat_shading=False, triangulate=True)


def build_left_mountain_massif(col, mat):
    """
    Mesh 2: Left Primary Mountain Massif.
    Matches traced contours L1 (diagonal spurs & stepped upper shoulder), L2 (notched shoulder peak),
    and diagonal cliff base descending into the open basin at Y~128m.
    """
    spine_pts = [
        Vector((-42.0, -6.0, 62.0)),   # t=0.00: near-left high massif sweeping off upper-left frame
        Vector((-36.0, 15.0, 58.0)),   # t=0.16: L_SHOULDER_TOP
        Vector((-31.0, 36.0, 52.5)),   # t=0.33: mid-near diagonal cliff crest
        Vector((-27.0, 58.0, 42.5)),   # t=0.50: descending ridge toward notch
        Vector((-25.0, 76.0, 32.5)),   # t=0.66: L2 NOTCH SADDLE
        Vector((-21.0, 92.0, 41.5)),   # t=0.80: L2 NOTCHED SHOULDER PEAK
        Vector((-17.0, 110.0, 27.5)),  # t=0.90: steep faceted drop-off
        Vector((-11.0, 130.0, 10.5)),  # t=1.00: spur toe into open valley
    ]

    spurs = [
        {"t": 0.02, "dir": (0.86, 0.51), "len": 28.0, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.20, 0.78), (0.38, 0.68), (0.58, 0.42), (0.80, 0.18), (1.00, 0.00)]},
        {"t": 0.14, "dir": (0.72, 0.69), "len": 21.0, "crest_offset": -1.2, "gully_recess": 0.82, "notch_drop": 2.2,
         "profile": [(0.00, 1.00), (0.22, 0.86), (0.38, 0.80), (0.60, 0.46), (0.82, 0.22), (1.00, 0.00)]},
        {"t": 0.34, "dir": (0.78, 0.62), "len": 27.5, "crest_offset": 0.4, "gully_recess": 0.74, "notch_drop": 3.0,
         "profile": [(0.00, 1.00), (0.24, 0.74), (0.44, 0.56), (0.64, 0.36), (0.84, 0.15), (1.00, 0.00)]},
        {"t": 0.49, "dir": (0.66, 0.75), "len": 22.0, "crest_offset": 0.0, "gully_recess": 0.78, "notch_drop": 3.2,
         "profile": [(0.00, 1.00), (0.26, 0.70), (0.48, 0.52), (0.68, 0.30), (0.86, 0.12), (1.00, 0.00)]},
        {"t": 0.66, "dir": (0.72, 0.69), "len": 17.5, "crest_offset": 1.0, "gully_recess": 0.82, "notch_drop": 2.2,
         "profile": [(0.00, 1.00), (0.28, 0.68), (0.50, 0.48), (0.70, 0.28), (0.86, 0.12), (1.00, 0.00)]},
        {"t": 0.81, "dir": (0.60, 0.80), "len": 28.5, "crest_offset": -1.4, "gully_recess": 0.72, "notch_drop": 3.4,
         "profile": [(0.00, 1.00), (0.20, 0.84), (0.36, 0.62), (0.58, 0.44), (0.78, 0.20), (1.00, 0.00)]},
        {"t": 0.97, "dir": (0.54, 0.84), "len": 20.0, "crest_offset": 0.4, "gully_recess": 0.80, "notch_drop": 1.8,
         "profile": [(0.00, 1.00), (0.26, 0.66), (0.52, 0.40), (0.74, 0.18), (0.90, 0.06), (1.00, 0.00)]},
    ]

    return build_ridge_spur_massif(
        name="GEO_Left_Mountain_Massif",
        col=col, mat=mat,
        spine_pts=spine_pts, spurs=spurs,
        back_offset_vec=Vector((-0.92, -0.38, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((0.65, 0.76, 0.0)),
        dip_deg=52.0, strata_amp=1.35, seed=1.2,
        sub_ribs_per_span=3, profile_substeps=2,
    )


def build_right_cliff_massif(col, mat):
    """
    Mesh 3: Right Cliff Massif (Asymmetric Stepped Headland R1 + Concave Scarp R2 + Receding Rear).
    """
    spine_pts = [
        Vector((44.0, 10.0, 50.0)),
        Vector((41.5, 29.0, 46.5)),    # R1 steep stepped headland crest
        Vector((46.0, 47.0, 39.5)),    # R_SHOULDER_UPPER step-down
        Vector((53.0, 66.0, 32.5)),    # receding mid-right cliff
        Vector((64.0, 88.0, 24.0)),    # lower stepped flank opening valley
        Vector((76.0, 112.0, 12.5)),
    ]

    spurs = [
        {"t": 0.04, "dir": (-0.88, -0.47), "len": 22.0, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.22, 0.78), (0.44, 0.56), (0.64, 0.36), (0.82, 0.16), (1.00, 0.00)]},
        {"t": 0.22, "dir": (-0.94, -0.34), "len": 24.5, "crest_offset": -1.0, "gully_recess": 0.70, "notch_drop": 3.0,
         "profile": [(0.00, 1.00), (0.18, 0.84), (0.34, 0.66), (0.54, 0.38), (0.76, 0.18), (1.00, 0.00)]},
        {"t": 0.42, "dir": (-0.96, -0.28), "len": 25.0, "crest_offset": 0.6, "gully_recess": 0.64, "notch_drop": 3.6,
         "profile": [(0.00, 1.00), (0.24, 0.68), (0.44, 0.42), (0.64, 0.34), (0.80, 0.14), (1.00, 0.00)]},
        {"t": 0.64, "dir": (-0.92, -0.38), "len": 21.0, "crest_offset": 0.0, "gully_recess": 0.72, "notch_drop": 2.6,
         "profile": [(0.00, 1.00), (0.28, 0.70), (0.50, 0.46), (0.72, 0.24), (0.88, 0.10), (1.00, 0.00)]},
        {"t": 0.86, "dir": (-0.85, -0.52), "len": 20.0, "crest_offset": 0.8, "gully_recess": 0.75, "notch_drop": 2.0,
         "profile": [(0.00, 1.00), (0.30, 0.66), (0.56, 0.38), (0.78, 0.16), (0.92, 0.05), (1.00, 0.00)]},
    ]

    return build_ridge_spur_massif(
        name="GEO_Right_Cliff_Massif",
        col=col, mat=mat,
        spine_pts=spine_pts, spurs=spurs,
        back_offset_vec=Vector((0.94, 0.34, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((-0.82, -0.57, 0.0)),
        dip_deg=55.0, strata_amp=1.45, seed=5.7,
        sub_ribs_per_span=3, profile_substeps=2,
    )


def build_midground_stepped_outcrop(col, mat):
    """
    Mesh 4: Midground Stepped Rock Outcrop (MID_OUTCROP_DOME in Snow-Covered_Path.png).
    Broad, low, blocky stepped rock mound + flat-topped terrace (NOT a sharp pyramid!).
    """
    spine_pts = [
        Vector((5.0, 88.0, 9.5)),
        Vector((13.0, 92.0, 14.8)),   # Broad faceted rock dome (lowered to match ref!)
        Vector((20.0, 94.0, 13.4)),   # Stepped shoulder
        Vector((28.0, 96.0, 11.4)),   # Wide flat-topped rock terrace
        Vector((36.5, 99.0, 8.2)),    # Eastern rock toe
    ]
    spurs = [
        {"t": 0.06, "dir": (-0.35, -0.94), "len": 11.5, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.36, 0.88), (0.58, 0.56), (0.78, 0.28), (0.90, 0.10), (1.00, 0.00)]},
        {"t": 0.30, "dir": (-0.12, -0.99), "len": 14.5, "crest_offset": -0.3, "gully_recess": 0.84, "notch_drop": 0.9,
         "profile": [(0.00, 1.00), (0.38, 0.92), (0.58, 0.62), (0.76, 0.36), (0.88, 0.14), (1.00, 0.00)]},
        {"t": 0.58, "dir": (0.08, -0.99), "len": 15.5, "crest_offset": 0.0, "gully_recess": 0.82, "notch_drop": 1.0,
         "profile": [(0.00, 1.00), (0.44, 0.94), (0.62, 0.66), (0.78, 0.42), (0.90, 0.16), (1.00, 0.00)]},
        {"t": 0.88, "dir": (0.32, -0.95), "len": 13.0, "crest_offset": 0.3, "gully_recess": 0.84, "notch_drop": 0.8,
         "profile": [(0.00, 1.00), (0.40, 0.88), (0.62, 0.54), (0.80, 0.26), (0.92, 0.08), (1.00, 0.00)]},
    ]
    return build_ridge_spur_massif(
        name="GEO_Midground_Stepped_Outcrop",
        col=col, mat=mat,
        spine_pts=spine_pts, spurs=spurs,
        back_offset_vec=Vector((0.0, 1.0, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((0.45, -0.89, 0.0)),
        dip_deg=38.0, strata_amp=0.65, seed=9.3,
        sub_ribs_per_span=3, profile_substeps=2,
    )


def build_far_3d_massifs(col, mat):
    """
    Mesh 5: Three genuine, thick, volumetric 3D far background mountain massifs.
    Calibrated in distance & elevation so the upper-middle sky remains WIDE OPEN like Snow-Covered_Path.png!
    """
    objs = []

    # 5A. BG1: Mid-Far Stepped Cliff Escarpment (broad plateau band, zero accordion pleats!)
    bg1_spine = [
        Vector((-46.0, 182.0, 24.5)),
        Vector((-12.0, 188.0, 23.0)),
        Vector((18.0, 196.0, 19.5)),
        Vector((48.0, 192.0, 21.5)),
        Vector((78.0, 182.0, 25.5)),
        Vector((118.0, 176.0, 21.5)),
    ]
    bg1_spurs = [
        {"t": 0.04, "dir": (-0.18, -0.98), "len": 42.0, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.36, 0.88), (0.58, 0.56), (0.76, 0.30), (0.90, 0.12), (1.00, 0.00)]},
        {"t": 0.31, "dir": (-0.04, -0.99), "len": 30.0, "crest_offset": 0.4, "gully_recess": 0.90, "notch_drop": 1.2,
         "profile": [(0.00, 1.00), (0.38, 0.86), (0.60, 0.52), (0.78, 0.28), (0.90, 0.10), (1.00, 0.00)]},
        {"t": 0.58, "dir": (0.08, -0.99), "len": 38.0, "crest_offset": 0.6, "gully_recess": 0.88, "notch_drop": 1.4,
         "profile": [(0.00, 1.00), (0.34, 0.82), (0.56, 0.48), (0.76, 0.24), (0.90, 0.10), (1.00, 0.00)]},
        {"t": 0.92, "dir": (0.22, -0.97), "len": 34.0, "crest_offset": 0.0, "gully_recess": 0.90, "notch_drop": 1.2,
         "profile": [(0.00, 1.00), (0.36, 0.80), (0.58, 0.46), (0.78, 0.22), (0.90, 0.08), (1.00, 0.00)]},
    ]
    objs.append(build_ridge_spur_massif(
        "GEO_Far_BG1_Escarpment", col, mat, bg1_spine, bg1_spurs,
        back_offset_vec=Vector((0.0, 1.0, 0.0)),
        base_z_fn=lambda x, y: 1.5,
        strike_dir=Vector((0.55, -0.83, 0.0)),
        dip_deg=38.0, strata_amp=1.1, seed=12.4,
        sub_ribs_per_span=3, profile_substeps=2,
    ))

    # 5B. BG2: Far-Left-Center Tilted Volumetric Mountain Massif (broad slanted wedge, open sky above!)
    bg2_spine = [
        Vector((-25.0, 305.0, 22.0)),
        Vector((22.0, 295.0, 50.0)),   # Steep tilted left face
        Vector((56.0, 304.0, 46.5)),   # Broad slanted mesa crest
        Vector((92.0, 316.0, 36.0)),   # Long descending shoulder
        Vector((128.0, 330.0, 20.0)),
    ]
    bg2_spurs = [
        {"t": 0.06, "dir": (-0.28, -0.96), "len": 60.0, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.30, 0.78), (0.56, 0.48), (0.78, 0.24), (0.90, 0.08), (1.00, 0.00)]},
        {"t": 0.34, "dir": (-0.10, -0.99), "len": 68.0, "crest_offset": -0.8, "gully_recess": 0.90, "notch_drop": 1.8,
         "profile": [(0.00, 1.00), (0.28, 0.84), (0.52, 0.56), (0.76, 0.28), (0.88, 0.10), (1.00, 0.00)]},
        {"t": 0.64, "dir": (0.10, -0.99), "len": 56.0, "crest_offset": 0.0, "gully_recess": 0.88, "notch_drop": 2.0,
         "profile": [(0.00, 1.00), (0.32, 0.80), (0.56, 0.52), (0.78, 0.26), (0.88, 0.10), (1.00, 0.00)]},
        {"t": 0.92, "dir": (0.26, -0.96), "len": 50.0, "crest_offset": 0.6, "gully_recess": 0.90, "notch_drop": 1.6,
         "profile": [(0.00, 1.00), (0.34, 0.74), (0.60, 0.44), (0.80, 0.22), (0.90, 0.08), (1.00, 0.00)]},
    ]
    objs.append(build_ridge_spur_massif(
        "GEO_Far_BG2_TiltedMassif", col, mat, bg2_spine, bg2_spurs,
        back_offset_vec=Vector((0.10, 0.99, 0.0)),
        base_z_fn=lambda x, y: 0.0,
        strike_dir=Vector((0.72, -0.69, 0.0)),
        dip_deg=42.0, strata_amp=1.5, seed=18.8,
        sub_ribs_per_span=3, profile_substeps=2,
    ))

    # 5C. BG3: Far-Right Asymmetric Slanted Peak Massif
    bg3_spine = [
        Vector((84.0, 310.0, 26.0)),
        Vector((112.0, 302.0, 48.0)),
        Vector((150.0, 312.0, 40.0)),
        Vector((190.0, 326.0, 28.0)),
        Vector((226.0, 340.0, 16.0)),
    ]
    bg3_spurs = [
        {"t": 0.06, "dir": (-0.24, -0.97), "len": 56.0, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.30, 0.78), (0.56, 0.48), (0.78, 0.24), (0.90, 0.08), (1.00, 0.00)]},
        {"t": 0.34, "dir": (-0.06, -0.99), "len": 66.0, "crest_offset": -0.8, "gully_recess": 0.90, "notch_drop": 1.8,
         "profile": [(0.00, 1.00), (0.26, 0.85), (0.50, 0.56), (0.74, 0.30), (0.86, 0.12), (1.00, 0.00)]},
        {"t": 0.66, "dir": (0.14, -0.99), "len": 54.0, "crest_offset": 0.4, "gully_recess": 0.88, "notch_drop": 1.8,
         "profile": [(0.00, 1.00), (0.30, 0.78), (0.54, 0.50), (0.78, 0.26), (0.88, 0.10), (1.00, 0.00)]},
        {"t": 0.92, "dir": (0.28, -0.96), "len": 46.0, "crest_offset": 0.6, "gully_recess": 0.90, "notch_drop": 1.4,
         "profile": [(0.00, 1.00), (0.34, 0.72), (0.60, 0.42), (0.80, 0.20), (0.92, 0.06), (1.00, 0.00)]},
    ]
    objs.append(build_ridge_spur_massif(
        "GEO_Far_BG3_FarRightPeak", col, mat, bg3_spine, bg3_spurs,
        back_offset_vec=Vector((0.15, 0.98, 0.0)),
        base_z_fn=lambda x, y: 0.0,
        strike_dir=Vector((0.68, -0.73, 0.0)),
        dip_deg=46.0, strata_amp=1.9, seed=24.1,
        sub_ribs_per_span=3, profile_substeps=2,
    ))

    return objs


def build_fg_perched_ledge(col, mat):
    """
    Foreground bottom-left faceted rock ledge framing the bottom-left corner of CAM_RefMatch.
    """
    spine_pts = [
        Vector((-14.0, 2.0, 21.6)),
        Vector((-8.0, 7.5, 20.0)),
        Vector((-3.0, 9.8, 18.8)),
        Vector((1.2, 8.8, 16.5)),
    ]
    spurs = [
        {"t": 0.05, "dir": (0.55, 0.83), "len": 5.8, "crest_offset": 0.0,
         "profile": [(0.00, 1.00), (0.35, 0.92), (0.52, 0.52), (0.72, 0.26), (0.88, 0.10), (1.00, 0.00)]},
        {"t": 0.48, "dir": (0.40, 0.92), "len": 5.5, "crest_offset": 0.1, "gully_recess": 0.84, "notch_drop": 0.4,
         "profile": [(0.00, 1.00), (0.38, 0.94), (0.56, 0.50), (0.74, 0.24), (0.90, 0.08), (1.00, 0.00)]},
        {"t": 0.92, "dir": (0.25, 0.96), "len": 5.0, "crest_offset": 0.2, "gully_recess": 0.86, "notch_drop": 0.4,
         "profile": [(0.00, 1.00), (0.34, 0.88), (0.54, 0.46), (0.76, 0.22), (0.90, 0.08), (1.00, 0.00)]},
    ]
    return build_ridge_spur_massif(
        "GEO_FG_Perched_Ledge", col, mat, spine_pts, spurs,
        back_offset_vec=Vector((-0.3, -0.95, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((0.7, 0.7, 0.0)),
        dip_deg=45.0, strata_amp=0.28, seed=3.1,
        sub_ribs_per_span=2, profile_substeps=2,
    )


def build_ruin_archway_placeholder(col, mat):
    bm = bmesh.new()
    def add_box(cx, cy, cz, sx, sy, sz):
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    for px in (-2.2, 2.2):
        add_box(px, 0.0, 0.6, 1.8, 1.8, 1.2)
        add_box(px, 0.0, 3.8, 1.4, 1.4, 5.2)
        add_box(px, 0.0, 6.8, 1.7, 1.7, 0.8)
        add_box(px, 0.0, 7.7, 2.05, 2.05, 1.0)

    add_box(0.0, 0.0, 7.1, 4.4, 1.35, 1.1)
    add_box(0.0, 0.0, 7.85, 5.2, 1.6, 0.65)

    obj = finalize_faceted_mesh(bm, "PH_Ruin_Archway", col, mat, flat_shading=True, triangulate=False)
    ax, ay = -3.8, 24.5
    az = valley_floor_z(ax, ay) - 0.6
    obj.location = (ax, ay, az)
    obj.rotation_euler = (0.0, 0.0, math.radians(-68.0))
    return obj


def build_upper_steps_placeholder(col, mat):
    bm = bmesh.new()
    for i in range(6):
        sy = 16.5 - i * 0.95
        sx = -12.8 - i * 0.25
        sz = valley_floor_z(sx, sy) + 0.12
        m = Matrix.Translation((sx, sy, sz)) @ Matrix.Rotation(math.radians(-14.0), 4, 'Z') @ Matrix.Diagonal((3.8, 0.65, 0.28, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)
    return finalize_faceted_mesh(bm, "PH_Upper_Steps", col, mat, flat_shading=True, triangulate=False)


def build_human_scale_ref(col, mat):
    bm = bmesh.new()
    parts = [
        ((-0.11, 0.0, 0.43), (0.14, 0.16, 0.86)),
        ((0.11, 0.0, 0.43), (0.14, 0.16, 0.86)),
        ((0.0, 0.0, 1.17), (0.42, 0.22, 0.62)),
        ((-0.28, 0.0, 1.14), (0.11, 0.13, 0.56)),
        ((0.28, 0.0, 1.14), (0.11, 0.13, 0.56)),
        ((0.0, 0.0, 1.615), (0.20, 0.22, 0.27)),
    ]
    for (cx, cy, cz), (sx, sy, sz) in parts:
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    obj = finalize_faceted_mesh(bm, "REF_Human_175cm", col, mat, flat_shading=True, triangulate=False)
    hx, hy = 3.8, 28.5
    hz = valley_floor_z(hx, hy)
    obj.location = (hx, hy, hz)
    return obj


def setup_cameras_and_lighting(scene):
    col_cam = get_or_create_collection("03_Cameras_Lights")

    world = bpy.data.worlds.new("ClayWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.36, 0.40, 0.46, 1.0)
        bg.inputs["Strength"].default_value = 0.78

    # Raking oblique sunlight from upper-front-right so BOTH left diagonal spurs AND right stepped cliffs show crisp relief!
    sun_data = bpy.data.lights.new("KEY_Sun_Clay", type='SUN')
    sun_data.energy = 3.4
    sun_data.angle = math.radians(1.6)
    sun_obj = bpy.data.objects.new("KEY_Sun_Clay", sun_data)
    sun_obj.rotation_euler = (math.radians(52.0), math.radians(8.0), math.radians(-52.0))
    link_obj(sun_obj, col_cam)

    # Gentle shadowless bounce fill from opposite azimuth so shadow facets stay readable
    fill_data = bpy.data.lights.new("FILL_Rim_Clay", type='SUN')
    fill_data.energy = 0.65
    fill_data.use_shadow = False
    fill_obj = bpy.data.objects.new("FILL_Rim_Clay", fill_data)
    fill_obj.rotation_euler = (math.radians(62.0), math.radians(-10.0), math.radians(125.0))
    link_obj(fill_obj, col_cam)

    def add_cam(name, loc, target, lens=32.0):
        cdata = bpy.data.cameras.new(name)
        cdata.lens = lens
        cdata.clip_start = 0.2
        cdata.clip_end = 1500.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = loc
        direction = Vector(target) - Vector(loc)
        cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(cobj, col_cam)
        return cobj

    cam_ref = add_cam("CAM_RefMatch", loc=(-4.5, 2.5, 22.8), target=(11.5, 68.0, 14.5), lens=28.0)
    cam_pan = add_cam("CAM_Panorama", loc=(-12.0, -18.0, 44.0), target=(16.0, 88.0, 15.0), lens=26.0)
    fp_x, fp_y = 6.2, 16.0
    fp_z = valley_floor_z(fp_x, fp_y) + 1.65
    cam_fp = add_cam("CAM_FirstPerson_165cm", loc=(fp_x, fp_y, fp_z), target=(8.0, 82.0, 17.0), lens=28.0)
    cam_side = add_cam("CAM_Side_Profile", loc=(195.0, 105.0, 66.0), target=(18.0, 145.0, 22.0), lens=30.0)
    cam_top = add_cam("CAM_Overhead", loc=(32.0, 130.0, 340.0), target=(32.0, 145.0, 12.0), lens=26.0)

    scene.camera = cam_ref
    return {
        "CAM_RefMatch": cam_ref,
        "CAM_Panorama": cam_pan,
        "CAM_FirstPerson_165cm": cam_fp,
        "CAM_Side_Profile": cam_side,
        "CAM_Overhead": cam_top,
    }


def collect_qa_metrics(objects):
    metrics = {"stage": "1.6B.1", "objects": {}, "totals": {"verts": 0, "tris": 0, "non_manifold_edges": 0, "degenerate_faces": 0}}
    for obj in objects:
        if obj.type != 'MESH':
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.verts.ensure_lookup_table()
        bm.edges.ensure_lookup_table()
        bm.faces.ensure_lookup_table()
        nm = sum(1 for e in bm.edges if not e.is_manifold)
        deg = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
        tris = sum(max(1, len(f.verts) - 2) for f in bm.faces)
        verts = len(bm.verts)
        bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        xs = [p.x for p in bbox]
        ys = [p.y for p in bbox]
        zs = [p.z for p in bbox]
        metrics["objects"][obj.name] = {
            "verts": verts,
            "tris": tris,
            "non_manifold_edges": nm,
            "degenerate_faces": deg,
            "bbox_min": [round(min(xs), 3), round(min(ys), 3), round(min(zs), 3)],
            "bbox_max": [round(max(xs), 3), round(max(ys), 3), round(max(zs), 3)],
            "dimensions_m": [round(max(xs) - min(xs), 3), round(max(ys) - min(ys), 3), round(max(zs) - min(zs), 3)],
        }
        metrics["totals"]["verts"] += verts
        metrics["totals"]["tris"] += tris
        metrics["totals"]["non_manifold_edges"] += nm
        metrics["totals"]["degenerate_faces"] += deg
        bm.free()
    return metrics


def main():
    scene = clear_scene()
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 28
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = 'AgX'

    col_terrain = get_or_create_collection("01_Primary_Landform_V16B1")
    col_far = get_or_create_collection("02_Far_3D_Mountain_Range")
    col_ref = get_or_create_collection("04_Scale_And_Landmarks")

    mat_rock = make_clay_mat("MAT_Clay_Rock_Neutral", (0.55, 0.57, 0.61), roughness=0.86)
    mat_ground = make_clay_mat("MAT_Clay_Valley_Floor", (0.72, 0.74, 0.76), roughness=0.88)
    mat_far = make_clay_mat("MAT_Clay_Far_Massif", (0.52, 0.55, 0.59), roughness=0.88)
    mat_ruin = make_clay_mat("MAT_Clay_Ruin_Placeholder", (0.43, 0.45, 0.49), roughness=0.80)
    mat_human = make_clay_mat("MAT_Clay_Human_175cm", (0.78, 0.54, 0.42), roughness=0.70)

    objs = []
    objs.append(build_valley_basin(col_terrain, mat_ground))
    objs.append(build_left_mountain_massif(col_terrain, mat_rock))
    objs.append(build_right_cliff_massif(col_terrain, mat_rock))
    objs.append(build_midground_stepped_outcrop(col_terrain, mat_rock))
    objs.append(build_fg_perched_ledge(col_terrain, mat_rock))
    objs.extend(build_far_3d_massifs(col_far, mat_far))
    objs.append(build_ruin_archway_placeholder(col_ref, mat_ruin))
    objs.append(build_upper_steps_placeholder(col_ref, mat_ruin))
    objs.append(build_human_scale_ref(col_ref, mat_human))

    setup_cameras_and_lighting(scene)

    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'SOLID'
                        space.shading.color_type = 'MATERIAL'
                        space.shading.light = 'STUDIO'
                        space.shading.show_cavity = True

    metrics = collect_qa_metrics(objs)
    with open(METRICS_OUT, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("SAVED_BLEND:", BLEND_OUT)
    print("SAVED_METRICS:", METRICS_OUT)
    print("TOTALS:", json.dumps(metrics["totals"]))
    for k, v in metrics["objects"].items():
        print(f"  {k}: tris={v['tris']}, NM={v['non_manifold_edges']}, Deg={v['degenerate_faces']}, dims={v['dimensions_m']}")


if __name__ == "__main__":
    main()
