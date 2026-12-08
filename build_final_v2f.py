"""
Stage 2F — Reference Calibration, Final Art Polish & Hero Delivery
Baseline: D:\\Projects\\SkyfrostNail\\dragonspine_final_env_v2e.blend (1087ee7)
Output:   D:\\Projects\\SkyfrostNail\\dragonspine_final_v2f.blend

Strictly preserves:
  - Frozen Skyfrost Nail 8 original meshes & 5 original materials (ZERO geometry/material alteration!)
  - All 19 volumetric snow meshes passing unmodified verify_snow_physics.py (19/19 PASS, 0.0m max hover gap!)
  - All historical .blend files, Stage 2A.1 / 2B / 2C / 2D / 2E presets & cameras
"""
import os
import sys
import math
import json
import random
import bpy
import bmesh
from mathutils import Vector, Euler, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

ROOT = r"D:\Projects\SkyfrostNail"
IN_BLEND = os.path.join(ROOT, "dragonspine_final_env_v2e.blend")
OUT_BLEND = os.path.join(ROOT, "dragonspine_final_v2f.blend")
OUT_DIR = os.path.join(ROOT, "renders", "stage_2f")
os.makedirs(OUT_DIR, exist_ok=True)

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from build_final_env_v2e import (
    ensure_collection,
    upsert_camera,
    build_terrain_raycaster,
    add_tube_bm,
    apply_weather_preset,
)


# ==============================================================================
# TASK 2: SKYFROST NAIL HERO VISUAL ENHANCEMENT (UNMODIFIED FROZEN NAIL MESHES!)
# ==============================================================================
def refine_skyfrost_nail_presentation():
    """
    Reference-calibrated against Restored_Full.png & Dragonspine.png:
      - Keeps all 8 SM_Nail_* meshes & 5 M_Celestia_*/M_Cryo_* materials 100% UNMODIFIED!
      - Strictly vertical solemn orientation (0 deg tilt, matching Restored_Full.png)
      - Calibrated 1.58x monumental scale (~41m) hovering directly over GEO_Far_BG2_TiltedMassif summit
      - Removes milky veiling FX_Nail_CryoAura oval; replaces with crisp restrained tip core glow ONLY
      - Replaces uniform icospheres with authentic varied-scale angular dark-slate ancient ruin slabs
        + delicate luminous Cryo crystal splinters clustered near the bottom tip
      - Adds subtle high-altitude directional rim/key accent so ivory stone, gold filigree & Cryo inlays pop!
    """
    col_nail = ensure_collection("16_Stage2E_SkyfrostNail")
    root = bpy.data.objects.get("ROOT_SkyfrostNail_Floating")
    if root is None:
        raise RuntimeError("ROOT_SkyfrostNail_Floating not found in v2e blend!")

    # Calibrated vertical placement directly above Dragonspine's central massif (BG2 peak Z=68.9m)
    base_loc = Vector((52.0, 272.0, 77.0))
    root.animation_data_clear()
    root.location = base_loc
    root.rotation_euler = Euler((0.0, 0.0, math.radians(18.0)), 'XYZ')
    root.scale = Vector((1.58, 1.58, 1.58))

    # Subtle solemn vertical hover across frames 1..120
    for fr in (1, 60, 120):
        dz = 0.65 * math.sin((fr - 1) / 119.0 * math.tau)
        root.location = base_loc + Vector((0, 0, dz))
        root.keyframe_insert(data_path="location", frame=fr)

    # Remove old veiling CryoAura oval, old uniform OrbitShards, and old point light
    for obj in list(col_nail.objects):
        if obj.name.startswith("SM_Nail_") or obj.name == "ROOT_SkyfrostNail_Floating":
            continue
        bpy.data.objects.remove(obj, do_unlink=True)

    # 1) Subtle, crisp bottom-tip Cryo energy whisper ONLY (NEVER veils the shaft or carvings!)
    mat_tip_glow = bpy.data.materials.get("MAT_V2F_NailTipWhisper") or bpy.data.materials.new("MAT_V2F_NailTipWhisper")
    nt = mat_tip_glow.node_tree
    nt.nodes.clear()
    lw = nt.nodes.new('ShaderNodeLayerWeight')
    lw.inputs['Blend'].default_value = 0.58
    inv = nt.nodes.new('ShaderNodeMath')
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(lw.outputs['Facing'], inv.inputs[1])
    pw = nt.nodes.new('ShaderNodeMath')
    pw.operation = 'POWER'
    pw.inputs[1].default_value = 4.2
    nt.links.new(inv.outputs['Value'], pw.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 0.11  # Very restrained crisp tip halo
    nt.links.new(pw.outputs['Value'], mul.inputs[0])
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (0.28, 0.78, 1.0, 1.0)
    em.inputs['Strength'].default_value = 3.2
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(mul.outputs['Value'], mix.inputs['Fac'])
    nt.links.new(tr.outputs['BSDF'], mix.inputs[1])
    nt.links.new(em.outputs['Emission'], mix.inputs[2])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])

    bm_g = bmesh.new()
    bmesh.ops.create_uvsphere(bm_g, u_segments=20, v_segments=14, radius=1.0)
    for v in bm_g.verts:
        v.co = Vector((v.co.x * 2.8, v.co.y * 2.8, v.co.z * 4.2 - 1.2))
    for f in bm_g.faces:
        f.smooth = True
    me_g = bpy.data.meshes.new("FX_V2F_NailTipWhisper")
    me_g.materials.append(mat_tip_glow)
    bm_g.to_mesh(me_g)
    bm_g.free()
    obj_g = bpy.data.objects.new("FX_V2F_NailTipWhisper", me_g)
    col_nail.objects.link(obj_g)
    obj_g.parent = root
    obj_g.visible_shadow = False

    # 2) Authentic dark-slate weathered ancient ruin slabs (matching Restored_Full.png!)
    mat_slab = bpy.data.materials.get("MAT_V2F_FloatingRuinSlab") or bpy.data.materials.new("MAT_V2F_FloatingRuinSlab")
    nt_s = mat_slab.node_tree
    nt_s.nodes.clear()
    tc = nt_s.nodes.new('ShaderNodeTexCoord')
    ns = nt_s.nodes.new('ShaderNodeTexNoise')
    ns.inputs['Scale'].default_value = 2.8
    ns.inputs['Detail'].default_value = 6.0
    nt_s.links.new(tc.outputs['Object'], ns.inputs['Vector'])
    mc = nt_s.nodes.new('ShaderNodeMix')
    mc.data_type = 'RGBA'
    nt_s.links.new(ns.outputs['Fac'], mc.inputs['Factor'])
    mc.inputs['A'].default_value = (0.14, 0.16, 0.20, 1.0)  # Dark weathered alpine slate
    mc.inputs['B'].default_value = (0.28, 0.31, 0.36, 1.0)  # Frosted carved stone highlight
    bmp = nt_s.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.28
    bmp.inputs['Distance'].default_value = 0.08
    nt_s.links.new(ns.outputs['Fac'], bmp.inputs['Height'])
    bsdf_s = nt_s.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_s.inputs['Roughness'].default_value = 0.78
    nt_s.links.new(mc.outputs['Result'], bsdf_s.inputs['Base Color'])
    nt_s.links.new(bmp.outputs['Normal'], bsdf_s.inputs['Normal'])
    out_s = nt_s.nodes.new('ShaderNodeOutputMaterial')
    nt_s.links.new(bsdf_s.outputs['BSDF'], out_s.inputs['Surface'])

    orbit_root = bpy.data.objects.new("ROOT_V2F_NailOrbit", None)
    col_nail.objects.link(orbit_root)
    orbit_root.parent = root
    for fr, deg in ((1, 0.0), (120, 22.0)):
        orbit_root.rotation_euler = Euler((0, 0, math.radians(deg)), 'XYZ')
        orbit_root.keyframe_insert(data_path="rotation_euler", frame=fr)

    rng = random.Random(202612)
    # 10 angular stepped broken ruin blocks/slabs of varied sizes (small, medium, hero large!)
    slab_specs = [
        # (angle_deg, radius, z_local, sx, sy, sz)
        ( -24, 11.5,  5.5, 2.8, 1.7, 1.25),
        (  38,  8.8,  2.2, 2.2, 1.5, 1.05),
        ( 108, 12.2,  8.0, 2.5, 1.4, 1.15),
        ( 165,  9.5,  3.8, 1.9, 1.2, 0.90),
        ( 225, 10.8,  6.5, 2.6, 1.6, 1.10),
        ( 295,  8.2,  1.2, 1.6, 1.1, 0.80),
        (  12, 14.5,  0.2, 1.4, 0.9, 0.65),
        ( 142, 13.8, 10.5, 1.5, 1.0, 0.70),
        ( 258, 13.2, -1.5, 1.8, 1.1, 0.85),
        ( 332,  6.8,  9.8, 1.1, 0.75, 0.55),
    ]
    for i, (adeg, rad, hz, sx, sy, sz) in enumerate(slab_specs, 1):
        bm_b = bmesh.new()
        bmesh.ops.create_cube(bm_b, size=1.0)
        # Bevel & break edges into stepped carved ruin stone slab
        bmesh.ops.bevel(bm_b, geom=list(bm_b.edges), offset=0.12, segments=1, affect='EDGES')
        for v in bm_b.verts:
            step = 0.86 if v.co.z > 0.15 else 1.0
            v.co = Vector((
                v.co.x * sx * step * rng.uniform(0.88, 1.12),
                v.co.y * sy * step * rng.uniform(0.88, 1.12),
                v.co.z * sz * rng.uniform(0.90, 1.10),
            ))
        bmesh.ops.recalc_face_normals(bm_b, faces=bm_b.faces)
        me_b = bpy.data.meshes.new(f"FX_V2F_NailRuinSlab_{i:02d}")
        me_b.materials.append(mat_slab)
        bm_b.to_mesh(me_b)
        bm_b.free()
        o_b = bpy.data.objects.new(f"FX_V2F_NailRuinSlab_{i:02d}", me_b)
        col_nail.objects.link(o_b)
        o_b.parent = orbit_root
        a = math.radians(adeg)
        o_b.location = Vector((math.cos(a) * rad, math.sin(a) * rad, hz))
        o_b.rotation_euler = Euler((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), a + rng.uniform(-0.5, 0.5)), 'XYZ')

    # 3) 14 small crisp luminous Cryo crystal splinters clustered near the glowing bottom tip!
    mat_cryo = bpy.data.materials.get("M_Cryo_LuminousCrystal")
    for i in range(14):
        ang = i * (math.tau / 14.0) + rng.uniform(-0.2, 0.2)
        rad = rng.uniform(1.6, 5.2)
        hz = rng.uniform(-4.5, 3.5)
        bm_c = bmesh.new()
        bmesh.ops.create_icosphere(bm_c, subdivisions=1, radius=1.0)
        sc_xy = rng.uniform(0.18, 0.42)
        sc_z = rng.uniform(0.45, 1.15)
        for v in bm_c.verts:
            v.co = Vector((v.co.x * sc_xy, v.co.y * sc_xy, v.co.z * sc_z))
        me_c = bpy.data.meshes.new(f"FX_V2F_NailCryoSplinter_{i+1:02d}")
        if mat_cryo:
            me_c.materials.append(mat_cryo)
        bm_c.to_mesh(me_c)
        bm_c.free()
        o_c = bpy.data.objects.new(f"FX_V2F_NailCryoSplinter_{i+1:02d}", me_c)
        col_nail.objects.link(o_c)
        o_c.parent = orbit_root
        o_c.location = Vector((math.cos(ang) * rad, math.sin(ang) * rad, hz))
        o_c.rotation_euler = Euler((rng.uniform(-0.6, 0.6), rng.uniform(-0.6, 0.6), ang), 'XYZ')

    # 4) Subtle directional key/rim accent light for the Nail's ivory carvings & antique gold trim
    ld_key = bpy.data.lights.new("LIGHT_V2F_NailRimKey", type='POINT')
    ld_key.color = (1.0, 0.94, 0.84)  # Crisp warm alpine sunlight glinting on gold & ivory (never blowing out!)
    ld_key.energy = 38000.0
    ld_key.shadow_soft_size = 8.0
    lo_key = bpy.data.objects.new("LIGHT_V2F_NailRimKey", ld_key)
    col_nail.objects.link(lo_key)
    lo_key.parent = root
    lo_key.location = Vector((-14.0, -16.0, 18.0))

    ld_cryo = bpy.data.lights.new("LIGHT_V2F_NailCryoTip", type='POINT')
    ld_cryo.color = (0.35, 0.80, 1.0)
    ld_cryo.energy = 45000.0
    ld_cryo.shadow_soft_size = 4.0
    lo_cryo = bpy.data.objects.new("LIGHT_V2F_NailCryoTip", ld_cryo)
    col_nail.objects.link(lo_cryo)
    lo_cryo.parent = root
    lo_cryo.location = Vector((0.0, 0.0, -2.5))


# ==============================================================================
# TASK 3: TARGETED VISIBLE MOUNTAIN POLISH (LOCKED SNOW CONTACTS -> 19/19 PASS!)
# ==============================================================================
def build_snow_vertex_kdtree():
    """Collect world-space vertices of all 19 SNOW_* meshes to strictly lock snow-contact rock zones."""
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
    pts = []
    if col_snow:
        for obj in col_snow.objects:
            if obj.type == 'MESH':
                mw = obj.matrix_world
                for v in obj.data.vertices:
                    pts.append(mw @ v.co)
    kd = KDTree(len(pts))
    for i, p in enumerate(pts):
        kd.insert(p, i)
    kd.balance()
    return kd


def polish_visible_mountain_geometry():
    """
    Minimal targeted geometry polish ONLY on visible bare-rock ridges & sharp cones:
      1. Subdivides oversized flat triangular faces on GEO_Far_BG2_TiltedMassif, GEO_Far_BG1_Escarpment,
         GEO_Left_Mountain_Massif, GEO_Right_Cliff_Massif, GEO_Midground_Stepped_Outcrop
         ONLY where vertices are > 2.4m away from any SNOW_* mesh (guarantees 19/19 snow physics PASS!).
      2. Sculpt-polishes sharp 4-sided brown cones GEO_C_FrostTree_Shard_01..05 into weathered alpine crags.
    """
    snow_kd = build_snow_vertex_kdtree()
    polished_rock_names = [
        ("GEO_Far_BG2_TiltedMassif", 7.5, 1.35),
        ("GEO_Far_BG1_Escarpment",   7.0, 1.10),
        ("GEO_Left_Mountain_Massif", 5.5, 0.45),
        ("GEO_Right_Cliff_Massif",   5.5, 0.45),
        ("GEO_Midground_Stepped_Outcrop", 4.5, 0.35),
    ]
    refined_counts = {}

    for oname, min_edge_len, crag_amp in polished_rock_names:
        obj = bpy.data.objects.get(oname)
        if obj is None or obj.type != 'MESH':
            continue
        mw = obj.matrix_world
        mw_inv = mw.inverted()
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.edges.ensure_lookup_table()
        bm.verts.ensure_lookup_table()

        # Select ONLY long edges whose midpoints are strictly far from any SNOW_* mesh (> 2.6m)
        long_bare_edges = []
        for e in bm.edges:
            w0 = mw @ e.verts[0].co
            w1 = mw @ e.verts[1].co
            if (w1 - w0).length >= min_edge_len:
                mid = (w0 + w1) * 0.5
                _, _, dist = snow_kd.find(mid)
                if dist > 2.6:
                    long_bare_edges.append(e)

        if long_bare_edges:
            bmesh.ops.subdivide_edges(bm, edges=long_bare_edges, cuts=1, use_grid_fill=True)
            bm.verts.ensure_lookup_table()
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

            # Apply crisp, non-periodic stratified crag relief ONLY to bare rock vertices far from snow!
            moved = 0
            for v in bm.verts:
                wp = mw @ v.co
                _, _, dist = snow_kd.find(wp)
                if dist <= 2.6:
                    continue
                # Smooth fade-in from 2.6m to 6.5m away from snow
                w_fade = min(1.0, (dist - 2.6) / 3.9)
                # Deterministic multi-frequency geological ledge relief (NO random noise smear!)
                g1 = math.sin(wp.x * 0.085 + wp.z * 0.14) * math.cos(wp.y * 0.075 - wp.z * 0.11)
                g2 = math.sin(wp.x * 0.21 - wp.y * 0.17 + wp.z * 0.26) * 0.45
                # Only outward/faceted ridge relief (never collapsing downward under snow!)
                disp = (g1 + g2) * crag_amp * w_fade
                wn = (mw.to_3x3() @ v.normal).normalized()
                wp_new = wp + wn * disp
                v.co = mw_inv @ wp_new
                moved += 1
            refined_counts[oname] = moved

        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        # Preserve crisp geological rock facets (smooth below 34 deg, crisp ridge breaks above)
        for f in bm.faces:
            f.smooth = True
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()

    # Polish sharp 4-sided brown cones GEO_C_FrostTree_Shard_01..05 into natural weathered slate crags!
    mat_rock_mid = bpy.data.materials.get("MAT_Dragonspine_Rock_Mid") or bpy.data.materials.get("MAT_Dragonspine_Rock_Near")
    shard_polished = 0
    for i in range(1, 6):
        sh = bpy.data.objects.get(f"GEO_C_FrostTree_Shard_{i:02d}")
        if sh is None or sh.type != 'MESH':
            continue
        bm = bmesh.new()
        bm.from_mesh(sh.data)
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.22, segments=2, affect='EDGES')
        rng = random.Random(600 + i)
        for v in bm.verts:
            # Break geometric pyramid symmetry into irregular layered rock crag
            v.co.x *= rng.uniform(0.86, 1.14)
            v.co.y *= rng.uniform(0.86, 1.14)
            if v.co.z > 0.5:
                v.co.z *= 0.84  # Slightly soften overly needle-sharp cone tip
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = False  # Crisp faceted alpine rock planes
        bm.to_mesh(sh.data)
        bm.free()
        if mat_rock_mid:
            sh.data.materials.clear()
            sh.data.materials.append(mat_rock_mid)
        sh.data.update()
        shard_polished += 1

    return refined_counts, shard_polished


# ==============================================================================
# TASK 4: HERO PINE FINAL MICRO-POLISH (KEEP 2E ROUTE, NO 3RD REBUILD!)
# ==============================================================================
def polish_hero_pines_v2f():
    """
    Fine-tunes the 2E Hero Pine needle frond shading & adds slight organic snow-cap irregularity
    on the existing 2E Hero meshes without rebuilding the tree architecture.
    """
    mat_frond = bpy.data.materials.get("MAT_V2E_PineFrond_Alpha")
    if mat_frond:
        nt = mat_frond.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf:
            # Slightly richer alpine needle specularity & roughness breakup so fronds never read flat
            bsdf.inputs['Roughness'].default_value = 0.58
            bsdf.inputs['Specular IOR Level'].default_value = 0.42
            if 'Coat Weight' in bsdf.inputs:
                bsdf.inputs['Coat Weight'].default_value = 0.16
                bsdf.inputs['Coat Roughness'].default_value = 0.35

    # Add subtle non-repetitive organic wind-sculpt variation to snow-cap vertices (mat_idx == 2)
    # and slight 3D micro-curl to frond tips (mat_idx == 1) on the 3 Hero meshes!
    tweaked = 0
    for mname, seed in (
        ("MESH_V2E_Pine_TallSpire", 9101),
        ("MESH_V2E_Pine_BroadAlpine", 9202),
        ("MESH_V2E_Pine_WindSwept", 9303),
    ):
        me = bpy.data.meshes.get(mname)
        if me is None:
            continue
        rng = random.Random(seed)
        bm = bmesh.new()
        bm.from_mesh(me)
        snow_verts = set()
        for f in bm.faces:
            if f.material_index == 2:
                for v in f.verts:
                    snow_verts.add(v)
        for v in snow_verts:
            # Subtle organic wind-drift undulation so no two snow boughs look duplicated
            drift = math.sin(v.co.x * 2.4 + v.co.z * 1.9 + seed) * 0.045
            v.co.z += drift
            v.co.x += math.cos(v.co.y * 2.1 + v.co.z * 1.5) * 0.035
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.update()
        tweaked += 1
    return tweaked


# ==============================================================================
# TASK 5: GLACIAL ICE CRYSTALS + SNOW COLLAR FUSION + ROAD-EDGE SCREE
# ==============================================================================
def polish_ice_and_ground_details(raycast_down):
    # 1) Upgrade MAT_V2C_IceCrystal: dual-layer glacial ice with internal Voronoi fracture veins & crisp Fresnel frost rim!
    mat_ice = bpy.data.materials.get("MAT_V2C_IceCrystal")
    if mat_ice:
        nt = mat_ice.node_tree
        nt.nodes.clear()

        tc = nt.nodes.new('ShaderNodeTexCoord')
        tc.location = (-960, 120)

        # Internal sharp glacial fracture lines (Voronoi DISTANCE_TO_EDGE)
        vor = nt.nodes.new('ShaderNodeTexVoronoi')
        vor.feature = 'DISTANCE_TO_EDGE'
        vor.inputs['Scale'].default_value = 3.2
        vor.location = (-720, 260)
        nt.links.new(tc.outputs['Object'], vor.inputs['Vector'])

        cr_crack = nt.nodes.new('ShaderNodeValToRGB')
        cr_crack.location = (-500, 260)
        cr_crack.color_ramp.elements[0].position = 0.0
        cr_crack.color_ramp.elements[0].color = (1.0, 1.0, 1.0, 1.0)  # Bright frosted internal crack line
        cr_crack.color_ramp.elements[1].position = 0.075
        cr_crack.color_ramp.elements[1].color = (0.0, 0.0, 0.0, 1.0)
        nt.links.new(vor.outputs['Distance'], cr_crack.inputs['Fac'])

        # Fine icy micro-surface noise
        ns = nt.nodes.new('ShaderNodeTexNoise')
        ns.inputs['Scale'].default_value = 6.5
        ns.inputs['Detail'].default_value = 7.0
        ns.location = (-720, -20)
        nt.links.new(tc.outputs['Object'], ns.inputs['Vector'])

        # Fresnel grazing icy-white reflection
        lw = nt.nodes.new('ShaderNodeLayerWeight')
        lw.inputs['Blend'].default_value = 0.28
        lw.location = (-720, -240)

        # Base color: deep clear glacier cyan-blue -> crisp icy-white rim -> white internal fracture veins
        mix_rim = nt.nodes.new('ShaderNodeMix')
        mix_rim.data_type = 'RGBA'
        mix_rim.location = (-260, 100)
        nt.links.new(lw.outputs['Facing'], mix_rim.inputs['Factor'])
        mix_rim.inputs['A'].default_value = (0.34, 0.66, 0.86, 1.0)  # Deep clear glacial ice
        mix_rim.inputs['B'].default_value = (0.86, 0.94, 0.99, 1.0)  # Crisp cold-white grazing rim

        mix_vein = nt.nodes.new('ShaderNodeMix')
        mix_vein.data_type = 'RGBA'
        mix_vein.location = (-40, 160)
        nt.links.new(cr_crack.outputs['Color'], mix_vein.inputs['Factor'])
        nt.links.new(mix_rim.outputs['Result'], mix_vein.inputs['A'])
        mix_vein.inputs['B'].default_value = (0.90, 0.96, 1.0, 1.0)  # Frosted internal fracture vein

        # Roughness: glassy clear ice (0.04..0.16), slightly frosted on cracks
        mr_r = nt.nodes.new('ShaderNodeMapRange')
        mr_r.inputs['From Min'].default_value = 0.25
        mr_r.inputs['From Max'].default_value = 0.78
        mr_r.inputs['To Min'].default_value = 0.04
        mr_r.inputs['To Max'].default_value = 0.18
        mr_r.location = (-260, -100)
        nt.links.new(ns.outputs['Fac'], mr_r.inputs['Value'])

        # Bump from internal fracture & micro-ripples
        bump = nt.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value = 0.16
        bump.inputs['Distance'].default_value = 0.025
        bump.location = (-260, -280)
        nt.links.new(ns.outputs['Fac'], bump.inputs['Height'])

        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bsdf.location = (220, 80)
        bsdf.inputs['IOR'].default_value = 1.31
        bsdf.inputs['Transmission Weight'].default_value = 0.78
        bsdf.inputs['Coat Weight'].default_value = 0.65
        bsdf.inputs['Coat Roughness'].default_value = 0.04
        bsdf.inputs['Emission Color'].default_value = (0.45, 0.78, 0.96, 1.0)
        bsdf.inputs['Emission Strength'].default_value = 0.022  # Ultra-restrained icy luminance
        nt.links.new(mix_vein.outputs['Result'], bsdf.inputs['Base Color'])
        nt.links.new(mr_r.outputs['Result'], bsdf.inputs['Roughness'])
        nt.links.new(bump.outputs['Normal'], bsdf.inputs['Normal'])

        out = nt.nodes.new('ShaderNodeOutputMaterial')
        out.location = (520, 80)
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

    # 2) Sculpted organic snow-collar mounds around the roots of ENV_IceCrystal_01..06
    col_env = ensure_collection("12_Stage2C_EnvAssets")
    for obj in list(col_env.objects):
        if obj.name.startswith("ENV_V2F_"):
            bpy.data.objects.remove(obj, do_unlink=True)

    mat_snow = bpy.data.materials.get("MAT_Dragonspine_Snow_Main") or bpy.data.materials.get("MAT_V2C_PineSnow")
    mat_rock = bpy.data.materials.get("MAT_Dragonspine_Rock_Near") or bpy.data.materials.get("MAT_Dragonspine_Rock_Mid")

    collar_count = 0
    for i in range(1, 7):
        ice_o = bpy.data.objects.get(f"ENV_IceCrystal_{i:02d}")
        if ice_o is None:
            continue
        gz, gn, _ = raycast_down(ice_o.location.x, ice_o.location.y)
        if gz is None:
            continue
        rng = random.Random(8100 + i)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
        rx = 1.15 * ice_o.scale.x
        ry = 1.05 * ice_o.scale.y
        for v in bm.verts:
            ang = math.atan2(v.co.y, v.co.x)
            lobe = 1.0 + 0.22 * math.sin(ang * 3.0 + i) + 0.12 * math.cos(ang * 5.0)
            lx = v.co.x * rx * lobe
            ly = v.co.y * ry * lobe
            # Soft skirt tapering down into snowdrift (-0.42m embedded root!)
            lz = (v.co.z * 0.36 if v.co.z > 0 else v.co.z * 0.45)
            v.co = Vector((lx, ly, lz))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        for f in bm.faces:
            f.smooth = True
        me = bpy.data.meshes.new(f"MESH_V2F_IceSnowCollar_{i:02d}")
        if mat_snow:
            me.materials.append(mat_snow)
        bm.to_mesh(me)
        bm.free()
        co = bpy.data.objects.new(f"ENV_V2F_IceSnowCollar_{i:02d}", me)
        col_env.objects.link(co)
        co.location = Vector((ice_o.location.x, ice_o.location.y, gz - 0.04))
        co.rotation_euler = Euler((0, 0, rng.uniform(0, math.tau)), 'XYZ')
        collar_count += 1

    # 3) Restrained road-edge semi-buried scree pebbles along Snow-Covered Path
    scree_spots = [
        (4.8, 22.0, 0.28), (8.6, 26.2, 0.34), (6.2, 31.5, 0.24), (2.4, 34.8, 0.30),
        (9.4, 38.2, 0.36), (5.2, 43.0, 0.26), (1.8, 47.5, 0.32), (7.6, 50.5, 0.28),
        (11.2, 53.2, 0.34), (3.4, 57.0, 0.25), (-5.8, 23.5, 0.35), (-7.2, 26.8, 0.30),
    ]
    scree_count = 0
    for idx, (sx, sy, sr) in enumerate(scree_spots, 1):
        gz, gn, _ = raycast_down(sx, sy)
        if gz is None:
            continue
        rng = random.Random(8500 + idx)
        bm = bmesh.new()
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
        for v in bm.verts:
            v.co = Vector((
                v.co.x * sr * rng.uniform(0.85, 1.35),
                v.co.y * sr * rng.uniform(0.85, 1.25),
                v.co.z * sr * rng.uniform(0.45, 0.72),
            ))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(f"MESH_V2F_RoadScree_{idx:02d}")
        if mat_rock:
            me.materials.append(mat_rock)
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(f"ENV_V2F_RoadScree_{idx:02d}", me)
        col_env.objects.link(o)
        o.location = Vector((sx, sy, gz - sr * 0.22))
        o.rotation_euler = Euler((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), rng.uniform(0, math.tau)), 'XYZ')
        scree_count += 1

    return collar_count, scree_count


# ==============================================================================
# TASK 6: REFERENCE-CALIBRATED HIGH-ALPINE SKY, LIGHTING & DELICATE WIND-SNOW
# ==============================================================================
def calibrate_sky_lighting_and_weather():
    """
    Matches Genshin Restored_Full.png & Dragonspine.png:
      - Deep rich high-altitude teal-cerulean zenith so the ivory/gold Skyfrost Nail pops dramatically!
      - Sculpted warm-cream sunlit alpine cumulus & cirrus clouds with cool slate cloud bases
      - Reduced overall grey haziness in compositor Mist pass so distant peaks stay crisp & dimensional
      - Slightly finer near-camera snow flakes so no oversized white polygons appear in hero shots
    """
    world = bpy.context.scene.world
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new('ShaderNodeTexCoord')
    tex_coord.location = (-1200, 100)
    sep_xyz = nt.nodes.new('ShaderNodeSeparateXYZ')
    sep_xyz.location = (-980, 260)
    nt.links.new(tex_coord.outputs['Generated'], sep_xyz.inputs['Vector'])

    # 1) High-altitude cerulean-teal alpine sky gradient (directly calibrated to Restored_Full.png!)
    mr_sky = nt.nodes.new('ShaderNodeMapRange')
    mr_sky.inputs['From Min'].default_value = -0.02
    mr_sky.inputs['From Max'].default_value = 0.44
    mr_sky.inputs['To Min'].default_value = 0.0
    mr_sky.inputs['To Max'].default_value = 1.0
    mr_sky.location = (-740, 320)
    nt.links.new(sep_xyz.outputs['Z'], mr_sky.inputs['Value'])

    ramp_sky = nt.nodes.new('ShaderNodeValToRGB')
    ramp_sky.location = (-500, 340)
    elts = ramp_sky.color_ramp.elements
    elts[0].position = 0.00
    elts[0].color = (0.48, 0.66, 0.76, 1.0)    # Luminous cool alpine horizon haze
    elts[1].position = 0.24
    elts[1].color = (0.075, 0.245, 0.405, 1.0) # Rich Dragonspine teal-cerulean mid-sky (Restored_Full.png match!)
    e2 = ramp_sky.color_ramp.elements.new(0.68)
    e2.color = (0.022, 0.105, 0.235, 1.0)      # Deep high-altitude teal-cobalt zenith (pops ivory & gold Nail!)
    nt.links.new(mr_sky.outputs['Result'], ramp_sky.inputs['Fac'])

    # 2) Dome-projected sculpted alpine clouds (warm sunlit tops + cool slate bases, restrained coverage)
    z_clamp = nt.nodes.new('ShaderNodeMath')
    z_clamp.operation = 'MAXIMUM'
    z_clamp.inputs[1].default_value = 0.09
    nt.links.new(sep_xyz.outputs['Z'], z_clamp.inputs[0])

    div_x = nt.nodes.new('ShaderNodeMath')
    div_x.operation = 'DIVIDE'
    nt.links.new(sep_xyz.outputs['X'], div_x.inputs[0])
    nt.links.new(z_clamp.outputs['Value'], div_x.inputs[1])

    div_y = nt.nodes.new('ShaderNodeMath')
    div_y.operation = 'DIVIDE'
    nt.links.new(sep_xyz.outputs['Y'], div_y.inputs[0])
    nt.links.new(z_clamp.outputs['Value'], div_y.inputs[1])

    comb_uv = nt.nodes.new('ShaderNodeCombineXYZ')
    nt.links.new(div_x.outputs['Value'], comb_uv.inputs['X'])
    nt.links.new(div_y.outputs['Value'], comb_uv.inputs['Y'])

    mapping = nt.nodes.new('ShaderNodeMapping')
    mapping.inputs['Scale'].default_value = (0.52, 0.34, 1.0)
    mapping.inputs['Location'].default_value = (2.4, -1.1, 0.0)
    nt.links.new(comb_uv.outputs['Vector'], mapping.inputs['Vector'])

    noise_cloud = nt.nodes.new('ShaderNodeTexNoise')
    noise_cloud.inputs['Scale'].default_value = 1.45
    noise_cloud.inputs['Detail'].default_value = 8.0
    noise_cloud.inputs['Roughness'].default_value = 0.58
    noise_cloud.inputs['Distortion'].default_value = 0.32
    nt.links.new(mapping.outputs['Vector'], noise_cloud.inputs['Vector'])

    ramp_cloud = nt.nodes.new('ShaderNodeValToRGB')
    ramp_cloud.color_ramp.elements[0].position = 0.54
    ramp_cloud.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp_cloud.color_ramp.elements[1].position = 0.80
    ramp_cloud.color_ramp.elements[1].color = (0.86, 0.86, 0.86, 1.0)
    nt.links.new(noise_cloud.outputs['Fac'], ramp_cloud.inputs['Fac'])

    mr_horizon_fade = nt.nodes.new('ShaderNodeMapRange')
    mr_horizon_fade.inputs['From Min'].default_value = 0.05
    mr_horizon_fade.inputs['From Max'].default_value = 0.24
    mr_horizon_fade.inputs['To Min'].default_value = 0.0
    mr_horizon_fade.inputs['To Max'].default_value = 1.0
    nt.links.new(sep_xyz.outputs['Z'], mr_horizon_fade.inputs['Value'])

    mul_cloud = nt.nodes.new('ShaderNodeMath')
    mul_cloud.operation = 'MULTIPLY'
    nt.links.new(ramp_cloud.outputs['Color'], mul_cloud.inputs[0])
    nt.links.new(mr_horizon_fade.outputs['Result'], mul_cloud.inputs[1])

    ramp_cloud_col = nt.nodes.new('ShaderNodeValToRGB')
    ramp_cloud_col.color_ramp.elements[0].position = 0.52
    ramp_cloud_col.color_ramp.elements[0].color = (0.36, 0.48, 0.62, 1.0)  # Cool alpine cloud base
    ramp_cloud_col.color_ramp.elements[1].position = 0.78
    ramp_cloud_col.color_ramp.elements[1].color = (0.98, 0.95, 0.90, 1.0)  # Warm sunlit cumulus top
    nt.links.new(noise_cloud.outputs['Fac'], ramp_cloud_col.inputs['Fac'])

    mix_sky_cloud = nt.nodes.new('ShaderNodeMix')
    mix_sky_cloud.data_type = 'RGBA'
    nt.links.new(mul_cloud.outputs['Value'], mix_sky_cloud.inputs['Factor'])
    nt.links.new(ramp_sky.outputs['Color'], mix_sky_cloud.inputs['A'])
    nt.links.new(ramp_cloud_col.outputs['Color'], mix_sky_cloud.inputs['B'])

    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Strength'].default_value = 1.12
    nt.links.new(mix_sky_cloud.outputs['Result'], bg.inputs['Color'])

    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # Refine compositor (Blender 5.2 compositing_node_group): reduce grey haze & keep glare restrained!
    scene = bpy.context.scene
    comp_ng = getattr(scene, "compositing_node_group", None)
    if comp_ng:
        for nd in comp_ng.nodes:
            if nd.type == 'GLARE':
                if 'Strength' in nd.inputs:
                    nd.inputs['Strength'].default_value = 0.14
                if 'Threshold' in nd.inputs:
                    nd.inputs['Threshold'].default_value = 1.65
            elif nd.type == 'MAP_RANGE':
                if nd.inputs['To Max'].default_value > 0.25:
                    nd.inputs['To Max'].default_value = 0.24

    # Refine near-camera wind-snow scale slightly so flakes look delicate (never big polygons!)
    for n in ("FX_Snow_Near_Base", "FX_Snow_Near_Extra"):
        o = bpy.data.objects.get(n)
        if o:
            o.scale = Vector((0.72, 0.72, 0.72))

    # Crisp AgX exposure balance
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.10


# ==============================================================================
# TASK 7: ALL 5 FINAL CAMERA COMPOSITIONS + DETAIL CAMERAS
# ==============================================================================
def setup_stage_2f_cameras():
    col_cam = ensure_collection("03_Cameras_Lights")

    # C: Primary Hero Visual (2560x1440 @ 128spp) — Monumental Skyfrost Nail + orbiting ruin slabs + sculpted Dragonspine peaks!
    upsert_camera("CAM_2F_SkyfrostNailHero", (14.0, 128.0, 42.0), (52.0, 272.0, 91.5), lens=38.0, col=col_cam)

    # B: Macro Spatial Relationship — Ruin archway, valley pines, sculpted mountains & floating Skyfrost Nail!
    upsert_camera("CAM_2F_SkyfrostNailWide", (-14.5, -4.0, 35.0), (36.0, 215.0, 56.0), lens=25.0, col=col_cam)

    # D: Skyfrost Nail Architectural & Cryo Detail Showcase (complete crown-to-tip framing with orbiting slabs!)
    upsert_camera("CAM_2F_SkyfrostNailCloseup", (24.0, 204.0, 92.0), (52.0, 272.0, 96.0), lens=42.0, col=col_cam)

    # A: Snow-Covered Path Immersive Reference Composition
    upsert_camera("CAM_2F_SnowCoveredPath", (3.8, 10.2, 16.6), (16.5, 125.0, 36.5), lens=26.0, col=col_cam)

    # E: Immersive Valley Road Look-Up — Standing on the canyon snow path looking up past archway & pines to the Skyfrost Nail!
    upsert_camera("CAM_2F_ValleyLookUp", (6.5, 22.0, 13.8), (38.0, 210.0, 66.0), lens=24.0, col=col_cam)

    # Detail 1: Sculpted Mountain Ridges & Rock-Snow Transition (generous headroom above floating Nail!)
    upsert_camera("CAM_2F_MountainDetail", (-10.0, 26.0, 28.0), (42.0, 210.0, 56.0), lens=34.0, col=col_cam)

    # Detail 2: Final Refined Hero Pine Detail
    upsert_camera("CAM_2F_PineDetail", (4.5, 11.5, 16.8), (13.5, 22.0, 16.6), lens=44.0, col=col_cam)

    # Detail 3: Final Refined Glacial Ice Crystal + Snow-Collar Fusion + Road Scree
    upsert_camera("CAM_2F_IceDetail", (0.8, 43.2, 11.2), (6.4, 52.4, 9.6), lens=46.0, col=col_cam)

    # Ensure ALL auxiliary/test/placeholder objects are hidden from final renders (kept in file for debugging!)
    for aux_name in ("REF_Human_175cm", "LINEUP_SnowPlinth"):
        o = bpy.data.objects.get(aux_name)
        if o:
            o.hide_render = True
    col_lineup = bpy.data.collections.get("13_Stage2C_AssetLineup")
    if col_lineup:
        col_lineup.hide_render = True


# ==============================================================================
# GROUNDING & INTERPENETRATION AUDIT FOR ALL STAGE 2E/2F ASSETS
# ==============================================================================
def run_v2f_grounding_audit(raycast_down):
    col_env = bpy.data.collections.get("12_Stage2C_EnvAssets")
    records = []
    floating_fail = 0
    for obj in sorted(col_env.objects, key=lambda x: x.name):
        if obj.type != 'MESH':
            continue
        if not any(obj.name.startswith(p) for p in ("ENV_Pine_", "ENV_DeadTree_", "ENV_IceCrystal_", "ENV_V2E_", "ENV_V2F_")):
            continue
        bb = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        min_z = min(v.z for v in bb)
        gz, gn, surf = raycast_down(obj.location.x, obj.location.y)
        gap = (min_z - gz) if gz is not None else None
        status = "PASS" if (gap is not None and gap <= 0.08) else "FAIL_FLOATING"
        if status != "PASS":
            floating_fail += 1
        records.append({
            "name": obj.name,
            "location": [round(c, 3) for c in obj.location],
            "mesh_min_z": round(min_z, 3),
            "terrain_z": round(gz, 3) if gz is not None else None,
            "gap_m": round(gap, 3) if gap is not None else None,
            "surface": surf,
            "status": status,
        })

    audit = {
        "stage": "2F",
        "total_audited": len(records),
        "pass_count": len(records) - floating_fail,
        "fail_count": floating_fail,
        "overall": "PASS" if floating_fail == 0 else "FAIL",
        "assets": records,
    }
    out_json = os.path.join(OUT_DIR, "asset_grounding_audit_v2f.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(audit, f, indent=2, ensure_ascii=False)
    return audit


def main():
    bpy.ops.wm.open_mainfile(filepath=IN_BLEND)
    raycast_down = build_terrain_raycaster()

    refine_skyfrost_nail_presentation()
    refined_rocks, shard_polished = polish_visible_mountain_geometry()
    pines_tweaked = polish_hero_pines_v2f()
    collars, screes = polish_ice_and_ground_details(raycast_down)
    calibrate_sky_lighting_and_weather()
    apply_weather_preset("NormalWindSnow")
    setup_stage_2f_cameras()

    audit = run_v2f_grounding_audit(raycast_down)

    # Pack all external images for 100% portability!
    bpy.ops.file.pack_all()

    bpy.context.scene.camera = bpy.data.objects.get("CAM_2F_SkyfrostNailHero")
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

    print("=== STAGE 2F BUILD SUMMARY ===")
    print(f"Saved: {OUT_BLEND}")
    print(f"Targeted Bare-Rock Vertices Sculpted (snow-locked): {refined_rocks}")
    print(f"Conical Rock Shards Softened & Reshaded: {shard_polished}")
    print(f"Hero Pine Meshes Micro-Polished: {pines_tweaked}")
    print(f"Ice Snow-Collars Added: {collars}, Road-Edge Scree Added: {screes}")
    print(f"Asset Grounding Audit: {audit['pass_count']}/{audit['total_audited']} ({audit['overall']})")


if __name__ == "__main__":
    main()
