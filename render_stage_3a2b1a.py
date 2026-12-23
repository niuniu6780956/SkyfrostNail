"""
Stage 3A.2B.1A Official 20-View Neutral-Clay Verification Render Suite (1920x1080)
  Supports:
    --stage b1a1 : Renders 3 spatial/core verification views from B1A.1 core-only blend:
                   Z02A_Region_Map.png, Z02A_Spatial_Blockout.png, Z02A_CoreOnly.png
    --stage full : Renders the remaining 16 views from finalized dragonspine_canyon_expansion_v3a2b1a.blend
                   (plus real untouched B0.2R Left vs B1A Right comparison!) and writes render_manifest.json.
                   Note: Z02A_Baseline_Clay.png (from B1A.0) + 3 B1A.1 views + 16 final views = ALL 20 REQUIRED!

All 20 Required 1920x1080 Renders in renders/stage_3a2b1a/:
   1. Z02A_Region_Map.png
   2. Z02A_Baseline_Clay.png
   3. Z02A_Spatial_Blockout.png
   4. Z02A_CoreOnly.png
   5. Z02A_Final_Overview.png
   6. Z02A_Final_Front.png
   7. Z02A_Final_Back.png
   8. Z02A_Final_Left.png
   9. Z02A_Final_Right.png
  10. Z02A_Final_Top.png
  11. Z02A_HumanEye_01.png
  12. Z02A_HumanEye_02.png
  13. Z02A_Ridge_Silhouette.png
  14. Z02A_FaultStrata_Closeup.png
  15. Z02A_RockCore_Connection.png
  16. Z02A_MountainFoot.png
  17. Z02A_Region_Transition.png
  18. Canyon_EastWest_Balance.png
  19. B02R_vs_B1A_Overview.png
  20. Z02A_SnowRock_Closeup.png
"""
import os
import sys
import json
import time
import shutil
import hashlib
import argparse
from datetime import datetime, timezone
import numpy as np
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from render_stage_3a2b01 import _draw_line, _draw_badge, stitch_side_by_side_1920x1080
from render_stage_3a2b02 import configure_cycles, render_cam, sha256_file

B02R_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02r.blend")
B1A_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1a.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b1a")


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--stage", choices=["b1a1", "full"], default="full")
    p.add_argument("--blend", default=B1A_BLEND)
    p.add_argument("--only", default="", help="Optional comma-separated output filenames for selective re-render")
    return p.parse_args(argv)


def apply_vis_mode_b1a(mode):
    hidden_ref_cols = {"R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE"}
    snow_cols = {"R1_SNOW_TEST", "SNOW_TEST", "Z01_SNOW_TEST", "Z02A_SNOW_TEST"}
    z02a_region_cols = {
        "Z02A_GEOLOGY_CORE", "Z02A_PRIMARY_STRATA", "Z02A_SECONDARY_FRACTURES",
        "Z02A_TALUS_TRANSITION", "Z02A_CONNECTION_GEOMETRY",
        "TERRAIN_PATH", "SCALE_REFERENCES", "R1_SCALE_REFERENCE",
    }

    for col in bpy.data.collections:
        col.hide_render = False

    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        cols = set(c.name for c in o.users_collection)
        if cols & hidden_ref_cols:
            o.hide_render = True
            continue
        if mode == "core_only":
            o.hide_render = (o.name != "Z02A_GEO_Core_WestNorth_Sculpted")
        elif mode == "z02a_isolated":
            o.hide_render = not bool(cols & z02a_region_cols)
        elif mode == "full_snow":
            o.hide_render = False
        else:  # full_clay
            o.hide_render = bool(cols & snow_cols)


def annotate_z02a_region_map(cam_obj, raw_path, out_path):
    scene = bpy.context.scene
    im = bpy.data.images.load(raw_path)
    w, h = im.size[0], im.size[1]
    arr = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(im)

    def proj(x, y, z=48.0):
        co = world_to_camera_view(scene, cam_obj, Vector((x, y, z)))
        return int(round(co.x * w)), int(round(co.y * h))

    zones = [
        ("Z-00 B0.1 FROZEN",        ( 10.0, 204.0,  80.0, 262.0), 55.0, (0.18, 0.86, 0.42), 4, None),
        ("Z-01 B0.2R FROZEN",       ( 12.0, 124.0,  92.0, 208.0), 45.0, (0.95, 0.65, 0.15), 4, None),
        ("Z-02A B1A ACTIVE",        (-95.0, 185.0, -10.0, 255.0), 55.0, (0.12, 0.85, 0.98), 5, None),
        ("Z-02B PENDING (WEST S)",  (-95.0, 115.0, -10.0, 185.0), 42.0, (0.45, 0.58, 0.88), 3, None),
        ("Z-03 ENTRY (PENDING)",    (-85.0,  15.0,  85.0, 124.0), 30.0, (0.72, 0.62, 0.95), 3, None),
        ("Z-04 BACK PEAKS (PEND)",  (-175.0, 262.0, 175.0, 420.0),75.0, (0.92, 0.36, 0.42), 3, (-95.0, 295.0)),
        ("Z-06 ROAD (PROTECTED)",   (-26.0,  10.0,  16.0, 260.0), 18.0, (0.95, 0.92, 0.25), 2, (0.0, 155.0)),
    ]
    for label, (x0, y0, x1, y1), z, col, thick, label_xy in zones:
        p0, p1, p2, p3 = proj(x0, y0, z), proj(x1, y0, z), proj(x1, y1, z), proj(x0, y1, z)
        rgb = np.array(col, dtype=np.float32)
        _draw_line(arr, p0[0], p0[1], p1[0], p1[1], rgb, thick)
        _draw_line(arr, p1[0], p1[1], p2[0], p2[1], rgb, thick)
        _draw_line(arr, p2[0], p2[1], p3[0], p3[1], rgb, thick)
        _draw_line(arr, p3[0], p3[1], p0[0], p0[1], rgb, thick)
        lx, ly = label_xy if label_xy is not None else (0.5 * (x0 + x1), 0.5 * (y0 + y1))
        pc = proj(lx, ly, z)
        _draw_badge(arr, pc[0], pc[1], label, rgb, scale=2)

    lm_pt = proj(-2.0, 325.0, 82.0)
    lm_col = np.array([0.25, 0.95, 0.95], dtype=np.float32)
    _draw_line(arr, lm_pt[0] - 14, lm_pt[1], lm_pt[0] + 14, lm_pt[1], lm_col, 3)
    _draw_line(arr, lm_pt[0], lm_pt[1] - 14, lm_pt[0], lm_pt[1] + 14, lm_col, 3)
    _draw_badge(arr, lm_pt[0], lm_pt[1] - 28, "FROZEN LANDMARK (-2, 325)", lm_col, scale=2)
    _draw_badge(arr, w // 2, h - 26,
                "STAGE 3A.2B.1A CANYON EXPANSION MAP (Z-02A WEST-NORTH + Z-01/Z-00 FROZEN)",
                np.array([0.92, 0.92, 0.92], dtype=np.float32), scale=2)

    out_img = bpy.data.images.new(os.path.basename(out_path), width=w, height=h, alpha=False)
    out_img.pixels = np.clip(arr, 0.0, 1.0).ravel().tolist()
    out_img.filepath_raw = out_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[ANNOTATED MAP] {os.path.basename(out_path)} (1920x1080)", flush=True)


def run_b1a1_renders(blend_path):
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_b1a1")
    os.makedirs(tmp_dir, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=blend_path)

    # 1. Z02A_Region_Map.png (existing untouched CAM_02_TopView + projected zone boundaries)
    apply_vis_mode_b1a("full_clay")
    raw_map = os.path.join(tmp_dir, "raw_top.png")
    cam_top = bpy.data.objects["CAM_02_TopView"]
    render_cam(cam_top, raw_map, 1920, 1080, samples=16)
    annotate_z02a_region_map(cam_top, raw_map, os.path.join(OUT_DIR, "Z02A_Region_Map.png"))

    # 2. Z02A_Spatial_Blockout.png (East-West canyon spatial overview with new Z-02A core BEFORE rocks!)
    apply_vis_mode_b1a("full_clay")
    render_cam(bpy.data.objects["Z02A_CAM_14_EastWestBal"], os.path.join(OUT_DIR, "Z02A_Spatial_Blockout.png"), 1920, 1080, samples=18)

    # 3. Z02A_CoreOnly.png (isolated Z02A_GEO_Core_WestNorth_Sculpted!)
    apply_vis_mode_b1a("core_only")
    render_cam(bpy.data.objects["Z02A_CAM_01_Overview"], os.path.join(OUT_DIR, "Z02A_CoreOnly.png"), 1920, 1080, samples=18)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("=== B1A.1 SPATIAL BLOCKOUT & CORE-ONLY RENDERS COMPLETE ===")


def run_full_renders(blend_path, only_set):
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_b1a")
    os.makedirs(tmp_dir, exist_ok=True)

    b1a_sha = sha256_file(blend_path)
    b02r_sha = sha256_file(B02R_BLEND)

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    params = {}

    single_views = [
        ("Z02A_Final_Overview.png",      "Z02A_CAM_01_Overview",     "full_clay",     20),
        ("Z02A_Final_Front.png",         "Z02A_CAM_02_Front",        "full_clay",     18),
        ("Z02A_Final_Back.png",          "Z02A_CAM_03_Back",         "full_clay",     20),
        ("Z02A_Final_Left.png",          "Z02A_CAM_04_Left_North",   "full_clay",     18),
        ("Z02A_Final_Right.png",         "Z02A_CAM_05_Right_South",  "full_clay",     18),
        ("Z02A_Final_Top.png",           "Z02A_CAM_06_Top",          "full_clay",     18),
        ("Z02A_HumanEye_01.png",         "Z02A_CAM_07_HumanEye_01",  "full_clay",     20),
        ("Z02A_HumanEye_02.png",         "Z02A_CAM_08_HumanEye_02",  "full_clay",     20),
        ("Z02A_Ridge_Silhouette.png",    "Z02A_CAM_09_RidgeSilh",    "full_clay",     18),
        ("Z02A_FaultStrata_Closeup.png", "Z02A_CAM_10_FaultCloseup", "full_clay",     20),
        ("Z02A_RockCore_Connection.png", "Z02A_CAM_11_RockConn",     "full_clay",     22),
        ("Z02A_MountainFoot.png",        "Z02A_CAM_12_MountainFoot", "full_clay",     22),
        ("Z02A_Region_Transition.png",   "Z02A_CAM_13_Transition",   "full_clay",     20),
        ("Canyon_EastWest_Balance.png",  "Z02A_CAM_14_EastWestBal",  "full_clay",     20),
    ]

    for fname, cname, mode, spp in single_views:
        if only_set and fname not in only_set:
            continue
        apply_vis_mode_b1a(mode)
        dt = render_cam(bpy.data.objects[cname], os.path.join(OUT_DIR, fname), 1920, 1080, samples=spp)
        params[fname] = {"camera": cname, "mode": mode, "resolution": "1920x1080", "samples": spp, "render_sec": dt}

    # Snow-Rock 1x2 Closeup (Left: Z02A_SNOW_02_CirqueBench, Right: Z02A_SNOW_04_NorthUpperBench)
    if (not only_set) or ("Z02A_SnowRock_Closeup.png" in only_set):
        apply_vis_mode_b1a("full_snow")
        p_l = os.path.join(tmp_dir, "snow_l.png")
        p_r = os.path.join(tmp_dir, "snow_r.png")
        dt1 = render_cam(bpy.data.objects["Z02A_CAM_15_SnowClose_L"], p_l, 958, 1080, samples=22)
        dt2 = render_cam(bpy.data.objects["Z02A_CAM_16_SnowClose_R"], p_r, 958, 1080, samples=22)
        stitch_side_by_side_1920x1080(p_l, p_r, os.path.join(OUT_DIR, "Z02A_SnowRock_Closeup.png"))
        params["Z02A_SnowRock_Closeup.png"] = {
            "camera": "Z02A_CAM_15_SnowClose_L + Z02A_CAM_16_SnowClose_R",
            "mode": "full_snow",
            "resolution": "1920x1080 (958x1080 x2)",
            "samples": 22,
            "render_sec": round(dt1 + dt2, 1),
        }

    # B02R_vs_B1A_Overview.png: TRUE untouched B0.2R Left vs TRUE B1A Right using exact Z02A_CAM_01_Overview!
    if (not only_set) or ("B02R_vs_B1A_Overview.png" in only_set):
        apply_vis_mode_b1a("full_clay")
        cam_ov = bpy.data.objects["Z02A_CAM_01_Overview"]
        cam_loc = cam_ov.location.copy()
        cam_rot = cam_ov.rotation_euler.copy()
        cam_lens = cam_ov.data.lens
        p_after = os.path.join(tmp_dir, "cmp_after.png")
        dt_a = render_cam(cam_ov, p_after, 958, 1080, samples=20)

        bpy.ops.wm.open_mainfile(filepath=B02R_BLEND)
        apply_vis_mode_b1a("full_clay")
        cd = bpy.data.cameras.new("_TMP_CMP_OV")
        cd.lens = cam_lens
        cd.clip_start = 0.2
        cd.clip_end = 1500.0
        cobj = bpy.data.objects.new("_TMP_CMP_OV", cd)
        bpy.context.scene.collection.objects.link(cobj)
        cobj.location = cam_loc
        cobj.rotation_euler = cam_rot
        p_before = os.path.join(tmp_dir, "cmp_before.png")
        dt_b = render_cam(cobj, p_before, 958, 1080, samples=20)
        stitch_side_by_side_1920x1080(p_before, p_after, os.path.join(OUT_DIR, "B02R_vs_B1A_Overview.png"))
        params["B02R_vs_B1A_Overview.png"] = {
            "camera": "Z02A_CAM_01_Overview (Left: untouched B0.2R | Right: B1A)",
            "mode": "full_clay",
            "resolution": "1920x1080 (958x1080 x2)",
            "samples": 20,
            "render_sec": round(dt_a + dt_b, 1),
        }

    shutil.rmtree(tmp_dir, ignore_errors=True)

    required_20 = [
        "Z02A_Region_Map.png",
        "Z02A_Baseline_Clay.png",
        "Z02A_Spatial_Blockout.png",
        "Z02A_CoreOnly.png",
        "Z02A_Final_Overview.png",
        "Z02A_Final_Front.png",
        "Z02A_Final_Back.png",
        "Z02A_Final_Left.png",
        "Z02A_Final_Right.png",
        "Z02A_Final_Top.png",
        "Z02A_HumanEye_01.png",
        "Z02A_HumanEye_02.png",
        "Z02A_Ridge_Silhouette.png",
        "Z02A_FaultStrata_Closeup.png",
        "Z02A_RockCore_Connection.png",
        "Z02A_MountainFoot.png",
        "Z02A_Region_Transition.png",
        "Canyon_EastWest_Balance.png",
        "B02R_vs_B1A_Overview.png",
        "Z02A_SnowRock_Closeup.png",
    ]
    all_present = all(os.path.exists(os.path.join(OUT_DIR, f)) for f in required_20)
    manifest = {
        "stage": "3A.2B.1A",
        "blend_file": os.path.basename(blend_path),
        "blend_sha256": b1a_sha,
        "before_b02r_blend_file": os.path.basename(B02R_BLEND),
        "before_b02r_blend_sha256": b02r_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "render_engine": "CYCLES (CPU, OpenImageDenoise, AgX - Medium High Contrast, exposure=-0.05)",
        "total_render_wall_sec": round(time.time() - t_start, 1),
        "all_before_panels_from_actual_b02r_blend": True,
        "required_20_renders": required_20,
        "all_20_present": all_present,
        "per_view_parameters": params,
    }
    with open(os.path.join(OUT_DIR, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2B.1A RENDERS COMPLETE (20/20={all_present}, total={manifest['total_render_wall_sec']}s) ===")


def main():
    args = parse_args()
    if args.stage == "b1a1":
        run_b1a1_renders(args.blend)
    else:
        only_set = set(x.strip() for x in args.only.split(",") if x.strip()) if args.only else set()
        run_full_renders(args.blend, only_set)


if __name__ == "__main__":
    main()
