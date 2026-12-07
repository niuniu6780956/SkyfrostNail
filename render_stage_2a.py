"""
Stage 2A — 1080p Material Look-Dev & Environment Renderer
Outputs (1920x1080 PNG, Cycles CPU + AgX + OpenImageDenoise):
  1. Stage2A_Panorama.png
  2. Stage2A_RefMatch_View.png
  3. Stage2A_Rock_Material.png
  4. Stage2A_Snow_Material.png
  5. Stage2A_SnowRock_Interface.png
  6. Stage2A_Ruin_Material.png
  7. Stage2A_Material_Showcase.png
  8. Stage2A_vs_Stage16E_Comparison.png
  9. LocalOnly_RefVsStage2A_Match.png (local-only, gitignored)

Run via:
  blender --background D:\\Projects\\SkyfrostNail\\dragonspine_terrain_material_v2a.blend --python D:\\Projects\\SkyfrostNail\\render_stage_2a.py
"""
import os
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
OUT_DIR = os.path.join(ROOT, "renders", "stage_2a")
os.makedirs(OUT_DIR, exist_ok=True)

STAGE16E_REF_RENDER = os.path.join(ROOT, "renders", "stage_1_6e", "Stage16E_RefMatch_View.png")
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

    canvas = np.full((h, w, 3), 0.06, dtype=np.float32)
    y0 = (h - pad_h) // 2
    canvas[y0:y0 + pad_h, 0:half_w, :] = left_r
    canvas[y0:y0 + pad_h, half_w:w, :] = right_r
    canvas[y0:y0 + pad_h, half_w - 2:half_w + 2, :] = (0.85, 0.88, 0.94)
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
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 1
    scene.cycles.transmission_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print("RENDERED:", filepath)


def main():
    scene = bpy.context.scene
    p_pan = os.path.join(OUT_DIR, "Stage2A_Panorama.png")
    p_ref = os.path.join(OUT_DIR, "Stage2A_RefMatch_View.png")
    p_rock = os.path.join(OUT_DIR, "Stage2A_Rock_Material.png")
    p_snow = os.path.join(OUT_DIR, "Stage2A_Snow_Material.png")
    p_sr = os.path.join(OUT_DIR, "Stage2A_SnowRock_Interface.png")
    p_ruin = os.path.join(OUT_DIR, "Stage2A_Ruin_Material.png")
    p_show = os.path.join(OUT_DIR, "Stage2A_Material_Showcase.png")
    p_vs_16e = os.path.join(OUT_DIR, "Stage2A_vs_Stage16E_Comparison.png")
    p_local_match = os.path.join(OUT_DIR, "LocalOnly_RefVsStage2A_Match.png")

    render_cam(scene, "CAM_Panorama", p_pan, 1920, 1080, samples=16)
    render_cam(scene, "CAM_RefMatch", p_ref, 1920, 1080, samples=18)
    render_cam(scene, "CAM_Rock_Material", p_rock, 1920, 1080, samples=18)
    render_cam(scene, "CAM_Snow_Material", p_snow, 1920, 1080, samples=18)
    render_cam(scene, "CAM_SnowRock_Interface", p_sr, 1920, 1080, samples=18)
    render_cam(scene, "CAM_Ruin_Material", p_ruin, 1920, 1080, samples=18)
    render_cam(scene, "CAM_Material_Showcase", p_show, 1920, 1080, samples=20)

    if os.path.exists(STAGE16E_REF_RENDER):
        make_side_by_side(STAGE16E_REF_RENDER, p_ref, p_vs_16e)
    if os.path.exists(OFFICIAL_REF_IMG):
        make_side_by_side(OFFICIAL_REF_IMG, p_ref, p_local_match)


if __name__ == "__main__":
    main()
