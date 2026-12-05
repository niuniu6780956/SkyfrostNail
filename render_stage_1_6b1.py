"""
Stage 1.6B.1 — Multi-Angle 1080p Clay Renderer & Comparison Sheet Generator
Run via:
  blender --background D:\\Projects\\SkyfrostNail\\dragonspine_terrain_blockout_v16_b1.blend --python D:\\Projects\\SkyfrostNail\\render_stage_1_6b1.py
"""
import os
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
OUT_DIR = os.path.join(ROOT, "renders", "stage_1_6b1")
os.makedirs(OUT_DIR, exist_ok=True)

STAGE16B_REF_RENDER = os.path.join(ROOT, "renders", "stage_1_6", "Stage16_RefMatch_View.png")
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
    pad_h = int(half_w * 9 / 16)  # 540
    left_r = resize_nearest(left, half_w, pad_h)
    right_r = resize_nearest(right, half_w, pad_h)

    canvas = np.full((h, w, 3), 0.08, dtype=np.float32)
    y0 = (h - pad_h) // 2
    canvas[y0:y0 + pad_h, 0:half_w, :] = left_r
    canvas[y0:y0 + pad_h, half_w:w, :] = right_r
    # Crisp 4px vertical divider
    canvas[y0:y0 + pad_h, half_w - 2:half_w + 2, :] = (0.85, 0.88, 0.92)
    save_image_top_down(canvas, out_path)
    print("SAVED_COMPOSITE:", out_path)


def render_cam(scene, cam_name, filepath, res_x=1920, res_y=1080, samples=28):
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", filepath)


def main():
    scene = bpy.context.scene

    p_ref = os.path.join(OUT_DIR, "Stage16B1_RefMatch_View.png")
    p_pan = os.path.join(OUT_DIR, "Stage16B1_Panorama.png")
    p_fp = os.path.join(OUT_DIR, "Stage16B1_FirstPerson_165cm.png")
    p_side_tmp = os.path.join(OUT_DIR, "_tmp_side.png")
    p_top_tmp = os.path.join(OUT_DIR, "_tmp_top.png")
    p_side_top = os.path.join(OUT_DIR, "Stage16B1_Side_And_Overhead.png")
    p_vs_16b = os.path.join(OUT_DIR, "Stage16B1_vs_Stage16B_Comparison.png")
    p_local_match = os.path.join(OUT_DIR, "LocalOnly_RefVsStage16B1_Match.png")

    render_cam(scene, "CAM_RefMatch", p_ref, 1920, 1080, samples=28)
    render_cam(scene, "CAM_Panorama", p_pan, 1920, 1080, samples=28)
    render_cam(scene, "CAM_FirstPerson_165cm", p_fp, 1920, 1080, samples=28)
    render_cam(scene, "CAM_Side_Profile", p_side_tmp, 1280, 720, samples=20)
    render_cam(scene, "CAM_Overhead", p_top_tmp, 1280, 720, samples=20)

    make_side_by_side(p_side_tmp, p_top_tmp, p_side_top)
    if os.path.exists(STAGE16B_REF_RENDER):
        make_side_by_side(STAGE16B_REF_RENDER, p_ref, p_vs_16b)
    if os.path.exists(OFFICIAL_REF_IMG):
        make_side_by_side(OFFICIAL_REF_IMG, p_ref, p_local_match)

    for tmp in (p_side_tmp, p_top_tmp):
        if os.path.exists(tmp):
            os.remove(tmp)


if __name__ == "__main__":
    main()
