"""
Stage 2B — Full-Scene Material Polish & Environmental Surface Detail
Baseline: dragonspine_terrain_material_v2a1.blend (Commit 20fde4d, 82/100 conditional pass)
Direction: Style C (Genshin stylized broad tonal structure) + Style B (natural warm/cool harmony)
Output:   dragonspine_terrain_material_v2b.blend

Strict Engineering Protection:
  - Opens dragonspine_terrain_material_v2a1.blend so Style A / B / C presets stay preserved (fake_user=True).
  - FREEZES all 1.6E terrain, rock, ruin & snow geometry (ZERO vertex/face edits; verify_snow_physics.py stays 19/19 PASS).
  - FREEZES Skyfrost Nail & preserves all historical .blend files.
  - Zero vegetation, dynamic weather, or particle VFX; zero unauthorized third-party assets.

New Reusable Node Groups (V2B):
  1. NG_Dragonspine_Rock_V2B        — Tactile non-periodic rock (two-stage Meso+Micro bump, fracture/erosion/normal face breakup, localized fault cracks, wind-broken frost)
     -> MAT_V2B_Rock_Near           (Foreground & hero ledges: high crack/weathering clarity)
     -> MAT_V2B_Rock_Mid_Left       (Left massif aligned to left-cliff tectonic dip)
     -> MAT_V2B_Rock_Mid_Right      (Right massif & mid outcrop aligned to right-cliff dip)
  2. NG_Dragonspine_FarMountain_V2B — Independent far-range alpine rock+snow (zero high-freq noise, zero checkerboard)
     -> MAT_V2B_Rock_Far
  3. NG_Dragonspine_Snow_V2B        — Rich sastrugi wind ripples, micro-sparkle roughness, grounded AO contact shadow, restrained SSS
     -> MAT_V2B_Snow_Thick          (19 volumetric snow meshes)
  4. NG_Dragonspine_ValleyRoad_V2B  — Winding Snow-Covered Path: irregular exposed frozen earth, cold scree/gravel, compacted trail snow -> thick roadside snowbanks
     -> MAT_V2B_ValleyRoad
  5. NG_Dragonspine_RuinStone_V2B   — Deep weathered ancient stone: lower damp stain, sheltered moss-frost lichen, irregular cracks, chipped edge wear, top ledge snow dust
     -> MAT_V2B_Ruin_Ancient
"""
import os
import math
import json
import bpy
from mathutils import Vector, Euler

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_material_v2a1.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_material_v2b.blend")
RENDER_DIR = os.path.join(ROOT, "renders", "stage_2b")
META_OUT = os.path.join(RENDER_DIR, "stage_2b_material_metadata.json")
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


# ==============================================================================
# TASK 1 & 2: TACTILE NON-PERIODIC ROCK NODE GROUP (STYLE C + B HARMONY)
# ==============================================================================
def build_ng_rock_v2b():
    name = "NG_Dragonspine_Rock_V2B"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Dip_Rot_Y_Deg", 'INPUT', 'NodeSocketFloat', 22.0, -90.0, 90.0)
    add_group_socket(ng, "Dip_Rot_Z_Deg", 'INPUT', 'NodeSocketFloat', 24.0, -180.0, 180.0)
    add_group_socket(ng, "Macro_Scale", 'INPUT', 'NodeSocketFloat', 0.030, 0.005, 0.5)
    add_group_socket(ng, "Plate_Scale", 'INPUT', 'NodeSocketFloat', 0.11, 0.01, 1.0)
    add_group_socket(ng, "Micro_Scale", 'INPUT', 'NodeSocketFloat', 2.4, 0.2, 20.0)
    add_group_socket(ng, "Color_Dark_Crevice", 'INPUT', 'NodeSocketColor', (0.036, 0.042, 0.058, 1.0))
    add_group_socket(ng, "Color_Fracture_Face", 'INPUT', 'NodeSocketColor', (0.088, 0.098, 0.124, 1.0))
    add_group_socket(ng, "Color_Mid_Rock", 'INPUT', 'NodeSocketColor', (0.165, 0.172, 0.192, 1.0))
    add_group_socket(ng, "Color_Eroded_Light", 'INPUT', 'NodeSocketColor', (0.285, 0.288, 0.296, 1.0))
    add_group_socket(ng, "Color_Warm_Mineral", 'INPUT', 'NodeSocketColor', (0.252, 0.228, 0.205, 1.0))
    add_group_socket(ng, "Macro_Variation", 'INPUT', 'NodeSocketFloat', 0.54, 0.0, 1.0)
    add_group_socket(ng, "Crevice_Depth", 'INPUT', 'NodeSocketFloat', 0.68, 0.0, 1.0)
    add_group_socket(ng, "Crack_Amount", 'INPUT', 'NodeSocketFloat', 0.48, 0.0, 1.0)
    add_group_socket(ng, "Frost_Amount", 'INPUT', 'NodeSocketFloat', 0.62, 0.0, 1.0)
    add_group_socket(ng, "Frost_Slope_Min", 'INPUT', 'NodeSocketFloat', 0.58, 0.2, 0.95)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.76, 0.2, 1.0)
    add_group_socket(ng, "Meso_Bump", 'INPUT', 'NodeSocketFloat', 0.62, 0.0, 1.5)
    add_group_socket(ng, "Micro_Bump", 'INPUT', 'NodeSocketFloat', 0.34, 0.0, 1.5)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1850, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1380, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1650, 340)

    # Local geological dip alignment (NO periodic wave compression — mild 1.25x dip anisotropy only!)
    rad_y = nodes.new('ShaderNodeMath')
    rad_y.operation = 'RADIANS'
    rad_y.location = (-1600, -100)
    links.new(n_in.outputs["Dip_Rot_Y_Deg"], rad_y.inputs[0])

    rad_z = nodes.new('ShaderNodeMath')
    rad_z.operation = 'RADIANS'
    rad_z.location = (-1600, -240)
    links.new(n_in.outputs["Dip_Rot_Z_Deg"], rad_z.inputs[0])

    comb_rot = nodes.new('ShaderNodeCombineXYZ')
    comb_rot.location = (-1420, -140)
    comb_rot.inputs['X'].default_value = math.radians(14.0)
    links.new(rad_y.outputs[0], comb_rot.inputs['Y'])
    links.new(rad_z.outputs[0], comb_rot.inputs['Z'])

    map_dip = nodes.new('ShaderNodeMapping')
    map_dip.location = (-1220, 120)
    map_dip.inputs['Scale'].default_value = (1.0, 1.15, 1.28)
    links.new(geom.outputs['Position'], map_dip.inputs['Vector'])
    links.new(comb_rot.outputs['Vector'], map_dip.inputs['Rotation'])

    # Domain warp so rock plates & fractures look sculpted and organic (ZERO regular grid!)
    n_warp = nodes.new('ShaderNodeTexNoise')
    n_warp.location = (-1000, -80)
    n_warp.inputs['Scale'].default_value = 0.085
    n_warp.inputs['Detail'].default_value = 4.0
    n_warp.inputs['Roughness'].default_value = 0.58
    links.new(map_dip.outputs['Vector'], n_warp.inputs['Vector'])

    mix_warp = nodes.new('ShaderNodeMix')
    mix_warp.data_type = 'VECTOR'
    mix_warp.location = (-800, 100)
    mix_warp.inputs['Factor'].default_value = 0.36
    links.new(map_dip.outputs['Vector'], mix_warp.inputs['A'])
    links.new(n_warp.outputs['Color'], mix_warp.inputs['B'])

    # 1) Macro irregular geological regions (broad tonal blocks)
    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-1000, 460)
    n_macro.inputs['Detail'].default_value = 4.0
    n_macro.inputs['Roughness'].default_value = 0.56
    n_macro.inputs['Distortion'].default_value = 0.38
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])
    links.new(n_in.outputs["Macro_Scale"], n_macro.inputs['Scale'])

    # 2) Meso angular rock-plate facets (Smooth F1 Voronoi) + weathered erosion breakup (Multifractal Noise)
    n_plates = nodes.new('ShaderNodeTexVoronoi')
    n_plates.feature = 'SMOOTH_F1'
    n_plates.location = (-580, 280)
    n_plates.inputs['Smoothness'].default_value = 0.16
    n_plates.inputs['Randomness'].default_value = 0.94
    links.new(mix_warp.outputs['Result'], n_plates.inputs['Vector'])
    links.new(n_in.outputs["Plate_Scale"], n_plates.inputs['Scale'])

    n_erode = nodes.new('ShaderNodeTexNoise')
    n_erode.noise_type = 'MULTIFRACTAL'
    n_erode.location = (-580, 20)
    n_erode.inputs['Scale'].default_value = 0.28
    n_erode.inputs['Detail'].default_value = 7.0
    n_erode.inputs['Roughness'].default_value = 0.62
    n_erode.inputs['Distortion'].default_value = 0.35
    links.new(mix_warp.outputs['Result'], n_erode.inputs['Vector'])

    # Differentiate fractured cleavage planes (crisp darker facets) vs eroded faces (lighter weathered)
    mix_pe = nodes.new('ShaderNodeMix')
    mix_pe.data_type = 'FLOAT'
    mix_pe.location = (-340, 180)
    mix_pe.inputs['Factor'].default_value = 0.46
    links.new(n_plates.outputs['Distance'], mix_pe.inputs['A'])
    links.new(n_erode.outputs['Fac'], mix_pe.inputs['B'])

    # Stylized-realistic facet plane grouping (Style C readability + tactile relief!)
    dot_aspect = nodes.new('ShaderNodeVectorMath')
    dot_aspect.operation = 'DOT_PRODUCT'
    dot_aspect.location = (-800, 340)
    links.new(geom.outputs['Normal'], dot_aspect.inputs[0])
    dot_aspect.inputs[1].default_value = (0.58, -0.42, 0.70)

    map_aspect = nodes.new('ShaderNodeMapRange')
    map_aspect.clamp = True
    map_aspect.location = (-580, 440)
    map_aspect.inputs['From Min'].default_value = -0.30
    map_aspect.inputs['From Max'].default_value = 0.85
    links.new(dot_aspect.outputs['Value'], map_aspect.inputs['Value'])

    mix_facet = nodes.new('ShaderNodeMix')
    mix_facet.data_type = 'FLOAT'
    mix_facet.location = (-140, 240)
    mix_facet.inputs['Factor'].default_value = 0.42
    links.new(mix_pe.outputs['Result'], mix_facet.inputs['A'])
    links.new(map_aspect.outputs['Result'], mix_facet.inputs['B'])

    ramp_val = nodes.new('ShaderNodeValToRGB')
    ramp_val.location = (60, 240)
    set_ramp(ramp_val.color_ramp, [
        (0.24, (0.0, 0.0, 0.0, 1.0)),
        (0.42, (0.45, 0.45, 0.45, 1.0)),
        (0.64, (0.58, 0.58, 0.58, 1.0)),
        (0.78, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(mix_facet.outputs['Result'], ramp_val.inputs['Fac'])

    # 3) Localized fault-pocket rock cracks (domain-warped Voronoi DISTANCE_TO_EDGE, sparse mask!)
    n_vor_crk = nodes.new('ShaderNodeTexVoronoi')
    n_vor_crk.feature = 'DISTANCE_TO_EDGE'
    n_vor_crk.location = (-580, -220)
    n_vor_crk.inputs['Scale'].default_value = 0.18
    n_vor_crk.inputs['Randomness'].default_value = 0.96
    links.new(mix_warp.outputs['Result'], n_vor_crk.inputs['Vector'])

    ramp_crk_raw = nodes.new('ShaderNodeValToRGB')
    ramp_crk_raw.location = (-360, -220)
    set_ramp(ramp_crk_raw.color_ramp, [
        (0.0, (1.0, 1.0, 1.0, 1.0)),
        (0.026, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_vor_crk.outputs['Distance'], ramp_crk_raw.inputs['Fac'])

    ramp_crk_mask = nodes.new('ShaderNodeValToRGB')
    ramp_crk_mask.location = (-360, -380)
    set_ramp(ramp_crk_mask.color_ramp, [
        (0.44, (0.0, 0.0, 0.0, 1.0)),
        (0.68, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(n_macro.outputs['Fac'], ramp_crk_mask.inputs['Fac'])

    mul_crk1 = nodes.new('ShaderNodeMath')
    mul_crk1.operation = 'MULTIPLY'
    mul_crk1.location = (-140, -240)
    links.new(ramp_crk_raw.outputs['Color'], mul_crk1.inputs[0])
    links.new(ramp_crk_mask.outputs['Color'], mul_crk1.inputs[1])

    mul_crk = nodes.new('ShaderNodeMath')
    mul_crk.operation = 'MULTIPLY'
    mul_crk.location = (40, -240)
    links.new(mul_crk1.outputs[0], mul_crk.inputs[0])
    links.new(n_in.outputs["Crack_Amount"], mul_crk.inputs[1])

    # 4) Tactile chipped-stone micro surface grain (eliminates smooth clay/plastic look!)
    n_micro = nodes.new('ShaderNodeTexNoise')
    n_micro.location = (-580, -520)
    n_micro.inputs['Detail'].default_value = 6.0
    n_micro.inputs['Roughness'].default_value = 0.62
    links.new(mix_warp.outputs['Result'], n_micro.inputs['Vector'])
    links.new(n_in.outputs["Micro_Scale"], n_micro.inputs['Scale'])

    # 5) Real Geometry AO (1 sample) & Pointiness
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 2.6
    ao.location = (-580, 620)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-360, 620)
    set_ramp(ramp_ao.color_ramp, [
        (0.24, (1.0, 1.0, 1.0, 1.0)),
        (0.84, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_pt = nodes.new('ShaderNodeValToRGB')
    ramp_pt.location = (-580, 800)
    set_ramp(ramp_pt.color_ramp, [
        (0.502, (0.0, 0.0, 0.0, 1.0)),
        (0.575, (0.90, 0.90, 0.90, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_pt.inputs['Fac'])

    # --- 3-Tone Rock Albedo Assembly (Fracture -> Mid -> Eroded Light + Warm Mineral) ---
    map_lo = nodes.new('ShaderNodeMapRange')
    map_lo.clamp = True
    map_lo.location = (280, 340)
    map_lo.inputs['From Min'].default_value = 0.0
    map_lo.inputs['From Max'].default_value = 0.50
    links.new(ramp_val.outputs['Color'], map_lo.inputs['Value'])

    map_hi = nodes.new('ShaderNodeMapRange')
    map_hi.clamp = True
    map_hi.location = (280, 140)
    map_hi.inputs['From Min'].default_value = 0.50
    map_hi.inputs['From Max'].default_value = 1.0
    links.new(ramp_val.outputs['Color'], map_hi.inputs['Value'])

    mix_c1 = nodes.new('ShaderNodeMix')
    mix_c1.data_type = 'RGBA'
    mix_c1.location = (480, 320)
    links.new(map_lo.outputs['Result'], mix_c1.inputs['Factor'])
    links.new(n_in.outputs["Color_Fracture_Face"], mix_c1.inputs['A'])
    links.new(n_in.outputs["Color_Mid_Rock"], mix_c1.inputs['B'])

    mix_c2 = nodes.new('ShaderNodeMix')
    mix_c2.data_type = 'RGBA'
    mix_c2.location = (660, 280)
    links.new(map_hi.outputs['Result'], mix_c2.inputs['Factor'])
    links.new(mix_c1.outputs['Result'], mix_c2.inputs['A'])
    links.new(n_in.outputs["Color_Eroded_Light"], mix_c2.inputs['B'])

    # Warm-mineral macro variation (Style B warm/cool harmony!)
    mul_mac = nodes.new('ShaderNodeMath')
    mul_mac.operation = 'MULTIPLY'
    mul_mac.location = (480, 500)
    links.new(n_macro.outputs['Fac'], mul_mac.inputs[0])
    links.new(n_in.outputs["Macro_Variation"], mul_mac.inputs[1])

    mix_mac = nodes.new('ShaderNodeMix')
    mix_mac.data_type = 'RGBA'
    mix_mac.location = (840, 320)
    links.new(mul_mac.outputs[0], mix_mac.inputs['Factor'])
    links.new(mix_c2.outputs['Result'], mix_mac.inputs['A'])
    links.new(n_in.outputs["Color_Warm_Mineral"], mix_mac.inputs['B'])

    # Darken crevices (AO + localized rock cracks)
    max_crev = nodes.new('ShaderNodeMath')
    max_crev.operation = 'MAXIMUM'
    max_crev.location = (260, -40)
    links.new(mul_crk.outputs[0], max_crev.inputs[0])
    links.new(ramp_ao.outputs['Color'], max_crev.inputs[1])

    mul_crev = nodes.new('ShaderNodeMath')
    mul_crev.operation = 'MULTIPLY'
    mul_crev.location = (440, -40)
    links.new(max_crev.outputs[0], mul_crev.inputs[0])
    links.new(n_in.outputs["Crevice_Depth"], mul_crev.inputs[1])

    mix_crev = nodes.new('ShaderNodeMix')
    mix_crev.data_type = 'RGBA'
    mix_crev.location = (1000, 280)
    links.new(mul_crev.outputs[0], mix_crev.inputs['Factor'])
    links.new(mix_mac.outputs['Result'], mix_crev.inputs['A'])
    links.new(n_in.outputs["Color_Dark_Crevice"], mix_crev.inputs['B'])

    # Chiseled edge wear lift
    mul_pt = nodes.new('ShaderNodeMath')
    mul_pt.operation = 'MULTIPLY'
    mul_pt.location = (740, 560)
    links.new(ramp_pt.outputs['Color'], mul_pt.inputs[0])
    mul_pt.inputs[1].default_value = 0.30

    mix_pt = nodes.new('ShaderNodeMix')
    mix_pt.data_type = 'RGBA'
    mix_pt.location = (1160, 280)
    links.new(mul_pt.outputs[0], mix_pt.inputs['Factor'])
    links.new(mix_crev.outputs['Result'], mix_pt.inputs['A'])
    links.new(n_in.outputs["Color_Eroded_Light"], mix_pt.inputs['B'])

    # --- Snow-Rock Interface: Wind-Broken Hoarfrost & Residual Snow ---
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-360, -700)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    n_frost = nodes.new('ShaderNodeTexNoise')
    n_frost.location = (-360, -860)
    n_frost.inputs['Scale'].default_value = 0.16
    n_frost.inputs['Detail'].default_value = 5.0
    n_frost.inputs['Roughness'].default_value = 0.64
    links.new(geom.outputs['Position'], n_frost.inputs['Vector'])

    sub_f = nodes.new('ShaderNodeMath')
    sub_f.operation = 'SUBTRACT'
    sub_f.location = (-160, -860)
    links.new(n_frost.outputs['Fac'], sub_f.inputs[0])
    sub_f.inputs[1].default_value = 0.5

    mul_f = nodes.new('ShaderNodeMath')
    mul_f.operation = 'MULTIPLY'
    mul_f.location = (20, -860)
    links.new(sub_f.outputs[0], mul_f.inputs[0])
    mul_f.inputs[1].default_value = 0.48

    add_fs = nodes.new('ShaderNodeMath')
    add_fs.operation = 'ADD'
    add_fs.location = (200, -760)
    links.new(sep_n.outputs['Z'], add_fs.inputs[0])
    links.new(mul_f.outputs[0], add_fs.inputs[1])

    add_fmax = nodes.new('ShaderNodeMath')
    add_fmax.operation = 'ADD'
    add_fmax.location = (200, -920)
    links.new(n_in.outputs["Frost_Slope_Min"], add_fmax.inputs[0])
    add_fmax.inputs[1].default_value = 0.24

    map_frost = nodes.new('ShaderNodeMapRange')
    map_frost.clamp = True
    map_frost.location = (380, -800)
    links.new(add_fs.outputs[0], map_frost.inputs['Value'])
    links.new(n_in.outputs["Frost_Slope_Min"], map_frost.inputs['From Min'])
    links.new(add_fmax.outputs[0], map_frost.inputs['From Max'])

    sub_fc = nodes.new('ShaderNodeMath')
    sub_fc.operation = 'SUBTRACT'
    sub_fc.use_clamp = True
    sub_fc.location = (560, -760)
    links.new(map_frost.outputs['Result'], sub_fc.inputs[0])
    links.new(mul_crev.outputs[0], sub_fc.inputs[1])

    mul_famt = nodes.new('ShaderNodeMath')
    mul_famt.operation = 'MULTIPLY'
    mul_famt.use_clamp = True
    mul_famt.location = (740, -740)
    links.new(sub_fc.outputs[0], mul_famt.inputs[0])
    links.new(n_in.outputs["Frost_Amount"], mul_famt.inputs[1])

    mix_frost = nodes.new('ShaderNodeMix')
    mix_frost.data_type = 'RGBA'
    mix_frost.location = (1020, 60)
    links.new(mul_famt.outputs[0], mix_frost.inputs['Factor'])
    links.new(mix_pt.outputs['Result'], mix_frost.inputs['A'])
    mix_frost.inputs['B'].default_value = (0.78, 0.82, 0.88, 1.0)

    # --- Roughness Breakup (crisp fracture planes 0.56 <-> weathered eroded stone 0.88) ---
    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (440, -240)
    map_r.inputs['From Min'].default_value = 0.22
    map_r.inputs['From Max'].default_value = 0.78
    map_r.inputs['To Min'].default_value = -0.18
    map_r.inputs['To Max'].default_value = 0.14
    links.new(n_erode.outputs['Fac'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (640, -220)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    mix_rf = nodes.new('ShaderNodeMix')
    mix_rf.data_type = 'FLOAT'
    mix_rf.location = (840, -200)
    links.new(mul_famt.outputs[0], mix_rf.inputs['Factor'])
    links.new(add_r.outputs[0], mix_rf.inputs['A'])
    mix_rf.inputs['B'].default_value = 0.62

    # --- TWO-STAGE CHAINED BUMP (Meso Fractured Plates+Cracks -> Micro Chipped Stone!) ---
    h_meso = nodes.new('ShaderNodeMath')
    h_meso.operation = 'MULTIPLY_ADD'
    h_meso.location = (440, -440)
    links.new(mul_crk.outputs[0], h_meso.inputs[0])
    h_meso.inputs[1].default_value = -0.85
    links.new(mix_pe.outputs['Result'], h_meso.inputs[2])

    bump_meso = nodes.new('ShaderNodeBump')
    bump_meso.location = (680, -440)
    bump_meso.inputs['Distance'].default_value = 0.22
    links.new(n_in.outputs["Meso_Bump"], bump_meso.inputs['Strength'])
    links.new(h_meso.outputs[0], bump_meso.inputs['Height'])

    bump_micro = nodes.new('ShaderNodeBump')
    bump_micro.location = (900, -440)
    bump_micro.inputs['Distance'].default_value = 0.05
    links.new(n_in.outputs["Micro_Bump"], bump_micro.inputs['Strength'])
    links.new(n_micro.outputs['Fac'], bump_micro.inputs['Height'])
    links.new(bump_meso.outputs['Normal'], bump_micro.inputs['Normal'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (1160, 20)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.36
    links.new(mix_frost.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(mix_rf.outputs['Result'], bsdf.inputs['Roughness'])
    links.new(bump_micro.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 2: INDEPENDENT FAR-RANGE ALPINE MOUNTAIN NODE GROUP (ZERO HIGH-FREQ NOISE!)
# ==============================================================================
def build_ng_far_v2b():
    name = "NG_Dragonspine_FarMountain_V2B"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Color_Shadow_Rock", 'INPUT', 'NodeSocketColor', (0.105, 0.120, 0.155, 1.0))
    add_group_socket(ng, "Color_Lit_Rock", 'INPUT', 'NodeSocketColor', (0.242, 0.250, 0.270, 1.0))
    add_group_socket(ng, "Color_Far_Snow", 'INPUT', 'NodeSocketColor', (0.82, 0.85, 0.90, 1.0))
    add_group_socket(ng, "Snow_Coverage", 'INPUT', 'NodeSocketFloat', 0.50, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.86, 0.3, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.14, 0.0, 0.5)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1200, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (860, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1000, 260)

    n_broad = nodes.new('ShaderNodeTexNoise')
    n_broad.location = (-740, 260)
    n_broad.inputs['Scale'].default_value = 0.014
    n_broad.inputs['Detail'].default_value = 3.0
    n_broad.inputs['Roughness'].default_value = 0.52
    links.new(geom.outputs['Position'], n_broad.inputs['Vector'])

    n_soft = nodes.new('ShaderNodeTexNoise')
    n_soft.location = (-740, 20)
    n_soft.inputs['Scale'].default_value = 0.038
    n_soft.inputs['Detail'].default_value = 3.0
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
    map_z.inputs['From Max'].default_value = 56.0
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
    bump.inputs['Distance'].default_value = 0.24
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
# TASK 3: POLISHED VOLUMETRIC SNOW NODE GROUP (SASTRUGI + CONTACT AO + CRYSTAL)
# ==============================================================================
def build_ng_snow_v2b():
    name = "NG_Dragonspine_Snow_V2B"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Snow_Scale", 'INPUT', 'NodeSocketFloat', 0.17, 0.01, 2.0)
    add_group_socket(ng, "Wind_Stretch", 'INPUT', 'NodeSocketFloat', 2.8, 1.0, 6.0)
    add_group_socket(ng, "Color_Lit_Snow", 'INPUT', 'NodeSocketColor', (0.88, 0.90, 0.93, 1.0))
    add_group_socket(ng, "Color_Contact_Blue", 'INPUT', 'NodeSocketColor', (0.56, 0.67, 0.80, 1.0))
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.62, 0.2, 0.95)
    add_group_socket(ng, "Ice_Glaze_Amount", 'INPUT', 'NodeSocketFloat', 0.08, 0.0, 0.4)
    add_group_socket(ng, "SSS_Weight", 'INPUT', 'NodeSocketFloat', 0.14, 0.0, 0.5)
    add_group_socket(ng, "SSS_Scale", 'INPUT', 'NodeSocketFloat', 0.06, 0.01, 0.25)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.36, 0.0, 1.0)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1350, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (980, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1150, 280)

    comb_scl = nodes.new('ShaderNodeCombineXYZ')
    comb_scl.location = (-980, 100)
    links.new(n_in.outputs["Snow_Scale"], comb_scl.inputs['X'])
    mul_wy = nodes.new('ShaderNodeMath')
    mul_wy.operation = 'MULTIPLY'
    mul_wy.location = (-1150, 60)
    links.new(n_in.outputs["Snow_Scale"], mul_wy.inputs[0])
    links.new(n_in.outputs["Wind_Stretch"], mul_wy.inputs[1])
    links.new(mul_wy.outputs[0], comb_scl.inputs['Y'])
    links.new(n_in.outputs["Snow_Scale"], comb_scl.inputs['Z'])

    map_wind = nodes.new('ShaderNodeMapping')
    map_wind.location = (-800, 140)
    map_wind.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(38.0))
    links.new(geom.outputs['Position'], map_wind.inputs['Vector'])
    links.new(comb_scl.outputs['Vector'], map_wind.inputs['Scale'])

    # Wind-sculpted sastrugi ripples (breaks up flat white planes!)
    n_sastrugi = nodes.new('ShaderNodeTexNoise')
    n_sastrugi.location = (-560, 180)
    n_sastrugi.inputs['Scale'].default_value = 1.65
    n_sastrugi.inputs['Detail'].default_value = 5.0
    n_sastrugi.inputs['Roughness'].default_value = 0.52
    n_sastrugi.inputs['Distortion'].default_value = 0.28
    links.new(map_wind.outputs['Vector'], n_sastrugi.inputs['Vector'])

    # Fine crystalline snow grain (subtle sparkle & roughness variation, never sandy!)
    n_crystal = nodes.new('ShaderNodeTexNoise')
    n_crystal.location = (-560, -60)
    n_crystal.inputs['Scale'].default_value = 14.0
    n_crystal.inputs['Detail'].default_value = 3.5
    links.new(geom.outputs['Position'], n_crystal.inputs['Vector'])

    # Grounded contact shadow AO (1 sample, 1.4m -> crisp snowbank thickness at rock border!)
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 1.4
    ao.location = (-560, 420)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-320, 420)
    set_ramp(ramp_ao.color_ramp, [
        (0.32, (0.34, 0.34, 0.34, 1.0)),
        (0.86, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_tr = nodes.new('ShaderNodeValToRGB')
    ramp_tr.location = (-320, 200)
    set_ramp(ramp_tr.color_ramp, [
        (0.24, (0.18, 0.18, 0.18, 1.0)),
        (0.62, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_sastrugi.outputs['Fac'], ramp_tr.inputs['Fac'])

    max_shd = nodes.new('ShaderNodeMath')
    max_shd.operation = 'MAXIMUM'
    max_shd.location = (-80, 320)
    links.new(ramp_ao.outputs['Color'], max_shd.inputs[0])
    links.new(ramp_tr.outputs['Color'], max_shd.inputs[1])

    mix_col = nodes.new('ShaderNodeMix')
    mix_col.data_type = 'RGBA'
    mix_col.location = (180, 220)
    links.new(max_shd.outputs[0], mix_col.inputs['Factor'])
    links.new(n_in.outputs["Color_Lit_Snow"], mix_col.inputs['A'])
    links.new(n_in.outputs["Color_Contact_Blue"], mix_col.inputs['B'])

    # Roughness variation (0.48 - 0.74)
    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (-100, -40)
    map_r.inputs['From Min'].default_value = 0.22
    map_r.inputs['From Max'].default_value = 0.78
    map_r.inputs['To Min'].default_value = -0.14
    map_r.inputs['To Max'].default_value = 0.12
    links.new(n_crystal.outputs['Fac'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (160, -40)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    # Restrained wind-crest ice glaze
    ramp_ice = nodes.new('ShaderNodeValToRGB')
    ramp_ice.location = (80, -240)
    set_ramp(ramp_ice.color_ramp, [
        (0.58, (0.0, 0.0, 0.0, 1.0)),
        (0.84, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(n_sastrugi.outputs['Fac'], ramp_ice.inputs['Fac'])

    mul_ice = nodes.new('ShaderNodeMath')
    mul_ice.operation = 'MULTIPLY'
    mul_ice.location = (320, -220)
    links.new(ramp_ice.outputs['Color'], mul_ice.inputs[0])
    links.new(n_in.outputs["Ice_Glaze_Amount"], mul_ice.inputs[1])

    # Two-scale bump: sastrugi ripples + subtle crystal micro-relief
    h_mix = nodes.new('ShaderNodeMath')
    h_mix.operation = 'MULTIPLY_ADD'
    h_mix.location = (140, -400)
    links.new(n_crystal.outputs['Fac'], h_mix.inputs[0])
    h_mix.inputs[1].default_value = 0.16
    links.new(n_sastrugi.outputs['Fac'], h_mix.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (380, -380)
    bump.inputs['Distance'].default_value = 0.09
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h_mix.outputs[0], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.subsurface_method = 'BURLEY'
    bsdf.location = (660, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.31
    bsdf.inputs['Specular IOR Level'].default_value = 0.40
    bsdf.inputs['Subsurface Radius'].default_value = (0.45, 0.72, 1.00)
    bsdf.inputs['Coat Roughness'].default_value = 0.25
    links.new(mix_col.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(add_r.outputs[0], bsdf.inputs['Roughness'])
    links.new(n_in.outputs["SSS_Weight"], bsdf.inputs['Subsurface Weight'])
    links.new(n_in.outputs["SSS_Scale"], bsdf.inputs['Subsurface Scale'])
    links.new(mul_ice.outputs[0], bsdf.inputs['Coat Weight'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 4: SNOW-COVERED PATH VALLEY ROAD NODE GROUP (EXPOSED SOIL + GRAVEL + COMPACTED SNOW)
# ==============================================================================
def build_ng_valley_road_v2b():
    name = "NG_Dragonspine_ValleyRoad_V2B"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Road_Width", 'INPUT', 'NodeSocketFloat', 7.2, 2.0, 20.0)
    add_group_socket(ng, "Exposed_Earth_Amt", 'INPUT', 'NodeSocketFloat', 0.62, 0.0, 1.0)
    add_group_socket(ng, "Color_Thick_Snow", 'INPUT', 'NodeSocketColor', (0.87, 0.89, 0.92, 1.0))
    add_group_socket(ng, "Color_Compacted_Snow", 'INPUT', 'NodeSocketColor', (0.66, 0.70, 0.76, 1.0))
    add_group_socket(ng, "Color_Frozen_Soil", 'INPUT', 'NodeSocketColor', (0.145, 0.140, 0.118, 1.0))
    add_group_socket(ng, "Color_Cold_Gravel", 'INPUT', 'NodeSocketColor', (0.105, 0.112, 0.128, 1.0))
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1800, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1280, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1600, 260)

    sep_p = nodes.new('ShaderNodeSeparateXYZ')
    sep_p.location = (-1400, 320)
    links.new(geom.outputs['Position'], sep_p.inputs['Vector'])

    # Winding natural trail centerline: X_center(Y) = 3.8 + 4.2 * sin(Y * 0.048)
    mul_y = nodes.new('ShaderNodeMath')
    mul_y.operation = 'MULTIPLY'
    mul_y.location = (-1200, 440)
    links.new(sep_p.outputs['Y'], mul_y.inputs[0])
    mul_y.inputs[1].default_value = 0.048

    sin_y = nodes.new('ShaderNodeMath')
    sin_y.operation = 'SINE'
    sin_y.location = (-1020, 440)
    links.new(mul_y.outputs[0], sin_y.inputs[0])

    x_center = nodes.new('ShaderNodeMath')
    x_center.operation = 'MULTIPLY_ADD'
    x_center.location = (-840, 440)
    links.new(sin_y.outputs[0], x_center.inputs[0])
    x_center.inputs[1].default_value = 4.2
    x_center.inputs[2].default_value = 3.8

    # Organic distortion so path edges are NEVER straight or modern-road-like!
    n_path_warp = nodes.new('ShaderNodeTexNoise')
    n_path_warp.location = (-1020, 180)
    n_path_warp.inputs['Scale'].default_value = 0.065
    n_path_warp.inputs['Detail'].default_value = 4.0
    n_path_warp.inputs['Roughness'].default_value = 0.58
    links.new(geom.outputs['Position'], n_path_warp.inputs['Vector'])

    warp_x = nodes.new('ShaderNodeMath')
    warp_x.operation = 'MULTIPLY_ADD'
    warp_x.location = (-820, 200)
    links.new(n_path_warp.outputs['Fac'], warp_x.inputs[0])
    warp_x.inputs[1].default_value = 6.5
    warp_x.inputs[2].default_value = -3.25

    dx = nodes.new('ShaderNodeMath')
    dx.operation = 'SUBTRACT'
    dx.location = (-620, 360)
    links.new(sep_p.outputs['X'], dx.inputs[0])
    links.new(x_center.outputs[0], dx.inputs[1])

    dx_warped = nodes.new('ShaderNodeMath')
    dx_warped.operation = 'ADD'
    dx_warped.location = (-440, 320)
    links.new(dx.outputs[0], dx_warped.inputs[0])
    links.new(warp_x.outputs[0], dx_warped.inputs[1])

    abs_dx = nodes.new('ShaderNodeMath')
    abs_dx.operation = 'ABSOLUTE'
    abs_dx.location = (-260, 320)
    links.new(dx_warped.outputs[0], abs_dx.inputs[0])

    # Compacted trail mask: 1.0 along path center -> 0.0 into roadside thick snowbanks
    map_trail = nodes.new('ShaderNodeMapRange')
    map_trail.clamp = True
    map_trail.location = (-60, 320)
    map_trail.inputs['From Min'].default_value = 1.2
    links.new(n_in.outputs["Road_Width"], map_trail.inputs['From Max'])
    map_trail.inputs['To Min'].default_value = 1.0
    map_trail.inputs['To Max'].default_value = 0.0
    links.new(abs_dx.outputs[0], map_trail.inputs['Value'])

    # Irregular exposed frozen earth + scree patches ONLY inside the trail corridor (like Snow-Covered_Path.png!)
    n_patch = nodes.new('ShaderNodeTexNoise')
    n_patch.location = (-620, -40)
    n_patch.inputs['Scale'].default_value = 0.22
    n_patch.inputs['Detail'].default_value = 6.0
    n_patch.inputs['Roughness'].default_value = 0.65
    links.new(geom.outputs['Position'], n_patch.inputs['Vector'])

    mul_earth_raw = nodes.new('ShaderNodeMath')
    mul_earth_raw.operation = 'MULTIPLY'
    mul_earth_raw.location = (160, 120)
    links.new(map_trail.outputs['Result'], mul_earth_raw.inputs[0])
    links.new(n_patch.outputs['Fac'], mul_earth_raw.inputs[1])

    ramp_earth = nodes.new('ShaderNodeValToRGB')
    ramp_earth.location = (340, 120)
    set_ramp(ramp_earth.color_ramp, [
        (0.36, (0.0, 0.0, 0.0, 1.0)),
        (0.56, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(mul_earth_raw.outputs[0], ramp_earth.inputs['Fac'])

    mul_earth = nodes.new('ShaderNodeMath')
    mul_earth.operation = 'MULTIPLY'
    mul_earth.use_clamp = True
    mul_earth.location = (560, 120)
    links.new(ramp_earth.outputs['Color'], mul_earth.inputs[0])
    links.new(n_in.outputs["Exposed_Earth_Amt"], mul_earth.inputs[1])

    # Fine gravel/pebble texture inside exposed earth patches
    n_gravel = nodes.new('ShaderNodeTexVoronoi')
    n_gravel.location = (-260, -280)
    n_gravel.inputs['Scale'].default_value = 5.5
    links.new(geom.outputs['Position'], n_gravel.inputs['Vector'])

    n_snow_rip = nodes.new('ShaderNodeTexNoise')
    n_snow_rip.location = (-260, -480)
    n_snow_rip.inputs['Scale'].default_value = 0.45
    n_snow_rip.inputs['Detail'].default_value = 4.5
    links.new(geom.outputs['Position'], n_snow_rip.inputs['Vector'])

    # Soil + cold slate gravel color
    mix_soil_grav = nodes.new('ShaderNodeMix')
    mix_soil_grav.data_type = 'RGBA'
    mix_soil_grav.location = (340, -180)
    links.new(n_gravel.outputs['Distance'], mix_soil_grav.inputs['Factor'])
    links.new(n_in.outputs["Color_Cold_Gravel"], mix_soil_grav.inputs['A'])
    links.new(n_in.outputs["Color_Frozen_Soil"], mix_soil_grav.inputs['B'])

    # Thick roadside snow -> compacted trail snow -> exposed frozen earth/gravel
    mix_snow_comp = nodes.new('ShaderNodeMix')
    mix_snow_comp.data_type = 'RGBA'
    mix_snow_comp.location = (560, 320)
    links.new(map_trail.outputs['Result'], mix_snow_comp.inputs['Factor'])
    links.new(n_in.outputs["Color_Thick_Snow"], mix_snow_comp.inputs['A'])
    links.new(n_in.outputs["Color_Compacted_Snow"], mix_snow_comp.inputs['B'])

    mix_final_col = nodes.new('ShaderNodeMix')
    mix_final_col.data_type = 'RGBA'
    mix_final_col.location = (800, 240)
    links.new(mul_earth.outputs[0], mix_final_col.inputs['Factor'])
    links.new(mix_snow_comp.outputs['Result'], mix_final_col.inputs['A'])
    links.new(mix_soil_grav.outputs['Result'], mix_final_col.inputs['B'])

    # Roughness: thick snow 0.64 -> compacted snow 0.48 -> frozen soil/gravel 0.88
    mix_r1 = nodes.new('ShaderNodeMix')
    mix_r1.data_type = 'FLOAT'
    mix_r1.location = (560, -60)
    links.new(map_trail.outputs['Result'], mix_r1.inputs['Factor'])
    mix_r1.inputs['A'].default_value = 0.64
    mix_r1.inputs['B'].default_value = 0.48

    mix_r2 = nodes.new('ShaderNodeMix')
    mix_r2.data_type = 'FLOAT'
    mix_r2.location = (800, -60)
    links.new(mul_earth.outputs[0], mix_r2.inputs['Factor'])
    links.new(mix_r1.outputs['Result'], mix_r2.inputs['A'])
    mix_r2.inputs['B'].default_value = 0.88

    # Bump: gentle snow ripples on snow, crisp pebble/gravel bump on exposed soil!
    mix_h = nodes.new('ShaderNodeMix')
    mix_h.data_type = 'FLOAT'
    mix_h.location = (560, -340)
    links.new(mul_earth.outputs[0], mix_h.inputs['Factor'])
    links.new(n_snow_rip.outputs['Fac'], mix_h.inputs['A'])
    links.new(n_gravel.outputs['Distance'], mix_h.inputs['B'])

    mix_bstr = nodes.new('ShaderNodeMix')
    mix_bstr.data_type = 'FLOAT'
    mix_bstr.location = (560, -500)
    links.new(mul_earth.outputs[0], mix_bstr.inputs['Factor'])
    mix_bstr.inputs['A'].default_value = 0.24
    mix_bstr.inputs['B'].default_value = 0.65

    bump = nodes.new('ShaderNodeBump')
    bump.location = (820, -360)
    bump.inputs['Distance'].default_value = 0.08
    links.new(mix_bstr.outputs['Result'], bump.inputs['Strength'])
    links.new(mix_h.outputs['Result'], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.subsurface_method = 'BURLEY'
    bsdf.location = (1040, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.35
    bsdf.inputs['Specular IOR Level'].default_value = 0.36
    bsdf.inputs['Subsurface Radius'].default_value = (0.45, 0.72, 1.00)
    bsdf.inputs['Subsurface Scale'].default_value = 0.05
    # Suppress SSS where frozen soil is exposed!
    sub_sss = nodes.new('ShaderNodeMath')
    sub_sss.operation = 'MULTIPLY_ADD'
    sub_sss.use_clamp = True
    sub_sss.location = (800, 60)
    links.new(mul_earth.outputs[0], sub_sss.inputs[0])
    sub_sss.inputs[1].default_value = -0.12
    sub_sss.inputs[2].default_value = 0.12
    links.new(sub_sss.outputs[0], bsdf.inputs['Subsurface Weight'])
    links.new(mix_final_col.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(mix_r2.outputs['Result'], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 5: ANCIENT RUIN STONE POLISH (DAMP BASE + MOSS-FROST + CRACKS + EDGE WEAR)
# ==============================================================================
def build_ng_ruin_v2b():
    name = "NG_Dragonspine_RuinStone_V2B"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Color_Stone_Dark", 'INPUT', 'NodeSocketColor', (0.032, 0.038, 0.050, 1.0))
    add_group_socket(ng, "Color_Stone_Mid", 'INPUT', 'NodeSocketColor', (0.088, 0.094, 0.112, 1.0))
    add_group_socket(ng, "Color_Stone_WarmWear", 'INPUT', 'NodeSocketColor', (0.165, 0.150, 0.132, 1.0))
    add_group_socket(ng, "Color_Moss_Frost", 'INPUT', 'NodeSocketColor', (0.082, 0.105, 0.088, 1.0))
    add_group_socket(ng, "Color_Edge_Wear", 'INPUT', 'NodeSocketColor', (0.255, 0.258, 0.270, 1.0))
    add_group_socket(ng, "Damp_Base_Z", 'INPUT', 'NodeSocketFloat', 16.4, 0.0, 50.0)
    add_group_socket(ng, "Moss_Strength", 'INPUT', 'NodeSocketFloat', 0.42, 0.0, 1.0)
    add_group_socket(ng, "Crack_Strength", 'INPUT', 'NodeSocketFloat', 0.55, 0.0, 1.0)
    add_group_socket(ng, "Wear_Strength", 'INPUT', 'NodeSocketFloat', 0.72, 0.0, 1.0)
    add_group_socket(ng, "Snow_Dust_Amount", 'INPUT', 'NodeSocketFloat', 0.54, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.80, 0.3, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.56, 0.0, 1.5)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1600, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1180, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1400, 320)

    # Organic multi-block weathering variation (breaks uniform grey blocks!)
    n_block = nodes.new('ShaderNodeTexNoise')
    n_block.location = (-1000, 260)
    n_block.inputs['Scale'].default_value = 0.65
    n_block.inputs['Detail'].default_value = 6.0
    n_block.inputs['Roughness'].default_value = 0.65
    n_block.inputs['Distortion'].default_value = 0.45
    links.new(geom.outputs['Position'], n_block.inputs['Vector'])

    # Vertical weather staining
    map_strk = nodes.new('ShaderNodeMapping')
    map_strk.location = (-1180, -40)
    map_strk.inputs['Scale'].default_value = (1.6, 1.6, 0.28)
    links.new(geom.outputs['Position'], map_strk.inputs['Vector'])

    n_streak = nodes.new('ShaderNodeTexNoise')
    n_streak.location = (-960, -40)
    n_streak.inputs['Scale'].default_value = 1.4
    n_streak.inputs['Detail'].default_value = 6.0
    n_streak.inputs['Roughness'].default_value = 0.66
    links.new(map_strk.outputs['Vector'], n_streak.inputs['Vector'])

    # Localized irregular weathered stone cracks (heavily warped + masked!)
    mix_cwarp = nodes.new('ShaderNodeMix')
    mix_cwarp.data_type = 'VECTOR'
    mix_cwarp.location = (-1000, -320)
    mix_cwarp.inputs['Factor'].default_value = 0.32
    links.new(geom.outputs['Position'], mix_cwarp.inputs['A'])
    links.new(n_block.outputs['Color'], mix_cwarp.inputs['B'])

    n_crk = nodes.new('ShaderNodeTexVoronoi')
    n_crk.feature = 'DISTANCE_TO_EDGE'
    n_crk.location = (-780, -320)
    n_crk.inputs['Scale'].default_value = 0.85
    links.new(mix_cwarp.outputs['Result'], n_crk.inputs['Vector'])

    ramp_crk = nodes.new('ShaderNodeValToRGB')
    ramp_crk.location = (-540, -320)
    set_ramp(ramp_crk.color_ramp, [
        (0.0, (1.0, 1.0, 1.0, 1.0)),
        (0.022, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_crk.outputs['Distance'], ramp_crk.inputs['Fac'])

    mul_crk_m = nodes.new('ShaderNodeMath')
    mul_crk_m.operation = 'MULTIPLY'
    mul_crk_m.location = (-300, -300)
    links.new(ramp_crk.outputs['Color'], mul_crk_m.inputs[0])
    links.new(n_in.outputs["Crack_Strength"], mul_crk_m.inputs[1])

    # Fine chiseled stone surface grain
    n_grain = nodes.new('ShaderNodeTexNoise')
    n_grain.location = (-780, -540)
    n_grain.inputs['Scale'].default_value = 6.5
    n_grain.inputs['Detail'].default_value = 6.0
    n_grain.inputs['Roughness'].default_value = 0.62
    links.new(geom.outputs['Position'], n_grain.inputs['Vector'])

    # Lower base dampness mask (world Z < Damp_Base_Z)
    sep_p = nodes.new('ShaderNodeSeparateXYZ')
    sep_p.location = (-1000, 560)
    links.new(geom.outputs['Position'], sep_p.inputs['Vector'])

    sub_dz = nodes.new('ShaderNodeMath')
    sub_dz.operation = 'SUBTRACT'
    sub_dz.location = (-800, 620)
    links.new(n_in.outputs["Damp_Base_Z"], sub_dz.inputs[0])
    sub_dz.inputs[1].default_value = 2.4

    map_damp = nodes.new('ShaderNodeMapRange')
    map_damp.clamp = True
    map_damp.location = (-580, 560)
    links.new(sep_p.outputs['Z'], map_damp.inputs['Value'])
    links.new(sub_dz.outputs[0], map_damp.inputs['From Min'])
    links.new(n_in.outputs["Damp_Base_Z"], map_damp.inputs['From Max'])
    map_damp.inputs['To Min'].default_value = 0.58
    map_damp.inputs['To Max'].default_value = 0.0

    # Real Geometry AO & Pointiness
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 1.8
    ao.location = (-580, 360)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-340, 360)
    set_ramp(ramp_ao.color_ramp, [
        (0.24, (0.94, 0.94, 0.94, 1.0)),
        (0.84, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_wear = nodes.new('ShaderNodeValToRGB')
    ramp_wear.location = (-580, 780)
    set_ramp(ramp_wear.color_ramp, [
        (0.506, (0.0, 0.0, 0.0, 1.0)),
        (0.578, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_wear.inputs['Fac'])

    # Color chain: Mid stone -> warm weathered stone -> moss-frost in AO recesses -> dark damp/crevice/crack -> edge wear -> top snow dust
    mix_var = nodes.new('ShaderNodeMix')
    mix_var.data_type = 'RGBA'
    mix_var.location = (-100, 220)
    links.new(n_block.outputs['Fac'], mix_var.inputs['Factor'])
    links.new(n_in.outputs["Color_Stone_Mid"], mix_var.inputs['A'])
    links.new(n_in.outputs["Color_Stone_WarmWear"], mix_var.inputs['B'])

    # Moss-frost lichen tucked in sheltered crevices
    mul_moss1 = nodes.new('ShaderNodeMath')
    mul_moss1.operation = 'MULTIPLY'
    mul_moss1.location = (-100, 420)
    links.new(ramp_ao.outputs['Color'], mul_moss1.inputs[0])
    links.new(n_streak.outputs['Fac'], mul_moss1.inputs[1])

    mul_moss2 = nodes.new('ShaderNodeMath')
    mul_moss2.operation = 'MULTIPLY'
    mul_moss2.use_clamp = True
    mul_moss2.location = (80, 420)
    links.new(mul_moss1.outputs[0], mul_moss2.inputs[0])
    links.new(n_in.outputs["Moss_Strength"], mul_moss2.inputs[1])

    mix_moss = nodes.new('ShaderNodeMix')
    mix_moss.data_type = 'RGBA'
    mix_moss.location = (180, 220)
    links.new(mul_moss2.outputs[0], mix_moss.inputs['Factor'])
    links.new(mix_var.outputs['Result'], mix_moss.inputs['A'])
    links.new(n_in.outputs["Color_Moss_Frost"], mix_moss.inputs['B'])

    # Combine AO + damp base + cracks for dark stone weathering
    max_g1 = nodes.new('ShaderNodeMath')
    max_g1.operation = 'MAXIMUM'
    max_g1.location = (120, 40)
    links.new(ramp_ao.outputs['Color'], max_g1.inputs[0])
    links.new(map_damp.outputs['Result'], max_g1.inputs[1])

    max_g2 = nodes.new('ShaderNodeMath')
    max_g2.operation = 'MAXIMUM'
    max_g2.location = (280, 40)
    links.new(max_g1.outputs[0], max_g2.inputs[0])
    links.new(mul_crk_m.outputs[0], max_g2.inputs[1])

    mix_grime = nodes.new('ShaderNodeMix')
    mix_grime.data_type = 'RGBA'
    mix_grime.location = (420, 220)
    links.new(max_g2.outputs[0], mix_grime.inputs['Factor'])
    links.new(mix_moss.outputs['Result'], mix_grime.inputs['A'])
    links.new(n_in.outputs["Color_Stone_Dark"], mix_grime.inputs['B'])

    # Edge wear
    mul_wear = nodes.new('ShaderNodeMath')
    mul_wear.operation = 'MULTIPLY'
    mul_wear.location = (380, 500)
    links.new(ramp_wear.outputs['Color'], mul_wear.inputs[0])
    links.new(n_in.outputs["Wear_Strength"], mul_wear.inputs[1])

    mix_wear = nodes.new('ShaderNodeMix')
    mix_wear.data_type = 'RGBA'
    mix_wear.location = (600, 240)
    links.new(mul_wear.outputs[0], mix_wear.inputs['Factor'])
    links.new(mix_grime.outputs['Result'], mix_wear.inputs['A'])
    links.new(n_in.outputs["Color_Edge_Wear"], mix_wear.inputs['B'])

    # Top horizontal ledge snow dust
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-60, -560)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    map_sn = nodes.new('ShaderNodeMapRange')
    map_sn.clamp = True
    map_sn.location = (160, -560)
    map_sn.inputs['From Min'].default_value = 0.74
    map_sn.inputs['From Max'].default_value = 0.94
    links.new(sep_n.outputs['Z'], map_sn.inputs['Value'])

    mul_sn1 = nodes.new('ShaderNodeMath')
    mul_sn1.operation = 'MULTIPLY'
    mul_sn1.location = (360, -520)
    links.new(map_sn.outputs['Result'], mul_sn1.inputs[0])
    links.new(n_block.outputs['Fac'], mul_sn1.inputs[1])

    mul_sn2 = nodes.new('ShaderNodeMath')
    mul_sn2.operation = 'MULTIPLY'
    mul_sn2.use_clamp = True
    mul_sn2.location = (540, -520)
    links.new(mul_sn1.outputs[0], mul_sn2.inputs[0])
    links.new(n_in.outputs["Snow_Dust_Amount"], mul_sn2.inputs[1])

    mix_snow = nodes.new('ShaderNodeMix')
    mix_snow.data_type = 'RGBA'
    mix_snow.location = (780, 220)
    links.new(mul_sn2.outputs[0], mix_snow.inputs['Factor'])
    links.new(mix_wear.outputs['Result'], mix_snow.inputs['A'])
    mix_snow.inputs['B'].default_value = (0.80, 0.84, 0.90, 1.0)

    # Roughness (slightly smoother/damper at wet lower base, rougher on dry carved stone)
    sub_rd = nodes.new('ShaderNodeMath')
    sub_rd.operation = 'MULTIPLY_ADD'
    sub_rd.use_clamp = True
    sub_rd.location = (440, -140)
    links.new(map_damp.outputs['Result'], sub_rd.inputs[0])
    sub_rd.inputs[1].default_value = -0.26
    links.new(n_in.outputs["Roughness_Base"], sub_rd.inputs[2])

    # Two-stage bump: carved grain + streaks + sharp cracks
    h1 = nodes.new('ShaderNodeMath')
    h1.operation = 'MULTIPLY_ADD'
    h1.location = (280, -340)
    links.new(n_grain.outputs['Fac'], h1.inputs[0])
    h1.inputs[1].default_value = 0.50
    links.new(n_streak.outputs['Fac'], h1.inputs[2])

    h2 = nodes.new('ShaderNodeMath')
    h2.operation = 'MULTIPLY_ADD'
    h2.location = (480, -340)
    links.new(mul_crk_m.outputs[0], h2.inputs[0])
    h2.inputs[1].default_value = -0.85
    links.new(h1.outputs[0], h2.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (720, -340)
    bump.inputs['Distance'].default_value = 0.08
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h2.outputs[0], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (960, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.34
    links.new(mix_snow.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(sub_rd.outputs[0], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


def make_mat(mat_name, ng, overrides=None, viewport_color=(0.45, 0.48, 0.54, 1.0)):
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


def add_stage_2b_cameras():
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

    # Dedicated Valley Road camera inspecting exposed soil, gravel & compacted snow transition!
    add_cam("CAM_ValleyRoad", loc=(3.0, 9.0, 17.5), target=(5.2, 46.0, 12.2), lens=32.0)


def main():
    # Open 2A.1 blend so Style A / B / C presets & angle-smooth normals are 100% preserved!
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # Build V2B reusable node groups
    ng_rock = build_ng_rock_v2b()
    ng_far = build_ng_far_v2b()
    ng_snow = build_ng_snow_v2b()
    ng_road = build_ng_valley_road_v2b()
    ng_ruin = build_ng_ruin_v2b()

    # TASK 2: Near / Mid / Far Differentiated Material Hierarchy (Style C + Style B Warm/Cool!)
    mat_rock_near = make_mat(
        "MAT_V2B_Rock_Near", ng_rock,
        overrides={
            "Dip_Rot_Y_Deg": 20.0, "Dip_Rot_Z_Deg": 22.0,
            "Macro_Scale": 0.042, "Plate_Scale": 0.14, "Micro_Scale": 3.0,
            "Color_Dark_Crevice": (0.032, 0.038, 0.052, 1.0),
            "Color_Fracture_Face": (0.082, 0.092, 0.118, 1.0),
            "Color_Mid_Rock": (0.162, 0.168, 0.186, 1.0),
            "Color_Eroded_Light": (0.282, 0.284, 0.292, 1.0),
            "Color_Warm_Mineral": (0.256, 0.228, 0.202, 1.0),
            "Macro_Variation": 0.56, "Crevice_Depth": 0.72, "Crack_Amount": 0.56,
            "Frost_Amount": 0.62, "Frost_Slope_Min": 0.58,
            "Roughness_Base": 0.75, "Meso_Bump": 0.68, "Micro_Bump": 0.40,
        },
        viewport_color=(0.30, 0.33, 0.38, 1.0),
    )

    mat_rock_mid_left = make_mat(
        "MAT_V2B_Rock_Mid_Left", ng_rock,
        overrides={
            "Dip_Rot_Y_Deg": 26.0, "Dip_Rot_Z_Deg": 34.0,
            "Macro_Scale": 0.028, "Plate_Scale": 0.085, "Micro_Scale": 2.0,
            "Color_Dark_Crevice": (0.036, 0.042, 0.058, 1.0),
            "Color_Fracture_Face": (0.088, 0.098, 0.125, 1.0),
            "Color_Mid_Rock": (0.168, 0.175, 0.194, 1.0),
            "Color_Eroded_Light": (0.288, 0.290, 0.298, 1.0),
            "Color_Warm_Mineral": (0.252, 0.228, 0.206, 1.0),
            "Macro_Variation": 0.54, "Crevice_Depth": 0.66, "Crack_Amount": 0.44,
            "Frost_Amount": 0.60, "Frost_Slope_Min": 0.58,
            "Roughness_Base": 0.78, "Meso_Bump": 0.60, "Micro_Bump": 0.28,
        },
        viewport_color=(0.34, 0.37, 0.42, 1.0),
    )

    mat_rock_mid_right = make_mat(
        "MAT_V2B_Rock_Mid_Right", ng_rock,
        overrides={
            "Dip_Rot_Y_Deg": -24.0, "Dip_Rot_Z_Deg": -32.0,
            "Macro_Scale": 0.028, "Plate_Scale": 0.085, "Micro_Scale": 2.0,
            "Color_Dark_Crevice": (0.038, 0.044, 0.058, 1.0),
            "Color_Fracture_Face": (0.092, 0.100, 0.124, 1.0),
            "Color_Mid_Rock": (0.172, 0.176, 0.192, 1.0),
            "Color_Eroded_Light": (0.294, 0.292, 0.296, 1.0),
            "Color_Warm_Mineral": (0.262, 0.236, 0.210, 1.0),
            "Macro_Variation": 0.56, "Crevice_Depth": 0.64, "Crack_Amount": 0.44,
            "Frost_Amount": 0.58, "Frost_Slope_Min": 0.60,
            "Roughness_Base": 0.78, "Meso_Bump": 0.60, "Micro_Bump": 0.28,
        },
        viewport_color=(0.36, 0.38, 0.42, 1.0),
    )

    mat_rock_far = make_mat(
        "MAT_V2B_Rock_Far", ng_far,
        overrides={
            "Color_Shadow_Rock": (0.105, 0.120, 0.155, 1.0),
            "Color_Lit_Rock": (0.242, 0.248, 0.266, 1.0),
            "Color_Far_Snow": (0.82, 0.85, 0.90, 1.0),
            "Snow_Coverage": 0.50, "Roughness_Base": 0.86, "Bump_Strength": 0.14,
        },
        viewport_color=(0.44, 0.47, 0.54, 1.0),
    )

    mat_snow_thick = make_mat(
        "MAT_V2B_Snow_Thick", ng_snow,
        overrides={
            "Snow_Scale": 0.17, "Wind_Stretch": 2.8,
            "Color_Lit_Snow": (0.88, 0.90, 0.93, 1.0),
            "Color_Contact_Blue": (0.56, 0.67, 0.80, 1.0),
            "Roughness_Base": 0.62, "Ice_Glaze_Amount": 0.08,
            "SSS_Weight": 0.14, "SSS_Scale": 0.06, "Bump_Strength": 0.36,
        },
        viewport_color=(0.88, 0.90, 0.94, 1.0),
    )

    mat_valley_road = make_mat(
        "MAT_V2B_ValleyRoad", ng_road,
        overrides={
            "Road_Width": 7.4, "Exposed_Earth_Amt": 0.64,
            "Color_Thick_Snow": (0.87, 0.89, 0.92, 1.0),
            "Color_Compacted_Snow": (0.66, 0.70, 0.76, 1.0),
            "Color_Frozen_Soil": (0.145, 0.138, 0.114, 1.0),
            "Color_Cold_Gravel": (0.102, 0.108, 0.124, 1.0),
        },
        viewport_color=(0.74, 0.78, 0.82, 1.0),
    )

    mat_ruin = make_mat(
        "MAT_V2B_Ruin_Ancient", ng_ruin,
        overrides={
            "Color_Stone_Dark": (0.032, 0.038, 0.050, 1.0),
            "Color_Stone_Mid": (0.088, 0.094, 0.112, 1.0),
            "Color_Stone_WarmWear": (0.165, 0.150, 0.132, 1.0),
            "Color_Moss_Frost": (0.082, 0.105, 0.088, 1.0),
            "Color_Edge_Wear": (0.255, 0.258, 0.270, 1.0),
            "Damp_Base_Z": 16.4, "Moss_Strength": 0.42, "Crack_Strength": 0.55,
            "Wear_Strength": 0.72, "Snow_Dust_Amount": 0.54,
            "Roughness_Base": 0.80, "Bump_Strength": 0.56,
        },
        viewport_color=(0.24, 0.26, 0.32, 1.0),
    )

    # Assign Distance-Tiered & Role-Specific V2B Materials across frozen 1.6E geometry
    far_cols = {"02_Far_3D_Mountain_Range", "08_Stage16C_Far_Geology"}
    snow_cols = {"09_Stage16D_Volumetric_Snow"}
    near_cols = {"05_Stage16C_Left_Geology", "06_Stage16C_Right_Geology"}
    ruin_names = {"PH_Ruin_Archway", "PH_Upper_Steps", "PH_Frostbearing_Tree_Site"}
    assignments = {}

    for obj in bpy.data.objects:
        if obj.type != 'MESH' or obj.name == "REF_Human_175cm":
            continue
        col_names = {c.name for c in obj.users_collection}
        if obj.name == "GEO_Valley_Asymmetric_Basin":
            assign_material(obj, mat_valley_road)
        elif col_names & snow_cols:
            assign_material(obj, mat_snow_thick)
        elif obj.name in ruin_names:
            assign_material(obj, mat_ruin)
        elif col_names & far_cols:
            assign_material(obj, mat_rock_far)
        elif obj.name == "GEO_FG_Perched_Ledge" or (col_names & near_cols) or "FrostTree_Shard" in obj.name:
            assign_material(obj, mat_rock_near)
        elif obj.name == "GEO_Left_Mountain_Massif":
            assign_material(obj, mat_rock_mid_left)
        else:
            assign_material(obj, mat_rock_mid_right)
        assignments[obj.name] = obj.data.materials[0].name

    add_stage_2b_cameras()
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    meta = {
        "stage": "2B",
        "baseline_blend": os.path.basename(BASE_BLEND),
        "output_blend": os.path.basename(OUT_BLEND),
        "direction": "Style C (Genshin stylized) + Style B (natural warm/cool harmony)",
        "node_groups_v2b": [ng_rock.name, ng_far.name, ng_snow.name, ng_road.name, ng_ruin.name],
        "preserved_presets": ["StyleA", "StyleB", "StyleC"],
        "assigned_object_count": len(assignments),
        "external_textures_count": 0,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
    }
    with open(META_OUT, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("STAGE_2B_META:", json.dumps(meta))

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
