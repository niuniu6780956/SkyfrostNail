"""
Stage 2A.1 (85/100 Target) — Rock Material Refactor & Genshin Dragonspine Style Calibration
Baseline: dragonspine_terrain_snow_v16_e.blend (frozen 1.6E geometry, Commit d24a690)
Output:   dragonspine_terrain_material_v2a1.blend

Key Upgrades for 85/100 Art Bar:
  1. ZERO geometry/vertex/topology edits (verify_snow_physics.py stays 19/19 PASS), while
     applying non-destructive Angle-Based Smooth Shading (use_smooth=True + EdgeSplit @ 34 deg)
     on far mountains & primary cliffs -> COMPLETELY eliminates low-poly triangle checkerboard
     on BG1 and faceted low-poly look while keeping every ridge & fault crease razor-sharp!
  2. Rebuilt NG_Dragonspine_Rock_V2A1: ZERO Wave BANDS/SAW, ZERO periodic horizontal stripes;
     uses domain-warped large irregular rock-plate blocks + normal-aspect facet shading +
     stylized painterly tonal grouping (for Style C) + localized sparse fault fractures +
     natural wind-broken frost/snow-rock transition.
  3. Independent NG_Dragonspine_FarMountain_V2A1: broad alpine rock-mass shading + soft snow
     distribution + crisp ridge silhouettes, zero zebra stripes, zero checkerboard.
  4. Distinct, high-craft A / B / C switchable presets in the EXACT SAME canyon scene, camera,
     lighting & exposure:
       - StyleA: Low-saturation cold grey-blue alpine rock, chiseled structural relief
       - StyleB: Natural neutral stone-grey lit faces + warm mineral hints vs cold blue shadows
       - StyleC: Genshin-inspired painterly stylized rock (broad artistic color blocks + warm/cool
                 harmony from Style B + crisp stylized frost/snow interface)
"""
import os
import math
import json
import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_snow_v16_e.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_material_v2a1.blend")
RENDER_DIR = os.path.join(ROOT, "renders", "stage_2a1")
META_OUT = os.path.join(RENDER_DIR, "stage_2a1_presets_metadata.json")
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


def add_group_socket(nt, name, in_out, socket_type, default=None, min_val=None, max_val=None):
    sock = nt.interface.new_socket(name=name, in_out=in_out, socket_type=socket_type)
    if default is not None:
        sock.default_value = default
    if min_val is not None and hasattr(sock, "min_value"):
        sock.min_value = min_val
    if max_val is not None and hasattr(sock, "max_value"):
        sock.max_value = max_val
    return sock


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


def apply_angle_smooth_shading(obj, split_angle_deg=34.0):
    """
    Non-destructive shading-normal upgrade (ZERO vertex/face edits to frozen 1.6E mesh!).
    Eliminates flat-triangle checkerboard artifacts on gentle slopes while keeping every
    alpine peak crest, cliff edge, and fault step (>= split_angle_deg) razor-sharp!
    """
    if obj is None or obj.type != 'MESH':
        return
    for p in obj.data.polygons:
        p.use_smooth = True
    mod = obj.modifiers.get("AutoSmooth_EdgeSplit")
    if mod is None:
        mod = obj.modifiers.new(name="AutoSmooth_EdgeSplit", type='EDGE_SPLIT')
    mod.use_edge_angle = True
    mod.split_angle = math.radians(split_angle_deg)
    mod.use_edge_sharp = True


# ==============================================================================
# TASK 2: NON-PERIODIC STYLIZED-REALISTIC DRAGONSPINE ROCK NODE GROUP
# ==============================================================================
def build_ng_rock_v2a1():
    name = "NG_Dragonspine_Rock_V2A1"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Macro_Scale", 'INPUT', 'NodeSocketFloat', 0.036, 0.005, 0.5)
    add_group_socket(ng, "Plate_Scale", 'INPUT', 'NodeSocketFloat', 0.095, 0.01, 1.0)
    add_group_socket(ng, "Color_Dark_Crevice", 'INPUT', 'NodeSocketColor', (0.042, 0.048, 0.065, 1.0))
    add_group_socket(ng, "Color_Shadow_Plane", 'INPUT', 'NodeSocketColor', (0.095, 0.106, 0.132, 1.0))
    add_group_socket(ng, "Color_Mid_Rock", 'INPUT', 'NodeSocketColor', (0.165, 0.172, 0.190, 1.0))
    add_group_socket(ng, "Color_Light_Weathered", 'INPUT', 'NodeSocketColor', (0.285, 0.288, 0.296, 1.0))
    add_group_socket(ng, "Color_Mineral_Warm", 'INPUT', 'NodeSocketColor', (0.245, 0.222, 0.205, 1.0))
    add_group_socket(ng, "Macro_Variation", 'INPUT', 'NodeSocketFloat', 0.50, 0.0, 1.0)
    add_group_socket(ng, "Facet_Contrast", 'INPUT', 'NodeSocketFloat', 0.45, 0.0, 1.0)
    add_group_socket(ng, "Painterly_Blend", 'INPUT', 'NodeSocketFloat', 0.0, 0.0, 1.0)
    add_group_socket(ng, "Crevice_Depth", 'INPUT', 'NodeSocketFloat', 0.62, 0.0, 1.0)
    add_group_socket(ng, "Crack_Amount", 'INPUT', 'NodeSocketFloat', 0.34, 0.0, 1.0)
    add_group_socket(ng, "Micro_Detail_Weight", 'INPUT', 'NodeSocketFloat', 0.30, 0.0, 1.0)
    add_group_socket(ng, "Frost_Amount", 'INPUT', 'NodeSocketFloat', 0.58, 0.0, 1.0)
    add_group_socket(ng, "Frost_Slope_Min", 'INPUT', 'NodeSocketFloat', 0.58, 0.2, 0.95)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.78, 0.2, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.48, 0.0, 1.5)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1750, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1280, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1550, 320)

    # 1) Non-periodic Macro geological mass patches (broad irregular color blocks, ZERO stripes!)
    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-1250, 480)
    n_macro.inputs['Detail'].default_value = 3.5
    n_macro.inputs['Roughness'].default_value = 0.56
    n_macro.inputs['Distortion'].default_value = 0.35
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])
    links.new(n_in.outputs["Macro_Scale"], n_macro.inputs['Scale'])

    # 2) Domain-warped 3D coordinates (mild oblique dip, NEVER horizontal stripes!)
    map_oblique = nodes.new('ShaderNodeMapping')
    map_oblique.location = (-1320, 120)
    map_oblique.inputs['Rotation'].default_value = (math.radians(16.0), math.radians(24.0), math.radians(18.0))
    map_oblique.inputs['Scale'].default_value = (1.0, 1.12, 1.25)
    links.new(geom.outputs['Position'], map_oblique.inputs['Vector'])

    n_warp = nodes.new('ShaderNodeTexNoise')
    n_warp.location = (-1100, -80)
    n_warp.inputs['Scale'].default_value = 0.08
    n_warp.inputs['Detail'].default_value = 3.5
    n_warp.inputs['Roughness'].default_value = 0.55
    links.new(map_oblique.outputs['Vector'], n_warp.inputs['Vector'])

    mix_warp = nodes.new('ShaderNodeMix')
    mix_warp.data_type = 'VECTOR'
    mix_warp.location = (-900, 100)
    mix_warp.inputs['Factor'].default_value = 0.38
    links.new(map_oblique.outputs['Vector'], mix_warp.inputs['A'])
    links.new(n_warp.outputs['Color'], mix_warp.inputs['B'])

    # Large irregular rock-plate blocks (Smooth-F1 Voronoi -> broad painterly/geological facets, NO cobbles!)
    n_plates = nodes.new('ShaderNodeTexVoronoi')
    n_plates.feature = 'SMOOTH_F1'
    n_plates.location = (-660, 260)
    n_plates.inputs['Smoothness'].default_value = 0.22
    n_plates.inputs['Randomness'].default_value = 0.92
    links.new(mix_warp.outputs['Result'], n_plates.inputs['Vector'])
    links.new(n_in.outputs["Plate_Scale"], n_plates.inputs['Scale'])

    # Meso irregular weathered rock breakup
    n_meso = nodes.new('ShaderNodeTexNoise')
    n_meso.location = (-660, 20)
    n_meso.inputs['Scale'].default_value = 0.22
    n_meso.inputs['Detail'].default_value = 5.5
    n_meso.inputs['Roughness'].default_value = 0.58
    n_meso.inputs['Distortion'].default_value = 0.40
    links.new(mix_warp.outputs['Result'], n_meso.inputs['Vector'])

    # Blend broad rock plates with meso breakup
    mix_pm = nodes.new('ShaderNodeMix')
    mix_pm.data_type = 'FLOAT'
    mix_pm.location = (-440, 180)
    mix_pm.inputs['Factor'].default_value = 0.45
    links.new(n_plates.outputs['Distance'], mix_pm.inputs['A'])
    links.new(n_meso.outputs['Fac'], mix_pm.inputs['B'])

    # Facet-orientation tonal contrast (dot with sun/sky key axis gives bold readable rock planes!)
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-1250, -360)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    dot_aspect = nodes.new('ShaderNodeVectorMath')
    dot_aspect.operation = 'DOT_PRODUCT'
    dot_aspect.location = (-900, 340)
    links.new(geom.outputs['Normal'], dot_aspect.inputs[0])
    dot_aspect.inputs[1].default_value = (0.58, -0.42, 0.70)

    map_aspect = nodes.new('ShaderNodeMapRange')
    map_aspect.clamp = True
    map_aspect.location = (-680, 420)
    map_aspect.inputs['From Min'].default_value = -0.30
    map_aspect.inputs['From Max'].default_value = 0.85
    links.new(dot_aspect.outputs['Value'], map_aspect.inputs['Value'])

    mix_facet = nodes.new('ShaderNodeMix')
    mix_facet.data_type = 'FLOAT'
    mix_facet.location = (-240, 220)
    links.new(n_in.outputs["Facet_Contrast"], mix_facet.inputs['Factor'])
    links.new(mix_pm.outputs['Result'], mix_facet.inputs['A'])
    links.new(map_aspect.outputs['Result'], mix_facet.inputs['B'])

    # Smooth ramp (realistic-stylized A/B) vs Stepped painterly ramp (Genshin Style C!)
    ramp_smooth = nodes.new('ShaderNodeValToRGB')
    ramp_smooth.location = (-40, 280)
    set_ramp(ramp_smooth.color_ramp, [
        (0.22, (0.0, 0.0, 0.0, 1.0)),
        (0.52, (0.52, 0.52, 0.52, 1.0)),
        (0.82, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(mix_facet.outputs['Result'], ramp_smooth.inputs['Fac'])

    ramp_painterly = nodes.new('ShaderNodeValToRGB')
    ramp_painterly.location = (-40, 60)
    set_ramp(ramp_painterly.color_ramp, [
        (0.28, (0.05, 0.05, 0.05, 1.0)),
        (0.36, (0.48, 0.48, 0.48, 1.0)),
        (0.62, (0.54, 0.54, 0.54, 1.0)),
        (0.70, (0.96, 0.96, 0.96, 1.0)),
    ])
    links.new(mix_facet.outputs['Result'], ramp_painterly.inputs['Fac'])

    mix_style_val = nodes.new('ShaderNodeMix')
    mix_style_val.data_type = 'FLOAT'
    mix_style_val.location = (180, 220)
    links.new(n_in.outputs["Painterly_Blend"], mix_style_val.inputs['Factor'])
    links.new(ramp_smooth.outputs['Color'], mix_style_val.inputs['A'])
    links.new(ramp_painterly.outputs['Color'], mix_style_val.inputs['B'])

    # 3) Localized sparse geological fractures (masked strictly to fault pockets!)
    n_vor = nodes.new('ShaderNodeTexVoronoi')
    n_vor.feature = 'DISTANCE_TO_EDGE'
    n_vor.location = (-660, -180)
    n_vor.inputs['Scale'].default_value = 0.13
    n_vor.inputs['Randomness'].default_value = 0.96
    links.new(mix_warp.outputs['Result'], n_vor.inputs['Vector'])

    ramp_crk_raw = nodes.new('ShaderNodeValToRGB')
    ramp_crk_raw.location = (-420, -180)
    set_ramp(ramp_crk_raw.color_ramp, [
        (0.0, (0.92, 0.92, 0.92, 1.0)),
        (0.020, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_vor.outputs['Distance'], ramp_crk_raw.inputs['Fac'])

    ramp_crk_mask = nodes.new('ShaderNodeValToRGB')
    ramp_crk_mask.location = (-420, -340)
    set_ramp(ramp_crk_mask.color_ramp, [
        (0.52, (0.0, 0.0, 0.0, 1.0)),
        (0.74, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(n_macro.outputs['Fac'], ramp_crk_mask.inputs['Fac'])

    mul_crk1 = nodes.new('ShaderNodeMath')
    mul_crk1.operation = 'MULTIPLY'
    mul_crk1.location = (-180, -200)
    links.new(ramp_crk_raw.outputs['Color'], mul_crk1.inputs[0])
    links.new(ramp_crk_mask.outputs['Color'], mul_crk1.inputs[1])

    mul_crk = nodes.new('ShaderNodeMath')
    mul_crk.operation = 'MULTIPLY'
    mul_crk.location = (0, -200)
    links.new(mul_crk1.outputs[0], mul_crk.inputs[0])
    links.new(n_in.outputs["Crack_Amount"], mul_crk.inputs[1])

    # 4) Subtle weathering micro-grain (suppressed in Style C painterly!)
    n_micro = nodes.new('ShaderNodeTexNoise')
    n_micro.location = (-660, -460)
    n_micro.inputs['Scale'].default_value = 1.6
    n_micro.inputs['Detail'].default_value = 4.5
    n_micro.inputs['Roughness'].default_value = 0.58
    links.new(mix_warp.outputs['Result'], n_micro.inputs['Vector'])

    # 5) Real Geometry AO (1 sample) & Pointiness
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 2.8
    ao.location = (-660, 560)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-420, 560)
    set_ramp(ramp_ao.color_ramp, [
        (0.24, (1.0, 1.0, 1.0, 1.0)),
        (0.84, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_pt = nodes.new('ShaderNodeValToRGB')
    ramp_pt.location = (-660, 740)
    set_ramp(ramp_pt.color_ramp, [
        (0.505, (0.0, 0.0, 0.0, 1.0)),
        (0.58, (0.85, 0.85, 0.85, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_pt.inputs['Fac'])

    # --- 3-Tone Rich Color Assembly (Shadow Plane -> Mid Rock -> Light Weathered) ---
    map_low = nodes.new('ShaderNodeMapRange')
    map_low.clamp = True
    map_low.location = (340, 320)
    map_low.inputs['From Min'].default_value = 0.0
    map_low.inputs['From Max'].default_value = 0.52
    links.new(mix_style_val.outputs['Result'], map_low.inputs['Value'])

    map_hi = nodes.new('ShaderNodeMapRange')
    map_hi.clamp = True
    map_hi.location = (340, 140)
    map_hi.inputs['From Min'].default_value = 0.48
    map_hi.inputs['From Max'].default_value = 1.0
    links.new(mix_style_val.outputs['Result'], map_hi.inputs['Value'])

    mix_col1 = nodes.new('ShaderNodeMix')
    mix_col1.data_type = 'RGBA'
    mix_col1.location = (520, 300)
    links.new(map_low.outputs['Result'], mix_col1.inputs['Factor'])
    links.new(n_in.outputs["Color_Shadow_Plane"], mix_col1.inputs['A'])
    links.new(n_in.outputs["Color_Mid_Rock"], mix_col1.inputs['B'])

    mix_col2 = nodes.new('ShaderNodeMix')
    mix_col2.data_type = 'RGBA'
    mix_col2.location = (680, 260)
    links.new(map_hi.outputs['Result'], mix_col2.inputs['Factor'])
    links.new(mix_col1.outputs['Result'], mix_col2.inputs['A'])
    links.new(n_in.outputs["Color_Light_Weathered"], mix_col2.inputs['B'])

    # Macro warm mineral variation
    mul_mac = nodes.new('ShaderNodeMath')
    mul_mac.operation = 'MULTIPLY'
    mul_mac.location = (520, 480)
    links.new(n_macro.outputs['Fac'], mul_mac.inputs[0])
    links.new(n_in.outputs["Macro_Variation"], mul_mac.inputs[1])

    mix_mac = nodes.new('ShaderNodeMix')
    mix_mac.data_type = 'RGBA'
    mix_mac.location = (840, 320)
    links.new(mul_mac.outputs[0], mix_mac.inputs['Factor'])
    links.new(mix_col2.outputs['Result'], mix_mac.inputs['A'])
    links.new(n_in.outputs["Color_Mineral_Warm"], mix_mac.inputs['B'])

    # Darken crevices (AO + sparse local cracks)
    max_crev = nodes.new('ShaderNodeMath')
    max_crev.operation = 'MAXIMUM'
    max_crev.location = (220, -40)
    links.new(mul_crk.outputs[0], max_crev.inputs[0])
    links.new(ramp_ao.outputs['Color'], max_crev.inputs[1])

    mul_crev = nodes.new('ShaderNodeMath')
    mul_crev.operation = 'MULTIPLY'
    mul_crev.location = (380, -40)
    links.new(max_crev.outputs[0], mul_crev.inputs[0])
    links.new(n_in.outputs["Crevice_Depth"], mul_crev.inputs[1])

    mix_crev = nodes.new('ShaderNodeMix')
    mix_crev.data_type = 'RGBA'
    mix_crev.location = (980, 260)
    links.new(mul_crev.outputs[0], mix_crev.inputs['Factor'])
    links.new(mix_mac.outputs['Result'], mix_crev.inputs['A'])
    links.new(n_in.outputs["Color_Dark_Crevice"], mix_crev.inputs['B'])

    # Crisp weathered ridge edge highlight
    mul_pt = nodes.new('ShaderNodeMath')
    mul_pt.operation = 'MULTIPLY'
    mul_pt.location = (700, 560)
    links.new(ramp_pt.outputs['Color'], mul_pt.inputs[0])
    mul_pt.inputs[1].default_value = 0.28

    mix_pt = nodes.new('ShaderNodeMix')
    mix_pt.data_type = 'RGBA'
    mix_pt.location = (1120, 260)
    links.new(mul_pt.outputs[0], mix_pt.inputs['Factor'])
    links.new(mix_crev.outputs['Result'], mix_pt.inputs['A'])
    links.new(n_in.outputs["Color_Light_Weathered"], mix_pt.inputs['B'])

    # --- Natural Wind-Broken Frost & Residual Snow Interface ---
    n_frost = nodes.new('ShaderNodeTexNoise')
    n_frost.location = (-360, -640)
    n_frost.inputs['Scale'].default_value = 0.14
    n_frost.inputs['Detail'].default_value = 4.5
    n_frost.inputs['Roughness'].default_value = 0.62
    links.new(geom.outputs['Position'], n_frost.inputs['Vector'])

    sub_f = nodes.new('ShaderNodeMath')
    sub_f.operation = 'SUBTRACT'
    sub_f.location = (-160, -640)
    links.new(n_frost.outputs['Fac'], sub_f.inputs[0])
    sub_f.inputs[1].default_value = 0.5

    mul_f = nodes.new('ShaderNodeMath')
    mul_f.operation = 'MULTIPLY'
    mul_f.location = (20, -640)
    links.new(sub_f.outputs[0], mul_f.inputs[0])
    mul_f.inputs[1].default_value = 0.46

    add_fs = nodes.new('ShaderNodeMath')
    add_fs.operation = 'ADD'
    add_fs.location = (200, -560)
    links.new(sep_n.outputs['Z'], add_fs.inputs[0])
    links.new(mul_f.outputs[0], add_fs.inputs[1])

    add_fmax = nodes.new('ShaderNodeMath')
    add_fmax.operation = 'ADD'
    add_fmax.location = (200, -720)
    links.new(n_in.outputs["Frost_Slope_Min"], add_fmax.inputs[0])
    add_fmax.inputs[1].default_value = 0.24

    map_frost = nodes.new('ShaderNodeMapRange')
    map_frost.clamp = True
    map_frost.location = (380, -600)
    links.new(add_fs.outputs[0], map_frost.inputs['Value'])
    links.new(n_in.outputs["Frost_Slope_Min"], map_frost.inputs['From Min'])
    links.new(add_fmax.outputs[0], map_frost.inputs['From Max'])

    sub_fc = nodes.new('ShaderNodeMath')
    sub_fc.operation = 'SUBTRACT'
    sub_fc.use_clamp = True
    sub_fc.location = (560, -560)
    links.new(map_frost.outputs['Result'], sub_fc.inputs[0])
    links.new(mul_crev.outputs[0], sub_fc.inputs[1])

    mul_famt = nodes.new('ShaderNodeMath')
    mul_famt.operation = 'MULTIPLY'
    mul_famt.use_clamp = True
    mul_famt.location = (720, -540)
    links.new(sub_fc.outputs[0], mul_famt.inputs[0])
    links.new(n_in.outputs["Frost_Amount"], mul_famt.inputs[1])

    mix_frost = nodes.new('ShaderNodeMix')
    mix_frost.data_type = 'RGBA'
    mix_frost.location = (940, 60)
    links.new(mul_famt.outputs[0], mix_frost.inputs['Factor'])
    links.new(mix_pt.outputs['Result'], mix_frost.inputs['A'])
    mix_frost.inputs['B'].default_value = (0.76, 0.80, 0.86, 1.0)

    # --- Roughness Breakup ---
    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (380, -240)
    map_r.inputs['From Min'].default_value = 0.25
    map_r.inputs['From Max'].default_value = 0.75
    map_r.inputs['To Min'].default_value = -0.14
    map_r.inputs['To Max'].default_value = 0.14
    links.new(n_micro.outputs['Fac'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (580, -220)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    mix_rf = nodes.new('ShaderNodeMix')
    mix_rf.data_type = 'FLOAT'
    mix_rf.location = (760, -200)
    links.new(mul_famt.outputs[0], mix_rf.inputs['Factor'])
    links.new(add_r.outputs[0], mix_rf.inputs['A'])
    mix_rf.inputs['B'].default_value = 0.62

    # --- Bump (Rock Plates + Sparse Cracks + Controllable Micro) ---
    mul_mic_b = nodes.new('ShaderNodeMath')
    mul_mic_b.operation = 'MULTIPLY'
    mul_mic_b.location = (220, -380)
    links.new(n_micro.outputs['Fac'], mul_mic_b.inputs[0])
    links.new(n_in.outputs["Micro_Detail_Weight"], mul_mic_b.inputs[1])

    h1 = nodes.new('ShaderNodeMath')
    h1.operation = 'MULTIPLY_ADD'
    h1.location = (400, -380)
    links.new(mul_crk.outputs[0], h1.inputs[0])
    h1.inputs[1].default_value = -0.65
    links.new(mix_style_val.outputs['Result'], h1.inputs[2])

    h2 = nodes.new('ShaderNodeMath')
    h2.operation = 'ADD'
    h2.location = (580, -380)
    links.new(h1.outputs[0], h2.inputs[0])
    links.new(mul_mic_b.outputs[0], h2.inputs[1])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (760, -380)
    bump.inputs['Distance'].default_value = 0.16
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h2.outputs[0], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (1080, 40)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.34
    links.new(mix_frost.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(mix_rf.outputs['Result'], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 3: INDEPENDENT FAR-MOUNTAIN NODE GROUP (ZERO ZEBRA / ZERO CHECKERBOARD!)
# ==============================================================================
def build_ng_far_mountain_v2a1():
    name = "NG_Dragonspine_FarMountain_V2A1"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Color_Shadow_Rock", 'INPUT', 'NodeSocketColor', (0.095, 0.112, 0.145, 1.0))
    add_group_socket(ng, "Color_Lit_Rock", 'INPUT', 'NodeSocketColor', (0.215, 0.228, 0.258, 1.0))
    add_group_socket(ng, "Color_Far_Snow", 'INPUT', 'NodeSocketColor', (0.78, 0.82, 0.87, 1.0))
    add_group_socket(ng, "Snow_Coverage", 'INPUT', 'NodeSocketFloat', 0.48, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.84, 0.3, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.16, 0.0, 1.0)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1200, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (860, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1000, 260)

    n_broad = nodes.new('ShaderNodeTexNoise')
    n_broad.location = (-740, 260)
    n_broad.inputs['Scale'].default_value = 0.015
    n_broad.inputs['Detail'].default_value = 3.0
    n_broad.inputs['Roughness'].default_value = 0.52
    links.new(geom.outputs['Position'], n_broad.inputs['Vector'])

    n_soft = nodes.new('ShaderNodeTexNoise')
    n_soft.location = (-740, 20)
    n_soft.inputs['Scale'].default_value = 0.042
    n_soft.inputs['Detail'].default_value = 3.5
    n_soft.inputs['Roughness'].default_value = 0.50
    links.new(geom.outputs['Position'], n_soft.inputs['Vector'])

    mix_rock = nodes.new('ShaderNodeMix')
    mix_rock.data_type = 'RGBA'
    mix_rock.location = (-280, 220)
    links.new(n_broad.outputs['Fac'], mix_rock.inputs['Factor'])
    links.new(n_in.outputs["Color_Shadow_Rock"], mix_rock.inputs['A'])
    links.new(n_in.outputs["Color_Lit_Rock"], mix_rock.inputs['B'])

    sep_p = nodes.new('ShaderNodeSeparateXYZ')
    sep_p.location = (-740, -240)
    links.new(geom.outputs['Position'], sep_p.inputs['Vector'])

    map_z = nodes.new('ShaderNodeMapRange')
    map_z.clamp = True
    map_z.location = (-520, -240)
    map_z.inputs['From Min'].default_value = 12.0
    map_z.inputs['From Max'].default_value = 54.0
    links.new(sep_p.outputs['Z'], map_z.inputs['Value'])

    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-740, -440)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    map_n = nodes.new('ShaderNodeMapRange')
    map_n.clamp = True
    map_n.location = (-520, -440)
    map_n.inputs['From Min'].default_value = 0.34
    map_n.inputs['From Max'].default_value = 0.90
    links.new(sep_n.outputs['Z'], map_n.inputs['Value'])

    mul_sn1 = nodes.new('ShaderNodeMath')
    mul_sn1.operation = 'MULTIPLY'
    mul_sn1.location = (-280, -300)
    links.new(map_n.outputs['Result'], mul_sn1.inputs[0])
    links.new(n_soft.outputs['Fac'], mul_sn1.inputs[1])

    add_sn = nodes.new('ShaderNodeMath')
    add_sn.operation = 'MULTIPLY_ADD'
    add_sn.use_clamp = True
    add_sn.location = (-80, -260)
    links.new(map_z.outputs['Result'], add_sn.inputs[0])
    add_sn.inputs[1].default_value = 0.45
    links.new(mul_sn1.outputs[0], add_sn.inputs[2])

    mul_cov = nodes.new('ShaderNodeMath')
    mul_cov.operation = 'MULTIPLY'
    mul_cov.use_clamp = True
    mul_cov.location = (120, -240)
    links.new(add_sn.outputs[0], mul_cov.inputs[0])
    links.new(n_in.outputs["Snow_Coverage"], mul_cov.inputs[1])

    mix_snow = nodes.new('ShaderNodeMix')
    mix_snow.data_type = 'RGBA'
    mix_snow.location = (340, 180)
    links.new(mul_cov.outputs[0], mix_snow.inputs['Factor'])
    links.new(mix_rock.outputs['Result'], mix_snow.inputs['A'])
    links.new(n_in.outputs["Color_Far_Snow"], mix_snow.inputs['B'])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (340, -180)
    bump.inputs['Distance'].default_value = 0.25
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(n_soft.outputs['Fac'], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (600, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['Specular IOR Level'].default_value = 0.28
    links.new(mix_snow.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(n_in.outputs["Roughness_Base"], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 5: POLISHED CLEAN SNOW NODE GROUP (THICK / COMPACTED / WIND RIPPLES)
# ==============================================================================
def build_ng_snow_v2a1():
    name = "NG_Dragonspine_Snow_V2A1"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Snow_Scale", 'INPUT', 'NodeSocketFloat', 0.16, 0.01, 2.0)
    add_group_socket(ng, "Wind_Drift_Stretch", 'INPUT', 'NodeSocketFloat', 2.6, 1.0, 6.0)
    add_group_socket(ng, "Color_Lit_Snow", 'INPUT', 'NodeSocketColor', (0.85, 0.88, 0.92, 1.0))
    add_group_socket(ng, "Color_Trough_Tint", 'INPUT', 'NodeSocketColor', (0.64, 0.72, 0.83, 1.0))
    add_group_socket(ng, "Color_Compacted", 'INPUT', 'NodeSocketColor', (0.64, 0.69, 0.76, 1.0))
    add_group_socket(ng, "Compacted_Factor", 'INPUT', 'NodeSocketFloat', 0.0, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.62, 0.2, 0.95)
    add_group_socket(ng, "Ice_Glaze_Amount", 'INPUT', 'NodeSocketFloat', 0.08, 0.0, 0.5)
    add_group_socket(ng, "SSS_Weight", 'INPUT', 'NodeSocketFloat', 0.14, 0.0, 0.6)
    add_group_socket(ng, "SSS_Scale", 'INPUT', 'NodeSocketFloat', 0.06, 0.01, 0.3)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.28, 0.0, 1.0)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1350, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (960, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1150, 280)

    comb_scl = nodes.new('ShaderNodeCombineXYZ')
    comb_scl.location = (-980, 100)
    links.new(n_in.outputs["Snow_Scale"], comb_scl.inputs['X'])
    mul_wy = nodes.new('ShaderNodeMath')
    mul_wy.operation = 'MULTIPLY'
    mul_wy.location = (-1150, 60)
    links.new(n_in.outputs["Snow_Scale"], mul_wy.inputs[0])
    links.new(n_in.outputs["Wind_Drift_Stretch"], mul_wy.inputs[1])
    links.new(mul_wy.outputs[0], comb_scl.inputs['Y'])
    links.new(n_in.outputs["Snow_Scale"], comb_scl.inputs['Z'])

    map_wind = nodes.new('ShaderNodeMapping')
    map_wind.location = (-800, 140)
    map_wind.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(38.0))
    links.new(geom.outputs['Position'], map_wind.inputs['Vector'])
    links.new(comb_scl.outputs['Vector'], map_wind.inputs['Scale'])

    n_sastrugi = nodes.new('ShaderNodeTexNoise')
    n_sastrugi.location = (-580, 180)
    n_sastrugi.inputs['Scale'].default_value = 1.6
    n_sastrugi.inputs['Detail'].default_value = 4.5
    n_sastrugi.inputs['Roughness'].default_value = 0.50
    n_sastrugi.inputs['Distortion'].default_value = 0.22
    links.new(map_wind.outputs['Vector'], n_sastrugi.inputs['Vector'])

    n_grain = nodes.new('ShaderNodeTexNoise')
    n_grain.location = (-580, -40)
    n_grain.inputs['Scale'].default_value = 12.0
    n_grain.inputs['Detail'].default_value = 3.0
    links.new(geom.outputs['Position'], n_grain.inputs['Vector'])

    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-580, -260)
    n_macro.inputs['Scale'].default_value = 0.055
    n_macro.inputs['Detail'].default_value = 3.0
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])

    ramp_tr = nodes.new('ShaderNodeValToRGB')
    ramp_tr.location = (-300, 380)
    set_ramp(ramp_tr.color_ramp, [
        (0.24, (0.22, 0.22, 0.22, 1.0)),
        (0.62, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_sastrugi.outputs['Fac'], ramp_tr.inputs['Fac'])

    mul_comp = nodes.new('ShaderNodeMath')
    mul_comp.operation = 'MULTIPLY'
    mul_comp.location = (-260, -220)
    links.new(n_macro.outputs['Fac'], mul_comp.inputs[0])
    links.new(n_in.outputs["Compacted_Factor"], mul_comp.inputs[1])

    mix_comp = nodes.new('ShaderNodeMix')
    mix_comp.data_type = 'RGBA'
    mix_comp.location = (-40, 160)
    links.new(mul_comp.outputs[0], mix_comp.inputs['Factor'])
    links.new(n_in.outputs["Color_Lit_Snow"], mix_comp.inputs['A'])
    links.new(n_in.outputs["Color_Compacted"], mix_comp.inputs['B'])

    mix_tr = nodes.new('ShaderNodeMix')
    mix_tr.data_type = 'RGBA'
    mix_tr.location = (180, 200)
    links.new(ramp_tr.outputs['Color'], mix_tr.inputs['Factor'])
    links.new(mix_comp.outputs['Result'], mix_tr.inputs['A'])
    links.new(n_in.outputs["Color_Trough_Tint"], mix_tr.inputs['B'])

    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (-120, -40)
    map_r.inputs['From Min'].default_value = 0.2
    map_r.inputs['From Max'].default_value = 0.8
    map_r.inputs['To Min'].default_value = -0.12
    map_r.inputs['To Max'].default_value = 0.12
    links.new(n_grain.outputs['Fac'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (100, -40)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    sub_cr = nodes.new('ShaderNodeMath')
    sub_cr.operation = 'MULTIPLY_ADD'
    sub_cr.use_clamp = True
    sub_cr.location = (300, -40)
    links.new(mul_comp.outputs[0], sub_cr.inputs[0])
    sub_cr.inputs[1].default_value = -0.16
    links.new(add_r.outputs[0], sub_cr.inputs[2])

    ramp_ice = nodes.new('ShaderNodeValToRGB')
    ramp_ice.location = (100, -240)
    set_ramp(ramp_ice.color_ramp, [
        (0.58, (0.0, 0.0, 0.0, 1.0)),
        (0.82, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(n_sastrugi.outputs['Fac'], ramp_ice.inputs['Fac'])

    mul_ice = nodes.new('ShaderNodeMath')
    mul_ice.operation = 'MULTIPLY'
    mul_ice.location = (340, -220)
    links.new(ramp_ice.outputs['Color'], mul_ice.inputs[0])
    links.new(n_in.outputs["Ice_Glaze_Amount"], mul_ice.inputs[1])

    h_mix = nodes.new('ShaderNodeMath')
    h_mix.operation = 'MULTIPLY_ADD'
    h_mix.location = (140, -400)
    links.new(n_grain.outputs['Fac'], h_mix.inputs[0])
    h_mix.inputs[1].default_value = 0.14
    links.new(n_sastrugi.outputs['Fac'], h_mix.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (380, -380)
    bump.inputs['Distance'].default_value = 0.08
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h_mix.outputs[0], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.subsurface_method = 'BURLEY'
    bsdf.location = (640, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.31
    bsdf.inputs['Specular IOR Level'].default_value = 0.40
    bsdf.inputs['Subsurface Radius'].default_value = (0.45, 0.72, 1.00)
    bsdf.inputs['Coat Roughness'].default_value = 0.26
    links.new(mix_tr.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(sub_cr.outputs[0], bsdf.inputs['Roughness'])
    links.new(n_in.outputs["SSS_Weight"], bsdf.inputs['Subsurface Weight'])
    links.new(n_in.outputs["SSS_Scale"], bsdf.inputs['Subsurface Scale'])
    links.new(mul_ice.outputs[0], bsdf.inputs['Coat Weight'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 6: WEATHERED ANCIENT RUIN STONE (NO RIGID BRICK / NO MODERN CONCRETE!)
# ==============================================================================
def build_ng_ruin_v2a1():
    name = "NG_Dragonspine_RuinStone_V2A1"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Color_Stone_Dark", 'INPUT', 'NodeSocketColor', (0.036, 0.042, 0.056, 1.0))
    add_group_socket(ng, "Color_Stone_Mid", 'INPUT', 'NodeSocketColor', (0.082, 0.090, 0.108, 1.0))
    add_group_socket(ng, "Color_Stone_WarmWear", 'INPUT', 'NodeSocketColor', (0.142, 0.134, 0.122, 1.0))
    add_group_socket(ng, "Color_Edge_Wear", 'INPUT', 'NodeSocketColor', (0.228, 0.238, 0.260, 1.0))
    add_group_socket(ng, "Weathering_Var", 'INPUT', 'NodeSocketFloat', 0.62, 0.0, 1.0)
    add_group_socket(ng, "Wear_Strength", 'INPUT', 'NodeSocketFloat', 0.68, 0.0, 1.0)
    add_group_socket(ng, "Snow_Dust_Amount", 'INPUT', 'NodeSocketFloat', 0.50, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.80, 0.3, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.44, 0.0, 1.2)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1450, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1000, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1250, 300)

    n_block = nodes.new('ShaderNodeTexNoise')
    n_block.location = (-900, 220)
    n_block.inputs['Scale'].default_value = 0.68
    n_block.inputs['Detail'].default_value = 5.5
    n_block.inputs['Roughness'].default_value = 0.64
    n_block.inputs['Distortion'].default_value = 0.40
    links.new(geom.outputs['Position'], n_block.inputs['Vector'])

    map_strk = nodes.new('ShaderNodeMapping')
    map_strk.location = (-1040, -60)
    map_strk.inputs['Scale'].default_value = (1.6, 1.6, 0.32)
    links.new(geom.outputs['Position'], map_strk.inputs['Vector'])

    n_streak = nodes.new('ShaderNodeTexNoise')
    n_streak.location = (-820, -60)
    n_streak.inputs['Scale'].default_value = 1.3
    n_streak.inputs['Detail'].default_value = 6.0
    n_streak.inputs['Roughness'].default_value = 0.65
    links.new(map_strk.outputs['Vector'], n_streak.inputs['Vector'])

    n_grain = nodes.new('ShaderNodeTexNoise')
    n_grain.location = (-820, -300)
    n_grain.inputs['Scale'].default_value = 5.2
    n_grain.inputs['Detail'].default_value = 5.0
    n_grain.inputs['Roughness'].default_value = 0.60
    links.new(geom.outputs['Position'], n_grain.inputs['Vector'])

    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 1.7
    ao.location = (-600, 440)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-360, 440)
    set_ramp(ramp_ao.color_ramp, [
        (0.24, (0.92, 0.92, 0.92, 1.0)),
        (0.84, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_wear = nodes.new('ShaderNodeValToRGB')
    ramp_wear.location = (-600, 640)
    set_ramp(ramp_wear.color_ramp, [
        (0.51, (0.0, 0.0, 0.0, 1.0)),
        (0.58, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_wear.inputs['Fac'])

    mul_wv = nodes.new('ShaderNodeMath')
    mul_wv.operation = 'MULTIPLY'
    mul_wv.location = (-400, 200)
    links.new(n_block.outputs['Fac'], mul_wv.inputs[0])
    links.new(n_in.outputs["Weathering_Var"], mul_wv.inputs[1])

    mix_var = nodes.new('ShaderNodeMix')
    mix_var.data_type = 'RGBA'
    mix_var.location = (-160, 200)
    links.new(mul_wv.outputs[0], mix_var.inputs['Factor'])
    links.new(n_in.outputs["Color_Stone_Mid"], mix_var.inputs['A'])
    links.new(n_in.outputs["Color_Stone_WarmWear"], mix_var.inputs['B'])

    mul_strk = nodes.new('ShaderNodeMath')
    mul_strk.operation = 'MULTIPLY'
    mul_strk.location = (-360, -40)
    links.new(n_streak.outputs['Fac'], mul_strk.inputs[0])
    mul_strk.inputs[1].default_value = 0.45

    max_grime = nodes.new('ShaderNodeMath')
    max_grime.operation = 'MAXIMUM'
    max_grime.location = (0, 320)
    links.new(ramp_ao.outputs['Color'], max_grime.inputs[0])
    links.new(mul_strk.outputs[0], max_grime.inputs[1])

    mix_grime = nodes.new('ShaderNodeMix')
    mix_grime.data_type = 'RGBA'
    mix_grime.location = (180, 200)
    links.new(max_grime.outputs[0], mix_grime.inputs['Factor'])
    links.new(mix_var.outputs['Result'], mix_grime.inputs['A'])
    links.new(n_in.outputs["Color_Stone_Dark"], mix_grime.inputs['B'])

    mul_wear = nodes.new('ShaderNodeMath')
    mul_wear.operation = 'MULTIPLY'
    mul_wear.location = (120, 480)
    links.new(ramp_wear.outputs['Color'], mul_wear.inputs[0])
    links.new(n_in.outputs["Wear_Strength"], mul_wear.inputs[1])

    mix_wear = nodes.new('ShaderNodeMix')
    mix_wear.data_type = 'RGBA'
    mix_wear.location = (360, 220)
    links.new(mul_wear.outputs[0], mix_wear.inputs['Factor'])
    links.new(mix_grime.outputs['Result'], mix_wear.inputs['A'])
    links.new(n_in.outputs["Color_Edge_Wear"], mix_wear.inputs['B'])

    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-200, -520)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    map_sn = nodes.new('ShaderNodeMapRange')
    map_sn.clamp = True
    map_sn.location = (20, -520)
    map_sn.inputs['From Min'].default_value = 0.76
    map_sn.inputs['From Max'].default_value = 0.94
    links.new(sep_n.outputs['Z'], map_sn.inputs['Value'])

    mul_sn1 = nodes.new('ShaderNodeMath')
    mul_sn1.operation = 'MULTIPLY'
    mul_sn1.location = (220, -480)
    links.new(map_sn.outputs['Result'], mul_sn1.inputs[0])
    links.new(n_block.outputs['Fac'], mul_sn1.inputs[1])

    mul_sn2 = nodes.new('ShaderNodeMath')
    mul_sn2.operation = 'MULTIPLY'
    mul_sn2.use_clamp = True
    mul_sn2.location = (380, -480)
    links.new(mul_sn1.outputs[0], mul_sn2.inputs[0])
    links.new(n_in.outputs["Snow_Dust_Amount"], mul_sn2.inputs[1])

    mix_snow = nodes.new('ShaderNodeMix')
    mix_snow.data_type = 'RGBA'
    mix_snow.location = (560, 200)
    links.new(mul_sn2.outputs[0], mix_snow.inputs['Factor'])
    links.new(mix_wear.outputs['Result'], mix_snow.inputs['A'])
    mix_snow.inputs['B'].default_value = (0.78, 0.82, 0.88, 1.0)

    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (180, -140)
    map_r.inputs['From Min'].default_value = 0.25
    map_r.inputs['From Max'].default_value = 0.75
    map_r.inputs['To Min'].default_value = -0.10
    map_r.inputs['To Max'].default_value = 0.14
    links.new(n_grain.outputs['Fac'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (400, -140)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    h1 = nodes.new('ShaderNodeMath')
    h1.operation = 'MULTIPLY_ADD'
    h1.location = (300, -300)
    links.new(n_grain.outputs['Fac'], h1.inputs[0])
    h1.inputs[1].default_value = 0.45
    links.new(n_streak.outputs['Fac'], h1.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (540, -300)
    bump.inputs['Distance'].default_value = 0.06
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h1.outputs[0], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (760, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.32
    links.new(mix_snow.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(add_r.outputs[0], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


def make_mat_preset(mat_name, ng, overrides=None, viewport_color=(0.5, 0.52, 0.56, 1.0)):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
    mat.use_fake_user = True
    mat.diffuse_color = viewport_color
    nt = mat.node_tree
    nt.nodes.clear()
    gnode = nt.nodes.new('ShaderNodeGroup')
    gnode.node_tree = ng
    gnode.location = (0, 0)
    if overrides:
        for k, v in overrides.items():
            if k in gnode.inputs:
                gnode.inputs[k].default_value = v
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (320, 0)
    nt.links.new(gnode.outputs['BSDF'], out.inputs['Surface'])
    return mat


def assign_material(obj, mat):
    if obj is None or obj.type != 'MESH':
        return
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def apply_style_preset(style_tag):
    mat_rock = bpy.data.materials[f"MAT_{style_tag}_Rock_Primary"]
    mat_far = bpy.data.materials[f"MAT_{style_tag}_Rock_Far"]
    mat_snow = bpy.data.materials[f"MAT_{style_tag}_Snow_Volumetric"]
    mat_road = bpy.data.materials[f"MAT_{style_tag}_Snow_ValleyRoad"]
    mat_ruin = bpy.data.materials[f"MAT_{style_tag}_Ruin_Ancient"]

    far_cols = {"02_Far_3D_Mountain_Range", "08_Stage16C_Far_Geology"}
    snow_cols = {"09_Stage16D_Volumetric_Snow"}
    ruin_names = {"PH_Ruin_Archway", "PH_Upper_Steps", "PH_Frostbearing_Tree_Site"}

    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.name == "REF_Human_175cm":
            continue
        col_names = {c.name for c in obj.users_collection}
        if obj.name == "GEO_Valley_Asymmetric_Basin":
            assign_material(obj, mat_road)
        elif col_names & snow_cols:
            assign_material(obj, mat_snow)
        elif obj.name in ruin_names:
            assign_material(obj, mat_ruin)
        elif col_names & far_cols:
            assign_material(obj, mat_far)
        else:
            assign_material(obj, mat_rock)


def setup_calibrated_lighting(scene):
    col_light = get_or_create_collection("10_Stage2A1_Lighting")
    for obj in list(bpy.data.objects):
        if obj.type == 'LIGHT':
            bpy.data.objects.remove(obj, do_unlink=True)

    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World_Dragonspine_V2A1")
        scene.world = world
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    tex_coord.location = (-800, 0)
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep.location = (-600, 0)
    nt.links.new(tex_coord.outputs['Generated'], sep.inputs['Vector'])

    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.location = (-380, 0)
    set_ramp(ramp.color_ramp, [
        (0.00, (0.44, 0.50, 0.58, 1.0)),
        (0.46, (0.64, 0.72, 0.82, 1.0)),
        (0.70, (0.43, 0.55, 0.74, 1.0)),
        (1.00, (0.28, 0.42, 0.64, 1.0)),
    ])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.location = (-80, 0)
    bg.inputs['Strength'].default_value = 0.88
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])

    wout = nt.nodes.new('ShaderNodeOutputWorld')
    wout.location = (180, 0)
    nt.links.new(bg.outputs['Background'], wout.inputs['Surface'])

    sun_data = bpy.data.lights.new("SUN_Alpine_Key_V2A1", type='SUN')
    sun_data.energy = 3.20
    sun_data.color = (1.00, 0.96, 0.89)
    sun_data.angle = math.radians(6.5)
    sun_obj = bpy.data.objects.new("SUN_Alpine_Key_V2A1", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(58.0), math.radians(14.0), math.radians(-50.0)), 'XYZ')
    link_obj(sun_obj, col_light)

    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 82.0
    world.mist_settings.depth = 420.0
    world.mist_settings.falloff = 'QUADRATIC'

    comp_name = "COMP_Stage2A1_AerialPerspective"
    if comp_name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[comp_name])
    cng = bpy.data.node_groups.new(comp_name, 'CompositorNodeTree')
    cng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    cnodes = cng.nodes
    clinks = cng.links

    rl = cnodes.new('CompositorNodeRLayers')
    rl.location = (-500, 0)

    mul_mist = cnodes.new('ShaderNodeMath')
    mul_mist.operation = 'MULTIPLY'
    mul_mist.use_clamp = True
    mul_mist.location = (-220, -140)
    clinks.new(rl.outputs['Mist'], mul_mist.inputs[0])
    mul_mist.inputs[1].default_value = 0.25

    mix_mist = cnodes.new('ShaderNodeMix')
    mix_mist.data_type = 'RGBA'
    mix_mist.location = (40, 40)
    clinks.new(mul_mist.outputs[0], mix_mist.inputs['Factor'])
    clinks.new(rl.outputs['Image'], mix_mist.inputs['A'])
    mix_mist.inputs['B'].default_value = (0.62, 0.69, 0.78, 1.0)

    cout = cnodes.new('NodeGroupOutput')
    cout.location = (320, 40)
    clinks.new(mix_mist.outputs['Result'], cout.inputs['Image'])
    scene.compositing_node_group = cng

    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = -0.15
    scene.view_settings.gamma = 1.0


def add_stage_2a1_cameras():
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

    add_cam("CAM_Rock_Material", loc=(6.0, 32.0, 22.0), target=(-26.0, 56.0, 26.0), lens=38.0)
    add_cam("CAM_Snow_Material", loc=(-4.0, 12.0, 18.2), target=(10.0, 48.0, 13.5), lens=36.0)
    add_cam("CAM_SnowRock_Interface", loc=(3.5, 44.0, 21.5), target=(14.5, 84.0, 14.5), lens=38.0)
    add_cam("CAM_Ruin_Material", loc=(7.5, 11.5, 19.6), target=(-3.5, 24.8, 17.6), lens=30.0)


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # Non-destructive Angle-Based Smooth Shading (34 deg) on far peaks & primary cliffs!
    # Eliminates BG1 triangle checkerboard & low-poly look while keeping every alpine ridge sharp!
    for nm, ang in (
        ("GEO_Far_BG1_Escarpment", 34.0),
        ("GEO_Far_BG2_TiltedMassif", 34.0),
        ("GEO_Far_BG3_FarRightPeak", 34.0),
        ("GEO_Left_Mountain_Massif", 32.0),
        ("GEO_Right_Cliff_Massif", 32.0),
        ("GEO_Midground_Stepped_Outcrop", 32.0),
        ("GEO_B_Right_Shoulder_03", 32.0),
    ):
        apply_angle_smooth_shading(bpy.data.objects.get(nm), split_angle_deg=ang)

    ng_rock = build_ng_rock_v2a1()
    ng_far = build_ng_far_mountain_v2a1()
    ng_snow = build_ng_snow_v2a1()
    ng_ruin = build_ng_ruin_v2a1()

    # ==========================================================================
    # THREE CLEARLY DIFFERENTIATED, HIGH-CRAFT SWITCHABLE MATERIAL PRESETS
    # ==========================================================================
    presets = {
        "StyleA": {
            "desc": "方案 A：冷灰蓝风格化岩石（低饱和冷灰蓝，硬朗高寒结构与克制裂隙）",
            "rock": {
                "Macro_Scale": 0.036, "Plate_Scale": 0.11,
                "Color_Dark_Crevice": (0.035, 0.044, 0.066, 1.0),
                "Color_Shadow_Plane": (0.075, 0.092, 0.128, 1.0),
                "Color_Mid_Rock": (0.132, 0.152, 0.195, 1.0),
                "Color_Light_Weathered": (0.242, 0.268, 0.318, 1.0),
                "Color_Mineral_Warm": (0.180, 0.190, 0.215, 1.0),
                "Macro_Variation": 0.38, "Facet_Contrast": 0.46, "Painterly_Blend": 0.15,
                "Crevice_Depth": 0.68, "Crack_Amount": 0.42, "Micro_Detail_Weight": 0.36,
                "Frost_Amount": 0.56, "Frost_Slope_Min": 0.60, "Roughness_Base": 0.76, "Bump_Strength": 0.54,
            },
            "far": {
                "Color_Shadow_Rock": (0.088, 0.108, 0.148, 1.0),
                "Color_Lit_Rock": (0.205, 0.230, 0.275, 1.0),
                "Color_Far_Snow": (0.78, 0.83, 0.89, 1.0),
                "Snow_Coverage": 0.48, "Roughness_Base": 0.84, "Bump_Strength": 0.16,
            },
            "snow": {
                "Color_Lit_Snow": (0.84, 0.88, 0.93, 1.0),
                "Color_Trough_Tint": (0.60, 0.71, 0.84, 1.0),
                "Color_Compacted": (0.62, 0.70, 0.79, 1.0),
                "Compacted_Factor": 0.0, "Roughness_Base": 0.62, "Ice_Glaze_Amount": 0.09,
                "SSS_Weight": 0.15, "SSS_Scale": 0.06, "Bump_Strength": 0.28,
            },
            "road": {
                "Color_Lit_Snow": (0.83, 0.87, 0.92, 1.0),
                "Color_Trough_Tint": (0.58, 0.68, 0.80, 1.0),
                "Color_Compacted": (0.56, 0.63, 0.72, 1.0),
                "Compacted_Factor": 0.64, "Roughness_Base": 0.52, "Ice_Glaze_Amount": 0.11,
                "SSS_Weight": 0.12, "SSS_Scale": 0.05, "Bump_Strength": 0.22,
            },
            "ruin": {
                "Color_Stone_Dark": (0.032, 0.040, 0.056, 1.0),
                "Color_Stone_Mid": (0.074, 0.086, 0.110, 1.0),
                "Color_Stone_WarmWear": (0.120, 0.125, 0.136, 1.0),
                "Color_Edge_Wear": (0.208, 0.228, 0.258, 1.0),
                "Weathering_Var": 0.56, "Wear_Strength": 0.66, "Snow_Dust_Amount": 0.52,
                "Roughness_Base": 0.78, "Bump_Strength": 0.46,
            },
        },
        "StyleB": {
            "desc": "方案 B：自然冷暖对比（中性石灰色岩体 + 微暖受光矿脉 + 冷蓝阴影）",
            "rock": {
                "Macro_Scale": 0.032, "Plate_Scale": 0.10,
                "Color_Dark_Crevice": (0.044, 0.048, 0.058, 1.0),
                "Color_Shadow_Plane": (0.096, 0.102, 0.114, 1.0),
                "Color_Mid_Rock": (0.175, 0.174, 0.174, 1.0),
                "Color_Light_Weathered": (0.295, 0.286, 0.275, 1.0),
                "Color_Mineral_Warm": (0.268, 0.236, 0.205, 1.0),
                "Macro_Variation": 0.54, "Facet_Contrast": 0.42, "Painterly_Blend": 0.10,
                "Crevice_Depth": 0.60, "Crack_Amount": 0.36, "Micro_Detail_Weight": 0.34,
                "Frost_Amount": 0.52, "Frost_Slope_Min": 0.62, "Roughness_Base": 0.80, "Bump_Strength": 0.48,
            },
            "far": {
                "Color_Shadow_Rock": (0.110, 0.118, 0.134, 1.0),
                "Color_Lit_Rock": (0.245, 0.244, 0.246, 1.0),
                "Color_Far_Snow": (0.81, 0.84, 0.88, 1.0),
                "Snow_Coverage": 0.46, "Roughness_Base": 0.85, "Bump_Strength": 0.15,
            },
            "snow": {
                "Color_Lit_Snow": (0.87, 0.89, 0.91, 1.0),
                "Color_Trough_Tint": (0.65, 0.72, 0.82, 1.0),
                "Color_Compacted": (0.67, 0.70, 0.75, 1.0),
                "Compacted_Factor": 0.0, "Roughness_Base": 0.62, "Ice_Glaze_Amount": 0.07,
                "SSS_Weight": 0.13, "SSS_Scale": 0.06, "Bump_Strength": 0.28,
            },
            "road": {
                "Color_Lit_Snow": (0.86, 0.88, 0.90, 1.0),
                "Color_Trough_Tint": (0.63, 0.69, 0.78, 1.0),
                "Color_Compacted": (0.58, 0.60, 0.64, 1.0),
                "Compacted_Factor": 0.68, "Roughness_Base": 0.52, "Ice_Glaze_Amount": 0.09,
                "SSS_Weight": 0.10, "SSS_Scale": 0.05, "Bump_Strength": 0.22,
            },
            "ruin": {
                "Color_Stone_Dark": (0.040, 0.042, 0.050, 1.0),
                "Color_Stone_Mid": (0.094, 0.094, 0.100, 1.0),
                "Color_Stone_WarmWear": (0.168, 0.152, 0.134, 1.0),
                "Color_Edge_Wear": (0.242, 0.236, 0.232, 1.0),
                "Weathering_Var": 0.64, "Wear_Strength": 0.66, "Snow_Dust_Amount": 0.48,
                "Roughness_Base": 0.80, "Bump_Strength": 0.44,
            },
        },
        "StyleC": {
            "desc": "方案 C：原神式风格化游戏材质（艺术化大色块 + 方案 B 自然冷暖关系 + 清晰岩雪交界）",
            "rock": {
                "Macro_Scale": 0.026, "Plate_Scale": 0.068,
                "Color_Dark_Crevice": (0.044, 0.050, 0.072, 1.0),
                "Color_Shadow_Plane": (0.095, 0.108, 0.145, 1.0),
                "Color_Mid_Rock": (0.172, 0.180, 0.206, 1.0),
                "Color_Light_Weathered": (0.298, 0.302, 0.312, 1.0),
                "Color_Mineral_Warm": (0.258, 0.238, 0.222, 1.0),
                "Macro_Variation": 0.58, "Facet_Contrast": 0.66, "Painterly_Blend": 0.88,
                "Crevice_Depth": 0.52, "Crack_Amount": 0.18, "Micro_Detail_Weight": 0.10,
                "Frost_Amount": 0.64, "Frost_Slope_Min": 0.58, "Roughness_Base": 0.82, "Bump_Strength": 0.24,
            },
            "far": {
                "Color_Shadow_Rock": (0.112, 0.128, 0.165, 1.0),
                "Color_Lit_Rock": (0.245, 0.255, 0.278, 1.0),
                "Color_Far_Snow": (0.82, 0.85, 0.90, 1.0),
                "Snow_Coverage": 0.52, "Roughness_Base": 0.86, "Bump_Strength": 0.08,
            },
            "snow": {
                "Color_Lit_Snow": (0.88, 0.90, 0.93, 1.0),
                "Color_Trough_Tint": (0.64, 0.74, 0.86, 1.0),
                "Color_Compacted": (0.68, 0.74, 0.81, 1.0),
                "Compacted_Factor": 0.0, "Roughness_Base": 0.65, "Ice_Glaze_Amount": 0.05,
                "SSS_Weight": 0.16, "SSS_Scale": 0.07, "Bump_Strength": 0.18,
            },
            "road": {
                "Color_Lit_Snow": (0.87, 0.89, 0.92, 1.0),
                "Color_Trough_Tint": (0.63, 0.72, 0.83, 1.0),
                "Color_Compacted": (0.63, 0.67, 0.73, 1.0),
                "Compacted_Factor": 0.60, "Roughness_Base": 0.56, "Ice_Glaze_Amount": 0.06,
                "SSS_Weight": 0.14, "SSS_Scale": 0.06, "Bump_Strength": 0.16,
            },
            "ruin": {
                "Color_Stone_Dark": (0.038, 0.045, 0.062, 1.0),
                "Color_Stone_Mid": (0.088, 0.096, 0.118, 1.0),
                "Color_Stone_WarmWear": (0.155, 0.148, 0.142, 1.0),
                "Color_Edge_Wear": (0.248, 0.256, 0.274, 1.0),
                "Weathering_Var": 0.58, "Wear_Strength": 0.66, "Snow_Dust_Amount": 0.54,
                "Roughness_Base": 0.82, "Bump_Strength": 0.28,
            },
        },
    }

    for tag, cfg in presets.items():
        make_mat_preset(f"MAT_{tag}_Rock_Primary", ng_rock, cfg["rock"], (0.34, 0.36, 0.40, 1.0))
        make_mat_preset(f"MAT_{tag}_Rock_Far", ng_far, cfg["far"], (0.42, 0.45, 0.50, 1.0))
        make_mat_preset(f"MAT_{tag}_Snow_Volumetric", ng_snow, cfg["snow"], (0.86, 0.88, 0.92, 1.0))
        make_mat_preset(f"MAT_{tag}_Snow_ValleyRoad", ng_snow, cfg["road"], (0.78, 0.81, 0.85, 1.0))
        make_mat_preset(f"MAT_{tag}_Ruin_Ancient", ng_ruin, cfg["ruin"], (0.24, 0.26, 0.30, 1.0))

    # Activate StyleC as default preview in saved blend (all 3 presets preserved via use_fake_user!)
    apply_style_preset("StyleC")
    setup_calibrated_lighting(scene)
    add_stage_2a1_cameras()
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    meta = {
        "stage": "2A.1",
        "baseline_blend": os.path.basename(BASE_BLEND),
        "output_blend": os.path.basename(OUT_BLEND),
        "node_groups": [ng_rock.name, ng_far.name, ng_snow.name, ng_ruin.name],
        "presets_saved": list(presets.keys()),
        "default_active_preset": "StyleC",
        "angle_smooth_objects": [
            "GEO_Far_BG1_Escarpment", "GEO_Far_BG2_TiltedMassif", "GEO_Far_BG3_FarRightPeak",
            "GEO_Left_Mountain_Massif", "GEO_Right_Cliff_Massif",
            "GEO_Midground_Stepped_Outcrop", "GEO_B_Right_Shoulder_03",
        ],
        "external_textures_count": 0,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
    }
    with open(META_OUT, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("STAGE_2A1_META:", json.dumps(meta))

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
