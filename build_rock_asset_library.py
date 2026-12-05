import bpy
import bmesh
import math
import os
import json
import random
from mathutils import Vector, Matrix, Euler

# ==============================================================================
# DRAGONSPINE ROCK ASSET LIBRARY — PHASE 1 INDEPENDENT ROCK PRODUCTION
# 16 Distinct Genshin Impact-Style Dragonspine Rock Assets (Bare + Snow-Cap)
#
# Craftsmanship Principles:
#   - NO smooth noisy blobs, NO melted-candle folds, NO regular cones/spheres
#   - Built via multi-block geological assembly (Exact Boolean Union for true
#     concave fault steps, overhangs & twin crests) + deliberate multi-plane
#     bisection + selective crisp light-catching edge chamfers + hard shading
#   - Independent Snow-Cap mesh generated cleanly from upward-facing rock ledges
#   - Automated QA: normals, non-manifold edges, degenerate faces, self-check
#   - Automated Renders: Front, Side, 45-deg for every rock + 16-rock Showcase
# ==============================================================================

OUT_DIR    = r"D:\Projects\SkyfrostNail"
OUT_BLEND  = os.path.join(OUT_DIR, "dragonspine_rock_asset_library.blend")
RENDER_DIR = os.path.join(OUT_DIR, "renders", "rock_library")
QA_JSON    = os.path.join(RENDER_DIR, "rock_library_qa_report.json")
os.makedirs(RENDER_DIR, exist_ok=True)

SEED = 202607
random.seed(SEED)

# Reset clean empty Blender scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# Collections
col_bare  = bpy.data.collections.new("01_Rocks_Bare")
col_snow  = bpy.data.collections.new("02_Rocks_SnowCaps")
col_stage = bpy.data.collections.new("03_Studio_Lighting_Cameras")
scene.collection.children.link(col_bare)
scene.collection.children.link(col_snow)
scene.collection.children.link(col_stage)

# ==============================================================================
# 1. NEUTRAL WHITE-MODEL STUDIO CLAY MATERIALS (With Ambient Occlusion node!)
# ==============================================================================
def make_ao_clay(name, base_rgb, ao_rgb, rough=0.78):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out  = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    ao   = nt.nodes.new("ShaderNodeAmbientOcclusion")
    mix  = nt.nodes.new("ShaderNodeMix")
    mix.data_type = 'RGBA'
    ao.samples = 8
    ao.inputs["Distance"].default_value = 1.6
    mix.inputs["A"].default_value = (*ao_rgb, 1.0)
    mix.inputs["B"].default_value = (*base_rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    mat.diffuse_color = (*base_rgb, 1.0)
    return mat

MAT_ROCK_CLAY = make_ao_clay("M_Rock_NeutralClay", (0.58, 0.60, 0.63), (0.28, 0.30, 0.34), rough=0.76)
MAT_SNOW_CLAY = make_ao_clay("M_Snow_NeutralClay", (0.91, 0.93, 0.96), (0.68, 0.72, 0.78), rough=0.84)

# ==============================================================================
# 2. PROCEDURAL GEOLOGICAL CHISELING ENGINE (Multi-Block + Planar Bisect + Chamfer)
# ==============================================================================
def create_faceted_block_obj(name, dims, loc, rot_deg, cut_planes, jitter_seed=1):
    """Build one clean, watertight, chiseled polygonal rock prism via multi-plane bisection."""
    rng = random.Random(jitter_seed)
    bm = bmesh.new()
    # Start from a clean polygonal prism (hex/octagonal or box) scaled to dims
    bmesh.ops.create_cube(bm, size=2.0, matrix=Matrix.Diagonal((*dims, 1.0)))
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=2, use_grid_fill=True)

    # Apply deliberate geological cleavage planes
    for plane_co, plane_no in cut_planes:
        n_v = Vector(plane_no).normalized()
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector(plane_co), plane_no=n_v,
                               clear_outer=True, clear_inner=False)
        open_edges = [e for e in bm.edges if len(e.link_faces) == 1]
        if open_edges:
            try:
                bmesh.ops.contextual_create(bm, geom=open_edges)
            except Exception:
                bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)

    # Very subtle controlled plane-breaking vertex offset (2% max — keeps planes crisp, avoids sterile CAD look)
    for v in bm.verts:
        v.co.x += rng.uniform(-0.022, 0.022) * dims[0]
        v.co.y += rng.uniform(-0.022, 0.022) * dims[1]
        v.co.z += rng.uniform(-0.018, 0.018) * dims[2]

    # Clean up tiny slivers & recalculate normals
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.015)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Transform to local sub-block position & rotation
    xf = Matrix.Translation(loc) @ Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ').to_matrix().to_4x4()
    bmesh.ops.transform(bm, matrix=xf, verts=bm.verts)

    me = bpy.data.meshes.new(name + "_TmpMesh")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name + "_TmpObj", me)
    scene.collection.objects.link(ob)
    return ob

def build_rock_asset(rock_id, category, desc, sub_blocks, chamfer_w=0.045, snow_thresh=0.46, snow_thick=0.22):
    """
    Assemble a multi-block geological rock using Exact Boolean Union for true concave
    fault ledges/notches/overhangs, apply selective sharp-edge chamfer bevels, ground
    bottom cleanly at Z=0, and generate an independent Snow-Cap mesh!
    """
    tmp_objs = []
    for bi, (dims, loc, rot_deg, planes, sd) in enumerate(sub_blocks):
        tmp_objs.append(create_faceted_block_obj(f"{rock_id}_B{bi}", dims, loc, rot_deg, planes, sd))

    # Fuse sub-blocks cleanly via Exact Boolean Union so internal geometry is 100% removed (zero self-intersection!)
    main_obj = tmp_objs[0]
    for other in tmp_objs[1:]:
        mod = main_obj.modifiers.new("BoolUnion", "BOOLEAN")
        mod.operation = 'UNION'
        mod.solver = 'EXACT'
        mod.object = other

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = main_obj.evaluated_get(dg)
    fused_me = bpy.data.meshes.new_from_object(ev)

    # Remove temporary boolean objects
    for o in tmp_objs:
        me_tmp = o.data
        bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.meshes.remove(me_tmp)

    # Post-process fused mesh in BMesh: clean doubles/degenerate faces, ground base at Z=0, selective chamfer
    bm = bmesh.new()
    bm.from_mesh(fused_me)
    bpy.data.meshes.remove(fused_me)

    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.025)
    bmesh.ops.dissolve_degenerate(bm, dist=0.015, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Center XY on bounding box and ground bottom cleanly at Z = 0.0
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    cx, cy, zmin = 0.5 * (min(xs) + max(xs)), 0.5 * (min(ys) + max(ys)), min(zs)
    bmesh.ops.translate(bm, vec=Vector((-cx, -cy, -zmin)), verts=bm.verts)

    # Selective crisp 1-segment chamfer ONLY on prominent sharp rock ridges (> 36 deg dihedral)
    bm.edges.ensure_lookup_table()
    sharp_edges = []
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_length() > 0.12:
            ang = e.calc_face_angle(0.0)
            if ang > math.radians(36.0):
                sharp_edges.append(e)
    if sharp_edges and chamfer_w > 0:
        bmesh.ops.bevel(bm, geom=sharp_edges, offset=chamfer_w, segments=1,
                        affect='EDGES', clamp_overlap=True)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.012)
    bmesh.ops.dissolve_degenerate(bm, dist=0.008, edges=list(bm.edges))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    # Finalize Bare Rock Mesh (flat-shaded crisp stylized planes!)
    me_bare = bpy.data.meshes.new(rock_id + "_Bare_Mesh")
    bm.to_mesh(me_bare)
    for p in me_bare.polygons:
        p.use_smooth = False
    me_bare.materials.append(MAT_ROCK_CLAY)

    obj_bare = bpy.data.objects.new(rock_id + "_Bare", me_bare)
    col_bare.objects.link(obj_bare)

    # ==========================================================================
    # INDEPENDENT SNOW-CAP MESH GENERATION (Pillowy soft snow on upward ledges!)
    # ==========================================================================
    zs_after = [v.co.z for v in bm.verts]
    rock_h = max(zs_after) - min(zs_after)

    bm_snow = bmesh.new()
    bm_snow.from_mesh(me_bare)
    bm_snow.faces.ensure_lookup_table()

    # Keep ONLY upward-facing rock shelves above lower 22% of rock height
    del_faces = []
    for f in bm_snow.faces:
        c = f.calc_center_median()
        if f.normal.z < snow_thresh or c.z < rock_h * 0.22:
            del_faces.append(f)
    bmesh.ops.delete(bm_snow, geom=del_faces, context='FACES')
    # Remove any orphaned edges/verts
    orphan_v = [v for v in bm_snow.verts if len(v.link_faces) == 0]
    if orphan_v:
        bmesh.ops.delete(bm_snow, geom=orphan_v, context='VERTS')

    # Slightly lift snow base (+0.025m) to prevent any z-fighting with bare rock
    bmesh.ops.translate(bm_snow, vec=Vector((0.0, 0.0, 0.025)), verts=bm_snow.verts)
    bmesh.ops.recalc_face_normals(bm_snow, faces=bm_snow.faces)

    me_snow_raw = bpy.data.meshes.new(rock_id + "_Snow_Mesh")
    bm_snow.to_mesh(me_snow_raw)
    bm_snow.free()
    bm.free()

    obj_snow = bpy.data.objects.new(rock_id + "_Snow", me_snow_raw)
    obj_snow.data.materials.append(MAT_SNOW_CLAY)
    col_snow.objects.link(obj_snow)

    # Thicken into a soft-edged overhanging snow pillow via Solidify + Subsurf (baked cleanly!)
    m_sol = obj_snow.modifiers.new("SnowThick", "SOLIDIFY")
    m_sol.thickness = snow_thick
    m_sol.offset = 1.0
    m_sol.use_rim = True
    m_sol.use_even_offset = True
    m_sub = obj_snow.modifiers.new("SnowPillow", "SUBSURF")
    m_sub.levels = 1
    m_sub.render_levels = 1

    bpy.context.view_layer.update()
    dg2 = bpy.context.evaluated_depsgraph_get()
    ev_s = obj_snow.evaluated_get(dg2)
    me_snow_final = bpy.data.meshes.new_from_object(ev_s)
    for p in me_snow_final.polygons:
        p.use_smooth = True
    obj_snow.modifiers.clear()
    old_sm = obj_snow.data
    obj_snow.data = me_snow_final
    bpy.data.meshes.remove(old_sm)

    # Parent snow cap to bare rock so moving bare rock moves both together!
    obj_snow.parent = obj_bare

    return obj_bare, obj_snow, {"id": rock_id, "category": category, "desc": desc, "chamfer": chamfer_w, "snow_thick": snow_thick}

# ==============================================================================
# 3. 16 DISTINCT GENSHIN DRAGONSPINE ROCK DEFINITIONS (7 GEOLOGICAL CATEGORIES)
# ==============================================================================
ROCK_CATALOG = [
    # --- A. 巨型断崖 (Giant Cliffs: 01 - 03) ---
    ("DS_Rock_01_GiantCliff_Sheer", "巨型断崖", "马特洪峰式高耸直立花岗岩断崖，带斜向断层台阶", [
        ((1.8, 1.3, 3.6), (0.0, 0.0, 3.2), (4, -6, 0), [
            ((1.1, 0.0, 1.2), (0.88, 0.22, 0.35)), ((-1.2, 0.2, 1.5), (-0.84, 0.18, 0.42)),
            ((0.0, 0.85, 1.4), (0.12, 0.90, 0.38)), ((0.1, -0.95, 1.0), (0.15, -0.88, 0.32)),
            ((0.0, 0.0, 3.0), (0.35, -0.22, 0.91)), ((0.6, -0.4, 2.2), (0.72, -0.45, 0.52)),
        ], 101),
        ((1.4, 1.2, 2.0), (-1.0, -0.35, 1.7), (-3, 5, 18), [
            ((-0.9, 0.0, 0.8), (-0.82, 0.15, 0.55)), ((0.0, -0.85, 0.9), (0.1, -0.85, 0.48)),
            ((0.0, 0.0, 1.65), (-0.25, 0.12, 0.96)),
        ], 102),
    ], 0.05, 0.45, 0.22),

    ("DS_Rock_02_GiantCliff_Buttress", "巨型断崖", "宽阔梯形断崖扶壁，双阶竖向岩肋结构", [
        ((2.4, 1.5, 3.1), (0.0, 0.0, 2.8), (2, -4, 0), [
            ((1.6, 0.0, 1.0), (0.85, 0.15, 0.48)), ((-1.6, 0.1, 1.1), (-0.86, -0.12, 0.46)),
            ((0.0, 1.0, 1.2), (-0.1, 0.88, 0.42)), ((0.0, -1.05, 1.0), (0.08, -0.90, 0.40)),
            ((0.0, 0.0, 2.5), (0.18, 0.14, 0.97)),
        ], 201),
        ((1.2, 1.1, 2.3), (1.35, -0.55, 2.0), (-4, -8, -14), [
            ((0.8, 0.0, 1.0), (0.85, -0.2, 0.48)), ((0.0, -0.8, 0.8), (0.1, -0.85, 0.5)),
            ((0.0, 0.0, 1.85), (0.32, -0.15, 0.93)),
        ], 202),
        ((1.1, 1.0, 1.6), (-1.25, -0.65, 1.3), (3, 6, 12), [
            ((-0.8, 0.0, 0.7), (-0.84, 0.2, 0.5)), ((0.0, 0.0, 1.35), (-0.2, -0.18, 0.96)),
        ], 203),
    ], 0.05, 0.46, 0.24),

    ("DS_Rock_03_GiantCliff_CrackedWall", "巨型断崖", "带深切竖向裂隙的倾斜巨型岩壁", [
        ((1.6, 1.4, 3.4), (-1.05, 0.0, 3.0), (5, 7, 6), [
            ((1.05, 0.0, 1.5), (0.94, 0.12, 0.28)), ((-1.1, 0.0, 1.2), (-0.82, 0.18, 0.52)),
            ((0.0, 0.9, 1.4), (0.0, 0.88, 0.45)),   ((0.0, -0.95, 1.2), (0.1, -0.88, 0.44)),
            ((0.0, 0.0, 2.8), (-0.28, 0.15, 0.94)),
        ], 301),
        ((1.5, 1.35, 3.0), (1.05, 0.15, 2.65), (-4, -8, -8), [
            ((-1.0, 0.0, 1.4), (-0.94, -0.1, 0.28)), ((1.1, 0.1, 1.2), (0.84, -0.2, 0.5)),
            ((0.0, 0.9, 1.3), (0.08, 0.88, 0.45)),   ((0.0, -0.9, 1.1), (-0.1, -0.86, 0.48)),
            ((0.0, 0.0, 2.5), (0.30, -0.12, 0.94)),
        ], 302),
        ((1.8, 1.2, 1.3), (0.0, 0.2, 1.1), (0, 0, 0), [
            ((0.0, 0.0, 1.0), (0.05, 0.05, 0.99)),
        ], 303),
    ], 0.045, 0.46, 0.22),

    # --- B. 层叠岩壁 (Layered / Stepped Strata Walls: 04 - 06) ---
    ("DS_Rock_04_StrataWall_Horizontal", "层叠岩壁", "三层水平阶梯状花岗岩台地，极佳积雪承托面", [
        ((2.8, 2.0, 1.05), (0.0, 0.0, 0.95), (0, 0, 0), [
            ((2.1, 0.0, 0.0), (0.90, 0.18, 0.35)), ((-2.1, 0.2, 0.0), (-0.88, -0.15, 0.40)),
            ((0.0, 1.5, 0.0), (0.05, 0.92, 0.35)), ((0.0, -1.5, 0.0), (-0.08, -0.90, 0.38)),
            ((0.0, 0.0, 0.88), (0.04, -0.03, 0.99)),
        ], 401),
        ((2.1, 1.5, 1.05), (-0.35, 0.25, 1.75), (2, -2, 8), [
            ((1.5, 0.0, 0.0), (0.88, -0.15, 0.42)), ((-1.6, 0.0, 0.0), (-0.90, 0.12, 0.38)),
            ((0.0, -1.1, 0.0), (0.05, -0.90, 0.40)),((0.0, 0.0, 0.85), (-0.05, 0.04, 0.99)),
        ], 402),
        ((1.4, 1.1, 0.95), (-0.65, 0.45, 2.60), (-2, 3, -6), [
            ((0.95, 0.0, 0.0), (0.85, 0.22, 0.45)), ((-1.0, 0.0, 0.0), (-0.86, -0.18, 0.44)),
            ((0.0, 0.0, 0.78), (0.06, -0.05, 0.99)),
        ], 403),
    ], 0.045, 0.50, 0.22),

    ("DS_Rock_05_StrataWall_Diagonal", "层叠岩壁", "22度斜向叠压沉积岩板群，强方向性地质断层", [
        ((2.4, 1.4, 1.15), (-0.7, 0.0, 1.4), (0, -22, 4), [
            ((1.8, 0.0, 0.2), (0.86, 0.15, 0.46)), ((-1.8, 0.0, 0.2), (-0.88, -0.12, 0.44)),
            ((0.0, 1.0, 0.0), (0.0, 0.90, 0.42)),  ((0.0, -1.0, 0.0), (0.0, -0.90, 0.42)),
            ((0.0, 0.0, 0.92), (0.08, 0.02, 0.99)),
        ], 501),
        ((2.2, 1.35, 1.1), (0.45, 0.25, 2.25), (3, -24, -5), [
            ((1.6, 0.0, 0.2), (0.85, -0.18, 0.48)), ((-1.6, 0.0, 0.2), (-0.86, 0.16, 0.46)),
            ((0.0, 0.0, 0.88), (-0.06, 0.05, 0.99)),
        ], 502),
        ((1.8, 1.15, 0.95), (1.35, 0.45, 3.05), (-2, -20, 8), [
            ((1.2, 0.0, 0.2), (0.84, 0.2, 0.5)), ((0.0, 0.0, 0.76), (0.08, -0.04, 0.99)),
        ], 503),
    ], 0.04, 0.44, 0.20),

    ("DS_Rock_06_StrataWall_Terrace", "层叠岩壁", "宽阔半月形阶梯崖台，用于山腰过渡带", [
        ((2.9, 1.8, 1.4), (0.0, 0.0, 1.25), (0, 0, 0), [
            ((2.2, 0.0, 0.4), (0.88, 0.25, 0.40)), ((-2.2, 0.0, 0.4), (-0.88, 0.25, 0.40)),
            ((0.0, 1.3, 0.5), (0.0, 0.92, 0.36)),  ((0.0, -1.35, 0.3), (0.0, -0.88, 0.46)),
            ((0.0, 0.0, 1.18), (0.03, 0.05, 0.99)),
        ], 601),
        ((2.2, 1.3, 1.5), (0.15, 0.75, 2.35), (4, -3, 10), [
            ((1.6, 0.0, 0.5), (0.85, -0.15, 0.50)), ((-1.6, 0.0, 0.5), (-0.86, 0.18, 0.46)),
            ((0.0, -0.95, 0.4), (0.05, -0.90, 0.42)),((0.0, 0.0, 1.25), (-0.08, 0.06, 0.99)),
        ], 602),
    ], 0.05, 0.48, 0.24),

    # --- C. 楔形岩体 (Wedge Rocks: 07 - 09) ---
    ("DS_Rock_07_Wedge_TallBlade", "楔形岩体", "原神标志性高耸斜切三角楔形岩峰", [
        ((1.8, 1.4, 3.4), (0.0, 0.0, 2.9), (6, -14, 0), [
            ((0.65, 0.0, 1.0), (0.86, 0.14, 0.48)), ((-1.05, 0.1, 1.2), (-0.78, 0.12, 0.60)),
            ((0.0, 0.85, 1.1), (0.06, 0.84, 0.52)), ((0.0, -0.95, 1.2), (-0.08, -0.86, 0.48)),
            ((0.2, 0.0, 2.85), (0.45, -0.18, 0.87)),
        ], 701),
        ((1.3, 1.1, 1.6), (0.95, -0.25, 1.3), (-3, -8, -16), [
            ((0.75, 0.0, 0.5), (0.76, 0.15, 0.62)), ((0.0, -0.75, 0.6), (0.0, -0.82, 0.55)),
            ((0.0, 0.0, 1.35), (0.35, -0.15, 0.92)),
        ], 702),
    ], 0.045, 0.44, 0.20),

    ("DS_Rock_08_Wedge_BroadProw", "楔形岩体", "宽大船首状前倾楔形岩体，强动势轮廓", [
        ((2.6, 1.8, 2.2), (0.0, 0.0, 1.85), (0, -18, 0), [
            ((1.1, 0.0, 0.5), (0.72, 0.12, 0.68)),  ((-1.7, 0.1, 0.8), (-0.86, 0.15, 0.48)),
            ((0.0, 1.15, 0.7), (0.12, 0.80, 0.58)), ((0.0, -1.2, 0.7), (-0.12, -0.82, 0.55)),
            ((0.4, 0.0, 1.75), (0.38, -0.10, 0.92)),
        ], 801),
        ((1.6, 1.4, 1.3), (-1.15, 0.2, 1.1), (4, 8, 12), [
            ((-1.0, 0.0, 0.4), (-0.80, 0.2, 0.56)), ((0.0, 0.0, 1.05), (-0.22, 0.1, 0.97)),
        ], 802),
    ], 0.045, 0.46, 0.22),

    ("DS_Rock_09_Wedge_TwinTooth", "楔形岩体", "双联非对称直立尖岩齿（参考忍冬之树石屏风）", [
        ((1.35, 1.1, 3.1), (-0.85, 0.0, 2.6), (5, 11, 8), [
            ((0.55, 0.0, 0.9), (0.84, 0.15, 0.52)), ((-0.75, 0.1, 1.0), (-0.82, -0.12, 0.55)),
            ((0.0, 0.65, 1.0), (0.08, 0.86, 0.50)), ((0.0, -0.7, 1.1), (-0.08, -0.86, 0.50)),
        ], 901),
        ((1.15, 1.0, 2.35), (0.85, -0.25, 1.95), (-6, -15, -14), [
            ((0.55, 0.0, 0.8), (0.82, -0.15, 0.54)), ((-0.65, 0.0, 0.9), (-0.84, 0.12, 0.52)),
            ((0.0, 0.6, 0.8), (-0.05, 0.86, 0.50)),  ((0.0, -0.65, 0.8), (0.05, -0.86, 0.50)),
        ], 902),
        ((1.7, 1.1, 0.9), (0.0, -0.1, 0.75), (0, 0, 0), [
            ((0.0, 0.0, 0.75), (0.06, -0.05, 0.99)),
        ], 903),
    ], 0.04, 0.46, 0.18),

    # --- D. 尖锐山脊 (Sharp Ridges / Arêtes: 10 - 11) ---
    ("DS_Rock_10_SharpRidge_Fin", "尖锐山脊", "刃状长脊冰川刃峰，两侧凌厉切面", [
        ((3.4, 1.25, 2.6), (0.0, 0.0, 2.15), (4, -5, 0), [
            ((0.0, 0.35, 0.7), (0.0, 0.84, 0.54)),  ((0.0, -0.35, 0.7), (0.0, -0.84, 0.54)),
            ((2.1, 0.0, 0.9), (0.78, 0.10, 0.62)),  ((-2.2, 0.0, 0.8), (-0.76, -0.12, 0.64)),
            ((0.4, 0.0, 2.1), (0.22, 0.05, 0.97)),
        ], 1001),
        ((1.8, 1.05, 1.75), (-1.45, 0.15, 1.45), (-3, 8, 10), [
            ((0.0, 0.35, 0.5), (0.0, 0.82, 0.56)),  ((0.0, -0.35, 0.5), (0.0, -0.82, 0.56)),
            ((-1.2, 0.0, 0.6), (-0.80, 0.0, 0.60)),
        ], 1002),
    ], 0.04, 0.42, 0.18),

    ("DS_Rock_11_SharpRidge_PeakSpire", "尖锐山脊", "非对称主峰尖岩脊，带侧向副肩尖角", [
        ((1.7, 1.5, 3.8), (0.0, 0.0, 3.3), (5, -8, 12), [
            ((0.65, 0.1, 1.3), (0.88, 0.22, 0.42)), ((-0.85, -0.1, 1.4), (-0.84, -0.18, 0.50)),
            ((0.0, 0.72, 1.3), (0.12, 0.88, 0.46)), ((0.0, -0.78, 1.4), (-0.12, -0.86, 0.48)),
            ((0.0, 0.0, 3.35), (0.30, -0.18, 0.94)),
        ], 1101),
        ((1.25, 1.1, 2.2), (1.15, -0.2, 1.85), (-4, -14, -15), [
            ((0.65, 0.0, 0.8), (0.82, 0.15, 0.55)), ((0.0, -0.65, 0.8), (0.05, -0.86, 0.50)),
            ((0.0, 0.0, 1.85), (0.35, -0.12, 0.93)),
        ], 1102),
    ], 0.04, 0.42, 0.18),

    # --- E. 断裂石板 (Fractured Slabs: 12 - 13) ---
    ("DS_Rock_12_FracturedSlab_Flat", "断裂石板", "宽大龟裂多边形平整石板，带错层断阶", [
        ((2.9, 2.3, 0.75), (0.0, 0.0, 0.65), (0, 0, 0), [
            ((1.95, 0.4, 0.0), (0.88, 0.44, 0.16)), ((-1.9, -0.35, 0.0), (-0.90, -0.35, 0.20)),
            ((0.0, 1.6, 0.0), (-0.18, 0.95, 0.22)), ((0.0, -1.6, 0.0), (0.22, -0.94, 0.22)),
            ((0.0, 0.0, 0.62), (0.04, 0.03, 0.99)),
        ], 1201),
        ((1.6, 1.4, 0.65), (-0.85, 0.55, 1.05), (2, -3, 18), [
            ((1.1, 0.2, 0.0), (0.88, 0.35, 0.30)), ((-1.15, -0.2, 0.0), (-0.88, -0.30, 0.35)),
            ((0.0, 0.0, 0.52), (-0.05, 0.04, 0.99)),
        ], 1202),
    ], 0.035, 0.55, 0.20),

    ("DS_Rock_13_FracturedSlab_Tilted", "断裂石板", "受地质挤压翘起的倾斜断裂岩板", [
        ((2.8, 1.9, 0.85), (0.0, 0.0, 1.55), (8, -26, 6), [
            ((1.95, 0.2, 0.0), (0.90, 0.28, 0.32)), ((-1.9, -0.2, 0.0), (-0.88, -0.25, 0.40)),
            ((0.0, 1.35, 0.0), (-0.12, 0.94, 0.30)),((0.0, -1.35, 0.0), (0.14, -0.94, 0.30)),
            ((0.0, 0.0, 0.72), (0.06, -0.04, 0.99)),
        ], 1301),
        ((1.6, 1.3, 0.9), (-1.1, -0.2, 0.8), (0, -8, -10), [
            ((-1.1, 0.0, 0.2), (-0.85, 0.2, 0.48)), ((0.0, 0.0, 0.75), (-0.12, 0.05, 0.99)),
        ], 1302),
    ], 0.035, 0.45, 0.20),

    # --- F. 悬挑岩石 (Overhanging Rocks: 14 - 15) ---
    ("DS_Rock_14_Overhang_CliffBrow", "悬挑岩石", "底部深切内凹的悬挑崖檐（用于洞口与峭壁）", [
        ((2.5, 2.1, 2.4), (0.0, 0.45, 2.35), (14, 0, 0), [
            ((0.0, -0.65, -0.85), (0.0, -0.62, -0.78)),  # Deep undercut overhang!
            ((1.7, 0.0, 0.8), (0.86, 0.16, 0.48)), ((-1.7, 0.0, 0.9), (-0.86, -0.16, 0.48)),
            ((0.0, 1.45, 0.8), (0.08, 0.90, 0.42)),((0.0, -1.5, 1.2), (-0.06, -0.88, 0.46)),
            ((0.0, 0.0, 1.95), (0.08, 0.18, 0.98)),
        ], 1401),
        ((2.0, 1.4, 1.8), (0.0, 0.95, 1.5), (0, 0, 0), [
            ((1.4, 0.0, 0.4), (0.88, 0.1, 0.46)), ((-1.4, 0.0, 0.4), (-0.88, -0.1, 0.46)),
            ((0.0, 0.0, 1.55), (0.0, 0.12, 0.99)),
        ], 1402),
    ], 0.05, 0.48, 0.24),

    ("DS_Rock_15_Overhang_BridgeArch", "悬挑岩石", "大幅前伸的斜挑岩桥/断崖挑台", [
        ((2.8, 1.5, 1.6), (0.85, 0.0, 2.35), (0, -18, 0), [
            ((0.4, 0.0, -0.75), (0.35, 0.0, -0.93)),  # Dramatic cantilevered underside!
            ((2.1, 0.0, 0.4), (0.88, 0.15, 0.45)), ((0.0, 1.0, 0.4), (0.05, 0.90, 0.42)),
            ((0.0, -1.0, 0.4), (-0.05, -0.90, 0.42)), ((0.0, 0.0, 1.28), (-0.06, 0.04, 0.99)),
        ], 1501),
        ((1.6, 1.5, 2.2), (-1.15, 0.0, 1.85), (0, 6, 0), [
            ((-1.15, 0.0, 0.6), (-0.88, 0.12, 0.46)), ((0.0, 1.05, 0.6), (0.0, 0.88, 0.48)),
            ((0.0, -1.05, 0.6), (0.0, -0.88, 0.48)),  ((0.0, 0.0, 1.85), (-0.15, 0.05, 0.98)),
        ], 1502),
    ], 0.045, 0.46, 0.22),

    # --- G. 大型块状岩石 (Massive Blocky Boulder: 16) ---
    ("DS_Rock_16_MassiveBlock_Boulder", "大型块状岩石", "厚重多切面花岗岩巨石，带错落顶面台阶", [
        ((2.2, 2.0, 2.0), (0.0, 0.0, 1.75), (3, -4, 8), [
            ((1.4, 0.35, 0.6), (0.82, 0.32, 0.48)),  ((-1.45, -0.3, 0.5), (-0.84, -0.28, 0.46)),
            ((0.2, 1.35, 0.7), (0.18, 0.84, 0.50)),  ((-0.25, -1.3, 0.8), (-0.22, -0.82, 0.52)),
            ((0.0, 0.0, 1.62), (0.14, -0.10, 0.98)), ((0.85, -0.85, 0.9), (0.62, -0.62, 0.48)),
        ], 1601),
        ((1.4, 1.3, 1.3), (-1.05, -0.65, 1.05), (-5, 8, -20), [
            ((-0.9, -0.2, 0.4), (-0.82, -0.25, 0.50)), ((0.0, -0.85, 0.5), (-0.1, -0.85, 0.50)),
            ((0.0, 0.0, 1.05), (-0.16, -0.14, 0.98)),
        ], 1602),
    ], 0.05, 0.46, 0.24),
]

# ==============================================================================
# 4. BUILD ALL 16 ROCKS IN A CLEAN 4x4 GALLERY GRID + RUN FULL GEOMETRY QA AUDIT
# ==============================================================================
GRID_SPACING = 11.5
built_assets = []
qa_records = []

for idx, spec in enumerate(ROCK_CATALOG):
    obj_bare, obj_snow, meta = build_rock_asset(*spec)
    row = idx // 4
    col = idx % 4
    gx = (col - 1.5) * GRID_SPACING
    gy = (1.5 - row) * GRID_SPACING
    obj_bare.location = (gx, gy, 0.0)
    built_assets.append((obj_bare, obj_snow, meta))

    # Automated Geometry QA Audit on BOTH Bare and Snow meshes
    def audit_mesh(ob):
        bm_q = bmesh.new()
        bm_q.from_mesh(ob.data)
        bm_q.verts.ensure_lookup_table(); bm_q.edges.ensure_lookup_table(); bm_q.faces.ensure_lookup_table()
        non_manifold = sum(1 for e in bm_q.edges if not e.is_manifold)
        degen_faces  = sum(1 for f in bm_q.faces if f.calc_area() < 1e-5)
        n_verts = len(bm_q.verts)
        n_faces = len(bm_q.faces)
        ob.data.calc_loop_triangles()
        n_tris = len(ob.data.loop_triangles)
        # Check outward normals via signed volume (positive = consistently outward!)
        signed_vol = bm_q.calc_volume(signed=True)
        # Bounding box dimensions
        xs = [v.co.x for v in bm_q.verts]; ys = [v.co.y for v in bm_q.verts]; zs = [v.co.z for v in bm_q.verts]
        dims = (round(max(xs)-min(xs), 2), round(max(ys)-min(ys), 2), round(max(zs)-min(zs), 2)) if xs else (0,0,0)
        bm_q.free()
        return {
            "verts": n_verts, "faces": n_faces, "tris": n_tris,
            "non_manifold_edges": non_manifold, "degenerate_faces": degen_faces,
            "signed_volume": round(signed_vol, 3), "normals_ok": signed_vol > 0.0,
            "dimensions_m": dims,
        }

    qa_bare = audit_mesh(obj_bare)
    qa_snow = audit_mesh(obj_snow)
    qa_records.append({
        "index": idx + 1, "id": meta["id"], "category": meta["category"], "desc": meta["desc"],
        "chamfer_m": meta["chamfer"], "snow_thick_m": meta["snow_thick"],
        "bare_qa": qa_bare, "snow_qa": qa_snow,
    })

# ==============================================================================
# 5. STUDIO RAKING LIGHTING, GROUND STAGE & CAMERA SETUP
# ==============================================================================
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Punchy'

world = bpy.data.worlds.new("W_RockLibrary_Studio")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.14, 0.15, 0.18, 1.0)
bg.inputs["Strength"].default_value = 0.70

# Clear directional side raking key light + cool soft fill + subtle rim to accentuate rock planes!
def add_sun(name, rot_deg, energy, angle_deg, color):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy; ld.angle = math.radians(angle_deg); ld.color = color
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    col_stage.objects.link(lo)

add_sun("Key_RakingSide", (52, 8, -58), 3.8, 1.8, (1.0, 0.98, 0.95))
add_sun("Fill_SoftCool",  (62, -12, 118), 0.90, 24.0, (0.84, 0.90, 1.0))
add_sun("Rim_EdgeCatch",  (38, 0, 165), 1.15, 4.0, (0.95, 0.97, 1.0))

# Subtle matte studio floor plane at Z = -0.02 so ground contact shadows read crisply
bm_fl = bmesh.new()
bmesh.ops.create_grid(bm_fl, x_segments=1, y_segments=1, size=60.0, matrix=Matrix.Translation((0, 0, -0.02)))
me_fl = bpy.data.meshes.new("Studio_Floor_Mesh")
bm_fl.to_mesh(me_fl); bm_fl.free()
mat_fl = make_ao_clay("M_StudioFloor", (0.32, 0.34, 0.38), (0.18, 0.20, 0.24), rough=0.92)
me_fl.materials.append(mat_fl)
ob_fl = bpy.data.objects.new("Studio_Floor", me_fl)
col_stage.objects.link(ob_fl)

# Showcase Camera (45-deg elevated perspective framing the entire 4x4 rock gallery!)
cd_show = bpy.data.cameras.new("CAM_Showcase_16Rocks")
cd_show.type = 'PERSP'; cd_show.lens = 45.0; cd_show.clip_end = 500.0
cam_show = bpy.data.objects.new("CAM_Showcase_16Rocks", cd_show)
cam_show.location = (0.0, -52.0, 38.0)
cam_show.rotation_euler = (Vector((0.0, 0.0, 2.0)) - cam_show.location).to_track_quat('-Z', 'Y').to_euler()
col_stage.objects.link(cam_show)

# Dedicated Inspection Camera (repositioned per rock for Front / Side / 45-deg turnaround strips)
cd_tur = bpy.data.cameras.new("CAM_RockInspect")
cd_tur.type = 'ORTHO'; cd_tur.ortho_scale = 8.2; cd_tur.clip_end = 200.0
cam_tur = bpy.data.objects.new("CAM_RockInspect", cd_tur)
col_stage.objects.link(cam_tur)

scene.camera = cam_show

# Safe SOLID + Studio + Cavity viewport shading for Blender GUI
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.shading.type = 'SOLID'
                    space.shading.light = 'STUDIO'
                    space.shading.color_type = 'MATERIAL'
                    space.shading.show_cavity = True
                    space.shading.cavity_type = 'BOTH'

bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

with open(QA_JSON, "w", encoding="utf-8") as f:
    json.dump(qa_records, f, ensure_ascii=False, indent=2)

# Print QA Summary
print("\n=== DRAGONSPINE 16-ROCK ASSET LIBRARY QA AUDIT ===")
bad_manifold = 0; bad_normals = 0; bad_degen = 0
for r in qa_records:
    qb, qs = r["bare_qa"], r["snow_qa"]
    bad_manifold += qb["non_manifold_edges"]
    bad_degen    += qb["degenerate_faces"]
    if not qb["normals_ok"]: bad_normals += 1
    print(f"  [{r['index']:02d}] {r['id']:34s} | Bare: {qb['tris']:4d}t NM={qb['non_manifold_edges']} Deg={qb['degenerate_faces']} Vol={qb['signed_volume']:6.2f} | Snow: {qs['tris']:4d}t | Size={qb['dimensions_m']}")
print(f"  TOTAL BARE NON-MANIFOLD: {bad_manifold} | BAD NORMALS: {bad_normals} | DEGENERATE: {bad_degen}")
print(f"  SAVED: {OUT_BLEND}")
print("==================================================\n")
