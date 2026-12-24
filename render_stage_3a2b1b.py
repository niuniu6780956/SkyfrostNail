"""
Stage 3A.2B.1B Official 20-View Neutral-Clay Verification Render Suite (1920x1080)
  Supports:
    --stage b1b0 : Renders Performance_Optimization_BeforeAfter.png (untouched B1A Left vs B1B.0 LOD1_Far Right!)
    --stage b1b2 : Renders Z02B_Region_Map.png & Z02B_Spatial_Blockout.png (before full rocks!)
    --stage full : Renders all remaining 16 views from finalized dragonspine_canyon_expansion_v3a2b1b.blend
                   (completing ALL 20 REQUIRED 1920x1080 views + render_manifest.json!)

All 20 Required 1920x1080 Renders in renders/stage_3a2b1b/:
   1. B1A_vs_B1B_Overview.png
   2. Performance_Optimization_BeforeAfter.png
   3. Z02B_Region_Map.png
   4. Z02B_Spatial_Blockout.png
   5. Z02B_Final_Overview.png
   6. Z02B_Final_Front.png
   7. Z02B_Final_Back.png
   8. Z02B_Final_Left.png
   9. Z02B_Final_Right.png
  10. Z02B_Final_Top.png
  11. Z02B_HumanEye_01.png
  12. Z02B_HumanEye_02.png
  13. Z02B_RockCore_Connection.png
  14. Z02B_FaultStrata_Closeup.png
  15. Z02B_MountainFoot.png
  16. Z02B_Region_Transition.png
  17. Z02B_Ridge_Silhouette.png
  18. Z02B_SnowRock_Closeup.png
  19. B1A_Connection_Diagnostic.png
  20. Canyon_EastWest_Balance.png
"""
import os
import sys
import json
import time
import shutil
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
from render_stage_3a2b02 import render_cam, sha256_file

B1A_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1a.blend")
B1B_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b1b.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b1b")


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--stage", choices=["b1b0", "b1b2", "full"], default="full")
    p.add_argument("--blend", default=B1B_BLEND)
    p.add_argument("--only", default="")
    return p.parse_args(argv)


def apply_vis_mode_b1b(mode):
    hidden_refs = {"R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE", "Z02A_BASELINE_REFERENCE", "Z02B_BASELINE_REFERENCE"}
    snow_cols = {"R1_SNOW_TEST", "SNOW_TEST", "Z01_SNOW_TEST", "Z02A_SNOW_TEST", "Z02B_SNOW_TEST"}
    for col in bpy.data.collections:
        col.hide_render = False
    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        cols = {c.name for c in o.users_collection}
        if cols & hidden_refs:
            o.hide_render = True
            continue
        if mode == "full_snow":
            o.hide_render = False
        else:  # full_clay
            o.hide_render = bool(cols & snow_cols)


def annotate_z02b_region_map(cam_obj, raw_path, out_path):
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
        ("Z-02A B1A FROZEN",        (-95.0, 185.0, -10.0, 255.0), 55.0, (0.28, 0.72, 0.96), 4, None),
        ("Z-02B B1B ACTIVE",        (-95.0, 115.0,   4.0, 185.0), 45.0, (0.96, 0.32, 0.82), 5, (-50.0, 150.0)),
        ("Z-03 ENTRY (PENDING)",    (-85.0,  15.0,  85.0, 115.0), 30.0, (0.72, 0.62, 0.95), 3, None),
        ("Z-04 BACK PEAKS (LOD1)",  (-175.0, 262.0, 175.0, 420.0),75.0, (0.92, 0.36, 0.42), 3, (-95.0, 295.0)),
        ("Z-06 ROAD (PROTECTED)",   (-26.0,  10.0,  22.0, 260.0), 18.0, (0.95, 0.92, 0.25), 2, (2.0, 208.0)),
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
                "STAGE 3A.2B.1B CANYON EXPANSION MAP (Z-02B WEST-SOUTH + Z-02A/Z-01/Z-00 FROZEN)",
                np.array([0.92, 0.92, 0.92], dtype=np.float32), scale=2)

    out_img = bpy.data.images.new(os.path.basename(out_path), width=w, height=h, alpha=False)
    out_img.pixels = np.clip(arr, 0.0, 1.0).ravel().tolist()
    out_img.filepath_raw = out_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[ANNOTATED MAP] {os.path.basename(out_path)} (1920x1080)", flush=True)


def run_b1b0_perf_comparison(lod_blend_path):
    """Render identical-camera 1920x1080 side-by-side: Untouched B1A (1,452,298 tris) Left vs B1B.0 LOD1 (~1,343k tris) Right!"""
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_perf")
    os.makedirs(tmp_dir, exist_ok=True)

    # Wide panoramic canyon camera framing the far background peaks (Y>260 & outer flanks) where LOD1_Far was applied!
    cam_loc = Vector((0.0, 72.0, 92.0))
    cam_tgt = Vector((0.0, 290.0, 72.0))
    cam_rot = (cam_tgt - cam_loc).to_track_quat('-Z', 'Y').to_euler()

    def _render_panel(bpath, out_p):
        bpy.ops.wm.open_mainfile(filepath=bpath)
        apply_vis_mode_b1b("full_clay")
        cd = bpy.data.cameras.new("_TMP_PERF_CAM")
        cd.lens = 22.0
        cd.clip_start = 0.2
        cd.clip_end = 1500.0
        co = bpy.data.objects.new("_TMP_PERF_CAM", cd)
        bpy.context.scene.collection.objects.link(co)
        co.location = cam_loc
        co.rotation_euler = cam_rot
        render_cam(co, out_p, 958, 1080, samples=20)

    p_before = os.path.join(tmp_dir, "perf_before.png")
    p_after = os.path.join(tmp_dir, "perf_after.png")
    _render_panel(B1A_BLEND, p_before)
    _render_panel(lod_blend_path, p_after)
    stitch_side_by_side_1920x1080(p_before, p_after, os.path.join(OUT_DIR, "Performance_Optimization_BeforeAfter.png"))
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("=== B1B.0 PERFORMANCE BEFORE/AFTER COMPARISON RENDERED ===")


def run_b1b2_renders(core_blend_path):
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_b1b2")
    os.makedirs(tmp_dir, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=core_blend_path)

    apply_vis_mode_b1b("full_clay")
    raw_map = os.path.join(tmp_dir, "raw_top.png")
    cam_top = bpy.data.objects["CAM_02_TopView"]
    render_cam(cam_top, raw_map, 1920, 1080, samples=16)
    annotate_z02b_region_map(cam_top, raw_map, os.path.join(OUT_DIR, "Z02B_Region_Map.png"))

    apply_vis_mode_b1b("full_clay")
    render_cam(bpy.data.objects["Z02B_CAM_14_EastWestBal"], os.path.join(OUT_DIR, "Z02B_Spatial_Blockout.png"), 1920, 1080, samples=18)

    shutil.rmtree(tmp_dir, ignore_errors=True)
    print("=== B1B.2 REGION MAP & SPATIAL BLOCKOUT RENDERS COMPLETE ===")


def run_full_renders(blend_path, only_set):
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_b1b")
    os.makedirs(tmp_dir, exist_ok=True)

    b1b_sha = sha256_file(blend_path)
    b1a_sha = sha256_file(B1A_BLEND)

    bpy.ops.wm.open_mainfile(filepath=blend_path)
    params = {}

    single_views = [
        ("Z02B_Final_Overview.png",      "Z02B_CAM_01_Overview",     "full_clay", 20),
        ("Z02B_Final_Front.png",         "Z02B_CAM_02_Front",        "full_clay", 18),
        ("Z02B_Final_Back.png",          "Z02B_CAM_03_Back",         "full_clay", 20),
        ("Z02B_Final_Left.png",          "Z02B_CAM_04_Left_North",   "full_clay", 18),
        ("Z02B_Final_Right.png",         "Z02B_CAM_05_Right_South",  "full_clay", 18),
        ("Z02B_Final_Top.png",           "Z02B_CAM_06_Top",          "full_clay", 18),
        ("Z02B_HumanEye_01.png",         "Z02B_CAM_07_HumanEye_01",  "full_clay", 20),
        ("Z02B_HumanEye_02.png",         "Z02B_CAM_08_HumanEye_02",  "full_clay", 20),
        ("Z02B_RockCore_Connection.png", "Z02B_CAM_11_RockConn",     "full_clay", 22),
        ("Z02B_FaultStrata_Closeup.png", "Z02B_CAM_10_FaultCloseup", "full_clay", 20),
        ("Z02B_MountainFoot.png",        "Z02B_CAM_12_MountainFoot", "full_clay", 22),
        ("Z02B_Region_Transition.png",   "Z02B_CAM_13_Transition",   "full_clay", 20),
        ("Z02B_Ridge_Silhouette.png",    "Z02B_CAM_09_RidgeSilh",    "full_clay", 18),
        ("Canyon_EastWest_Balance.png",  "Z02B_CAM_14_EastWestBal",  "full_clay", 20),
    ]
    for fname, cname, mode, spp in single_views:
        if only_set and fname not in only_set:
            continue
        apply_vis_mode_b1b(mode)
        dt = render_cam(bpy.data.objects[cname], os.path.join(OUT_DIR, fname), 1920, 1080, samples=spp)
        params[fname] = {"camera": cname, "mode": mode, "resolution": "1920x1080", "samples": spp, "render_sec": dt}

    # SnowRock 1x2 Closeup (Left: Z02B_SNOW_02_CentralBendDrift, Right: Z02B_SNOW_03_NorthLinkBench)
    if (not only_set) or ("Z02B_SnowRock_Closeup.png" in only_set):
        apply_vis_mode_b1b("full_snow")
        p_l = os.path.join(tmp_dir, "snow_l.png")
        p_r = os.path.join(tmp_dir, "snow_r.png")
        dt1 = render_cam(bpy.data.objects["Z02B_CAM_15_SnowClose_L"], p_l, 958, 1080, samples=22)
        dt2 = render_cam(bpy.data.objects["Z02B_CAM_16_SnowClose_R"], p_r, 958, 1080, samples=22)
        stitch_side_by_side_1920x1080(p_l, p_r, os.path.join(OUT_DIR, "Z02B_SnowRock_Closeup.png"))
        params["Z02B_SnowRock_Closeup.png"] = {
            "camera": "Z02B_CAM_15_SnowClose_L + Z02B_CAM_16_SnowClose_R",
            "mode": "full_snow", "resolution": "1920x1080 (958x1080 x2)", "samples": 22, "render_sec": round(dt1 + dt2, 1),
        }

    # B1A_vs_B1B_Overview.png: TRUE untouched B1A Left vs TRUE B1B Right using identical Z02B_CAM_01_Overview!
    if (not only_set) or ("B1A_vs_B1B_Overview.png" in only_set):
        apply_vis_mode_b1b("full_clay")
        cam_ov = bpy.data.objects["Z02B_CAM_01_Overview"]
        cam_loc, cam_rot, cam_lens = cam_ov.location.copy(), cam_ov.rotation_euler.copy(), cam_ov.data.lens
        p_after = os.path.join(tmp_dir, "cmp_after.png")
        dt_a = render_cam(cam_ov, p_after, 958, 1080, samples=20)

        bpy.ops.wm.open_mainfile(filepath=B1A_BLEND)
        apply_vis_mode_b1b("full_clay")
        cd = bpy.data.cameras.new("_TMP_CMP_B1A")
        cd.lens = cam_lens; cd.clip_start = 0.2; cd.clip_end = 1500.0
        cobj = bpy.data.objects.new("_TMP_CMP_B1A", cd)
        bpy.context.scene.collection.objects.link(cobj)
        cobj.location = cam_loc; cobj.rotation_euler = cam_rot
        p_before = os.path.join(tmp_dir, "cmp_before.png")
        dt_b = render_cam(cobj, p_before, 958, 1080, samples=20)
        stitch_side_by_side_1920x1080(p_before, p_after, os.path.join(OUT_DIR, "B1A_vs_B1B_Overview.png"))
        params["B1A_vs_B1B_Overview.png"] = {
            "camera": "Z02B_CAM_01_Overview (Left: untouched B1A | Right: B1B)",
            "mode": "full_clay", "resolution": "1920x1080 (958x1080 x2)", "samples": 20, "render_sec": round(dt_a + dt_b, 1),
        }

    shutil.rmtree(tmp_dir, ignore_errors=True)

    required_20 = [
        "B1A_vs_B1B_Overview.png",
        "Performance_Optimization_BeforeAfter.png",
        "Z02B_Region_Map.png",
        "Z02B_Spatial_Blockout.png",
        "Z02B_Final_Overview.png",
        "Z02B_Final_Front.png",
        "Z02B_Final_Back.png",
        "Z02B_Final_Left.png",
        "Z02B_Final_Right.png",
        "Z02B_Final_Top.png",
        "Z02B_HumanEye_01.png",
        "Z02B_HumanEye_02.png",
        "Z02B_RockCore_Connection.png",
        "Z02B_FaultStrata_Closeup.png",
        "Z02B_MountainFoot.png",
        "Z02B_Region_Transition.png",
        "Z02B_Ridge_Silhouette.png",
        "Z02B_SnowRock_Closeup.png",
        "B1A_Connection_Diagnostic.png",
        "Canyon_EastWest_Balance.png",
    ]
    all_present = all(os.path.exists(os.path.join(OUT_DIR, f)) for f in required_20)
    manifest = {
        "stage": "3A.2B.1B",
        "blend_file": os.path.basename(blend_path),
        "blend_sha256": b1b_sha,
        "before_b1a_blend_file": os.path.basename(B1A_BLEND),
        "before_b1a_blend_sha256": b1a_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "render_engine": "CYCLES (CPU, OpenImageDenoise, AgX - Medium High Contrast, exposure=-0.05)",
        "total_render_wall_sec": round(time.time() - t_start, 1),
        "all_before_panels_from_actual_b1a_blend": True,
        "required_20_renders": required_20,
        "all_20_present": all_present,
        "per_view_parameters": params,
    }
    with open(os.path.join(OUT_DIR, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2B.1B RENDERS COMPLETE (20/20={all_present}, total={manifest['total_render_wall_sec']}s) ===")


def main():
    args = parse_args()
    if args.stage == "b1b0":
        run_b1b0_perf_comparison(args.blend)
    elif args.stage == "b1b2":
        run_b1b2_renders(args.blend)
    else:
        only_set = set(x.strip() for x in args.only.split(",") if x.strip()) if args.only else set()
        run_full_renders(args.blend, only_set)


if __name__ == "__main__":
    main()
