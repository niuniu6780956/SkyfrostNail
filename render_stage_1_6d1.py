"""
Stage 1.6D.1 — 1080p Multi-Angle, Close-Up, Bare-Rock Check & Stage 1.6D Comparison Renderer
Outputs (all 1920x1080 PNG, pure two-tone neutral clay Cycles CPU):
  1. Stage16D1_Panorama.png
  2. Stage16D1_RefMatch_View.png
  3. Stage16D1_LeftCliff_Closeup.png
  4. Stage16D1_RightCliff_Closeup.png
  5. Stage16D1_SnowRock_Closeup.png
  6. Stage16D1_BareRock_Check.png (ALL snow hidden!)
  7. Stage16D1_vs_Stage16D_Comparison.png (same camera vs Stage 1.6D!)
  8. LocalOnly_RefVsStage16D1_Match.png (local-only, gitignored)

Run via:
  blender --background D:\\Projects\\SkyfrostNail\\dragonspine_terrain_snow_v16_d1.blend --python D:\\Projects\\SkyfrostNail\\render_stage_1_6d1.py
"""
import os
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
OUT_DIR = os.path.join(ROOT, "renders", "stage_1_6d1")
os.makedirs(OUT_DIR, exist_ok=True)

STAGE16D_REF_RENDER = os.path.join(ROOT, "renders", "stage_1_6d", "Stage16D_RefMatch_View.png")
OFFICIAL_REF_IMG = os.path.join(ROOT, "references", "v6", "landmarks", "Snow-Covered_Path.png")


def load_image_top_down(path):
    img = bpy.data.images.load(path)
    _ = img.pixels[0]
    w, h = img.size[0], img.size[1]
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    arr = np.flipud(buf.reshape((h, w, 4))[:, :, :3]).copy()
    bpy.data.images.remove(img)
    return arr


def resize_nearest(arr, target_w, target_h):
    h, w, _ = arr.shape
    ys = np.linspace(0, h - 1, target_h).astype(np.int32)
    xs = np.linspace(0, w - 1, target_w).astype(np.int32)
    return arr[np.ix_(ys, xs)]


def save_image_top_down(arr, path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("CompOut", width=w, height=h, alpha=False)
    rgba = np.ones((h, w, 4), dtype=np.float32)
    rgba[:, :, :3] = np.clip(np.flipud(arr), 0.0, 1.0)
    img.pixels.foreach_set(rgba.ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def make_side_by_side(left_path, right_path, out_path, w=1920, h=1080):
    left = load_image_top_down(left_path)
    right = load_image_top_down(right_path)
    half_w = w // 2
    pad_h = int(half_w * 9 / 16)
    left_r = resize_nearest(left, half_w, pad_h)
    right_r = resize_nearest(right, half_w, pad_h)

    canvas = np.full((h, w, 3), 0.08, dtype=np.float32)
    y0 = (h - pad_h) // 2
    canvas[y0:y0 + pad_h, 0:half_w, :] = left_r
    canvas[y0:y0 + pad_h, half_w:w, :] = right_r
    canvas[y0:y0 + pad_h, half_w - 2:half_w + 2, :] = (0.85, 0.88, 0.92)
    save_image_top_down(canvas, out_path)
    print("SAVED_COMPOSITE:", out_path)


def render_cam(scene, cam_name, filepath, res_x=1920, res_y=1080, samples=18):
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.03
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", filepath)


def set_snow_visibility(visible):
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
    if col_snow:
        col_snow.hide_render = not visible
        for obj in col_snow.objects:
            obj.hide_render = not visible


def main():
    scene = bpy.context.scene

    p_ref = os.path.join(OUT_DIR, "Stage16D1_RefMatch_View.png")
    p_pan = os.path.join(OUT_DIR, "Stage16D1_Panorama.png")
    p_lc = os.path.join(OUT_DIR, "Stage16D1_LeftCliff_Closeup.png")
    p_rc = os.path.join(OUT_DIR, "Stage16D1_RightCliff_Closeup.png")
    p_sr = os.path.join(OUT_DIR, "Stage16D1_SnowRock_Closeup.png")
    p_bare = os.path.join(OUT_DIR, "Stage16D1_BareRock_Check.png")
    p_vs_16d = os.path.join(OUT_DIR, "Stage16D1_vs_Stage16D_Comparison.png")
    p_local_match = os.path.join(OUT_DIR, "LocalOnly_RefVsStage16D1_Match.png")

    set_snow_visibility(True)
    render_cam(scene, "CAM_RefMatch", p_ref, 1920, 1080, samples=18)
    render_cam(scene, "CAM_Panorama", p_pan, 1920, 1080, samples=18)
    render_cam(scene, "CAM_LeftCliff_Closeup", p_lc, 1920, 1080, samples=18)
    render_cam(scene, "CAM_RightCliff_Closeup", p_rc, 1920, 1080, samples=18)
    render_cam(scene, "CAM_SnowRock_Closeup", p_sr, 1920, 1080, samples=18)

    set_snow_visibility(False)
    render_cam(scene, "CAM_RefMatch", p_bare, 1920, 1080, samples=18)
    set_snow_visibility(True)

    if os.path.exists(STAGE16D_REF_RENDER):
        make_side_by_side(STAGE16D_REF_RENDER, p_ref, p_vs_16d)
    if os.path.exists(OFFICIAL_REF_IMG):
        make_side_by_side(OFFICIAL_REF_IMG, p_ref, p_local_match)


if __name__ == "__main__":
    main()
