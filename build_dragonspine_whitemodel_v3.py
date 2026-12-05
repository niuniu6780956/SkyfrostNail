import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler, noise as mnoise

# Load our 40,778-tri high-detail Skyfrost Nail
bpy.ops.wm.open_mainfile(filepath=r"D:\Projects\SkyfrostNail\skyfrost_nail_detailed.blend")

col_nail = bpy.data.collections["Skyfrost_Nail_Detailed"]
col_env = bpy.data.collections.new("Dragonspine_Massif_WhiteModel")
bpy.context.scene.collection.children.link(col_env)
col_rig = bpy.data.collections["Studio_Rig"]

def link_obj(obj, col=col_env):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# ==============================================================================
# CLEAN SCULPTURAL WHITE-MODEL CLAY MATERIALS
# ==============================================================================
def make_clay_mat(name, base_rgba, rough=0.70, ao_dist=2.5):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = base_rgba
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = ao_dist
    ao.inputs["Color"].default_value = base_rgba
    ao_r = nt.nodes.new("ShaderNodeValToRGB")
    ao_r.color_ramp.elements[0].position = 0.22
    ao_r.color_ramp.elements[0].color = (0.46, 0.48, 0.52, 1.0)
    ao_r.color_ramp.elements[1].position = 0.90
    ao_r.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = 'RGBA'
    mix_ao.blend_type = 'MULTIPLY'
    mix_ao.inputs["Factor"].default_value = 0.62
    nt.links.new(ao.outputs["AO"], ao_r.inputs["Fac"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["A"])
    nt.links.new(ao_r.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat

mat_clay_mtn     = make_clay_mat("M_Clay_Mountain", (0.76, 0.78, 0.81, 1.0), 0.76, 3.5)
mat_clay_ruin    = make_clay_mat("M_Clay_Ruin",     (0.68, 0.71, 0.75, 1.0), 0.62, 1.5)
mat_clay_nail    = make_clay_mat("M_Clay_Nail",     (0.85, 0.87, 0.90, 1.0), 0.60, 1.2)
mat_clay_trim    = make_clay_mat("M_Clay_Trim",     (0.66, 0.69, 0.73, 1.0), 0.50, 1.0)
mat_clay_crystal = make_clay_mat("M_Clay_Crystal",  (0.94, 0.96, 0.99, 1.0), 0.28, 0.8)

# Position floating Skyfrost Nail cleanly above & slightly left of the sharp summit peak
# (matching Mingyun_Village.png & Cuijue_Slope.png!)
NAIL_SCALE = 1.05
old_pivot = Vector((0.0, 0.0, 1.0))
new_base  = Vector((0.0, 0.0, 58.0))
for obj in col_nail.objects:
    if obj.type != 'MESH':
        continue
    obj.scale = (NAIL_SCALE, NAIL_SCALE, NAIL_SCALE)
    obj.location = new_base + (obj.location - old_pivot) * NAIL_SCALE
    obj.data.materials.clear()
    if "Trim" in obj.name:
        obj.data.materials.append(mat_clay_trim)
    elif "Crystal" in obj.name or "Shard" in obj.name or "Vein" in obj.name:
        obj.data.materials.append(mat_clay_crystal)
    else:
        obj.data.materials.append(mat_clay_nail)

# ==============================================================================
# 1. STANDALONE ACCURATE DRAGONSPINE MASSIF (ZERO SURROUNDING RIPPLE SEA!)
#    Built on a clean organic polar footprint that terminates cleanly at Z = 0.
#    Silhouette matched to Wangshu_Inn.png, Mingyun_Village.png, Cuijue_Slope.png:
#    - Sharp off-center pyramidal main summit horn at (+3.5, +1.5, Z ~ 51m)
#    - Long sweeping stepped jagged left ridge climbing from (-56, 0) up to summit
#    - Steep sheer right drop plunging from summit down to a bold lower-right crag at (+34, +3)
#    - Bold chiseled rocky ridges & planar cliff facets (NOT noisy waves!)
# ==============================================================================
def dragonspine_height(x, y):
    # Organic mountain footprint mask: smoothly goes to 0 at edge so ZERO outer terrain!
    # Elongated slightly along X (wider left-to-right massif, ~64m left, ~52m right, ~48m front/back)
    rx = x / (62.0 if x < 0 else 50.0)
    ry = y / 48.0
    r_ell = math.hypot(rx, ry)
    if r_ell >= 1.0:
        return 0.0
    # Smooth skirt falloff right near outer perimeter (0.78 -> 1.0)
    footprint_mask = 1.0 if r_ell < 0.72 else max(0.0, 1.0 - ((r_ell - 0.72) / 0.28) ** 1.8)

    # 1) Main asymmetric alpine pyramid peak (sharp horn at x=+3.5, y=+1.5, steeper on right!)
    dx_m = (x - 3.5) / (1.0 if x < 3.5 else 0.62)  # right cliff drops MUCH steeper than left!
    dy_m = (y - 1.5) / 0.85
    r_main = math.hypot(dx_m, dy_m)
    main_peak = max(0.0, 52.0 * (1.0 - (r_main / 52.0) ** 0.82))

    # 2) Iconic left sweeping stepped spine ridges — SHARP angular pyramidal crags (NOT round bell domes!)
    def sharp_peak(px, py, h, rx_s, ry_s, skew_x=1.0):
        dx = (x - px) / (rx_s * (1.0 if x < px else skew_x))
        dy = (y - py) / ry_s
        # Diamond/octagonal angular distance -> crisp rocky pyramid instead of round dome!
        d_ang = math.hypot(dx, dy) * 0.72 + (abs(dx) + abs(dy)) * 0.28
        return max(0.0, h * (1.0 - (d_ang ** 0.85)))

    left_spur1 = sharp_peak(-13.5, -2.0, 37.0, 21.0, 22.0, 0.75)
    left_spur2 = sharp_peak(-28.0, -3.0, 28.5, 20.0, 22.0, 0.75)
    left_spur3 = sharp_peak(-44.0,  2.0, 17.0, 18.0, 19.0, 0.80)

    # 3) Iconic isolated lower-right crag/tooth (sharp angled rock spire!)
    right_crag = sharp_peak( 33.5,  3.0, 26.5, 16.5, 19.0, 0.72)

    # 4) Front & rear supporting angular alpine buttress spurs
    front_buttress1 = sharp_peak( -6.5, -21.0, 24.0, 19.0, 18.0, 0.85)
    front_buttress2 = sharp_peak( 14.5, -18.5, 21.5, 17.5, 17.0, 0.80)
    back_buttress   = sharp_peak( -2.0,  22.0, 27.0, 24.0, 20.0, 0.85)

    peaks = [main_peak, left_spur1, left_spur2, left_spur3, right_crag, front_buttress1, front_buttress2, back_buttress]
    base_z = max(peaks)
    second_max = sorted(peaks)[-2]
    base_z = base_z + 0.12 * second_max

    # 5) Bold chiseled radial arêtes & steep vertical cliff gullies
    ang = math.atan2(y - 1.5, x - 3.5)
    rib1 = (1.0 - abs(math.sin(ang * 3.0 + 0.18 * math.sin(r_main * 0.05)))) ** 2.4
    rib2 = (1.0 - abs(math.sin(ang * 6.0 - 0.12 * math.cos(r_main * 0.08)))) ** 2.2
    ribs = (rib1 * 6.0 + rib2 * 2.8) * min(1.0, r_main / 10.0) * (1.0 - min(1.0, r_main / 56.0))

    # 6) Strong angular multi-octave rock cleavage across the ENTIRE mountain height (not faded out low!)
    n_macro = (1.0 - abs(mnoise.noise(Vector((x * 0.042, y * 0.042, 1.2))))) ** 2.4
    n_med   = (1.0 - abs(mnoise.noise(Vector((x * 0.095, y * 0.095, 4.1))))) ** 2.2
    n_fine  = (1.0 - abs(mnoise.noise(Vector((x * 0.210, y * 0.210, 7.3))))) ** 1.8
    height_w = min(1.0, (base_z / 12.0) ** 0.65)
    rock_detail = (n_macro * 6.8 + n_med * 3.2 + n_fine * 1.1) * height_w

    # 7) Chiseled geological rock strata steps
    strata = 0.55 * math.sin((base_z + rock_detail) * 0.72) * min(1.0, base_z / 10.0)

    total_z = (base_z + ribs + rock_detail + strata) * footprint_mask
    return max(0.0, total_z)

# Build clean radial polar mesh (NO square corners, NO outer ripple sea!)
bm = bmesh.new()
n_rings = 110
n_segs  = 180

center_v = bm.verts.new((0.0, 0.0, dragonspine_height(0.0, 0.0)))
rings = []
for ri in range(1, n_rings + 1):
    t = ri / n_rings
    # Denser rings near summit & ridges, clean taper to outer perimeter
    r_frac = t ** 1.08
    ring = []
    for si in range(n_segs):
        ang = 2.0 * math.pi * si / n_segs
        ca, sa = math.cos(ang), math.sin(ang)
        # Organic irregular mountain coastline/base boundary (not a sterile perfect circle!)
        coast_jit = 1.0 + 0.08 * math.sin(ang * 3.0 + 0.6) + 0.05 * math.cos(ang * 5.0 - 0.4)
        rx_max = (62.0 if ca < 0 else 50.0) * coast_jit
        ry_max = 48.0 * coast_jit
        x = ca * rx_max * r_frac
        y = sa * ry_max * r_frac
        z = 0.0 if ri == n_rings else dragonspine_height(x, y)
        ring.append(bm.verts.new((x, y, z)))
    rings.append(ring)

# Connect center fan
for si in range(n_segs):
    nsi = (si + 1) % n_segs
    bm.faces.new((center_v, rings[0][si], rings[0][nsi]))

# Connect radial rings
for ri in range(n_rings - 1):
    r0, r1 = rings[ri], rings[ri + 1]
    for si in range(n_segs):
        nsi = (si + 1) % n_segs
        bm.faces.new((r0[si], r1[si], r1[nsi], r0[nsi]))

# Clean solid vertical skirt + bottom cap at Z = -1.5 (zero overlapping Z=0 black rim!)
skirt_ring = [bm.verts.new((v.co.x, v.co.y, -1.5)) for v in rings[-1]]
for si in range(n_segs):
    nsi = (si + 1) % n_segs
    bm.faces.new((rings[-1][si], skirt_ring[si], skirt_ring[nsi], rings[-1][nsi]))
bot_center = bm.verts.new((0.0, 0.0, -1.5))
for si in range(n_segs):
    nsi = (si + 1) % n_segs
    bm.faces.new((bot_center, skirt_ring[nsi], skirt_ring[si]))

bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
mesh_mtn = bpy.data.meshes.new("SM_Dragonspine_Massif_Mesh")
bm.to_mesh(mesh_mtn)
bm.free()
for p in mesh_mtn.polygons:
    p.use_smooth = True

mtn_obj = bpy.data.objects.new("SM_Dragonspine_Massif", mesh_mtn)
mtn_obj.data.materials.append(mat_clay_mtn)

# Add Voronoi rock-cleavage Displace modifier (carves sharp angular Genshin granite rock planes!)
tex_vor = bpy.data.textures.new("T_RockCleavage_Voronoi", type='VORONOI')
tex_vor.noise_scale = 8.5
tex_vor.distance_metric = 'DISTANCE'
tex_vor.weight_1 = -1.0
tex_vor.weight_2 = 1.0  # F2 - F1 sharp rock fracture ridges!

# Vertex group so Z=0 bottom perimeter stays 100% flat & clean (zero black rim!)
vg = mtn_obj.vertex_groups.new(name="Mountain_Body")
for v in mesh_mtn.vertices:
    w = min(1.0, max(0.0, (v.co.z - 0.8) / 6.0))
    if w > 0.0:
        vg.add([v.index], w, 'REPLACE')

disp = mtn_obj.modifiers.new("RockCleavage_Displace", "DISPLACE")
disp.texture = tex_vor
disp.texture_coords = 'OBJECT'
disp.direction = 'NORMAL'
disp.strength = 2.6
disp.mid_level = 0.35
disp.vertex_group = "Mountain_Body"

# EdgeSplit at 38 deg gives crisp sharp rock facet shading & eliminates black shading along bottom base!
es = mtn_obj.modifiers.new("CrispRockEdges", "EDGE_SPLIT")
es.split_angle = math.radians(38.0)

link_obj(mtn_obj)

# ==============================================================================
# 2. FLOATING CARVED SAL VINDAGNYR COLUMN FRAGMENTS ORBITING THE NAIL
# ==============================================================================
def make_carved_fractured_column(name, loc, length, width, rot_deg, has_capital=True, seed_val=1):
    cbm = bmesh.new()
    random.seed(seed_val)
    hw = width * 0.5
    hl = length * 0.5

    side_u      = [-1.0, -0.68, -0.62, -0.14, -0.08, 0.08, 0.14, 0.62, 0.68, 1.0]
    side_inward = [ 0.0,  0.0,   0.055, 0.055, 0.0,  0.0,  0.055,0.055,0.0,  0.0]

    perim_2d = []
    for idx in range(len(side_u) - 1):
        u, inw = side_u[idx], side_inward[idx] * width
        perim_2d.append((u * hw, -hw + inw))
    for idx in range(len(side_u) - 1):
        u, inw = side_u[idx], side_inward[idx] * width
        perim_2d.append((hw - inw, u * hw))
    for idx in range(len(side_u) - 1):
        u, inw = -side_u[idx], side_inward[idx] * width
        perim_2d.append((u * hw, hw - inw))
    for idx in range(len(side_u) - 1):
        u, inw = -side_u[idx], side_inward[idx] * width
        perim_2d.append((-hw + inw, u * hw))

    n_p = len(perim_2d)
    n_z_steps = 8
    rings_c = []
    slope_x = random.uniform(-0.28, 0.28)
    slope_y = random.uniform(-0.24, 0.24)
    slope_top_x = 0.0 if has_capital else random.uniform(-0.26, 0.26)

    for zs in range(n_z_steps + 1):
        t = zs / n_z_steps
        ring = []
        for px, py in perim_2d:
            zb = -hl + px * slope_x + py * slope_y + 0.10 * math.sin(px * 2.8 + py * 2.5 + seed_val)
            zt = hl if has_capital else (hl + px * slope_top_x + 0.10 * math.cos(px * 2.6 - py * 3.0))
            z = zb + (zt - zb) * t
            ring.append(cbm.verts.new((px, py, z)))
        rings_c.append(ring)

    for zs in range(n_z_steps):
        for i in range(n_p):
            ni = (i + 1) % n_p
            cbm.faces.new((rings_c[zs][i], rings_c[zs][ni], rings_c[zs+1][ni], rings_c[zs+1][i]))
    cbm.faces.new(list(reversed(rings_c[0])))
    cbm.faces.new(rings_c[-1])

    if has_capital:
        tiers = [
            (hl + width * 0.06, width * 1.12, width * 0.12),
            (hl + width * 0.19, width * 1.24, width * 0.14),
            (hl + width * 0.39, width * 1.32, width * 0.26),
            (hl + width * 0.59, width * 1.46, width * 0.15),
        ]
        for tz, tw, th in tiers:
            bmesh.ops.create_cube(cbm, size=1.0, matrix=Matrix.Translation((0, 0, tz)) @ Matrix.Diagonal((tw, tw, th, 1.0)))
        fz = hl + width * 0.39
        fw = width * 0.67
        for rot_k in range(4):
            rm = Matrix.Rotation(rot_k * math.pi * 0.5, 4, 'Z')
            for dx in (-width * 0.30, 0.0, width * 0.30):
                m_d = rm @ Matrix.Translation((dx, fw, fz)) @ Matrix.Rotation(math.pi * 0.25, 4, 'Y') @ Matrix.Diagonal((width * 0.15, width * 0.05, width * 0.15, 1.0))
                bmesh.ops.create_cube(cbm, size=1.0, matrix=m_d)

    bmesh.ops.recalc_face_normals(cbm, faces=cbm.faces)
    cm = bpy.data.meshes.new(name + "_Mesh")
    cbm.to_mesh(cm); cbm.free()
    co = bpy.data.objects.new(name, cm)
    co.location = loc
    co.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    co.data.materials.append(mat_clay_ruin)
    bev = co.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.035
    bev.segments = 2
    bev.limit_method = 'ANGLE'
    link_obj(co)

orbit_chunks = [
    ("SM_OrbitColumn_01_Cap",    ( 11.2,  -5.8, 61.5), 3.4, 1.55, ( 66,  24, -35), True,  1),
    ("SM_OrbitColumn_02_Shaft",  (  7.2,  -3.5, 67.2), 3.0, 1.35, ( 82, -14,  18), False, 2),
    ("SM_OrbitColumn_03_LeftCap",( -9.8,  -2.5, 65.0), 2.9, 1.40, ( 58, -28,  42), True,  3),
    ("SM_OrbitColumn_04_LeftLo", ( -8.5,  -1.8, 59.5), 2.3, 1.20, ( 74,  18,  25), False, 4),
    ("SM_OrbitColumn_05_High",   (  6.2,   4.2, 73.5), 2.6, 1.25, (-62,  24, -20), True,  5),
]
for spec in orbit_chunks:
    make_carved_fractured_column(*spec)

# ==============================================================================
# 3. CLEAN STUDIO WHITE-MODEL LIGHTING & DUAL CAMERAS
# ==============================================================================
world = bpy.context.scene.world or bpy.data.worlds.new("WhiteModel_World")
bpy.context.scene.world = world
wnt = world.node_tree
wnt.nodes.clear()
w_out = wnt.nodes.new("ShaderNodeOutputWorld")
bg = wnt.nodes.new("ShaderNodeBackground")
bg.inputs["Color"].default_value = (0.16, 0.18, 0.22, 1.0)
bg.inputs["Strength"].default_value = 0.90
wnt.links.new(bg.outputs["Background"], w_out.inputs["Surface"])

for obj in list(col_rig.objects):
    if obj.type in ('LIGHT', 'CAMERA') and obj.name != "Hero_Camera":
        bpy.data.objects.remove(obj, do_unlink=True)

def add_sun(name, rot_deg, energy, color, angle_deg=2.0):
    ld = bpy.data.lights.new(name, type='SUN')
    ld.energy = energy
    ld.color = color
    ld.angle = math.radians(angle_deg)
    lo = bpy.data.objects.new(name, ld)
    lo.rotation_euler = Euler(tuple(math.radians(a) for a in rot_deg), 'XYZ')
    col_rig.objects.link(lo)

add_sun("Key_WhiteModel",  (56, -20, -54), 3.4, (1.0, 0.99, 0.97), 1.8)
add_sun("Fill_WhiteModel", (68,  12,  45), 1.0, (0.86, 0.92, 1.0), 6.0)
add_sun("Rim_WhiteModel",  (38,   0, 168), 1.5, (0.94, 0.97, 1.0), 3.0)

# Camera 1: Clean Front Silhouette framing BOTH full Dragonspine massif & full Skyfrost Nail!
cam = bpy.data.objects["Hero_Camera"]
cam.data.lens = 30.0
cam.data.clip_end = 1000.0
cam.location = (-3.0, -152.0, 42.0)
cam.rotation_euler = (Vector((-2.0, 0.0, 48.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()

# Camera 2: Elevated 3/4 view showing full clean standalone mountain + full floating nail!
cam2_data = bpy.data.cameras.new("ThreeQuarter_Camera")
cam2_data.lens = 28.0
cam2_data.clip_end = 1000.0
cam2_obj = bpy.data.objects.new("ThreeQuarter_Camera", cam2_data)
cam2_obj.location = (78.0, -128.0, 82.0)
cam2_obj.rotation_euler = (Vector((-2.0, 0.0, 42.0)) - cam2_obj.location).to_track_quat('-Z', 'Y').to_euler()
col_rig.objects.link(cam2_obj)

scene = bpy.context.scene
scene.camera = cam
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 18
scene.cycles.use_denoising = True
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

bpy.ops.wm.save_as_mainfile(filepath=r"D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene.blend")
depsgraph = bpy.context.evaluated_depsgraph_get()
total_tris = 0
for obj in bpy.data.objects:
    if obj.type == 'MESH':
        ev = obj.evaluated_get(depsgraph)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        total_tris += len(me.loop_triangles)
        ev.to_mesh_clear()
print(f"V3 Standalone Dragonspine Massif saved! Total Tris: {total_tris}")
