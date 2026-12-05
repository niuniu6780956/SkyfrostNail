import bpy
import math
from mathutils import Vector, Euler

bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend")

def new_pbr_mat(name, viewport_rgba):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = viewport_rgba
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (800, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (400, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

# ==============================================================================
# 1. MULTI-SCALE CELESTIA MARBLE STONE (Marble veining + AO crevice patina + micro grain)
# ==============================================================================
def build_hero_stone(name, viewport_rgba, base_tint=(0.68, 0.64, 0.56), dark_tint=(0.30, 0.31, 0.30)):
    mat, nt, bsdf, out = new_pbr_mat(name, viewport_rgba)
    bsdf.inputs["Metallic"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")

    # Macro marble veining (Wave distorted by Noise)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs["Scale"].default_value = 0.35
    wave.inputs["Distortion"].default_value = 7.5
    wave.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])

    # Medium stone weathering & pitting
    n_med = nt.nodes.new("ShaderNodeTexNoise")
    n_med.inputs["Scale"].default_value = 1.6
    n_med.inputs["Detail"].default_value = 10.0
    n_med.inputs["Roughness"].default_value = 0.65
    nt.links.new(tc.outputs["Object"], n_med.inputs["Vector"])

    # Fine mineral grain
    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.inputs["Scale"].default_value = 9.0
    n_fine.inputs["Detail"].default_value = 12.0
    n_fine.inputs["Roughness"].default_value = 0.75
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    # Blend marble veins + weathering
    mix_tex = nt.nodes.new("ShaderNodeMix")
    mix_tex.data_type = 'FLOAT'
    mix_tex.inputs["Factor"].default_value = 0.38
    nt.links.new(n_med.outputs["Fac"], mix_tex.inputs["A"])
    nt.links.new(wave.outputs["Fac"], mix_tex.inputs["B"])

    ramp_stone = nt.nodes.new("ShaderNodeValToRGB")
    ramp_stone.color_ramp.elements[0].position = 0.22
    ramp_stone.color_ramp.elements[0].color = (*dark_tint, 1.0)
    e_m = ramp_stone.color_ramp.elements.new(0.55)
    e_m.color = (base_tint[0]*0.82, base_tint[1]*0.82, base_tint[2]*0.82, 1.0)
    ramp_stone.color_ramp.elements[-1].position = 0.85
    ramp_stone.color_ramp.elements[-1].color = (*base_tint, 1.0)
    nt.links.new(mix_tex.outputs["Result"], ramp_stone.inputs["Fac"])

    # Cycles Ambient Occlusion crevice darkening (makes every gold ribbon & carved groove pop!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.45
    nt.links.new(ramp_stone.outputs["Color"], ao.inputs["Color"])

    ao_ramp = nt.nodes.new("ShaderNodeValToRGB")
    ao_ramp.color_ramp.elements[0].position = 0.25
    ao_ramp.color_ramp.elements[0].color = (0.48, 0.50, 0.52, 1.0)
    ao_ramp.color_ramp.elements[1].position = 0.92
    ao_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Fac"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.72
    nt.links.new(ramp_stone.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao_ramp.outputs["Color"], mix_ao.inputs["B"])

    # Subtle cold frost dusting on upward-facing fractured ledges
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
    frost_r = nt.nodes.new("ShaderNodeValToRGB")
    frost_r.color_ramp.elements[0].position = 0.70
    frost_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    frost_r.color_ramp.elements[1].position = 0.90
    frost_r.color_ramp.elements[1].color = (0.42, 0.42, 0.42, 1.0)
    nt.links.new(sep_n.outputs["Z"], frost_r.inputs["Fac"])

    mix_frost = nt.nodes.new("ShaderNodeMix")
    mix_frost.data_type = 'RGBA'
    mix_frost.inputs["B"].default_value = (0.82, 0.89, 0.96, 1.0)
    nt.links.new(frost_r.outputs["Color"], mix_frost.inputs["Factor"])
    nt.links.new(mix_ao.outputs["Result"], mix_frost.inputs["A"])
    nt.links.new(mix_frost.outputs["Result"], bsdf.inputs["Base Color"])

    # Multi-scale roughness breakup (0.52 -> 0.84)
    ramp_r = nt.nodes.new("ShaderNodeValToRGB")
    ramp_r.color_ramp.elements[0].position = 0.22
    ramp_r.color_ramp.elements[0].color = (0.52, 0.52, 0.52, 1.0)
    ramp_r.color_ramp.elements[1].position = 0.82
    ramp_r.color_ramp.elements[1].color = (0.84, 0.84, 0.84, 1.0)
    nt.links.new(n_fine.outputs["Fac"], ramp_r.inputs["Fac"])
    nt.links.new(ramp_r.outputs["Color"], bsdf.inputs["Roughness"])

    # Dual-layer stone bump (macro pitting + fine mineral grain)
    b_macro = nt.nodes.new("ShaderNodeBump")
    b_macro.inputs["Strength"].default_value = 0.16
    b_macro.inputs["Distance"].default_value = 0.04
    nt.links.new(n_med.outputs["Fac"], b_macro.inputs["Height"])

    b_fine = nt.nodes.new("ShaderNodeBump")
    b_fine.inputs["Strength"].default_value = 0.12
    b_fine.inputs["Distance"].default_value = 0.015
    nt.links.new(n_fine.outputs["Fac"], b_fine.inputs["Height"])
    nt.links.new(b_macro.outputs["Normal"], b_fine.inputs["Normal"])
    nt.links.new(b_fine.outputs["Normal"], bsdf.inputs["Normal"])

    return mat

mat_stone_main   = build_hero_stone("M_Celestia_IvoryStone",  (0.76, 0.73, 0.67, 1.0), (0.71, 0.67, 0.58), (0.33, 0.34, 0.33))
mat_stone_collar = build_hero_stone("M_Celestia_CollarStone", (0.64, 0.62, 0.57, 1.0), (0.62, 0.59, 0.53), (0.28, 0.29, 0.29))

# ==============================================================================
# 2. EDGE-WORN ANTIQUE CELESTIA GOLD (Pointiness bright edges + bronze patina)
# ==============================================================================
mat_gold, nt, bsdf, out = new_pbr_mat("M_Celestia_AntiqueGold", (0.82, 0.68, 0.36, 1.0))
bsdf.inputs["Metallic"].default_value = 1.0

tc_g = nt.nodes.new("ShaderNodeTexCoord")
geom_g = nt.nodes.new("ShaderNodeNewGeometry")
n_g = nt.nodes.new("ShaderNodeTexNoise")
n_g.inputs["Scale"].default_value = 5.5
n_g.inputs["Detail"].default_value = 10.0
n_g.inputs["Roughness"].default_value = 0.62
nt.links.new(tc_g.outputs["Object"], n_g.inputs["Vector"])

# Combine noise + pointiness so raised ribbon crests gleam pale gold & crevices oxidize dark bronze
pt_g = nt.nodes.new("ShaderNodeMapRange")
pt_g.clamp = True
pt_g.inputs["From Min"].default_value = 0.47
pt_g.inputs["From Max"].default_value = 0.55
pt_g.inputs["To Min"].default_value = 0.0
pt_g.inputs["To Max"].default_value = 1.0
nt.links.new(geom_g.outputs["Pointiness"], pt_g.inputs["Value"])

mix_g = nt.nodes.new("ShaderNodeMix")
mix_g.data_type = 'FLOAT'
mix_g.inputs["Factor"].default_value = 0.45
nt.links.new(n_g.outputs["Fac"], mix_g.inputs["A"])
nt.links.new(pt_g.outputs["Result"], mix_g.inputs["B"])

ramp_gcol = nt.nodes.new("ShaderNodeValToRGB")
ramp_gcol.color_ramp.elements[0].position = 0.18
ramp_gcol.color_ramp.elements[0].color = (0.42, 0.34, 0.16, 1.0)  # oxidized bronze crevice
e_gm = ramp_gcol.color_ramp.elements.new(0.55)
e_gm.color = (0.76, 0.64, 0.34, 1.0)                              # antique Celestia gold
ramp_gcol.color_ramp.elements[-1].position = 0.88
ramp_gcol.color_ramp.elements[-1].color = (0.92, 0.81, 0.52, 1.0) # worn bright gold highlight
nt.links.new(mix_g.outputs["Result"], ramp_gcol.inputs["Fac"])
nt.links.new(ramp_gcol.outputs["Color"], bsdf.inputs["Base Color"])

ramp_gr = nt.nodes.new("ShaderNodeValToRGB")
ramp_gr.color_ramp.elements[0].position = 0.15
ramp_gr.color_ramp.elements[0].color = (0.44, 0.44, 0.44, 1.0)    # rougher tarnished metal
ramp_gr.color_ramp.elements[1].position = 0.85
ramp_gr.color_ramp.elements[1].color = (0.20, 0.20, 0.20, 1.0)    # polished worn edges
nt.links.new(mix_g.outputs["Result"], ramp_gr.inputs["Fac"])
nt.links.new(ramp_gr.outputs["Color"], bsdf.inputs["Roughness"])

b_g = nt.nodes.new("ShaderNodeBump")
b_g.inputs["Strength"].default_value = 0.08
b_g.inputs["Distance"].default_value = 0.01
nt.links.new(n_g.outputs["Fac"], b_g.inputs["Height"])
nt.links.new(b_g.outputs["Normal"], bsdf.inputs["Normal"])

# ==============================================================================
# 3. MULTI-LAYER FACETED CRYO CRYSTAL (Sapphire depth + internal ice crackle!)
# ==============================================================================
mat_cryo, nt, bsdf, out = new_pbr_mat("M_Cryo_LuminousCrystal", (0.10, 0.62, 1.0, 1.0))
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.08
bsdf.inputs["IOR"].default_value = 1.31
if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 0.90
    bsdf.inputs["Coat Roughness"].default_value = 0.04

tc_cr = nt.nodes.new("ShaderNodeTexCoord")
vor1 = nt.nodes.new("ShaderNodeTexVoronoi")
vor1.feature = 'F1'
vor1.inputs["Scale"].default_value = 2.8
nt.links.new(tc_cr.outputs["Object"], vor1.inputs["Vector"])

vor2 = nt.nodes.new("ShaderNodeTexVoronoi")
vor2.feature = 'DISTANCE_TO_EDGE'
vor2.inputs["Scale"].default_value = 4.2
nt.links.new(tc_cr.outputs["Object"], vor2.inputs["Vector"])

lw = nt.nodes.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.38

# Internal crystal crackle highlights (inverted Distance-to-Edge -> bright ice seams!)
edge_crackle = nt.nodes.new("ShaderNodeMapRange")
edge_crackle.clamp = True
edge_crackle.inputs["From Min"].default_value = 0.0
edge_crackle.inputs["From Max"].default_value = 0.14
edge_crackle.inputs["To Min"].default_value = 0.45
edge_crackle.inputs["To Max"].default_value = 0.0
nt.links.new(vor2.outputs["Distance"], edge_crackle.inputs["Value"])

add1 = nt.nodes.new("ShaderNodeMath")
add1.operation = 'ADD'
mul_v1 = nt.nodes.new("ShaderNodeMath")
mul_v1.operation = 'MULTIPLY'
mul_v1.inputs[1].default_value = 0.38
nt.links.new(vor1.outputs["Distance"], mul_v1.inputs[0])
nt.links.new(lw.outputs["Facing"], add1.inputs[0])
nt.links.new(mul_v1.outputs["Value"], add1.inputs[1])

add2 = nt.nodes.new("ShaderNodeMath")
add2.operation = 'ADD'
nt.links.new(add1.outputs["Value"], add2.inputs[0])
nt.links.new(edge_crackle.outputs["Result"], add2.inputs[1])

ramp_cryo = nt.nodes.new("ShaderNodeValToRGB")
ramp_cryo.color_ramp.elements[0].position = 0.15
ramp_cryo.color_ramp.elements[0].color = (0.004, 0.14, 0.90, 1.0)
e_c2 = ramp_cryo.color_ramp.elements.new(0.55)
e_c2.color = (0.018, 0.46, 1.0, 1.0)
ramp_cryo.color_ramp.elements[-1].position = 0.92
ramp_cryo.color_ramp.elements[-1].color = (0.28, 0.84, 1.0, 1.0)
nt.links.new(add2.outputs["Value"], ramp_cryo.inputs["Fac"])

nt.links.new(ramp_cryo.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(ramp_cryo.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.45

b_cr = nt.nodes.new("ShaderNodeBump")
b_cr.inputs["Strength"].default_value = 0.16
b_cr.inputs["Distance"].default_value = 0.02
nt.links.new(vor2.outputs["Distance"], b_cr.inputs["Height"])
nt.links.new(b_cr.outputs["Normal"], bsdf.inputs["Normal"])

# ==============================================================================
# 4. VIVID GLOWING 3D CRYO ENERGY VEINS (for dual shaft channels & lower cracks!)
# ==============================================================================
mat_vein, nt, bsdf, out = new_pbr_mat("M_Cryo_EnergyVein", (0.16, 0.78, 1.0, 1.0))
bsdf.inputs["Base Color"].default_value = (0.08, 0.68, 1.0, 1.0)
bsdf.inputs["Roughness"].default_value = 0.15
bsdf.inputs["Emission Color"].default_value = (0.03, 0.56, 1.0, 1.0)
bsdf.inputs["Emission Strength"].default_value = 2.6

# Assign materials
mat_map = {
    "SM_Nail_Shaft":            mat_stone_main,
    "SM_Nail_UpperCapital":     mat_stone_main,
    "SM_Nail_CollarRing":       mat_stone_collar,
    "SM_Nail_FiligreeTrim":     mat_gold,
    "SM_Nail_CrystalInlays":    mat_cryo,
    "SM_Nail_BottomCrystalTip": mat_cryo,
    "SM_Nail_BottomShards":     mat_cryo,
    "SM_Nail_CryoVeins":        mat_vein,
}
for name, mat in mat_map.items():
    if name in bpy.data.objects:
        obj = bpy.data.objects[name]
        obj.data.materials.clear()
        obj.data.materials.append(mat)

# ==============================================================================
# ARCTIC DRAGONSPINE SKY & DRAMATIC LIGHTING
# ==============================================================================
world = bpy.context.scene.world or bpy.data.worlds.new("Dragonspine_World")
bpy.context.scene.world = world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 1.15
tc_w = wnt.nodes.new("ShaderNodeTexCoord")
sep_w = wnt.nodes.new("ShaderNodeSeparateXYZ")
wnt.links.new(tc_w.outputs["Generated"], sep_w.inputs["Vector"])
sky_ramp = wnt.nodes.new("ShaderNodeValToRGB")
sky_ramp.color_ramp.elements[0].position = 0.0
sky_ramp.color_ramp.elements[0].color = (0.03, 0.08, 0.15, 1.0)
e1 = sky_ramp.color_ramp.elements.new(0.46)
e1.color = (0.16, 0.34, 0.50, 1.0)
e2 = sky_ramp.color_ramp.elements.new(0.72)
e2.color = (0.06, 0.15, 0.28, 1.0)
sky_ramp.color_ramp.elements[-1].position = 1.0
sky_ramp.color_ramp.elements[-1].color = (0.015, 0.04, 0.10, 1.0)
wnt.links.new(sep_w.outputs["Z"], sky_ramp.inputs["Fac"])
wnt.links.new(sky_ramp.outputs["Color"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

col_rig = bpy.data.collections["Studio_Rig"]
def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SUN':
        ld.angle = math.radians(1.8)
    elif ltype == 'POINT':
        ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

add_light("Key_AlpineSun",  'SUN',   (20, -25, 35), (46, 12, -34), 3.3, (1.0, 0.96, 0.88))
add_light("Rim_ArcticCyan", 'SUN',   (-20, 25, 30), (62, -12, 140), 1.4, (0.35, 0.72, 1.0))
add_light("Fill_ColdSky",   'SUN',   (0, -20, 10),  (78, 0, 15),   0.42, (0.60, 0.78, 1.0))
add_light("Pt_Cryo_Upper",  'POINT', (0, -3.5, 20.0), (0, 0, 0),   400, (0.06, 0.58, 1.0), 1.5)
add_light("Pt_Cryo_Bottom", 'POINT', (0, -2.5, 3.2),  (0, 0, 0),   850, (0.06, 0.65, 1.0), 1.2)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 900
scene.render.resolution_y = 1280
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = 0.08

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == 'VIEW_3D':
            for space in area.spaces:
                if space.type == 'VIEW_3D':
                    space.region_3d.view_perspective = 'CAMERA'
                    space.shading.type = 'SOLID'
                    space.shading.color_type = 'MATERIAL'
                    space.shading.light = 'STUDIO'
                    space.shading.show_cavity = True

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_final.blend")
print("Saved high-detail D:\\Projects\\SkyfrostNail\\skyfrost_nail_final.blend!")
