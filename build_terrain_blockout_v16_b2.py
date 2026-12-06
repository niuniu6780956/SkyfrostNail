"""
Stage 1.6B.2 — Primary Landform Form Micro-Refinement (Pure White-Model Blockout)
Project: SkyfrostNail (Dragonspine / Snow-Covered Path)
Base: Preserves Stage 1.6B.1 overall layout & 6-massif 3D control-mesh architecture.

Targeted Refinements over Stage 1.6B.1:
  1. Mid-Far & Far Massifs De-"Mantou" (去馒头化):
     - Sharp alpine blade-like peaks, crisp V-notches, angular shoulders & diagonal fault scarps
       on BG1, BG2, BG3 and Left L2 peak — retaining full 3D volumetric depth (>120m thick).
  2. Near-Right Cliff De-Ribbing (右侧断崖去肋条规律感):
     - Replaced repetitive vertical ribs with 4 large-scale asymmetric fractured cliff blocks:
       broad chamfered foreground wall -> deep recessed concave bay -> oblique mid headland -> receding flank.
  3. Midground Basin, Valley Floor & Outcrop Enhancement (中景谷盆与谷底增强):
     - Stronger elevation step between upper-left trail bench (+5.4m), archway drop-off, lower winding swale,
       and lower-right rock rim; natural ground undulations (no blank flat sheet).
     - Bolder, multi-tiered faceted GEO_Midground_Stepped_Outcrop (sharp dome + wide flat rock terrace + front shelf).
  4. Overhead Structure De-Regularization (俯视结构去规则化):
     - Non-uniform spine bends, dramatic spur length/azimuth variance, mixed broad-face vs deep-bay spans,
       and geological domain warping — eliminating comb/accordion pleats in top-down view.

Note on Dimensions:
  All 3D metric coordinates and elevations remain [INFERRED / MODEL DESIGN PARAMETERS]
  based on the 1.75m human scale anchor, NOT official measured game values.

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_blockout_v16_b2.py
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, noise

ROOT = r"D:\Projects\SkyfrostNail"
BLEND_OUT = os.path.join(ROOT, "dragonspine_terrain_blockout_v16_b2.blend")
METRICS_OUT = os.path.join(ROOT, "renders", "stage_1_6b2", "blockout_v16_b2_metrics.json")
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


def geological_strata_offset(pt, strike_dir, dip_angle_deg=50.0, step_size=6.8, amp=1.35, seed_offset=0.0):
    """
    Sharp directional geological fault-plane & rock-slab cleavage.
    Emphasizes crisp angled cliff faces and stepped strata breaks without smooth blunting.
    """
    sd = strike_dir.normalized()
    dip_rad = math.radians(dip_angle_deg)
    strata_n = Vector((sd.x * math.sin(dip_rad), sd.y * math.sin(dip_rad), math.cos(dip_rad))).normalized()
    proj = pt.dot(strata_n) + seed_offset
    phase = (proj % step_size) / step_size
    # Crisp sawtooth scarp + narrow ledge
    strata_step = (phase * 1.65 - 0.82) if phase < 0.78 else (0.46 - (phase - 0.78) * 5.2)

    # Low-frequency quantized block facets (larger rock planes -> less noisy, more architectural geology)
    n1 = noise.noise(pt * 0.032 + Vector((seed_offset, 2.3, -1.7)))
    n2 = noise.noise(pt * 0.072 + Vector((-3.1, seed_offset, 4.9)))
    slab = round(n1 * 3.0) / 3.0 * 0.68 + n2 * 0.32
    return (strata_step * 0.52 + slab * 0.48) * amp


def resample_profile(profile, substeps=2):
    out = []
    for i in range(len(profile) - 1):
        d0, h0 = profile[i]
        d1, h1 = profile[i + 1]
        for s in range(substeps):
            u = s / float(substeps)
            out.append((d0 + (d1 - d0) * u, h0 + (h1 - h0) * u))
    out.append(profile[-1])
    return out


def build_irregular_massif(
    name,
    col,
    mat,
    spine_pts,
    control_ribs,
    back_offset_vec,
    base_z_fn,
    strike_dir,
    dip_deg=52.0,
    strata_amp=1.45,
    seed=0.0,
    sub_ribs_per_span=3,
    profile_substeps=2,
    domain_warp_scale=0.16,
    sharp_crest=True,
    close_volume=True,
):
    """
    Upgraded Stage 1.6B.2 Irregular 3D Geological Control-Mesh Builder.
    Unlike 1.6B.1's automatic alternating spur/gully loop (which created rhythmic ribs in overhead view),
    every control rib is EXPLICITLY authored as a headland, broad chamfered cliff slab, deep recessed bay,
    sharp V-notch, or angled shoulder — completely breaking comb/accordion periodicity!
    """
    def sample_spine(t):
        t = max(0.0, min(1.0, t))
        seg_f = t * (len(spine_pts) - 1)
        idx = min(int(seg_f), len(spine_pts) - 2)
        frac = seg_f - idx
        return spine_pts[idx].lerp(spine_pts[idx + 1], frac)

    key_ribs = []
    for r in sorted(control_ribs, key=lambda x: x["t"]):
        key_ribs.append({
            "t": r["t"],
            "dir": Vector((r["dir"][0], r["dir"][1], 0.0)).normalized(),
            "len": r["len"],
            "profile": resample_profile(r["profile"], profile_substeps),
            "crest_dz": r.get("crest_dz", 0.0),
            "kind": r.get("kind", "slab"),   # 'peak', 'slab', 'bay', 'notch'
            "back_scale": r.get("back_scale", 1.15),
        })

    # Expand with asymmetric angular transitions (sharp creases at peaks/notches, broad planes on slabs)
    ribs = []
    for i in range(len(key_ribs) - 1):
        r0 = key_ribs[i]
        r1 = key_ribs[i + 1]
        for s in range(sub_ribs_per_span):
            u = s / float(sub_ribs_per_span)
            # Crisp angular transition rather than smooth sine wave
            if r0["kind"] == "slab" and r1["kind"] == "bay":
                w = u ** 1.65   # Broad slab holds out, then cuts sharply into recessed bay!
            elif r0["kind"] == "bay" and r1["kind"] == "slab":
                w = 1.0 - (1.0 - u) ** 1.65
            elif r0["kind"] == "peak" or r1["kind"] == "notch":
                w = u ** 1.15
            else:
                w = u

            t_val = r0["t"] + (r1["t"] - r0["t"]) * u
            d_val = (r0["dir"] * (1.0 - w) + r1["dir"] * w).normalized()
            l_val = r0["len"] * (1.0 - w) + r1["len"] * w
            dz_val = r0["crest_dz"] * (1.0 - w) + r1["crest_dz"] * w
            bs_val = r0["back_scale"] * (1.0 - w) + r1["back_scale"] * w
            prof = [
                (p0[0] * (1.0 - w) + p1[0] * w, p0[1] * (1.0 - w) + p1[1] * w)
                for p0, p1 in zip(r0["profile"], r1["profile"])
            ]
            ribs.append({
                "t": t_val, "dir": d_val, "len": l_val,
                "profile": prof, "crest_dz": dz_val, "back_scale": bs_val,
            })
    ribs.append(key_ribs[-1])

    n_front = len(ribs[0]["profile"])
    # Sharper alpine back-slope profile so peaks have knife-like ridges (not rounded domes!)
    back_fracs = (
        [(1.00, 0.00), (0.68, 0.28), (0.36, 0.62), (0.12, 0.88)]
        if sharp_crest else
        [(1.00, 0.00), (0.72, 0.34), (0.44, 0.68), (0.18, 0.90)]
    )
    n_back = len(back_fracs)
    total_cols = n_back + n_front

    bm = bmesh.new()
    grid_verts = []

    for rib in ribs:
        crest = sample_spine(rib["t"]).copy()
        crest.z += rib["crest_dz"]
        f_dir = rib["dir"].normalized()
        b_dir = back_offset_vec.normalized()

        row = []
        back_len = rib["len"] * rib["back_scale"] + 28.0
        back_base_pt = crest + b_dir * back_len
        back_base_z = min(base_z_fn(back_base_pt.x, back_base_pt.y) - 6.0, crest.z - 20.0)

        for bf_d, bf_h in back_fracs:
            pt = crest + b_dir * (back_len * bf_d)
            pt.z = back_base_z + (crest.z - back_base_z) * bf_h
            if bf_d < 0.99:
                wx = noise.noise(Vector((pt.x * 0.018, pt.y * 0.018, seed + 6.1))) * (back_len * domain_warp_scale * 0.7)
                wy = noise.noise(Vector((pt.x * 0.018, pt.y * 0.018, seed + 11.3))) * (back_len * domain_warp_scale * 0.7)
                pt.x += wx
                pt.y += wy
                cl = geological_strata_offset(pt, strike_dir, dip_deg, step_size=8.2, amp=strata_amp * 0.6, seed_offset=seed)
                pt += b_dir * cl * 0.45
                pt.z += cl * 0.35
            row.append(bm.verts.new(pt))

        toe_xy = crest + f_dir * rib["len"]
        toe_z = base_z_fn(toe_xy.x, toe_xy.y) - 1.4

        for p_idx, (pf_d, pf_h) in enumerate(rib["profile"]):
            pt = crest + f_dir * (rib["len"] * pf_d)
            pt.z = toe_z + (crest.z - toe_z) * pf_h
            if 0 < p_idx < n_front - 1:
                # Asymmetric geological domain warp breaks any linear grid/comb structure in overhead view
                wx = noise.noise(Vector((pt.x * 0.020, pt.y * 0.020, seed + 3.7))) * (rib["len"] * domain_warp_scale)
                wy = noise.noise(Vector((pt.x * 0.020, pt.y * 0.020, seed + 9.1))) * (rib["len"] * domain_warp_scale)
                pt.x += wx
                pt.y += wy
                cl = geological_strata_offset(pt, strike_dir, dip_deg, step_size=6.2, amp=strata_amp, seed_offset=seed)
                pt += f_dir * cl * 0.85
                pt.z += cl * 0.45
            elif p_idx == 0:
                cl = geological_strata_offset(pt, strike_dir, dip_deg, step_size=7.4, amp=strata_amp * 0.30, seed_offset=seed)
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
    Enhanced Stage 1.6B.2 Asymmetric Stepped Mountain Pass & Open Basin [INFERRED].
    Fixes:
      - Stronger, crisper elevation step (+5.4m) for upper-left trail bench
      - Natural winding trail swale dropping past the archway into the open basin
      - Distinct lower-right rock terrace rim (+3.2m) & stepped drop-off beyond Y=112m
      - Multi-scale natural terrain undulations so valley floor is never blank/flat
    """
    t_y = max(0.0, min(1.0, (y + 10.0) / 180.0))
    base_z = 14.2 * (1.0 - t_y) ** 1.32 + 1.8

    # 1. Crisp Upper-Left Trail Bench (X < -2.2, Y in [-8..42]) — elevated +5.4m!
    if x < -1.0 and -10.0 < y < 45.0:
        bx = max(0.0, min(1.0, (-1.0 - x) / 5.2))
        by_in = max(0.0, min(1.0, (y + 10.0) / 9.0))
        by_out = max(0.0, min(1.0, (45.0 - y) / 13.0))
        bench_w = (bx * bx * (3.0 - 2.0 * bx)) * by_in * by_out
        base_z += 5.4 * bench_w

    # 2. Winding Lower Trail Swale (subtle natural recessed path from archway -> open basin -> left of outcrop)
    trail_cx = 3.5 + 4.8 * math.sin(max(0.0, y - 10.0) * 0.042) - max(0.0, (y - 60.0) * 0.08)
    dist_trail = abs(x - trail_cx)
    if dist_trail < 12.0 and 12.0 < y < 125.0:
        swale = math.cos((dist_trail / 12.0) * math.pi * 0.5) ** 2
        base_z -= 1.35 * swale

    # 3. Distinct Lower-Right Stepped Rock Terrace / Rim (X > 13, Y in [20..68])
    if x > 12.5 and 18.0 < y < 72.0:
        rx = max(0.0, min(1.0, (x - 12.5) / 8.5))
        ry_in = max(0.0, min(1.0, (y - 18.0) / 10.0))
        ry_out = max(0.0, min(1.0, (72.0 - y) / 15.0))
        base_z += 3.2 * (rx * rx * (3.0 - 2.0 * rx)) * ry_in * ry_out

    # 4. Subtle Mid-Basin Stepped Shelf Drop-Off beyond the midground outcrop (Y > 108m)
    if y > 102.0:
        drop = max(0.0, min(1.0, (y - 102.0) / 22.0))
        base_z -= 2.2 * (drop * drop * (3.0 - 2.0 * drop))

    # 5. Natural asymmetric rocky ground undulations (breaks any flat blank floor!)
    und = noise.noise(Vector((x * 0.036, y * 0.032, 1.4))) * 1.15
    und += noise.noise(Vector((x * 0.082, y * 0.074, -2.3))) * 0.42
    return base_z + und


def build_valley_basin(col, mat):
    """Mesh 1: Enhanced asymmetric stepped valley floor with faceted natural relief."""
    bm = bmesh.new()
    xs = [-48, -36, -26, -19, -14, -10, -7, -4.5, -2.5, -0.5, 1.8, 4.5, 7.5, 11, 15, 19, 24, 30, 37, 45, 55, 69, 85]
    ys = [-16, -8, -2, 4, 10, 16, 22, 28, 34, 41, 48, 56, 65, 75, 86, 98, 111, 125, 142, 162, 188]

    verts = []
    for y in ys:
        row = []
        for x in xs:
            jx = noise.noise(Vector((x * 0.05, y * 0.05, 5.1))) * 0.95 if (-40 < x < 75 and -10 < y < 178) else 0.0
            jy = noise.noise(Vector((x * 0.05, y * 0.05, 8.7))) * 0.95 if (-40 < x < 75 and -10 < y < 178) else 0.0
            px, py = x + jx, y + jy
            pz = valley_floor_z(px, py)
            row.append(bm.verts.new((px, py, pz)))
        verts.append(row)

    for iy in range(len(ys) - 1):
        for ix in range(len(xs) - 1):
            bm.faces.new((verts[iy][ix], verts[iy][ix + 1], verts[iy + 1][ix + 1], verts[iy + 1][ix]))

    # Keep gentle flat-faceted ground shading on steep terrace breaks, smooth overall via flat_shading=False
    return finalize_faceted_mesh(bm, "GEO_Valley_Asymmetric_Basin", col, mat, flat_shading=False, triangulate=True)


def build_left_mountain_massif(col, mat):
    """
    Mesh 2: Left Primary Mountain Massif (De-regularized overhead + sharp L2 Notched Shoulder Peak).
    Uses explicit asymmetric slabs, broad fractured walls, deep V-notch, and bold L2 peak buttress.
    """
    # Non-linear organic bent spine in XY (no straight rail!)
    spine_pts = [
        Vector((-46.0, -8.0, 64.0)),   # t=0.00: towering near-left ridge sweeping off upper-left
        Vector((-36.0, 14.0, 59.5)),   # t=0.16: upper-left angular shoulder
        Vector((-33.0, 38.0, 52.0)),   # t=0.35: mid-near cliff massif
        Vector((-25.5, 58.0, 41.5)),   # t=0.52: stepped descent
        Vector((-27.5, 76.0, 30.5)),   # t=0.67: DEEP SHARP L2 V-NOTCH SADDLE!
        Vector((-20.5, 93.0, 44.5)),   # t=0.81: RAZOR-SHARP L2 NOTCHED SHOULDER PEAK!
        Vector((-15.5, 112.0, 26.5)),  # t=0.91: steep angular fault drop-off
        Vector((-10.5, 134.0, 9.0)),   # t=1.00: rocky toe into open basin
    ]

    # Radically non-uniform control ribs (NO alternating regular comb teeth!)
    control_ribs = [
        {"t": 0.00, "dir": (0.88, 0.47), "len": 32.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.16, 0.76), (0.34, 0.68), (0.56, 0.40), (0.80, 0.16), (1.00, 0.00)]},
        {"t": 0.18, "dir": (0.74, 0.67), "len": 25.0, "kind": "slab", "crest_dz": 1.2,
         "profile": [(0.00, 1.00), (0.18, 0.84), (0.36, 0.78), (0.58, 0.44), (0.82, 0.20), (1.00, 0.00)]},
        {"t": 0.36, "dir": (0.80, 0.60), "len": 30.5, "kind": "peak", "crest_dz": 1.5,
         "profile": [(0.00, 1.00), (0.16, 0.72), (0.38, 0.56), (0.62, 0.34), (0.84, 0.14), (1.00, 0.00)]},
        {"t": 0.50, "dir": (0.62, 0.78), "len": 16.5, "kind": "bay", "crest_dz": -3.2,
         # Deep concave bay receding inward before L2!
         "profile": [(0.00, 1.00), (0.24, 0.64), (0.48, 0.38), (0.70, 0.22), (0.88, 0.09), (1.00, 0.00)]},
        {"t": 0.67, "dir": (0.70, 0.71), "len": 14.5, "kind": "notch", "crest_dz": -1.5,
         # Sharp V-notch saddle!
         "profile": [(0.00, 1.00), (0.26, 0.62), (0.52, 0.38), (0.74, 0.20), (0.90, 0.08), (1.00, 0.00)]},
        {"t": 0.81, "dir": (0.56, 0.83), "len": 33.5, "kind": "peak", "crest_dz": 2.2, "back_scale": 1.35,
         # Iconic L2 sharp shoulder peak & bold diagonal rock buttress jutting into valley!
         "profile": [(0.00, 1.00), (0.14, 0.82), (0.30, 0.58), (0.54, 0.42), (0.76, 0.18), (1.00, 0.00)]},
        {"t": 0.98, "dir": (0.46, 0.89), "len": 21.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.22, 0.64), (0.50, 0.36), (0.76, 0.16), (0.90, 0.05), (1.00, 0.00)]},
    ]

    return build_irregular_massif(
        name="GEO_Left_Mountain_Massif",
        col=col, mat=mat,
        spine_pts=spine_pts, control_ribs=control_ribs,
        back_offset_vec=Vector((-0.90, -0.43, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((0.64, 0.77, 0.0)),
        dip_deg=54.0, strata_amp=1.50, seed=1.8,
        sub_ribs_per_span=3, profile_substeps=2,
        domain_warp_scale=0.18, sharp_crest=True,
    )


def build_right_cliff_massif(col, mat):
    """
    Mesh 3: Right Cliff Massif — DE-RIBBED (去肋条规律感)!
    Replaced 5 repetitive ribs with 4 bold, large-scale fractured geological cliff blocks:
      - Block A (t=0.00..0.28): Massive broad chamfered cliff headland jutting forward
      - Block B (t=0.40..0.52): Dramatic large-scale concave recess / step-back bay (15m vs 31m!)
      - Block C (t=0.66..0.78): Obliquely angled stepped mid-right shoulder buttress
      - Block D (t=0.95..1.00): Wide receding talus flank opening out into basin
    """
    spine_pts = [
        Vector((48.0, 6.0, 54.0)),     # t=0.00: towering near-right cliff
        Vector((41.0, 26.0, 49.5)),    # t=0.22: Block A forward-angled cliff headland
        Vector((50.5, 46.0, 38.5)),    # t=0.45: Block B deep recessed step-back!
        Vector((53.5, 68.0, 34.5)),    # t=0.68: Block C oblique mid-right shoulder
        Vector((68.0, 92.0, 23.5)),    # t=0.86: wide receding flank
        Vector((82.0, 118.0, 11.5)),   # t=1.00: valley opening toe
    ]

    control_ribs = [
        {"t": 0.00, "dir": (-0.84, -0.54), "len": 26.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.16, 0.80), (0.36, 0.62), (0.58, 0.36), (0.80, 0.16), (1.00, 0.00)]},
        {"t": 0.20, "dir": (-0.95, -0.31), "len": 30.0, "kind": "slab", "crest_dz": 1.4, "back_scale": 1.30,
         # Broad massive chamfered foreground cliff slab (holds full width -> NO narrow rib!)
         "profile": [(0.00, 1.00), (0.15, 0.86), (0.30, 0.68), (0.52, 0.38), (0.74, 0.18), (1.00, 0.00)]},
        {"t": 0.31, "dir": (-0.98, -0.18), "len": 27.5, "kind": "slab", "crest_dz": -1.0,
         # Chamfered corner of Block A
         "profile": [(0.00, 1.00), (0.18, 0.78), (0.38, 0.56), (0.60, 0.34), (0.80, 0.14), (1.00, 0.00)]},
        {"t": 0.46, "dir": (-0.92, -0.39), "len": 15.5, "kind": "bay", "crest_dz": -3.5,
         # Dramatic large-scale concave recess / step-back bay!
         "profile": [(0.00, 1.00), (0.24, 0.62), (0.48, 0.36), (0.68, 0.28), (0.86, 0.12), (1.00, 0.00)]},
        {"t": 0.68, "dir": (-0.78, -0.62), "len": 28.5, "kind": "peak", "crest_dz": 1.2,
         # Obliquely rotated mid-right shoulder buttress (breaks parallel alignment!)
         "profile": [(0.00, 1.00), (0.20, 0.74), (0.44, 0.48), (0.68, 0.26), (0.86, 0.11), (1.00, 0.00)]},
        {"t": 0.96, "dir": (-0.68, -0.73), "len": 22.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.26, 0.64), (0.54, 0.36), (0.78, 0.15), (0.92, 0.05), (1.00, 0.00)]},
    ]

    return build_irregular_massif(
        name="GEO_Right_Cliff_Massif",
        col=col, mat=mat,
        spine_pts=spine_pts, control_ribs=control_ribs,
        back_offset_vec=Vector((0.92, 0.39, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((-0.80, -0.60, 0.0)),
        dip_deg=57.0, strata_amp=1.65, seed=6.3,
        sub_ribs_per_span=3, profile_substeps=2,
        domain_warp_scale=0.19, sharp_crest=True,
    )


def build_midground_stepped_outcrop(col, mat):
    """
    Mesh 4: Enhanced Midground Stepped Rock Outcrop (Stronger Presence & Clear Multi-Tiered Facets).
    Crisp faceted angular crest on left (Z~17.5m) + broad flat-topped rock terrace (Z~12.8m) + front rock shelf.
    """
    spine_pts = [
        Vector((4.0, 86.0, 10.5)),
        Vector((12.5, 90.0, 17.6)),   # Sharper, more prominent angular rock crest
        Vector((20.5, 93.5, 14.8)),   # Stepped shoulder drop
        Vector((29.5, 95.5, 12.6)),   # Broad flat-topped stepped rock terrace
        Vector((39.0, 99.0, 8.2)),    # Eastern toe
    ]
    control_ribs = [
        {"t": 0.04, "dir": (-0.42, -0.91), "len": 12.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.24, 0.78), (0.50, 0.48), (0.74, 0.24), (0.90, 0.09), (1.00, 0.00)]},
        {"t": 0.28, "dir": (-0.16, -0.99), "len": 17.5, "kind": "peak", "crest_dz": 0.8,
         # Bold protruding faceted dome with lower front rock shelf!
         "profile": [(0.00, 1.00), (0.22, 0.86), (0.44, 0.54), (0.64, 0.46), (0.82, 0.18), (1.00, 0.00)]},
        {"t": 0.58, "dir": (0.10, -0.99), "len": 16.5, "kind": "slab", "crest_dz": 0.0,
         # Crisp flat-topped stepped rock bench
         "profile": [(0.00, 1.00), (0.38, 0.94), (0.54, 0.60), (0.76, 0.36), (0.90, 0.14), (1.00, 0.00)]},
        {"t": 0.92, "dir": (0.38, -0.92), "len": 13.5, "kind": "slab", "crest_dz": -0.4,
         "profile": [(0.00, 1.00), (0.30, 0.80), (0.56, 0.46), (0.78, 0.22), (0.92, 0.07), (1.00, 0.00)]},
    ]
    return build_irregular_massif(
        name="GEO_Midground_Stepped_Outcrop",
        col=col, mat=mat,
        spine_pts=spine_pts, control_ribs=control_ribs,
        back_offset_vec=Vector((0.0, 1.0, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((0.45, -0.89, 0.0)),
        dip_deg=42.0, strata_amp=0.85, seed=9.7,
        sub_ribs_per_span=3, profile_substeps=2,
        domain_warp_scale=0.14, sharp_crest=True,
    )


def build_far_3d_massifs(col, mat):
    """
    Mesh 5: DE-"MANTOU" Volumetric 3D Far Background Mountain Ranges!
    Sharp Dragonspine alpine language: knife-edge tilted peaks, distinct secondary peaks,
    angular shoulders, deep V-notches, diagonal fault scarps, and >120m true 3D thickness.
    """
    objs = []

    # 5A. BG1: Mid-Far Broken Cliff Escarpment (angular notched cliff band, NOT rounded hill!)
    bg1_spine = [
        Vector((-48.0, 182.0, 29.5)),  # Left high angular cliff shoulder
        Vector((-14.0, 186.0, 23.0)),  # Stepped lower bench
        Vector((14.0, 196.0, 17.0)),   # Deep valley gap / pass notch!
        Vector((44.0, 188.0, 25.5)),   # Sharp mid-right angular cliff crag
        Vector((76.0, 178.0, 31.5)),   # High fractured eastern escarpment peak
        Vector((118.0, 174.0, 21.0)),  # Slanted drop-off
    ]
    bg1_ribs = [
        {"t": 0.02, "dir": (-0.20, -0.98), "len": 44.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.18, 0.88), (0.36, 0.56), (0.64, 0.30), (0.86, 0.12), (1.00, 0.00)]},
        {"t": 0.26, "dir": (-0.06, -0.99), "len": 28.0, "kind": "bay", "crest_dz": -1.5,
         "profile": [(0.00, 1.00), (0.22, 0.74), (0.48, 0.44), (0.74, 0.22), (0.90, 0.09), (1.00, 0.00)]},
        {"t": 0.46, "dir": (0.04, -0.99), "len": 22.0, "kind": "notch", "crest_dz": -2.0,
         "profile": [(0.00, 1.00), (0.28, 0.68), (0.54, 0.38), (0.76, 0.18), (0.90, 0.07), (1.00, 0.00)]},
        {"t": 0.72, "dir": (0.14, -0.99), "len": 42.0, "kind": "peak", "crest_dz": 2.2,
         # Sharp angular escarpment crag
         "profile": [(0.00, 1.00), (0.16, 0.86), (0.34, 0.54), (0.62, 0.28), (0.86, 0.11), (1.00, 0.00)]},
        {"t": 0.96, "dir": (0.28, -0.96), "len": 32.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.24, 0.76), (0.52, 0.44), (0.76, 0.20), (0.90, 0.08), (1.00, 0.00)]},
    ]
    objs.append(build_irregular_massif(
        "GEO_Far_BG1_Escarpment", col, mat, bg1_spine, bg1_ribs,
        back_offset_vec=Vector((0.0, 1.0, 0.0)),
        base_z_fn=lambda x, y: 1.5,
        strike_dir=Vector((0.60, -0.80, 0.0)),
        dip_deg=44.0, strata_amp=1.45, seed=12.9,
        sub_ribs_per_span=3, profile_substeps=2,
        domain_warp_scale=0.15, sharp_crest=True,
    ))

    # 5B. BG2: Far-Left-Center Sharp Tilted Dragonspine Massif (Primary Blade Peak + V-Notch + Secondary Shoulder!)
    bg2_spine = [
        Vector((-28.0, 308.0, 20.0)),  # Western toe
        Vector((6.0, 294.0, 42.0)),    # Steep fractured western shoulder
        Vector((24.0, 290.0, 62.0)),   # PRIMARY SHARP TILTED PEAK (knife-edge wedge!)
        Vector((44.0, 298.0, 44.0)),   # Crisp diagonal fault notch!
        Vector((64.0, 302.0, 52.0)),   # SECONDARY ANGULAR PEAK!
        Vector((98.0, 316.0, 32.0)),   # Long tilted dip-slope shoulder
        Vector((132.0, 330.0, 16.0)),  # Eastern toe
    ]
    bg2_ribs = [
        {"t": 0.05, "dir": (-0.30, -0.95), "len": 52.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.20, 0.72), (0.46, 0.42), (0.74, 0.20), (0.90, 0.07), (1.00, 0.00)]},
        {"t": 0.33, "dir": (-0.14, -0.99), "len": 74.0, "kind": "peak", "crest_dz": 2.5, "back_scale": 1.25,
         # Primary sharp blade peak with steep upper cliff scarp!
         "profile": [(0.00, 1.00), (0.12, 0.80), (0.28, 0.52), (0.56, 0.28), (0.82, 0.11), (1.00, 0.00)]},
        {"t": 0.52, "dir": (0.00, -1.00), "len": 46.0, "kind": "notch", "crest_dz": -3.0,
         # Crisp diagonal fault notch between primary & secondary peak!
         "profile": [(0.00, 1.00), (0.22, 0.66), (0.48, 0.38), (0.74, 0.18), (0.90, 0.07), (1.00, 0.00)]},
        {"t": 0.68, "dir": (0.12, -0.99), "len": 64.0, "kind": "peak", "crest_dz": 1.8,
         # Secondary angular peak & shoulder buttress
         "profile": [(0.00, 1.00), (0.15, 0.82), (0.34, 0.54), (0.62, 0.26), (0.84, 0.10), (1.00, 0.00)]},
        {"t": 0.94, "dir": (0.30, -0.95), "len": 48.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.24, 0.70), (0.52, 0.40), (0.78, 0.18), (0.92, 0.06), (1.00, 0.00)]},
    ]
    objs.append(build_irregular_massif(
        "GEO_Far_BG2_TiltedMassif", col, mat, bg2_spine, bg2_ribs,
        back_offset_vec=Vector((0.08, 0.99, 0.0)),
        base_z_fn=lambda x, y: 0.0,
        strike_dir=Vector((0.76, -0.65, 0.0)),
        dip_deg=48.0, strata_amp=2.15, seed=19.4,
        sub_ribs_per_span=3, profile_substeps=2,
        domain_warp_scale=0.14, sharp_crest=True,
    ))

    # 5C. BG3: Far-Right Sharp Asymmetric Slanted Spire Ridge
    bg3_spine = [
        Vector((84.0, 312.0, 24.0)),
        Vector((110.0, 298.0, 58.0)),   # Sharp tilted spire peak!
        Vector((136.0, 306.0, 40.0)),   # Angular notch
        Vector((160.0, 314.0, 46.0)),   # Secondary stepped shoulder peak
        Vector((196.0, 328.0, 26.0)),
        Vector((228.0, 340.0, 14.0)),
    ]
    bg3_ribs = [
        {"t": 0.04, "dir": (-0.26, -0.96), "len": 50.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.22, 0.74), (0.50, 0.44), (0.76, 0.20), (0.90, 0.07), (1.00, 0.00)]},
        {"t": 0.24, "dir": (-0.10, -0.99), "len": 72.0, "kind": "peak", "crest_dz": 2.4, "back_scale": 1.25,
         "profile": [(0.00, 1.00), (0.12, 0.82), (0.28, 0.52), (0.56, 0.28), (0.82, 0.10), (1.00, 0.00)]},
        {"t": 0.48, "dir": (0.04, -0.99), "len": 46.0, "kind": "notch", "crest_dz": -2.6,
         "profile": [(0.00, 1.00), (0.24, 0.66), (0.50, 0.38), (0.76, 0.18), (0.90, 0.07), (1.00, 0.00)]},
        {"t": 0.66, "dir": (0.16, -0.98), "len": 60.0, "kind": "peak", "crest_dz": 1.5,
         "profile": [(0.00, 1.00), (0.16, 0.80), (0.36, 0.50), (0.64, 0.24), (0.86, 0.09), (1.00, 0.00)]},
        {"t": 0.94, "dir": (0.32, -0.95), "len": 46.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.26, 0.68), (0.54, 0.38), (0.78, 0.18), (0.92, 0.06), (1.00, 0.00)]},
    ]
    objs.append(build_irregular_massif(
        "GEO_Far_BG3_FarRightPeak", col, mat, bg3_spine, bg3_ribs,
        back_offset_vec=Vector((0.14, 0.99, 0.0)),
        base_z_fn=lambda x, y: 0.0,
        strike_dir=Vector((0.72, -0.69, 0.0)),
        dip_deg=50.0, strata_amp=2.10, seed=25.2,
        sub_ribs_per_span=3, profile_substeps=2,
        domain_warp_scale=0.14, sharp_crest=True,
    ))

    return objs


def build_fg_perched_ledge(col, mat):
    """Foreground bottom-left faceted rock ledge framing the bottom-left edge of CAM_RefMatch."""
    spine_pts = [
        Vector((-14.0, 2.5, 22.2)),
        Vector((-7.8, 8.2, 20.6)),
        Vector((-2.6, 10.4, 19.2)),
        Vector((1.4, 9.2, 16.8)),
    ]
    control_ribs = [
        {"t": 0.04, "dir": (0.55, 0.83), "len": 5.8, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.35, 0.92), (0.52, 0.52), (0.72, 0.26), (0.88, 0.10), (1.00, 0.00)]},
        {"t": 0.48, "dir": (0.40, 0.92), "len": 5.5, "kind": "slab", "crest_dz": 0.2,
         "profile": [(0.00, 1.00), (0.38, 0.94), (0.56, 0.50), (0.74, 0.24), (0.90, 0.08), (1.00, 0.00)]},
        {"t": 0.94, "dir": (0.25, 0.96), "len": 5.0, "kind": "slab", "crest_dz": 0.0,
         "profile": [(0.00, 1.00), (0.34, 0.88), (0.54, 0.46), (0.76, 0.22), (0.90, 0.08), (1.00, 0.00)]},
    ]
    return build_irregular_massif(
        "GEO_FG_Perched_Ledge", col, mat, spine_pts, control_ribs,
        back_offset_vec=Vector((-0.3, -0.95, 0.0)),
        base_z_fn=valley_floor_z,
        strike_dir=Vector((0.7, 0.7, 0.0)),
        dip_deg=45.0, strata_amp=0.28, seed=3.1,
        sub_ribs_per_span=2, profile_substeps=2,
        domain_warp_scale=0.10, sharp_crest=False,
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
        sz = valley_floor_z(sx, sy) + 0.14
        m = Matrix.Translation((sx, sy, sz)) @ Matrix.Rotation(math.radians(-14.0), 4, 'Z') @ Matrix.Diagonal((4.0, 0.68, 0.30, 1.0))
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

    sun_data = bpy.data.lights.new("KEY_Sun_Clay", type='SUN')
    sun_data.energy = 3.5
    sun_data.angle = math.radians(1.5)
    sun_obj = bpy.data.objects.new("KEY_Sun_Clay", sun_data)
    sun_obj.rotation_euler = (math.radians(50.0), math.radians(8.0), math.radians(-50.0))
    link_obj(sun_obj, col_cam)

    fill_data = bpy.data.lights.new("FILL_Rim_Clay", type='SUN')
    fill_data.energy = 0.62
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

    # Keep EXACT SAME camera coordinates as Stage 1.6B.1 for 100% honest A/B comparison!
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
    metrics = {"stage": "1.6B.2", "objects": {}, "totals": {"verts": 0, "tris": 0, "non_manifold_edges": 0, "degenerate_faces": 0}}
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

    col_terrain = get_or_create_collection("01_Primary_Landform_V16B2")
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
