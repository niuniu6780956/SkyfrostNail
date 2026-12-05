import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Open our finalized 40k-tri detailed Skyfrost Nail and scale it to COLOSSAL ~45m height
bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_final.blend")

col_nail = bpy.data.collections["Skyfrost_Nail_Detailed"]
NAIL_SCALE = 1.68
pivot = Vector((0.0, 0.0, 3.0))
for obj in col_nail.objects:
    if obj.type == 'MESH':
        obj.scale = (NAIL_SCALE, NAIL_SCALE, NAIL_SCALE)
        obj.location = pivot + (obj.location - pivot) * NAIL_SCALE

col_env = bpy.data.collections.new("Dragonspine_Scene")
bpy.context.scene.collection.children.link(col_env)
col_rig = bpy.data.collections["Studio_Rig"]

def link_obj(obj, col=col_env):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

def new_pbr_mat(name, viewport_rgba):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = viewport_rgba
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (800, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (420, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf, out

# ==============================================================================
# 1. RICH PROCEDURAL DRAGONSPINE MATERIALS (Stratified Rock + Snow Ledges + Ruins)
# ==============================================================================
# High-detail Terrain & Cliff Material: Dark Stratified Alpine Slate + Crisp Snow on Ledges
mat_terrain, nt, bsdf, out = new_pbr_mat("M_Dragonspine_Terrain", (0.28, 0.44, 0.56, 1.0))
geom = nt.nodes.new("ShaderNodeNewGeometry")
sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])

tc = nt.nodes.new("ShaderNodeTexCoord")
# Stratified rock bands (stretched horizontally)
map_rock = nt.nodes.new("ShaderNodeMapping")
map_rock.inputs["Scale"].default_value = (0.08, 0.08, 0.28)
nt.links.new(tc.outputs["Object"], map_rock.inputs["Vector"])

n_strata = nt.nodes.new("ShaderNodeTexNoise")
n_strata.inputs["Scale"].default_value = 1.4
n_strata.inputs["Detail"].default_value = 12.0
n_strata.inputs["Roughness"].default_value = 0.72
nt.links.new(map_rock.outputs["Vector"], n_strata.inputs["Vector"])

vor_crag = nt.nodes.new("ShaderNodeTexVoronoi")
vor_crag.feature = 'DISTANCE_TO_EDGE'
vor_crag.inputs["Scale"].default_value = 0.14
nt.links.new(tc.outputs["Object"], vor_crag.inputs["Vector"])

# Rock color variation (dark blue-charcoal -> weathered slate)
ramp_rock = nt.nodes.new("ShaderNodeValToRGB")
ramp_rock.color_ramp.elements[0].position = 0.20
ramp_rock.color_ramp.elements[0].color = (0.025, 0.065, 0.11, 1.0)
ramp_rock.color_ramp.elements[1].position = 0.80
ramp_rock.color_ramp.elements[1].color = (0.09, 0.18, 0.26, 1.0)
nt.links.new(n_strata.outputs["Fac"], ramp_rock.inputs["Fac"])

# Snow mask from Normal.Z + noise breakup
mul_n = nt.nodes.new("ShaderNodeMath")
mul_n.operation = 'MULTIPLY'
mul_n.inputs[1].default_value = 0.24
nt.links.new(n_strata.outputs["Fac"], mul_n.inputs[0])

add_sn = nt.nodes.new("ShaderNodeMath")
add_sn.operation = 'ADD'
nt.links.new(sep_n.outputs["Z"], add_sn.inputs[0])
nt.links.new(mul_n.outputs["Value"], add_sn.inputs[1])

snow_mask = nt.nodes.new("ShaderNodeValToRGB")
snow_mask.color_ramp.elements[0].position = 0.68
snow_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
snow_mask.color_ramp.elements[1].position = 0.80
snow_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(add_sn.outputs["Value"], snow_mask.inputs["Fac"])

# Snow color with subtle cool blue-white variation
ramp_snow = nt.nodes.new("ShaderNodeValToRGB")
ramp_snow.color_ramp.elements[0].position = 0.25
ramp_snow.color_ramp.elements[0].color = (0.30, 0.52, 0.66, 1.0)
ramp_snow.color_ramp.elements[1].position = 0.82
ramp_snow.color_ramp.elements[1].color = (0.64, 0.82, 0.92, 1.0)
nt.links.new(n_strata.outputs["Fac"], ramp_snow.inputs["Fac"])

mix_col = nt.nodes.new("ShaderNodeMix")
mix_col.data_type = 'RGBA'
nt.links.new(snow_mask.outputs["Color"], mix_col.inputs["Factor"])
nt.links.new(ramp_rock.outputs["Color"], mix_col.inputs["A"])
nt.links.new(ramp_snow.outputs["Color"], mix_col.inputs["B"])
nt.links.new(mix_col.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.78

# Multi-layer craggy rock bump
b1 = nt.nodes.new("ShaderNodeBump")
b1.inputs["Strength"].default_value = 0.55
b1.inputs["Distance"].default_value = 0.35
nt.links.new(vor_crag.outputs["Distance"], b1.inputs["Height"])
b2 = nt.nodes.new("ShaderNodeBump")
b2.inputs["Strength"].default_value = 0.35
b2.inputs["Distance"].default_value = 0.15
nt.links.new(n_strata.outputs["Fac"], b2.inputs["Height"])
nt.links.new(b1.outputs["Normal"], b2.inputs["Normal"])
nt.links.new(b2.outputs["Normal"], bsdf.inputs["Normal"])

# Weathered Ancient Ruin Stone (carved dark slate + snow caps + AO crevices)
mat_ruin, nt, bsdf, out = new_pbr_mat("M_Dragonspine_RuinStone", (0.14, 0.24, 0.30, 1.0))
geom_r = nt.nodes.new("ShaderNodeNewGeometry")
sep_r = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom_r.outputs["Normal"], sep_r.inputs["Vector"])
tc_r = nt.nodes.new("ShaderNodeTexCoord")
n_ru = nt.nodes.new("ShaderNodeTexNoise")
n_ru.inputs["Scale"].default_value = 0.9
n_ru.inputs["Detail"].default_value = 10.0
nt.links.new(tc_r.outputs["Object"], n_ru.inputs["Vector"])

r_rs = nt.nodes.new("ShaderNodeValToRGB")
r_rs.color_ramp.elements[0].position = 0.66
r_rs.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
r_rs.color_ramp.elements[1].position = 0.84
r_rs.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(sep_r.outputs["Z"], r_rs.inputs["Fac"])

mix_ru = nt.nodes.new("ShaderNodeMix")
mix_ru.data_type = 'RGBA'
mix_ru.inputs["A"].default_value = (0.06, 0.14, 0.20, 1.0)
mix_ru.inputs["B"].default_value = (0.52, 0.72, 0.84, 1.0)
nt.links.new(r_rs.outputs["Color"], mix_ru.inputs["Factor"])
nt.links.new(mix_ru.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.76
b_ru = nt.nodes.new("ShaderNodeBump")
b_ru.inputs["Strength"].default_value = 0.30
nt.links.new(n_ru.outputs["Fac"], b_ru.inputs["Height"])
nt.links.new(b_ru.outputs["Normal"], bsdf.inputs["Normal"])

# Dead Winter Tree Bark
mat_wood, nt, bsdf, out = new_pbr_mat("M_DeadWood", (0.06, 0.10, 0.13, 1.0))
bsdf.inputs["Base Color"].default_value = (0.04, 0.07, 0.10, 1.0)
bsdf.inputs["Roughness"].default_value = 0.88

# Deep Electric-Cyan Erupting Ice Burst
mat_ice_burst, nt, bsdf, out = new_pbr_mat("M_Dragonspine_IceBurst", (0.04, 0.65, 1.0, 1.0))
bsdf.inputs["Roughness"].default_value = 0.08
bsdf.inputs["IOR"].default_value = 1.31
if "Coat Weight" in bsdf.inputs:
    bsdf.inputs["Coat Weight"].default_value = 0.90
lw_i = nt.nodes.new("ShaderNodeLayerWeight")
lw_i.inputs["Blend"].default_value = 0.42
r_ice = nt.nodes.new("ShaderNodeValToRGB")
r_ice.color_ramp.elements[0].position = 0.12
r_ice.color_ramp.elements[0].color = (0.005, 0.28, 0.92, 1.0)
e_im = r_ice.color_ramp.elements.new(0.55)
e_im.color = (0.02, 0.64, 1.0, 1.0)
r_ice.color_ramp.elements[-1].position = 0.92
r_ice.color_ramp.elements[-1].color = (0.28, 0.88, 1.0, 1.0)
nt.links.new(lw_i.outputs["Facing"], r_ice.inputs["Fac"])
nt.links.new(r_ice.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(r_ice.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 1.45

# Glowing Cryo Motes / Energy Particles
mat_mote, nt, bsdf, out = new_pbr_mat("M_Cryo_Mote", (0.3, 0.85, 1.0, 1.0))
bsdf.inputs["Base Color"].default_value = (0.3, 0.88, 1.0, 1.0)
bsdf.inputs["Emission Color"].default_value = (0.25, 0.85, 1.0, 1.0)
bsdf.inputs["Emission Strength"].default_value = 8.0

# Soft Vertical Cryo Aura Beam rising gently behind/above the nail
mat_aura, nt, bsdf, out = new_pbr_mat("M_Cryo_AuraBeam", (0.15, 0.72, 1.0, 0.2))
nt.nodes.clear()
out_a = nt.nodes.new("ShaderNodeOutputMaterial")
mix_a = nt.nodes.new("ShaderNodeMixShader")
tr_a = nt.nodes.new("ShaderNodeBsdfTransparent")
em_a = nt.nodes.new("ShaderNodeEmission")
em_a.inputs["Color"].default_value = (0.08, 0.62, 1.0, 1.0)
em_a.inputs["Strength"].default_value = 2.2
lw_a = nt.nodes.new("ShaderNodeLayerWeight")
lw_a.inputs["Blend"].default_value = 0.45
inv_a = nt.nodes.new("ShaderNodeMath")
inv_a.operation = 'SUBTRACT'
inv_a.inputs[0].default_value = 1.0
mul_a = nt.nodes.new("ShaderNodeMath")
mul_a.operation = 'MULTIPLY'
mul_a.inputs[1].default_value = 0.14
nt.links.new(lw_a.outputs["Facing"], inv_a.inputs[1])
nt.links.new(inv_a.outputs["Value"], mul_a.inputs[0])
nt.links.new(mul_a.outputs["Value"], mix_a.inputs["Fac"])
nt.links.new(tr_a.outputs["BSDF"], mix_a.inputs[1])
nt.links.new(em_a.outputs["Emission"], mix_a.inputs[2])
nt.links.new(mix_a.outputs["Shader"], out_a.inputs["Surface"])

# ==============================================================================
# 2. HIGH-RES SCULPTED DRAGONSPINE VALLEY + CRAGGY SIDE MOUNTAINS (NO BOX CUBES!)
#    Open snowy ruin plaza in the center, dramatic ridged alpine mountains rising
#    organically on left & right, and open nocturnal sky with distant low peaks behind!
# ==============================================================================
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=150, y_segments=150, size=180.0)
for v in bm.verts:
    x, y = v.co.x, v.co.y
    r = math.hypot(x, y)

    # Central wide snowy ruin plaza (flat-ish out to r ~ 26m)
    plaza_undul = (mnoise.noise(Vector((x * 0.055, y * 0.055, 0.4))) * 1.15
                   + mnoise.noise(Vector((x * 0.15, y * 0.15, 1.9))) * 0.35)
    basin = -0.95 * math.exp(-(r ** 2) / 150.0)

    # Organic craggy alpine mountain walls rising ONLY outside |x| > 24m (left & right!)
    # Keep front camera corridor (y < -15, |x| < 18) low and open!
    side_dist = max(0.0, abs(x) - 24.0)
    # Ridged-multifractal mountain peaks (natural sharp alpine ridges + strata terraces!)
    rn1 = 1.0 - abs(mnoise.noise(Vector((x * 0.028, y * 0.028, 1.3))))
    rn2 = 1.0 - abs(mnoise.noise(Vector((x * 0.072, y * 0.072, 3.7))))
    rn3 = mnoise.noise(Vector((x * 0.18, y * 0.18, 5.2)))
    alpine_shape = (rn1 ** 2.0) * 18.0 + (rn2 ** 1.8) * 6.5 + rn3 * 1.6

    # Steep left & right canyon mountain rise
    side_rise = (side_dist ** 1.22) * 0.58 + alpine_shape * min(1.0, side_dist / 16.0)
    # Natural rocky terrace steps on steep mountain walls
    if side_rise > 4.0:
        side_rise += math.sin(side_rise * 0.75) * 0.55

    # Low distant mountain silhouette far behind (y > 55) leaving HUGE open sky behind the nail!
    far_dist = max(0.0, y - 55.0)
    far_peaks = (far_dist ** 1.12) * 0.26 * (0.35 + 0.65 * (rn1 ** 1.6))

    # Keep immediate foreground camera area low
    cam_clear = math.exp(-((x - 1.2) ** 2) / 360.0) if y < -18.0 else 0.0
    z = 3.6 + basin + plaza_undul * min(1.0, r / 10.0) + (side_rise + far_peaks) * (1.0 - 0.85 * cam_clear)
    v.co.z = z

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_ter = bpy.data.meshes.new("SM_Dragonspine_Valley_Mesh")
bm.to_mesh(mesh_ter)
bm.free()
for p in mesh_ter.polygons:
    p.use_smooth = True
ter_obj = bpy.data.objects.new("SM_Dragonspine_Valley", mesh_ter)
ter_obj.data.materials.append(mat_terrain)
link_obj(ter_obj)

# Sculpted high-detail craggy rock outcrops (subdivision 4 displaced icospheres, NOT flat cubes!)
def add_craggy_rock(name, loc, scale_xyz, rot_deg, seed_val):
    rbm = bmesh.new()
    bmesh.ops.create_icosphere(rbm, subdivisions=3, radius=1.0)
    for v in rbm.verts:
        p = Vector((v.co.x * scale_xyz[0], v.co.y * scale_xyz[1], v.co.z * scale_xyz[2]))
        # Sharp ridged rocky crags + stratified ledges
        n1 = 1.0 - abs(mnoise.noise(Vector((p.x * 0.14 + seed_val, p.y * 0.14, p.z * 0.22))))
        n2 = mnoise.noise(Vector((p.x * 0.35 + seed_val, p.y * 0.35, p.z * 0.35)))
        v.co = p * (0.72 + 0.36 * (n1 ** 1.6)) + Vector((n2 * 0.4, n2 * 0.4, n2 * 0.25))
    bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
    rm = bpy.data.meshes.new(name + "_Mesh")
    rbm.to_mesh(rm)
    rbm.free()
    for p in rm.polygons:
        p.use_smooth = True
    ro = bpy.data.objects.new(name, rm)
    ro.location = loc
    ro.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    ro.data.materials.append(mat_terrain)
    link_obj(ro)

# Natural craggy foreground & midground rocky outcrops (replacing all blocky cubes!)
add_craggy_rock("SM_Crag_LeftFore",  (-22.0, -32.0, 5.2), (6.5, 4.5, 4.2), (5, 12, 20), 11)
add_craggy_rock("SM_Crag_RightFore", ( 23.0, -30.0, 5.5), (7.0, 4.8, 4.5), (4, -10, -18), 12)
add_craggy_rock("SM_Crag_LeftMid",   (-28.0,  -4.0, 8.0), (8.5, 6.5, 7.5), (6, 14, 10), 13)
add_craggy_rock("SM_Crag_RightMid",  ( 29.0,  -2.0, 8.5), (9.0, 6.8, 8.0), (5, -12, -14), 14)
add_craggy_rock("SM_Boulder_M1",     (-14.0, -18.0, 3.6), (2.2, 1.7, 1.3), (2, 8, 30), 21)
add_craggy_rock("SM_Boulder_M2",     ( 16.5, -16.0, 3.7), (2.6, 1.9, 1.4), (3, -6, -25), 22)
add_craggy_rock("SM_Boulder_M3",     ( 12.0,  10.0, 3.8), (2.4, 1.8, 1.5), (4, -9, 40), 23)

# ==============================================================================
# 3. SAL VINDAGNYR RUIN ARCHWAY, BROKEN PILLARS, FALLEN SLABS & DEAD TREES
# ==============================================================================
def add_stepped_ruin_pillar(name, loc, height, width=1.1, rot_deg=(0, 0, 0)):
    pbm = bmesh.new()
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 0.45)) @ Matrix.Diagonal((width*1.55, width*1.55, 0.9, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 1.15)) @ Matrix.Diagonal((width*1.28, width*1.28, 0.5, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 1.4 + height*0.5)) @ Matrix.Diagonal((width, width, height, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 1.4 + height*0.72)) @ Matrix.Diagonal((width*1.25, width*1.25, 0.4, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, 1.4 + height + 0.3)) @ Matrix.Diagonal((width*1.50, width*1.50, 0.6, 1.0)))
    bmesh.ops.recalc_face_normals(pbm, faces=pbm.faces)
    pm = bpy.data.meshes.new(name + "_Mesh")
    pbm.to_mesh(pm)
    pbm.free()
    po = bpy.data.objects.new(name, pm)
    po.location = loc
    po.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    po.data.materials.append(mat_ruin)
    bev = po.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.05
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    link_obj(po)

# Broken ancient twin-column archway on left-midground (just like Skyfrost_Nail.png!)
add_stepped_ruin_pillar("SM_Arch_L1", (-18.0,  6.0, 3.6), 7.2, 1.15, (0, 2, 15))
add_stepped_ruin_pillar("SM_Arch_L2", (-13.5,  8.5, 3.6), 7.2, 1.15, (0, -1, 15))
# Broken lintel beam spanning the twin columns
lbm = bmesh.new()
bmesh.ops.create_cube(lbm, size=1.0, matrix=Matrix.Diagonal((6.8, 1.6, 1.1, 1.0)))
lm = bpy.data.meshes.new("SM_Arch_Lintel_Mesh")
lbm.to_mesh(lm); lbm.free()
lo = bpy.data.objects.new("SM_Arch_Lintel", lm)
lo.location = (-15.75, 7.25, 12.6)
lo.rotation_euler = Euler((0, math.radians(-4), math.radians(29)), 'XYZ')
lo.data.materials.append(mat_ruin)
lo.modifiers.new("Bevel", "BEVEL").width = 0.06
link_obj(lo)

# Left foreground framing pillar & right midground ruin towers (human scale next to 45m nail!)
add_stepped_ruin_pillar("SM_Ruin_LeftFore",  (-21.5, -34.0, 3.2),  9.2, 1.25, (0, 2, 18))
add_stepped_ruin_pillar("SM_Ruin_RightMid",  ( 20.0,   5.0, 3.6),  7.8, 1.25, (1, -2, -24))
add_stepped_ruin_pillar("SM_Ruin_RightBack", ( 15.0,  20.0, 3.8),  5.4, 1.05, (3, -4, 12))

# Fallen snow-buried ruin stone slabs scattered on the snowy plaza
for idx, (sx, sy, sz, dim, rot) in enumerate([
    (-9.5, -14.0, 3.3, (3.2, 1.6, 0.7), (6, 8, 35)),
    (11.5, -11.0, 3.3, (3.8, 1.8, 0.8), (-5, 7, -42)),
    (-7.0,  14.0, 3.5, (4.2, 1.9, 0.9), (4, -6, 18)),
    ( 8.5,  12.0, 3.5, (3.5, 1.5, 0.7), (-8, 4, -22)),
]):
    sbm = bmesh.new()
    bmesh.ops.create_cube(sbm, size=1.0, matrix=Matrix.Diagonal((*dim, 1.0)))
    sm = bpy.data.meshes.new(f"SM_FallenSlab_{idx+1}_Mesh")
    sbm.to_mesh(sm); sbm.free()
    so = bpy.data.objects.new(f"SM_FallenSlab_{idx+1}", sm)
    so.location = (sx, sy, sz)
    so.rotation_euler = Euler(tuple(math.radians(a) for a in rot), 'XYZ')
    so.data.materials.append(mat_ruin)
    so.modifiers.new("Bevel", "BEVEL").width = 0.05
    link_obj(so)

# Gnarled bare winter dead trees framing foreground left & right
def add_dead_tree(name, loc, scale=1.0, seed_val=77):
    tbm = bmesh.new()
    random.seed(seed_val)
    def grow_branch(p0, direction, length, r0, r1, depth):
        p1 = p0 + direction.normalized() * length
        up = Vector((0, 0, 1)) if abs(direction.normalized().z) < 0.9 else Vector((1, 0, 0))
        t1 = direction.normalized().cross(up).normalized()
        t2 = direction.normalized().cross(t1).normalized()
        ring0, ring1 = [], []
        for i in range(6):
            a = 2.0 * math.pi * i / 6.0
            off = t1 * math.cos(a) + t2 * math.sin(a)
            ring0.append(tbm.verts.new(p0 + off * r0))
            ring1.append(tbm.verts.new(p1 + off * r1))
        for i in range(6):
            ni = (i + 1) % 6
            tbm.faces.new((ring0[i], ring0[ni], ring1[ni], ring1[i]))
        if depth <= 0:
            tbm.faces.new(ring1)
            return
        for k in range(2):
            d_new = direction.normalized() + Vector((random.uniform(-0.7, 0.7), random.uniform(-0.6, 0.6), random.uniform(0.15, 0.65)))
            grow_branch(p1, d_new, length * random.uniform(0.62, 0.80), r1, r1 * 0.50, depth - 1)
    grow_branch(Vector((0, 0, 0)), Vector((0.32, 0.10, 0.95)), 3.2 * scale, 0.24 * scale, 0.14 * scale, 3)
    bmesh.ops.recalc_face_normals(tbm, faces=tbm.faces)
    tm = bpy.data.meshes.new(name + "_Mesh")
    tbm.to_mesh(tm); tbm.free()
    to = bpy.data.objects.new(name, tm)
    to.location = loc
    to.data.materials.append(mat_wood)
    link_obj(to)

add_dead_tree("SM_DeadTree_LeftFore",  (-15.5, -37.0, 3.2), scale=1.25, seed_val=77)
add_dead_tree("SM_DeadTree_RightMid",  ( 21.0, -14.0, 3.5), scale=1.05, seed_val=88)

# ==============================================================================
# 4. WIDE ERUPTING ELECTRIC-CYAN ICE BURST + FLOATING CRYO MOTES + AURA BEAM
# ==============================================================================
ibm = bmesh.new()
random.seed(909)
for ring_idx, (count, r_min, r_max, h_min, h_max, rad_min, rad_max, tilt_min, tilt_max) in enumerate([
    (18, 2.20, 4.20, 6.2, 10.8, 0.65, 1.25, 0.35, 0.72),
    (26, 4.30, 8.80, 3.2,  7.2, 0.55, 1.05, 0.65, 1.12),
]):
    for i in range(count):
        ang = (2.0 * math.pi * i / count) + random.uniform(-0.18, 0.18)
        dist = random.uniform(r_min, r_max)
        h = random.uniform(h_min, h_max)
        rad = random.uniform(rad_min, rad_max)
        tilt = random.uniform(tilt_min, tilt_max)
        rot_m = Matrix.Rotation(ang, 4, 'Z') @ Matrix.Rotation(tilt, 4, 'Y')
        pos = Vector((dist * math.cos(ang), dist * math.sin(ang), 2.95 + h * 0.28 * math.cos(tilt)))
        bmesh.ops.create_cone(ibm, cap_ends=True, segments=5, radius1=rad, radius2=0.0, depth=h,
                              matrix=Matrix.Translation(pos) @ rot_m)
bmesh.ops.recalc_face_normals(ibm, faces=ibm.faces)
im = bpy.data.meshes.new("FX_BaseIceBurst_Mesh")
ibm.to_mesh(im); ibm.free()
iobj = bpy.data.objects.new("FX_BaseIceBurst", im)
iobj.data.materials.append(mat_ice_burst)
link_obj(iobj)

# Subtle glowing cryo-blue energy motes floating in the air (adds instant Genshin magic!)
mbm = bmesh.new()
random.seed(1234)
for i in range(36):
    mx = random.uniform(-20.0, 20.0)
    my = random.uniform(-34.0, 12.0)
    mz = random.uniform(5.0, 38.0)
    mr = random.uniform(0.06, 0.16)
    bmesh.ops.create_icosphere(mbm, subdivisions=1, radius=mr, matrix=Matrix.Translation((mx, my, mz)))
mm = bpy.data.meshes.new("FX_CryoMotes_Mesh")
mbm.to_mesh(mm); mbm.free()
mo = bpy.data.objects.new("FX_CryoMotes", mm)
mo.data.materials.append(mat_mote)
link_obj(mo)

# Faint vertical cryo aura glow rising softly above the nail into the night sky
abm = bmesh.new()
bmesh.ops.create_cone(abm, cap_ends=False, segments=24, radius1=3.2, radius2=6.5, depth=55.0)
am = bpy.data.meshes.new("FX_CryoAuraBeam_Mesh")
abm.to_mesh(am); abm.free()
for p in am.polygons:
    p.use_smooth = True
ao_obj = bpy.data.objects.new("FX_CryoAuraBeam", am)
ao_obj.location = (0.0, 0.0, 34.0)
ao_obj.data.materials.append(mat_aura)
link_obj(ao_obj)

# ==============================================================================
# 5. ATMOSPHERIC DRAGONSPINE VOLUMETRIC MIST + LAYERED NOCTURNAL CLOUD SKY
# ==============================================================================
world = bpy.context.scene.world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 0.85

tc_w = wnt.nodes.new("ShaderNodeTexCoord")
sep_w = wnt.nodes.new("ShaderNodeSeparateXYZ")
wnt.links.new(tc_w.outputs["Generated"], sep_w.inputs["Vector"])

# Base nocturnal teal sky gradient
sky_ramp = wnt.nodes.new("ShaderNodeValToRGB")
sky_ramp.color_ramp.elements[0].position = 0.0
sky_ramp.color_ramp.elements[0].color = (0.01, 0.04, 0.08, 1.0)
e1 = sky_ramp.color_ramp.elements.new(0.49)
e1.color = (0.05, 0.24, 0.36, 1.0)  # misty teal horizon glow
e2 = sky_ramp.color_ramp.elements.new(0.66)
e2.color = (0.015, 0.09, 0.17, 1.0) # deep night sky
sky_ramp.color_ramp.elements[-1].position = 1.0
sky_ramp.color_ramp.elements[-1].color = (0.005, 0.025, 0.06, 1.0)
wnt.links.new(sep_w.outputs["Z"], sky_ramp.inputs["Fac"])

# Subtle horizontal drifting twilight cloud streaks in the sky!
map_sky = wnt.nodes.new("ShaderNodeMapping")
map_sky.inputs["Scale"].default_value = (1.5, 1.5, 11.0)
wnt.links.new(tc_w.outputs["Generated"], map_sky.inputs["Vector"])
n_sky = wnt.nodes.new("ShaderNodeTexNoise")
n_sky.inputs["Scale"].default_value = 2.6
n_sky.inputs["Detail"].default_value = 8.0
n_sky.inputs["Roughness"].default_value = 0.62
wnt.links.new(map_sky.outputs["Vector"], n_sky.inputs["Vector"])

cloud_r = wnt.nodes.new("ShaderNodeValToRGB")
cloud_r.color_ramp.elements[0].position = 0.48
cloud_r.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
cloud_r.color_ramp.elements[1].position = 0.78
cloud_r.color_ramp.elements[1].color = (0.35, 0.35, 0.35, 1.0)
wnt.links.new(n_sky.outputs["Fac"], cloud_r.inputs["Fac"])

mix_sky = wnt.nodes.new("ShaderNodeMix")
mix_sky.data_type = 'RGBA'
mix_sky.inputs["B"].default_value = (0.14, 0.38, 0.50, 1.0)
wnt.links.new(cloud_r.outputs["Color"], mix_sky.inputs["Factor"])
wnt.links.new(sky_ramp.outputs["Color"], mix_sky.inputs["A"])
wnt.links.new(mix_sky.outputs["Result"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

# Soft local atmospheric fog box enveloping the snowy valley (creates dreamy Genshin depth!)
mat_fog = bpy.data.materials.new("M_Dragonspine_FogVol")
fnt = mat_fog.node_tree
fnt.nodes.clear()
f_out = fnt.nodes.new("ShaderNodeOutputMaterial")
vol = fnt.nodes.new("ShaderNodeVolumeScatter")
vol.inputs["Color"].default_value = (0.28, 0.66, 0.85, 1.0)
vol.inputs["Density"].default_value = 0.0042
vol.inputs["Anisotropy"].default_value = 0.42
fnt.links.new(vol.outputs["Volume"], f_out.inputs["Volume"])

fbm = bmesh.new()
bmesh.ops.create_cube(fbm, size=1.0, matrix=Matrix.Diagonal((150.0, 160.0, 48.0, 1.0)))
fm = bpy.data.meshes.new("FX_ValleyFog_Mesh")
fbm.to_mesh(fm); fbm.free()
fog_obj = bpy.data.objects.new("FX_ValleyFog", fm)
fog_obj.location = (0.0, 10.0, 22.0)
fog_obj.display_type = 'WIRE'  # wireframe in viewport so it never blocks your view!
fog_obj.data.materials.append(mat_fog)
link_obj(fog_obj)

# ==============================================================================
# 6. LIGHTING & 16:9 CINEMATIC CAMERA
# ==============================================================================
for obj in list(col_rig.objects):
    if obj.type == 'LIGHT':
        bpy.data.objects.remove(obj, do_unlink=True)

def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SUN':
        ld.angle = math.radians(3.0)
    elif ltype == 'POINT':
        ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

add_light("Key_Moonlight",       'SUN',   (35, -35, 65), (50, 12, -35), 1.85, (0.72, 0.90, 1.0))
add_light("Rim_ArcticBack",      'SUN',   (-35, 35, 55), (65, -12, 145), 1.10, (0.20, 0.72, 1.0))
add_light("Pt_CraterGlow_Core",  'POINT', (0.0, -1.5, 6.8),  (0, 0, 0), 14000, (0.03, 0.65, 1.0), 3.5)
add_light("Pt_CraterGlow_Front", 'POINT', (0.0, -7.5, 7.5),  (0, 0, 0),  6500, (0.05, 0.58, 1.0), 4.5)
add_light("Pt_UpperNail_Key",    'POINT', (4.0, -10.0, 34.0), (0, 0, 0), 5200, (0.35, 0.76, 1.0), 3.5)

cam = bpy.data.objects["Hero_Camera"]
cam.data.lens = 24.0
cam.location = (1.2, -52.0, 11.5)
cam.rotation_euler = (Vector((0.3, 0.0, 21.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 28
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 0  # fast clean single-scatter mist!
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = -0.10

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

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\dragonspine_skyfrost_scene.blend")
print("Saved cinematic volumetric Dragonspine scene!")
