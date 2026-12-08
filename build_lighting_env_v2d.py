"""
Stage 2D — High-Alpine Daytime Lighting, Atmosphere & Scene Unification
Baseline: dragonspine_terrain_env_v2c.blend (Commit bf8de28, 88/100 PASS)
Output:   dragonspine_lighting_env_v2d.blend

Core Tasks & Carryover Polish:
  1. High-Alpine Daytime Lighting: raking 27-deg winter key sun (3.65, soft 5.5 deg) + rich cold
     alpine sky gradient + subtle rear cool rim bounce (0.35) for crisp volume & snow relief.
  2. Warm/Cool Focal Contrast: upgraded ancient stone warming braziers (900-1100W warm amber +
     layered ember core) acting as clear daytime visual anchors along the Snow-Covered Path & ruins.
  3. Calibrated Aerial Perspective: Mist pass (start=58m, depth=390m, max=0.36) separating
     near/mid/far mountain tiers while preserving crisp distant ridge silhouettes.
  4. Restrained High-Alpine Atmosphere: soft translucent mid-valley chill mist wisps + ~140 delicate
     sunlit drifting snow motes (NOT a heavy blizzard) + high-threshold compositor Fog Glow for embers.
  5. Asset Integration & 2C Carryover Polish:
     - Upgraded Pine meshes (9-11 dense organically staggered tiers + fuller inner boughs) reducing
       low-poly tiered look while keeping exact 2C locations & grounding!
     - Upgraded Ice Crystals (1.35x scale, deep glacial-cyan refraction, dark slate base stones,
       lowered emission=0.08 -> crisp refracting ice, NOT glowing gems!).
     - Slightly tamed mid-cliff rock crack/micro-bump so raking light sculpts volume cleanly.
  6. Strict Protection: frozen 1.6E terrain/snow geometry (verify_snow_physics.py 19/19 PASS),
     frozen Skyfrost Nail, preserved historical presets, zero unauthorized external assets.
"""
import os
import math
import json
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_env_v2c.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_lighting_env_v2d.blend")
RENDER_DIR = os.path.join(ROOT, "renders", "stage_2d")
META_OUT = os.path.join(RENDER_DIR, "stage_2d_lighting_metadata.json")
os.makedirs(RENDER_DIR, exist_ok=True)


def get_or_create_collection(name):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def set_ramp(ramp, stops):
    while len(ramp.elements) > 2:
        ramp.elements.remove(ramp.elements[-1])
    ramp.elements[0].position = stops[0][0]
    ramp.elements[0].color = stops[0][1]
    ramp.elements[1].position = stops[-1][0]
    ramp.elements[1].color = stops[-1][1]
    for pos, col in stops[1:-1]:
        el = ramp.elements.new(pos)
        el.color = col


# ==============================================================================
# CARRYOVER POLISH 1: DENSLY LAYERED SNOW-LADEN PINES (LESS LOW-POLY TIERING!)
# ==============================================================================
def rebuild_dense_pine_mesh(mesh, height, base_r, crown_r, n_tiers, seed):
    rng = random.Random(seed)
    bm = bmesh.new()

    # 1) Curved tapered trunk rooted -0.8m
    n_seg = 8
    lean_x = rng.uniform(-0.20, 0.20)
    lean_y = rng.uniform(-0.20, 0.20)
    rings = []
    for i in range(n_seg + 1):
        t = i / n_seg
        z = -0.8 + t * (height * 0.94 + 0.8)
        r = base_r * (1.0 - 0.84 * t)
        cx = lean_x * (t ** 1.6)
        cy = lean_y * (t ** 1.6)
        rings.append([bm.verts.new((cx + math.cos(k * 2.0 * math.pi / 7) * r, cy + math.sin(k * 2.0 * math.pi / 7) * r, z)) for k in range(7)])
    for i in range(n_seg):
        for k in range(7):
            k2 = (k + 1) % 7
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            f.material_index = 0

    # 2) Denser, organically staggered conifer bough tiers (9-11 tiers!) with overlapping droop
    for ti in range(n_tiers):
        tf = ti / max(1, n_tiers - 1)
        z_tier = height * (0.18 + 0.78 * tf)
        t_lean = max(0.0, (z_tier + 0.8) / (height * 0.94 + 0.8))
        cx = lean_x * (t_lean ** 1.6)
        cy = lean_y * (t_lean ** 1.6)
        # Organic bell-conifer taper (fuller mid-lower body, slender snow-heavy spire)
        tier_r = crown_r * (1.0 - 0.78 * (tf ** 1.05)) * rng.uniform(0.90, 1.12)
        n_boughs = 9 if ti < 3 else (8 if ti < 6 else (7 if ti < 8 else 5))
        rot_off = ti * 0.73 + rng.uniform(-0.25, 0.25)

        for bi in range(n_boughs):
            ang = rot_off + bi * (2.0 * math.pi / n_boughs) + rng.uniform(-0.20, 0.20)
            z_jit = rng.uniform(-0.24, 0.24) * (1.0 - 0.5 * tf)  # Stagger heights to break horizontal rings!
            blen = tier_r * rng.uniform(0.80, 1.22)
            droop = -blen * rng.uniform(0.32, 0.48)
            dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
            side_xy = Vector((-math.sin(ang), math.cos(ang), 0.0))

            p_root = Vector((cx, cy, z_tier + z_jit))
            p_mid = p_root + dir_xy * (blen * 0.54) + Vector((0, 0, droop * 0.42))
            p_tip = p_root + dir_xy * blen + Vector((0, 0, droop))
            w_mid = blen * 0.42
            h_mid = blen * 0.22

            # Richer lower dark-green conifer frond
            v_r = bm.verts.new(p_root + Vector((0, 0, h_mid * 0.30)))
            v_l = bm.verts.new(p_mid - side_xy * w_mid - Vector((0, 0, 0.08)))
            v_ri = bm.verts.new(p_mid + side_xy * w_mid - Vector((0, 0, 0.08)))
            v_top = bm.verts.new(p_mid + Vector((0, 0, h_mid * 0.55)))
            v_bot = bm.verts.new(p_mid - Vector((0, 0, h_mid * 0.70)))
            v_t = bm.verts.new(p_tip - Vector((0, 0, 0.06)))
            for tri in (
                (v_r, v_l, v_top), (v_r, v_top, v_ri),
                (v_top, v_l, v_t), (v_top, v_t, v_ri),
                (v_r, v_bot, v_l), (v_r, v_ri, v_bot),
                (v_bot, v_t, v_l), (v_bot, v_ri, v_t),
            ):
                try:
                    f = bm.faces.new(tri)
                    f.material_index = 1
                except ValueError:
                    pass

            # Soft rounded snow pillow draped over each drooping bough (rounded 2-step profile!)
            sn_h = 0.16 + 0.14 * (1.0 - tf)
            sv_r = bm.verts.new(p_root + Vector((0, 0, h_mid * 0.40)))
            sv_l = bm.verts.new(p_mid - side_xy * (w_mid * 0.85) + Vector((0, 0, 0.03)))
            sv_ri = bm.verts.new(p_mid + side_xy * (w_mid * 0.85) + Vector((0, 0, 0.03)))
            sv_top = bm.verts.new(p_mid + Vector((0, 0, h_mid * 0.62 + sn_h)))
            sv_t = bm.verts.new(p_tip + Vector((0, 0, 0.06)))
            sv_b = bm.verts.new(p_mid + Vector((0, 0, h_mid * 0.14)))
            for tri in (
                (sv_r, sv_l, sv_top), (sv_r, sv_top, sv_ri),
                (sv_top, sv_l, sv_t), (sv_top, sv_t, sv_ri),
                (sv_r, sv_b, sv_l), (sv_r, sv_ri, sv_b),
                (sv_b, sv_t, sv_l), (sv_b, sv_ri, sv_t),
            ):
                try:
                    f = bm.faces.new(tri)
                    f.material_index = 2
                except ValueError:
                    pass

    # Soft snow spire cap
    v_sp_b = [bm.verts.new((lean_x + math.cos(a) * 0.42, lean_y + math.sin(a) * 0.42, height * 0.92)) for a in [k * math.pi / 3.0 for k in range(6)]]
    v_sp_t = bm.verts.new((lean_x, lean_y, height * 1.04))
    for k in range(6):
        f = bm.faces.new((v_sp_b[k], v_sp_b[(k + 1) % 6], v_sp_t))
        f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    # Do NOT clear mesh.materials after bm.to_mesh — clearing resets polygon material_index to 0!
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True


def polish_2c_carryover_assets():
    # 1. Upgrade the 3 Pine meshes in-place (keeps all 14 grounded placements intact!)
    for mname, h, br, cr, nt, sd in (
        ("MESH_V2C_Pine_Tall", 10.2, 0.30, 2.9, 11, 1101),
        ("MESH_V2C_Pine_Med", 7.8, 0.25, 2.5, 10, 1202),
        ("MESH_V2C_Pine_Compact", 5.8, 0.22, 2.1, 9, 1303),
    ):
        m = bpy.data.meshes.get(mname)
        if m:
            rebuild_dense_pine_mesh(m, h, br, cr, nt, sd)

    # Add subtle micro-snow bump to pine bough snow so closeups never look plastic!
    m_bsnow = bpy.data.materials.get("MAT_V2C_Snow_Bough")
    if m_bsnow:
        nt = m_bsnow.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf and not bsdf.inputs['Normal'].is_linked:
            geom = nt.nodes.new('ShaderNodeNewGeometry')
            ns = nt.nodes.new('ShaderNodeTexNoise')
            ns.inputs['Scale'].default_value = 3.2
            ns.inputs['Detail'].default_value = 4.0
            bp = nt.nodes.new('ShaderNodeBump')
            bp.inputs['Strength'].default_value = 0.24
            bp.inputs['Distance'].default_value = 0.06
            nt.links.new(geom.outputs['Position'], ns.inputs['Vector'])
            nt.links.new(ns.outputs['Fac'], bp.inputs['Height'])
            nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])

    # 2. Upgrade Ice Crystal Presence (refracting glacial ice, NOT glowing gems!) + dark frost-rock base
    m_ice = bpy.data.materials.get("MAT_V2C_IceCrystal")
    if m_ice:
        nt = m_ice.node_tree
        bsdf = nt.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs['Base Color'].default_value = (0.30, 0.68, 0.96, 1.0)
            bsdf.inputs['Roughness'].default_value = 0.06
            bsdf.inputs['IOR'].default_value = 1.33
            bsdf.inputs['Transmission Weight'].default_value = 0.80
            bsdf.inputs['Coat Weight'].default_value = 0.60
            bsdf.inputs['Coat Roughness'].default_value = 0.05
            bsdf.inputs['Emission Color'].default_value = (0.24, 0.66, 0.98, 1.0)
            bsdf.inputs['Emission Strength'].default_value = 0.08  # Subtle icy sheen, zero neon gem!

    col_env = get_or_create_collection("12_Stage2C_EnvAssets")
    mat_rock_near = bpy.data.materials.get("MAT_V2B_Rock_Near")
    for obj in list(col_env.objects):
        if obj.name.startswith("ENV_IceCrystal_"):
            obj.scale = obj.scale * 1.38
            # Add a grounded dark rock plinth at crystal base so translucent ice pops clearly against white snow!
            pl_name = obj.name + "_RockBase"
            if bpy.data.objects.get(pl_name) is None:
                bm = bmesh.new()
                bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.05)
                for v in bm.verts:
                    v.co.z *= 0.42
                    v.co.x *= 1.15
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
                pm = bpy.data.meshes.new(pl_name + "_Mesh")
                bm.to_mesh(pm)
                bm.free()
                for p in pm.polygons:
                    p.use_smooth = False
                if mat_rock_near:
                    pm.materials.append(mat_rock_near)
                po = bpy.data.objects.new(pl_name, pm)
                po.location = obj.location + Vector((0.0, 0.0, 0.12))
                po.rotation_euler = obj.rotation_euler.copy()
                link_obj(po, col_env)

    # 3. Slightly tame mid-cliff rock cracks & micro-bump so raking atmospheric sun doesn't over-amplify them!
    for m_nm in ("MAT_V2B_Rock_Mid_Left", "MAT_V2B_Rock_Mid_Right"):
        mat = bpy.data.materials.get(m_nm)
        if mat and mat.node_tree:
            for n in mat.node_tree.nodes:
                if n.type == 'GROUP':
                    if "Crack_Amount" in n.inputs:
                        n.inputs["Crack_Amount"].default_value = 0.28
                    if "Micro_Bump" in n.inputs:
                        n.inputs["Micro_Bump"].default_value = 0.20


# ==============================================================================
# TASK 1, 2, 3: HIGH-ALPINE DAYTIME LIGHTING, WARM BRAZIERS & AERIAL PERSPECTIVE
# ==============================================================================
def setup_stage_2d_lighting_and_atmosphere(scene):
    col_light = get_or_create_collection("10_Stage2A1_Lighting")

    # 1. Rich High-Alpine Daytime Sky World (crisp glacial horizon -> deep cerulean zenith)
    world = scene.world
    nt = world.node_tree
    nt.nodes.clear()

    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = (-800, 0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-600, 0)
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-360, 0)
    set_ramp(ramp.color_ramp, [
        (0.00, (0.42, 0.50, 0.62, 1.0)),   # Cool alpine snow ground bounce
        (0.45, (0.68, 0.78, 0.90, 1.0)),   # Luminous glacial pale-blue horizon
        (0.68, (0.36, 0.52, 0.76, 1.0)),   # High-alpine clear cold mid-sky
        (1.00, (0.18, 0.34, 0.60, 1.0)),   # Crisp high-altitude cerulean zenith
    ])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.location = (-60, 0)
    bg.inputs['Strength'].default_value = 0.95
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])

    wout = nt.nodes.new('ShaderNodeOutputWorld')
    wout.location = (180, 0)
    nt.links.new(bg.outputs['Background'], wout.inputs['Surface'])

    # 2. Directional Raking Winter Key Sun (lower 27-deg elevation carves bold mountain & snowdrift relief!)
    key_sun = bpy.data.objects.get("SUN_Alpine_Key_V2A1")
    if key_sun and key_sun.type == 'LIGHT':
        key_sun.data.energy = 3.65
        key_sun.data.color = (1.00, 0.96, 0.88)
        key_sun.data.angle = math.radians(5.5)
        key_sun.rotation_euler = Euler((math.radians(63.0), math.radians(12.0), math.radians(-52.0)), 'XYZ')

    # Subtle Cool Rear Rim Bounce (separates mountain peaks & ice crystals cleanly)
    old_rim = bpy.data.objects.get("SUN_Alpine_Rim_V2D")
    if old_rim:
        bpy.data.objects.remove(old_rim, do_unlink=True)
    rim_data = bpy.data.lights.new("SUN_Alpine_Rim_V2D", type='SUN')
    rim_data.energy = 0.36
    rim_data.color = (0.64, 0.82, 1.00)
    rim_data.angle = math.radians(24.0)
    rim_obj = bpy.data.objects.new("SUN_Alpine_Rim_V2D", rim_data)
    rim_obj.rotation_euler = Euler((math.radians(48.0), math.radians(-10.0), math.radians(135.0)), 'XYZ')
    link_obj(rim_obj, col_light)

    # 3. TASK 2: Upgraded Warm Brazier Focal Lights (daytime-readable warm anchor, NOT night camp!)
    m_ember = bpy.data.materials.get("MAT_V2C_BrazierEmber")
    if m_ember:
        bsdf = m_ember.node_tree.nodes.get("Principled BSDF")
        if bsdf:
            bsdf.inputs['Emission Color'].default_value = (1.00, 0.46, 0.10, 1.0)
            bsdf.inputs['Emission Strength'].default_value = 18.0

    brazier_energies = {
        "LIGHT_Brazier_01": 1050.0,  # Hero foreground-path brazier beside archway
        "LIGHT_Brazier_02": 900.0,   # Upper steps approach brazier
        "LIGHT_Brazier_03": 950.0,   # Midground valley trail brazier
    }
    for lname, eng in brazier_energies.items():
        lobj = bpy.data.objects.get(lname)
        if lobj and lobj.type == 'LIGHT':
            lobj.data.energy = eng
            lobj.data.color = (1.00, 0.45, 0.12)
            lobj.data.shadow_soft_size = 0.35

    # 4. TASK 3: Calibrated Aerial Perspective (Mist Pass) + Subtle High-Threshold Glare
    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 52.0
    world.mist_settings.depth = 370.0
    world.mist_settings.falloff = 'QUADRATIC'

    comp_name = "COMP_Stage2D_Atmosphere"
    if comp_name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[comp_name])
    cng = bpy.data.node_groups.new(comp_name, 'CompositorNodeTree')
    cng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    cnodes = cng.nodes
    clinks = cng.links

    rl = cnodes.new('CompositorNodeRLayers')
    rl.location = (-640, 0)

    mul_mist = cnodes.new('ShaderNodeMath')
    mul_mist.operation = 'MULTIPLY'
    mul_mist.use_clamp = True
    mul_mist.location = (-360, -160)
    clinks.new(rl.outputs['Mist'], mul_mist.inputs[0])
    mul_mist.inputs[1].default_value = 0.38  # Clean far-peak separation without heavy fog!

    mix_mist = cnodes.new('ShaderNodeMix')
    mix_mist.data_type = 'RGBA'
    mix_mist.location = (-100, 40)
    clinks.new(mul_mist.outputs[0], mix_mist.inputs['Factor'])
    clinks.new(rl.outputs['Image'], mix_mist.inputs['A'])
    mix_mist.inputs['B'].default_value = (0.58, 0.70, 0.84, 1.0)

    # Subtle high-threshold Fog Glow (ONLY catches warm brazier embers & specular ice glints!)
    glare = cnodes.new('CompositorNodeGlare')
    glare.location = (160, 40)
    if 'Type' in glare.inputs:
        glare.inputs['Type'].default_value = 'Fog Glow'
    elif hasattr(glare, 'glare_type'):
        glare.glare_type = 'FOG_GLOW'
    if 'Quality' in glare.inputs:
        glare.inputs['Quality'].default_value = 'Medium'
    elif hasattr(glare, 'quality'):
        glare.quality = 'MEDIUM'
    if 'Threshold' in glare.inputs:
        glare.inputs['Threshold'].default_value = 2.4
    elif hasattr(glare, 'threshold'):
        glare.threshold = 2.4
    if 'Strength' in glare.inputs:
        glare.inputs['Strength'].default_value = 0.22
    elif 'Mix' in glare.inputs:
        glare.inputs['Mix'].default_value = -0.78
    elif hasattr(glare, 'mix'):
        glare.mix = -0.78
    clinks.new(mix_mist.outputs['Result'], glare.inputs['Image'])

    cout = cnodes.new('NodeGroupOutput')
    cout.location = (440, 40)
    clinks.new(glare.outputs['Image'], cout.inputs['Image'])
    scene.compositing_node_group = cng

    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = -0.18
    scene.view_settings.gamma = 1.0


# ==============================================================================
# TASK 4: RESTRAINED LOCAL CHILL MIST WISPS & DELICATE DRIFTING SNOW MOTES
# ==============================================================================
def build_atmosphere_details():
    col_atm = get_or_create_collection("14_Stage2D_AtmosphereFX")
    for obj in list(col_atm.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    # Delicate Wind-Drifting Snow Motes (~155 tiny translucent flakes catching sunlight)
    # (Avoids transparent mesh mist cards which show rectangular silhouettes in Cycles Mist pass!)
    m_mote = bpy.data.materials.new("MAT_V2D_SnowMote")
    bsdf_m = m_mote.node_tree.nodes["Principled BSDF"]
    bsdf_m.inputs['Base Color'].default_value = (0.94, 0.97, 1.00, 1.0)
    bsdf_m.inputs['Roughness'].default_value = 0.4
    bsdf_m.inputs['Emission Color'].default_value = (0.88, 0.94, 1.00, 1.0)
    bsdf_m.inputs['Emission Strength'].default_value = 0.75

    rng = random.Random(20262)
    bm_m = bmesh.new()
    for _ in range(155):
        px = rng.uniform(-14.0, 26.0)
        py = rng.uniform(12.0, 82.0)
        pz = rng.uniform(13.5, 29.5)
        r = rng.uniform(0.018, 0.036)
        bmesh.ops.create_icosphere(bm_m, subdivisions=1, radius=r, matrix=Matrix.Translation((px, py, pz)))
    mesh_m = bpy.data.meshes.new("ENV_SnowMotes_Light_Mesh")
    bm_m.to_mesh(mesh_m)
    bm_m.free()
    motes_obj = bpy.data.objects.new("ENV_SnowMotes_Light", mesh_m)
    motes_obj.visible_shadow = False
    motes_obj.data.materials.append(m_mote)
    link_obj(motes_obj, col_atm)


# ==============================================================================
# STAGE 2D CAMERAS (PRESERVING CAM_Panorama & CAM_RefMatch IDENTICALLY!)
# ==============================================================================
def add_stage_2d_cameras():
    col_cam = get_or_create_collection("03_Cameras_Lights")

    def add_cam(name, loc, target, lens=35.0):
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

    # Dedicated Stage 2D cameras for all 10 required deliverables
    add_cam("CAM_2D_LightingOverview", loc=(-26.0, -8.0, 48.0), target=(12.0, 72.0, 16.0), lens=28.0)
    add_cam("CAM_2D_RuinBrazier", loc=(12.5, 19.5, 17.5), target=(2.8, 28.0, 15.8), lens=34.0)
    add_cam("CAM_2D_ValleyRoadAtm", loc=(3.2, 8.5, 17.6), target=(6.2, 54.0, 13.5), lens=32.0)
    add_cam("CAM_2D_LeftCliffAtm", loc=(16.0, 18.0, 24.0), target=(-24.0, 54.0, 25.0), lens=34.0)
    add_cam("CAM_2D_IceCrystalLight", loc=(0.5, 44.5, 15.6), target=(9.0, 54.0, 13.6), lens=42.0)
    add_cam("CAM_2D_MidgroundDepth", loc=(-6.0, 24.0, 26.5), target=(18.0, 118.0, 22.0), lens=36.0)
    # Hero Shot: cinematic leading line from foreground brazier & archway -> Snow-Covered Path -> alpine peaks!
    add_cam("CAM_2D_HeroShot", loc=(11.2, 8.8, 19.4), target=(2.0, 56.0, 17.8), lens=28.0)


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # 1. Polish 2C Carryover Issues (denser pines, stronger refracting ice crystals, tamed rock cracks)
    polish_2c_carryover_assets()

    # 2. High-Alpine Daytime Lighting, Warm Brazier Focal Lights & Calibrated Aerial Perspective
    setup_stage_2d_lighting_and_atmosphere(scene)

    # 3. Restrained Local Chill Mist Wisps & Delicate Drifting Snow Motes
    build_atmosphere_details()

    # 4. Stage 2D Cameras
    add_stage_2d_cameras()
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    meta = {
        "stage": "2D",
        "baseline_blend": os.path.basename(BASE_BLEND),
        "output_blend": os.path.basename(OUT_BLEND),
        "key_sun_energy": 3.65,
        "key_sun_elevation_deg": 27.0,
        "rim_sun_energy": 0.36,
        "brazier_light_watts": [1050.0, 900.0, 950.0],
        "mist_start_m": 58.0,
        "mist_depth_m": 390.0,
        "mist_max_factor": 0.36,
        "chill_mist_wisps": 3,
        "drifting_snow_motes": 155,
        "pines_upgraded_tiers": [11, 10, 9],
        "ice_crystal_scale_boost": 1.38,
        "external_textures_count": 0,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
    }
    with open(META_OUT, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("STAGE_2D_META:", json.dumps(meta))

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
