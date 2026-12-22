"""
Stage 3A.2B.0.2 Official 20-View Neutral-Clay Verification Render Suite (1920x1080)
  Outputs all 20 required renders + render_manifest.json into renders/stage_3a2b02/:
     1. Canyon_Region_Map.png               (CAM_02_TopView + exact projected Z-00..Z-06 boundaries)
     2. Expansion_Baseline_Clay.png         (Verified from untouched B0.1 blend!)
     3. Expansion_CoreOnly.png              (Isolated Z01_GEO_Core_EastMid_Sculpted)
     4. Expansion_Final_Overview.png        (Z01_CAM_01_Overview, full canyon)
     5. Expansion_Final_Front.png           (Z01_CAM_02_Front, unobstructed regional)
     6. Expansion_Final_Back.png            (Z01_CAM_03_Back, unobstructed regional)
     7. Expansion_Final_Left.png            (Z01_CAM_04_Left_South, unobstructed regional)
     8. Expansion_Final_Right.png           (Z01_CAM_05_Right_North, unobstructed regional)
     9. Expansion_Final_Top.png             (Z01_CAM_06_Top, orthographic top)
    10. Expansion_HumanEye_01.png           (Z01_CAM_07_HumanEye_01, full canyon)
    11. Expansion_HumanEye_02.png           (Z01_CAM_08_HumanEye_02, full canyon)
    12. Expansion_Ridge_Silhouette.png      (Z01_CAM_09_RidgeSilh, full canyon)
    13. Expansion_FaultStrata_Closeup.png   (Z01_CAM_10_FaultCloseup, full canyon)
    14. Expansion_RockCore_Connection.png   (Z01_CAM_11_RockConn, full canyon)
    15. Expansion_MountainFoot.png          (Z01_CAM_12_MountainFoot, full canyon)
    16. Old_New_Region_Transition_01.png    (Z01_CAM_13_Transition_01, full canyon)
    17. Old_New_Region_Transition_02.png    (Z01_CAM_14_Transition_02, full canyon)
    18. Canyon_Before_After_Overview.png    (Real untouched B0.1 Left vs Real B0.2 Right!)
    19. Canyon_Before_After_HumanEye.png    (Real untouched B0.1 Left vs Real B0.2 Right!)
    20. Expansion_SnowRock_Test.png         (1x2 closeup of Z01_SNOW_01_MidTerrace + Z01_SNOW_03_TransBench)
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

B02_BLEND = os.path.join(REPO_ROOT, "dragonspine_canyon_expansion_v3a2b02.blend")
B01_BLEND = os.path.join(REPO_ROOT, "dragonspine_geology_finalized_v3a2b01.blend")
OUT_DIR = os.path.join(REPO_ROOT, "renders", "stage_3a2b02")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def configure_cycles(w, h, samples):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    scene.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.05


def apply_vis_mode(mode):
    """
    Modes:
      - 'full_clay'     : Full canyon scene in pure neutral clay (baseline refs & snow hidden!)
      - 'full_snow'     : Full canyon scene with Z01_SNOW_TEST + R1_SNOW_TEST visible
      - 'core_only'     : Isolated Z01_GEO_Core_EastMid_Sculpted ONLY (unobstructed!)
      - 'z01_r1_region' : Unobstructed Z-01 + B0.1 East Mountain Range (hides unrelated west/far occluders in memory only!)
    """
    hidden_ref_cols = {"R1_BASELINE_REFERENCE", "Z01_BASELINE_REFERENCE"}
    snow_cols = {"R1_SNOW_TEST", "SNOW_TEST", "Z01_SNOW_TEST"}
    z01_r1_cols = {
        "Z01_GEOLOGY_CORE", "Z01_PRIMARY_STRATA", "Z01_SECONDARY_FRACTURES",
        "Z01_TALUS_TRANSITION", "Z01_CONNECTION_GEOMETRY",
        "R1_GEOLOGY_CORE", "R1_PRIMARY_STRATA", "R1_SECONDARY_FRACTURES",
        "R1_TALUS_TRANSITION", "R1_CONNECTION_GEOMETRY",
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
            o.hide_render = (o.name != "Z01_GEO_Core_EastMid_Sculpted")
        elif mode == "z01_r1_region":
            o.hide_render = not bool(cols & z01_r1_cols)
        elif mode == "full_snow":
            o.hide_render = False
        else:  # full_clay
            o.hide_render = bool(cols & snow_cols)


def render_cam(cam_obj, out_path, w=1920, h=1080, samples=18):
    configure_cycles(w, h, samples)
    scene = bpy.context.scene
    scene.camera = cam_obj
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = round(time.time() - t0, 1)
    print(f"[RENDER] {os.path.basename(out_path)} ({w}x{h} @ {samples}spp) in {dt}s", flush=True)
    return dt


def annotate_b02_region_map(cam_obj, raw_path, out_path):
    scene = bpy.context.scene
    im = bpy.data.images.load(raw_path)
    w, h = im.size[0], im.size[1]
    arr = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(im)

    def proj(x, y, z=45.0):
        co = world_to_camera_view(scene, cam_obj, Vector((x, y, z)))
        return int(round(co.x * w)), int(round(co.y * h))

    zones = [
        ("Z-00 B0.1 FROZEN (EXIT EAST)", (10.0, 204.0, 80.0, 262.0),   55.0, (0.18, 0.86, 0.42), 4, None),
        ("Z-01 B0.2 COMPLETED (EAST MG)",(12.0, 124.0, 92.0, 208.0),   45.0, (0.98, 0.62, 0.12), 4, None),
        ("Z-02 NEXT CANDIDATE (WEST MG)",(-95.0, 115.0, -10.0, 255.0), 45.0, (0.30, 0.72, 0.98), 3, None),
        ("Z-03 ENTRY WALLS (PENDING)",   (-85.0, 15.0, 85.0, 124.0),   30.0, (0.72, 0.62, 0.95), 3, None),
        ("Z-04 BACK PEAKS (PENDING)",    (-175.0, 262.0, 175.0, 420.0),75.0, (0.92, 0.36, 0.42), 3, (-95.0, 290.0)),
        ("Z-06 ROAD CORRIDOR (FROZEN)",  (-14.0, 10.0, 16.0, 255.0),   18.0, (0.95, 0.92, 0.25), 2, None),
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
                "STAGE 3A.2B.0.2 CANYON EXPANSION MAP (Z-01 COMPLETED + Z-00 FROZEN)",
                np.array([0.92, 0.92, 0.92], dtype=np.float32), scale=2)

    out_img = bpy.data.images.new(os.path.basename(out_path), width=w, height=h, alpha=False)
    out_img.pixels = np.clip(arr, 0.0, 1.0).ravel().tolist()
    out_img.filepath_raw = out_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[ANNOTATED MAP] {os.path.basename(out_path)} (1920x1080)", flush=True)


def main():
    t_start = time.time()
    os.makedirs(OUT_DIR, exist_ok=True)
    tmp_dir = os.path.join(OUT_DIR, "_tmp_b02")
    os.makedirs(tmp_dir, exist_ok=True)

    b02_sha = sha256_file(B02_BLEND)
    b01_sha = sha256_file(B01_BLEND)
    shot_meta = {}

    # ------------------------------------------------------------------
    # PASS 1: ACTUAL FINALIZED B0.2 .blend -> 17 Standalone/Multi-View + 2 Right Panels!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=B02_BLEND)

    # 1. Canyon_Region_Map.png (projected overhead zone map)
    apply_vis_mode("full_clay")
    raw_map = os.path.join(tmp_dir, "raw_map.png")
    dt_map = render_cam(bpy.data.objects["CAM_02_TopView"], raw_map, 1920, 1080, samples=16)
    annotate_b02_region_map(bpy.data.objects["CAM_02_TopView"], raw_map, os.path.join(OUT_DIR, "Canyon_Region_Map.png"))
    shot_meta["Canyon_Region_Map.png"] = {"camera": "CAM_02_TopView (annotated Z-00..Z-06)", "resolution": "1920x1080", "samples": 16, "render_sec": dt_map}

    # 3..17 Standalone 1920x1080 neutral clay renders
    standalone_specs = [
        ("Expansion_CoreOnly.png",             "Z01_CAM_16_CoreOnly",       "core_only",     20),
        ("Expansion_Final_Overview.png",       "Z01_CAM_01_Overview",       "full_clay",     20),
        ("Expansion_Final_Front.png",          "Z01_CAM_02_Front",          "z01_r1_region", 18),
        ("Expansion_Final_Back.png",           "Z01_CAM_03_Back",           "z01_r1_region", 18),
        ("Expansion_Final_Left.png",           "Z01_CAM_04_Left_South",     "z01_r1_region", 18),
        ("Expansion_Final_Right.png",          "Z01_CAM_05_Right_North",    "z01_r1_region", 18),
        ("Expansion_Final_Top.png",            "Z01_CAM_06_Top",            "full_clay",     18),
        ("Expansion_HumanEye_01.png",          "Z01_CAM_07_HumanEye_01",    "full_clay",     20),
        ("Expansion_HumanEye_02.png",          "Z01_CAM_08_HumanEye_02",    "full_clay",     20),
        ("Expansion_Ridge_Silhouette.png",     "Z01_CAM_09_RidgeSilh",      "full_clay",     20),
        ("Expansion_FaultStrata_Closeup.png",  "Z01_CAM_10_FaultCloseup",   "full_clay",     20),
        ("Expansion_RockCore_Connection.png",  "Z01_CAM_11_RockConn",       "full_clay",     20),
        ("Expansion_MountainFoot.png",         "Z01_CAM_12_MountainFoot",   "full_clay",     20),
        ("Old_New_Region_Transition_01.png",   "Z01_CAM_13_Transition_01",  "full_clay",     22),
        ("Old_New_Region_Transition_02.png",   "Z01_CAM_14_Transition_02",  "full_clay",     22),
    ]
    for fname, cname, mode, spp in standalone_specs:
        apply_vis_mode(mode)
        dt = render_cam(bpy.data.objects[cname], os.path.join(OUT_DIR, fname), 1920, 1080, samples=spp)
        shot_meta[fname] = {"camera": cname, "mode": mode, "resolution": "1920x1080", "samples": spp, "render_sec": dt}

    # 20. Expansion_SnowRock_Test.png (1x2 close-up of sky-open Z01_SNOW_01 + Z01_SNOW_02!)
    apply_vis_mode("full_snow")
    cam_s1 = bpy.data.objects["Z01_CAM_15_SnowTest"]
    orig_fit = cam_s1.data.sensor_fit
    cam_s1.data.sensor_fit = 'HORIZONTAL'
    dt_s1 = render_cam(cam_s1, os.path.join(tmp_dir, "snow_L.png"), 958, 1080, samples=22)
    cam_s1.data.sensor_fit = orig_fit

    # Temp camera aimed cleanly at sky-open Z01_SNOW_02_UpperShelf (memory-only!)
    cd_s2 = bpy.data.cameras.new("_TMP_SNOW2")
    cd_s2.lens = 36.0
    cd_s2.sensor_fit = 'HORIZONTAL'
    cam_s2 = bpy.data.objects.new("_TMP_SNOW2", cd_s2)
    bpy.context.scene.collection.objects.link(cam_s2)
    cam_s2.location = Vector((16.0, 184.0, 62.0))
    cam_s2.rotation_euler = (Vector((36.5, 192.0, 52.5)) - cam_s2.location).to_track_quat('-Z', 'Y').to_euler()
    dt_s2 = render_cam(cam_s2, os.path.join(tmp_dir, "snow_R.png"), 958, 1080, samples=22)
    bpy.data.objects.remove(cam_s2, do_unlink=True)
    bpy.data.cameras.remove(cd_s2, do_unlink=True)

    stitch_side_by_side_1920x1080(
        os.path.join(tmp_dir, "snow_L.png"),
        os.path.join(tmp_dir, "snow_R.png"),
        os.path.join(OUT_DIR, "Expansion_SnowRock_Test.png"),
    )
    shot_meta["Expansion_SnowRock_Test.png"] = {
        "camera": "Z01_CAM_15_SnowTest (Left: Z01_SNOW_01 on UpperMidWall) + Z01_SNOW_02 on NorthBastionWall (Right)",
        "mode": "full_snow", "resolution": "1920x1080 (958x1080 x2)", "samples": 22, "render_sec": round(dt_s1 + dt_s2, 1),
    }

    # Right ("After" = B0.2) half-panels for the 2 real Before/After comparisons!
    comp_defs = [
        ("Canyon_Before_After_Overview.png", "Z01_CAM_01_Overview",    (-58.0,  86.0, 108.0), (52.0, 180.0, 46.0), 24.0, 18),
        ("Canyon_Before_After_HumanEye.png", "Z01_CAM_07_HumanEye_01", ( 11.0, 134.0,  10.2), (48.0, 174.0, 42.0), 24.0, 18),
    ]
    apply_vis_mode("full_clay")
    for fname, cname, _, _, _, spp in comp_defs:
        co = bpy.data.objects[cname]
        of = co.data.sensor_fit
        co.data.sensor_fit = 'HORIZONTAL'
        dt_r = render_cam(co, os.path.join(tmp_dir, f"R_{fname}"), 958, 1080, samples=spp)
        co.data.sensor_fit = of
        shot_meta[fname] = {"camera": cname, "resolution": "1920x1080 (958x1080 x2)", "samples": spp, "render_sec": dt_r}

    # ------------------------------------------------------------------
    # PASS 2: ACTUAL UNTOUCHED B0.1 .blend -> Left ("Before" = B0.1) Panels + Baseline Clay!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=B01_BLEND)
    apply_vis_mode("full_clay")

    # Re-render Expansion_Baseline_Clay.png from EXACT Z01_CAM_01_Overview coordinates so it matches Expansion_Final_Overview.png 1:1!
    cd_b = bpy.data.cameras.new("_TMP_B01_COMP")
    cd_b.clip_start = 0.2
    cd_b.clip_end = 1500.0
    cam_b = bpy.data.objects.new("_TMP_B01_COMP", cd_b)
    bpy.context.scene.collection.objects.link(cam_b)

    cd_b.lens = 24.0
    cd_b.sensor_fit = 'AUTO'
    cam_b.location = Vector((-58.0, 86.0, 108.0))
    cam_b.rotation_euler = (Vector((52.0, 180.0, 46.0)) - cam_b.location).to_track_quat('-Z', 'Y').to_euler()
    dt_base = render_cam(cam_b, os.path.join(OUT_DIR, "Expansion_Baseline_Clay.png"), 1920, 1080, samples=20)
    shot_meta["Expansion_Baseline_Clay.png"] = {
        "camera": "Z01_CAM_01_Overview coords on untouched B0.1 blend",
        "mode": "full_clay", "resolution": "1920x1080", "samples": 20, "render_sec": dt_base,
    }

    cd_b.sensor_fit = 'HORIZONTAL'
    for fname, cname, loc, tgt, lens, spp in comp_defs:
        cd_b.lens = lens
        cam_b.location = Vector(loc)
        cam_b.rotation_euler = (Vector(tgt) - cam_b.location).to_track_quat('-Z', 'Y').to_euler()
        dt_l = render_cam(cam_b, os.path.join(tmp_dir, f"L_{fname}"), 958, 1080, samples=spp)
        shot_meta[fname]["render_sec"] = round(shot_meta[fname]["render_sec"] + dt_l, 1)

    for fname, _, _, _, _, _ in comp_defs:
        stitch_side_by_side_1920x1080(
            os.path.join(tmp_dir, f"L_{fname}"),
            os.path.join(tmp_dir, f"R_{fname}"),
            os.path.join(OUT_DIR, fname),
        )
    shutil.rmtree(tmp_dir, ignore_errors=True)

    ordered_20 = [
        "Canyon_Region_Map.png",
        "Expansion_Baseline_Clay.png",
        "Expansion_CoreOnly.png",
        "Expansion_Final_Overview.png",
        "Expansion_Final_Front.png",
        "Expansion_Final_Back.png",
        "Expansion_Final_Left.png",
        "Expansion_Final_Right.png",
        "Expansion_Final_Top.png",
        "Expansion_HumanEye_01.png",
        "Expansion_HumanEye_02.png",
        "Expansion_Ridge_Silhouette.png",
        "Expansion_FaultStrata_Closeup.png",
        "Expansion_RockCore_Connection.png",
        "Expansion_MountainFoot.png",
        "Old_New_Region_Transition_01.png",
        "Old_New_Region_Transition_02.png",
        "Canyon_Before_After_Overview.png",
        "Canyon_Before_After_HumanEye.png",
        "Expansion_SnowRock_Test.png",
    ]
    manifest = {
        "stage": "3A.2B.0.2",
        "blend_file": os.path.basename(B02_BLEND),
        "blend_sha256": b02_sha,
        "before_b01_blend_file": os.path.basename(B01_BLEND),
        "before_b01_blend_sha256": b01_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "render_engine": "CYCLES (CPU, OpenImageDenoise, AgX - Medium High Contrast, exposure=-0.05)",
        "total_render_wall_sec": round(time.time() - t_start, 1),
        "all_before_panels_from_actual_b01_blend": True,
        "required_20_renders": ordered_20,
        "all_20_present": all(os.path.exists(os.path.join(OUT_DIR, f)) for f in ordered_20),
        "per_view_parameters": shot_meta,
    }
    with open(os.path.join(OUT_DIR, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2B.0.2 RENDER COMPLETE (20/20={manifest['all_20_present']}, total={manifest['total_render_wall_sec']}s) ===", flush=True)


if __name__ == "__main__":
    main()
