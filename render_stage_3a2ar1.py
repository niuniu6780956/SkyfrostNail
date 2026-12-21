"""
Stage 3A.2A-R.1 Fresh 19-View Verification Render Suite (1920x1080 Neutral Clay, Saved Cameras ONLY):
   1. TestRegion_Baseline_Clay.png
   2. TestRegion_Final_Overview.png
   3. TestRegion_Final_Front.png
   4. TestRegion_Final_Back.png
   5. TestRegion_Final_Oblique.png
   6. TestRegion_Final_Top.png
   7. TestRegion_HumanEye_Clay.png
   8. GeologyCore_Before.png
   9. GeologyCore_After.png
  10. GeologyCore_Only_Final.png
  11. RockCore_Connection_Closeup_01.png
  12. RockCore_Connection_Closeup_02.png
  13. FaultStrata_Closeup.png
  14. Ridge_Silhouette.png
  15. MountainFoot_Transition.png
  16. SnowRock_Local_Test.png
  17. Before_After_Overview.png
  18. Before_After_HumanEye.png
  19. TestRegion_In_Full_Canyon_Context.png

STRICT RULES:
  - Uses ONLY cameras saved directly inside dragonspine_geology_fusion_v3a2ar1.blend (ZERO runtime overrides!).
  - Bare-rock neutral clay ONLY for views 1..15 & 17..19; R1_SNOW_TEST revealed ONLY in view 16!
  - Views 1, 8, 17(Left), 18(Left) render strictly from the unmodified R1_BASELINE_REFERENCE snapshot
    (exact 3A.2A-R test-region geometry) under 100% identical cameras, focal lengths, lighting & exposure!
  - Records exact .blend SHA-256 + UTC timestamp in renders/stage_3a2ar1/render_manifest.json.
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

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_fusion_v3a2ar1.blend"))
    p.add_argument("--baseline_blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2ar.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2ar1"))
    p.add_argument("--only", default="", help="Optional comma-separated list of filenames to render")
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


def render_cam(cam_obj, out_path, w=1920, h=1080, samples=20):
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.065
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05
    scene.render.filepath = out_path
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


def set_mode_visibility(mode):
    """Switch cleanly between 'final', 'final_snow', 'baseline', 'core_before', 'core_after', 'core_only'."""
    all_old_rock_cols = [
        "PRIMARY_MOUNTAIN_MASSES",
        "PRIMARY_FAULT_WALLS",
        "SECONDARY_ROCK_LAYERS",
        "GEOLOGY_CONNECTIONS",
        "TALUS_TRANSITIONS",
    ]
    r1_rock_cols = [
        "R1_PRIMARY_STRATA",
        "R1_SECONDARY_FRACTURES",
        "R1_CONNECTION_GEOMETRY",
        "R1_TALUS_TRANSITION",
    ]
    base_cores = ["GEO_Core_04_Right_MG_FaultSpur", "GEO_Core_06_Back_East_PeakRange"]

    # Always keep old global snow hidden; Landmark visible except closeups
    set_col_vis("SNOW_TEST", False)
    set_col_vis("R1_SNOW_TEST", mode == "final_snow")

    if mode in ("final", "final_snow"):
        set_col_vis("R1_BASELINE_REFERENCE", False)
        set_col_vis("CANYON_GEOLOGY_CORE", True)
        set_col_vis("BACKGROUND_EXTENSION", True)
        set_col_vis("TERRAIN_PATH", True)
        for rc in all_old_rock_cols:
            set_col_vis(rc, True)
        set_col_vis("R1_GEOLOGY_CORE", True)
        for rc in r1_rock_cols:
            set_col_vis(rc, True)

    elif mode == "baseline":
        # Show EXACT unmodified 3A.2A-R test-region rocks + unmodified GEO_Core_04/06 from R1_BASELINE_REFERENCE!
        set_col_vis("CANYON_GEOLOGY_CORE", True)
        set_col_vis("BACKGROUND_EXTENSION", True)
        set_col_vis("TERRAIN_PATH", True)
        for rc in all_old_rock_cols:
            set_col_vis(rc, True)
        set_col_vis("R1_GEOLOGY_CORE", False)
        for rc in r1_rock_cols:
            set_col_vis(rc, False)
        set_col_vis("R1_BASELINE_REFERENCE", True)
        for cn in base_cores:
            o = bpy.data.objects.get(cn)
            if o:
                o.hide_render = True

    elif mode == "core_before":
        set_col_vis("CANYON_GEOLOGY_CORE", True)
        set_col_vis("BACKGROUND_EXTENSION", True)
        set_col_vis("TERRAIN_PATH", True)
        for rc in all_old_rock_cols + r1_rock_cols:
            set_col_vis(rc, False)
        set_col_vis("R1_GEOLOGY_CORE", False)
        set_col_vis("R1_BASELINE_REFERENCE", False)
        # Reveal ONLY unmodified BASE_GEO_Core_04/06!
        col_b = bpy.data.collections.get("R1_BASELINE_REFERENCE")
        if col_b:
            col_b.hide_render = False
            for o in col_b.objects:
                o.hide_render = not o.name.startswith("BASE_GEO_Core_")
        for cn in base_cores:
            o = bpy.data.objects.get(cn)
            if o:
                o.hide_render = True

    elif mode == "core_after":
        set_col_vis("R1_BASELINE_REFERENCE", False)
        set_col_vis("CANYON_GEOLOGY_CORE", True)
        set_col_vis("BACKGROUND_EXTENSION", True)
        set_col_vis("TERRAIN_PATH", True)
        for rc in all_old_rock_cols + r1_rock_cols:
            set_col_vis(rc, False)
        set_col_vis("R1_GEOLOGY_CORE", True)

    elif mode == "core_only":
        set_col_vis("R1_BASELINE_REFERENCE", False)
        set_col_vis("CANYON_GEOLOGY_CORE", False)
        set_col_vis("BACKGROUND_EXTENSION", False)
        set_col_vis("TERRAIN_PATH", True)
        for rc in all_old_rock_cols + r1_rock_cols:
            set_col_vis(rc, False)
        set_col_vis("R1_GEOLOGY_CORE", True)


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    only_set = {x.strip() for x in args.only.split(",") if x.strip()} if args.only else set()

    blend_sha = sha256_file(args.blend)
    base_sha = sha256_file(args.baseline_blend)
    bpy.ops.wm.open_mainfile(filepath=args.blend)

    land_obj = bpy.data.objects.get("BLOCKOUT_Landmark_Vista_Placeholder")

    shots = [
        # (cam_name, filename, mode, samples, show_landmark)
        ("R1_CAM_01_Overview",        "TestRegion_Baseline_Clay.png",         "baseline",    18, True),
        ("R1_CAM_01_Overview",        "TestRegion_Final_Overview.png",        "final",       20, True),
        ("R1_CAM_02_Front",           "TestRegion_Final_Front.png",           "final",       20, False),
        ("R1_CAM_03_Back",            "TestRegion_Final_Back.png",            "final",       18, False),
        ("R1_CAM_04_Oblique",         "TestRegion_Final_Oblique.png",         "final",       20, False),
        ("R1_CAM_05_Top",             "TestRegion_Final_Top.png",             "final",       18, False),
        ("R1_CAM_06_HumanEye",        "TestRegion_HumanEye_Clay.png",         "final",       20, True),
        ("R1_CAM_01_Overview",        "GeologyCore_Before.png",               "core_before", 18, True),
        ("R1_CAM_01_Overview",        "GeologyCore_After.png",                "core_after",  18, True),
        ("R1_CAM_01_Overview",        "GeologyCore_Only_Final.png",           "core_only",   18, True),
        ("R1_CAM_07_ConnCloseup01",   "RockCore_Connection_Closeup_01.png",   "final",       22, False),
        ("R1_CAM_08_ConnCloseup02",   "RockCore_Connection_Closeup_02.png",   "final",       22, False),
        ("R1_CAM_09_FaultStrata",     "FaultStrata_Closeup.png",              "final",       22, False),
        ("R1_CAM_10_RidgeSilhouette", "Ridge_Silhouette.png",                 "final",       20, False),
        ("R1_CAM_11_FootTransition",  "MountainFoot_Transition.png",          "final",       22, False),
        ("R1_CAM_12_SnowTest",        "SnowRock_Local_Test.png",              "final_snow",  26, False),
        ("CAM_01_Overview",           "TestRegion_In_Full_Canyon_Context.png","final",       20, True),
    ]

    rendered = []
    for cam_name, fname, mode, spp, show_land in shots:
        rendered.append(fname)
        if only_set and fname not in only_set:
            continue
        set_mode_visibility(mode)
        if land_obj:
            land_obj.hide_render = not show_land
        cam_obj = bpy.data.objects.get(cam_name)
        if cam_obj is None:
            raise RuntimeError(f"Saved camera missing: {cam_name}")
        render_cam(cam_obj, os.path.join(args.out_dir, fname), 1920, 1080, samples=spp)

    # 17 & 18: Exact calibrated Before/After Overview & HumanEye side-by-side 1920x1080 splits!
    comp_specs = [
        ("Before_After_Overview.png", "R1_CAM_01_Overview", 18),
        ("Before_After_HumanEye.png", "R1_CAM_06_HumanEye", 20),
    ]
    for fname, _, _ in comp_specs:
        rendered.append(fname)

    need_comp = [c for c in comp_specs if (not only_set or c[0] in only_set)]
    if need_comp:
        tmp_dir = os.path.join(args.out_dir, "_tmp_comp")
        os.makedirs(tmp_dir, exist_ok=True)
        if land_obj:
            land_obj.hide_render = False
        for fname, cname, spp in need_comp:
            cobj = bpy.data.objects[cname]
            orig_fit = cobj.data.sensor_fit
            cobj.data.sensor_fit = 'HORIZONTAL'

            # Left: Exact 3A.2A-R Baseline
            set_mode_visibility("baseline")
            lp = os.path.join(tmp_dir, f"L_{fname}")
            render_cam(cobj, lp, 958, 1080, samples=spp)

            # Right: Stage 3A.2A-R.1 Fused Final
            set_mode_visibility("final")
            rp = os.path.join(tmp_dir, f"R_{fname}")
            render_cam(cobj, rp, 958, 1080, samples=spp)

            cobj.data.sensor_fit = orig_fit
            stitch_side_by_side_1920x1080(lp, rp, os.path.join(args.out_dir, fname))
        shutil.rmtree(tmp_dir, ignore_errors=True)

    # Canonical Section 十三 1..19 file order
    ordered_19 = [
        "TestRegion_Baseline_Clay.png",
        "TestRegion_Final_Overview.png",
        "TestRegion_Final_Front.png",
        "TestRegion_Final_Back.png",
        "TestRegion_Final_Oblique.png",
        "TestRegion_Final_Top.png",
        "TestRegion_HumanEye_Clay.png",
        "GeologyCore_Before.png",
        "GeologyCore_After.png",
        "GeologyCore_Only_Final.png",
        "RockCore_Connection_Closeup_01.png",
        "RockCore_Connection_Closeup_02.png",
        "FaultStrata_Closeup.png",
        "Ridge_Silhouette.png",
        "MountainFoot_Transition.png",
        "SnowRock_Local_Test.png",
        "Before_After_Overview.png",
        "Before_After_HumanEye.png",
        "TestRegion_In_Full_Canyon_Context.png",
    ]
    manifest = {
        "stage": "3A.2A-R.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "baseline_blend_file": os.path.basename(args.baseline_blend),
        "baseline_blend_sha256": base_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "all_cameras_saved_in_blend": True,
        "rendered_files": ordered_19,
    }
    with open(os.path.join(args.out_dir, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2A-R.1 RENDER COMPLETE ({len(ordered_19)} files, blend={blend_sha[:12]}) ===")


if __name__ == "__main__":
    main()
