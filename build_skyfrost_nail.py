import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Clean default scene
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for mesh in list(bpy.data.meshes):
    bpy.data.meshes.remove(mesh)
for mat in list(bpy.data.materials):
    bpy.data.materials.remove(mat)

def get_or_create_col(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(col)
    return col

col_nail = get_or_create_col("Skyfrost_Nail")
col_fx = get_or_create_col("Skyfrost_FX")
col_env = get_or_create_col("Dragonspine_Env")
col_rig = get_or_create_col("Lighting_Camera")

def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def make_lathe_pillar(name, profile_rz, sides=8, twist_deg=0.0, col=col_nail):
    bm = bmesh.new()
    rings = []
    z_min, z_max = profile_rz[0][1], profile_rz[-1][1]
    z_span = max(z_max - z_min, 1e-4)
    for r, z in profile_rz:
        t = (z - z_min) / z_span
        twist = math.radians(twist_deg * t)
        if r <= 1e-4:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for i in range(sides):
                ang = (2.0 * math.pi * i / sides) + math.pi / sides + twist
                ring.append(bm.verts.new((r * math.cos(ang), r * math.sin(ang), z)))
            rings.append(ring)

    for idx in range(len(rings) - 1):
        r0, r1 = rings[idx], rings[idx + 1]
        if len(r0) == 1 and len(r1) > 1:
            v0 = r0[0]
            for i in range(sides):
                bm.faces.new((v0, r1[(i + 1) % sides], r1[i]))
        elif len(r0) > 1 and len(r1) == 1:
            v1 = r1[0]
            for i in range(sides):
                bm.faces.new((r0[i], r0[(i + 1) % sides], v1))
        elif len(r0) > 1 and len(r1) > 1:
            for i in range(sides):
                ni = (i + 1) % sides
                bm.faces.new((r0[i], r0[ni], r1[ni], r1[i]))

    if len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        bm.faces.new(rings[-1])

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.045
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(28)
    return obj

# --- 1. Main 4-segment floating Skyfrost Nail ---
make_lathe_pillar("SM_Nail_Seg01_BottomTip", [
    (0.0, 5.5), (0.45, 7.6), (0.95, 9.8), (1.25, 11.4),
    (1.55, 11.7), (1.62, 12.6), (1.42, 12.9), (1.30, 13.4),
], sides=8)

make_lathe_pillar("SM_Nail_Seg02_LowerShaft", [
    (1.28, 14.5), (1.58, 15.0), (1.75, 15.6), (1.62, 16.0),
    (1.78, 18.8), (2.05, 19.3), (2.12, 20.6), (1.92, 21.2), (1.76, 21.8),
], sides=8)

make_lathe_pillar("SM_Nail_Seg03_UpperCrown", [
    (1.75, 23.0), (2.18, 23.6), (2.35, 24.4), (2.08, 24.9),
    (1.95, 27.6), (2.45, 28.4), (2.58, 29.4), (2.20, 30.1), (1.85, 30.8),
], sides=8)

make_lathe_pillar("SM_Nail_Seg04_TopSpire", [
    (1.75, 32.0), (2.10, 32.8), (1.90, 33.8), (1.55, 36.2),
    (1.18, 39.2), (0.75, 42.5), (0.32, 44.8), (0.0, 46.5),
], sides=8)

# --- 2. Architectural Celestia fins & ribs ---
def make_fin(name, angle_rad, z_bot, z_mid, z_top, r_in, r_out, thick, col=col_nail):
    bm = bmesh.new()
    pts = [
        (r_in, z_bot),
        (r_out * 0.82, z_bot + (z_mid - z_bot) * 0.35),
        (r_out, z_mid),
        (r_out * 0.92, z_top - (z_top - z_mid) * 0.25),
        (r_in + 0.15, z_top),
        (r_in, z_top - 0.35),
    ]
    half_t = thick * 0.5
    front = [bm.verts.new((x, -half_t, z)) for x, z in pts]
    back = [bm.verts.new((x, half_t, z)) for x, z in pts]
    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts)
    for i in range(n):
        ni = (i + 1) % n
        bm.faces.new((front[i], back[i], back[ni], front[ni]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.rotation_euler = Euler((0.0, 0.0, angle_rad), 'XYZ')
    link_obj(obj, col)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.03
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    bev.angle_limit = math.radians(30)
    return obj

for i in range(4):
    ang = i * (math.pi / 2.0)
    make_fin(f"SM_Nail_CrownWing_{i+1}", ang, 23.4, 29.2, 35.8, 1.55, 3.65, 0.42)
    make_fin(f"SM_Nail_LowerRib_{i+1}", ang + math.pi / 4.0, 14.8, 18.8, 21.6, 1.35, 2.48, 0.30)

# --- 3. Cryo cores, rune bands & orbiting halos ---
def make_gap_core(name, z_center, radius, height, col=col_fx):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8,
                          radius1=radius * 0.35, radius2=radius, depth=height * 0.5,
                          matrix=Matrix.Translation((0, 0, z_center - height * 0.25)))
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8,
                          radius1=radius, radius2=radius * 0.35, depth=height * 0.5,
                          matrix=Matrix.Translation((0, 0, z_center + height * 0.25)))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.01)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    return obj

make_gap_core("FX_CryoCore_Gap1", 13.95, 1.05, 1.55)
make_gap_core("FX_CryoCore_Gap2", 22.40, 1.38, 1.75)
make_gap_core("FX_CryoCore_Gap3", 31.40, 1.32, 1.70)
make_gap_core("FX_CryoCore_Apex", 47.0, 0.42, 2.8)

def make_rune_ring(name, z, r_inner, r_outer, height, sides=8, col=col_fx):
    bm = bmesh.new()
    h = height * 0.5
    v_bi, v_bo, v_ti, v_to = [], [], [], []
    for i in range(sides):
        ang = (2.0 * math.pi * i / sides) + math.pi / sides
        c, s = math.cos(ang), math.sin(ang)
        v_bi.append(bm.verts.new((r_inner * c, r_inner * s, z - h)))
        v_bo.append(bm.verts.new((r_outer * c, r_outer * s, z - h)))
        v_ti.append(bm.verts.new((r_inner * c, r_inner * s, z + h)))
        v_to.append(bm.verts.new((r_outer * c, r_outer * s, z + h)))
    for i in range(sides):
        ni = (i + 1) % sides
        bm.faces.new((v_bo[i], v_bo[ni], v_to[ni], v_to[i]))
        bm.faces.new((v_ti[i], v_ti[ni], v_bi[ni], v_bi[i]))
        bm.faces.new((v_ti[i], v_to[i], v_to[ni], v_ti[ni]))
        bm.faces.new((v_bi[i], v_bi[ni], v_bo[ni], v_bo[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    link_obj(obj, col)
    return obj

for rname, rz, ri, ro, rh in [
    ("FX_RuneBand_01", 12.15, 1.56, 1.68, 0.24),
    ("FX_RuneBand_02", 17.30, 1.66, 1.78, 0.28),
    ("FX_RuneBand_03", 19.95, 2.04, 2.18, 0.30),
    ("FX_RuneBand_04", 26.20, 1.96, 2.10, 0.32),
    ("FX_RuneBand_05", 28.90, 2.48, 2.64, 0.34),
    ("FX_RuneBand_06", 34.80, 1.72, 1.84, 0.24),
]:
    make_rune_ring(rname, rz, ri, ro, rh)

for hname, hz, ri, ro, hh, rot_deg, segs in [
    ("SM_HaloRing_Lower", 14.0, 3.6, 4.15, 0.28, (8, -6, 15), 24),
    ("SM_HaloRing_Mid",   22.5, 4.5, 5.15, 0.34, (-11, 7, 32), 24),
    ("SM_HaloRing_Upper", 31.8, 3.9, 4.45, 0.26, (6, 10, -20), 24),
]:
    ring = make_rune_ring(hname, 0.0, ri, ro, hh, sides=segs, col=col_nail)
    ring.location = (0.0, 0.0, hz)
    ring.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    glow = make_rune_ring(hname + "_Glow", 0.0, ri - 0.08, ri + 0.04, hh * 0.55, sides=segs, col=col_fx)
    glow.location = ring.location
    glow.rotation_euler = ring.rotation_euler

# --- 4. Floating shards ---
random.seed(42)
for i in range(28):
    t = i / 27.0
    ang = t * 4.2 * math.pi + random.uniform(-0.25, 0.25)
    z = 7.5 + t * 33.0 + random.uniform(-1.0, 1.0)
    dist = 3.2 + (1.0 - abs(t - 0.45)) * 4.2 + random.uniform(-0.6, 1.2)
    sx = random.uniform(0.22, 0.65)
    sy = random.uniform(0.18, 0.55)
    sz = random.uniform(0.75, 2.45)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    for v in bm.verts:
        v.co.x *= sx * random.uniform(0.75, 1.25)
        v.co.y *= sy * random.uniform(0.75, 1.25)
        v.co.z *= sz * (1.2 if v.co.z > 0 else 0.9)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    is_ice = (i % 3 != 0)
    sname = f"{'FX_IceShard' if is_ice else 'SM_StoneShard'}_{i+1:02d}"
    mesh = bpy.data.meshes.new(sname + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(sname, mesh)
    obj.location = (dist * math.cos(ang), dist * math.sin(ang), z)
    obj.rotation_euler = Euler((random.uniform(-0.35, 0.35), random.uniform(-0.35, 0.35), ang), 'XYZ')
    link_obj(obj, col_fx if is_ice else col_nail)

# --- 5. Materials ---
def new_mat(name):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (260, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

# Celestia Stone with snow on top
mat_stone, nt, bsdf, out = new_mat("M_Celestia_Stone")
mat_stone.diffuse_color = (0.74, 0.79, 0.86, 1.0)
tc = nt.nodes.new("ShaderNodeTexCoord")
noise = nt.nodes.new("ShaderNodeTexNoise")
noise.inputs["Scale"].default_value = 3.2
noise.inputs["Detail"].default_value = 6.0
nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])

ramp_stone = nt.nodes.new("ShaderNodeValToRGB")
ramp_stone.color_ramp.elements[0].position = 0.25
ramp_stone.color_ramp.elements[0].color = (0.38, 0.43, 0.50, 1.0)
ramp_stone.color_ramp.elements[1].position = 0.78
ramp_stone.color_ramp.elements[1].color = (0.76, 0.80, 0.85, 1.0)
nt.links.new(noise.outputs["Fac"], ramp_stone.inputs["Fac"])

geom = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
snow_ramp = nt.nodes.new("ShaderNodeValToRGB")
snow_ramp.color_ramp.elements[0].position = 0.58
snow_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
snow_ramp.color_ramp.elements[1].position = 0.78
snow_ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(sep.outputs["Z"], snow_ramp.inputs["Fac"])

mix_snow = nt.nodes.new("ShaderNodeMix")
mix_snow.data_type = 'RGBA'
mix_snow.inputs["B"].default_value = (0.88, 0.94, 1.0, 1.0)
nt.links.new(snow_ramp.outputs["Color"], mix_snow.inputs["Factor"])
nt.links.new(ramp_stone.outputs["Color"], mix_snow.inputs["A"])
nt.links.new(mix_snow.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.55

bump = nt.nodes.new("ShaderNodeBump")
bump.inputs["Strength"].default_value = 0.18
nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

# Dark trim stone
mat_trim, nt, bsdf, out = new_mat("M_Celestia_DarkTrim")
mat_trim.diffuse_color = (0.18, 0.24, 0.34, 1.0)
bsdf.inputs["Base Color"].default_value = (0.19, 0.24, 0.32, 1.0)
bsdf.inputs["Metallic"].default_value = 0.35
bsdf.inputs["Roughness"].default_value = 0.38

# Glowing Cryo
mat_cryo_glow, nt, bsdf, out = new_mat("M_Cryo_Glow")
mat_cryo_glow.diffuse_color = (0.20, 0.88, 1.0, 1.0)
bsdf.inputs["Base Color"].default_value = (0.28, 0.88, 1.0, 1.0)
bsdf.inputs["Roughness"].default_value = 0.12
bsdf.inputs["Emission Color"].default_value = (0.20, 0.85, 1.0, 1.0)
bsdf.inputs["Emission Strength"].default_value = 12.0

# Frost Ice Crystal
mat_ice, nt, bsdf, out = new_mat("M_Cryo_IceCrystal")
mat_ice.diffuse_color = (0.50, 0.90, 1.0, 1.0)
bsdf.inputs["Base Color"].default_value = (0.55, 0.90, 1.0, 1.0)
bsdf.inputs["Roughness"].default_value = 0.10
bsdf.inputs["Emission Color"].default_value = (0.18, 0.72, 1.0, 1.0)
bsdf.inputs["Emission Strength"].default_value = 2.0

# Vertical Sky Beam
mat_beam, nt, bsdf, out = new_mat("M_Sky_Beam")
mat_beam.diffuse_color = (0.35, 0.88, 1.0, 0.25)
nt.nodes.clear()
out = nt.nodes.new("ShaderNodeOutputMaterial")
mix_sh = nt.nodes.new("ShaderNodeMixShader")
transp = nt.nodes.new("ShaderNodeBsdfTransparent")
emiss = nt.nodes.new("ShaderNodeEmission")
emiss.inputs["Color"].default_value = (0.35, 0.88, 1.0, 1.0)
emiss.inputs["Strength"].default_value = 5.0
lw = nt.nodes.new("ShaderNodeLayerWeight")
lw.inputs["Blend"].default_value = 0.35
inv = nt.nodes.new("ShaderNodeMath")
inv.operation = 'SUBTRACT'
inv.inputs[0].default_value = 1.0
mult = nt.nodes.new("ShaderNodeMath")
mult.operation = 'MULTIPLY'
mult.inputs[1].default_value = 0.32
nt.links.new(lw.outputs["Facing"], inv.inputs[1])
nt.links.new(inv.outputs["Value"], mult.inputs[0])
nt.links.new(mult.outputs["Value"], mix_sh.inputs["Fac"])
nt.links.new(transp.outputs["BSDF"], mix_sh.inputs[1])
nt.links.new(emiss.outputs["Emission"], mix_sh.inputs[2])
nt.links.new(mix_sh.outputs["Shader"], out.inputs["Surface"])

for obj in col_nail.objects:
    if obj.type == 'MESH':
        obj.data.materials.append(mat_trim if any(k in obj.name for k in ("Wing", "Rib", "HaloRing")) else mat_stone)
for obj in col_fx.objects:
    if obj.type == 'MESH':
        obj.data.materials.append(mat_ice if "IceShard" in obj.name else mat_cryo_glow)

bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=False, segments=24, radius1=0.65, radius2=2.2, depth=52.0)
mesh_beam = bpy.data.meshes.new("FX_SkyBeam_Mesh")
bm.to_mesh(mesh_beam)
bm.free()
for p in mesh_beam.polygons:
    p.use_smooth = True
beam_obj = bpy.data.objects.new("FX_SkyBeam", mesh_beam)
beam_obj.location = (0.0, 0.0, 70.0)
beam_obj.data.materials.append(mat_beam)
col_fx.objects.link(beam_obj)

# --- 6. Dragonspine Peak & Summit Altar ---
mat_peak, nt, bsdf, out = new_mat("M_Dragonspine_Peak")
mat_peak.diffuse_color = (0.80, 0.88, 0.96, 1.0)
geom = nt.nodes.new("ShaderNodeNewGeometry")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom.outputs["Normal"], sep.inputs["Vector"])
tc = nt.nodes.new("ShaderNodeTexCoord")
n_tex = nt.nodes.new("ShaderNodeTexNoise")
n_tex.inputs["Scale"].default_value = 0.25
n_tex.inputs["Detail"].default_value = 6.0
nt.links.new(tc.outputs["Object"], n_tex.inputs["Vector"])
add_n = nt.nodes.new("ShaderNodeMath")
add_n.operation = 'ADD'
mul_n = nt.nodes.new("ShaderNodeMath")
mul_n.operation = 'MULTIPLY'
mul_n.inputs[1].default_value = 0.25
nt.links.new(n_tex.outputs["Fac"], mul_n.inputs[0])
nt.links.new(sep.outputs["Z"], add_n.inputs[0])
nt.links.new(mul_n.outputs["Value"], add_n.inputs[1])
ramp_slope = nt.nodes.new("ShaderNodeValToRGB")
ramp_slope.color_ramp.elements[0].position = 0.58
ramp_slope.color_ramp.elements[0].color = (0.14, 0.18, 0.25, 1.0)
ramp_slope.color_ramp.elements[1].position = 0.78
ramp_slope.color_ramp.elements[1].color = (0.86, 0.93, 1.0, 1.0)
nt.links.new(add_n.outputs["Value"], ramp_slope.inputs["Fac"])
nt.links.new(ramp_slope.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.65

bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=64, y_segments=64, size=48.0)
for v in bm.verts:
    r = math.hypot(v.co.x, v.co.y)
    ang = math.atan2(v.co.y, v.co.x)
    if r < 6.0:
        z = 1.4 - 0.18 * max(0.0, 1.0 - (r / 4.5) ** 2)
    else:
        falloff = math.exp(-((r - 6.0) / 19.0) ** 1.35)
        ridge = abs(mnoise.noise(Vector((v.co.x * 0.065, v.co.y * 0.065, 1.3)))) * 8.5
        detail = mnoise.noise(Vector((v.co.x * 0.18, v.co.y * 0.18, 3.7))) * 2.2
        radial_spurs = math.cos(ang * 5.0 + 0.6) * 1.8 * (1.0 - falloff)
        z = -14.0 + 15.6 * falloff + (ridge + detail) * (0.35 + 0.65 * (1.0 - falloff)) + radial_spurs
        cam_dist = math.hypot(v.co.x - 18.0, v.co.y + 30.0)
        if cam_dist < 16.0:
            z -= (1.0 - cam_dist / 16.0) * 6.0
    v.co.z = z
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_peak = bpy.data.meshes.new("SM_Dragonspine_Peak_Mesh")
bm.to_mesh(mesh_peak)
bm.free()
for p in mesh_peak.polygons:
    p.use_smooth = True
peak_obj = bpy.data.objects.new("SM_Dragonspine_Peak", mesh_peak)
peak_obj.data.materials.append(mat_peak)
col_env.objects.link(peak_obj)

bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=5.4, radius2=4.8, depth=0.75)
mesh_altar = bpy.data.meshes.new("SM_Summit_Altar_Mesh")
bm.to_mesh(mesh_altar)
bm.free()
altar_obj = bpy.data.objects.new("SM_Summit_Altar", mesh_altar)
altar_obj.location = (0.0, 0.0, 1.55)
altar_obj.data.materials.append(mat_stone)
col_env.objects.link(altar_obj)

bm = bmesh.new()
bmesh.ops.create_cone(bm, cap_ends=True, segments=16, radius1=2.6, radius2=2.2, depth=0.12)
mesh_crater = bpy.data.meshes.new("FX_Altar_CryoSeal_Mesh")
bm.to_mesh(mesh_crater)
bm.free()
crater_obj = bpy.data.objects.new("FX_Altar_CryoSeal", mesh_crater)
crater_obj.location = (0.0, 0.0, 1.94)
crater_obj.data.materials.append(mat_cryo_glow)
col_env.objects.link(crater_obj)

# --- 7. Cloud Sea ---
mat_cloud, nt, bsdf, out = new_mat("M_Cloud_Sea")
mat_cloud.diffuse_color = (0.88, 0.94, 1.0, 0.85)
bsdf.inputs["Base Color"].default_value = (0.82, 0.90, 0.98, 1.0)
bsdf.inputs["Roughness"].default_value = 0.92
bsdf.inputs["Emission Color"].default_value = (0.48, 0.68, 0.88, 1.0)
bsdf.inputs["Emission Strength"].default_value = 0.25

random.seed(108)
cloud_bm = bmesh.new()
cloud_specs = []
for i in range(28):
    ang = (2.0 * math.pi * i / 28.0) + random.uniform(-0.15, 0.15)
    if -1.55 < ang < -0.65:
        dist, z = random.uniform(28.0, 42.0), random.uniform(2.5, 6.0)
    else:
        dist, z = random.uniform(13.0, 32.0), random.uniform(6.0, 12.5)
    cloud_specs.append((dist * math.cos(ang), dist * math.sin(ang), z,
                        random.uniform(4.5, 9.0), random.uniform(1.8, 3.4)))
for i in range(22):
    ang = (2.0 * math.pi * i / 22.0) + random.uniform(-0.12, 0.12)
    if -1.45 < ang < -0.75:
        continue
    dist, z = random.uniform(9.5, 22.0), random.uniform(21.0, 29.5)
    cloud_specs.append((dist * math.cos(ang), dist * math.sin(ang), z,
                        random.uniform(3.8, 7.5), random.uniform(1.5, 2.8)))

for cx, cy, cz, rx, rz in cloud_specs:
    for j in range(3):
        ox = cx + random.uniform(-rx * 0.45, rx * 0.45)
        oy = cy + random.uniform(-rx * 0.45, rx * 0.45)
        oz = cz + random.uniform(-rz * 0.25, rz * 0.35)
        ret = bmesh.ops.create_icosphere(cloud_bm, subdivisions=2, radius=1.0)
        sx = rx * random.uniform(0.55, 0.95)
        sy = rx * random.uniform(0.55, 0.95)
        sz = rz * random.uniform(0.55, 0.95)
        for v in ret["verts"]:
            p = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
            disp = mnoise.noise(Vector((p.x * 0.22 + j, p.y * 0.22, p.z * 0.22))) * 0.65
            v.co = Vector((ox + p.x + disp, oy + p.y + disp, oz + p.z + disp * 0.5))

bmesh.ops.recalc_face_normals(cloud_bm, faces=cloud_bm.faces)
mesh_clouds = bpy.data.meshes.new("FX_CloudSea_Mesh")
cloud_bm.to_mesh(mesh_clouds)
cloud_bm.free()
for p in mesh_clouds.polygons:
    p.use_smooth = True
cloud_obj = bpy.data.objects.new("FX_CloudSea", mesh_clouds)
cloud_obj.data.materials.append(mat_cloud)
col_env.objects.link(cloud_obj)

# --- 8. World, Lights & Hero Camera ---
world = bpy.context.scene.world or bpy.data.worlds.new("Dragonspine_World")
bpy.context.scene.world = world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 1.35
tc_w = wnt.nodes.new("ShaderNodeTexCoord")
sep_w = wnt.nodes.new("ShaderNodeSeparateXYZ")
wnt.links.new(tc_w.outputs["Generated"], sep_w.inputs["Vector"])
sky_ramp = wnt.nodes.new("ShaderNodeValToRGB")
sky_ramp.color_ramp.elements[0].position = 0.0
sky_ramp.color_ramp.elements[0].color = (0.04, 0.09, 0.18, 1.0)
e1 = sky_ramp.color_ramp.elements.new(0.48)
e1.color = (0.28, 0.52, 0.78, 1.0)
e2 = sky_ramp.color_ramp.elements.new(0.68)
e2.color = (0.06, 0.14, 0.30, 1.0)
sky_ramp.color_ramp.elements[-1].position = 1.0
sky_ramp.color_ramp.elements[-1].color = (0.015, 0.035, 0.10, 1.0)
wnt.links.new(sep_w.outputs["Z"], sky_ramp.inputs["Fac"])
wnt.links.new(sky_ramp.outputs["Color"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

def add_light(name, ltype, loc, rot_deg, energy, color, radius=1.0):
    ldata = bpy.data.lights.new(name, type=ltype)
    ldata.energy = energy
    ldata.color = color
    if ltype == 'POINT':
        ldata.shadow_soft_size = radius
    elif ltype == 'SUN':
        ldata.angle = math.radians(1.8)
    lobj = bpy.data.objects.new(name, ldata)
    lobj.location = loc
    lobj.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lobj)

add_light("Key_ArcticSun", 'SUN', (20, -20, 45), (52, 12, -38), 3.6, (0.95, 0.97, 1.0))
add_light("Rim_CryoSky", 'SUN', (-25, 25, 35), (65, -15, 135), 1.4, (0.45, 0.80, 1.0))
add_light("Pt_Cryo_Altar", 'POINT', (0, 0, 4.2), (0, 0, 0), 8000, (0.25, 0.85, 1.0), 1.2)
add_light("Pt_Cryo_Gap1",  'POINT', (0, 0, 14.0), (0, 0, 0), 12000, (0.25, 0.88, 1.0), 1.0)
add_light("Pt_Cryo_Gap2",  'POINT', (0, 0, 22.4), (0, 0, 0), 16000, (0.28, 0.90, 1.0), 1.2)
add_light("Pt_Cryo_Gap3",  'POINT', (0, 0, 31.4), (0, 0, 0), 14000, (0.30, 0.92, 1.0), 1.2)

cam_data = bpy.data.cameras.new("Hero_Camera")
cam_data.lens = 24.0
cam_data.clip_end = 500.0
cam_obj = bpy.data.objects.new("Hero_Camera", cam_data)
cam_obj.location = (16.5, -28.5, 4.2)
cam_obj.rotation_euler = (Vector((0.0, 0.0, 24.5)) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam_obj)
bpy.context.scene.camera = cam_obj

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 32
scene.cycles.use_denoising = True
scene.render.resolution_x = 1080
scene.render.resolution_y = 1350
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = 0.15

# Frame 3D View to Hero Camera in Solid Material-Color mode (avoids EEVEE OpenGL crash on iGPU)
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

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail.blend")
print("Saved D:\\Projects\\SkyfrostNail\\skyfrost_nail.blend successfully!")
