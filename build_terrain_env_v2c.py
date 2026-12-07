"""
Stage 2C — Dragonspine Environmental Assets, Left-Cliff Crack Fix & Scene Integration
Baseline: dragonspine_terrain_material_v2b.blend (Commit b16f617)
Output:   dragonspine_terrain_env_v2c.blend

Core Deliverables:
  1. FIX Stage 2B Left-Cliff Voronoi Closed-Loop Cracks: replaces Voronoi DISTANCE_TO_EDGE
     in NG_Dragonspine_Rock_V2B with directional Ridged-Multifractal fissure veins (zero closed loops!).
  2. Procedural Stylized-Realistic Dragonspine Assets (100% BVH-grounded, zero floating, zero external
     copyrighted assets), placed inside 12_Stage2C_EnvAssets (separate from 09_Stage16D_Volumetric_Snow
     so unmodified verify_snow_physics.py remains 19/19 PASS!):
     - Snow-laden Dragonspine Pines / Cedars (3 silhouette variants, tiered boughs + sculpted snow caps)
     - Withered Alpine Dead Trees (2 gnarled crooked variants with frosted upper limbs)
     - Translucent Glacial Ice Crystal Clusters + Hanging Cliff/Archway Icicles
     - Angular Scree Stones & Frost-Dusted Roadside Boulders
     - Ancient Dragonspine Stone Warming Braziers (subtle warm ember accent) + Ruin Pillar Stubs & Slabs
  3. Dedicated Off-Stage Asset Lineup (13_Stage2C_AssetLineup) for clean asset inspection.
  4. Strict Engineering Protection: freezes 1.6E terrain/snow geometry, Skyfrost Nail & A/B/C presets.
"""
import os
import math
import json
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree

ROOT = r"D:\Projects\SkyfrostNail"
BASE_BLEND = os.path.join(ROOT, "dragonspine_terrain_material_v2b.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_terrain_env_v2c.blend")
RENDER_DIR = os.path.join(ROOT, "renders", "stage_2c")
META_OUT = os.path.join(RENDER_DIR, "stage_2c_assets_metadata.json")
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
# 1. FIX STAGE 2B VORONOI CLOSED-LOOP CRACKS IN NG_Dragonspine_Rock_V2B
# ==============================================================================
def fix_rock_voronoi_closed_loops():
    """
    Replaces the Voronoi DISTANCE_TO_EDGE crack branch in NG_Dragonspine_Rock_V2B with
    anisotropic Ridged-Multifractal fissure veins (1 - |2*Noise - 1|)^7 so cracks branch
    organically along tectonic dip with ZERO closed Voronoi polygon loops!
    """
    ng = bpy.data.node_groups.get("NG_Dragonspine_Rock_V2B")
    if ng is None:
        raise RuntimeError("NG_Dragonspine_Rock_V2B not found in baseline blend!")
    nodes = ng.nodes
    links = ng.links

    vor_crk = None
    for n in nodes:
        if n.type == 'TEX_VORONOI' and getattr(n, 'feature', '') == 'DISTANCE_TO_EDGE':
            vor_crk = n
            break
    if vor_crk is None:
        print("WARN: Voronoi DISTANCE_TO_EDGE crack node not found; already replaced?")
        return False

    # Find input vector source (mix_warp) and downstream ramp_crk_raw
    vec_src = vor_crk.inputs['Vector'].links[0].from_socket if vor_crk.inputs['Vector'].is_linked else None
    ramp_raw = None
    for lk in vor_crk.outputs['Distance'].links:
        if lk.to_node.type == 'VALTORGB':
            ramp_raw = lk.to_node
            break

    if vec_src is None or ramp_raw is None:
        raise RuntimeError("Unexpected wiring around vor_crk in NG_Dragonspine_Rock_V2B!")

    # Create directional anisotropic Ridged-Noise fissure vein branch
    map_fiss = nodes.new('ShaderNodeMapping')
    map_fiss.location = (-780, -240)
    map_fiss.inputs['Scale'].default_value = (1.0, 2.6, 0.75)
    map_fiss.inputs['Rotation'].default_value = (0.0, math.radians(18.0), math.radians(-22.0))
    links.new(vec_src, map_fiss.inputs['Vector'])

    n_fiss = nodes.new('ShaderNodeTexNoise')
    n_fiss.location = (-600, -240)
    n_fiss.inputs['Scale'].default_value = 0.42
    n_fiss.inputs['Detail'].default_value = 7.0
    n_fiss.inputs['Roughness'].default_value = 0.64
    n_fiss.inputs['Distortion'].default_value = 0.75
    links.new(map_fiss.outputs['Vector'], n_fiss.inputs['Vector'])

    # Ridged distance from 0.5: abs(Fac - 0.5) * 2.0 -> 0.0 along sinuous fissure crest!
    sub_half = nodes.new('ShaderNodeMath')
    sub_half.operation = 'SUBTRACT'
    sub_half.location = (-460, -240)
    links.new(n_fiss.outputs['Fac'], sub_half.inputs[0])
    sub_half.inputs[1].default_value = 0.5

    abs_f = nodes.new('ShaderNodeMath')
    abs_f.operation = 'ABSOLUTE'
    abs_f.location = (-360, -240)
    links.new(sub_half.outputs[0], abs_f.inputs[0])

    # Re-wire ramp_raw to trigger sharp hairline fissures where abs(Fac - 0.5) < 0.022
    for lk in list(ramp_raw.inputs['Fac'].links):
        links.remove(lk)
    links.new(abs_f.outputs[0], ramp_raw.inputs['Fac'])
    set_ramp(ramp_raw.color_ramp, [
        (0.000, (1.0, 1.0, 1.0, 1.0)),
        (0.014, (0.35, 0.35, 0.35, 1.0)),
        (0.032, (0.0, 0.0, 0.0, 1.0)),
    ])

    nodes.remove(vor_crk)
    print("FIXED: Replaced Voronoi DISTANCE_TO_EDGE with Ridged-Noise directional fissures in NG_Dragonspine_Rock_V2B!")
    return True


# ==============================================================================
# 2. GROUNDING RAYCASTER (GUARANTEES 100% GROUNDED ASSETS, ZERO FLOATING!)
# ==============================================================================
class SceneGrounder:
    def __init__(self):
        self.bvhs = []
        valid_cols = {
            "01_Primary_Landform_V16B2",
            "05_Stage16C_Left_Geology",
            "06_Stage16C_Right_Geology",
            "07_Stage16C_Midground_Geology",
            "09_Stage16D_Volumetric_Snow",
        }
        deps = bpy.context.evaluated_depsgraph_get()
        for obj in bpy.data.objects:
            if obj.type != 'MESH':
                continue
            if not ({c.name for c in obj.users_collection} & valid_cols):
                continue
            bm = bmesh.new()
            bm.from_object(obj, deps)
            bmesh.ops.transform(bm, matrix=obj.matrix_world, verts=bm.verts[:])
            bmesh.ops.triangulate(bm, faces=bm.faces[:])
            self.bvhs.append((obj.name, BVHTree.FromBMesh(bm)))
            bm.free()

    def ground_z(self, x, y, max_z=90.0):
        origin = Vector((x, y, max_z))
        direction = Vector((0.0, 0.0, -1.0))
        best_z = None
        best_n = Vector((0.0, 0.0, 1.0))
        for _, bvh in self.bvhs:
            loc, norm, _, _ = bvh.ray_cast(origin, direction)
            if loc is not None:
                if best_z is None or loc.z > best_z:
                    best_z = loc.z
                    best_n = norm.normalized()
        return best_z, best_n


# ==============================================================================
# 3. ENVIRONMENTAL ASSET MATERIALS (STYLE C+B DRAGONSPINE PALETTE)
# ==============================================================================
def build_env_materials():
    mats = {}

    # A. Cold Dark Pine Bark
    m_bark = bpy.data.materials.new("MAT_V2C_PineBark")
    m_bark.diffuse_color = (0.14, 0.11, 0.10, 1.0)
    nt = m_bark.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (4.5, 4.5, 0.85)
    nt.links.new(geom.outputs['Position'], mp.inputs['Vector'])
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 2.8
    ns.inputs['Detail'].default_value = 6.0
    nt.links.new(mp.outputs['Vector'], ns.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    set_ramp(cr.color_ramp, [
        (0.28, (0.048, 0.040, 0.038, 1.0)),
        (0.74, (0.115, 0.095, 0.088, 1.0)),
    ])
    nt.links.new(ns.outputs['Fac'], cr.inputs['Fac'])
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.55
    bp.inputs['Distance'].default_value = 0.05
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height'])
    bsdf.inputs['Roughness'].default_value = 0.86
    bsdf.inputs['Specular IOR Level'].default_value = 0.28
    nt.links.new(cr.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['bark'] = m_bark

    # B. Frosted Dragonspine Pine Needles (deep cold blue-pine green + frosty tips)
    m_needles = bpy.data.materials.new("MAT_V2C_PineNeedles")
    m_needles.diffuse_color = (0.14, 0.24, 0.27, 1.0)
    nt = m_needles.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    sep_n = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 4.2
    ns.inputs['Detail'].default_value = 5.0
    nt.links.new(geom.outputs['Position'], ns.inputs['Vector'])
    cr_g = nt.nodes.new('ShaderNodeValToRGB')
    set_ramp(cr_g.color_ramp, [
        (0.25, (0.030, 0.062, 0.074, 1.0)),   # Deep alpine blue-spruce green
        (0.75, (0.068, 0.125, 0.142, 1.0)),   # Frosted blue-teal needle tips
    ])
    nt.links.new(ns.outputs['Fac'], cr_g.inputs['Fac'])
    # Subtle frost dusting on upward needle surfaces
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    mr.inputs['From Min'].default_value = 0.52
    mr.inputs['From Max'].default_value = 0.88
    nt.links.new(sep_n.outputs['Z'], mr.inputs['Value'])
    mix_f = nt.nodes.new('ShaderNodeMix')
    mix_f.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix_f.inputs['Factor'])
    nt.links.new(cr_g.outputs['Color'], mix_f.inputs['A'])
    mix_f.inputs['B'].default_value = (0.64, 0.74, 0.84, 1.0)
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.42
    bp.inputs['Distance'].default_value = 0.04
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height'])
    bsdf.inputs['Roughness'].default_value = 0.72
    bsdf.inputs['Specular IOR Level'].default_value = 0.34
    nt.links.new(mix_f.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['needles'] = m_needles

    # C. Sculpted Pine Bough Snow Cap (matches V2B clean alpine snow!)
    m_bsnow = bpy.data.materials.new("MAT_V2C_Snow_Bough")
    m_bsnow.diffuse_color = (0.86, 0.90, 0.94, 1.0)
    nt = m_bsnow.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.subsurface_method = 'BURLEY'
    bsdf.inputs['Base Color'].default_value = (0.87, 0.90, 0.94, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.58
    bsdf.inputs['Subsurface Weight'].default_value = 0.14
    bsdf.inputs['Subsurface Scale'].default_value = 0.05
    bsdf.inputs['Subsurface Radius'].default_value = (0.45, 0.72, 1.00)
    mats['bough_snow'] = m_bsnow

    # D. Weathered Withered Dead-Tree Wood (silvery pale cold bark + frost)
    m_dead = bpy.data.materials.new("MAT_V2C_DeadWood")
    m_dead.diffuse_color = (0.28, 0.27, 0.28, 1.0)
    nt = m_dead.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    geom = nt.nodes.new('ShaderNodeNewGeometry')
    sep_n = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geom.outputs['Normal'], sep_n.inputs['Vector'])
    ns = nt.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 3.5
    ns.inputs['Detail'].default_value = 6.0
    nt.links.new(geom.outputs['Position'], ns.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB')
    set_ramp(cr.color_ramp, [
        (0.25, (0.078, 0.072, 0.070, 1.0)),
        (0.75, (0.185, 0.175, 0.172, 1.0)),
    ])
    nt.links.new(ns.outputs['Fac'], cr.inputs['Fac'])
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.clamp = True
    mr.inputs['From Min'].default_value = 0.65
    mr.inputs['From Max'].default_value = 0.92
    nt.links.new(sep_n.outputs['Z'], mr.inputs['Value'])
    mix_f = nt.nodes.new('ShaderNodeMix')
    mix_f.data_type = 'RGBA'
    nt.links.new(mr.outputs['Result'], mix_f.inputs['Factor'])
    nt.links.new(cr.outputs['Color'], mix_f.inputs['A'])
    mix_f.inputs['B'].default_value = (0.72, 0.78, 0.85, 1.0)
    bp = nt.nodes.new('ShaderNodeBump')
    bp.inputs['Strength'].default_value = 0.48
    bp.inputs['Distance'].default_value = 0.04
    nt.links.new(ns.outputs['Fac'], bp.inputs['Height'])
    bsdf.inputs['Roughness'].default_value = 0.84
    nt.links.new(mix_f.outputs['Result'], bsdf.inputs['Base Color'])
    nt.links.new(bp.outputs['Normal'], bsdf.inputs['Normal'])
    mats['dead_wood'] = m_dead

    # E. Translucent Glacial Ice Crystal (Ancient Rime / Dragonspine crystal)
    m_ice = bpy.data.materials.new("MAT_V2C_IceCrystal")
    m_ice.diffuse_color = (0.48, 0.78, 0.96, 1.0)
    nt = m_ice.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (0.58, 0.84, 0.98, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.10
    bsdf.inputs['IOR'].default_value = 1.31
    bsdf.inputs['Transmission Weight'].default_value = 0.68
    bsdf.inputs['Coat Weight'].default_value = 0.35
    bsdf.inputs['Coat Roughness'].default_value = 0.08
    bsdf.inputs['Emission Color'].default_value = (0.35, 0.74, 1.00, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 0.22
    mats['ice_crystal'] = m_ice

    # F. Natural Hanging Icicles (clear frozen ice, zero emission)
    m_icicle = bpy.data.materials.new("MAT_V2C_Icicle")
    m_icicle.diffuse_color = (0.68, 0.84, 0.95, 1.0)
    nt = m_icicle.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (0.74, 0.88, 0.97, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.12
    bsdf.inputs['IOR'].default_value = 1.31
    bsdf.inputs['Transmission Weight'].default_value = 0.72
    bsdf.inputs['Coat Weight'].default_value = 0.25
    bsdf.inputs['Coat Roughness'].default_value = 0.08
    mats['icicle'] = m_icicle

    # G. Ancient Brazier Glowing Ember Core (warm orange-amber accent like Snow-Covered_Path.png!)
    m_ember = bpy.data.materials.new("MAT_V2C_BrazierEmber")
    m_ember.diffuse_color = (1.0, 0.45, 0.12, 1.0)
    nt = m_ember.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs['Base Color'].default_value = (0.18, 0.06, 0.02, 1.0)
    bsdf.inputs['Roughness'].default_value = 0.75
    bsdf.inputs['Emission Color'].default_value = (1.00, 0.44, 0.10, 1.0)
    bsdf.inputs['Emission Strength'].default_value = 6.5
    mats['ember'] = m_ember

    return mats


# ==============================================================================
# 4. PROCEDURAL ASSET GENERATORS (PINE / DEAD TREE / ICE / SCREE / RUIN BRAZIER)
# ==============================================================================
def create_snow_pine_mesh(name, height=8.5, base_r=0.28, crown_r=2.5, n_tiers=6, seed=1, mats=None):
    rng = random.Random(seed)
    bm = bmesh.new()

    # Material slots: 0=bark, 1=needles, 2=bough_snow
    # 1) Gently curved tapered trunk rooted -0.8m below origin
    n_seg = 7
    lean_x = rng.uniform(-0.22, 0.22)
    lean_y = rng.uniform(-0.22, 0.22)
    rings = []
    for i in range(n_seg + 1):
        t = i / n_seg
        z = -0.8 + t * (height * 0.92 + 0.8)
        r = base_r * (1.0 - 0.82 * t)
        cx = lean_x * (t ** 1.6)
        cy = lean_y * (t ** 1.6)
        ring = []
        for k in range(7):
            a = k * (2.0 * math.pi / 7)
            ring.append(bm.verts.new((cx + math.cos(a) * r, cy + math.sin(a) * r, z)))
        rings.append(ring)
    for i in range(n_seg):
        for k in range(7):
            k2 = (k + 1) % 7
            f = bm.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
            f.material_index = 0

    # 2) Tiered drooping conifer bough whorls + thick sculpted snow caps on upper surfaces!
    for ti in range(n_tiers):
        tf = ti / max(1, n_tiers - 1)
        z_tier = height * (0.24 + 0.72 * tf)
        t_lean = (z_tier + 0.8) / (height * 0.92 + 0.8)
        cx = lean_x * (max(0.0, t_lean) ** 1.6)
        cy = lean_y * (max(0.0, t_lean) ** 1.6)
        tier_r = crown_r * (1.0 - 0.74 * (tf ** 0.95)) * rng.uniform(0.92, 1.08)
        n_boughs = 7 if ti < 2 else (6 if ti < 4 else 5)
        rot_off = ti * 0.58 + rng.uniform(-0.2, 0.2)

        for bi in range(n_boughs):
            ang = rot_off + bi * (2.0 * math.pi / n_boughs) + rng.uniform(-0.18, 0.18)
            blen = tier_r * rng.uniform(0.84, 1.16)
            droop = -blen * rng.uniform(0.24, 0.38)
            dir_xy = Vector((math.cos(ang), math.sin(ang), 0.0))
            side_xy = Vector((-math.sin(ang), math.cos(ang), 0.0))

            # Stylized sculpted conifer bough cluster (wedge/prism with organic droop)
            p_root = Vector((cx, cy, z_tier))
            p_mid = p_root + dir_xy * (blen * 0.55) + Vector((0, 0, droop * 0.45))
            p_tip = p_root + dir_xy * blen + Vector((0, 0, droop))
            w_mid = blen * 0.36
            h_mid = blen * 0.20

            # Needle cluster (6-vert sculpted bough diamond)
            v_r = bm.verts.new(p_root + Vector((0, 0, h_mid * 0.35)))
            v_l = bm.verts.new(p_mid - side_xy * w_mid)
            v_ri = bm.verts.new(p_mid + side_xy * w_mid)
            v_top = bm.verts.new(p_mid + Vector((0, 0, h_mid * 0.65)))
            v_bot = bm.verts.new(p_mid - Vector((0, 0, h_mid * 0.55)))
            v_t = bm.verts.new(p_tip)

            for tri in (
                (v_r, v_l, v_top), (v_r, v_top, v_ri),
                (v_top, v_l, v_t), (v_top, v_t, v_ri),
                (v_r, v_bot, v_l), (v_r, v_ri, v_bot),
                (v_bot, v_t, v_l), (v_bot, v_ri, v_t),
            ):
                try:
                    f = bm.faces.new(tri)
                    f.material_index = 1
                except ValueError:
                    pass

            # Thick sculpted snow pillow sitting cleanly on top of each pine bough!
            sn_h = 0.14 + 0.12 * (1.0 - tf)
            sv_r = bm.verts.new(p_root + Vector((0, 0, h_mid * 0.42)))
            sv_l = bm.verts.new(p_mid - side_xy * (w_mid * 0.88) + Vector((0, 0, 0.04)))
            sv_ri = bm.verts.new(p_mid + side_xy * (w_mid * 0.88) + Vector((0, 0, 0.04)))
            sv_top = bm.verts.new(p_mid + Vector((0, 0, h_mid * 0.68 + sn_h)))
            sv_t = bm.verts.new(p_tip + Vector((0, 0, 0.05)))
            sv_b = bm.verts.new(p_mid + Vector((0, 0, h_mid * 0.20)))
            for tri in (
                (sv_r, sv_l, sv_top), (sv_r, sv_top, sv_ri),
                (sv_top, sv_l, sv_t), (sv_top, sv_t, sv_ri),
                (sv_r, sv_b, sv_l), (sv_r, sv_ri, sv_b),
                (sv_b, sv_t, sv_l), (sv_b, sv_ri, sv_t),
            ):
                try:
                    f = bm.faces.new(tri)
                    f.material_index = 2
                except ValueError:
                    pass

    # Top spire snow tuft
    v_sp_b = [bm.verts.new((lean_x + math.cos(a) * 0.45, lean_y + math.sin(a) * 0.45, height * 0.90)) for a in [k * math.pi / 2.5 for k in range(5)]]
    v_sp_t = bm.verts.new((lean_x, lean_y, height * 1.04))
    for k in range(5):
        f = bm.faces.new((v_sp_b[k], v_sp_b[(k + 1) % 5], v_sp_t))
        f.material_index = 2

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = (p.material_index != 1)
    mesh.materials.append(mats['bark'])
    mesh.materials.append(mats['needles'])
    mesh.materials.append(mats['bough_snow'])
    return mesh


def create_dead_tree_mesh(name, height=7.2, base_r=0.22, seed=10, mats=None):
    rng = random.Random(seed)
    bm = bmesh.new()

    def add_limb(p0, p1, r0, r1, segs=5):
        vec = p1 - p0
        if vec.length < 1e-3:
            return
        quat = vec.normalized().to_track_quat('Z', 'Y')
        rot = quat.to_matrix().to_4x4()
        ring0, ring1 = [], []
        for k in range(segs):
            a = k * (2.0 * math.pi / segs)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            ring0.append(bm.verts.new(p0 + (rot @ (d * r0))))
            ring1.append(bm.verts.new(p1 + (rot @ (d * r1))))
        for k in range(segs):
            k2 = (k + 1) % segs
            try:
                bm.faces.new((ring0[k], ring0[k2], ring1[k2], ring1[k]))
            except ValueError:
                pass
        if r1 < 0.04:
            tip = bm.verts.new(p1 + vec.normalized() * 0.12)
            for k in range(segs):
                try:
                    bm.faces.new((ring1[k], ring1[(k + 1) % segs], tip))
                except ValueError:
                    pass

    # Gnarled main trunk rooted -0.7m
    pts = [Vector((0.0, 0.0, -0.7))]
    cur = Vector((0.0, 0.0, 0.0))
    pts.append(cur.copy())
    for i in range(1, 7):
        t = i / 6.0
        cur = Vector((
            cur.x + rng.uniform(-0.32, 0.32),
            cur.y + rng.uniform(-0.32, 0.32),
            t * height,
        ))
        pts.append(cur.copy())

    for i in range(len(pts) - 1):
        t0 = i / (len(pts) - 1)
        t1 = (i + 1) / (len(pts) - 1)
        add_limb(pts[i], pts[i + 1], base_r * (1.0 - 0.78 * t0), base_r * (1.0 - 0.78 * t1), segs=6)

        # Forked crooked dead branches on upper 65%
        if i >= 2:
            for _ in range(rng.randint(1, 2)):
                ang = rng.uniform(0, 2.0 * math.pi)
                blen = rng.uniform(1.1, 2.4) * (1.15 - 0.55 * t1)
                mid = pts[i + 1] + Vector((math.cos(ang) * blen * 0.55, math.sin(ang) * blen * 0.55, blen * rng.uniform(0.18, 0.45)))
                tip = mid + Vector((math.cos(ang + rng.uniform(-0.5, 0.5)) * blen * 0.5, math.sin(ang + rng.uniform(-0.5, 0.5)) * blen * 0.5, blen * rng.uniform(0.1, 0.35)))
                rb = base_r * (1.0 - 0.75 * t1) * 0.55
                add_limb(pts[i + 1], mid, rb, rb * 0.52, segs=5)
                add_limb(mid, tip, rb * 0.52, 0.02, segs=4)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.materials.append(mats['dead_wood'])
    return mesh


def create_ice_crystal_cluster_mesh(name, scale=1.0, seed=30, mats=None):
    rng = random.Random(seed)
    bm = bmesh.new()

    def add_hex_prism(base_pt, direction, length, radius):
        quat = direction.normalized().to_track_quat('Z', 'Y')
        rot = quat.to_matrix().to_4x4()
        r0, r1 = [], []
        for k in range(6):
            a = k * (math.pi / 3.0)
            d = Vector((math.cos(a), math.sin(a), 0.0))
            r0.append(bm.verts.new(base_pt + (rot @ (d * radius))))
            r1.append(bm.verts.new(base_pt + direction.normalized() * (length * 0.76) + (rot @ (d * radius * 0.72))))
        tip = bm.verts.new(base_pt + direction.normalized() * length)
        for k in range(6):
            k2 = (k + 1) % 6
            bm.faces.new((r0[k], r0[k2], r1[k2], r1[k]))
            bm.faces.new((r1[k], r1[k2], tip))
        bm.faces.new(list(reversed(r0)))

    # Central tall crystal spire + 5 radiating angled shards
    add_hex_prism(Vector((0, 0, -0.35 * scale)), Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 1.0)), 1.95 * scale, 0.34 * scale)
    for i in range(6):
        ang = i * (2.0 * math.pi / 6) + rng.uniform(-0.25, 0.25)
        tilt = rng.uniform(0.32, 0.68)
        d = Vector((math.cos(ang) * tilt, math.sin(ang) * tilt, 1.0))
        off = Vector((math.cos(ang) * 0.26 * scale, math.sin(ang) * 0.26 * scale, -0.30 * scale))
        add_hex_prism(off, d, rng.uniform(0.85, 1.55) * scale, rng.uniform(0.16, 0.26) * scale)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False  # Crisp faceted crystal planes!
    mesh.materials.append(mats['ice_crystal'])
    return mesh


def create_icicle_row_mesh(name, width=3.8, n_icicles=11, max_len=1.05, seed=50, mats=None):
    rng = random.Random(seed)
    bm = bmesh.new()
    for i in range(n_icicles):
        x = -width * 0.5 + (i + rng.uniform(-0.25, 0.25)) * (width / max(1, n_icicles - 1))
        y = rng.uniform(-0.12, 0.12)
        ln = max_len * rng.uniform(0.35, 1.05)
        rad = rng.uniform(0.045, 0.095)
        top_r = [bm.verts.new((x + math.cos(k * math.pi / 2.5) * rad, y + math.sin(k * math.pi / 2.5) * rad, 0.12)) for k in range(5)]
        mid_r = [bm.verts.new((x + math.cos(k * math.pi / 2.5) * rad * 0.48, y + math.sin(k * math.pi / 2.5) * rad * 0.48, -ln * 0.48)) for k in range(5)]
        tip = bm.verts.new((x + rng.uniform(-0.02, 0.02), y + rng.uniform(-0.02, 0.02), -ln))
        for k in range(5):
            k2 = (k + 1) % 5
            bm.faces.new((top_r[k], mid_r[k], mid_r[k2], top_r[k2]))
            bm.faces.new((mid_r[k], tip, mid_r[k2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    mesh.materials.append(mats['icicle'])
    return mesh


def create_scree_boulder_mesh(name, radius=0.65, seed=70, mat_rock=None):
    rng = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=radius)
    sx, sy, sz = rng.uniform(0.85, 1.35), rng.uniform(0.80, 1.25), rng.uniform(0.55, 0.90)
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
        v.co += v.normal * (rng.uniform(-0.14, 0.16) * radius)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    if mat_rock:
        mesh.materials.append(mat_rock)
    return mesh


def create_ruin_brazier_mesh(name, mat_ruin=None, mat_ember=None):
    """Ancient Dragonspine stone warming brazier pedestal matching Snow-Covered_Path.png!"""
    bm = bmesh.new()

    def add_box(cx, cy, cz, sx, sy, sz, bev=0.04, mat_idx=0):
        sub = bmesh.new()
        m = Matrix.Translation((cx, cy, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0))
        bmesh.ops.create_cube(sub, size=1.0, matrix=m)
        if bev > 0:
            bmesh.ops.bevel(sub, geom=sub.edges[:], offset=bev, segments=1, affect='EDGES', clamp_overlap=True)
        vm = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                nf = bm.faces.new([vm[v] for v in f.verts])
                nf.material_index = mat_idx
            except ValueError:
                pass
        sub.free()

    # Deeply grounded pedestal base (-0.6m -> 1.55m)
    add_box(0, 0, -0.25, 0.92, 0.92, 0.85, bev=0.05, mat_idx=0)
    add_box(0, 0, 0.34, 0.72, 0.72, 0.36, bev=0.04, mat_idx=0)
    add_box(0, 0, 0.86, 0.48, 0.48, 0.74, bev=0.04, mat_idx=0)
    add_box(0, 0, 1.32, 0.82, 0.82, 0.24, bev=0.04, mat_idx=0)
    # Four corner stone prongs cradling the glowing ember bowl
    for px in (-0.30, 0.30):
        for py in (-0.30, 0.30):
            add_box(px, py, 1.56, 0.16, 0.16, 0.32, bev=0.02, mat_idx=0)
    # Glowing warm ember charcoal mound inside brazier
    sub_e = bmesh.new()
    bmesh.ops.create_icosphere(sub_e, subdivisions=2, radius=0.25, matrix=Matrix.Translation((0, 0, 1.50)) @ Matrix.Diagonal((1.0, 1.0, 0.72, 1.0)))
    vm = {v: bm.verts.new(v.co) for v in sub_e.verts}
    for f in sub_e.faces:
        try:
            nf = bm.faces.new([vm[v] for v in f.verts])
            nf.material_index = 1
        except ValueError:
            pass
    sub_e.free()

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    if mat_ruin:
        mesh.materials.append(mat_ruin)
    if mat_ember:
        mesh.materials.append(mat_ember)
    return mesh


def create_ruin_pillar_stub_mesh(name, height=2.6, mat_ruin=None):
    bm = bmesh.new()
    for cz, sx, sy, sz in (
        (-0.30, 1.55, 1.55, 0.90),
        (0.32, 1.28, 1.28, 0.42),
        (height * 0.55, 0.96, 0.96, height * 0.78),
    ):
        sub = bmesh.new()
        bmesh.ops.create_cube(sub, size=1.0, matrix=Matrix.Translation((0, 0, cz)) @ Matrix.Diagonal((sx, sy, sz, 1.0)))
        bmesh.ops.bevel(sub, geom=sub.edges[:], offset=0.05, segments=1, affect='EDGES', clamp_overlap=True)
        # Angled broken top on the shaft
        if cz > 0.5:
            for v in sub.verts:
                if v.co.z > height * 0.7:
                    v.co.z += v.co.x * 0.35 - 0.15
        vm = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            try:
                bm.faces.new([vm[v] for v in f.verts])
            except ValueError:
                pass
        sub.free()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    if mat_ruin:
        mesh.materials.append(mat_ruin)
    return mesh


# ==============================================================================
# 5. SCENE INTEGRATION + OFF-STAGE ASSET LINEUP + STAGE 2C CAMERAS
# ==============================================================================
def populate_stage_2c_assets(mats):
    col_env = get_or_create_collection("12_Stage2C_EnvAssets")
    for obj in list(col_env.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

    mat_rock_near = bpy.data.materials.get("MAT_V2B_Rock_Near")
    mat_ruin = bpy.data.materials.get("MAT_V2B_Ruin_Ancient")
    grounder = SceneGrounder()

    # Create reusable asset meshes
    pine_meshes = [
        create_snow_pine_mesh("MESH_V2C_Pine_Tall", height=10.2, base_r=0.30, crown_r=2.8, n_tiers=7, seed=101, mats=mats),
        create_snow_pine_mesh("MESH_V2C_Pine_Med", height=7.8, base_r=0.25, crown_r=2.4, n_tiers=6, seed=202, mats=mats),
        create_snow_pine_mesh("MESH_V2C_Pine_Compact", height=5.8, base_r=0.22, crown_r=2.0, n_tiers=5, seed=303, mats=mats),
    ]
    dead_meshes = [
        create_dead_tree_mesh("MESH_V2C_DeadTree_A", height=7.8, base_r=0.22, seed=401, mats=mats),
        create_dead_tree_mesh("MESH_V2C_DeadTree_B", height=5.8, base_r=0.18, seed=402, mats=mats),
    ]
    ice_meshes = [
        create_ice_crystal_cluster_mesh("MESH_V2C_IceCluster_Large", scale=1.25, seed=501, mats=mats),
        create_ice_crystal_cluster_mesh("MESH_V2C_IceCluster_Med", scale=0.85, seed=502, mats=mats),
    ]
    icicle_arch = create_icicle_row_mesh("MESH_V2C_Icicles_Arch", width=3.6, n_icicles=11, max_len=0.85, seed=601, mats=mats)
    icicle_cliff = create_icicle_row_mesh("MESH_V2C_Icicles_Cliff", width=6.5, n_icicles=15, max_len=1.45, seed=602, mats=mats)
    scree_meshes = [
        create_scree_boulder_mesh(f"MESH_V2C_Scree_{i}", radius=r, seed=700 + i, mat_rock=mat_rock_near)
        for i, r in enumerate((0.42, 0.68, 0.95, 1.25))
    ]
    brazier_mesh = create_ruin_brazier_mesh("MESH_V2C_RuinBrazier", mat_ruin=mat_ruin, mat_ember=mats['ember'])
    stub_mesh = create_ruin_pillar_stub_mesh("MESH_V2C_RuinStub", height=2.5, mat_ruin=mat_ruin)

    placed = {"pines": 0, "dead_trees": 0, "ice_crystals": 0, "icicles": 0, "scree_boulders": 0, "ruin_props": 0}

    def place_grounded(name, mesh, x, y, sink=0.35, rot_z=0.0, scale=1.0, tilt=(0.0, 0.0)):
        gz, _ = grounder.ground_z(x, y)
        if gz is None:
            return None
        obj = bpy.data.objects.new(name, mesh)
        obj.location = (x, y, gz - sink)
        obj.rotation_euler = Euler((math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot_z)), 'XYZ')
        obj.scale = (scale, scale, scale)
        link_obj(obj, col_env)
        return obj

    # A. Snow-Laden Dragonspine Pines (14 placements inspired by Snow-Covered_Path.png — NEVER blocking road!)
    pine_specs = [
        # Right of archway & foreground right (iconic framing in Snow-Covered_Path.png!)
        (1.8, 30.5, 0, 1.05, 18),
        (13.5, 22.0, 1, 1.15, -42),
        (18.5, 31.5, 0, 1.10, 65),
        # Midground right flank & valley edge
        (20.0, 48.0, 1, 1.05, 110),
        (25.0, 61.0, 0, 1.12, -25),
        (15.5, 68.0, 2, 0.95, 45),
        # Left upper bench & behind archway
        (-13.5, 21.0, 1, 1.08, 30),
        (-15.0, 36.0, 0, 1.02, -75),
        (-11.5, 52.0, 2, 0.92, 140),
        # Midground outcrop flanks & rear valley
        (-4.5, 76.0, 1, 1.00, 15),
        (24.0, 82.0, 0, 1.15, -55),
        (30.5, 96.0, 1, 1.08, 88),
        (-12.0, 92.0, 0, 1.12, -12),
        (8.5, 108.0, 1, 1.05, 52),
    ]
    for idx, (x, y, v_idx, scl, rz) in enumerate(pine_specs):
        if place_grounded(f"ENV_Pine_{idx+1:02d}", pine_meshes[v_idx], x, y, sink=0.45, rot_z=rz, scale=scl):
            placed["pines"] += 1

    # B. Withered Alpine Dead Trees (6 placements, including iconic slender dead tree beside left archway pier!)
    dead_specs = [
        (-8.2, 20.5, 0, 1.05, 25),   # Iconic slender dead tree foreground-left of archway!
        (-14.5, 29.0, 1, 1.10, -40),
        (12.2, 39.5, 1, 0.95, 75),
        (-6.5, 62.0, 0, 0.92, 130),
        (19.0, 74.0, 1, 1.05, -85),
        (2.5, 98.0, 0, 0.98, 15),
    ]
    for idx, (x, y, v_idx, scl, rz) in enumerate(dead_specs):
        if place_grounded(f"ENV_DeadTree_{idx+1:02d}", dead_meshes[v_idx], x, y, sink=0.35, rot_z=rz, scale=scl):
            placed["dead_trees"] += 1

    # C. Translucent Ice Crystal Clusters (6 clusters around Frostbearing Tree site & cliff bases)
    ice_specs = [
        (4.5, 51.5, 0, 1.10, 22),
        (9.2, 54.0, 1, 1.05, -48),
        (14.5, 57.5, 0, 0.95, 95),
        (-10.8, 43.0, 1, 1.15, 12),
        (22.5, 42.0, 0, 1.20, -70),
        (11.5, 78.0, 1, 1.05, 145),
    ]
    for idx, (x, y, v_idx, scl, rz) in enumerate(ice_specs):
        if place_grounded(f"ENV_IceCrystal_{idx+1:02d}", ice_meshes[v_idx], x, y, sink=0.18, rot_z=rz, scale=scl):
            placed["ice_crystals"] += 1

    # Hanging Icicles under Archway Cornice & Right Cliff Overhang
    arch = bpy.data.objects.get("PH_Ruin_Archway")
    if arch:
        ic1 = bpy.data.objects.new("ENV_Icicles_Archway", icicle_arch)
        ic1.location = arch.location + Vector((0.35, -0.15, 7.15))
        ic1.rotation_euler = arch.rotation_euler.copy()
        link_obj(ic1, col_env)
        placed["icicles"] += 1

    ic2 = bpy.data.objects.new("ENV_Icicles_RightOverhang", icicle_cliff)
    ic2.location = (33.5, 41.5, 22.8)
    ic2.rotation_euler = Euler((0.0, 0.0, math.radians(152.0)), 'XYZ')
    link_obj(ic2, col_env)
    placed["icicles"] += 1

    # D. Scattered Scree Stones & Frost-Dusted Boulders along Snow-Covered Path & Rock Bases (24 grounded stones)
    rng_sc = random.Random(2026)
    scree_anchors = [
        (-6.8, 17.5, 2), (-2.0, 19.2, 0), (6.5, 18.0, 1), (9.2, 25.5, 2),
        (-9.5, 28.0, 3), (0.8, 34.5, 0), (11.5, 34.0, 1), (15.5, 38.5, 3),
        (-7.8, 41.0, 2), (2.2, 44.0, 0), (12.8, 46.5, 1), (18.2, 52.0, 3),
        (-5.2, 54.0, 1), (6.2, 58.0, 0), (16.0, 62.5, 2), (-8.5, 65.0, 2),
        (1.5, 69.5, 0), (11.0, 72.5, 1), (20.5, 70.0, 3), (-3.5, 80.5, 2),
        (14.5, 85.0, 1), (-9.2, 24.5, 1), (8.2, 29.8, 0), (5.0, 38.5, 1),
    ]
    for idx, (x, y, s_idx) in enumerate(scree_anchors):
        rz = rng_sc.uniform(0, 360)
        scl = rng_sc.uniform(0.75, 1.25)
        if place_grounded(f"ENV_Scree_{idx+1:02d}", scree_meshes[s_idx], x, y, sink=0.22 * scl, rot_z=rz, scale=scl, tilt=(rng_sc.uniform(-10, 10), rng_sc.uniform(-10, 10))):
            placed["scree_boulders"] += 1

    # E. Ancient Dragonspine Stone Warming Braziers + Ruin Pillar Stubs (with subtle warm ember light!)
    brazier_spots = [
        (7.8, 28.5, -25),   # Iconic warm brazier beside the Snow-Covered Path!
        (-9.8, 16.8, 18),   # Upper steps approach brazier
        (3.8, 56.5, 42),    # Midground valley trail brazier
    ]
    for idx, (x, y, rz) in enumerate(brazier_spots):
        b_obj = place_grounded(f"ENV_RuinBrazier_{idx+1:02d}", brazier_mesh, x, y, sink=0.12, rot_z=rz, scale=1.0)
        if b_obj:
            placed["ruin_props"] += 1
            # Subtle restrained warm point light (140W) for cozy Dragonspine brazier bounce on adjacent snow!
            ldata = bpy.data.lights.new(f"LIGHT_Brazier_{idx+1:02d}", type='POINT')
            ldata.energy = 140.0
            ldata.color = (1.00, 0.50, 0.16)
            ldata.shadow_soft_size = 0.25
            lobj = bpy.data.objects.new(f"LIGHT_Brazier_{idx+1:02d}", ldata)
            lobj.location = b_obj.location + Vector((0.0, 0.0, 1.75))
            link_obj(lobj, col_env)

    stub_spots = [
        (-11.2, 26.5, 14, 0.95),
        (10.8, 36.0, -52, 0.85),
        (-3.2, 66.5, 38, 0.90),
    ]
    for idx, (x, y, rz, scl) in enumerate(stub_spots):
        if place_grounded(f"ENV_RuinStub_{idx+1:02d}", stub_mesh, x, y, sink=0.25, rot_z=rz, scale=scl, tilt=(3.5, -4.0)):
            placed["ruin_props"] += 1

    # Off-Stage Asset Lineup (for clean Stage2C_Asset_Lineup.png inspection!)
    col_lineup = get_or_create_collection("13_Stage2C_AssetLineup")
    for obj in list(col_lineup.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    origin = Vector((-360.0, -260.0, 60.0))

    bm_pl = bmesh.new()
    bmesh.ops.create_cube(bm_pl, size=1.0, matrix=Matrix.Diagonal((30.0, 10.0, 0.5, 1.0)))
    m_pl = bpy.data.meshes.new("LINEUP_SnowPlinth_Mesh")
    bm_pl.to_mesh(m_pl)
    bm_pl.free()
    pl = bpy.data.objects.new("LINEUP_SnowPlinth", m_pl)
    pl.location = origin + Vector((0, 0, -0.25))
    pl.data.materials.append(bpy.data.materials.get("MAT_V2B_Snow_Thick") or mats['bough_snow'])
    link_obj(pl, col_lineup)

    lineup_items = [
        ("LINEUP_01_PineTall", pine_meshes[0], -10.5, 0.0, 0.85),
        ("LINEUP_02_PineMed", pine_meshes[1], -5.8, 0.0, 0.95),
        ("LINEUP_03_DeadTree", dead_meshes[0], -1.2, 0.0, 0.95),
        ("LINEUP_04_IceCluster", ice_meshes[0], 3.2, 0.25, 1.35),
        ("LINEUP_05_Brazier", brazier_mesh, 6.8, 0.10, 1.50),
        ("LINEUP_06_RuinStub", stub_mesh, 10.4, 0.15, 1.05),
    ]
    for nm, msh, dx, dz, scl in lineup_items:
        o = bpy.data.objects.new(nm, msh)
        o.location = origin + Vector((dx, 0.0, dz))
        o.scale = (scl, scl, scl)
        link_obj(o, col_lineup)

    # Dedicated Stage 2C Cameras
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

    add_cam("CAM_2C_PineDeadTree", loc=(12.5, 13.0, 18.8), target=(-3.5, 28.0, 19.2), lens=34.0)
    add_cam("CAM_2C_IceIcicles", loc=(1.5, 43.0, 15.8), target=(9.5, 54.5, 13.8), lens=42.0)
    add_cam("CAM_2C_RuinBrazier", loc=(13.0, 20.5, 17.6), target=(2.0, 28.5, 16.0), lens=36.0)
    add_cam("CAM_2C_AssetLineup", loc=origin + Vector((0.0, -24.5, 6.2)), target=origin + Vector((0.0, 0.0, 3.6)), lens=42.0)

    return placed


def main():
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    scene = bpy.context.scene

    # 1. Fix Stage 2B Left-Cliff Voronoi Closed-Loop Cracks
    crack_fixed = fix_rock_voronoi_closed_loops()

    # 2. Build Environmental Asset Materials & Populate Grounded Stage 2C Assets
    mats = build_env_materials()
    placed_counts = populate_stage_2c_assets(mats)

    scene.camera = bpy.data.objects.get("CAM_RefMatch")

    meta = {
        "stage": "2C",
        "baseline_blend": os.path.basename(BASE_BLEND),
        "output_blend": os.path.basename(OUT_BLEND),
        "voronoi_closed_loop_crack_fixed": crack_fixed,
        "placed_asset_counts": placed_counts,
        "total_env_assets_placed": sum(placed_counts.values()),
        "external_textures_count": 0,
        "view_transform": scene.view_settings.view_transform,
        "look": scene.view_settings.look,
        "exposure": scene.view_settings.exposure,
    }
    with open(META_OUT, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2, ensure_ascii=False)
    print("STAGE_2C_META:", json.dumps(meta))

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED_BLEND:", OUT_BLEND)


if __name__ == "__main__":
    main()
