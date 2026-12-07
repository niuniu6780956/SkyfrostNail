"""
Stage 2A — Dragonspine Material Look-Dev & Base High-Alpine Environment
Baseline: dragonspine_terrain_snow_v16_e.blend (Commit d24a690, Stage 1.6E 82/100 PASS)
Output:   dragonspine_terrain_material_v2a.blend

Strict Engineering Constraints:
  1. Freeze all Stage 1.6E terrain, rock, ruin & volumetric snow geometry (ZERO edits to mountain/snow meshes!).
  2. Freeze Skyfrost Nail & preserve all historical .blend files.
  3. Do NOT modify verify_snow_physics.py (must remain 19/19 PASS).
  4. Zero external paid/copyrighted assets; 100% self-contained procedural PBR node groups with artist-adjustable sockets.
  5. No vegetation, dynamic weather, fog volumes, or particle VFX.

Reusable Node Groups Created:
  - NG_Dragonspine_Rock_V2A        (Cold slate blue-grey rock + anisotropic tilted strata + Voronoi cracks + AO/Pointiness + localized frost/snow interface)
  - NG_Dragonspine_Snow_V2A        (Cool alpine snow + sastrugi wind waves + crystalline roughness breakup + compacted vs thick snow + ice glaze + restrained SSS)
  - NG_Dragonspine_RuinStone_V2A   (Ancient dark slate-charcoal stone + per-block variation + edge wear + crevice grime + localized ledge snow dust)

Run via:
  blender --background --python D:\\Projects\\SkyfrostNail\\build_terrain_material_v2a.py
"""
import os
import math
import json
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_snow_v16_e.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_material_v2a.blend")
RENDER_DIR = os.path.join(ROOT, "renders", "stage_2a")
META_OUT = os.path.join(RENDER_DIR, "stage_2a_material_metadata.json")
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
    """stops: list of (pos, (r, g, b, a))"""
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
# TASK 2 & 4: REUSABLE DRAGONSPINE ROCK + SNOW-ROCK INTERFACE NODE GROUP
# ==============================================================================
def build_ng_dragonspine_rock():
    name = "NG_Dragonspine_Rock_V2A"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    # Exposed artist-adjustable parameters
    add_group_socket(ng, "Texture_Scale", 'INPUT', 'NodeSocketFloat', 0.085, 0.005, 2.0)
    add_group_socket(ng, "Strata_Stretch", 'INPUT', 'NodeSocketFloat', 3.8, 1.0, 10.0)
    add_group_socket(ng, "Strata_Tilt_Deg", 'INPUT', 'NodeSocketFloat', 24.0, -90.0, 90.0)
    add_group_socket(ng, "Color_Dark_Crevice", 'INPUT', 'NodeSocketColor', (0.032, 0.044, 0.082, 1.0))
    add_group_socket(ng, "Color_Mid_Slate", 'INPUT', 'NodeSocketColor', (0.082, 0.110, 0.190, 1.0))
    add_group_socket(ng, "Color_Light_Weathered", 'INPUT', 'NodeSocketColor', (0.165, 0.210, 0.315, 1.0))
    add_group_socket(ng, "Color_Mineral_Warm", 'INPUT', 'NodeSocketColor', (0.155, 0.145, 0.188, 1.0))
    add_group_socket(ng, "Macro_Variation", 'INPUT', 'NodeSocketFloat', 0.42, 0.0, 1.0)
    add_group_socket(ng, "Crevice_Depth", 'INPUT', 'NodeSocketFloat', 0.65, 0.0, 1.0)
    add_group_socket(ng, "Frost_Amount", 'INPUT', 'NodeSocketFloat', 0.58, 0.0, 1.0)
    add_group_socket(ng, "Frost_Slope_Min", 'INPUT', 'NodeSocketFloat', 0.60, 0.1, 0.98)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.78, 0.2, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.55, 0.0, 2.0)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1600, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1100, 0)

    # World-space geometry coordinates (stable, distortion-free triplanar/3D mapping)
    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1400, 300)

    # Rotate & stretch world coordinates for tilted geological strata
    deg2rad = nodes.new('ShaderNodeMath')
    deg2rad.operation = 'RADIANS'
    deg2rad.location = (-1350, -100)
    links.new(n_in.outputs["Strata_Tilt_Deg"], deg2rad.inputs[0])

    comb_rot = nodes.new('ShaderNodeCombineXYZ')
    comb_rot.location = (-1180, -100)
    links.new(deg2rad.outputs[0], comb_rot.inputs['Y'])
    comb_rot.inputs['Z'].default_value = math.radians(32.0)

    comb_scl = nodes.new('ShaderNodeCombineXYZ')
    comb_scl.location = (-1180, -240)
    links.new(n_in.outputs["Texture_Scale"], comb_scl.inputs['X'])
    links.new(n_in.outputs["Texture_Scale"], comb_scl.inputs['Y'])
    mul_z = nodes.new('ShaderNodeMath')
    mul_z.operation = 'MULTIPLY'
    mul_z.location = (-1350, -260)
    links.new(n_in.outputs["Texture_Scale"], mul_z.inputs[0])
    links.new(n_in.outputs["Strata_Stretch"], mul_z.inputs[1])
    links.new(mul_z.outputs[0], comb_scl.inputs['Z'])

    map_strata = nodes.new('ShaderNodeMapping')
    map_strata.location = (-980, 120)
    links.new(geom.outputs['Position'], map_strata.inputs['Vector'])
    links.new(comb_rot.outputs['Vector'], map_strata.inputs['Rotation'])
    links.new(comb_scl.outputs['Vector'], map_strata.inputs['Scale'])

    # Domain-warp strata coordinates so rock strata & fractures NEVER look like regular Voronoi polygons!
    n_warp = nodes.new('ShaderNodeTexNoise')
    n_warp.location = (-860, -160)
    n_warp.inputs['Scale'].default_value = 0.75
    n_warp.inputs['Detail'].default_value = 4.0
    n_warp.inputs['Roughness'].default_value = 0.55
    links.new(map_strata.outputs['Vector'], n_warp.inputs['Vector'])

    mix_warp = nodes.new('ShaderNodeMix')
    mix_warp.data_type = 'VECTOR'
    mix_warp.location = (-680, 60)
    mix_warp.inputs['Factor'].default_value = 0.28
    links.new(map_strata.outputs['Vector'], mix_warp.inputs['A'])
    links.new(n_warp.outputs['Color'], mix_warp.inputs['B'])

    # 1) Macro color variation (large-scale geological banding, 15-40m)
    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-740, 420)
    n_macro.inputs['Scale'].default_value = 0.025
    n_macro.inputs['Detail'].default_value = 4.0
    n_macro.inputs['Roughness'].default_value = 0.58
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])

    # 2) Meso tilted painterly strata bands (directional flow matching Genshin Dragonspine cliffs!)
    n_wave = nodes.new('ShaderNodeTexWave')
    n_wave.wave_type = 'BANDS'
    n_wave.bands_direction = 'Z'
    n_wave.wave_profile = 'SAW'
    n_wave.location = (-500, 220)
    n_wave.inputs['Scale'].default_value = 0.55
    n_wave.inputs['Distortion'].default_value = 5.5
    n_wave.inputs['Detail'].default_value = 6.0
    n_wave.inputs['Detail Scale'].default_value = 1.6
    n_wave.inputs['Detail Roughness'].default_value = 0.62
    links.new(mix_warp.outputs['Result'], n_wave.inputs['Vector'])

    n_strata = nodes.new('ShaderNodeTexNoise')
    n_strata.location = (-500, -10)
    n_strata.inputs['Scale'].default_value = 1.35
    n_strata.inputs['Detail'].default_value = 7.0
    n_strata.inputs['Roughness'].default_value = 0.60
    n_strata.inputs['Distortion'].default_value = 0.45
    links.new(mix_warp.outputs['Result'], n_strata.inputs['Vector'])

    mix_st_val = nodes.new('ShaderNodeMix')
    mix_st_val.data_type = 'FLOAT'
    mix_st_val.location = (-310, 140)
    mix_st_val.inputs['Factor'].default_value = 0.48
    links.new(n_wave.outputs['Fac'], mix_st_val.inputs['A'])
    links.new(n_strata.outputs['Fac'], mix_st_val.inputs['B'])

    ramp_strata = nodes.new('ShaderNodeValToRGB')
    ramp_strata.location = (-160, 140)
    set_ramp(ramp_strata.color_ramp, [
        (0.24, (0.0, 0.0, 0.0, 1.0)),
        (0.54, (0.55, 0.55, 0.55, 1.0)),
        (0.80, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(mix_st_val.outputs['Result'], ramp_strata.inputs['Fac'])

    # 3) Selective hairline geological fractures (domain-warped + masked so ZERO cobble/Voronoi grid!)
    n_vor = nodes.new('ShaderNodeTexVoronoi')
    n_vor.feature = 'DISTANCE_TO_EDGE'
    n_vor.location = (-500, -240)
    n_vor.inputs['Scale'].default_value = 1.15
    n_vor.inputs['Randomness'].default_value = 0.95
    links.new(mix_warp.outputs['Result'], n_vor.inputs['Vector'])

    ramp_crack_raw = nodes.new('ShaderNodeValToRGB')
    ramp_crack_raw.location = (-300, -240)
    set_ramp(ramp_crack_raw.color_ramp, [
        (0.0, (0.85, 0.85, 0.85, 1.0)),
        (0.024, (0.0, 0.0, 0.0, 1.0)),  # Hairline crack only!
    ])
    links.new(n_vor.outputs['Distance'], ramp_crack_raw.inputs['Fac'])

    # Mask fractures by macro noise so cracks appear ONLY in localized fault zones
    ramp_crack_mask = nodes.new('ShaderNodeValToRGB')
    ramp_crack_mask.location = (-300, -400)
    set_ramp(ramp_crack_mask.color_ramp, [
        (0.42, (0.0, 0.0, 0.0, 1.0)),
        (0.68, (0.75, 0.75, 0.75, 1.0)),
    ])
    links.new(n_macro.outputs['Fac'], ramp_crack_mask.inputs['Fac'])

    ramp_crack = nodes.new('ShaderNodeMath')
    ramp_crack.operation = 'MULTIPLY'
    ramp_crack.location = (-100, -260)
    links.new(ramp_crack_raw.outputs['Color'], ramp_crack.inputs[0])
    links.new(ramp_crack_mask.outputs['Color'], ramp_crack.inputs[1])

    # 4) Micro rock surface grain (subtle roughness & micro-bump, NEVER uniform sandy dots)
    n_micro = nodes.new('ShaderNodeTexNoise')
    n_micro.location = (-740, -420)
    n_micro.inputs['Scale'].default_value = 10.0
    n_micro.inputs['Detail'].default_value = 5.0
    n_micro.inputs['Roughness'].default_value = 0.60
    links.new(mix_warp.outputs['Result'], n_micro.inputs['Vector'])

    # 5) Ambient Occlusion (1 sample, denoised cleanly by OIDN) & Pointiness
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 2.6
    ao.location = (-500, 420)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-280, 420)
    set_ramp(ramp_ao.color_ramp, [
        (0.25, (1.0, 1.0, 1.0, 1.0)),   # Deep crevice = 1.0
        (0.85, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_point = nodes.new('ShaderNodeValToRGB')
    ramp_point.location = (-500, 620)
    set_ramp(ramp_point.color_ramp, [
        (0.49, (0.0, 0.0, 0.0, 1.0)),
        (0.56, (0.65, 0.65, 0.65, 1.0)),
        (0.64, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_point.inputs['Fac'])

    # --- Color Assembly ---
    # Base slate mixed with light weathered strata bands
    mix_strata = nodes.new('ShaderNodeMix')
    mix_strata.data_type = 'RGBA'
    mix_strata.location = (-180, 180)
    links.new(ramp_strata.outputs['Color'], mix_strata.inputs['Factor'])
    links.new(n_in.outputs["Color_Mid_Slate"], mix_strata.inputs['A'])
    links.new(n_in.outputs["Color_Light_Weathered"], mix_strata.inputs['B'])

    # Subtle macro mineral warm-taupe variation
    mul_macro = nodes.new('ShaderNodeMath')
    mul_macro.operation = 'MULTIPLY'
    mul_macro.location = (-180, 340)
    links.new(n_macro.outputs['Fac'], mul_macro.inputs[0])
    links.new(n_in.outputs["Macro_Variation"], mul_macro.inputs[1])

    mix_macro = nodes.new('ShaderNodeMix')
    mix_macro.data_type = 'RGBA'
    mix_macro.location = (20, 220)
    links.new(mul_macro.outputs[0], mix_macro.inputs['Factor'])
    links.new(mix_strata.outputs['Result'], mix_macro.inputs['A'])
    links.new(n_in.outputs["Color_Mineral_Warm"], mix_macro.inputs['B'])

    # Combine selective hairline fractures + AO crevices for dark slate fissures
    max_crev = nodes.new('ShaderNodeMath')
    max_crev.operation = 'MAXIMUM'
    max_crev.location = (-80, -40)
    links.new(ramp_crack.outputs[0], max_crev.inputs[0])
    links.new(ramp_ao.outputs['Color'], max_crev.inputs[1])

    mul_crev = nodes.new('ShaderNodeMath')
    mul_crev.operation = 'MULTIPLY'
    mul_crev.location = (80, -40)
    links.new(max_crev.outputs[0], mul_crev.inputs[0])
    links.new(n_in.outputs["Crevice_Depth"], mul_crev.inputs[1])

    mix_crev = nodes.new('ShaderNodeMix')
    mix_crev.data_type = 'RGBA'
    mix_crev.location = (220, 180)
    links.new(mul_crev.outputs[0], mix_crev.inputs['Factor'])
    links.new(mix_macro.outputs['Result'], mix_crev.inputs['A'])
    links.new(n_in.outputs["Color_Dark_Crevice"], mix_crev.inputs['B'])

    # Subtle weathered ridge edge lift (restrained, NOT a white outline!)
    mul_edge = nodes.new('ShaderNodeMath')
    mul_edge.operation = 'MULTIPLY'
    mul_edge.location = (180, 440)
    links.new(ramp_point.outputs['Color'], mul_edge.inputs[0])
    mul_edge.inputs[1].default_value = 0.24

    mix_edge = nodes.new('ShaderNodeMix')
    mix_edge.data_type = 'RGBA'
    mix_edge.location = (380, 220)
    links.new(mul_edge.outputs[0], mix_edge.inputs['Factor'])
    links.new(mix_crev.outputs['Result'], mix_edge.inputs['A'])
    links.new(n_in.outputs["Color_Light_Weathered"], mix_edge.inputs['B'])

    # --- TASK 4: SNOW-ROCK INTERFACE (LOCALIZED FROST & RESIDUAL SNOW DUSTING) ---
    # Driven by Normal.Z modulated by broken wind/strata noise so rock fractures still punch through!
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-500, -560)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    n_frost_break = nodes.new('ShaderNodeTexNoise')
    n_frost_break.location = (-500, -740)
    n_frost_break.inputs['Scale'].default_value = 0.19
    n_frost_break.inputs['Detail'].default_value = 5.0
    n_frost_break.inputs['Roughness'].default_value = 0.65
    links.new(geom.outputs['Position'], n_frost_break.inputs['Vector'])

    # Modulate Normal.Z by +/- 0.22 breakup noise & subtract crack depth so fractures stay exposed!
    sub_nb = nodes.new('ShaderNodeMath')
    sub_nb.operation = 'SUBTRACT'
    sub_nb.location = (-300, -720)
    links.new(n_frost_break.outputs['Fac'], sub_nb.inputs[0])
    sub_nb.inputs[1].default_value = 0.5

    mul_nb = nodes.new('ShaderNodeMath')
    mul_nb.operation = 'MULTIPLY'
    mul_nb.location = (-140, -720)
    links.new(sub_nb.outputs[0], mul_nb.inputs[0])
    mul_nb.inputs[1].default_value = 0.44

    add_slope = nodes.new('ShaderNodeMath')
    add_slope.operation = 'ADD'
    add_slope.location = (20, -600)
    links.new(sep_n.outputs['Z'], add_slope.inputs[0])
    links.new(mul_nb.outputs[0], add_slope.inputs[1])

    # Map [Frost_Slope_Min .. Frost_Slope_Min + 0.24] -> [0 .. 1]
    add_top = nodes.new('ShaderNodeMath')
    add_top.operation = 'ADD'
    add_top.location = (20, -760)
    links.new(n_in.outputs["Frost_Slope_Min"], add_top.inputs[0])
    add_top.inputs[1].default_value = 0.24

    map_frost = nodes.new('ShaderNodeMapRange')
    map_frost.clamp = True
    map_frost.location = (200, -640)
    links.new(add_slope.outputs[0], map_frost.inputs['Value'])
    links.new(n_in.outputs["Frost_Slope_Min"], map_frost.inputs['From Min'])
    links.new(add_top.outputs[0], map_frost.inputs['From Max'])

    # Keep rock cracks poking through thin frost!
    sub_crack_frost = nodes.new('ShaderNodeMath')
    sub_crack_frost.operation = 'SUBTRACT'
    sub_crack_frost.use_clamp = True
    sub_crack_frost.location = (380, -600)
    links.new(map_frost.outputs['Result'], sub_crack_frost.inputs[0])
    mul_cf = nodes.new('ShaderNodeMath')
    mul_cf.operation = 'MULTIPLY'
    mul_cf.location = (200, -440)
    links.new(ramp_crack.outputs[0], mul_cf.inputs[0])
    mul_cf.inputs[1].default_value = 0.72
    links.new(mul_cf.outputs[0], sub_crack_frost.inputs[1])

    mul_frost_amt = nodes.new('ShaderNodeMath')
    mul_frost_amt.operation = 'MULTIPLY'
    mul_frost_amt.use_clamp = True
    mul_frost_amt.location = (540, -560)
    links.new(sub_crack_frost.outputs[0], mul_frost_amt.inputs[0])
    links.new(n_in.outputs["Frost_Amount"], mul_frost_amt.inputs[1])

    mix_frost_col = nodes.new('ShaderNodeMix')
    mix_frost_col.data_type = 'RGBA'
    mix_frost_col.location = (580, 180)
    links.new(mul_frost_amt.outputs[0], mix_frost_col.inputs['Factor'])
    links.new(mix_edge.outputs['Result'], mix_frost_col.inputs['A'])
    mix_frost_col.inputs['B'].default_value = (0.56, 0.67, 0.80, 1.0)  # Thin cool hoarfrost tint

    # --- Roughness (Fractured cleavage 0.60 <-> weathered rock 0.88 <-> hoarfrost 0.58) ---
    map_r_micro = nodes.new('ShaderNodeMapRange')
    map_r_micro.location = (180, -240)
    map_r_micro.inputs['From Min'].default_value = 0.25
    map_r_micro.inputs['From Max'].default_value = 0.75
    map_r_micro.inputs['To Min'].default_value = -0.12
    map_r_micro.inputs['To Max'].default_value = 0.14
    links.new(n_micro.outputs['Fac'], map_r_micro.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (380, -220)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r_micro.outputs['Result'], add_r.inputs[1])

    mix_r_frost = nodes.new('ShaderNodeMix')
    mix_r_frost.data_type = 'FLOAT'
    mix_r_frost.location = (580, -220)
    links.new(mul_frost_amt.outputs[0], mix_r_frost.inputs['Factor'])
    links.new(add_r.outputs[0], mix_r_frost.inputs['A'])
    mix_r_frost.inputs['B'].default_value = 0.58

    # --- Multi-scale Normal / Bump (Strata + Selective Cracks + Subtle Micro) ---
    math_h1 = nodes.new('ShaderNodeMath')
    math_h1.operation = 'MULTIPLY_ADD'
    math_h1.location = (180, -380)
    links.new(ramp_crack.outputs[0], math_h1.inputs[0])
    math_h1.inputs[1].default_value = -0.60
    links.new(ramp_strata.outputs['Color'], math_h1.inputs[2])

    math_h2 = nodes.new('ShaderNodeMath')
    math_h2.operation = 'MULTIPLY_ADD'
    math_h2.location = (380, -380)
    links.new(n_micro.outputs['Fac'], math_h2.inputs[0])
    math_h2.inputs[1].default_value = 0.22
    links.new(math_h1.outputs[0], math_h2.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (580, -400)
    bump.inputs['Distance'].default_value = 0.18
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(math_h2.outputs[0], bump.inputs['Height'])

    # Principled BSDF (Zero metallic, restrained dielectric specular = no plastic look!)
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (820, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.36
    links.new(mix_frost_col.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(mix_r_frost.outputs['Result'], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 3: REUSABLE DRAGONSPINE VOLUMETRIC SNOW NODE GROUP
# ==============================================================================
def build_ng_dragonspine_snow():
    name = "NG_Dragonspine_Snow_V2A"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Snow_Scale", 'INPUT', 'NodeSocketFloat', 0.14, 0.01, 2.0)
    add_group_socket(ng, "Wind_Drift_Stretch", 'INPUT', 'NodeSocketFloat', 2.8, 1.0, 8.0)
    add_group_socket(ng, "Color_Lit_Snow", 'INPUT', 'NodeSocketColor', (0.76, 0.84, 0.94, 1.0))
    add_group_socket(ng, "Color_Shadow_Tint", 'INPUT', 'NodeSocketColor', (0.44, 0.58, 0.78, 1.0))
    add_group_socket(ng, "Color_Compacted", 'INPUT', 'NodeSocketColor', (0.58, 0.68, 0.80, 1.0))
    add_group_socket(ng, "Compacted_Factor", 'INPUT', 'NodeSocketFloat', 0.0, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.56, 0.15, 0.95)
    add_group_socket(ng, "Ice_Glaze_Amount", 'INPUT', 'NodeSocketFloat', 0.16, 0.0, 1.0)
    add_group_socket(ng, "SSS_Weight", 'INPUT', 'NodeSocketFloat', 0.28, 0.0, 1.0)
    add_group_socket(ng, "SSS_Scale", 'INPUT', 'NodeSocketFloat', 0.12, 0.01, 0.5)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.24, 0.0, 1.0)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1400, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1000, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1200, 320)

    # Anisotropic wind-sculpted sastrugi coordinates aligned with Dragonspine wind (-0.65, -0.76)
    comb_scl = nodes.new('ShaderNodeCombineXYZ')
    comb_scl.location = (-1040, 100)
    links.new(n_in.outputs["Snow_Scale"], comb_scl.inputs['X'])
    mul_wy = nodes.new('ShaderNodeMath')
    mul_wy.operation = 'MULTIPLY'
    mul_wy.location = (-1200, 60)
    links.new(n_in.outputs["Snow_Scale"], mul_wy.inputs[0])
    links.new(n_in.outputs["Wind_Drift_Stretch"], mul_wy.inputs[1])
    links.new(mul_wy.outputs[0], comb_scl.inputs['Y'])
    links.new(n_in.outputs["Snow_Scale"], comb_scl.inputs['Z'])

    map_wind = nodes.new('ShaderNodeMapping')
    map_wind.location = (-860, 140)
    map_wind.inputs['Rotation'].default_value = (0.0, 0.0, math.radians(40.0))
    links.new(geom.outputs['Position'], map_wind.inputs['Vector'])
    links.new(comb_scl.outputs['Vector'], map_wind.inputs['Scale'])

    # 1) Wind-sculpted sastrugi ripples
    n_sastrugi = nodes.new('ShaderNodeTexNoise')
    n_sastrugi.location = (-620, 200)
    n_sastrugi.inputs['Scale'].default_value = 1.4
    n_sastrugi.inputs['Detail'].default_value = 4.0
    n_sastrugi.inputs['Roughness'].default_value = 0.52
    n_sastrugi.inputs['Distortion'].default_value = 0.25
    links.new(map_wind.outputs['Vector'], n_sastrugi.inputs['Vector'])

    # 2) Fine crystalline micro-grain (subtle sparkle & roughness variation)
    n_crystal = nodes.new('ShaderNodeTexVoronoi')
    n_crystal.location = (-620, -40)
    n_crystal.inputs['Scale'].default_value = 18.0
    links.new(geom.outputs['Position'], n_crystal.inputs['Vector'])

    # 3) Macro thickness/compaction breakup
    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-620, -280)
    n_macro.inputs['Scale'].default_value = 0.045
    n_macro.inputs['Detail'].default_value = 3.0
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])

    # 4) Subtle sastrugi-trough cool glacial-blue shading (zero extra raytraced AO overhead!)
    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-360, 440)
    set_ramp(ramp_ao.color_ramp, [
        (0.22, (0.22, 0.22, 0.22, 1.0)),  # Cool glacial trough tint
        (0.65, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_sastrugi.outputs['Fac'], ramp_ao.inputs['Fac'])

    # Base snow color + subtle compacted trail color blend
    mul_comp = nodes.new('ShaderNodeMath')
    mul_comp.operation = 'MULTIPLY'
    mul_comp.location = (-280, -220)
    links.new(n_macro.outputs['Fac'], mul_comp.inputs[0])
    links.new(n_in.outputs["Compacted_Factor"], mul_comp.inputs[1])

    mix_comp = nodes.new('ShaderNodeMix')
    mix_comp.data_type = 'RGBA'
    mix_comp.location = (-60, 160)
    links.new(mul_comp.outputs[0], mix_comp.inputs['Factor'])
    links.new(n_in.outputs["Color_Lit_Snow"], mix_comp.inputs['A'])
    links.new(n_in.outputs["Color_Compacted"], mix_comp.inputs['B'])

    # Blend cool glacial shadow tint in contact creases
    mix_ao = nodes.new('ShaderNodeMix')
    mix_ao.data_type = 'RGBA'
    mix_ao.location = (180, 220)
    links.new(ramp_ao.outputs['Color'], mix_ao.inputs['Factor'])
    links.new(mix_comp.outputs['Result'], mix_ao.inputs['A'])
    links.new(n_in.outputs["Color_Shadow_Tint"], mix_ao.inputs['B'])

    # Roughness: base +/- sastrugi & crystal variation, slightly smoother where compacted
    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (-120, -40)
    map_r.inputs['From Min'].default_value = 0.0
    map_r.inputs['From Max'].default_value = 1.0
    map_r.inputs['To Min'].default_value = -0.14
    map_r.inputs['To Max'].default_value = 0.14
    links.new(n_crystal.outputs['Distance'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (100, -40)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    sub_comp_r = nodes.new('ShaderNodeMath')
    sub_comp_r.operation = 'MULTIPLY_ADD'
    sub_comp_r.use_clamp = True
    sub_comp_r.location = (300, -40)
    links.new(mul_comp.outputs[0], sub_comp_r.inputs[0])
    sub_comp_r.inputs[1].default_value = -0.15
    links.new(add_r.outputs[0], sub_comp_r.inputs[2])

    # Wind-scoured ice glaze (Coat Weight modulated by sastrugi crests)
    ramp_ice = nodes.new('ShaderNodeValToRGB')
    ramp_ice.location = (80, -240)
    set_ramp(ramp_ice.color_ramp, [
        (0.54, (0.0, 0.0, 0.0, 1.0)),
        (0.78, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(n_sastrugi.outputs['Fac'], ramp_ice.inputs['Fac'])

    mul_ice = nodes.new('ShaderNodeMath')
    mul_ice.operation = 'MULTIPLY'
    mul_ice.location = (340, -220)
    links.new(ramp_ice.outputs['Color'], mul_ice.inputs[0])
    links.new(n_in.outputs["Ice_Glaze_Amount"], mul_ice.inputs[1])

    # Bump: gentle sastrugi waves + fine crystal micro-roughness
    h_mix = nodes.new('ShaderNodeMath')
    h_mix.operation = 'MULTIPLY_ADD'
    h_mix.location = (140, -420)
    links.new(n_crystal.outputs['Distance'], h_mix.inputs[0])
    h_mix.inputs[1].default_value = 0.14
    links.new(n_sastrugi.outputs['Fac'], h_mix.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (380, -400)
    bump.inputs['Distance'].default_value = 0.08
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h_mix.outputs[0], bump.inputs['Height'])

    # Principled BSDF with restrained cool-blue Subsurface Scattering
    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.subsurface_method = 'BURLEY'
    bsdf.location = (660, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.31  # Ice/snow IOR
    bsdf.inputs['Specular IOR Level'].default_value = 0.42
    bsdf.inputs['Subsurface Radius'].default_value = (0.38, 0.68, 1.00)
    bsdf.inputs['Coat Roughness'].default_value = 0.22
    links.new(mix_ao.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(sub_comp_r.outputs[0], bsdf.inputs['Roughness'])
    links.new(n_in.outputs["SSS_Weight"], bsdf.inputs['Subsurface Weight'])
    links.new(n_in.outputs["SSS_Scale"], bsdf.inputs['Subsurface Scale'])
    links.new(mul_ice.outputs[0], bsdf.inputs['Coat Weight'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


# ==============================================================================
# TASK 5: REUSABLE ANCIENT DRAGONSPINE RUIN STONE NODE GROUP
# ==============================================================================
def build_ng_dragonspine_ruin():
    name = "NG_Dragonspine_RuinStone_V2A"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Block_Scale", 'INPUT', 'NodeSocketFloat', 0.62, 0.1, 4.0)
    add_group_socket(ng, "Color_Stone_Dark", 'INPUT', 'NodeSocketColor', (0.036, 0.044, 0.068, 1.0))
    add_group_socket(ng, "Color_Stone_Mid", 'INPUT', 'NodeSocketColor', (0.072, 0.088, 0.128, 1.0))
    add_group_socket(ng, "Color_Edge_Wear", 'INPUT', 'NodeSocketColor', (0.160, 0.195, 0.265, 1.0))
    add_group_socket(ng, "Block_Color_Var", 'INPUT', 'NodeSocketFloat', 0.48, 0.0, 1.0)
    add_group_socket(ng, "Wear_Strength", 'INPUT', 'NodeSocketFloat', 0.55, 0.0, 1.0)
    add_group_socket(ng, "Crack_Strength", 'INPUT', 'NodeSocketFloat', 0.50, 0.0, 1.0)
    add_group_socket(ng, "Snow_Dust_Amount", 'INPUT', 'NodeSocketFloat', 0.52, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.76, 0.25, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.48, 0.0, 1.5)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1500, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1050, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1300, 320)

    # Project world (X+Y, Z) into Brick Texture for masonry courses on all sides
    sep_p = nodes.new('ShaderNodeSeparateXYZ')
    sep_p.location = (-1100, 160)
    links.new(geom.outputs['Position'], sep_p.inputs['Vector'])

    add_xy = nodes.new('ShaderNodeMath')
    add_xy.operation = 'ADD'
    add_xy.location = (-920, 220)
    links.new(sep_p.outputs['X'], add_xy.inputs[0])
    links.new(sep_p.outputs['Y'], add_xy.inputs[1])

    comb_brick = nodes.new('ShaderNodeCombineXYZ')
    comb_brick.location = (-740, 180)
    links.new(add_xy.outputs[0], comb_brick.inputs['X'])
    links.new(sep_p.outputs['Z'], comb_brick.inputs['Y'])

    brick = nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.5
    brick.squash = 1.0
    brick.inputs['Color1'].default_value = (0.048, 0.058, 0.088, 1.0)
    brick.inputs['Color2'].default_value = (0.095, 0.115, 0.165, 1.0)
    brick.inputs['Mortar'].default_value = (0.018, 0.022, 0.036, 1.0)
    brick.inputs['Mortar Size'].default_value = 0.018
    brick.inputs['Mortar Smooth'].default_value = 0.25
    brick.inputs['Brick Width'].default_value = 1.15
    brick.inputs['Row Height'].default_value = 0.55
    brick.location = (-520, 180)
    links.new(comb_brick.outputs['Vector'], brick.inputs['Vector'])
    links.new(n_in.outputs["Block_Scale"], brick.inputs['Scale'])

    # Fine weathered stone noise + cracks
    n_stone = nodes.new('ShaderNodeTexNoise')
    n_stone.location = (-740, -100)
    n_stone.inputs['Scale'].default_value = 2.6
    n_stone.inputs['Detail'].default_value = 7.0
    n_stone.inputs['Roughness'].default_value = 0.65
    links.new(geom.outputs['Position'], n_stone.inputs['Vector'])

    n_cracks = nodes.new('ShaderNodeTexVoronoi')
    n_cracks.feature = 'DISTANCE_TO_EDGE'
    n_cracks.location = (-740, -340)
    n_cracks.inputs['Scale'].default_value = 0.95
    links.new(geom.outputs['Position'], n_cracks.inputs['Vector'])

    ramp_cracks = nodes.new('ShaderNodeValToRGB')
    ramp_cracks.location = (-500, -340)
    set_ramp(ramp_cracks.color_ramp, [
        (0.0, (1.0, 1.0, 1.0, 1.0)),
        (0.04, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_cracks.outputs['Distance'], ramp_cracks.inputs['Fac'])

    # AO crevice darkening (1 sample) + Pointiness weathered chipped edges
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 1.4
    ao.location = (-520, 440)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-280, 440)
    set_ramp(ramp_ao.color_ramp, [
        (0.28, (0.85, 0.85, 0.85, 1.0)),
        (0.86, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_wear = nodes.new('ShaderNodeValToRGB')
    ramp_wear.location = (-520, 620)
    set_ramp(ramp_wear.color_ramp, [
        (0.51, (0.0, 0.0, 0.0, 1.0)),
        (0.59, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_wear.inputs['Fac'])

    # Blend mid stone with per-block variation
    mix_blk = nodes.new('ShaderNodeMix')
    mix_blk.data_type = 'RGBA'
    mix_blk.location = (-160, 180)
    links.new(n_in.outputs["Block_Color_Var"], mix_blk.inputs['Factor'])
    links.new(n_in.outputs["Color_Stone_Mid"], mix_blk.inputs['A'])
    links.new(brick.outputs['Color'], mix_blk.inputs['B'])

    # Darken crevices & cracks
    mul_crk = nodes.new('ShaderNodeMath')
    mul_crk.operation = 'MULTIPLY'
    mul_crk.location = (-200, -280)
    links.new(ramp_cracks.outputs['Color'], mul_crk.inputs[0])
    links.new(n_in.outputs["Crack_Strength"], mul_crk.inputs[1])

    max_grime = nodes.new('ShaderNodeMath')
    max_grime.operation = 'MAXIMUM'
    max_grime.location = (0, 340)
    links.new(ramp_ao.outputs['Color'], max_grime.inputs[0])
    links.new(mul_crk.outputs[0], max_grime.inputs[1])

    mix_grime = nodes.new('ShaderNodeMix')
    mix_grime.data_type = 'RGBA'
    mix_grime.location = (180, 200)
    links.new(max_grime.outputs[0], mix_grime.inputs['Factor'])
    links.new(mix_blk.outputs['Result'], mix_grime.inputs['A'])
    links.new(n_in.outputs["Color_Stone_Dark"], mix_grime.inputs['B'])

    # Edge wear & frosted corner highlights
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

    # Localized snow dust ONLY on upward-facing horizontal stone ledges (Normal.Z > 0.74)
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-200, -560)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    map_sn = nodes.new('ShaderNodeMapRange')
    map_sn.clamp = True
    map_sn.location = (20, -560)
    map_sn.inputs['From Min'].default_value = 0.72
    map_sn.inputs['From Max'].default_value = 0.92
    links.new(sep_n.outputs['Z'], map_sn.inputs['Value'])

    mul_sn1 = nodes.new('ShaderNodeMath')
    mul_sn1.operation = 'MULTIPLY'
    mul_sn1.location = (220, -520)
    links.new(map_sn.outputs['Result'], mul_sn1.inputs[0])
    links.new(n_stone.outputs['Fac'], mul_sn1.inputs[1])

    mul_sn2 = nodes.new('ShaderNodeMath')
    mul_sn2.operation = 'MULTIPLY'
    mul_sn2.use_clamp = True
    mul_sn2.location = (380, -520)
    links.new(mul_sn1.outputs[0], mul_sn2.inputs[0])
    links.new(n_in.outputs["Snow_Dust_Amount"], mul_sn2.inputs[1])

    mix_snow = nodes.new('ShaderNodeMix')
    mix_snow.data_type = 'RGBA'
    mix_snow.location = (560, 200)
    links.new(mul_sn2.outputs[0], mix_snow.inputs['Factor'])
    links.new(mix_wear.outputs['Result'], mix_snow.inputs['A'])
    mix_snow.inputs['B'].default_value = (0.68, 0.77, 0.88, 1.0)

    # Roughness breakup
    map_r = nodes.new('ShaderNodeMapRange')
    map_r.location = (180, -140)
    map_r.inputs['From Min'].default_value = 0.25
    map_r.inputs['From Max'].default_value = 0.75
    map_r.inputs['To Min'].default_value = -0.10
    map_r.inputs['To Max'].default_value = 0.14
    links.new(n_stone.outputs['Fac'], map_r.inputs['Value'])

    add_r = nodes.new('ShaderNodeMath')
    add_r.operation = 'ADD'
    add_r.use_clamp = True
    add_r.location = (400, -140)
    links.new(n_in.outputs["Roughness_Base"], add_r.inputs[0])
    links.new(map_r.outputs['Result'], add_r.inputs[1])

    # Bump: stone surface + mortar indentation + cracks
    h1 = nodes.new('ShaderNodeMath')
    h1.operation = 'MULTIPLY_ADD'
    h1.location = (160, -320)
    links.new(brick.outputs['Fac'], h1.inputs[0])
    h1.inputs[1].default_value = -0.35
    links.new(n_stone.outputs['Fac'], h1.inputs[2])

    h2 = nodes.new('ShaderNodeMath')
    h2.operation = 'MULTIPLY_ADD'
    h2.location = (360, -320)
    links.new(mul_crk.outputs[0], h2.inputs[0])
    h2.inputs[1].default_value = -0.65
    links.new(h1.outputs[0], h2.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (560, -320)
    bump.inputs['Distance'].default_value = 0.08
    links.new(n_in.outputs["Bump_Strength"], bump.inputs['Strength'])
    links.new(h2.outputs[0], bump.inputs['Height'])

    bsdf = nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (780, 80)
    bsdf.inputs['Metallic'].default_value = 0.0
    bsdf.inputs['IOR'].default_value = 1.48
    bsdf.inputs['Specular IOR Level'].default_value = 0.34
    links.new(mix_snow.outputs['Result'], bsdf.inputs['Base Color'])
    links.new(add_r.outputs[0], bsdf.inputs['Roughness'])
    links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

    links.new(bsdf.outputs['BSDF'], n_out.inputs['BSDF'])
    return ng


def make_material_from_group(mat_name, ng, overrides=None, viewport_color=(0.5, 0.55, 0.62, 1.0)):
    mat = bpy.data.materials.get(mat_name)
    if mat is None:
        mat = bpy.data.materials.new(mat_name)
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


# ==============================================================================
# TASK 6: HIGH-ALPINE LIGHTING & GENTLE AERIAL PERSPECTIVE
# ==============================================================================
def setup_alpine_lighting_and_compositor(scene):
    col_light = get_or_create_collection("10_Stage2A_Lighting")

    # Remove old white-model studio clay lights so they don't clash
    for obj in list(bpy.data.objects):
        if obj.type == 'LIGHT':
            bpy.data.objects.remove(obj, do_unlink=True)

    # 1) Cold High-Alpine Gradient Sky World
    world = scene.world
    if world is None:
        world = bpy.data.worlds.new("World_Dragonspine_V2A")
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
        (0.00, (0.34, 0.44, 0.58, 1.0)),   # Below horizon bounce (cool snow-blue)
        (0.46, (0.56, 0.68, 0.83, 1.0)),   # Pale alpine mist horizon
        (0.68, (0.36, 0.50, 0.72, 1.0)),   # High-alpine mid sky
        (1.00, (0.22, 0.35, 0.56, 1.0)),   # Crisp cold zenith
    ])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.location = (-80, 0)
    bg.inputs['Strength'].default_value = 0.92
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])

    wout = nt.nodes.new('ShaderNodeOutputWorld')
    wout.location = (180, 0)
    nt.links.new(bg.outputs['Background'], wout.inputs['Surface'])

    # 2) Directional Soft High-Alpine Key Sun (raking across cliffs & casting volumetric shadows)
    sun_data = bpy.data.lights.new("SUN_Alpine_Key", type='SUN')
    sun_data.energy = 2.85
    sun_data.color = (0.96, 0.98, 1.00)
    sun_data.angle = math.radians(7.5)
    sun_obj = bpy.data.objects.new("SUN_Alpine_Key", sun_data)
    # Raking angle: 31 deg elevation from front-left-upper-west to sculpt both left & right cliffs and archway
    sun_obj.rotation_euler = Euler((math.radians(59.0), math.radians(14.0), math.radians(-52.0)), 'XYZ')
    link_obj(sun_obj, col_light)

    # 3) Gentle Far-Distance Aerial Perspective via Cycles Mist Pass (NEVER thick fog!)
    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 72.0
    world.mist_settings.depth = 380.0
    world.mist_settings.falloff = 'QUADRATIC'

    # Blender 5.2 Compositor Node Group
    comp_name = "COMP_Stage2A_AerialPerspective"
    if comp_name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[comp_name])
    cng = bpy.data.node_groups.new(comp_name, 'CompositorNodeTree')
    cng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    cnodes = cng.nodes
    clinks = cng.links

    rl = cnodes.new('CompositorNodeRLayers')
    rl.location = (-500, 0)

    # Cap Mist contribution at 0.34 max so far mountains softly recede without obscuring detail!
    mul_mist = cnodes.new('ShaderNodeMath')
    mul_mist.operation = 'MULTIPLY'
    mul_mist.use_clamp = True
    mul_mist.location = (-220, -140)
    clinks.new(rl.outputs['Mist'], mul_mist.inputs[0])
    mul_mist.inputs[1].default_value = 0.34

    mix_mist = cnodes.new('ShaderNodeMix')
    mix_mist.data_type = 'RGBA'
    mix_mist.location = (40, 40)
    clinks.new(mul_mist.outputs[0], mix_mist.inputs['Factor'])
    clinks.new(rl.outputs['Image'], mix_mist.inputs['A'])
    mix_mist.inputs['B'].default_value = (0.48, 0.60, 0.76, 1.0)  # Cold alpine aerial mist-blue

    cout = cnodes.new('NodeGroupOutput')
    cout.location = (320, 40)
    clinks.new(mix_mist.outputs['Result'], cout.inputs['Image'])

    scene.compositing_node_group = cng

    # 4) Color Management (AgX, balanced exposure, no overblown white snow!)
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        scene.view_settings.look = 'None'
    scene.view_settings.exposure = -0.10
    scene.view_settings.gamma = 1.0


# ==============================================================================
# TASK 7: UNIFIED MATERIAL SHOWCASE (4 SWATCHES OFF-STAGE) + STAGE 2A CAMERAS
# ==============================================================================
def build_material_showcase(mat_rock, mat_snow, mat_rock_frost, mat_ruin):
    """
    Creates a clean 4-swatch Look-Dev Showcase off-stage at (-340, -220, 50)
    so it NEVER appears in valley cameras and is NOT in 09_Stage16D_Volumetric_Snow.
    """
    col = get_or_create_collection("11_Stage2A_Material_Showcase")
    for obj in list(col.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    origin = Vector((-340.0, -220.0, 50.0))

    # Neutral dark slate cyclorama plinth
    bm_p = bmesh.new()
    bmesh.ops.create_cube(bm_p, size=1.0, matrix=Matrix.Diagonal((16.0, 8.0, 0.5, 1.0)))
    bmesh.ops.bevel(bm_p, geom=bm_p.edges[:], offset=0.05, segments=2, affect='EDGES', clamp_overlap=True)
    m_p = bpy.data.meshes.new("SHOWCASE_Plinth_Mesh")
    bm_p.to_mesh(m_p)
    bm_p.free()
    plinth = bpy.data.objects.new("SHOWCASE_Plinth", m_p)
    plinth.location = origin + Vector((0.0, 0.0, -0.25))
    mat_plinth = bpy.data.materials.new("MAT_Showcase_NeutralPlinth")
    mat_plinth.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.045, 0.052, 0.068, 1.0)
    mat_plinth.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.85
    plinth.data.materials.append(mat_plinth)
    link_obj(plinth, col)

    # 4 sculpted shader swatches: Rock | Snow | Snow-Rock Interface | Ancient Ruin
    specs = [
        ("SHOWCASE_01_Rock", -4.65, mat_rock, 'ROCK'),
        ("SHOWCASE_02_Snow", -1.55, mat_snow, 'SNOW'),
        ("SHOWCASE_03_Interface", 1.55, mat_rock_frost, 'INTERFACE'),
        ("SHOWCASE_04_Ruin", 4.65, mat_ruin, 'RUIN'),
    ]

    for nm, dx, mat, kind in specs:
        bm = bmesh.new()
        if kind == 'RUIN':
            # Architectural beveled stepped stone block
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((2.1, 1.7, 2.2, 1.0)))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.10, segments=2, affect='EDGES', clamp_overlap=True)
            bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((0, 0, 1.25)) @ Matrix.Diagonal((2.35, 1.95, 0.42, 1.0)))
            bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.05, segments=1, affect='EDGES', clamp_overlap=True)
        else:
            bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.22)
            for v in bm.verts:
                # Subtle organic rock/snow faceting so lighting reads realistically
                n_val = math.sin(v.co.x * 2.4 + v.co.z * 3.1) * 0.08 + math.cos(v.co.y * 2.8 - v.co.z * 1.9) * 0.06
                if kind == 'ROCK' or kind == 'INTERFACE':
                    v.co += v.normal * (n_val * 1.45)
                else:
                    v.co += v.normal * (n_val * 0.55)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        mesh = bpy.data.meshes.new(nm + "_Mesh")
        bm.to_mesh(mesh)
        bm.free()
        for p in mesh.polygons:
            p.use_smooth = (kind == 'SNOW')
        obj = bpy.data.objects.new(nm, mesh)
        obj.location = origin + Vector((dx, 0.0, 1.22))
        obj.data.materials.append(mat)
        link_obj(obj, col)

        # For the Interface swatch, add a thick snow cap seated onto its upper shoulder!
        if kind == 'INTERFACE':
            bm_c = bmesh.new()
            bmesh.ops.create_icosphere(bm_c, subdivisions=3, radius=0.95)
            for v in bm_c.verts:
                v.co.z = v.co.z * 0.42 + 0.85
                v.co.x *= 1.05
                v.co.y *= 1.02
            bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces[:])
            m_c = bpy.data.meshes.new(nm + "_SnowCap_Mesh")
            bm_c.to_mesh(m_c)
            bm_c.free()
            for p in m_c.polygons:
                p.use_smooth = True
            cap = bpy.data.objects.new(nm + "_SnowCap", m_c)
            cap.location = origin + Vector((dx - 0.08, 0.05, 1.22))
            cap.data.materials.append(mat_snow)
            link_obj(cap, col)

    # Dedicated Showcase Camera
    col_cam = get_or_create_collection("03_Cameras_Lights")
    old_cam = bpy.data.objects.get("CAM_Material_Showcase")
    if old_cam:
        bpy.data.objects.remove(old_cam, do_unlink=True)
    cdata = bpy.data.cameras.new("CAM_Material_Showcase")
    cdata.lens = 36.0
    cdata.clip_start = 0.2
    cdata.clip_end = 200.0
    cobj = bpy.data.objects.new("CAM_Material_Showcase", cdata)
    cobj.location = origin + Vector((0.0, -14.8, 3.8))
    direction = (origin + Vector((0.0, 0.0, 1.25))) - cobj.location
    cobj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cobj, col_cam)


def add_stage_2a_cameras():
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

    # Dedicated Stage 2A close-up look-dev cameras (keeping CAM_Panorama & CAM_RefMatch untouched!)
    add_cam("CAM_Rock_Material", loc=(6.0, 32.0, 22.0), target=(-26.0, 56.0, 26.0), lens=38.0)
    add_cam("CAM_Snow_Material", loc=(-4.0, 12.0, 18.2), target=(10.0, 48.0, 13.5), lens=36.0)
    add_cam("CAM_SnowRock_Interface", loc=(3.5, 44.0, 21.5), target=(14.5, 84.0, 14.5), lens=38.0)
    add_cam("CAM_Ruin_Material", loc=(7.5, 11.5, 19.6), target=(-3.5, 24.8, 17.6), lens=30.0)


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # 1. Build Reusable Material Node Groups
    ng_rock = build_ng_dragonspine_rock()
    ng_snow = build_ng_dragonspine_snow()
    ng_ruin = build_ng_dragonspine_ruin()

    # 2. Instantiate Scene Materials with Tuned Dragonspine Look-Dev Parameters
    mat_rock_primary = make_material_from_group(
        "MAT_DS_Rock_Primary", ng_rock,
        overrides={
            "Texture_Scale": 0.085,
            "Strata_Stretch": 3.8,
            "Strata_Tilt_Deg": 24.0,
            "Frost_Amount": 0.56,
            "Frost_Slope_Min": 0.60,
            "Roughness_Base": 0.78,
            "Bump_Strength": 0.58,
        },
        viewport_color=(0.30, 0.35, 0.46, 1.0),
    )

    mat_rock_bare = make_material_from_group(
        "MAT_DS_Rock_BareShowcase", ng_rock,
        overrides={
            "Texture_Scale": 0.42,
            "Strata_Stretch": 3.4,
            "Strata_Tilt_Deg": 22.0,
            "Frost_Amount": 0.14,
            "Frost_Slope_Min": 0.76,
            "Roughness_Base": 0.78,
            "Bump_Strength": 0.62,
        },
        viewport_color=(0.28, 0.33, 0.44, 1.0),
    )

    mat_rock_interface_showcase = make_material_from_group(
        "MAT_DS_Rock_InterfaceShowcase", ng_rock,
        overrides={
            "Texture_Scale": 0.42,
            "Strata_Stretch": 3.4,
            "Strata_Tilt_Deg": 22.0,
            "Frost_Amount": 0.72,
            "Frost_Slope_Min": 0.54,
            "Roughness_Base": 0.76,
            "Bump_Strength": 0.58,
        },
        viewport_color=(0.40, 0.46, 0.58, 1.0),
    )

    mat_rock_far = make_material_from_group(
        "MAT_DS_Rock_Far", ng_rock,
        overrides={
            "Texture_Scale": 0.032,
            "Strata_Stretch": 3.5,
            "Strata_Tilt_Deg": 28.0,
            "Color_Dark_Crevice": (0.048, 0.065, 0.112, 1.0),
            "Color_Mid_Slate": (0.110, 0.145, 0.235, 1.0),
            "Color_Light_Weathered": (0.215, 0.265, 0.375, 1.0),
            "Frost_Amount": 0.64,
            "Frost_Slope_Min": 0.56,
            "Roughness_Base": 0.82,
            "Bump_Strength": 0.42,
        },
        viewport_color=(0.36, 0.42, 0.54, 1.0),
    )

    mat_snow_vol = make_material_from_group(
        "MAT_DS_Snow_Volumetric", ng_snow,
        overrides={
            "Snow_Scale": 0.14,
            "Wind_Drift_Stretch": 2.8,
            "Compacted_Factor": 0.0,
            "Roughness_Base": 0.56,
            "Ice_Glaze_Amount": 0.18,
            "SSS_Weight": 0.28,
            "SSS_Scale": 0.12,
            "Bump_Strength": 0.24,
        },
        viewport_color=(0.82, 0.88, 0.96, 1.0),
    )

    mat_snow_road = make_material_from_group(
        "MAT_DS_Snow_ValleyRoad", ng_snow,
        overrides={
            "Snow_Scale": 0.18,
            "Wind_Drift_Stretch": 2.2,
            "Compacted_Factor": 0.58,
            "Roughness_Base": 0.48,
            "Ice_Glaze_Amount": 0.22,
            "SSS_Weight": 0.22,
            "SSS_Scale": 0.10,
            "Bump_Strength": 0.20,
        },
        viewport_color=(0.74, 0.81, 0.90, 1.0),
    )

    mat_ruin = make_material_from_group(
        "MAT_DS_Ruin_Ancient", ng_ruin,
        overrides={
            "Block_Scale": 0.62,
            "Block_Color_Var": 0.48,
            "Wear_Strength": 0.55,
            "Crack_Strength": 0.52,
            "Snow_Dust_Amount": 0.54,
            "Roughness_Base": 0.76,
            "Bump_Strength": 0.48,
        },
        viewport_color=(0.24, 0.28, 0.36, 1.0),
    )

    # 3. Assign Materials Across Existing Frozen Stage 1.6E Geometry (ZERO geometry edits!)
    assignments = {}
    far_cols = {"02_Far_3D_Mountain_Range", "08_Stage16C_Far_Geology"}
    snow_cols = {"09_Stage16D_Volumetric_Snow"}
    ruin_names = {"PH_Ruin_Archway", "PH_Upper_Steps", "PH_Frostbearing_Tree_Site"}

    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        if obj.name == "REF_Human_175cm":
            continue
        col_names = {c.name for c in obj.users_collection}
        if obj.name == "GEO_Valley_Asymmetric_Basin":
            assign_material(obj, mat_snow_road)
            assignments[obj.name] = mat_snow_road.name
        elif col_names & snow_cols:
            assign_material(obj, mat_snow_vol)
            assignments[obj.name] = mat_snow_vol.name
        elif obj.name in ruin_names:
            assign_material(obj, mat_ruin)
            assignments[obj.name] = mat_ruin.name
        elif col_names & far_cols:
            assign_material(obj, mat_rock_far)
            assignments[obj.name] = mat_rock_far.name
        else:
            assign_material(obj, mat_rock_primary)
            assignments[obj.name] = mat_rock_primary.name

    # 4. High-Alpine Lighting + Gentle Aerial Perspective
    setup_alpine_lighting_and_compositor(scene)

    # 5. Unified 4-Swatch Showcase + Stage 2A Look-Dev Cameras
    build_material_showcase(mat_rock_bare, mat_snow_vol, mat_rock_interface_showcase, mat_ruin)
    add_stage_2a_cameras()

    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    # Save metadata JSON for report traceability
    meta = {
        "stage": "2A",
        "baseline_blend": os.path.basename(BASE_BLEND),
        "output_blend": os.path.basename(OUT_BLEND),
        "node_groups": [ng_rock.name, ng_snow.name, ng_ruin.name],
        "materials_created": [
            mat_rock_primary.name, mat_rock_far.name,
            mat_snow_vol.name, mat_snow_road.name, mat_ruin.name,
            mat_rock_bare.name, mat_rock_interface_showcase.name,
        ],
        "assigned_object_count": len(assignments),
        "external_textures_count": 0,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
    }
    with open(META_OUT, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("STAGE_2A_META:", json.dumps(meta))

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
