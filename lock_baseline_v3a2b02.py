"""
Stage 3A.2B.0.2 (Subphase B0.2a): Baseline Verification, Z-01 Region Lock & Baseline Clay Render
  - Re-verifies B0.1 baseline dragonspine_geology_finalized_v3a2b01.blend (reopen, 8 shared rocks,
    B0.1 core topology, unmodified verify_snow_physics 3/3 PASS, frozen landmark, external deps).
  - Captures exact geometry & transform SHA-256 hash snapshot of ALL non-Z-01 objects (including
    100% of B0.1 R1_* objects and all 33 formal cameras) into renders/stage_3a2b02/baseline_lock_snapshot.json.
  - Renders authentic neutral-clay Expansion_Baseline_Clay.png (1920x1080) directly from untouched B0.1.
"""
import os
import sys
import json
import time
import hashlib
import subprocess
from datetime import datetime, timezone
import bpy
import bmesh
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

import verify_snow_physics as vsp

B01_BLEND = os.path.join(REPO_ROOT, "dragonspine_geology_finalized_v3a2b01.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b02")

# Exact Z-01 Construction Zone Definition (East Midground Adjacent Expansion Zone)
Z01_BOUNDS = {
    "zone_id": "Z-01",
    "zone_name": "East Midground Fault-Terrace & Ridge Expansion",
    "x_min_m": 12.0,
    "x_max_m": 92.0,
    "y_min_m": 124.0,
    "y_max_m": 208.0,
    "north_interlock_y_max_m": 214.0,  # Solid overlap into B0.1 south belly without modifying B0.1!
    "z_range_planned_m": [7.0, 98.0],
    "b01_interface_band_y_m": [204.0, 214.0],
    "target_full_scene_tri_budget_max": 1500000,
    "planned_delta_tris": [90000, 165000],
}

# Exact 15 superseded old 3A.2A-R rocks strictly inside Z-01 (archived to hidden Z01_BASELINE_REFERENCE)
Z01_SUPERSEDED_OLD_ROCKS = [
    "FW_R06_BendFace_A03",
    "FW_R07_MidBridge_D02",
    "FW_R08_ExitEscarp_D02",
    "FW_R13_UpperCliff3_D02",
    "FW_R14_UpperCliff4_A03",
    "PM_R06_MG_Bastion2_D01",
    "PM_R07_MG_Bastion3_D01",
    "CONN_R04_MidJoint_A04",
    "CONN_R05_ExitJoint_A02",
    "CONN_R09_CoreLink2_A04",
    "SEC_R05_MidTerrace_A02",
    "SEC_R06_ExitRib_A05",
    "TAL_R08_MidScree_A06",
    "TAL_R09_UpperScree_A06",
    "TAL_R10_ExitFoot_A04",
]

# Smooth old cores allowed ONLY local interior recession inside Z-01 (0.000m change outside Z-01!)
Z01_LOCAL_RECESS_CORES = [
    "GEO_Core_04_Right_MG_FaultSpur",
    "GEO_Core_02_Right_FG_Flank",
    "GEO_Core_06_Back_East_PeakRange",
]

SHARED_ROCK_MESHES = [
    "ROCK_A01_TiltedFaultWall",
    "ROCK_A02_SteppedTerrace",
    "ROCK_A03_JaggedRidgePeak",
    "ROCK_A04_FracturedBoulder",
    "ROCK_A05_ErodedPillar",
    "ROCK_A06_TalusScreeCluster",
    "ROCK_D01_StratifiedRidgeMass",
    "ROCK_D02_FracturedCliffEscarpment",
]


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mesh_geometry_hash(me):
    h = hashlib.sha256()
    for v in me.vertices:
        h.update(f"{v.co.x:.4f},{v.co.y:.4f},{v.co.z:.4f};".encode("ascii"))
    for p in me.polygons:
        h.update((",".join(str(i) for i in p.vertices) + "|").encode("ascii"))
    return h.hexdigest()


def outside_z01_vertices_hash(obj):
    """Hash ONLY vertices strictly outside Z-01 bounding box (X=[12..92], Y=[124..208])
    so we can mathematically prove 0.000m drift outside Z-01 even on locally recessed cores!"""
    mw = obj.matrix_world
    h = hashlib.sha256()
    cnt = 0
    for v in obj.data.vertices:
        p = mw @ v.co
        in_z01 = (12.0 <= p.x <= 92.0) and (124.0 <= p.y <= 208.0)
        if not in_z01:
            h.update(f"{v.index}:{p.x:.4f},{p.y:.4f},{p.z:.4f};".encode("ascii"))
            cnt += 1
    return h.hexdigest(), cnt


def obj_transform_sig(obj):
    m = obj.matrix_world
    return [round(m[r][c], 5) for r in range(4) for c in range(4)]


def check_mesh_topo(me):
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    open_e = sum(1 for e in bm.edges if len(e.link_faces) == 1)
    nm_e = sum(1 for e in bm.edges if not e.is_manifold)
    deg_f = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
    inc_n = sum(1 for e in bm.edges if len(e.link_faces) == 2 and not e.is_contiguous)
    n_v, n_f = len(bm.verts), len(bm.faces)
    bm.free()
    return {
        "verts": n_v,
        "faces": n_f,
        "open_edges": open_e,
        "non_manifold_edges": nm_e,
        "degenerate_faces": deg_f,
        "inconsistent_normals": inc_n,
        "pass": (open_e == 0 and nm_e == 0 and deg_f == 0 and inc_n == 0),
    }


def render_baseline_clay(out_path):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 20
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05

    # Hide baseline ref & snow test for pure clay baseline overview of Z-01 + Z-00!
    for cname in ("R1_BASELINE_REFERENCE", "R1_SNOW_TEST", "SNOW_TEST"):
        col = bpy.data.collections.get(cname)
        if col:
            col.hide_render = True
            for o in col.objects:
                o.hide_render = True

    # Temporary read-only overview camera aimed squarely at Z-01 (Y=124..208) + Z-00 (Y=204..262) seam!
    cd = bpy.data.cameras.new("_TMP_B02_BASE_CAM")
    cd.lens = 24.0
    cd.clip_start = 0.2
    cd.clip_end = 1500.0
    cam = bpy.data.objects.new("_TMP_B02_BASE_CAM", cd)
    scene.collection.objects.link(cam)
    cam.location = Vector((-68.0, 96.0, 94.0))
    cam.rotation_euler = (Vector((52.0, 182.0, 44.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    scene.camera = cam
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = round(time.time() - t0, 1)
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cd, do_unlink=True)
    return dt


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=B01_BLEND)
    b01_sha = sha256_file(B01_BLEND)

    # 1. LFS check
    lfs_out = subprocess.check_output(["git", "lfs", "ls-files"], cwd=REPO_ROOT, text=True)
    lfs_ok = any("dragonspine_geology_finalized_v3a2b01.blend" in ln and "*" in ln for ln in lfs_out.splitlines())

    # 2. Shared rock source hashes & topology
    rock_hashes = {}
    rock_topo_all_ok = True
    for rname in SHARED_ROCK_MESHES:
        me = bpy.data.meshes[rname]
        t = check_mesh_topo(me)
        rock_topo_all_ok = rock_topo_all_ok and t["pass"]
        rock_hashes[rname] = {"sha256": mesh_geometry_hash(me), "topo": t}

    # 3. B0.1 Core topology
    b01_core = bpy.data.objects["R1_GEO_Core_ExitEast_Sculpted"]
    b01_core_topo = check_mesh_topo(b01_core.data)

    # 4. Unmodified verify_snow_physics check on all 3 baseline snow meshes
    snow_names = ["R1_SNOW_ExitTerrace", "SNOW_3A2AR_FG_Terrace", "SNOW_3A2AR_Mid_Ledge"]
    legal_supports = [
        o for o in bpy.data.objects
        if o.type == 'MESH' and any(
            c.name in (
                "R1_GEOLOGY_CORE", "R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES",
                "R1_CONNECTION_GEOMETRY", "CANYON_GEOLOGY_CORE", "PRIMARY_FAULT_WALLS",
                "SECONDARY_ROCK_LAYERS",
            )
            for c in o.users_collection
        )
    ]
    sup_entries = []
    for o in legal_supports:
        bvh_s, aabb_s = vsp.build_world_bvh(o)
        sup_entries.append((o.name, bvh_s, aabb_s, False))
    snow_res = {}
    snow_all_pass = True
    for sn in snow_names:
        so = bpy.data.objects[sn]
        r = vsp.verify_snow_object(so, sup_entries)
        snow_res[sn] = {"status": r["status"], "max_hover_gap_m": r["max_hover_gap_m"], "floating_area_ratio": r["floating_area_ratio"]}
        if r["status"] != "PASS":
            snow_all_pass = False

    # 5. Hash snapshot of ALL objects outside Z-01 (including 100% of B0.1 R1_* objects!)
    excluded_from_strict_full_hash = set(Z01_SUPERSEDED_OLD_ROCKS) | set(Z01_LOCAL_RECESS_CORES)
    strict_frozen_objects = {}
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != 'MESH':
            continue
        if o.name in excluded_from_strict_full_hash:
            continue
        strict_frozen_objects[o.name] = {
            "collections": [c.name for c in o.users_collection],
            "mesh_name": o.data.name,
            "transform": obj_transform_sig(o),
            "geom_sha256": mesh_geometry_hash(o.data),
        }

    # Partial outside-Z-01 vertex hashes for the 3 locally recessed smooth cores
    partial_core_outside_hashes = {}
    for cname in Z01_LOCAL_RECESS_CORES:
        o = bpy.data.objects[cname]
        h, cnt = outside_z01_vertices_hash(o)
        partial_core_outside_hashes[cname] = {
            "outside_z01_vert_count": cnt,
            "total_vert_count": len(o.data.vertices),
            "outside_z01_sha256": h,
            "transform": obj_transform_sig(o),
        }

    # Formal cameras snapshot (all 33 existing cameras!)
    cameras_snapshot = {}
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type != 'CAMERA':
            continue
        cameras_snapshot[o.name] = {
            "type": o.data.type,
            "lens": round(o.data.lens, 4),
            "ortho_scale": round(o.data.ortho_scale, 4),
            "transform": obj_transform_sig(o),
        }

    # Missing external deps
    missing_deps = [img.filepath for img in bpy.data.images if img.filepath and not img.packed_file and not os.path.exists(bpy.path.abspath(img.filepath))]

    # Render Expansion_Baseline_Clay.png directly from untouched B0.1!
    base_png = os.path.join(OUT_DIR, "Expansion_Baseline_Clay.png")
    dt_base = render_baseline_clay(base_png)

    snapshot = {
        "stage": "3A.2B.0.2-B0.2a",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "baseline_blend": os.path.basename(B01_BLEND),
        "baseline_blend_sha256": b01_sha,
        "git_lfs_verified": lfs_ok,
        "blend_reopen_ok": True,
        "missing_external_dependencies": missing_deps,
        "verify_snow_physics_sha256": sha256_file(os.path.join(REPO_ROOT, "verify_snow_physics.py")),
        "z01_construction_zone": Z01_BOUNDS,
        "z01_superseded_old_rocks_15": Z01_SUPERSEDED_OLD_ROCKS,
        "z01_local_recess_cores_3": Z01_LOCAL_RECESS_CORES,
        "baseline_verification": {
            "shared_rocks_8_topo_all_pass": rock_topo_all_ok,
            "b01_core_topo": b01_core_topo,
            "snow_physics_3_of_3_pass": snow_all_pass,
            "snow_details": snow_res,
            "frozen_landmark_present": bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder") is not None,
            "overall_baseline_pass": bool(lfs_ok and rock_topo_all_ok and b01_core_topo["pass"] and snow_all_pass and len(missing_deps) == 0),
        },
        "shared_rock_meshes_8": rock_hashes,
        "strict_frozen_mesh_objects_count": len(strict_frozen_objects),
        "strict_frozen_mesh_objects": strict_frozen_objects,
        "partial_recess_cores_outside_z01_hashes": partial_core_outside_hashes,
        "formal_cameras_33_snapshot": cameras_snapshot,
        "baseline_render": {
            "file": "Expansion_Baseline_Clay.png",
            "resolution": "1920x1080",
            "samples": 20,
            "render_sec": dt_base,
        },
    }

    snap_path = os.path.join(OUT_DIR, "baseline_lock_snapshot.json")
    with open(snap_path, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, indent=2, ensure_ascii=False)

    print(f"=== B0.2.1 BASELINE LOCK COMPLETE ===")
    print(f"  overall_baseline_pass = {snapshot['baseline_verification']['overall_baseline_pass']}")
    print(f"  strict_frozen_objects = {len(strict_frozen_objects)} (incl. 100% B0.1 R1_*!)")
    print(f"  formal_cameras_locked = {len(cameras_snapshot)}")
    print(f"  Expansion_Baseline_Clay.png rendered in {dt_base}s")


if __name__ == "__main__":
    main()
