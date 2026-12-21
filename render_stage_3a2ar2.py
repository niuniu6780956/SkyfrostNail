"""
Stage 3A.2A-R.2 Fresh 21-View Verification Render Suite (1920x1080 Neutral Clay):
  1.  Before_After_Overview.png               (Real R1 .blend Left vs Real R2 .blend Right)
  2.  Before_After_HumanEye.png               (Real R1 .blend Left vs Real R2 .blend Right)
  3.  Before_After_CoreOnly.png               (Real R1 .blend Core Left vs Real R2 .blend Core Right)
  4.  GeologyCore_Final_Front.png             (Unobstructed Core-Only Front)
  5.  GeologyCore_Final_Back.png              (Unobstructed Core-Only Back)
  6.  GeologyCore_Final_Left.png              (Unobstructed Core-Only South/Left)
  7.  GeologyCore_Final_Right.png             (Unobstructed Core-Only North/Right)
  8.  GeologyCore_Final_Oblique.png           (Unobstructed Core-Only Oblique)
  9.  TestRegion_Final_Front.png              (Full Test Region Front)
  10. TestRegion_Final_Back.png               (Unobstructed Test Region Back)
  11. TestRegion_Final_Left.png               (Unobstructed Test Region South/Left)
  12. TestRegion_Final_Right.png              (Unobstructed Test Region North/Right)
  13. TestRegion_Final_Top.png                (Orthographic Top)
  14. TestRegion_HumanEye_Clay.png            (Human-Eye Ground View)
  15. RockCore_Connection_Comparison_01.png   (Real R1 .blend Left vs Real R2 .blend Right)
  16. RockCore_Connection_Comparison_02.png   (Real R1 .blend Left vs Real R2 .blend Right)
  17. FaultStrata_Closeup.png                 (Fault Strata Closeup)
  18. Ridge_Silhouette_Comparison.png         (Real R1 .blend Left vs Real R2 .blend Right)
  19. MountainFoot_Transition_Comparison.png  (Real R1 .blend Left vs Real R2 .blend Right)
  20. SnowRock_Local_Test.png                 (Local Wind-Drifted Snowpack)
  21. TestRegion_In_Full_Canyon_Context.png   (Full Canyon Context)

STRICT RULES:
  - Every Before/After comparison opens the ACTUAL unmodified R1 .blend for Left panel and
    ACTUAL final R2 .blend for Right panel under 100% identical camera, lens, lighting & exposure!
  - Unobstructed Back/Left/Right/Core-Only views temporarily hide external occluding terrain ONLY
    in memory during rendering — NEVER modifying the formal saved .blend layout!
  - Bare-rock neutral clay ONLY for views 1..19 & 21; R1_SNOW_TEST revealed ONLY in view 20!
  - Records exact .blend SHA-256 + UTC timestamp in renders/stage_3a2ar2/render_manifest.json.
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

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_refinement_v3a2ar2.blend"))
    p.add_argument("--r1_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_fusion_v3a2ar1.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2ar2"))
    return p.parse_args(argv)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def set_col_vis(col_name, visible):
    col = bpy.data.collections.get(col_name)
    if col is None:
        return
    col.hide_render = not visible
    for o in col.objects:
        o.hide_render = not visible


def apply_vis_mode(mode, show_landmark=True):
    ext_cols = (
        "CANYON_GEOLOGY_CORE",
        "BACKGROUND_EXTENSION",
        "PRIMARY_MOUNTAIN_MASSES",
        "PRIMARY_FAULT_WALLS",
        "SECONDARY_ROCK_LAYERS",
        "GEOLOGY_CONNECTIONS",
        "TALUS_TRANSITIONS",
    )
    r1_rock_cols = (
        "R1_PRIMARY_STRATA",
        "R1_SECONDARY_FRACTURES",
        "R1_CONNECTION_GEOMETRY",
        "R1_TALUS_TRANSITION",
    )
    set_col_vis("R1_BASELINE_REFERENCE", False)
    set_col_vis("SNOW_TEST", False)
    set_col_vis("R1_SNOW_TEST", mode == "final_snow")
    set_col_vis("TERRAIN_PATH", True)
    set_col_vis("R1_GEOLOGY_CORE", True)

    if mode in ("final", "final_snow"):
        for c in ext_cols + r1_rock_cols:
            set_col_vis(c, True)
    elif mode == "region_unobstructed":
        for c in ext_cols:
            set_col_vis(c, False)
        for c in r1_rock_cols:
            set_col_vis(c, True)
    elif mode == "core_only":
        for c in ext_cols + r1_rock_cols:
            set_col_vis(c, False)

    land = bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder")
    if land:
        land.hide_render = not show_landmark


def render_cam(cam_obj, out_path, w=1920, h=1080, samples=20):
    sc = bpy.context.scene
    sc.camera = cam_obj
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.065
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 4
    sc.render.resolution_x = w
    sc.render.resolution_y = h
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.view_settings.view_transform = 'AgX'
    sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = -0.05
    sc.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[DONE] {os.path.basename(out_path)} ({w}x{h} @ {samples}spp) in {time.time()-t0:.1f}s")


def stitch_side_by_side_1920x1080(left_path, right_path, out_path):
    img_l = bpy.data.images.load(left_path)
    img_r = bpy.data.images.load(right_path)
    wl, hl = img_l.size[0], img_l.size[1]
    wr, hr = img_r.size[0], img_r.size[1]
    arr_l = np.array(img_l.pixels[:], dtype=np.float32).reshape((hl, wl, 4))
    arr_r = np.array(img_r.pixels[:], dtype=np.float32).reshape((hr, wr, 4))

    out_w, out_h, pw = 1920, 1080, 958
    canvas = np.zeros((out_h, out_w, 4), dtype=np.float32)
    canvas[:, :, 0:3] = 0.08
    canvas[:, :, 3] = 1.0
    canvas[:, 0:pw, :] = arr_l[:, 0:pw, :]
    canvas[:, pw:pw + 4, 0:3] = 0.92
    canvas[:, pw + 4:out_w, :] = arr_r[:, 0:pw, :]

    out_img = bpy.data.images.new(os.path.basename(out_path), width=out_w, height=out_h, alpha=False)
    out_img.pixels = canvas.ravel().tolist()
    out_img.filepath_raw = out_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    bpy.data.images.remove(img_l)
    bpy.data.images.remove(img_r)
    print(f"[STITCHED] {os.path.basename(out_path)} (1920x1080)")


def ensure_temp_cam_in_r1(name, loc, target, lens):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_start = 0.2
    cd.clip_end = 1500.0
    co = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(co)
    co.location = Vector(loc)
    co.rotation_euler = (Vector(target) - co.location).to_track_quat('-Z', 'Y').to_euler()
    return co


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    tmp_dir = os.path.join(args.out_dir, "_tmp_comp")
    os.makedirs(tmp_dir, exist_ok=True)

    r2_sha = sha256_file(args.blend)
    r1_sha = sha256_file(args.r1_blend)

    # Comparison pairs (7 calibrated side-by-side Before=R1 vs After=R2 splits!)
    # (out_filename, cam_name, mode, spp, show_landmark)
    comp_specs = [
        ("Before_After_Overview.png",               "R1_CAM_01_Overview",        "final",     18, True),
        ("Before_After_HumanEye.png",               "R1_CAM_06_HumanEye",        "final",     20, True),
        ("Before_After_CoreOnly.png",               "R2_CAM_Core_Oblique",       "core_only", 18, False),
        ("RockCore_Connection_Comparison_01.png",   "R1_CAM_07_ConnCloseup01",   "final",     22, False),
        ("RockCore_Connection_Comparison_02.png",   "R1_CAM_08_ConnCloseup02",   "final",     22, False),
        ("Ridge_Silhouette_Comparison.png",         "R1_CAM_10_RidgeSilhouette", "final",     20, False),
        ("MountainFoot_Transition_Comparison.png",  "R1_CAM_11_FootTransition",  "final",     22, False),
    ]

    # ------------------------------------------------------------------
    # PASS 1: Open ACTUAL FINAL R2 .blend -> Render all 14 standalone views
    #         + all 7 Right ("After") comparison half-panels!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=args.blend)

    # Capture exact R2_CAM_Core_Oblique world pose so R1 Left panel matches 100% identically!
    c_obl = bpy.data.objects["R2_CAM_Core_Oblique"]
    obl_pose = (tuple(c_obl.location), tuple(c_obl.rotation_euler), c_obl.data.lens)

    standalone_shots = [
        ("R2_CAM_Core_Front",        "GeologyCore_Final_Front.png",          "core_only",           18, False),
        ("R2_CAM_Core_Back",         "GeologyCore_Final_Back.png",           "core_only",           18, False),
        ("R2_CAM_Core_Left",         "GeologyCore_Final_Left.png",           "core_only",           18, False),
        ("R2_CAM_Core_Right",        "GeologyCore_Final_Right.png",          "core_only",           18, False),
        ("R2_CAM_Core_Oblique",      "GeologyCore_Final_Oblique.png",        "core_only",           18, False),
        ("R1_CAM_02_Front",          "TestRegion_Final_Front.png",           "final",               20, False),
        ("R2_CAM_Back_Unobstructed", "TestRegion_Final_Back.png",            "region_unobstructed", 20, False),
        ("R2_CAM_Left_Unobstructed", "TestRegion_Final_Left.png",            "region_unobstructed", 20, False),
        ("R2_CAM_Right_Unobstructed","TestRegion_Final_Right.png",           "region_unobstructed", 20, False),
        ("R1_CAM_05_Top",            "TestRegion_Final_Top.png",             "final",               18, False),
        ("R1_CAM_06_HumanEye",       "TestRegion_HumanEye_Clay.png",         "final",               20, True),
        ("R1_CAM_09_FaultStrata",    "FaultStrata_Closeup.png",              "final",               22, False),
        ("R1_CAM_12_SnowTest",       "SnowRock_Local_Test.png",              "final_snow",          26, False),
        ("CAM_01_Overview",          "TestRegion_In_Full_Canyon_Context.png","final",               20, True),
    ]

    for cname, fname, mode, spp, show_land in standalone_shots:
        apply_vis_mode(mode, show_landmark=show_land)
        render_cam(bpy.data.objects[cname], os.path.join(args.out_dir, fname), 1920, 1080, samples=spp)

    # Render all 7 Right ("After") comparison half-panels from R2 .blend
    for fname, cname, mode, spp, show_land in comp_specs:
        apply_vis_mode(mode, show_landmark=show_land)
        cobj = bpy.data.objects[cname]
        orig_fit = cobj.data.sensor_fit
        cobj.data.sensor_fit = 'HORIZONTAL'
        render_cam(cobj, os.path.join(tmp_dir, f"R_{fname}"), 958, 1080, samples=spp)
        cobj.data.sensor_fit = orig_fit

    # ------------------------------------------------------------------
    # PASS 2: Open ACTUAL UNMODIFIED R1 .blend -> Render all 7 Left ("Before")
    #         comparison half-panels under 100% identical camera & light!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=args.r1_blend)
    # Recreate exact R2_CAM_Core_Oblique in memory ONLY (read-only, never saved!)
    c_r1_obl = ensure_temp_cam_in_r1("R2_CAM_Core_Oblique", obl_pose[0], (46.0, 233.0, 60.0), obl_pose[2])
    c_r1_obl.rotation_euler = obl_pose[1]

    for fname, cname, mode, spp, show_land in comp_specs:
        apply_vis_mode(mode, show_landmark=show_land)
        cobj = bpy.data.objects[cname]
        orig_fit = cobj.data.sensor_fit
        cobj.data.sensor_fit = 'HORIZONTAL'
        render_cam(cobj, os.path.join(tmp_dir, f"L_{fname}"), 958, 1080, samples=spp)
        cobj.data.sensor_fit = orig_fit

    # Stitch all 7 calibrated 1920x1080 side-by-side comparison PNGs!
    for fname, _, _, _, _ in comp_specs:
        stitch_side_by_side_1920x1080(
            os.path.join(tmp_dir, f"L_{fname}"),
            os.path.join(tmp_dir, f"R_{fname}"),
            os.path.join(args.out_dir, fname),
        )
    shutil.rmtree(tmp_dir, ignore_errors=True)

    ordered_21 = [
        "Before_After_Overview.png",
        "Before_After_HumanEye.png",
        "Before_After_CoreOnly.png",
        "GeologyCore_Final_Front.png",
        "GeologyCore_Final_Back.png",
        "GeologyCore_Final_Left.png",
        "GeologyCore_Final_Right.png",
        "GeologyCore_Final_Oblique.png",
        "TestRegion_Final_Front.png",
        "TestRegion_Final_Back.png",
        "TestRegion_Final_Left.png",
        "TestRegion_Final_Right.png",
        "TestRegion_Final_Top.png",
        "TestRegion_HumanEye_Clay.png",
        "RockCore_Connection_Comparison_01.png",
        "RockCore_Connection_Comparison_02.png",
        "FaultStrata_Closeup.png",
        "Ridge_Silhouette_Comparison.png",
        "MountainFoot_Transition_Comparison.png",
        "SnowRock_Local_Test.png",
        "TestRegion_In_Full_Canyon_Context.png",
    ]
    manifest = {
        "stage": "3A.2A-R.2",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": r2_sha,
        "before_r1_blend_file": os.path.basename(args.r1_blend),
        "before_r1_blend_sha256": r1_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "all_before_panels_from_actual_r1_blend": True,
        "unobstructed_back_left_right_occluders_temporarily_hidden_only": True,
        "rendered_files": ordered_21,
    }
    with open(os.path.join(args.out_dir, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2A-R.2 RENDER COMPLETE (21 files, blend={r2_sha[:12]}) ===")


if __name__ == "__main__":
    main()
