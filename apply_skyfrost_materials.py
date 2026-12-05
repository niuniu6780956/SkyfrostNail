import bpy
import math
from mathutils import Vector, Euler

# Load the approved V7 white model so we keep whitemodel.blend untouched!
bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_whitemodel.blend")

def new_pbr_mat(name, viewport_rgba):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = viewport_rgba
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (320, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

# ==============================================================================
# 1. CELESTIA ANCIENT IVORY-LIMESTONE (Capital & Collar)
#    Warm pale ivory-stone with cool alpine weathering, subtle stone grain bump
# ==============================================================================
def build_stone_material(name, add_cryo_veins=False):
    mat, nt, bsdf, out = new_pbr_mat(name, (0.76, 0.74, 0.69, 1.0))
    bsdf.inputs["Metallic"].default_value = 0.0

    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 100)

    # Macro weathering noise
    n_macro = nt.nodes.new("ShaderNodeTexNoise")
    n_macro.location = (-660, 220)
    n_macro.inputs["Scale"].default_value = 0.45
    n_macro.inputs["Detail"].default_value = 8.0
    n_macro.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], n_macro.inputs["Vector"])

    # Fine mineral grain noise
    n_fine = nt.nodes.new("ShaderNodeTexNoise")
    n_fine.location = (-660, -40)
    n_fine.inputs["Scale"].default_value = 4.5
    n_fine.inputs["Detail"].default_value = 10.0
    n_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(tc.outputs["Object"], n_fine.inputs["Vector"])

    # Base color ramp: warm Celestia ancient limestone (contrasts beautifully with blue cryo crystals!)
    ramp_col = nt.nodes.new("ShaderNodeValToRGB")
    ramp_col.location = (-340, 260)
    ramp_col.color_ramp.elements[0].position = 0.22
    ramp_col.color_ramp.elements[0].color = (0.34, 0.34, 0.32, 1.0)
    e_mid = ramp_col.color_ramp.elements.new(0.55)
    e_mid.color = (0.56, 0.52, 0.45, 1.0)
    ramp_col.color_ramp.elements[-1].position = 0.86
    ramp_col.color_ramp.elements[-1].color = (0.70, 0.66, 0.57, 1.0)
    nt.links.new(n_macro.outputs["Fac"], ramp_col.inputs["Fac"])

    # Subtle frost/snow dusting on upward-facing surfaces (top broken rim & collar top!)
    geom = nt.nodes.new("ShaderNodeNewGeometry")
    geom.location = (-660, 480)
    sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep_n.location = (-440, 480)
    nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

    frost_ramp = nt.nodes.new("ShaderNodeValToRGB")
    frost_ramp.location = (-220, 480)
    frost_ramp.color_ramp.elements[0].position = 0.68
    frost_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    frost_ramp.color_ramp.elements[1].position = 0.88
    frost_ramp.color_ramp.elements[1].color = (0.45, 0.45, 0.45, 1.0)
    nt.links.new(sep_n.outputs["Z"], frost_ramp.inputs["Fac"])

    mix_frost = nt.nodes.new("ShaderNodeMix")
    mix_frost.data_type = 'RGBA'
    mix_frost.location = (40, 280)
    mix_frost.inputs["B"].default_value = (0.80, 0.88, 0.96, 1.0)
    nt.links.new(frost_ramp.outputs["Color"], mix_frost.inputs["Factor"])
    nt.links.new(ramp_col.outputs["Color"], mix_frost.inputs["A"])
    nt.links.new(mix_frost.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness breakup (0.56 -> 0.84)
    ramp_r = nt.nodes.new("ShaderNodeValToRGB")
    ramp_r.location = (-220, 40)
    ramp_r.color_ramp.elements[0].position = 0.2
    ramp_r.color_ramp.elements[0].color = (0.56, 0.56, 0.56, 1.0)
    ramp_r.color_ramp.elements[1].position = 0.8
    ramp_r.color_ramp.elements[1].color = (0.84, 0.84, 0.84, 1.0)
    nt.links.new(n_fine.outputs["Fac"], ramp_r.inputs["Fac"])
    nt.links.new(ramp_r.outputs["Color"], bsdf.inputs["Roughness"])

    # Stone surface bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (40, -140)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.03
    nt.links.new(n_fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    # Glowing cryo-blue energy veins inside the recessed shaft grooves & lower cracks!
    if add_cryo_veins:
        pt_ramp = nt.nodes.new("ShaderNodeValToRGB")
        pt_ramp.location = (-340, -320)
        pt_ramp.color_ramp.elements[0].position = 0.470
        pt_ramp.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)
        pt_ramp.color_ramp.elements[1].position = 0.496
        pt_ramp.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(geom.outputs["Pointiness"], pt_ramp.inputs["Fac"])

        sep_pos = nt.nodes.new("ShaderNodeSeparateXYZ")
        sep_pos.location = (-560, -520)
        nt.links.new(geom.outputs["Position"], sep_pos.inputs["Vector"])

        z_mask = nt.nodes.new("ShaderNodeMapRange")
        z_mask.location = (-340, -520)
        z_mask.clamp = True
        z_mask.inputs["From Min"].default_value = 14.3
        z_mask.inputs["From Max"].default_value = 15.3
        z_mask.inputs["To Min"].default_value = 1.0
        z_mask.inputs["To Max"].default_value = 0.0
        nt.links.new(sep_pos.outputs["Z"], z_mask.inputs["Value"])

        mul_vein = nt.nodes.new("ShaderNodeMath")
        mul_vein.operation = 'MULTIPLY'
        mul_vein.location = (-100, -380)
        nt.links.new(pt_ramp.outputs["Color"], mul_vein.inputs[0])
        nt.links.new(z_mask.outputs["Result"], mul_vein.inputs[1])

        em_strength = nt.nodes.new("ShaderNodeMath")
        em_strength.operation = 'MULTIPLY'
        em_strength.location = (100, -380)
        em_strength.inputs[1].default_value = 2.4
        nt.links.new(mul_vein.outputs["Value"], em_strength.inputs[0])

        bsdf.inputs["Emission Color"].default_value = (0.015, 0.42, 1.0, 1.0)
        nt.links.new(em_strength.outputs["Value"], bsdf.inputs["Emission Strength"])

    return mat

mat_stone_cap   = build_stone_material("M_Celestia_IvoryStone", add_cryo_veins=False)
mat_stone_shaft = build_stone_material("M_Celestia_ShaftStone", add_cryo_veins=True)

# Collar stone: slightly darker warm-grey architectural stone matching zoom_full_nail.png
mat_collar, nt, bsdf, out = new_pbr_mat("M_Celestia_CollarStone", (0.64, 0.62, 0.58, 1.0))
bsdf.inputs["Metallic"].default_value = 0.0
tc_c = nt.nodes.new("ShaderNodeTexCoord")
n_c = nt.nodes.new("ShaderNodeTexNoise")
n_c.inputs["Scale"].default_value = 1.8
n_c.inputs["Detail"].default_value = 8.0
nt.links.new(tc_c.outputs["Object"], n_c.inputs["Vector"])
r_c = nt.nodes.new("ShaderNodeValToRGB")
r_c.color_ramp.elements[0].position = 0.25
r_c.color_ramp.elements[0].color = (0.40, 0.40, 0.39, 1.0)
r_c.color_ramp.elements[1].position = 0.80
r_c.color_ramp.elements[1].color = (0.62, 0.60, 0.55, 1.0)
nt.links.new(n_c.outputs["Fac"], r_c.inputs["Fac"])
nt.links.new(r_c.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.64
b_c = nt.nodes.new("ShaderNodeBump")
b_c.inputs["Strength"].default_value = 0.14
nt.links.new(n_c.outputs["Fac"], b_c.inputs["Height"])
nt.links.new(b_c.outputs["Normal"], bsdf.inputs["Normal"])

# ==============================================================================
# 2. CELESTIA ANTIQUE PALE GOLD FILIGREE TRIM (Metallic = 1.0, weathered gold)
# ==============================================================================
mat_gold, nt, bsdf, out = new_pbr_mat("M_Celestia_AntiqueGold", (0.80, 0.67, 0.36, 1.0))
bsdf.inputs["Metallic"].default_value = 1.0

tc_g = nt.nodes.new("ShaderNodeTexCoord")
n_g = nt.nodes.new("ShaderNodeTexNoise")
n_g.inputs["Scale"].default_value = 3.5
n_g.inputs["Detail"].default_value = 8.0
n_g.inputs["Roughness"].default_value = 0.6
nt.links.new(tc_g.outputs["Object"], n_g.inputs["Vector"])

ramp_gcol = nt.nodes.new("ShaderNodeValToRGB")
ramp_gcol.color_ramp.elements[0].position = 0.22
ramp_gcol.color_ramp.elements[0].color = (0.50, 0.40, 0.20, 1.0)  # tarnished bronze-gold
ramp_gcol.color_ramp.elements[1].position = 0.78
ramp_gcol.color_ramp.elements[1].color = (0.84, 0.72, 0.42, 1.0)  # pale Celestia gold
nt.links.new(n_g.outputs["Fac"], ramp_gcol.inputs["Fac"])
nt.links.new(ramp_gcol.outputs["Color"], bsdf.inputs["Base Color"])

ramp_gr = nt.nodes.new("ShaderNodeValToRGB")
ramp_gr.color_ramp.elements[0].position = 0.2
ramp_gr.color_ramp.elements[0].color = (0.24, 0.24, 0.24, 1.0)
ramp_gr.color_ramp.elements[1].position = 0.8
ramp_gr.color_ramp.elements[1].color = (0.46, 0.46, 0.46, 1.0)
nt.links.new(n_g.outputs["Fac"], ramp_gr.inputs["Fac"])
nt.links.new(ramp_gr.outputs["Color"], bsdf.inputs["Roughness"])

b_g = nt.nodes.new("ShaderNodeBump")
b_g.inputs["Strength"].default_value = 0.08
nt.links.new(n_g.outputs["Fac"], b_g.inputs["Height"])
nt.links.new(b_g.outputs["Normal"], bsdf.inputs["Normal"])

# ==============================================================================
# 3. GENSHIN LUMINOUS CRYO CRYSTAL (Sapphire-blue core -> electric cyan edges!)
# ==============================================================================
mat_cryo, nt, bsdf, out = new_pbr_mat("M_Cryo_LuminousCrystal", (0.12, 0.66, 1.0, 1.0))
bsdf.inputs["Metallic"].default_value = 0.0
bsdf.inputs["Roughness"].default_value = 0.10
bsdf.inputs["IOR"].default_value = 1.31
if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Coat Roughness"].default_value = 0.06

tc_cr = nt.nodes.new("ShaderNodeTexCoord")
vor_cr = nt.nodes.new("ShaderNodeTexVoronoi")
vor_cr.inputs["Scale"].default_value = 2.6
nt.links.new(tc_cr.outputs["Object"], vor_cr.inputs["Vector"])

lw = nt.nodes.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.42

# Blend deep sapphire-blue center with bright icy-cyan facets & Fresnel edge
mix_fac = nt.nodes.new("ShaderNodeMath")
mix_fac.operation = 'ADD'
mul_v = nt.nodes.new("ShaderNodeMath")
mul_v.operation = 'MULTIPLY'
mul_v.inputs[1].default_value = 0.45
nt.links.new(vor_cr.outputs["Distance"], mul_v.inputs[0])
nt.links.new(lw.outputs["Facing"], mix_fac.inputs[0])
nt.links.new(mul_v.outputs["Value"], mix_fac.inputs[1])

ramp_cryo = nt.nodes.new("ShaderNodeValToRGB")
ramp_cryo.color_ramp.elements[0].position = 0.18
ramp_cryo.color_ramp.elements[0].color = (0.005, 0.16, 0.92, 1.0)  # deep Genshin cryo sapphire
e_c2 = ramp_cryo.color_ramp.elements.new(0.58)
e_c2.color = (0.02, 0.48, 1.0, 1.0)                                # vivid electric cryo blue
ramp_cryo.color_ramp.elements[-1].position = 0.94
ramp_cryo.color_ramp.elements[-1].color = (0.18, 0.78, 1.0, 1.0)   # crisp cyan facet highlight
nt.links.new(mix_fac.outputs["Value"], ramp_cryo.inputs["Fac"])

nt.links.new(ramp_cryo.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(ramp_cryo.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.35

b_cr = nt.nodes.new("ShaderNodeBump")
b_cr.inputs["Strength"].default_value = 0.12
nt.links.new(vor_cr.outputs["Distance"], b_cr.inputs["Height"])
nt.links.new(b_cr.outputs["Normal"], bsdf.inputs["Normal"])

# ==============================================================================
# ASSIGN MATERIALS TO EVERY OBJECT
# ==============================================================================
mat_map = {
    "SM_Nail_Shaft":            mat_stone_shaft,
    "SM_Nail_UpperCapital":     mat_stone_cap,
    "SM_Nail_CollarRing":       mat_collar,
    "SM_Nail_FiligreeTrim":     mat_gold,
    "SM_Nail_CrystalInlays":    mat_cryo,
    "SM_Nail_BottomCrystalTip": mat_cryo,
    "SM_Nail_BottomShards":     mat_cryo,
}
for name, mat in mat_map.items():
    if name in bpy.data.objects:
        obj = bpy.data.objects[name]
        obj.data.materials.clear()
        obj.data.materials.append(mat)

# ==============================================================================
# DRAGONSPINE HIGH-ALTITUDE ARCTIC SKY & DRAMATIC LIGHTING (NO CLOUDS!)
# ==============================================================================
world = bpy.context.scene.world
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
sky_ramp.color_ramp.elements[0].color = (0.04, 0.10, 0.18, 1.0)
e1 = sky_ramp.color_ramp.elements.new(0.46)
e1.color = (0.18, 0.36, 0.52, 1.0)  # cold Dragonspine horizon mist blue
e2 = sky_ramp.color_ramp.elements.new(0.68)
e2.color = (0.07, 0.16, 0.28, 1.0)  # arctic mid-sky
sky_ramp.color_ramp.elements[-1].position = 1.0
sky_ramp.color_ramp.elements[-1].color = (0.02, 0.05, 0.12, 1.0)  # deep zenith
wnt.links.new(sep_w.outputs["Z"], sky_ramp.inputs["Fac"])
wnt.links.new(sky_ramp.outputs["Color"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

# Refresh lights for dramatic cold rim + warm grazing sunlight on gold
col_rig = bpy.data.collections["Studio_Rig"]
for obj in list(col_rig.objects):
    if obj.type == 'LIGHT':
        bpy.data.objects.remove(obj, do_unlink=True)

def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SUN':
        ld.angle = math.radians(2.2)
    elif ltype == 'POINT':
        ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

add_light("Key_AlpineSun",  'SUN',   (20, -25, 35), (48, 10, -32), 3.2, (1.0, 0.96, 0.88))
add_light("Rim_ArcticCyan", 'SUN',   (-20, 25, 30), (62, -12, 140), 1.3, (0.35, 0.72, 1.0))
add_light("Fill_ColdSky",   'SUN',   (0, -20, 10),  (78, 0, 15),   0.45, (0.60, 0.78, 1.0))
add_light("Pt_Cryo_Upper",  'POINT', (0, -3.5, 20.0), (0, 0, 0),   450, (0.08, 0.60, 1.0), 1.5)
add_light("Pt_Cryo_Bottom", 'POINT', (0, -2.5, 3.2),  (0, 0, 0),   850, (0.08, 0.65, 1.0), 1.2)

# Render settings (Cycles CPU + AgX Medium High Contrast)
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
scene.view_settings.exposure = 0.10

# Frame Hero Camera cleanly (keep Solid Material-Color viewport for zero EEVEE crash!)
cam = bpy.data.objects["Hero_Camera"]
cam.location = (1.5, -35.5, 13.5)
cam.rotation_euler = (Vector((0.2, 0.0, 14.2)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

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
print("Saved D:\\Projects\\SkyfrostNail\\skyfrost_nail_final.blend successfully!")
