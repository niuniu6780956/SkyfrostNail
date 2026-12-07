"""
Stage 2A.1 — Rock Material Refactor & Art Direction Calibration (A / B / C Presets)
Baseline: dragonspine_terrain_snow_v16_e.blend (frozen 1.6E geometry, Commit d24a690)
Refers to: Stage 2A (Commit 0fd598d, 76/100 engineering pass, art calibration needed)
Output:   dragonspine_terrain_material_v2a1.blend

Root Causes Fixed vs Stage 2A:
  1. REMOVED ShaderNodeTexWave (BANDS/SAW) and vertical Strata_Stretch compression that caused
     periodic horizontal zebra stripes on all cliffs.
  2. BUILT independent NG_Dragonspine_FarMountain_V2A1 (zero periodic bands, zero sharp Normal.Z
     frost threshold that crossed 322 flat-shaded edges on BG1 causing checkerboard triangles).
  3. CALIBRATED color balance: desaturated blue rock into natural cold/neutral slate-grey +
     warm-neutral winter sunlight (1.00, 0.96, 0.90) vs cold alpine sky shadows (zero blue filter).
  4. POLISHED snow (reduced waxy SSS/glaze, cleaner crisp white lit snow, subtle sastrugi &
     compacted road differentiation, softer non-uniform frost transition on rock shoulders).
  5. POLISHED ancient ruin stone (removed rigid Brick/Voronoi grid; added organic block tonal
     variation, chipped edge wear, weathered grime & restrained ledge snow dust).
  6. SAVED 3 complete switchable material preset sets (Style A / Style B / Style C) in the same
     canyon scene with identical camera, lighting & exposure!

Strict Engineering Constraints:
  - Freeze 1.6E geometry (ZERO vertex/face edits; verify_snow_physics.py stays 19/19 PASS).
  - Freeze Skyfrost Nail & preserve all historical .blend files.
  - Zero external paid/copyrighted assets; 100% self-contained procedural PBR node groups.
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


# ==============================================================================
# TASK 2: NON-PERIODIC DRAGONSPINE ROCK NODE GROUP (ZERO WAVE BANDS / STRIPES!)
# ==============================================================================
def build_ng_rock_v2a1():
    name = "NG_Dragonspine_Rock_V2A1"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Macro_Scale", 'INPUT', 'NodeSocketFloat', 0.032, 0.005, 0.5)
    add_group_socket(ng, "Meso_Scale", 'INPUT', 'NodeSocketFloat', 0.16, 0.02, 2.0)
    add_group_socket(ng, "Color_Dark_Crevice", 'INPUT', 'NodeSocketColor', (0.045, 0.052, 0.068, 1.0))
    add_group_socket(ng, "Color_Mid_Rock", 'INPUT', 'NodeSocketColor', (0.145, 0.150, 0.165, 1.0))
    add_group_socket(ng, "Color_Light_Weathered", 'INPUT', 'NodeSocketColor', (0.245, 0.248, 0.258, 1.0))
    add_group_socket(ng, "Color_Mineral_Warm", 'INPUT', 'NodeSocketColor', (0.215, 0.205, 0.195, 1.0))
    add_group_socket(ng, "Macro_Variation", 'INPUT', 'NodeSocketFloat', 0.45, 0.0, 1.0)
    add_group_socket(ng, "Facet_Contrast", 'INPUT', 'NodeSocketFloat', 0.35, 0.0, 1.0)
    add_group_socket(ng, "Crevice_Depth", 'INPUT', 'NodeSocketFloat', 0.58, 0.0, 1.0)
    add_group_socket(ng, "Crack_Amount", 'INPUT', 'NodeSocketFloat', 0.38, 0.0, 1.0)
    add_group_socket(ng, "Micro_Detail_Weight", 'INPUT', 'NodeSocketFloat', 0.32, 0.0, 1.0)
    add_group_socket(ng, "Frost_Amount", 'INPUT', 'NodeSocketFloat', 0.52, 0.0, 1.0)
    add_group_socket(ng, "Frost_Slope_Min", 'INPUT', 'NodeSocketFloat', 0.62, 0.2, 0.95)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.78, 0.2, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.46, 0.0, 1.5)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1650, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1180, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1450, 320)

    # 1) Non-periodic Macro geological mass patches (broad irregular color blocks, NO stripes!)
    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-1150, 440)
    n_macro.inputs['Detail'].default_value = 3.5
    n_macro.inputs['Roughness'].default_value = 0.55
    n_macro.inputs['Distortion'].default_value = 0.25
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])
    links.new(n_in.outputs["Macro_Scale"], n_macro.inputs['Scale'])

    # 2) Domain-warped Meso irregular rock slabs (mild isotropic-oblique warp, ZERO Wave BANDS!)
    map_oblique = nodes.new('ShaderNodeMapping')
    map_oblique.location = (-1220, 120)
    # Mild 1.35x oblique tilt following cliff dip — NEVER 3.8x horizontal stripes!
    map_oblique.inputs['Rotation'].default_value = (math.radians(18.0), math.radians(26.0), math.radians(22.0))
    map_oblique.inputs['Scale'].default_value = (1.0, 1.15, 1.35)
    links.new(geom.outputs['Position'], map_oblique.inputs['Vector'])

    n_warp = nodes.new('ShaderNodeTexNoise')
    n_warp.location = (-1000, -80)
    n_warp.inputs['Scale'].default_value = 0.09
    n_warp.inputs['Detail'].default_value = 3.0
    n_warp.inputs['Roughness'].default_value = 0.55
    links.new(map_oblique.outputs['Vector'], n_warp.inputs['Vector'])

    mix_warp = nodes.new('ShaderNodeMix')
    mix_warp.data_type = 'VECTOR'
    mix_warp.location = (-800, 100)
    mix_warp.inputs['Factor'].default_value = 0.35
    links.new(map_oblique.outputs['Vector'], mix_warp.inputs['A'])
    links.new(n_warp.outputs['Color'], mix_warp.inputs['B'])

    n_meso = nodes.new('ShaderNodeTexNoise')
    n_meso.location = (-580, 160)
    n_meso.inputs['Detail'].default_value = 5.5
    n_meso.inputs['Roughness'].default_value = 0.56
    n_meso.inputs['Distortion'].default_value = 0.45
    links.new(mix_warp.outputs['Result'], n_meso.inputs['Vector'])
    links.new(n_in.outputs["Meso_Scale"], n_meso.inputs['Scale'])

    # Facet-orientation tonal contrast (different cliff plane angles catch subtly different weathering!)
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-1150, -340)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    # Aspect term: dot(Normal, (0.55, -0.45, 0.70)) -> highlights upward/sunward rock planes cleanly
    dot_aspect = nodes.new('ShaderNodeVectorMath')
    dot_aspect.operation = 'DOT_PRODUCT'
    dot_aspect.location = (-900, 320)
    links.new(geom.outputs['Normal'], dot_aspect.inputs[0])
    dot_aspect.inputs[1].default_value = (0.55, -0.45, 0.70)

    map_aspect = nodes.new('ShaderNodeMapRange')
    map_aspect.clamp = True
    map_aspect.location = (-700, 320)
    map_aspect.inputs['From Min'].default_value = -0.35
    map_aspect.inputs['From Max'].default_value = 0.85
    links.new(dot_aspect.outputs['Value'], map_aspect.inputs['Value'])

    mix_facet_meso = nodes.new('ShaderNodeMix')
    mix_facet_meso.data_type = 'FLOAT'
    mix_facet_meso.location = (-360, 220)
    links.new(n_in.outputs["Facet_Contrast"], mix_facet_meso.inputs['Factor'])
    links.new(n_meso.outputs['Fac'], mix_facet_meso.inputs['A'])
    links.new(map_aspect.outputs['Result'], mix_facet_meso.inputs['B'])

    ramp_slab = nodes.new('ShaderNodeValToRGB')
    ramp_slab.location = (-160, 220)
    set_ramp(ramp_slab.color_ramp, [
        (0.25, (0.0, 0.0, 0.0, 1.0)),
        (0.55, (0.52, 0.52, 0.52, 1.0)),
        (0.82, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(mix_facet_meso.outputs['Result'], ramp_slab.inputs['Fac'])

    # 3) Localized sparse fractures (Voronoi DISTANCE_TO_EDGE strictly masked to sparse fault pockets!)
    n_vor = nodes.new('ShaderNodeTexVoronoi')
    n_vor.feature = 'DISTANCE_TO_EDGE'
    n_vor.location = (-580, -120)
    n_vor.inputs['Scale'].default_value = 0.14
    n_vor.inputs['Randomness'].default_value = 0.96
    links.new(mix_warp.outputs['Result'], n_vor.inputs['Vector'])

    ramp_crk_raw = nodes.new('ShaderNodeValToRGB')
    ramp_crk_raw.location = (-360, -120)
    set_ramp(ramp_crk_raw.color_ramp, [
        (0.0, (0.9, 0.9, 0.9, 1.0)),
        (0.018, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(n_vor.outputs['Distance'], ramp_crk_raw.inputs['Fac'])

    ramp_crk_mask = nodes.new('ShaderNodeValToRGB')
    ramp_crk_mask.location = (-360, -300)
    set_ramp(ramp_crk_mask.color_ramp, [
        (0.54, (0.0, 0.0, 0.0, 1.0)),  # Sparse fault zones ONLY!
        (0.74, (1.0, 1.0, 1.0, 1.0)),
    ])
    links.new(n_macro.outputs['Fac'], ramp_crk_mask.inputs['Fac'])

    mul_crk1 = nodes.new('ShaderNodeMath')
    mul_crk1.operation = 'MULTIPLY'
    mul_crk1.location = (-140, -160)
    links.new(ramp_crk_raw.outputs['Color'], mul_crk1.inputs[0])
    links.new(ramp_crk_mask.outputs['Color'], mul_crk1.inputs[1])

    mul_crk = nodes.new('ShaderNodeMath')
    mul_crk.operation = 'MULTIPLY'
    mul_crk.location = (40, -160)
    links.new(mul_crk1.outputs[0], mul_crk.inputs[0])
    links.new(n_in.outputs["Crack_Amount"], mul_crk.inputs[1])

    # 4) Subtle weathering micro-grain (controllable by Micro_Detail_Weight for Style C painterly!)
    n_micro = nodes.new('ShaderNodeTexNoise')
    n_micro.location = (-580, -440)
    n_micro.inputs['Scale'].default_value = 1.4
    n_micro.inputs['Detail'].default_value = 4.5
    n_micro.inputs['Roughness'].default_value = 0.58
    links.new(mix_warp.outputs['Result'], n_micro.inputs['Vector'])

    # 5) Real Geometry AO (1 sample) & Pointiness
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 2.8
    ao.location = (-580, 480)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-360, 480)
    set_ramp(ramp_ao.color_ramp, [
        (0.24, (1.0, 1.0, 1.0, 1.0)),
        (0.84, (0.0, 0.0, 0.0, 1.0)),
    ])
    links.new(ao.outputs['AO'], ramp_ao.inputs['Fac'])

    ramp_pt = nodes.new('ShaderNodeValToRGB')
    ramp_pt.location = (-580, 680)
    set_ramp(ramp_pt.color_ramp, [
        (0.50, (0.0, 0.0, 0.0, 1.0)),
        (0.58, (0.75, 0.75, 0.75, 1.0)),
    ])
    links.new(geom.outputs['Pointiness'], ramp_pt.inputs['Fac'])

    # --- Color Assembly ---
    mix_slab = nodes.new('ShaderNodeMix')
    mix_slab.data_type = 'RGBA'
    mix_slab.location = (80, 220)
    links.new(ramp_slab.outputs['Color'], mix_slab.inputs['Factor'])
    links.new(n_in.outputs["Color_Mid_Rock"], mix_slab.inputs['A'])
    links.new(n_in.outputs["Color_Light_Weathered"], mix_slab.inputs['B'])

    # Macro warm-grey/mineral rock-mass variation (breaks monochrome blue!)
    mul_mac = nodes.new('ShaderNodeMath')
    mul_mac.operation = 'MULTIPLY'
    mul_mac.location = (80, 400)
    links.new(n_macro.outputs['Fac'], mul_mac.inputs[0])
    links.new(n_in.outputs["Macro_Variation"], mul_mac.inputs[1])

    mix_mac = nodes.new('ShaderNodeMix')
    mix_mac.data_type = 'RGBA'
    mix_mac.location = (260, 240)
    links.new(mul_mac.outputs[0], mix_mac.inputs['Factor'])
    links.new(mix_slab.outputs['Result'], mix_mac.inputs['A'])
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
    mix_crev.location = (460, 220)
    links.new(mul_crev.outputs[0], mix_crev.inputs['Factor'])
    links.new(mix_mac.outputs['Result'], mix_crev.inputs['A'])
    links.new(n_in.outputs["Color_Dark_Crevice"], mix_crev.inputs['B'])

    # Subtle weathered ridge edge lift
    mul_pt = nodes.new('ShaderNodeMath')
    mul_pt.operation = 'MULTIPLY'
    mul_pt.location = (380, 520)
    links.new(ramp_pt.outputs['Color'], mul_pt.inputs[0])
    mul_pt.inputs[1].default_value = 0.22

    mix_pt = nodes.new('ShaderNodeMix')
    mix_pt.data_type = 'RGBA'
    mix_pt.location = (620, 240)
    links.new(mul_pt.outputs[0], mix_pt.inputs['Factor'])
    links.new(mix_crev.outputs['Result'], mix_pt.inputs['A'])
    links.new(n_in.outputs["Color_Light_Weathered"], mix_pt.inputs['B'])

    # --- Localized Frost & Residual Snow Dusting (non-uniform, zero white outline!) ---
    n_frost = nodes.new('ShaderNodeTexNoise')
    n_frost.location = (-360, -640)
    n_frost.inputs['Scale'].default_value = 0.16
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
    mul_f.inputs[1].default_value = 0.42

    add_fs = nodes.new('ShaderNodeMath')
    add_fs.operation = 'ADD'
    add_fs.location = (200, -560)
    links.new(sep_n.outputs['Z'], add_fs.inputs[0])
    links.new(mul_f.outputs[0], add_fs.inputs[1])

    add_fmax = nodes.new('ShaderNodeMath')
    add_fmax.operation = 'ADD'
    add_fmax.location = (200, -720)
    links.new(n_in.outputs["Frost_Slope_Min"], add_fmax.inputs[0])
    add_fmax.inputs[1].default_value = 0.28

    map_frost = nodes.new('ShaderNodeMapRange')
    map_frost.clamp = True
    map_frost.location = (380, -600)
    links.new(add_fs.outputs[0], map_frost.inputs['Value'])
    links.new(n_in.outputs["Frost_Slope_Min"], map_frost.inputs['From Min'])
    links.new(add_fmax.outputs[0], map_frost.inputs['From Max'])

    # Subtract crevice occlusion so fractures stay visible through frost!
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
    mix_frost.location = (780, 220)
    links.new(mul_famt.outputs[0], mix_frost.inputs['Factor'])
    links.new(mix_pt.outputs['Result'], mix_frost.inputs['A'])
    mix_frost.inputs['B'].default_value = (0.72, 0.77, 0.84, 1.0)  # Clean natural pale frost

    # --- Roughness Breakup (fractured vs weathered faces) ---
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
    mix_rf.inputs['B'].default_value = 0.60

    # --- Bump (Meso rock planes + sparse cracks + controllable micro-weathering) ---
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
    links.new(ramp_slab.outputs['Color'], h1.inputs[2])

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
    bsdf.location = (960, 80)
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
    add_group_socket(ng, "Color_Far_Snow", 'INPUT', 'NodeSocketColor', (0.76, 0.80, 0.86, 1.0))
    add_group_socket(ng, "Snow_Coverage", 'INPUT', 'NodeSocketFloat', 0.45, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.84, 0.3, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.18, 0.0, 1.0)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1200, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (860, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1000, 260)

    # Broad non-periodic alpine rock-mass shading (ZERO Wave BANDS, ZERO fine grid!)
    n_broad = nodes.new('ShaderNodeTexNoise')
    n_broad.location = (-740, 260)
    n_broad.inputs['Scale'].default_value = 0.016
    n_broad.inputs['Detail'].default_value = 3.0
    n_broad.inputs['Roughness'].default_value = 0.52
    links.new(geom.outputs['Position'], n_broad.inputs['Vector'])

    n_soft = nodes.new('ShaderNodeTexNoise')
    n_soft.location = (-740, 20)
    n_soft.inputs['Scale'].default_value = 0.045
    n_soft.inputs['Detail'].default_value = 3.5
    n_soft.inputs['Roughness'].default_value = 0.50
    links.new(geom.outputs['Position'], n_soft.inputs['Vector'])

    mix_rock = nodes.new('ShaderNodeMix')
    mix_rock.data_type = 'RGBA'
    mix_rock.location = (-280, 220)
    links.new(n_broad.outputs['Fac'], mix_rock.inputs['Factor'])
    links.new(n_in.outputs["Color_Shadow_Rock"], mix_rock.inputs['A'])
    links.new(n_in.outputs["Color_Lit_Rock"], mix_rock.inputs['B'])

    # Gentle, wide-range alpine snow cover driven by height + broad wind noise (NO hard per-triangle Normal.Z checkerboard!)
    sep_p = nodes.new('ShaderNodeSeparateXYZ')
    sep_p.location = (-740, -240)
    links.new(geom.outputs['Position'], sep_p.inputs['Vector'])

    map_z = nodes.new('ShaderNodeMapRange')
    map_z.clamp = True
    map_z.location = (-520, -240)
    map_z.inputs['From Min'].default_value = 12.0
    map_z.inputs['From Max'].default_value = 54.0
    links.new(sep_p.outputs['Z'], map_z.inputs['Value'])

    # Soft wide slope bias (0.30 -> 0.92 so adjacent triangles NEVER pop into checkerboard!)
    sep_n = nodes.new('ShaderNodeSeparateXYZ')
    sep_n.location = (-740, -440)
    links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])

    map_n = nodes.new('ShaderNodeMapRange')
    map_n.clamp = True
    map_n.location = (-520, -440)
    map_n.inputs['From Min'].default_value = 0.30
    map_n.inputs['From Max'].default_value = 0.92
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
    bump.inputs['Distance'].default_value = 0.30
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
    add_group_socket(ng, "Color_Compacted", 'INPUT', 'NodeSocketColor', (0.66, 0.71, 0.77, 1.0))
    add_group_socket(ng, "Compacted_Factor", 'INPUT', 'NodeSocketFloat', 0.0, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.62, 0.2, 0.95)
    add_group_socket(ng, "Ice_Glaze_Amount", 'INPUT', 'NodeSocketFloat', 0.08, 0.0, 0.5)
    add_group_socket(ng, "SSS_Weight", 'INPUT', 'NodeSocketFloat', 0.14, 0.0, 0.6)
    add_group_socket(ng, "SSS_Scale", 'INPUT', 'NodeSocketFloat', 0.06, 0.01, 0.3)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.26, 0.0, 1.0)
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

    # Subtle wind-sculpted snow ripples (sastrugi)
    n_sastrugi = nodes.new('ShaderNodeTexNoise')
    n_sastrugi.location = (-580, 180)
    n_sastrugi.inputs['Scale'].default_value = 1.6
    n_sastrugi.inputs['Detail'].default_value = 4.5
    n_sastrugi.inputs['Roughness'].default_value = 0.50
    n_sastrugi.inputs['Distortion'].default_value = 0.22
    links.new(map_wind.outputs['Vector'], n_sastrugi.inputs['Vector'])

    # Fine clean micro-snow sparkle/roughness variation (never sandy!)
    n_grain = nodes.new('ShaderNodeTexNoise')
    n_grain.location = (-580, -40)
    n_grain.inputs['Scale'].default_value = 12.0
    n_grain.inputs['Detail'].default_value = 3.0
    links.new(geom.outputs['Position'], n_grain.inputs['Vector'])

    # Macro compacted-snow / wind-scoured breakup
    n_macro = nodes.new('ShaderNodeTexNoise')
    n_macro.location = (-580, -260)
    n_macro.inputs['Scale'].default_value = 0.055
    n_macro.inputs['Detail'].default_value = 3.0
    links.new(geom.outputs['Position'], n_macro.inputs['Vector'])

    # Subtle cool trough variation in wind ripples
    ramp_tr = nodes.new('ShaderNodeValToRGB')
    ramp_tr.location = (-300, 380)
    set_ramp(ramp_tr.color_ramp, [
        (0.24, (0.20, 0.20, 0.20, 1.0)),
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

    # Roughness: clean snow 0.50-0.74, compacted path slightly smoother 0.42-0.56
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

    # Restrained ice glaze only on wind crests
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

    # Subtle wind-ripple + micro-crystal bump
    h_mix = nodes.new('ShaderNodeMath')
    h_mix.operation = 'MULTIPLY_ADD'
    h_mix.location = (140, -400)
    links.new(n_grain.outputs['Fac'], h_mix.inputs[0])
    h_mix.inputs[1].default_value = 0.12
    links.new(n_sastrugi.outputs['Fac'], h_mix.inputs[2])

    bump = nodes.new('ShaderNodeBump')
    bump.location = (380, -380)
    bump.inputs['Distance'].default_value = 0.07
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
# TASK 6: WEATHERED ANCIENT RUIN STONE (NO RIGID BRICK / VORONOI GRID!)
# ==============================================================================
def build_ng_ruin_v2a1():
    name = "NG_Dragonspine_RuinStone_V2A1"
    if name in bpy.data.node_groups:
        bpy.data.node_groups.remove(bpy.data.node_groups[name])
    ng = bpy.data.node_groups.new(name, 'ShaderNodeTree')
    nodes = ng.nodes
    links = ng.links

    add_group_socket(ng, "Color_Stone_Dark", 'INPUT', 'NodeSocketColor', (0.042, 0.048, 0.062, 1.0))
    add_group_socket(ng, "Color_Stone_Mid", 'INPUT', 'NodeSocketColor', (0.095, 0.104, 0.122, 1.0))
    add_group_socket(ng, "Color_Stone_WarmWear", 'INPUT', 'NodeSocketColor', (0.145, 0.142, 0.140, 1.0))
    add_group_socket(ng, "Color_Edge_Wear", 'INPUT', 'NodeSocketColor', (0.220, 0.232, 0.258, 1.0))
    add_group_socket(ng, "Weathering_Var", 'INPUT', 'NodeSocketFloat', 0.55, 0.0, 1.0)
    add_group_socket(ng, "Wear_Strength", 'INPUT', 'NodeSocketFloat', 0.62, 0.0, 1.0)
    add_group_socket(ng, "Snow_Dust_Amount", 'INPUT', 'NodeSocketFloat', 0.48, 0.0, 1.0)
    add_group_socket(ng, "Roughness_Base", 'INPUT', 'NodeSocketFloat', 0.80, 0.3, 1.0)
    add_group_socket(ng, "Bump_Strength", 'INPUT', 'NodeSocketFloat', 0.42, 0.0, 1.2)
    add_group_socket(ng, "BSDF", 'OUTPUT', 'NodeSocketShader')

    n_in = nodes.new('NodeGroupInput')
    n_in.location = (-1450, 0)
    n_out = nodes.new('NodeGroupOutput')
    n_out.location = (1000, 0)

    geom = nodes.new('ShaderNodeNewGeometry')
    geom.location = (-1250, 300)

    # Organic weathered stone tonal variation (replaces rigid brick grid!)
    n_block = nodes.new('ShaderNodeTexNoise')
    n_block.location = (-900, 220)
    n_block.inputs['Scale'].default_value = 0.72
    n_block.inputs['Detail'].default_value = 5.0
    n_block.inputs['Roughness'].default_value = 0.62
    n_block.inputs['Distortion'].default_value = 0.35
    links.new(geom.outputs['Position'], n_block.inputs['Vector'])

    # Vertical water/frost weathering streaks along pier shafts
    map_strk = nodes.new('ShaderNodeMapping')
    map_strk.location = (-1040, -60)
    map_strk.inputs['Scale'].default_value = (1.8, 1.8, 0.35)
    links.new(geom.outputs['Position'], map_strk.inputs['Vector'])

    n_streak = nodes.new('ShaderNodeTexNoise')
    n_streak.location = (-820, -60)
    n_streak.inputs['Scale'].default_value = 1.4
    n_streak.inputs['Detail'].default_value = 6.0
    n_streak.inputs['Roughness'].default_value = 0.65
    links.new(map_strk.outputs['Vector'], n_streak.inputs['Vector'])

    # Fine carved stone grain
    n_grain = nodes.new('ShaderNodeTexNoise')
    n_grain.location = (-820, -300)
    n_grain.inputs['Scale'].default_value = 5.5
    n_grain.inputs['Detail'].default_value = 5.0
    n_grain.inputs['Roughness'].default_value = 0.60
    links.new(geom.outputs['Position'], n_grain.inputs['Vector'])

    # Real Geometry AO (crevices/grooves) & Pointiness (chipped/worn stone corners)
    ao = nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 1
    ao.inputs['Distance'].default_value = 1.6
    ao.location = (-600, 440)

    ramp_ao = nodes.new('ShaderNodeValToRGB')
    ramp_ao.location = (-360, 440)
    set_ramp(ramp_ao.color_ramp, [
        (0.25, (0.90, 0.90, 0.90, 1.0)),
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

    # Base mid stone mixed with subtle warm weathered stone patches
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

    # Darken crevices (AO + subtle vertical grime streaks)
    mul_strk = nodes.new('ShaderNodeMath')
    mul_strk.operation = 'MULTIPLY'
    mul_strk.location = (-360, -40)
    links.new(n_streak.outputs['Fac'], mul_strk.inputs[0])
    mul_strk.inputs[1].default_value = 0.42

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

    # Chipped edge wear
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

    # Restrained snow dust strictly on upward-facing horizontal moldings (Normal.Z > 0.76)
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
    mix_snow.inputs['B'].default_value = (0.76, 0.81, 0.87, 1.0)

    # Roughness breakup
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

    # Organic weathered stone bump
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
    mat.use_fake_user = True  # Preserve all A / B / C presets inside .blend!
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
    """Switches the entire canyon scene to Style_A, Style_B, or Style_C cleanly."""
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


# ==============================================================================
# TASK 4: CALIBRATED LIGHTING (WARM-NEUTRAL SUN + COLD ALPINE SKY, ZERO BLUE FILTER!)
# ==============================================================================
def setup_calibrated_lighting(scene):
    col_light = get_or_create_collection("10_Stage2A1_Lighting")
    for obj in list(bpy.data.objects):
        if obj.type == 'LIGHT':
            bpy.data.objects.remove(obj, do_unlink=True)

    # Natural high-alpine sky: pale neutral-blue horizon -> crisp cold alpine zenith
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
        (0.00, (0.45, 0.50, 0.58, 1.0)),   # Neutral-cool ground bounce
        (0.46, (0.64, 0.72, 0.82, 1.0)),   # Pale clear alpine horizon
        (0.70, (0.44, 0.56, 0.74, 1.0)),   # Restrained cold alpine mid-sky
        (1.00, (0.30, 0.44, 0.65, 1.0)),   # Clean cold zenith (gives natural blue shadows!)
    ])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.location = (-80, 0)
    bg.inputs['Strength'].default_value = 0.88
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])

    wout = nt.nodes.new('ShaderNodeOutputWorld')
    wout.location = (180, 0)
    nt.links.new(bg.outputs['Background'], wout.inputs['Surface'])

    # Warm-neutral winter directional sun (creates natural warm-lit vs cool-shadow contrast!)
    sun_data = bpy.data.lights.new("SUN_Alpine_Key_V2A1", type='SUN')
    sun_data.energy = 3.15
    sun_data.color = (1.00, 0.96, 0.90)
    sun_data.angle = math.radians(6.5)
    sun_obj = bpy.data.objects.new("SUN_Alpine_Key_V2A1", sun_data)
    sun_obj.rotation_euler = Euler((math.radians(58.0), math.radians(14.0), math.radians(-50.0)), 'XYZ')
    link_obj(sun_obj, col_light)

    # Gentle, desaturated alpine aerial perspective (Mist pass capped at 0.26 — NEVER thick fog!)
    scene.view_layers[0].use_pass_mist = True
    world.mist_settings.use_mist = True
    world.mist_settings.start = 78.0
    world.mist_settings.depth = 400.0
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
    mul_mist.inputs[1].default_value = 0.26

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

    # Keep CAM_Panorama, CAM_RefMatch & CAM_FarRidge from 1.6E untouched for exact before/after!
    add_cam("CAM_Rock_Material", loc=(6.0, 32.0, 22.0), target=(-26.0, 56.0, 26.0), lens=38.0)
    add_cam("CAM_Snow_Material", loc=(-4.0, 12.0, 18.2), target=(10.0, 48.0, 13.5), lens=36.0)
    add_cam("CAM_SnowRock_Interface", loc=(3.5, 44.0, 21.5), target=(14.5, 84.0, 14.5), lens=38.0)
    add_cam("CAM_Ruin_Material", loc=(7.5, 11.5, 19.6), target=(-3.5, 24.8, 17.6), lens=30.0)


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # Build 4 rebuilt reusable node groups
    ng_rock = build_ng_rock_v2a1()
    ng_far = build_ng_far_mountain_v2a1()
    ng_snow = build_ng_snow_v2a1()
    ng_ruin = build_ng_ruin_v2a1()

    # ==========================================================================
    # TASK 7: THREE SWITCHABLE MATERIAL STYLE PRESETS (STYLE A / STYLE B / STYLE C)
    # ==========================================================================
    presets = {
        "StyleA": {
            "desc": "冷灰蓝风格化岩石，低饱和度，强调结构 (Cold grey-blue stylized rock, low saturation, structural)",
            "rock": {
                "Macro_Scale": 0.034, "Meso_Scale": 0.16,
                "Color_Dark_Crevice": (0.042, 0.052, 0.072, 1.0),
                "Color_Mid_Rock": (0.118, 0.135, 0.172, 1.0),
                "Color_Light_Weathered": (0.210, 0.232, 0.272, 1.0),
                "Color_Mineral_Warm": (0.172, 0.178, 0.198, 1.0),
                "Macro_Variation": 0.36, "Facet_Contrast": 0.44,
                "Crevice_Depth": 0.66, "Crack_Amount": 0.42, "Micro_Detail_Weight": 0.34,
                "Frost_Amount": 0.54, "Frost_Slope_Min": 0.62, "Roughness_Base": 0.76, "Bump_Strength": 0.54,
            },
            "far": {
                "Color_Shadow_Rock": (0.095, 0.115, 0.155, 1.0),
                "Color_Lit_Rock": (0.205, 0.228, 0.268, 1.0),
                "Color_Far_Snow": (0.78, 0.82, 0.88, 1.0),
                "Snow_Coverage": 0.46, "Roughness_Base": 0.84, "Bump_Strength": 0.18,
            },
            "snow": {
                "Color_Lit_Snow": (0.84, 0.88, 0.93, 1.0),
                "Color_Trough_Tint": (0.62, 0.72, 0.84, 1.0),
                "Color_Compacted": (0.64, 0.71, 0.79, 1.0),
                "Compacted_Factor": 0.0, "Roughness_Base": 0.62, "Ice_Glaze_Amount": 0.09,
                "SSS_Weight": 0.15, "SSS_Scale": 0.06, "Bump_Strength": 0.26,
            },
            "road": {
                "Color_Lit_Snow": (0.83, 0.87, 0.92, 1.0),
                "Color_Trough_Tint": (0.60, 0.69, 0.80, 1.0),
                "Color_Compacted": (0.58, 0.64, 0.72, 1.0),
                "Compacted_Factor": 0.62, "Roughness_Base": 0.52, "Ice_Glaze_Amount": 0.11,
                "SSS_Weight": 0.12, "SSS_Scale": 0.05, "Bump_Strength": 0.22,
            },
            "ruin": {
                "Color_Stone_Dark": (0.036, 0.044, 0.058, 1.0),
                "Color_Stone_Mid": (0.082, 0.094, 0.115, 1.0),
                "Color_Stone_WarmWear": (0.125, 0.130, 0.138, 1.0),
                "Color_Edge_Wear": (0.200, 0.218, 0.248, 1.0),
                "Weathering_Var": 0.52, "Wear_Strength": 0.62, "Snow_Dust_Amount": 0.50,
                "Roughness_Base": 0.78, "Bump_Strength": 0.44,
            },
        },
        "StyleB": {
            "desc": "中性岩灰与冷蓝阴影结合，强调自然冷暖变化 (Neutral stone-grey + cold alpine shadows, natural warm/cool)",
            "rock": {
                "Macro_Scale": 0.030, "Meso_Scale": 0.15,
                "Color_Dark_Crevice": (0.048, 0.052, 0.062, 1.0),
                "Color_Mid_Rock": (0.148, 0.150, 0.158, 1.0),
                "Color_Light_Weathered": (0.252, 0.250, 0.252, 1.0),
                "Color_Mineral_Warm": (0.232, 0.214, 0.196, 1.0),
                "Macro_Variation": 0.48, "Facet_Contrast": 0.36,
                "Crevice_Depth": 0.58, "Crack_Amount": 0.36, "Micro_Detail_Weight": 0.34,
                "Frost_Amount": 0.50, "Frost_Slope_Min": 0.63, "Roughness_Base": 0.80, "Bump_Strength": 0.46,
            },
            "far": {
                "Color_Shadow_Rock": (0.112, 0.120, 0.138, 1.0),
                "Color_Lit_Rock": (0.235, 0.238, 0.248, 1.0),
                "Color_Far_Snow": (0.80, 0.83, 0.87, 1.0),
                "Snow_Coverage": 0.44, "Roughness_Base": 0.85, "Bump_Strength": 0.16,
            },
            "snow": {
                "Color_Lit_Snow": (0.86, 0.88, 0.91, 1.0),
                "Color_Trough_Tint": (0.66, 0.73, 0.82, 1.0),
                "Color_Compacted": (0.68, 0.72, 0.77, 1.0),
                "Compacted_Factor": 0.0, "Roughness_Base": 0.62, "Ice_Glaze_Amount": 0.07,
                "SSS_Weight": 0.13, "SSS_Scale": 0.06, "Bump_Strength": 0.26,
            },
            "road": {
                "Color_Lit_Snow": (0.85, 0.87, 0.90, 1.0),
                "Color_Trough_Tint": (0.64, 0.70, 0.78, 1.0),
                "Color_Compacted": (0.60, 0.62, 0.66, 1.0),
                "Compacted_Factor": 0.66, "Roughness_Base": 0.52, "Ice_Glaze_Amount": 0.09,
                "SSS_Weight": 0.10, "SSS_Scale": 0.05, "Bump_Strength": 0.22,
            },
            "ruin": {
                "Color_Stone_Dark": (0.042, 0.045, 0.054, 1.0),
                "Color_Stone_Mid": (0.096, 0.098, 0.106, 1.0),
                "Color_Stone_WarmWear": (0.158, 0.148, 0.136, 1.0),
                "Color_Edge_Wear": (0.232, 0.230, 0.234, 1.0),
                "Weathering_Var": 0.58, "Wear_Strength": 0.62, "Snow_Dust_Amount": 0.46,
                "Roughness_Base": 0.80, "Bump_Strength": 0.42,
            },
        },
        "StyleC": {
            "desc": "偏游戏手绘质感，强化大色块与清晰岩面，弱化程序化细节 (Game hand-painted stylized, broad clean tonal planes)",
            "rock": {
                "Macro_Scale": 0.022, "Meso_Scale": 0.085,
                "Color_Dark_Crevice": (0.052, 0.060, 0.082, 1.0),
                "Color_Mid_Rock": (0.138, 0.152, 0.184, 1.0),
                "Color_Light_Weathered": (0.245, 0.262, 0.295, 1.0),
                "Color_Mineral_Warm": (0.205, 0.200, 0.212, 1.0),
                "Macro_Variation": 0.56, "Facet_Contrast": 0.62,
                "Crevice_Depth": 0.46, "Crack_Amount": 0.16, "Micro_Detail_Weight": 0.14,
                "Frost_Amount": 0.58, "Frost_Slope_Min": 0.60, "Roughness_Base": 0.82, "Bump_Strength": 0.24,
            },
            "far": {
                "Color_Shadow_Rock": (0.115, 0.132, 0.168, 1.0),
                "Color_Lit_Rock": (0.235, 0.252, 0.285, 1.0),
                "Color_Far_Snow": (0.80, 0.84, 0.89, 1.0),
                "Snow_Coverage": 0.48, "Roughness_Base": 0.86, "Bump_Strength": 0.10,
            },
            "snow": {
                "Color_Lit_Snow": (0.86, 0.89, 0.93, 1.0),
                "Color_Trough_Tint": (0.65, 0.74, 0.85, 1.0),
                "Color_Compacted": (0.68, 0.74, 0.82, 1.0),
                "Compacted_Factor": 0.0, "Roughness_Base": 0.66, "Ice_Glaze_Amount": 0.05,
                "SSS_Weight": 0.16, "SSS_Scale": 0.07, "Bump_Strength": 0.16,
            },
            "road": {
                "Color_Lit_Snow": (0.85, 0.88, 0.92, 1.0),
                "Color_Trough_Tint": (0.64, 0.72, 0.82, 1.0),
                "Color_Compacted": (0.64, 0.68, 0.74, 1.0),
                "Compacted_Factor": 0.58, "Roughness_Base": 0.58, "Ice_Glaze_Amount": 0.06,
                "SSS_Weight": 0.14, "SSS_Scale": 0.06, "Bump_Strength": 0.14,
            },
            "ruin": {
                "Color_Stone_Dark": (0.044, 0.052, 0.068, 1.0),
                "Color_Stone_Mid": (0.098, 0.108, 0.128, 1.0),
                "Color_Stone_WarmWear": (0.148, 0.150, 0.158, 1.0),
                "Color_Edge_Wear": (0.235, 0.248, 0.272, 1.0),
                "Weathering_Var": 0.48, "Wear_Strength": 0.58, "Snow_Dust_Amount": 0.52,
                "Roughness_Base": 0.82, "Bump_Strength": 0.26,
            },
        },
    }

    for tag, cfg in presets.items():
        make_mat_preset(f"MAT_{tag}_Rock_Primary", ng_rock, cfg["rock"], (0.34, 0.36, 0.40, 1.0))
        make_mat_preset(f"MAT_{tag}_Rock_Far", ng_far, cfg["far"], (0.42, 0.45, 0.50, 1.0))
        make_mat_preset(f"MAT_{tag}_Snow_Volumetric", ng_snow, cfg["snow"], (0.86, 0.88, 0.92, 1.0))
        make_mat_preset(f"MAT_{tag}_Snow_ValleyRoad", ng_snow, cfg["road"], (0.78, 0.81, 0.85, 1.0))
        make_mat_preset(f"MAT_{tag}_Ruin_Ancient", ng_ruin, cfg["ruin"], (0.24, 0.26, 0.30, 1.0))

    # Activate StyleB as default saved state (all 3 presets preserved via use_fake_user=True!)
    apply_style_preset("StyleB")

    # Calibrated high-alpine lighting & gentle mist
    setup_calibrated_lighting(scene)
    add_stage_2a1_cameras()
    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    meta = {
        "stage": "2A.1",
        "baseline_blend": os.path.basename(BASE_BLEND),
        "output_blend": os.path.basename(OUT_BLEND),
        "node_groups": [ng_rock.name, ng_far.name, ng_snow.name, ng_ruin.name],
        "presets_saved": list(presets.keys()),
        "default_active_preset": "StyleB",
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
