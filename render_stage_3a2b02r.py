"""
Stage 3A.2B.0.2R Official 15-View Neutral-Clay Verification Render Suite (1920x1080)
  Outputs all 15 required renders + render_manifest.json into renders/stage_3a2b02r/:
     1. Refinement_Final_Overview.png
     2. Refinement_Final_Front.png
     3. Refinement_Final_Back_Isolated.png
     4. Refinement_Final_Back_FullScene.png
     5. Refinement_Final_Left.png
     6. Refinement_Final_Right.png
     7. Refinement_Final_Top.png
     8. Refinement_HumanEye_01.png
     9. Refinement_HumanEye_02.png
    10. Refinement_RockCore_Closeup.png
    11. Refinement_FaultStrata_Closeup.png
    12. Refinement_MountainFoot.png
    13. Refinement_SnowRock_Closeup.png
    14. B02_vs_B02R_Geology_Comparison.png     (Real untouched B0.2 Left vs Real B0.2R Right!)
    15. B02_vs_B02R_BackSeam_Comparison.png    (Real untouched B0.2 Left vs Real B0.2R Right!)
"""
import os
import sys
import json
import time
import shutil
from datetime import datetime, timezone
import bpy
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from render_stage_3a2b01 import stitch_side_by_side_1920x1080
from render_stage_3a2b02 import apply_vis_mode, render_cam, sha256_file

B02R_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02r.blend")
B02_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b02r")


def main():
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_b02r")
    os.makedirs(tmp_dir, exist_ok=True)

    b02r_sha = sha256_file(B02R_BLEND)
    b02_sha = sha256_file(B02_BLEND)
    shot_meta = {}

    # ------------------------------------------------------------------
    # PASS 1: ACTUAL FINALIZED B0.2R .blend -> 13 Standalone/Multi-View + 2 Right Panels!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=B02R_BLEND)

    standalone_specs = [
        ("Refinement_Final_Overview.png",       "Z01_CAM_01_Overview",     "full_clay",     20),
        ("Refinement_Final_Front.png",          "Z01_CAM_02_Front",        "z01_r1_region", 18),
        ("Refinement_Final_Back_Isolated.png",  "Z01_CAM_03_Back",         "z01_r1_region", 20),
        ("Refinement_Final_Back_FullScene.png", "Z01_CAM_03_Back",         "full_clay",     20),
        ("Refinement_Final_Left.png",           "Z01_CAM_04_Left_South",   "z01_r1_region", 18),
        ("Refinement_Final_Right.png",          "Z01_CAM_05_Right_North",  "z01_r1_region", 18),
        ("Refinement_Final_Top.png",            "Z01_CAM_06_Top",          "full_clay",     18),
        ("Refinement_HumanEye_01.png",          "Z01_CAM_07_HumanEye_01",  "full_clay",     20),
        ("Refinement_HumanEye_02.png",          "Z01_CAM_08_HumanEye_02",  "full_clay",     20),
        ("Refinement_RockCore_Closeup.png",     "Z01_CAM_11_RockConn",     "full_clay",     22),
        ("Refinement_FaultStrata_Closeup.png",  "Z01_CAM_10_FaultCloseup", "full_clay",     20),
        ("Refinement_MountainFoot.png",         "Z01_CAM_12_MountainFoot", "full_clay",     22),
    ]
    for fname, cname, mode, spp in standalone_specs:
        apply_vis_mode(mode)
        dt = render_cam(bpy.data.objects[cname], os.path.join(OUT_DIR, fname), 1920, 1080, samples=spp)
        shot_meta[fname] = {"camera": cname, "mode": mode, "resolution": "1920x1080", "samples": spp, "render_sec": dt}

    # 13. Refinement_SnowRock_Closeup.png (1x2 elevated clear showcase of sky-open Z01_SNOW_01 + Z01_SNOW_02!)
    apply_vis_mode("full_snow")
    cam_s1 = bpy.data.objects["Z01_CAM_15_SnowTest"]
    orig_fit = cam_s1.data.sensor_fit
    cam_s1.data.sensor_fit = 'HORIZONTAL'
    dt_s1 = render_cam(cam_s1, os.path.join(tmp_dir, "snow_L.png"), 958, 1080, samples=22)
    cam_s1.data.sensor_fit = orig_fit

    # Elevated 35-deg downward memory-only camera aimed squarely at sky-open Z01_SNOW_02_UpperShelf!
    cd_s2 = bpy.data.cameras.new("_TMP_SNOW2R")
    cd_s2.lens = 36.0
    cd_s2.sensor_fit = 'HORIZONTAL'
    cam_s2 = bpy.data.objects.new("_TMP_SNOW2R", cd_s2)
    bpy.context.scene.collection.objects.link(cam_s2)
    cam_s2.location = Vector((16.0, 182.0, 68.5))
    cam_s2.rotation_euler = (Vector((38.5, 192.0, 51.5)) - cam_s2.location).to_track_quat('-Z', 'Y').to_euler()
    dt_s2 = render_cam(cam_s2, os.path.join(tmp_dir, "snow_R.png"), 958, 1080, samples=22)
    bpy.data.objects.remove(cam_s2, do_unlink=True)
    bpy.data.cameras.remove(cd_s2, do_unlink=True)

    stitch_side_by_side_1920x1080(
        os.path.join(tmp_dir, "snow_L.png"),
        os.path.join(tmp_dir, "snow_R.png"),
        os.path.join(OUT_DIR, "Refinement_SnowRock_Closeup.png"),
    )
    shot_meta["Refinement_SnowRock_Closeup.png"] = {
        "camera": "Z01_CAM_15_SnowTest (Left: Z01_SNOW_01) + elevated 35deg Z01_SNOW_02 (Right)",
        "mode": "full_snow", "resolution": "1920x1080 (958x1080 x2)", "samples": 22, "render_sec": round(dt_s1 + dt_s2, 1),
    }

    # Right ("After" = B0.2R) half-panels for the 2 real Before/After comparisons!
    comp_specs = [
        ("B02_vs_B02R_Geology_Comparison.png",  "Z01_CAM_11_RockConn", "full_clay",     20),
        ("B02_vs_B02R_BackSeam_Comparison.png", "Z01_CAM_03_Back",     "z01_r1_region", 20),
    ]
    for fname, cname, mode, spp in comp_specs:
        apply_vis_mode(mode)
        co = bpy.data.objects[cname]
        of = co.data.sensor_fit
        co.data.sensor_fit = 'HORIZONTAL'
        dt_r = render_cam(co, os.path.join(tmp_dir, f"R_{fname}"), 958, 1080, samples=spp)
        co.data.sensor_fit = of
        shot_meta[fname] = {"camera": cname, "mode": mode, "resolution": "1920x1080 (958x1080 x2)", "samples": spp, "render_sec": dt_r}

    # ------------------------------------------------------------------
    # PASS 2: ACTUAL UNTOUCHED B0.2 .blend -> Left ("Before" = B0.2) Panels!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=B02_BLEND)
    for fname, cname, mode, spp in comp_specs:
        apply_vis_mode(mode)
        co = bpy.data.objects[cname]
        of = co.data.sensor_fit
        co.data.sensor_fit = 'HORIZONTAL'
        dt_l = render_cam(co, os.path.join(tmp_dir, f"L_{fname}"), 958, 1080, samples=spp)
        co.data.sensor_fit = of
        shot_meta[fname]["render_sec"] = round(shot_meta[fname]["render_sec"] + dt_l, 1)

    for fname, _, _, _ in comp_specs:
        stitch_side_by_side_1920x1080(
            os.path.join(tmp_dir, f"L_{fname}"),
            os.path.join(tmp_dir, f"R_{fname}"),
            os.path.join(OUT_DIR, fname),
        )
    shutil.rmtree(tmp_dir, ignore_errors=True)

    ordered_15 = [
        "Refinement_Final_Overview.png",
        "Refinement_Final_Front.png",
        "Refinement_Final_Back_Isolated.png",
        "Refinement_Final_Back_FullScene.png",
        "Refinement_Final_Left.png",
        "Refinement_Final_Right.png",
        "Refinement_Final_Top.png",
        "Refinement_HumanEye_01.png",
        "Refinement_HumanEye_02.png",
        "Refinement_RockCore_Closeup.png",
        "Refinement_FaultStrata_Closeup.png",
        "Refinement_MountainFoot.png",
        "Refinement_SnowRock_Closeup.png",
        "B02_vs_B02R_Geology_Comparison.png",
        "B02_vs_B02R_BackSeam_Comparison.png",
    ]
    manifest = {
        "stage": "3A.2B.0.2R",
        "blend_file": os.path.basename(B02R_BLEND),
        "blend_sha256": b02r_sha,
        "before_b02_blend_file": os.path.basename(B02_BLEND),
        "before_b02_blend_sha256": b02_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "render_engine": "CYCLES (CPU, OpenImageDenoise, AgX - Medium High Contrast, exposure=-0.05)",
        "total_render_wall_sec": round(time.time() - t_start, 1),
        "all_before_panels_from_actual_b02_blend": True,
        "required_15_renders": ordered_15,
        "all_15_present": all(os.path.exists(os.path.join(OUT_DIR, f)) for f in ordered_15),
        "per_view_parameters": shot_meta,
    }
    with open(os.path.join(OUT_DIR, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2B.0.2R RENDER COMPLETE (15/15={manifest['all_15_present']}, total={manifest['total_render_wall_sec']}s) ===", flush=True)


if __name__ == "__main__":
    main()
