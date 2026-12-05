import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Open our finalized 40k-tri detailed Skyfrost Nail
bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_final.blend")

col_nail = bpy.data.collections["Skyfrost_Nail_Detailed"]
col_env = bpy.data.collections.new("Dragonspine_Summit_Scene")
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
# 1. POSITION THE FLOATING SKYFROST NAIL HIGH ABOVE THE SUMMIT PEAK!
#    Summit peak apex is at Z ~ 42m; Skyfrost Nail hovers at Z = 54m -> 88m!
# ==============================================================================
NAIL_SCALE = 1.15
old_pivot = Vector((0.0, 0.0, 1.0))
new_base  = Vector((0.0, 0.0, 54.5))  # clear ~8m floating sky gap above the highest 46m mountain peak!
for obj in col_nail.objects:
    if obj.type == 'MESH':
        obj.scale = (NAIL_SCALE, NAIL_SCALE, NAIL_SCALE)
        obj.location = new_base + (obj.location - old_pivot) * NAIL_SCALE

# ==============================================================================
# 2. MATERIALS: DAYTIME DRAGONSPINE ALPINE GRANITE + SNOW, RUINS, BONE, CLOUDS
# ==============================================================================
# Craggy Dragonspine Granite & Crisp Sunlit Snow (matches Dragonspine_Preview.png!)
mat_mountain, nt, bsdf, out = new_pbr_mat("M_Dragonspine_Peak", (0.45, 0.58, 0.72, 1.0))
geom = nt.nodes.new("ShaderNodeNewGeometry")
sep_n = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom.outputs["Normal"], sep_n.inputs["Vector"])
sep_p = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom.outputs["Position"], sep_p.inputs["Vector"])

tc = nt.nodes.new("ShaderNodeTexCoord")
map_r = nt.nodes.new("ShaderNodeMapping")
map_r.inputs["Scale"].default_value = (0.06, 0.06, 0.16)
nt.links.new(tc.outputs["Object"], map_r.inputs["Vector"])

n_rock = nt.nodes.new("ShaderNodeTexNoise")
n_rock.inputs["Scale"].default_value = 1.6
n_rock.inputs["Detail"].default_value = 12.0
n_rock.inputs["Roughness"].default_value = 0.72
nt.links.new(map_r.outputs["Vector"], n_rock.inputs["Vector"])

vor_fracture = nt.nodes.new("ShaderNodeTexVoronoi")
vor_fracture.feature = 'DISTANCE_TO_EDGE'
vor_fracture.inputs["Scale"].default_value = 0.12
nt.links.new(tc.outputs["Object"], vor_fracture.inputs["Vector"])

# Cold blue-slate granite rock color (matches Dragonspine_Preview.png: 75% rich dark blue-slate rock!)
ramp_rock = nt.nodes.new("ShaderNodeValToRGB")
ramp_rock.color_ramp.elements[0].position = 0.20
ramp_rock.color_ramp.elements[0].color = (0.03, 0.065, 0.12, 1.0)
e_rm = ramp_rock.color_ramp.elements.new(0.55)
e_rm.color = (0.09, 0.16, 0.25, 1.0)
ramp_rock.color_ramp.elements[-1].position = 0.88
ramp_rock.color_ramp.elements[-1].color = (0.20, 0.29, 0.40, 1.0)
nt.links.new(n_rock.outputs["Fac"], ramp_rock.inputs["Fac"])

# Crisp snow mask: ONLY on flatter upper ledges & gullies (Normal.Z > 0.78!) so steep cliffs stay dark rock!
mul_rn = nt.nodes.new("ShaderNodeMath")
mul_rn.operation = 'MULTIPLY'
mul_rn.inputs[1].default_value = 0.20
nt.links.new(n_rock.outputs["Fac"], mul_rn.inputs[0])

add_sn = nt.nodes.new("ShaderNodeMath")
add_sn.operation = 'ADD'
nt.links.new(sep_n.outputs["Z"], add_sn.inputs[0])
nt.links.new(mul_rn.outputs["Value"], add_sn.inputs[1])

snow_mask = nt.nodes.new("ShaderNodeValToRGB")
snow_mask.color_ramp.elements[0].position = 0.68
snow_mask.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
snow_mask.color_ramp.elements[1].position = 0.84
snow_mask.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(add_sn.outputs["Value"], snow_mask.inputs["Fac"])

mix_ms = nt.nodes.new("ShaderNodeMix")
mix_ms.data_type = 'RGBA'
mix_ms.inputs["B"].default_value = (0.86, 0.92, 0.98, 1.0)  # bright sunlit alpine snow!
nt.links.new(snow_mask.outputs["Color"], mix_ms.inputs["Factor"])
nt.links.new(ramp_rock.outputs["Color"], mix_ms.inputs["A"])
nt.links.new(mix_ms.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.76

# Sharp vertical rock fracture bump
b_v = nt.nodes.new("ShaderNodeBump")
b_v.inputs["Strength"].default_value = 0.60
b_v.inputs["Distance"].default_value = 0.45
nt.links.new(vor_fracture.outputs["Distance"], b_v.inputs["Height"])
b_n = nt.nodes.new("ShaderNodeBump")
b_n.inputs["Strength"].default_value = 0.35
b_n.inputs["Distance"].default_value = 0.18
nt.links.new(n_rock.outputs["Fac"], b_n.inputs["Height"])
nt.links.new(b_v.outputs["Normal"], b_n.inputs["Normal"])
nt.links.new(b_n.outputs["Normal"], bsdf.inputs["Normal"])

# Orbiting Broken Sal Vindagnyr Ruin Stone (matches Restored_Full.png: dark grey stone + snow on top!)
mat_orbit_ruin, nt, bsdf, out = new_pbr_mat("M_SalVindagnyr_FloatingRuin", (0.32, 0.36, 0.42, 1.0))
geom_o = nt.nodes.new("ShaderNodeNewGeometry")
sep_o = nt.nodes.new("ShaderNodeSeparateXYZ")
nt.links.new(geom_o.outputs["Normal"], sep_o.inputs["Vector"])
tc_o = nt.nodes.new("ShaderNodeTexCoord")
n_o = nt.nodes.new("ShaderNodeTexNoise")
n_o.inputs["Scale"].default_value = 1.8
n_o.inputs["Detail"].default_value = 8.0
nt.links.new(tc_o.outputs["Object"], n_o.inputs["Vector"])

r_os = nt.nodes.new("ShaderNodeValToRGB")
r_os.color_ramp.elements[0].position = 0.58
r_os.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
r_os.color_ramp.elements[1].position = 0.76
r_os.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
nt.links.new(sep_o.outputs["Z"], r_os.inputs["Fac"])

mix_o = nt.nodes.new("ShaderNodeMix")
mix_o.data_type = 'RGBA'
mix_o.inputs["A"].default_value = (0.20, 0.23, 0.27, 1.0)  # weathered ancient grey basalt
mix_o.inputs["B"].default_value = (0.84, 0.90, 0.96, 1.0)  # snow on upper slanted face
nt.links.new(r_os.outputs["Color"], mix_o.inputs["Factor"])
nt.links.new(mix_o.outputs["Result"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.72
b_o = nt.nodes.new("ShaderNodeBump")
b_o.inputs["Strength"].default_value = 0.25
nt.links.new(n_o.outputs["Fac"], b_o.inputs["Height"])
nt.links.new(b_o.outputs["Normal"], bsdf.inputs["Normal"])

# Durin's Ancient Pale Dragon Bone (for Wyrmrest Valley curved ribs on left slope!)
mat_bone, nt, bsdf, out = new_pbr_mat("M_Durin_DragonBone", (0.78, 0.78, 0.76, 1.0))
bsdf.inputs["Base Color"].default_value = (0.72, 0.74, 0.75, 1.0)
bsdf.inputs["Roughness"].default_value = 0.58

# Distant Misty Teyvat Mountain Ranges
mat_far_mtn, nt, bsdf, out = new_pbr_mat("M_Distant_Mountains", (0.42, 0.58, 0.72, 1.0))
bsdf.inputs["Base Color"].default_value = (0.34, 0.50, 0.66, 1.0)
bsdf.inputs["Roughness"].default_value = 0.90

# ==============================================================================
# 3. COLOSSAL DRAGONSPINE PYRAMIDAL PEAK & SECONDARY SHOULDERS (Dragonspine_Preview.png!)
# ==============================================================================
bm = bmesh.new()
bmesh.ops.create_grid(bm, x_segments=180, y_segments=180, size=150.0)

for v in bm.verts:
    x, y = v.co.x, v.co.y
    r = math.hypot(x, y)
    ang = math.atan2(y, x)

    # 1) Main steep central Dragonspine pyramid peak rising to Z ~ 43m at center
    main_cone = max(0.0, 44.5 - r * 0.68)

    # 2) Secondary flanking rocky sub-peaks / shoulders matching Dragonspine_Preview.png!
    #    Left shoulder peak (-34, 4), far-left crag (-54, 12), right shoulder (36, 6), foreground spur (18, -28)
    sub_peaks = (
        24.0 * math.exp(-(((x + 34.0) ** 2) / 340.0 + ((y - 4.0) ** 2) / 380.0))
        + 17.0 * math.exp(-(((x + 54.0) ** 2) / 280.0 + ((y - 12.0) ** 2) / 320.0))
        + 22.0 * math.exp(-(((x - 36.0) ** 2) / 360.0 + ((y - 6.0) ** 2) / 380.0))
        + 15.0 * math.exp(-(((x - 56.0) ** 2) / 280.0 + ((y - 14.0) ** 2) / 320.0))
        + 12.0 * math.exp(-(((x - 22.0) ** 2) / 260.0 + ((y + 26.0) ** 2) / 260.0))
    )

    # 3) Sharp radial arêtes / rocky buttress ribs radiating down from the summit!
    rib_wave = abs(math.cos(ang * 5.0 + 0.35 * math.sin(r * 0.08))) ** 1.6
    radial_buttresses = rib_wave * 6.8 * math.exp(-((r - 18.0) ** 2) / 950.0)

    # 4) Multi-scale ridged-multifractal crags (sharp triangular rock facets like Dragonspine_Preview.png!)
    rn1 = 1.0 - abs(mnoise.noise(Vector((x * 0.038, y * 0.038, 1.4))))
    rn2 = 1.0 - abs(mnoise.noise(Vector((x * 0.095, y * 0.095, 3.8))))
    rn3 = mnoise.noise(Vector((x * 0.24, y * 0.24, 6.1)))
    crags = ((rn1 ** 2.1) * 10.5 + (rn2 ** 1.9) * 3.8 + rn3 * 0.9) * min(1.0, (r + 3.0) / 14.0)

    raw_z = max(main_cone, sub_peaks * 1.15) + radial_buttresses + crags * 0.85

    # 5) Carve the sunken circular "Peak of Vindagnyr" Domain crater right at the summit apex (r < 6.5)!
    if r < 7.5:
        crater_dip = 3.8 * math.exp(-(r ** 2) / 18.0)
        raw_z -= crater_dip

    # Stepped rock ledges
    if raw_z > 6.0:
        raw_z += math.sin(raw_z * 0.85) * 0.32

    v.co.z = raw_z

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_peak = bpy.data.meshes.new("SM_Dragonspine_MainPeak_Mesh")
bm.to_mesh(mesh_peak)
bm.free()
for p in mesh_peak.polygons:
    p.use_smooth = True
peak_obj = bpy.data.objects.new("SM_Dragonspine_MainPeak", mesh_peak)
peak_obj.data.materials.append(mat_mountain)
sub_p = peak_obj.modifiers.new("Subsurf", "SUBSURF")
sub_p.levels = 1
sub_p.render_levels = 1
link_obj(peak_obj)

# ==============================================================================
# 4. SIGNATURE DRAGONSPINE LANDMARKS ON THE MOUNTAIN:
#    - Summit circular Domain ring & tiny ancient ruin columns on the peak rim
#    - Giant curved Durin Dragon Ribs on the lower-left Wyrmrest slope!
# ==============================================================================
# Circular Peak of Vindagnyr Domain ring nestled in the summit notch
dbm = bmesh.new()
bmesh.ops.create_cone(dbm, cap_ends=True, segments=24, radius1=5.2, radius2=4.8, depth=1.2)
dm = bpy.data.meshes.new("SM_Summit_DomainRing_Mesh")
dbm.to_mesh(dm); dbm.free()
do = bpy.data.objects.new("SM_Summit_DomainRing", dm)
do.location = (0.0, 0.0, 41.2)
do.data.materials.append(mat_orbit_ruin)
link_obj(do)

# Tiny summit ruin pillars perched around the peak rim (giving HUGE scale to the mountain & nail!)
for idx, (px, py, pz, ph) in enumerate([
    (-6.2, -5.5, 41.5, 3.8),
    ( 6.5, -4.8, 41.8, 4.2),
    (-14.5, -10.0, 34.5, 4.5),
    ( 13.0, -11.5, 35.0, 3.6),
]):
    pbm = bmesh.new()
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Diagonal((0.9, 0.9, ph, 1.0)))
    bmesh.ops.create_cube(pbm, size=1.0, matrix=Matrix.Translation((0, 0, ph*0.5 + 0.25)) @ Matrix.Diagonal((1.35, 1.35, 0.5, 1.0)))
    pm = bpy.data.meshes.new(f"SM_PeakRuin_{idx+1}_Mesh")
    pbm.to_mesh(pm); pbm.free()
    po = bpy.data.objects.new(f"SM_PeakRuin_{idx+1}", pm)
    po.location = (px, py, pz)
    po.data.materials.append(mat_orbit_ruin)
    link_obj(po)

# Iconic Giant Curved Dragon Ribs (Durin's remains in Wyrmrest Valley on the left-mid slope, seen in Dragonspine_Preview.png!)
rbm = bmesh.new()
for k in range(4):
    y_off = -16.0 + k * 3.4
    x_base = -24.0 - k * 1.2
    z_base = 19.5 - k * 1.1
    span = 9.5 - k * 0.8
    height_arch = 6.2 - k * 0.5
    prev_ring = None
    for s in range(15):
        t = s / 14.0
        ang_a = t * math.pi * 0.88
        cx = x_base + math.cos(ang_a) * span * 0.55
        cy = y_off + t * 2.2
        cz = z_base + math.sin(ang_a) * height_arch
        rad = 0.42 * (1.0 - 0.55 * abs(t - 0.35))
        ring = []
        for iv in range(6):
            phi = 2.0 * math.pi * iv / 6.0
            ring.append(rbm.verts.new((cx + rad * math.cos(phi) * 0.5, cy + rad * math.sin(phi), cz + rad * math.cos(phi) * 0.8)))
        if prev_ring is not None:
            for iv in range(6):
                niv = (iv + 1) % 6
                rbm.faces.new((prev_ring[iv], prev_ring[niv], ring[niv], ring[iv]))
        else:
            rbm.faces.new(list(reversed(ring)))
        if s == 14:
            rbm.faces.new(ring)
        prev_ring = ring
bmesh.ops.recalc_face_normals(rbm, faces=rbm.faces)
rm_bone = bpy.data.meshes.new("SM_Wyrmrest_DragonRibs_Mesh")
rbm.to_mesh(rm_bone); rbm.free()
for p in rm_bone.polygons:
    p.use_smooth = True
bone_obj = bpy.data.objects.new("SM_Wyrmrest_DragonRibs", rm_bone)
bone_obj.data.materials.append(mat_bone)
link_obj(bone_obj)

# ==============================================================================
# 5. SPIRAL OF FLOATING BROKEN SAL VINDAGNYR COLUMN SEGMENTS ORBITING THE NAIL!
#    (Matches Restored_Full.png & Dragonspine_Preview.png!)
# ==============================================================================
def make_floating_column_chunk(name, loc, length, width, rot_deg, has_capital=False):
    cbm = bmesh.new()
    # Fluted square/octagonal ancient column segment with parallel grooves
    bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Diagonal((width, width, length, 1.0)))
    # Side pilaster ribs along length
    for side in (-1, 1):
        bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((side * width * 0.48, 0, 0)) @ Matrix.Diagonal((width * 0.16, width * 0.72, length * 0.96, 1.0)))
        bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, side * width * 0.48, 0)) @ Matrix.Diagonal((width * 0.72, width * 0.16, length * 0.96, 1.0)))
    if has_capital:
        # Stepped carved capital block at one end (matching bottom-right of Restored_Full.png!)
        bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, 0, length * 0.5 + width * 0.22)) @ Matrix.Diagonal((width * 1.32, width * 1.32, width * 0.44, 1.0)))
        bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, 0, length * 0.5 + width * 0.56)) @ Matrix.Diagonal((width * 1.56, width * 1.56, width * 0.28, 1.0)))

    bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
    cm = bpy.data.meshes.new(name + "_Mesh")
    cbm.to_mesh(cm); cbm.free()
    co = bpy.data.objects.new(name, cm)
    co.location = loc
    co.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    co.data.materials.append(mat_orbit_ruin)
    bev = co.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.06
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    link_obj(co)

# Spiral of floating broken column segments orbiting around the floating Skyfrost Nail (Z = 56..76)
orbit_chunks = [
    ("SM_OrbitColumn_01_Cap",   ( 11.5,  -6.0, 58.5), 3.4, 1.6, ( 68,  22, -35), True),
    ("SM_OrbitColumn_02_Shaft", (  7.5,  -3.5, 64.5), 3.0, 1.4, ( 82, -14,  18), False),
    ("SM_OrbitColumn_03_Left",  (-10.2,  -2.5, 62.5), 2.9, 1.4, ( 58, -28,  42), True),
    ("SM_OrbitColumn_04_LeftLo",( -8.8,  -1.8, 57.0), 2.2, 1.2, ( 74,  18,  25), False),
    ("SM_OrbitColumn_05_High",  (  6.5,   4.5, 71.5), 2.6, 1.3, (-62,  24, -20), False),
    ("SM_OrbitColumn_06_Back",  ( -5.5,   6.5, 68.0), 2.4, 1.2, ( 48,  35,  60), False),
]
for cname, cloc, clen, cwid, crot, ccap in orbit_chunks:
    make_floating_column_chunk(cname, cloc, clen, cwid, crot, ccap)

# Small distant floating stone debris trailing off the mountain shoulder (seen in Dragonspine_Preview.png!)
random.seed(404)
for i in range(10):
    sbm = bmesh.new()
    bmesh.ops.create_icosphere(sbm, subdivisions=1, radius=1.0)
    sx, sy, sz = random.uniform(0.5, 1.3), random.uniform(0.4, 1.0), random.uniform(0.3, 0.8)
    for v in sbm.verts:
        v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
    sm = bpy.data.meshes.new(f"SM_SkyDebris_{i+1:02d}_Mesh")
    sbm.to_mesh(sm); sbm.free()
    so = bpy.data.objects.new(f"SM_SkyDebris_{i+1:02d}", sm)
    ang = random.uniform(0, 2 * math.pi)
    dist = random.uniform(7.5, 22.0)
    so.location = (dist * math.cos(ang), dist * math.sin(ang), random.uniform(48.0, 76.0))
    so.rotation_euler = Euler((random.uniform(0, 3), random.uniform(0, 3), random.uniform(0, 3)), 'XYZ')
    so.data.materials.append(mat_orbit_ruin)
    link_obj(so)

# Distant Teyvat mountain range ring on the far horizon (gives vast high-altitude panorama!)
hbm = bmesh.new()
segs_h = 96
r_h = 260.0
ring_bot, ring_top = [], []
for i in range(segs_h):
    a = 2.0 * math.pi * i / segs_h
    hz = 8.0 + 14.0 * abs(mnoise.noise(Vector((math.cos(a)*2.2, math.sin(a)*2.2, 0.7))))
    ring_bot.append(hbm.verts.new((r_h * math.cos(a), r_h * math.sin(a), -10.0)))
    ring_top.append(hbm.verts.new((r_h * math.cos(a), r_h * math.sin(a), hz)))
for i in range(segs_h):
    ni = (i + 1) % segs_h
    hbm.faces.new((ring_bot[i], ring_bot[ni], ring_top[ni], ring_top[i]))
bmesh.ops.recalc_face_normals(hbm, faces=hbm.faces)
hm = bpy.data.meshes.new("SM_HorizonMountains_Mesh")
hbm.to_mesh(hm); hbm.free()
ho = bpy.data.objects.new("SM_HorizonMountains", hm)
ho.data.materials.append(mat_far_mtn)
link_obj(ho)

# ==============================================================================
# 6. SUNLIT ALPINE CLOUD COLLAR, CRISP DAYTIME CERULEAN SKY & RAKING SUNLIGHT!
#    (Matches Dragonspine_Preview.png & Restored_Full.png!)
# ==============================================================================
# TRUE World Ray-Direction Sky (Geometry.Position.Z in World Shader = ray_dir.z in [-1, 1]!)
world = bpy.context.scene.world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Strength"].default_value = 1.35

geom_w = wnt.nodes.new("ShaderNodeNewGeometry")
sep_w = wnt.nodes.new("ShaderNodeSeparateXYZ")
wnt.links.new(geom_w.outputs["Position"], sep_w.inputs["Vector"])

# Map ray_dir.z from [-0.05 .. +0.42] -> [0.0 .. 1.0] for rich high-altitude Himalayan cerulean sky!
mr_sky = wnt.nodes.new("ShaderNodeMapRange")
mr_sky.clamp = True
mr_sky.inputs["From Min"].default_value = -0.04
mr_sky.inputs["From Max"].default_value = 0.42
wnt.links.new(sep_w.outputs["Z"], mr_sky.inputs["Value"])

sky_ramp = wnt.nodes.new("ShaderNodeValToRGB")
sky_ramp.color_ramp.elements[0].position = 0.0
sky_ramp.color_ramp.elements[0].color = (0.52, 0.72, 0.86, 1.0)   # luminous misty horizon
e1 = sky_ramp.color_ramp.elements.new(0.28)
e1.color = (0.12, 0.36, 0.62, 1.0)                                # clear alpine blue
e2 = sky_ramp.color_ramp.elements.new(0.62)
e2.color = (0.03, 0.16, 0.38, 1.0)                                # rich deep Dragonspine cerulean!
sky_ramp.color_ramp.elements[-1].position = 1.0
sky_ramp.color_ramp.elements[-1].color = (0.008, 0.06, 0.18, 1.0) # deep high-altitude cobalt zenith!
wnt.links.new(mr_sky.outputs["Result"], sky_ramp.inputs["Fac"])

# Billowing sunlit white cumulus cloud bank behind the left shoulder of the mountain (like Dragonspine_Preview.png!)
mat_cloud_puff, cnt, cbsdf, cout = new_pbr_mat("M_Sunlit_Cumulus", (0.95, 0.97, 1.0, 1.0))
cbsdf.inputs["Base Color"].default_value = (0.92, 0.96, 1.0, 1.0)
cbsdf.inputs["Roughness"].default_value = 0.92
cbsdf.inputs["Emission Color"].default_value = (0.85, 0.92, 1.0, 1.0)
cbsdf.inputs["Emission Strength"].default_value = 0.35

cl_bm = bmesh.new()
random.seed(717)
cloud_clusters = [
    (-28.0, 42.0, 38.0, 16.0, 11.0),
    (-14.0, 48.0, 44.0, 14.0, 10.0),
    (-42.0, 38.0, 30.0, 15.0,  9.5),
    ( 36.0, 46.0, 28.0, 14.0,  8.0),
]
for cx, cy, cz, crx, crz in cloud_clusters:
    for j in range(5):
        ox = cx + random.uniform(-crx*0.45, crx*0.45)
        oy = cy + random.uniform(-6.0, 6.0)
        oz = cz + random.uniform(-crz*0.35, crz*0.35)
        ret = bmesh.ops.create_icosphere(cl_bm, subdivisions=3, radius=1.0)
        sx, sy, sz = crx*random.uniform(0.45, 0.75), 7.0, crz*random.uniform(0.45, 0.75)
        for v in ret["verts"]:
            p = Vector((v.co.x*sx, v.co.y*sy, v.co.z*sz))
            d = mnoise.noise(Vector((p.x*0.12+j, p.y*0.12, p.z*0.12))) * 2.2
            v.co = Vector((ox + p.x + d, oy + p.y + d*0.5, oz + p.z + d*0.8))
bmesh.ops.recalc_face_normals(cl_bm, faces=cl_bm.faces)
cm_cl = bpy.data.meshes.new("FX_BackdropCumulus_Mesh")
cl_bm.to_mesh(cm_cl); cl_bm.free()
for p in cm_cl.polygons:
    p.use_smooth = True
co_cl = bpy.data.objects.new("FX_BackdropCumulus", cm_cl)
co_cl.data.materials.append(mat_cloud_puff)
link_obj(co_cl)

wnt.links.new(sky_ramp.outputs["Color"], bg.inputs["Color"])
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

# Soft low-lying sea-of-clouds / mountain-waist mist collar (Z = 0..24m, leaving peak & nail crystal clear!)
mat_waist_fog = bpy.data.materials.new("M_MountainWaist_Mist")
fnt = mat_waist_fog.node_tree
fnt.nodes.clear()
f_out = fnt.nodes.new("ShaderNodeOutputMaterial")
vol = fnt.nodes.new("ShaderNodeVolumeScatter")
vol.inputs["Color"].default_value = (0.82, 0.91, 0.98, 1.0)
vol.inputs["Anisotropy"].default_value = 0.45
# Height-faded density: misty around mountain foothills (Z < 22m), ZERO fog up at the Skyfrost Nail!
geom_f = fnt.nodes.new("ShaderNodeNewGeometry")
sep_f = fnt.nodes.new("ShaderNodeSeparateXYZ")
fnt.links.new(geom_f.outputs["Position"], sep_f.inputs["Vector"])
mr_f = fnt.nodes.new("ShaderNodeMapRange")
mr_f.clamp = True
mr_f.inputs["From Min"].default_value = 8.0
mr_f.inputs["From Max"].default_value = 28.0
mr_f.inputs["To Min"].default_value = 0.012
mr_f.inputs["To Max"].default_value = 0.0
fnt.links.new(sep_f.outputs["Z"], mr_f.inputs["Value"])
fnt.links.new(mr_f.outputs["Result"], vol.inputs["Density"])
fnt.links.new(vol.outputs["Volume"], f_out.inputs["Volume"])

fbm = bmesh.new()
bmesh.ops.create_cube(fbm, size=1.0, matrix=Matrix.Diagonal((240.0, 240.0, 32.0, 1.0)))
fm = bpy.data.meshes.new("FX_FoothillCloudSea_Mesh")
fbm.to_mesh(fm); fbm.free()
fog_obj = bpy.data.objects.new("FX_FoothillCloudSea", fm)
fog_obj.location = (0.0, 0.0, 14.0)
fog_obj.display_type = 'WIRE'
fog_obj.data.materials.append(mat_waist_fog)
link_obj(fog_obj)

# ==============================================================================
# 7. CRISP HIGH-ALTITUDE RAKING SUNLIGHT & HERO PANORAMIC CAMERA!
# ==============================================================================
for obj in list(col_rig.objects):
    if obj.type == 'LIGHT':
        bpy.data.objects.remove(obj, do_unlink=True)

def add_light(name, ltype, loc, rot_deg, energy, color, size=1.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == 'SUN':
        ld.angle = math.radians(1.5)  # crisp high-altitude mountain shadows!
    elif ltype == 'POINT':
        ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld)
    lo.location = loc
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

# Dramatic grazing side-sunlight from upper-left (sculpting razor-sharp sunlit vs shadow rock facets!)
add_light("Key_AlpineSun",  'SUN', (-75, -35, 70), (58, -22, -62), 4.6, (1.0, 0.96, 0.90))
add_light("Fill_SkyBounce", 'SUN', ( 45, -30, 45), (70,  10,  38), 0.65, (0.45, 0.72, 1.0))

# Boost crystal emission slightly so the glowing blue crystals sparkle even in bright daytime sun!
if "M_Cryo_LuminousCrystal" in bpy.data.materials:
    c_mat = bpy.data.materials["M_Cryo_LuminousCrystal"]
    for n in c_mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs["Emission Strength"].default_value = 3.2
if "M_Cryo_EnergyVein" in bpy.data.materials:
    v_mat = bpy.data.materials["M_Cryo_EnergyVein"]
    for n in v_mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            n.inputs["Emission Strength"].default_value = 4.5

# Hero 16:9 Camera: frames ENTIRE Dragonspine Peak + clear floating sky gap + ENTIRE Skyfrost Nail!
cam = bpy.data.objects["Hero_Camera"]
cam.data.lens = 27.0
cam.data.clip_end = 1000.0
cam.location = (2.0, -128.0, 44.0)
cam.rotation_euler = (Vector((0.0, 0.0, 52.5)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

# Camera 2: High-Altitude Close-up matching Restored_Full.png!
cam2_data = bpy.data.cameras.new("Sky_Closeup_Camera")
cam2_data.lens = 28.0
cam2_data.clip_end = 1000.0
cam2_obj = bpy.data.objects.new("Sky_Closeup_Camera", cam2_data)
cam2_obj.location = (5.0, -54.0, 74.0)
cam2_obj.rotation_euler = (Vector((0.0, 0.0, 69.5)) - cam2_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam2_obj)

scene = bpy.context.scene
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 28
scene.cycles.use_denoising = True
scene.cycles.volume_bounces = 0
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.view_settings.view_transform = 'AgX'
try:
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
scene.view_settings.exposure = 0.0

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
print("Saved Scheme 2: Dragonspine Peak + Floating Skyfrost Nail!")
