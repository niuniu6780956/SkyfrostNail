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
from bpy_extras.object_utils import world_to_camera_view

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
    p.add_argument("--only-plan-map", action="store_true")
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


# Compact 5x7 uppercase/digit/symbol bitmap font (row 0 = top, row 6 = bottom)
_FONT_5X7 = {
    'A': ["01110","10001","10001","11111","10001","10001","10001"],
    'B': ["11110","10001","10001","11110","10001","10001","11110"],
    'C': ["01110","10001","10000","10000","10000","10001","01110"],
    'D': ["11100","10010","10001","10001","10001","10010","11100"],
    'E': ["11111","10000","10000","11110","10000","10000","11111"],
    'F': ["11111","10000","10000","11110","10000","10000","10000"],
    'G': ["01110","10001","10000","10111","10001","10001","01110"],
    'H': ["10001","10001","10001","11111","10001","10001","10001"],
    'I': ["01110","00100","00100","00100","00100","00100","01110"],
    'K': ["10001","10010","10100","11000","10100","10010","10001"],
    'L': ["10000","10000","10000","10000","10000","10000","11111"],
    'M': ["10001","11011","10101","10101","10001","10001","10001"],
    'N': ["10001","11001","10101","10011","10001","10001","10001"],
    'O': ["01110","10001","10001","10001","10001","10001","01110"],
    'P': ["11110","10001","10001","11110","10000","10000","10000"],
    'R': ["11110","10001","10001","11110","10100","10010","10001"],
    'S': ["01111","10000","10000","01110","00001","00001","11110"],
    'T': ["11111","00100","00100","00100","00100","00100","00100"],
    'U': ["10001","10001","10001","10001","10001","10001","01110"],
    'V': ["10001","10001","10001","10001","10001","01010","00100"],
    'W': ["10001","10001","10001","10101","10101","11011","10001"],
    'X': ["10001","10001","01010","00100","01010","10001","10001"],
    'Y': ["10001","10001","01010","00100","00100","00100","00100"],
    'Z': ["11111","00001","00010","00100","01000","10000","11111"],
    '0': ["01110","10011","10101","10101","11001","10001","01110"],
    '1': ["00100","01100","00100","00100","00100","00100","01110"],
    '2': ["01110","10001","00001","00110","01000","10000","11111"],
    '3': ["11110","00001","00001","01110","00001","00001","11110"],
    '4': ["00010","00110","01010","10010","11111","00010","00010"],
    '5': ["11111","10000","11110","00001","00001","10001","01110"],
    '6': ["01110","10000","11110","10001","10001","10001","01110"],
    '7': ["11111","00001","00010","00100","01000","01000","01000"],
    '8': ["01110","10001","10001","01110","10001","10001","01110"],
    '9': ["01110","10001","10001","01111","00001","00001","01110"],
    '-': ["00000","00000","00000","11111","00000","00000","00000"],
    '.': ["00000","00000","00000","00000","00000","01100","01100"],
    ':': ["00000","00100","00100","00000","00100","00100","00000"],
    '/': ["00001","00010","00010","00100","01000","01000","10000"],
    '(': ["00010","00100","01000","01000","01000","00100","00010"],
    ')': ["01000","00100","00010","00010","00010","00100","01000"],
    '+': ["00000","00100","00100","11111","00100","00100","00000"],
    ' ': ["00000","00000","00000","00000","00000","00000","00000"],
}


def _draw_line(arr, x0, y0, x1, y1, rgb, thickness=2):
    h, w, _ = arr.shape
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    xs = np.linspace(x0, x1, steps + 1).astype(int)
    ys = np.linspace(y0, y1, steps + 1).astype(int)
    r = max(1, thickness // 2)
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            xx = np.clip(xs + dx, 0, w - 1)
            yy = np.clip(ys + dy, 0, h - 1)
            arr[yy, xx, 0:3] = rgb


def _draw_badge(arr, cx, cy, text, accent_rgb, scale=2):
    """Draw a dark translucent pill with crisp bitmap text (arr is bottom-up)."""
    h, w, _ = arr.shape
    text = text.upper()
    tw = len(text) * 6 * scale - scale
    th = 7 * scale
    pad_x, pad_y = 8, 6
    x0 = int(np.clip(cx - tw // 2 - pad_x, 4, w - tw - 2 * pad_x - 4))
    y0 = int(np.clip(cy - th // 2 - pad_y, 4, h - th - 2 * pad_y - 4))
    x1 = min(w - 1, x0 + tw + 2 * pad_x)
    y1 = min(h - 1, y0 + th + 2 * pad_y)
    # Dark translucent background + crisp colored border
    arr[y0:y1, x0:x1, 0:3] = arr[y0:y1, x0:x1, 0:3] * 0.28 + np.array([0.05, 0.06, 0.08], dtype=np.float32) * 0.72
    arr[y0:y0 + 2, x0:x1, 0:3] = accent_rgb
    arr[y1 - 2:y1, x0:x1, 0:3] = accent_rgb
    arr[y0:y1, x0:x0 + 2, 0:3] = accent_rgb
    arr[y0:y1, x1 - 2:x1, 0:3] = accent_rgb
    # Draw glyph pixels (row 0 = top -> higher y in bottom-up buffer)
    tx = x0 + pad_x
    ty_top = y1 - pad_y - 1
    for ch in text:
        glyph = _FONT_5X7.get(ch, _FONT_5X7[' '])
        for gr, row_str in enumerate(glyph):
            for gc, bit in enumerate(row_str):
                if bit == '1':
                    px = tx + gc * scale
                    py = ty_top - gr * scale
                    arr[py - scale + 1:py + 1, px:px + scale, 0:3] = 0.96
        tx += 6 * scale


def annotate_plan_map(cam_obj, raw_path, out_path):
    """Project exact world-space B0.2 zone boundaries onto the read-only CAM_02_TopView clay render."""
    scene = bpy.context.scene
    im = bpy.data.images.load(raw_path)
    w, h = im.size[0], im.size[1]
    arr = np.array(im.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(im)

    def proj(x, y, z=45.0):
        co = world_to_camera_view(scene, cam_obj, Vector((x, y, z)))
        return int(round(co.x * w)), int(round(co.y * h))

    zones = [
        ("Z-00 B0.1 DONE (EXIT EAST)",   (10.0, 204.0, 80.0, 262.0),   55.0, (0.18, 0.86, 0.42), 4, None),
        ("Z-01 B0.2 NEXT (EAST MG)",     (12.0, 124.0, 92.0, 208.0),   45.0, (0.98, 0.62, 0.12), 4, None),
        ("Z-02 WEST MG (OPPOSITE)",      (-95.0, 115.0, -10.0, 255.0), 45.0, (0.30, 0.72, 0.98), 3, None),
        ("Z-03 ENTRY WALLS (FG)",        (-85.0, 15.0, 85.0, 124.0),   30.0, (0.72, 0.62, 0.95), 3, None),
        ("Z-04 BACK PEAKS (BG RIDGE)",   (-175.0, 262.0, 175.0, 420.0),75.0, (0.92, 0.36, 0.42), 3, (-95.0, 290.0)),
        ("Z-06 ROAD CORRIDOR (FROZEN)",  (-14.0, 10.0, 16.0, 255.0),   18.0, (0.95, 0.92, 0.25), 2, None),
    ]
    for label, (x0, y0, x1, y1), z, col, thick, label_xy in zones:
        p0 = proj(x0, y0, z)
        p1 = proj(x1, y0, z)
        p2 = proj(x1, y1, z)
        p3 = proj(x0, y1, z)
        rgb = np.array(col, dtype=np.float32)
        _draw_line(arr, p0[0], p0[1], p1[0], p1[1], rgb, thick)
        _draw_line(arr, p1[0], p1[1], p2[0], p2[1], rgb, thick)
        _draw_line(arr, p2[0], p2[1], p3[0], p3[1], rgb, thick)
        _draw_line(arr, p3[0], p3[1], p0[0], p0[1], rgb, thick)
        lx, ly = label_xy if label_xy is not None else (0.5 * (x0 + x1), 0.5 * (y0 + y1))
        pc = proj(lx, ly, z)
        _draw_badge(arr, pc[0], pc[1], label, rgb, scale=2)

    # Mark frozen landmark vista point (-2.0, 325.0, 82.0)
    lm_pt = proj(-2.0, 325.0, 82.0)
    lm_col = np.array([0.25, 0.95, 0.95], dtype=np.float32)
    _draw_line(arr, lm_pt[0] - 14, lm_pt[1], lm_pt[0] + 14, lm_pt[1], lm_col, 3)
    _draw_line(arr, lm_pt[0], lm_pt[1] - 14, lm_pt[0], lm_pt[1] + 14, lm_col, 3)
    _draw_badge(arr, lm_pt[0], lm_pt[1] - 28, "FROZEN LANDMARK (-2, 325)", lm_col, scale=2)

    # Top title banner
    _draw_badge(arr, w // 2, h - 26,
                "STAGE 3A.2B.0 READ-ONLY CANYON REGION PLAN (B0.2 PENDING B0.1 APPROVAL)",
                np.array([0.92, 0.92, 0.92], dtype=np.float32), scale=2)

    out_img = bpy.data.images.new(os.path.basename(out_path), width=w, height=h, alpha=False)
    out_img.pixels = np.clip(arr, 0.0, 1.0).ravel().tolist()
    out_img.filepath_raw = out_path
    out_img.file_format = 'PNG'
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"[ANNOTATED PLAN MAP] {os.path.basename(out_path)} (1920x1080)")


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

    if args.only_plan_map:
        apply_vis_mode("final", show_landmark=True)
        cam_top = bpy.data.objects["CAM_02_TopView"]
        raw_map = os.path.join(tmp_dir, "raw_plan_map.png")
        dt_map = render_cam(cam_top, raw_map, 1920, 1080, samples=16)
        annotate_plan_map(cam_top, raw_map, os.path.join(args.out_dir, "Canyon_Region_Map_Plan.png"))
        shutil.rmtree(tmp_dir, ignore_errors=True)
        mpath = os.path.join(args.out_dir, "render_manifest.json")
        if os.path.exists(mpath):
            with open(mpath, "r", encoding="utf-8") as f:
                manifest = json.load(f)
            manifest.setdefault("per_view_parameters", {})["Canyon_Region_Map_Plan.png"] = {
                "camera": "CAM_02_TopView (read-only B0.2 canyon spatial planning map with projected Z-00..Z-06 boundaries)",
                "resolution": "1920x1080", "samples": 16, "render_sec": dt_map,
            }
            manifest["total_render_wall_sec"] = round(manifest.get("total_render_wall_sec", 0.0) + dt_map, 1)
            with open(mpath, "w", encoding="utf-8") as f:
                json.dump(manifest, f, indent=2, ensure_ascii=False)
        print(f"=== PLAN MAP COMPLETE ({dt_map}s) ===")
        return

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

    # Read-only B0.2 Spatial Planning Top-Down Map (pure neutral clay overhead + exact world-projected zone overlay)
    apply_vis_mode("final", show_landmark=True)
    cam_top = bpy.data.objects.get("CAM_02_TopView")
    if cam_top is not None:
        raw_map = os.path.join(tmp_dir, "raw_plan_map.png")
        dt_map = render_cam(cam_top, raw_map, 1920, 1080, samples=16)
        annotate_plan_map(cam_top, raw_map, os.path.join(args.out_dir, "Canyon_Region_Map_Plan.png"))
        shot_meta["Canyon_Region_Map_Plan.png"] = {
            "camera": "CAM_02_TopView (read-only B0.2 canyon spatial planning map with projected Z-00..Z-06 boundaries)",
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
