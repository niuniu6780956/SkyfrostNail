"""
Stage 1.6D — Volumetric Snow Reconstruction & Geomorphological Integration (Pure White-Model)
Project: SkyfrostNail (Dragonspine / Snow-Covered Path)
Base: Opens approved Stage 1.6C (`dragonspine_terrain_detail_v16_c.blend`),
      preserving Level-1 silhouettes, canyon layout, 1.75m scale, cameras & base lighting.

Execution Order (Strictly Enforced):
  Phase 1 — Geometry Fixes for Stage 1.6C Remaining Defects (BEFORE any snow!):
            1) Left cliff: bury & bevel-blend GEO_A_Left_MultiCliff_02 cap so it reads as integral strata, not an external attachment.
            2) Right cliff: ground GEO_B_Right_ConcaveBay_02 deeply + add grounded supporting rock plinth underneath overhang root.
            3) Midground outcrop & Frostbearing Tree site: sharpen stepped facets & tighten fractured basalt shard cluster.
            4) Far mountains to valley floor: extend valley floor rear skirt & sink far-massif front toes to eliminate ALL black gaps/seams.
  Phase 2 — Region-Differentiated Volumetric Snow System (Collection: 09_Stage16D_Volumetric_Snow):
            Real closed 3D volumetric snow meshes (NM=0, Deg=0) with slope/support/windward-leeward/concavity
            filtering, rock-embedded boundary skirts (zero floating edges/black gaps), and soft snow vs hard rock contrast:
            - Region A: Peaks & ridges (leeward shoulders thick, windward steep faces & blade crests bare rock)
            - Region B: Cliffs & rock ledges (steep faces bare, snow only on horizontal/stepped ledges; ZERO overhang underside snow)
            - Region C: Foothill drift aprons & sculpted valley snowbanks (clear walkable winding trail!)
            - Region D: Ruin archway cornice/belt/wing-wall snow caps + half-buried upper stone steps
            - Region E: Midground stepped outcrop interlocking snow + light root drifts around Frostbearing Tree shards
  Phase 3 — Two-Tone Neutral Clay White-Model Materials:
            - Bare Rock: Neutral Grey (0.48, 0.50, 0.54)
            - Volumetric Snow: Off-White Neutral Grey (0.85, 0.87, 0.90)
            - Valley Exposed Ground: Mid-Light Neutral Grey (0.64, 0.66, 0.69)

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_snow_v16_d.py
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_detail_v16_c.blend")
HERO_LIB_BLEND = os.path.join(ROOT, "dragonspine_hero_rock_library_v1_5_1.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_snow_v16_d.blend")
METRICS_OUT = os.path.join(ROOT, "renders", "stage_1_6d", "snow_v16_d_metrics.json")
os.makedirs(os.path.dirname(METRICS_OUT), exist_ok=True)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_clay_mat(name, base_color, roughness=0.84):
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.24
    mat.diffuse_color = (*base_color, 1.0)
    return mat


def valley_floor_z(x, y):
    """Exact valley elevation formula (extended cleanly past Y=185m into far basin)."""
    t_y = max(0.0, min(1.0, (y + 10.0) / 180.0))
    base_z = 14.2 * (1.0 - t_y) ** 1.32 + 1.8
    if x < -1.0 and -10.0 < y < 45.0:
        bx = max(0.0, min(1.0, (-1.0 - x) / 5.2))
        by_in = max(0.0, min(1.0, (y + 10.0) / 9.0))
        by_out = max(0.0, min(1.0, (45.0 - y) / 13.0))
        bench_w = (bx * bx * (3.0 - 2.0 * bx)) * by_in * by_out
        base_z += 5.4 * bench_w
    trail_cx = 3.5 + 4.8 * math.sin(max(0.0, y - 10.0) * 0.042) - max(0.0, (y - 60.0) * 0.08)
    dist_trail = abs(x - trail_cx)
    if dist_trail < 12.0 and 12.0 < y < 125.0:
        swale = math.cos((dist_trail / 12.0) * math.pi * 0.5) ** 2
        base_z -= 1.35 * swale
    if x > 12.5 and 18.0 < y < 72.0:
        rx = max(0.0, min(1.0, (x - 12.5) / 8.5))
        ry_in = max(0.0, min(1.0, (y - 18.0) / 10.0))
        ry_out = max(0.0, min(1.0, (72.0 - y) / 15.0))
        base_z += 3.2 * (rx * rx * (3.0 - 2.0 * rx)) * ry_in * ry_out
    if y > 102.0:
        drop = max(0.0, min(1.0, (y - 102.0) / 22.0))
        base_z -= 2.2 * (drop * drop * (3.0 - 2.0 * drop))
    und = noise.noise(Vector((x * 0.036, y * 0.032, 1.4))) * 1.15
    und += noise.noise(Vector((x * 0.082, y * 0.074, -2.3))) * 0.42
    return base_z + und


# ==============================================================================
# PHASE 1: FIX STAGE 1.6C REMAINING GEOMETRY DEFECTS (BEFORE ANY SNOW!)
# ==============================================================================
def fix_stage_16c_geometry(mat_rock):
    """
    Fixes all 4 remaining geometric issues reported in Stage 1.6C review:
      1. Left cliff: bury & shear-blend GEO_A_Left_MultiCliff_02 into mother cliff so zero external bulge remains.
      2. Right cliff: deeply ground GEO_B_Right_ConcaveBay_02 + build supporting stepped rock plinth under overhang root.
      3. Midground outcrop & Frostbearing Tree shards: tighten fractured rock-shard ring & ground deeply.
      4. Far mountains & valley floor: extend valley floor rear skirt to Y=270m & sink far massif toes -> ZERO black seam!
    """
    # --- Fix 1: Left Cliff external-attachment bulge (completely eliminate thumb-like cap!) ---
    mc = bpy.data.objects.get("GEO_A_Left_MultiCliff_02")
    if mc:
        # Scale down slightly and sink deeply into the left mother cliff so only its angled strata ribs emerge flush!
        bm = bmesh.new()
        bm.from_mesh(mc.data)
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((0.76, 0.80, 0.72, 1.0)), verts=bm.verts[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mc.data)
        bm.free()
        mc.location.x -= 8.8
        mc.location.y -= 2.2
        mc.location.z -= 4.2
        mc.rotation_euler.y += math.radians(14.0)

    for nm, dx, dz in (
        ("GEO_A_Left_FaultRib_01", -1.8, -1.2),
        ("GEO_A_Left_FaultRib_03", -1.4, -0.8),
        ("GEO_A_Left_L2_BladePeak_04", -1.2, -1.0),
    ):
        o = bpy.data.objects.get(nm)
        if o:
            o.location.x += dx
            o.location.z += dz

    # --- Fix 2: Right Cliff Overhang & Lower Support Strata ---
    cb = bpy.data.objects.get("GEO_B_Right_ConcaveBay_02")
    if cb:
        # Push deeper into right cliff (+X) & sink lower (-Z) so base is broad & solid (zero narrow neck!)
        cb.location.x += 2.6
        cb.location.z -= 2.4

    # Add grounded stepped rock support plinth directly under right overhang root
    col_right = get_or_create_collection("06_Stage16C_Right_Geology")
    with bpy.data.libraries.load(HERO_LIB_BLEND, link=False) as (df, dt):
        if "DS_Hero_04_SteppedStrataWall_Bare" in df.objects:
            dt.objects = ["DS_Hero_04_SteppedStrataWall_Bare"]
    if dt.objects and dt.objects[0]:
        tpl_obj = dt.objects[0]
        sup_mesh = tpl_obj.data.copy()
        sup_mesh.name = "GEO_B_Right_OverhangSupport_Mesh"
        bpy.data.objects.remove(tpl_obj, do_unlink=True)
        bm = bmesh.new()
        bm.from_mesh(sup_mesh)
        bmesh.ops.transform(bm, matrix=Matrix.Diagonal((1.65, 1.50, 1.55, 1.0)), verts=bm.verts[:])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(sup_mesh)
        bm.free()
        for p in sup_mesh.polygons:
            p.use_smooth = False
        sup = bpy.data.objects.new("GEO_B_Right_OverhangSupport", sup_mesh)
        sx, sy = 31.5, 44.5
        sz = valley_floor_z(sx, sy) - 2.2
        sup.location = (sx, sy, sz)
        sup.rotation_euler = Euler((math.radians(3), math.radians(-8), math.radians(156)), 'XYZ')
        sup.data.materials.append(mat_rock)
        link_obj(sup, col_right)

    # --- Fix 3: Midground Outcrop Fractures & Frostbearing Tree Shard Ring ---
    mid_out = bpy.data.objects.get("GEO_Midground_Stepped_Outcrop")
    if mid_out:
        # Sharpen secondary geological fracture breaks on midground outcrop
        bm = bmesh.new()
        bm.from_mesh(mid_out.data)
        bm.verts.ensure_lookup_table()
        for v in bm.verts:
            if v.co.z > 6.5:
                n = noise.noise(v.co * 0.11 + Vector((2.1, -1.4, 3.7)))
                v.co += v.normal * (round(n * 3.0) / 3.0 * 0.42)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(mid_out.data)
        bm.free()
        for p in mid_out.data.polygons:
            p.use_smooth = False

    # Deeply root all 5 Frostbearing Tree rock shards so zero bases ever float
    for i in range(1, 6):
        sh = bpy.data.objects.get(f"GEO_C_FrostTree_Shard_{i:02d}")
        if sh:
            sh.location.z = valley_floor_z(sh.location.x, sh.location.y) - 1.35

    # --- Fix 4: Eliminate Far Mountain to Valley Floor Black Gap / Discontinuity ---
    valley = bpy.data.objects.get("GEO_Valley_Asymmetric_Basin")
    if valley:
        bm = bmesh.new()
        bm.from_mesh(valley.data)
        bm.verts.ensure_lookup_table()
        # Find rear-most Y row and extrude smoothly back under BG1/BG2 (Y -> 275m) so zero black gap exists!
        max_y = max(v.co.y for v in bm.verts)
        rear_edges = [e for e in bm.edges if e.is_boundary and e.verts[0].co.y > max_y - 4.0 and e.verts[1].co.y > max_y - 4.0]
        if rear_edges:
            ret = bmesh.ops.extrude_edge_only(bm, edges=rear_edges)
            new_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
            for v in new_verts:
                v.co.y += 90.0
                v.co.z = 0.5
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(valley.data)
        bm.free()

    # Sink all far mountain massifs slightly (-2.8m) so their front skirts embed cleanly below the extended basin floor!
    for far_nm in (
        "GEO_Far_BG1_Escarpment",
        "GEO_Far_BG2_TiltedMassif",
        "GEO_Far_BG3_FarRightPeak",
        "GEO_D_Far_BG1_Crag_01",
        "GEO_D_Far_BG2_PrimaryFault_02",
    ):
        fo = bpy.data.objects.get(far_nm)
        if fo:
            fo.location.z -= 2.8


# ==============================================================================
# PHASE 2: REGION-DIFFERENTIATED VOLUMETRIC SNOW SYSTEM
# ==============================================================================
def build_volumetric_snow_for_object(
    src_obj,
    snow_name,
    col_snow,
    mat_snow,
    min_up_dot=0.58,
    wind_dir_xy=(-0.65, -0.76),
    wind_bias=0.14,
    base_thick=0.55,
    max_thick=1.15,
    embed_skirt=0.28,
    min_z=None,
    max_z=None,
    subdiv_cuts=1,
    smooth_iters=2,
    seed=0.0,
):
    """
    Generates a genuine closed 3D volumetric snow mesh (NM=0, Deg=0) over eligible support faces of `src_obj`:
      - Filters by world slope (`normal.z >= min_up_dot`), windward/leeward drift bias, and Z band.
      - Strictly rejects overhang undersides (`normal.z < 0.35`).
      - Pulls outer snow boundaries INWARD & DOWNWARD into the rock (`embed_skirt`) so ZERO black gaps
        or floating snow edges ever appear!
      - Extrudes variable snowdrift volume upward (thick on flat ledges/leeward shoulders, tapering to 0 at edges).
      - Closes underside cleanly inside rock -> 100% manifold solid 3D snow geometry!
    """
    if src_obj is None or src_obj.type != 'MESH':
        return None

    mw = src_obj.matrix_world
    rot_m = mw.to_3x3().normalized()
    w_dir = Vector((wind_dir_xy[0], wind_dir_xy[1], 0.0)).normalized()

    src_bm = bmesh.new()
    src_bm.from_mesh(src_obj.data)
    src_bm.faces.ensure_lookup_table()
    src_bm.verts.ensure_lookup_table()

    # Collect world-space eligible support faces
    eligible_faces = []
    for f in src_bm.faces:
        wn = (rot_m @ f.normal).normalized()
        if wn.z < 0.36:
            continue
        wc = mw @ f.calc_center_median()
        if min_z is not None and wc.z < min_z:
            continue
        if max_z is not None and wc.z > max_z:
            continue
        # Windward/leeward modulation: faces facing INTO wind get higher slope threshold (less snow);
        # leeward faces & sheltered pockets accumulate more snow!
        wind_dot = wn.x * w_dir.x + wn.y * w_dir.y  # >0 = windward, <0 = leeward
        n_mod = noise.noise(wc * 0.045 + Vector((seed, 3.3, -2.1))) * 0.11
        eff_thresh = min_up_dot + wind_dot * wind_bias + n_mod
        if wn.z >= eff_thresh:
            eligible_faces.append(f)

    if not eligible_faces:
        src_bm.free()
        return None

    # Build top surface mesh in world space
    top_bm = bmesh.new()
    vert_map = {}
    for f in eligible_faces:
        new_vs = []
        for v in f.verts:
            if v.index not in vert_map:
                wco = mw @ v.co
                vert_map[v.index] = top_bm.verts.new(wco)
            new_vs.append(vert_map[v.index])
        try:
            top_bm.faces.new(new_vs)
        except ValueError:
            pass
    src_bm.free()

    bmesh.ops.remove_doubles(top_bm, verts=top_bm.verts[:], dist=0.03)
    if len(top_bm.faces) == 0:
        top_bm.free()
        return None

    # Prune tiny isolated 1-2 face snow specks (keeps snow clean and architectural!)
    visited = set()
    islands = []
    for f in top_bm.faces:
        if f in visited:
            continue
        stack = [f]
        comp = []
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            comp.append(cur)
            for e in cur.edges:
                for nf in e.link_faces:
                    if nf not in visited:
                        stack.append(nf)
        islands.append(comp)
    to_del = []
    for comp in islands:
        area = sum(f.calc_area() for f in comp)
        if len(comp) < 2 and area < 1.2:
            to_del.extend(comp)
    if to_del:
        bmesh.ops.delete(top_bm, geom=to_del, context='FACES')
    if len(top_bm.faces) == 0:
        top_bm.free()
        return None

    if subdiv_cuts > 0 and len(top_bm.faces) < 1200:
        bmesh.ops.subdivide_edges(top_bm, edges=top_bm.edges[:], cuts=subdiv_cuts, use_grid_fill=True)
        bmesh.ops.triangulate(top_bm, faces=top_bm.faces[:], quad_method='SHORT_EDGE')

    bmesh.ops.recalc_face_normals(top_bm, faces=top_bm.faces[:])
    top_bm.verts.ensure_lookup_table()
    top_bm.edges.ensure_lookup_table()

    # Identify boundary vertices vs interior vertices
    boundary_verts = set()
    for e in top_bm.edges:
        if e.is_boundary:
            boundary_verts.add(e.verts[0])
            boundary_verts.add(e.verts[1])

    # Compute top-surface displaced positions & buried underside positions
    top_positions = {}
    bot_positions = {}
    for v in top_bm.verts:
        vn = v.normal.normalized() if v.normal.length > 1e-4 else Vector((0, 0, 1))
        if vn.z < 0.0:
            vn = -vn
        if v in boundary_verts:
            # Tuck boundary edge DEEPLY inside rock along -normal & downward -> ZERO cardboard-plate shadow lip or gaps!
            top_positions[v] = v.co - vn * (embed_skirt * 0.95) - Vector((0.0, 0.0, embed_skirt * 0.45))
            bot_positions[v] = v.co - vn * (embed_skirt * 1.65) - Vector((0.0, 0.0, embed_skirt * 0.85))
        else:
            # Interior snowdrift thickness driven by slope flatness + low-freq drift undulation
            flat_w = max(0.25, min(1.0, (vn.z - 0.35) / 0.65))
            drift = 0.5 + 0.5 * noise.noise(v.co * 0.055 + Vector((seed, 1.9, -4.2)))
            thick = base_thick + (max_thick - base_thick) * (flat_w * 0.65 + drift * 0.35)
            up_dir = (Vector((0.0, 0.0, 1.0)) * 0.72 + vn * 0.28).normalized()
            top_positions[v] = v.co + up_dir * thick
            bot_positions[v] = v.co - vn * (embed_skirt * 1.1) - Vector((0.0, 0.0, embed_skirt * 0.4))

    # Apply top positions & gently smooth ONLY interior top vertices (soft snow vs hard rock contrast!)
    for v, pos in top_positions.items():
        v.co = pos
    if smooth_iters > 0:
        interior = [v for v in top_bm.verts if v not in boundary_verts]
        if interior:
            bmesh.ops.smooth_vert(top_bm, verts=interior, factor=0.45, use_axis_x=True, use_axis_y=True, use_axis_z=True)
            if smooth_iters > 1:
                bmesh.ops.smooth_vert(top_bm, verts=interior, factor=0.35, use_axis_x=True, use_axis_y=True, use_axis_z=True)

    # Clean any bowtie vertices (vertices with >2 boundary edges) so extrusion is 100% manifold (NM=0)!
    for _ in range(8):
        bowtie_faces = set()
        for v in top_bm.verts:
            b_edges = [e for e in v.link_edges if e.is_boundary]
            if len(b_edges) > 2 and v.link_faces:
                smallest = min(v.link_faces, key=lambda f: f.calc_area())
                bowtie_faces.add(smallest)
        if not bowtie_faces:
            break
        bmesh.ops.delete(top_bm, geom=list(bowtie_faces), context='FACES')
    if len(top_bm.faces) == 0:
        top_bm.free()
        return None

    # Build closed volumetric snow mesh via bmesh.ops.extrude_face_region -> guarantees 100% manifold winding!
    solid_bm = top_bm.copy()
    top_bm.free()
    solid_bm.verts.ensure_lookup_table()
    solid_bm.faces.ensure_lookup_table()
    orig_verts = list(solid_bm.verts)
    ret = bmesh.ops.extrude_face_region(solid_bm, geom=solid_bm.faces[:])
    extruded_verts = [ele for ele in ret["geom"] if isinstance(ele, bmesh.types.BMVert)]
    # Map extruded verts back to closest original top vert to set buried underside position
    for ev in extruded_verts:
        # Find nearest original vert (initially coincident before moving)
        best_v = min(orig_verts, key=lambda ov: (ov.co - ev.co).length_squared)
        bn = best_v.normal.normalized() if best_v.normal.length > 1e-4 else Vector((0, 0, 1))
        if bn.z < 0.0:
            bn = -bn
        ev.co = ev.co - bn * (embed_skirt * 1.15) - Vector((0.0, 0.0, embed_skirt * 0.55))

    bmesh.ops.remove_doubles(solid_bm, verts=solid_bm.verts[:], dist=0.01)
    bmesh.ops.triangulate(solid_bm, faces=solid_bm.faces[:], quad_method='SHORT_EDGE')
    bmesh.ops.recalc_face_normals(solid_bm, faces=solid_bm.faces[:])

    mesh = bpy.data.meshes.new(snow_name + "_Mesh")
    solid_bm.to_mesh(mesh)
    solid_bm.free()
    for p in mesh.polygons:
        p.use_smooth = True

    snow_obj = bpy.data.objects.new(snow_name, mesh)
    snow_obj.data.materials.append(mat_snow)
    link_obj(snow_obj, col_snow)
    return snow_obj


def build_foothill_and_valley_snow_drifts(col_snow, mat_snow):
    """
    Region C: Sculpted 3D foothill snow-drift aprons & structured valley snowbanks!
      - Connects left & right cliff roots smoothly to the valley floor (varying width & thickness)
      - Creates structured wind-carved snowbanks flanking the winding walkable trail
      - Half-buries outer edges of upper-left stone steps while keeping trail & landmarks clear!
    """
    objs = []

    def build_drift_ribbon(name, spine_pts, half_widths, heights, seed=0.0):
        """Creates a closed volumetric 3D sculpted snowdrift ribbon embedded into valley_floor_z."""
        bm = bmesh.new()
        n_s = len(spine_pts)
        # 5 cross-section stations (-1.0, -0.52, 0.0, +0.52, +1.0)
        fracs = [(-1.0, 0.0), (-0.52, 0.78), (0.0, 1.0), (0.52, 0.72), (1.0, 0.0)]
        top_grid = []
        bot_grid = []

        for i in range(n_s):
            p = Vector(spine_pts[i])
            if i == 0:
                tang = (Vector(spine_pts[1]) - p).normalized()
            elif i == n_s - 1:
                tang = (p - Vector(spine_pts[i - 1])).normalized()
            else:
                tang = (Vector(spine_pts[i + 1]) - Vector(spine_pts[i - 1])).normalized()
            side = Vector((-tang.y, tang.x, 0.0)).normalized()
            hw = half_widths[i]
            h = heights[i]

            t_row = []
            b_row = []
            for f_lat, f_h in fracs:
                px = p.x + side.x * (hw * f_lat)
                py = p.y + side.y * (hw * f_lat)
                gz = valley_floor_z(px, py)
                drift_n = 0.78 + 0.38 * noise.noise(Vector((px * 0.06, py * 0.06, seed)))
                if abs(f_lat) > 0.95:
                    # Edges tuck -0.45m below ground -> ZERO black gaps!
                    tz = gz - 0.35
                else:
                    tz = gz + h * f_h * drift_n
                bz = gz - 1.15
                t_row.append(bm.verts.new((px, py, tz)))
                b_row.append(bm.verts.new((px, py, bz)))
            top_grid.append(t_row)
            bot_grid.append(b_row)

        n_c = len(fracs)
        for i in range(n_s - 1):
            for j in range(n_c - 1):
                bm.faces.new((top_grid[i][j], top_grid[i + 1][j], top_grid[i + 1][j + 1], top_grid[i][j + 1]))
                bm.faces.new((bot_grid[i][j], bot_grid[i][j + 1], bot_grid[i + 1][j + 1], bot_grid[i + 1][j]))
            # Side walls
            bm.faces.new((top_grid[i][0], bot_grid[i][0], bot_grid[i + 1][0], top_grid[i + 1][0]))
            bm.faces.new((top_grid[i][-1], top_grid[i + 1][-1], bot_grid[i + 1][-1], bot_grid[i][-1]))
        # End caps
        for j in range(n_c - 1):
            bm.faces.new((top_grid[0][j], top_grid[0][j + 1], bot_grid[0][j + 1], bot_grid[0][j]))
            bm.faces.new((top_grid[-1][j], bot_grid[-1][j], bot_grid[-1][j + 1], top_grid[-1][j + 1]))

        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = True
        obj = bpy.data.objects.new(name, mesh)
        obj.data.materials.append(mat_snow)
        link_obj(obj, col_snow)
        return obj

    # 1. Left cliff-foot snow-drift apron (bridging left cliff base to upper bench & basin, clear of road!)
    objs.append(build_drift_ribbon(
        "SNOW_C_LeftFoothill_Apron",
        spine_pts=[(-16.0, 18.0, 0), (-14.5, 34.0, 0), (-11.5, 52.0, 0), (-10.0, 72.0, 0), (-7.5, 95.0, 0), (-5.0, 118.0, 0)],
        half_widths=[5.5, 6.2, 7.0, 6.5, 7.5, 6.0],
        heights=[1.35, 1.55, 1.75, 1.45, 1.85, 1.15],
        seed=2.1,
    ))

    # 2. Right cliff-foot snow-drift apron (bridging right cliff base terraces into basin floor)
    objs.append(build_drift_ribbon(
        "SNOW_C_RightFoothill_Apron",
        spine_pts=[(22.0, 18.0, 0), (21.5, 34.0, 0), (24.5, 50.0, 0), (30.0, 68.0, 0), (38.0, 88.0, 0), (46.0, 110.0, 0)],
        half_widths=[6.0, 7.5, 8.2, 8.5, 9.0, 7.5],
        heights=[1.45, 1.70, 1.85, 1.65, 1.55, 1.10],
        seed=5.4,
    ))

    # 3. Upper-left trail edge snowbank (naturally half-burying left edge of PH_Upper_Steps while keeping center steps open!)
    objs.append(build_drift_ribbon(
        "SNOW_D_UpperSteps_HalfBuryBank",
        spine_pts=[(-15.5, 9.0, 0), (-15.0, 14.5, 0), (-14.2, 19.5, 0), (-11.5, 25.5, 0)],
        half_widths=[3.2, 2.8, 3.0, 3.6],
        heights=[0.75, 0.65, 0.72, 0.85],
        seed=8.3,
    ))

    # 4. Midground basin snowbank flanking the right side of the winding trail (keeps trail & Frostbearing Tree site clear!)
    objs.append(build_drift_ribbon(
        "SNOW_C_Basin_RightDriftBank",
        spine_pts=[(12.5, 26.0, 0), (15.0, 40.0, 0), (19.0, 54.0, 0), (23.0, 68.0, 0), (26.0, 80.0, 0)],
        half_widths=[5.5, 6.8, 6.2, 5.8, 6.5],
        heights=[0.85, 1.05, 0.92, 0.88, 1.05],
        seed=11.2,
    ))

    # 5. Midground basin foreground-left snow shelf dropping down past archway
    objs.append(build_drift_ribbon(
        "SNOW_C_Basin_ArchwaySlopeDrift",
        spine_pts=[(-7.0, 16.0, 0), (-6.2, 24.0, 0), (-4.5, 34.0, 0), (-1.5, 46.0, 0)],
        half_widths=[3.5, 2.8, 4.2, 5.0],
        heights=[0.85, 0.60, 0.78, 0.68],
        seed=14.6,
    ))

    return objs


def add_snowrock_closeup_camera():
    """Add CAM_SnowRock_Closeup inspecting archway top/belt snow caps, cliff-base drift & rock-snow junction."""
    col_cam = get_or_create_collection("03_Cameras_Lights")
    old = bpy.data.objects.get("CAM_SnowRock_Closeup")
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    cdata = bpy.data.cameras.new("CAM_SnowRock_Closeup")
    cdata.lens = 32.0
    cdata.clip_start = 0.2
    cdata.clip_end = 1500.0
    cobj = bpy.data.objects.new("CAM_SnowRock_Closeup", cdata)
    cobj.location = Vector((14.0, 11.5, 20.8))
    direction = Vector((-2.5, 25.5, 17.8)) - cobj.location
    cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cobj, col_cam)
    return cobj


def collect_qa_metrics():
    metrics = {
        "stage": "1.6D",
        "snow_objects": {},
        "totals": {"verts": 0, "tris": 0, "non_manifold_edges": 0, "degenerate_faces": 0, "mesh_count": 0, "snow_mesh_count": 0},
    }
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
    snow_names = set(o.name for o in col_snow.objects) if col_snow else set()

    for obj in sorted(bpy.data.objects, key=lambda o: o.name):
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
        metrics["totals"]["verts"] += verts
        metrics["totals"]["tris"] += tris
        metrics["totals"]["non_manifold_edges"] += nm
        metrics["totals"]["degenerate_faces"] += deg
        metrics["totals"]["mesh_count"] += 1
        if obj.name in snow_names:
            metrics["totals"]["snow_mesh_count"] += 1
            metrics["snow_objects"][obj.name] = {
                "verts": verts, "tris": tris, "non_manifold_edges": nm, "degenerate_faces": deg,
            }
        bm.free()
    return metrics


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # Two-tone neutral clay white-model materials (NO final textures/VFX!)
    mat_rock = make_clay_mat("MAT_Clay_Rock_Neutral", (0.48, 0.50, 0.54), roughness=0.87)
    mat_far = make_clay_mat("MAT_Clay_Far_Massif", (0.46, 0.49, 0.53), roughness=0.88)
    mat_ground = make_clay_mat("MAT_Clay_Valley_Floor", (0.66, 0.68, 0.71), roughness=0.88)
    mat_ruin = make_clay_mat("MAT_Clay_Ruin_Placeholder", (0.39, 0.41, 0.45), roughness=0.82)
    mat_snow = make_clay_mat("MAT_Clay_Volumetric_Snow", (0.86, 0.88, 0.91), roughness=0.76)

    # Phase 1: Fix Stage 1.6C geometry defects BEFORE generating any snow!
    fix_stage_16c_geometry(mat_rock)

    # Phase 2: Region-Differentiated Volumetric Snow Generation
    col_snow = get_or_create_collection("09_Stage16D_Volumetric_Snow")

    # Region A — Peaks & Ridges (feathered rock-embedded edges, ZERO cardboard-plate shadow lip, unobstructed REF_Human!)
    snow_targets_peaks = [
        ("GEO_Left_Mountain_Massif", "SNOW_A_LeftMassif_Shoulders", 0.64, (-0.65, -0.76), 0.16, 0.35, 0.90, 0.45, 16.0, None, 1, 1.1),
        ("GEO_Right_Cliff_Massif", "SNOW_A_RightMassif_Shoulders", 0.66, (-0.65, -0.76), 0.14, 0.32, 0.85, 0.45, 16.0, None, 1, 2.3),
        ("GEO_FG_Perched_Ledge", "SNOW_A_FG_Ledge_Cap", 0.74, (-0.65, -0.76), 0.08, 0.08, 0.16, 0.18, 17.5, None, 1, 3.1),
        ("GEO_Far_BG1_Escarpment", "SNOW_A_Far_BG1_Cap", 0.68, (-0.65, -0.76), 0.16, 0.20, 0.58, 0.95, 12.0, None, 1, 4.4),
        ("GEO_Far_BG2_TiltedMassif", "SNOW_A_Far_BG2_Leeward", 0.64, (-0.70, -0.71), 0.20, 0.24, 0.72, 1.05, 16.0, None, 1, 5.7),
        ("GEO_Far_BG3_FarRightPeak", "SNOW_A_Far_BG3_Leeward", 0.66, (-0.70, -0.71), 0.20, 0.22, 0.68, 1.05, 16.0, None, 1, 6.9),
    ]
    for src_nm, sn_nm, dot_t, wdir, wbias, bt, mt, esk, minz, maxz, subc, sd in snow_targets_peaks:
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=wdir, wind_bias=wbias,
            base_thick=bt, max_thick=mt, embed_skirt=esk,
            min_z=minz, max_z=maxz, subdiv_cuts=subc, smooth_iters=2, seed=sd,
        )

    # Region B — Cliff Ledges & Terraces ONLY (steep walls stay bare rock; ZERO snow under overhangs!)
    snow_targets_ledges = [
        ("GEO_A_Left_BaseStrata_05", "SNOW_B_LeftBase_Ledge", 0.68, 0.28, 0.58, 0.22, 7.1),
        ("GEO_B_Right_BaseTerrace_04", "SNOW_B_RightBase_Ledge04", 0.66, 0.30, 0.62, 0.22, 7.5),
        ("GEO_B_Right_BaseTerrace_05", "SNOW_B_RightBase_Ledge05", 0.66, 0.28, 0.58, 0.22, 7.9),
        ("GEO_B_Right_BaseSlab_06", "SNOW_B_RightBase_Slab06", 0.68, 0.24, 0.50, 0.20, 8.3),
        ("GEO_B_Right_OverhangSupport", "SNOW_B_RightOverhang_Plinth", 0.70, 0.25, 0.52, 0.22, 8.7),
        ("GEO_C_Bench_RetainLedge_04", "SNOW_B_BenchRetain_04", 0.68, 0.22, 0.45, 0.18, 9.1),
        ("GEO_C_Bench_RetainLedge_05", "SNOW_B_BenchRetain_05", 0.68, 0.22, 0.45, 0.18, 9.5),
    ]
    for src_nm, sn_nm, dot_t, bt, mt, esk, sd in snow_targets_ledges:
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=(-0.65, -0.76), wind_bias=0.08,
            base_thick=bt, max_thick=mt, embed_skirt=esk,
            subdiv_cuts=0, smooth_iters=2, seed=sd,
        )

    # Region C — Foothill Drift Aprons & Sculpted Valley Snowbanks (clear walkable road!)
    build_foothill_and_valley_snow_drifts(col_snow, mat_snow)

    # Region D — Ruin Archway Caps (bold crisp cornice snow pillows, belt ledges, plinths & wing-wall)
    build_volumetric_snow_for_object(
        bpy.data.objects.get("PH_Ruin_Archway"), "SNOW_D_RuinArchway_Caps", col_snow, mat_snow,
        min_up_dot=0.88, wind_dir_xy=(-0.65, -0.76), wind_bias=0.0,
        base_thick=0.28, max_thick=0.48, embed_skirt=0.14,
        min_z=valley_floor_z(-3.8, 24.5) + 0.3,
        subdiv_cuts=1, smooth_iters=2, seed=10.2,
    )

    # Region E — Midground Stepped Outcrop Snow-Rock Interlocking
    for src_nm, sn_nm, dot_t, bt, mt, sd in (
        ("GEO_Midground_Stepped_Outcrop", "SNOW_E_MidOutcrop_Main", 0.64, 0.38, 0.85, 11.1),
        ("GEO_C_MidOutcrop_Dome_01", "SNOW_E_MidOutcrop_DomeCap", 0.72, 0.30, 0.62, 11.5),
        ("GEO_C_MidOutcrop_Terrace_02", "SNOW_E_MidOutcrop_TerraceCap", 0.66, 0.34, 0.72, 11.9),
        ("GEO_C_MidOutcrop_FrontShelf_03", "SNOW_E_MidOutcrop_ShelfCap", 0.68, 0.24, 0.48, 12.3),
    ):
        build_volumetric_snow_for_object(
            bpy.data.objects.get(src_nm), sn_nm, col_snow, mat_snow,
            min_up_dot=dot_t, wind_dir_xy=(-0.65, -0.76), wind_bias=0.10,
            base_thick=bt, max_thick=mt, embed_skirt=0.24,
            subdiv_cuts=0, smooth_iters=2, seed=sd,
        )

    # Add Stage 1.6D Snow-Rock Close-Up Camera
    add_snowrock_closeup_camera()
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    # Lock viewport shading to SOLID
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                for space in area.spaces:
                    if space.type == 'VIEW_3D':
                        space.shading.type = 'SOLID'
                        space.shading.color_type = 'MATERIAL'
                        space.shading.light = 'STUDIO'
                        space.shading.show_cavity = True

    metrics = collect_qa_metrics()
    with open(METRICS_OUT, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2, ensure_ascii=False)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)
    print("SAVED_METRICS:", METRICS_OUT)
    print("TOTALS:", json.dumps(metrics["totals"]))
    bad_snow = {k: (v["non_manifold_edges"], v["degenerate_faces"]) for k, v in metrics["snow_objects"].items() if v["non_manifold_edges"] > 0 or v["degenerate_faces"] > 0}
    print("BAD_SNOW_MESHES:", bad_snow)


if __name__ == "__main__":
    main()
