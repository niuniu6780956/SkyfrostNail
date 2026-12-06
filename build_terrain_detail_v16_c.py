"""
Stage 1.6C — Hero Rock Integration & Geological Structure Refinement (Pure White-Model)
Project: SkyfrostNail (Dragonspine / Snow-Covered Path)
Base: Opens approved Stage 1.6B.2 (`dragonspine_terrain_blockout_v16_b2.blend`),
      preserving 100% of approved Level-1 silhouettes, canyon layout, cameras, lighting,
      1.75m human scale, and road elevation hierarchy.

Two-Pass Geological Detailing:
  Pass 1 — Mother-Terrain Secondary Geological Facet & Strata Sculpting:
           Linear subdivision (silhouette-preserving) + directional rock strata & fault-joint
           cleavage calibrated by distance (near/mid richer, far macro-faceted).
  Pass 2 — Selective Deeply-Embedded Hero Rock & Secondary Rock Ledge Fusion:
           Appends bare rock meshes (*_Bare, ZERO snow caps) from:
             - dragonspine_hero_rock_library_v1_5_1.blend (DS_Hero_01..07_Bare)
             - dragonspine_rock_asset_library.blend (selected rock ledges/shards)
           Applies non-uniform scaling + directional geological shear matrices and embeds
           40%-60% of each rock volume deep inside the mother massif so they read as unified
           geological formations (NEVER loose surface boulders!).
  Pass 3 — Architectural White-Model Upgrade for Local Ruins & Landmark Placeholders:
           True arched twin-pillar Ruin Archway with plinths & wing-wall, terrain-embedded
           upper stone steps, and Frostbearing Tree site rock-shard ring placeholder.

Note on Dimensions:
  All 3D metric coordinates remain [INFERRED / MODEL DESIGN PARAMETERS] based on 1.75m human scale.

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_detail_v16_c.py
"""
import os
import json
import math
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler, noise

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_blockout_v16_b2.blend")
HERO_LIB_BLEND = os.path.join(ROOT, "dragonspine_hero_rock_library_v1_5_1.blend")
SEC_LIB_BLEND = os.path.join(ROOT, "dragonspine_rock_asset_library.blend")

OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_detail_v16_c.blend")
METRICS_OUT = os.path.join(ROOT, "renders", "stage_1_6c", "detail_v16_c_metrics.json")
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


def valley_floor_z(x, y):
    """Exact Stage 1.6B.2 valley elevation formula for accurate grounding & embedding."""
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


def refine_mother_massif_geology(obj, strike_dir, dip_deg=52.0, strata_step=5.2, amp=0.72, cuts=1, seed=0.0):
    """
    Pass 1: Silhouette-preserving secondary geological subdivision & directional fault-plane sculpting.
    Breaks up overly large flat planes on the approved 1.6B.2 mother terrain into natural faceted rock strata
    without blunting ridge crests or altering outer silhouettes.
    """
    if obj is None or obj.type != 'MESH':
        return
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    # Linear edge subdivision (preserves sharp ridges and outer contours cleanly)
    if cuts > 0:
        bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
        bmesh.ops.triangulate(bm, faces=bm.faces[:], quad_method='SHORT_EDGE')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])

    bm.verts.ensure_lookup_table()
    zs = [v.co.z for v in bm.verts]
    z_min, z_max = min(zs), max(zs)
    z_span = max(1.0, z_max - z_min)

    sd = Vector(strike_dir).normalized()
    dip_rad = math.radians(dip_deg)
    strata_n = Vector((sd.x * math.sin(dip_rad), sd.y * math.sin(dip_rad), math.cos(dip_rad))).normalized()
    joint_n = Vector((-sd.y, sd.x, 0.25)).normalized()

    for v in bm.verts:
        # Preserve top crest silhouette & grounded bottom skirt (taper displacement near top/bottom)
        z_frac = (v.co.z - z_min) / z_span
        if z_frac < 0.06 or z_frac > 0.94:
            continue
        envelope = math.sin(z_frac * math.pi) ** 0.55

        # Directional strata ledge + cross-joint fracture
        p_strata = v.co.dot(strata_n) + seed * 3.1
        phase = (p_strata % strata_step) / strata_step
        saw = (phase * 1.5 - 0.75) if phase < 0.76 else (0.39 - (phase - 0.76) * 4.6)

        p_joint = v.co.dot(joint_n) + seed * 1.7
        j_phase = (p_joint % (strata_step * 1.85)) / (strata_step * 1.85)
        j_step = (j_phase - 0.5) * 1.2

        # Quantized cellular rock plane
        n_cell = noise.noise(v.co * 0.065 + Vector((seed, 4.1, -2.7)))
        q_cell = round(n_cell * 3.0) / 3.0

        disp = (saw * 0.48 + j_step * 0.22 + q_cell * 0.30) * amp * envelope
        v.co += v.normal * disp

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=0.015)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(obj.data)
    bm.free()
    for p in obj.data.polygons:
        p.use_smooth = False
    obj.data.update()


def load_library_meshes(blend_path, names):
    """Append bare rock mesh data-blocks cleanly from asset library without polluting collections."""
    loaded = {}
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        avail = set(data_from.objects)
        to_load = [n for n in names if n in avail]
        data_to.objects = to_load

    for obj in data_to.objects:
        if obj is not None and obj.type == 'MESH':
            loaded[obj.name] = obj.data.copy()
            # Clean up temporary imported object
            bpy.data.objects.remove(obj, do_unlink=True)
    return loaded


def min_ground_z_footprint(x, y, radius=4.5):
    """Sample valley_floor_z across the rock's full footprint so ZERO corners ever float."""
    pts = [
        (x, y),
        (x - radius, y - radius), (x + radius, y - radius),
        (x - radius, y + radius), (x + radius, y + radius),
        (x - radius, y), (x + radius, y),
        (x, y - radius), (x, y + radius),
    ]
    return min(valley_floor_z(px, py) for px, py in pts)


def place_embedded_rock(
    name,
    mesh_template,
    col,
    mat,
    location,
    rotation_deg,
    scale_xyz,
    shear_xy=(0.0, 0.0),
    shear_xz=(0.0, 0.0),
    flat_shading=True,
    center_z=False,
):
    """
    Create a uniquely deformed, sheared, deeply-embedded geological rock formation from a Hero/Secondary
    template so it integrates seamlessly into the mother mountain with ZERO repetitive clone look.
    """
    mesh = mesh_template.copy()
    mesh.name = name + "_Mesh"

    bm = bmesh.new()
    bm.from_mesh(mesh)

    if center_z:
        zs = [v.co.z for v in bm.verts]
        z_mid = 0.5 * (min(zs) + max(zs))
        for v in bm.verts:
            v.co.z -= z_mid

    # Apply directional geological shear directly to mesh vertices
    if shear_xy != (0.0, 0.0) or shear_xz != (0.0, 0.0):
        sx_y, sy_x = shear_xy
        sx_z, sy_z = shear_xz
        for v in bm.verts:
            x, y, z = v.co.x, v.co.y, v.co.z
            v.co.x = x + y * sx_y + z * sx_z
            v.co.y = y + x * sy_x + z * sy_z

    bmesh.ops.transform(bm, matrix=Matrix.Diagonal((*scale_xyz, 1.0)), verts=bm.verts[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()

    for p in mesh.polygons:
        p.use_smooth = not flat_shading

    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(location)
    obj.rotation_euler = Euler(tuple(math.radians(a) for a in rotation_deg), 'XYZ')
    obj.scale = (1.0, 1.0, 1.0)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def embed_into_cliff_surface(
    name,
    mesh_template,
    mother_obj,
    col,
    mat,
    probe_xyz,
    embed_depth_m,
    rotation_deg,
    scale_xyz,
    shear_xy=(0.0, 0.0),
    shear_xz=(0.0, 0.0),
    ground_anchor=False,
):
    """
    Snap rock directly onto mother mountain surface via `closest_point_on_mesh`,
    then push it `embed_depth_m` INWARD along `-surface_normal` so 50%-65% of its volume
    is buried inside the mountain core — ZERO floating bottoms, ZERO silhouette destruction!
    """
    inv_m = mother_obj.matrix_world.inverted()
    hit, loc_local, norm_local, _ = mother_obj.closest_point_on_mesh(inv_m @ Vector(probe_xyz))
    if hit:
        surf_pt = mother_obj.matrix_world @ loc_local
        surf_n = (mother_obj.matrix_world.to_3x3() @ norm_local).normalized()
        # Push deep inward into the mother mountain core!
        final_loc = surf_pt - surf_n * embed_depth_m
    else:
        final_loc = Vector(probe_xyz)

    if ground_anchor:
        gz = min_ground_z_footprint(final_loc.x, final_loc.y, radius=max(scale_xyz[0], scale_xyz[1]) * 4.5)
        final_loc.z = gz - 2.2

    return place_embedded_rock(
        name, mesh_template, col, mat,
        location=final_loc,
        rotation_deg=rotation_deg,
        scale_xyz=scale_xyz,
        shear_xy=shear_xy,
        shear_xz=shear_xz,
        center_z=(not ground_anchor),
    )


def upgrade_ruin_archway_and_steps(col_ref, mat_ruin, mat_rock):
    """
    Pass 3 (Region E): Upgrade PH_Ruin_Archway & PH_Upper_Steps to clean architectural white-model
    matching Snow-Covered_Path.png (twin stepped piers, true arched opening, plinth foundations
    embedded -1.5m into ground, broken left wing-wall, and 7 terrain-embedded stone steps).
    """
    # Remove old simple box placeholders
    for old_name in ("PH_Ruin_Archway", "PH_Upper_Steps"):
        old_obj = bpy.data.objects.get(old_name)
        if old_obj:
            bpy.data.objects.remove(old_obj, do_unlink=True)

    # 1. Upgraded PH_Ruin_Archway
    bm = bmesh.new()
    def add_box(cx, cy, cz, sx, sy, sz, rot_z=0.0):
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Rotation(math.radians(rot_z), 4, 'Z') @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # Twin piers at px = -2.25, +2.25; deeply grounded plinths extending down to z = -1.6m
    for px in (-2.25, 2.25):
        add_box(px, 0.0, -0.5, 2.15, 2.15, 2.2)   # Embedded foundation plinth (-1.6 -> +0.6)
        add_box(px, 0.0, 0.95, 1.85, 1.85, 0.7)   # Stepped base collar
        add_box(px, 0.0, 2.55, 1.48, 1.48, 2.5)   # Lower pier shaft
        add_box(px, 0.0, 3.95, 1.72, 1.72, 0.35)  # Mid-shaft stone belt molding (visible in ref!)
        add_box(px, 0.0, 5.45, 1.44, 1.44, 2.65)  # Upper pier shaft
        add_box(px, 0.0, 6.95, 1.82, 1.82, 0.45)  # Capital necking
        add_box(px, 0.0, 7.65, 2.22, 2.22, 0.95)  # Bold top cornice cap (matches heavy top in ref!)

    # True segmented stone arch (voussoirs) spanning between the two piers (z = 5.4 -> 7.1)
    n_seg = 7
    arch_r = 1.55
    arch_cz = 5.35
    for k in range(n_seg):
        ang = math.radians(18.0 + k * (144.0 / (n_seg - 1)))
        vx = math.cos(ang) * arch_r
        vz = arch_cz + math.sin(ang) * arch_r
        m = (Matrix.Translation((vx, 0.0, vz))
             @ Matrix.Rotation(ang - math.pi * 0.5, 4, 'Y')
             @ Matrix.Diagonal((0.78, 1.32, 0.62, 1.0)))
        bmesh.ops.create_cube(bm, size=1.0, matrix=m)

    # Upper entablature & broken capstone slab linking both capitals
    add_box(0.0, 0.0, 7.25, 4.5, 1.42, 0.75)
    add_box(0.0, 0.0, 7.82, 5.1, 1.75, 0.55)

    # Broken foreground-left wing-wall / ruin stone block beside near pier (seen in Snow-Covered_Path.png!)
    add_box(-3.65, 0.35, 0.35, 1.35, 1.25, 2.5, rot_z=6.0)
    add_box(-3.55, 0.30, 1.85, 1.15, 1.10, 0.65, rot_z=4.0)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("PH_Ruin_Archway_Detail")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    arch_obj = bpy.data.objects.new("PH_Ruin_Archway", mesh)
    arch_obj.data.materials.append(mat_ruin)
    ax, ay = -3.8, 24.5
    az = valley_floor_z(ax, ay) - 0.35
    arch_obj.location = (ax, ay, az)
    arch_obj.rotation_euler = (0.0, 0.0, math.radians(-68.0))
    link_obj(arch_obj, col_ref)

    # 2. Upgraded PH_Upper_Steps (7 slightly varied, terrain-embedded stone steps + flanking curb blocks)
    bm_s = bmesh.new()
    for i in range(7):
        sy = 17.8 - i * 0.92
        sx = -12.6 - i * 0.24
        sz = valley_floor_z(sx, sy) - 0.05
        w_var = 4.1 + (0.25 if i % 2 == 0 else -0.18)
        m = (Matrix.Translation((sx, sy, sz))
             @ Matrix.Rotation(math.radians(-14.0 + (i % 3 - 1) * 1.4), 4, 'Z')
             @ Matrix.Diagonal((w_var, 0.78, 0.52, 1.0)))
        bmesh.ops.create_cube(bm_s, size=1.0, matrix=m)
    # Flanking low broken curb stones on step sides
    for side in (-2.35, 2.35):
        for k in (1, 4):
            sy = 17.8 - k * 0.92
            sx = -12.6 - k * 0.24 + side
            sz = valley_floor_z(sx, sy) + 0.15
            m = (Matrix.Translation((sx, sy, sz))
                 @ Matrix.Rotation(math.radians(-14.0 + side * 3.0), 4, 'Z')
                 @ Matrix.Diagonal((0.85, 1.35, 0.85, 1.0)))
            bmesh.ops.create_cube(bm_s, size=1.0, matrix=m)
    bmesh.ops.recalc_face_normals(bm_s, faces=bm_s.faces[:])
    mesh_s = bpy.data.meshes.new("PH_Upper_Steps_Detail")
    bm_s.to_mesh(mesh_s)
    bm_s.free()
    for p in mesh_s.polygons:
        p.use_smooth = False
    steps_obj = bpy.data.objects.new("PH_Upper_Steps", mesh_s)
    steps_obj.data.materials.append(mat_ruin)
    link_obj(steps_obj, col_ref)

    return arch_obj, steps_obj


def build_frostbearing_tree_site_placeholder(col_ref, sec_meshes, mat_rock, mat_ruin):
    """
    Region C Landmark Placeholder: Frostbearing Tree (忍冬之树) site in midground basin
    (inspired by Frostbearing_Tree.png & Snow-Covered_Path.png red landmark glow).
    Pure white-model fractured rock-shard crater ring + central plinth marker (NO tree foliage/materials).
    """
    cx, cy = 12.8, 66.5
    cz = valley_floor_z(cx, cy)

    objs = []
    # Central low octagonal stone plinth marker (pure geometric placeholder)
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=8,
        radius1=2.1, radius2=1.65, depth=1.6,
        matrix=Matrix.Translation((cx, cy, cz + 0.25))
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new("PH_Frostbearing_Tree_Plinth")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    plinth = bpy.data.objects.new("PH_Frostbearing_Tree_Site", mesh)
    plinth.data.materials.append(mat_ruin)
    link_obj(plinth, col_ref)
    objs.append(plinth)

    # Ring of 5 jagged fractured rock shards framing the Frostbearing Tree crater (from Frostbearing_Tree.png!)
    shard_tpl = sec_meshes.get("DS_Rock_07_Wedge_TallBlade_Bare") or sec_meshes.get("DS_Rock_10_SharpRidge_Fin_Bare")
    if shard_tpl:
        shard_specs = [
            (-4.2, -1.8, 0.72, 0.55, 0.92, (12, -18, 28)),
            (-3.1, 3.4, 0.65, 0.52, 0.78, (-10, -14, 110)),
            (1.2, 4.6, 0.76, 0.58, 1.05, (-15, 8, 175)),
            (4.4, 1.4, 0.68, 0.54, 0.86, (-6, 16, -112)),
            (3.4, -3.2, 0.62, 0.48, 0.72, (14, 15, -42)),
        ]
        for idx, (dx, dy, sx, sy, sz, rot) in enumerate(shard_specs, 1):
            px, py = cx + dx, cy + dy
            pz = valley_floor_z(px, py) - 0.9
            objs.append(place_embedded_rock(
                f"GEO_C_FrostTree_Shard_{idx:02d}", shard_tpl, col_ref, mat_rock,
                location=(px, py, pz), rotation_deg=rot, scale_xyz=(sx, sy, sz),
                shear_xz=(0.12 if idx % 2 else -0.10, 0.08),
            ))
    return objs


def add_stage_16c_cameras(scene):
    """
    Keep ALL 5 Stage 1.6B.2 cameras UNTOUCHED (for exact A/B comparison!)
    and add 4 new inspection cameras required by Stage 1.6C:
      - CAM_ThirdPerson
      - CAM_LeftCliff_Closeup
      - CAM_RightCliff_Closeup
      - CAM_Midground_Closeup
    """
    col_cam = get_or_create_collection("03_Cameras_Lights")

    def add_cam(name, loc, target, lens=32.0):
        old = bpy.data.objects.get(name)
        if old:
            bpy.data.objects.remove(old, do_unlink=True)
        cdata = bpy.data.cameras.new(name)
        cdata.lens = lens
        cdata.clip_start = 0.2
        cdata.clip_end = 1500.0
        cobj = bpy.data.objects.new(name, cdata)
        cobj.location = Vector(loc)
        direction = Vector(target) - Vector(loc)
        cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(cobj, col_cam)
        return cobj

    # 1. Third-person gameplay camera behind/above REF_Human_175cm (X=3.8, Y=28.5) — full-body character framing!
    tp_x, tp_y = 6.8, 17.5
    tp_z = valley_floor_z(tp_x, tp_y) + 2.65
    add_cam("CAM_ThirdPerson", loc=(tp_x, tp_y, tp_z), target=(3.8, 44.0, 11.2), lens=28.0)

    # 2. Left Cliff Close-up (unobstructed view of diagonal fault ribs, L2 peak & Hero Rock fusion)
    add_cam("CAM_LeftCliff_Closeup", loc=(24.0, 38.0, 26.0), target=(-20.0, 56.0, 28.0), lens=28.0)

    # 3. Right Cliff Close-up (unobstructed from open basin: Block A headland, Block B overhang & lower rock benches)
    add_cam("CAM_RightCliff_Closeup", loc=(4.0, 32.0, 18.5), target=(32.0, 48.0, 21.5), lens=30.0)

    # 4. Midground & Basin Close-up (inspecting stepped outcrop, Frostbearing Tree site, archway & steps)
    add_cam("CAM_Midground_Closeup", loc=(-10.0, 36.0, 21.5), target=(15.5, 82.0, 11.5), lens=34.0)


def collect_qa_metrics():
    metrics = {
        "stage": "1.6C",
        "objects": {},
        "totals": {"verts": 0, "tris": 0, "non_manifold_edges": 0, "degenerate_faces": 0, "mesh_count": 0},
    }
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
        bbox = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        xs = [p.x for p in bbox]
        ys = [p.y for p in bbox]
        zs = [p.z for p in bbox]
        metrics["objects"][obj.name] = {
            "verts": verts,
            "tris": tris,
            "non_manifold_edges": nm,
            "degenerate_faces": deg,
            "dimensions_m": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        }
        metrics["totals"]["verts"] += verts
        metrics["totals"]["tris"] += tris
        metrics["totals"]["non_manifold_edges"] += nm
        metrics["totals"]["degenerate_faces"] += deg
        metrics["totals"]["mesh_count"] += 1
        bm.free()
    return metrics


def main():
    # 1. Open approved Stage 1.6B.2 scene (preserving cameras, lighting, layout & silhouettes!)
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # Reuse exact Stage 1.6B.2 clay materials so embedded hero rocks blend seamlessly into mother terrain!
    mat_rock = bpy.data.materials.get("MAT_Clay_Rock_Neutral")
    mat_far = bpy.data.materials.get("MAT_Clay_Far_Massif")
    mat_ruin = bpy.data.materials.get("MAT_Clay_Ruin_Placeholder")

    col_hero_left = get_or_create_collection("05_Stage16C_Left_Geology")
    col_hero_right = get_or_create_collection("06_Stage16C_Right_Geology")
    col_hero_mid = get_or_create_collection("07_Stage16C_Midground_Geology")
    col_hero_far = get_or_create_collection("08_Stage16C_Far_Geology")
    col_ref = get_or_create_collection("04_Scale_And_Landmarks")

    # 2. PASS 1 — Mother-Terrain Secondary Geological Facet & Strata Sculpting (distance-tiered)
    refine_mother_massif_geology(
        bpy.data.objects.get("GEO_Left_Mountain_Massif"),
        strike_dir=(0.64, 0.77, 0.0), dip_deg=54.0, strata_step=5.4, amp=0.82, cuts=1, seed=1.1
    )
    refine_mother_massif_geology(
        bpy.data.objects.get("GEO_Right_Cliff_Massif"),
        strike_dir=(-0.80, -0.60, 0.0), dip_deg=56.0, strata_step=5.6, amp=0.85, cuts=1, seed=2.3
    )
    refine_mother_massif_geology(
        bpy.data.objects.get("GEO_Midground_Stepped_Outcrop"),
        strike_dir=(0.45, -0.89, 0.0), dip_deg=42.0, strata_step=3.8, amp=0.52, cuts=1, seed=3.7
    )
    refine_mother_massif_geology(
        bpy.data.objects.get("GEO_FG_Perched_Ledge"),
        strike_dir=(0.70, 0.70, 0.0), dip_deg=45.0, strata_step=3.2, amp=0.28, cuts=1, seed=4.2
    )
    # Far range: controlled macro fault planes (1 cut, larger strata step -> crisp alpine planes, no noise!)
    for far_name, s_dir, s_seed in (
        ("GEO_Far_BG1_Escarpment", (0.60, -0.80, 0.0), 5.1),
        ("GEO_Far_BG2_TiltedMassif", (0.76, -0.65, 0.0), 6.4),
        ("GEO_Far_BG3_FarRightPeak", (0.72, -0.69, 0.0), 7.8),
    ):
        refine_mother_massif_geology(
            bpy.data.objects.get(far_name),
            strike_dir=s_dir, dip_deg=48.0, strata_step=9.5, amp=1.15, cuts=1, seed=s_seed
        )

    # 3. PASS 2 — Load Bare Hero Rock & Secondary Ledge Templates (ZERO snow caps!)
    hero_names = [
        "DS_Hero_01_MultiTierCliff_Bare",
        "DS_Hero_02_TiltedFaultWall_Bare",
        "DS_Hero_03_BladeRidge_Bare",
        "DS_Hero_04_SteppedStrataWall_Bare",
        "DS_Hero_05_ConcaveOverhang_Bare",
        "DS_Hero_06_GiantWedgePeak_Bare",
        "DS_Hero_07_CanyonSidewall_Bare",
    ]
    sec_names = [
        "DS_Rock_06_StrataWall_Terrace_Bare",
        "DS_Rock_07_Wedge_TallBlade_Bare",
        "DS_Rock_10_SharpRidge_Fin_Bare",
        "DS_Rock_12_FracturedSlab_Flat_Bare",
        "DS_Rock_13_FracturedSlab_Tilted_Bare",
    ]
    hero_meshes = load_library_meshes(HERO_LIB_BLEND, hero_names)
    sec_meshes = load_library_meshes(SEC_LIB_BLEND, sec_names)

    # ---- REGION A: LEFT PRIMARY MOUNTAIN (Snow-Covered_Path.png L1/L2 + Dragonspine.png) ----
    # Surface-snapped & deeply buried (50%-65% inside mother mountain) OR ground-anchored!
    # Strictly preserves the approved Stage 1.6B.2 outer silhouette — ZERO floating bottoms!
    left_massif = bpy.data.objects.get("GEO_Left_Mountain_Massif")
    right_massif = bpy.data.objects.get("GEO_Right_Cliff_Massif")
    mid_outcrop = bpy.data.objects.get("GEO_Midground_Stepped_Outcrop")
    bg1_massif = bpy.data.objects.get("GEO_Far_BG1_Escarpment")
    bg2_massif = bpy.data.objects.get("GEO_Far_BG2_TiltedMassif")

    # Region A — Left Mountain: Ground-anchored tall cliff ribs + deeply buried upper strata faces
    embed_into_cliff_surface(
        "GEO_A_Left_FaultRib_01", hero_meshes["DS_Hero_02_TiltedFaultWall_Bare"], left_massif,
        col_hero_left, mat_rock,
        probe_xyz=(-16.0, 18.0, 26.0), embed_depth_m=4.8,
        rotation_deg=(12, 26, -34), scale_xyz=(1.45, 1.55, 2.85),
        shear_xy=(0.08, 0.0), shear_xz=(-0.22, 0.14), ground_anchor=True,
    )
    embed_into_cliff_surface(
        "GEO_A_Left_MultiCliff_02", hero_meshes["DS_Hero_01_MultiTierCliff_Bare"], left_massif,
        col_hero_left, mat_rock,
        probe_xyz=(-13.0, 38.0, 22.0), embed_depth_m=7.8,
        rotation_deg=(14, 28, -32), scale_xyz=(1.55, 1.60, 2.05),
        shear_xy=(-0.08, 0.06), shear_xz=(-0.20, 0.12), ground_anchor=True,
    )
    embed_into_cliff_surface(
        "GEO_A_Left_FaultRib_03", hero_meshes["DS_Hero_02_TiltedFaultWall_Bare"], left_massif,
        col_hero_left, mat_rock,
        probe_xyz=(-14.0, 56.0, 18.0), embed_depth_m=4.6,
        rotation_deg=(14, 18, -36), scale_xyz=(1.35, 1.45, 2.25),
        shear_xy=(0.06, -0.05), shear_xz=(-0.16, 0.08), ground_anchor=True,
    )
    # Iconic L2 Notched Shoulder Peak blade buttress (ground-anchored from valley floor up into L2!)
    embed_into_cliff_surface(
        "GEO_A_Left_L2_BladePeak_04", hero_meshes["DS_Hero_03_BladeRidge_Bare"], left_massif,
        col_hero_left, mat_rock,
        probe_xyz=(-10.0, 92.0, 22.0), embed_depth_m=4.5,
        rotation_deg=(10, 18, -42), scale_xyz=(1.50, 1.55, 3.20),
        shear_xy=(-0.06, 0.08), shear_xz=(-0.14, 0.12), ground_anchor=True,
    )
    # Stepped strata benches grounding the left cliff base along the upper-left trail bench
    embed_into_cliff_surface(
        "GEO_A_Left_BaseStrata_05", hero_meshes["DS_Hero_04_SteppedStrataWall_Bare"], left_massif,
        col_hero_left, mat_rock,
        probe_xyz=(-16.5, 26.0, 15.0), embed_depth_m=3.2,
        rotation_deg=(4, 8, -24), scale_xyz=(1.35, 1.30, 1.25), ground_anchor=True,
    )
    embed_into_cliff_surface(
        "GEO_A_Left_BaseStrata_06", hero_meshes["DS_Hero_07_CanyonSidewall_Bare"], left_massif,
        col_hero_left, mat_rock,
        probe_xyz=(-11.5, 74.0, 12.0), embed_depth_m=3.8,
        rotation_deg=(5, 10, -32), scale_xyz=(1.25, 1.25, 1.45), ground_anchor=True,
    )

    # ---- REGION B: RIGHT CLIFF MASSIF (Snow-Covered_Path.png R1/R2 + Dragonspine_Preview.png + Wyrmrest_Valley.png) ----
    # Ground-anchored massive cliff buttresses + deeply buried concave overhang + grounded lower rock benches!
    embed_into_cliff_surface(
        "GEO_B_Right_Headland_01", hero_meshes["DS_Hero_01_MultiTierCliff_Bare"], right_massif,
        col_hero_right, mat_rock,
        probe_xyz=(24.0, 24.0, 24.0), embed_depth_m=5.2,
        rotation_deg=(8, -22, 150), scale_xyz=(1.65, 1.60, 2.90),
        shear_xy=(-0.08, 0.05), shear_xz=(0.18, -0.08), ground_anchor=True,
    )
    embed_into_cliff_surface(
        "GEO_B_Right_ConcaveBay_02", hero_meshes["DS_Hero_05_ConcaveOverhang_Bare"], right_massif,
        col_hero_right, mat_rock,
        probe_xyz=(31.0, 46.0, 18.0), embed_depth_m=4.8,
        rotation_deg=(6, -14, 162), scale_xyz=(1.55, 1.50, 2.45),
        shear_xy=(0.10, -0.06), shear_xz=(0.14, 0.05), ground_anchor=True,
    )
    embed_into_cliff_surface(
        "GEO_B_Right_Shoulder_03", hero_meshes["DS_Hero_07_CanyonSidewall_Bare"], right_massif,
        col_hero_right, mat_rock,
        probe_xyz=(34.0, 68.0, 16.0), embed_depth_m=4.6,
        rotation_deg=(10, -16, 128), scale_xyz=(1.50, 1.45, 2.20),
        shear_xy=(-0.06, 0.10), shear_xz=(0.12, -0.10), ground_anchor=True,
    )
    # Lower-right stepped cliff-to-basin rock benches (sunk -2.0m below minimum footprint Z -> ZERO floating corners!)
    for nm, tpl, px, py, rot, sc in (
        ("GEO_B_Right_BaseTerrace_04", hero_meshes["DS_Hero_04_SteppedStrataWall_Bare"], 24.5, 34.0, (2, -6, 154), (1.35, 1.25, 1.05)),
        ("GEO_B_Right_BaseTerrace_05", sec_meshes["DS_Rock_06_StrataWall_Terrace_Bare"], 26.5, 52.0, (2, -4, 136), (1.75, 1.60, 1.20)),
        ("GEO_B_Right_BaseSlab_06", sec_meshes["DS_Rock_12_FracturedSlab_Flat_Bare"], 21.5, 44.0, (1, -3, 168), (1.55, 1.40, 1.35)),
    ):
        gz = min_ground_z_footprint(px, py, radius=5.5)
        place_embedded_rock(nm, tpl, col_hero_right, mat_rock, (px, py, gz - 1.6), rot, sc)

    # ---- REGION C: MIDGROUND STEPPED OUTCROP & BASIN TRANSITIONS (Snow-Covered_Path.png + Frostbearing_Tree.png) ----
    # Ground-anchored multi-tiered rock formations emerging crisply across the midground outcrop!
    gz_dome = min_ground_z_footprint(13.0, 89.5, radius=6.0)
    place_embedded_rock(
        "GEO_C_MidOutcrop_Dome_01", hero_meshes["DS_Hero_06_GiantWedgePeak_Bare"], col_hero_mid, mat_rock,
        location=(12.5, 88.5, gz_dome + 0.6), rotation_deg=(6, 10, -18), scale_xyz=(1.42, 1.32, 1.24),
        shear_xy=(0.08, -0.05), shear_xz=(-0.06, 0.05),
    )
    gz_terr = min_ground_z_footprint(25.5, 94.0, radius=6.5)
    place_embedded_rock(
        "GEO_C_MidOutcrop_Terrace_02", hero_meshes["DS_Hero_04_SteppedStrataWall_Bare"], col_hero_mid, mat_rock,
        location=(25.5, 93.0, gz_terr + 0.4), rotation_deg=(2, -5, 12), scale_xyz=(1.75, 1.55, 1.22),
        shear_xy=(-0.06, 0.04),
    )
    gz_sh = min_ground_z_footprint(18.5, 81.0, radius=5.0)
    place_embedded_rock(
        "GEO_C_MidOutcrop_FrontShelf_03", sec_meshes["DS_Rock_12_FracturedSlab_Flat_Bare"], col_hero_mid, mat_rock,
        location=(18.5, 80.5, gz_sh - 0.6), rotation_deg=(2, 2, -12), scale_xyz=(2.05, 1.65, 1.45),
    )
    for nm, tpl, px, py, rot, sc in (
        ("GEO_C_Bench_RetainLedge_04", sec_meshes["DS_Rock_13_FracturedSlab_Tilted_Bare"], -9.5, 20.0, (4, 8, -24), (1.30, 1.20, 1.15)),
        ("GEO_C_Bench_RetainLedge_05", sec_meshes["DS_Rock_12_FracturedSlab_Flat_Bare"], -8.5, 32.0, (2, 6, -32), (1.35, 1.15, 1.20)),
    ):
        gz = min_ground_z_footprint(px, py, radius=4.0)
        place_embedded_rock(nm, tpl, col_hero_mid, mat_rock, (px, py, gz - 1.5), rot, sc)

    # Frostbearing Tree landmark placeholder ring in midground basin
    build_frostbearing_tree_site_placeholder(col_ref, sec_meshes, mat_rock, mat_ruin)

    # ---- REGION D: MID-FAR & FAR MOUNTAIN GEOLOGICAL ACCENTS (Dragonspine.png + Dragonspine_Preview.png) ----
    # Ground-anchored macro fault buttresses deeply buried inside BG1 & BG2 cores (ZERO floating/sideways spikes!)
    embed_into_cliff_surface(
        "GEO_D_Far_BG1_Crag_01", hero_meshes["DS_Hero_02_TiltedFaultWall_Bare"], bg1_massif,
        col_hero_far, mat_far,
        probe_xyz=(66.0, 172.0, 14.0), embed_depth_m=9.5,
        rotation_deg=(6, -12, 158), scale_xyz=(2.60, 2.40, 2.40),
        shear_xy=(0.08, 0.0), shear_xz=(0.12, 0.0), ground_anchor=True,
    )
    embed_into_cliff_surface(
        "GEO_D_Far_BG2_PrimaryFault_02", hero_meshes["DS_Hero_06_GiantWedgePeak_Bare"], bg2_massif,
        col_hero_far, mat_far,
        probe_xyz=(24.0, 274.0, 26.0), embed_depth_m=12.0,
        rotation_deg=(8, 12, -20), scale_xyz=(3.20, 3.00, 4.20),
        shear_xy=(-0.10, 0.06), shear_xz=(-0.12, 0.06), ground_anchor=True,
    )

    # 4. PASS 3 — Upgrade Local Ruins (Region E: Archway & Upper Steps)
    upgrade_ruin_archway_and_steps(col_ref, mat_ruin, mat_rock)

    # 5. Add 4 new Stage 1.6C close-up & gameplay cameras (keeping all 5 Stage 1.6B.2 cameras intact!)
    add_stage_16c_cameras(scene)
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    # Lock viewport shading to SOLID (EEVEE safety on this machine)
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
    nm_bad = {k: v["non_manifold_edges"] for k, v in metrics["objects"].items() if v["non_manifold_edges"] > 0}
    deg_bad = {k: v["degenerate_faces"] for k, v in metrics["objects"].items() if v["degenerate_faces"] > 0}
    print("NON_MANIFOLD_OBJECTS:", nm_bad)
    print("DEGENERATE_OBJECTS:", deg_bad)


if __name__ == "__main__":
    main()
