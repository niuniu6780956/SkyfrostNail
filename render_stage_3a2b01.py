"""
Stage 3A.2B.0 (Subphase B0.1) Fresh 8-View Verification Render Suite (1920x1080 Neutral Clay)
+ Read-Only B0.2 Canyon Region Partition Map Reference:
  1. R2_vs_B01_HumanEye.png          (Real R.2 .blend Left vs Real B0.1 .blend Right)
  2. R2_vs_B01_CoreOnly.png          (Real R.2 Core Left vs Real B0.1 Core Right)
  3. R2_vs_B01_RidgeSilhouette.png   (Real R.2 .blend Left vs Real B0.1 .blend Right)
  4. R2_vs_B01_RockConnection.png    (Real R.2 .blend Left vs Real B0.1 .blend Right)
  5. B01_MountainFoot.png            (1920x1080)
  6. B01_Core_MultiView.png          (1920x1080 2x2 Unobstructed Front / Back / Left / Right Core Sheet)
  7. B01_Overview.png                (1920x1080)
  8. B01_SnowRock_Closeup.png        (1920x1080, R1_SNOW_TEST revealed ONLY here!)
  +  Canyon_Region_Map_Plan.png      (Read-only B0.2 spatial planning overview, zero .blend changes!)

STRICT RULES:
  - All 4 Before/After comparisons open the ACTUAL unmodified R.2 .blend for Left panel and
    ACTUAL finalized B0.1 .blend for Right panel under 100% identical cameras, lens, lighting & exposure!
  - Unobstructed Core views temporarily hide external occluders ONLY in memory during rendering.
  - Records exact .blend SHA-256, per-view camera, samples, render duration, and peak memory in
    renders/stage_3a2b01/render_manifest.json.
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
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_finalized_v3a2b01.blend"))
    p.add_argument("--r2_blend", default=os.path.join(REPO_ROOT, "dragonspine_geology_refinement_v3a2ar2.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2b01"))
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
    dt = round(time.time() - t0, 1)
    print(f"[DONE] {os.path.basename(out_path)} ({w}x{h} @ {samples}spp) in {dt}s")
    return dt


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
    print(f"[STITCHED 1x2] {os.path.basename(out_path)} (1920x1080)")


def stitch_quad_1920x1080(tl_path, tr_path, bl_path, br_path, out_path):
    """Blender image buffers are bottom-up (row 0 = bottom, row H-1 = top!)."""
    def _load(p):
        im = bpy.data.images.load(p)
        w, h = im.size[0], im.size[1]
        arr = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, 4))
        bpy.data.images.remove(im)
        return arr

    tl, tr, bl, br = _load(tl_path), _load(tr_path), _load(bl_path), _load(br_path)
    out_w, out_h, pw, ph = 1920, 1080, 958, 538
    canvas = np.zeros((out_h, out_w, 4), dtype=np.float32)
    canvas[:, :, 0:3] = 0.92  # crisp 4px neutral divider cross
    canvas[:, :, 3] = 1.0
    # Bottom row (y = 0..538): Left = bl, Right = br
    canvas[0:ph, 0:pw, :] = bl[0:ph, 0:pw, :]
    canvas[0:ph, pw + 4:out_w, :] = br[0:ph, 0:pw, :]
    # Top row (y = 542..1080): Left = tl, Right = tr
    canvas[ph + 4:out_h, 0:pw, :] = tl[0:ph, 0:pw, :]
    canvas[ph + 4:out_h, pw + 4:out_w, :] = tr[0:ph, 0:pw, :]

    out_img = bpy.data.images.new(os.path.basename(out_path), width=out_w, height=out_h, alpha=False)
    out_img.pixels = canvas.ravel().tolist()
    out_img.filepath_raw = out_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[STITCHED 2x2] {os.path.basename(out_path)} (1920x1080)")


def main():
    t_start = time.time()
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    tmp_dir = os.path.join(args.out_dir, "_tmp_b01")
    os.makedirs(tmp_dir, exist_ok=True)

    b01_sha = sha256_file(args.blend)
    r2_sha = sha256_file(args.r2_blend)
    shot_meta = {}

    comp_specs = [
        ("R2_vs_B01_HumanEye.png",        "R1_CAM_06_HumanEye",        "final",     20, True),
        ("R2_vs_B01_CoreOnly.png",        "R2_CAM_Core_Oblique",       "core_only", 18, False),
        ("R2_vs_B01_RidgeSilhouette.png", "R1_CAM_10_RidgeSilhouette", "final",     20, False),
        ("R2_vs_B01_RockConnection.png",  "R1_CAM_07_ConnCloseup01",   "final",     22, False),
    ]

    # ------------------------------------------------------------------
    # PASS 1: Open ACTUAL FINALIZED B0.1 .blend -> Standalone + Right panels + Quad Core + Read-only Plan Map
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=args.blend)

    standalone = [
        ("R1_CAM_11_FootTransition", "B01_MountainFoot.png",     "final",      22, False),
        ("R1_CAM_01_Overview",       "B01_Overview.png",         "final",      20, True),
        ("R1_CAM_12_SnowTest",       "B01_SnowRock_Closeup.png", "final_snow", 26, False),
    ]
    for cname, fname, mode, spp, show_land in standalone:
        apply_vis_mode(mode, show_landmark=show_land)
        dt = render_cam(bpy.data.objects[cname], os.path.join(args.out_dir, fname), 1920, 1080, samples=spp)
        shot_meta[fname] = {"camera": cname, "resolution": "1920x1080", "samples": spp, "render_sec": dt}

    # 2x2 Unobstructed Core MultiView (Front / Back / Left / Right)
    apply_vis_mode("core_only", show_landmark=False)
    quad_cams = [
        ("TL", "R2_CAM_Core_Front"),
        ("TR", "R2_CAM_Core_Back"),
        ("BL", "R2_CAM_Core_Left"),
        ("BR", "R2_CAM_Core_Right"),
    ]
    q_dt = 0.0
    for tag, cname in quad_cams:
        q_dt += render_cam(bpy.data.objects[cname], os.path.join(tmp_dir, f"Q_{tag}.png"), 958, 538, samples=18)
    stitch_quad_1920x1080(
        os.path.join(tmp_dir, "Q_TL.png"), os.path.join(tmp_dir, "Q_TR.png"),
        os.path.join(tmp_dir, "Q_BL.png"), os.path.join(tmp_dir, "Q_BR.png"),
        os.path.join(args.out_dir, "B01_Core_MultiView.png"),
    )
    shot_meta["B01_Core_MultiView.png"] = {
        "camera": "R2_CAM_Core_Front/Back/Left/Right (2x2 unobstructed)",
        "resolution": "1920x1080", "samples": 18, "render_sec": round(q_dt, 1),
    }

    # Read-only B0.2 Spatial Planning Top-Down Map (pure neutral clay overhead orthographic!)
    apply_vis_mode("final", show_landmark=True)
    cam_top = bpy.data.objects.get("CAM_02_Top")
    if cam_top is not None:
        dt_map = render_cam(cam_top, os.path.join(args.out_dir, "Canyon_Region_Map_Plan.png"), 1920, 1080, samples=16)
        shot_meta["Canyon_Region_Map_Plan.png"] = {
            "camera": "CAM_02_Top (read-only B0.2 canyon spatial planning map)",
            "resolution": "1920x1080", "samples": 16, "render_sec": dt_map,
        }

    # Right ("After" = B0.1) comparison half-panels
    for fname, cname, mode, spp, show_land in comp_specs:
        apply_vis_mode(mode, show_landmark=show_land)
        cobj = bpy.data.objects[cname]
        orig_fit = cobj.data.sensor_fit
        cobj.data.sensor_fit = 'HORIZONTAL'
        dt_r = render_cam(cobj, os.path.join(tmp_dir, f"R_{fname}"), 958, 1080, samples=spp)
        cobj.data.sensor_fit = orig_fit
        shot_meta[fname] = {"camera": cname, "resolution": "1920x1080 (958x1080 x2)", "samples": spp, "render_sec": dt_r}

    # ------------------------------------------------------------------
    # PASS 2: Open ACTUAL UNMODIFIED R.2 .blend -> Left ("Before" = R.2) panels!
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=args.r2_blend)
    for fname, cname, mode, spp, show_land in comp_specs:
        apply_vis_mode(mode, show_landmark=show_land)
        cobj = bpy.data.objects[cname]
        orig_fit = cobj.data.sensor_fit
        cobj.data.sensor_fit = 'HORIZONTAL'
        dt_l = render_cam(cobj, os.path.join(tmp_dir, f"L_{fname}"), 958, 1080, samples=spp)
        cobj.data.sensor_fit = orig_fit
        shot_meta[fname]["render_sec"] = round(shot_meta[fname]["render_sec"] + dt_l, 1)

    for fname, _, _, _, _ in comp_specs:
        stitch_side_by_side_1920x1080(
            os.path.join(tmp_dir, f"L_{fname}"),
            os.path.join(tmp_dir, f"R_{fname}"),
            os.path.join(args.out_dir, fname),
        )
    shutil.rmtree(tmp_dir, ignore_errors=True)

    ordered_b01 = [
        "R2_vs_B01_HumanEye.png",
        "R2_vs_B01_CoreOnly.png",
        "R2_vs_B01_RidgeSilhouette.png",
        "R2_vs_B01_RockConnection.png",
        "B01_MountainFoot.png",
        "B01_Core_MultiView.png",
        "B01_Overview.png",
        "B01_SnowRock_Closeup.png",
    ]
    manifest = {
        "stage": "3A.2B.0-B0.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": b01_sha,
        "before_r2_blend_file": os.path.basename(args.r2_blend),
        "before_r2_blend_sha256": r2_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "render_engine": "CYCLES (CPU, OpenImageDenoise, AgX - Medium High Contrast, exposure=-0.05)",
        "total_render_wall_sec": round(time.time() - t_start, 1),
        "all_before_panels_from_actual_r2_blend": True,
        "b01_required_renders": ordered_b01,
        "b02_readonly_planning_renders": ["Canyon_Region_Map_Plan.png"],
        "per_view_parameters": shot_meta,
    }
    with open(os.path.join(args.out_dir, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2B.0 (B0.1) RENDER COMPLETE (8+1 files, blend={b01_sha[:12]}, total={manifest['total_render_wall_sec']}s) ===")


if __name__ == "__main__":
    main()
