"""
Stage 2C — Full-Scene 1080p Environmental Asset & Crack-Fix Renderer
Outputs in renders/stage_2c/ (all 1920x1080 PNG, Cycles CPU + AgX + OpenImageDenoise):
  1.  Stage2C_Panorama.png
  2.  Stage2C_RefMatch_View.png
  3.  Stage2C_LeftCliff_CrackFix.png
  4.  Stage2C_Pine_And_DeadTree.png
  5.  Stage2C_Ice_And_Icicles.png
  6.  Stage2C_Ruin_And_Brazier.png
  7.  Stage2C_ValleyRoad_Env.png
  8.  Stage2C_Asset_Lineup.png
  9.  Stage2C_vs_Stage2B_Comparison.png
  10. Stage2C_CrackFix_Before_After.png
  11. LocalOnly_RefVsStage2C_Match.png (local-only, excluded from GitHub!)
"""
import os
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
OUT_DIR = os.path.join(ROOT, "renders", "stage_2c")
os.makedirs(OUT_DIR, exist_ok=True)

STAGE2B_REF = os.path.join(ROOT, "renders", "stage_2b", "Stage2B_RefMatch_View.png")
STAGE2B_ROCK = os.path.join(ROOT, "renders", "stage_2b", "Stage2B_Rock_Closeup.png")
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


def make_2way_comparison(left_path, right_path, out_path, w=1920, h=1080):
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
    canvas[y0:y0 + pad_h, half_w - 2:half_w + 2, :] = (0.86, 0.88, 0.94)
    save_image_top_down(canvas, out_path)
    print("SAVED_COMPOSITE:", out_path)


def render_cam(scene, cam_name, filepath, res_x=1920, res_y=1080, samples=24):
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.028
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = filepath
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED ({samples} spp): {filepath}")


def main():
    scene = bpy.context.scene
    jobs = [
        ("CAM_Panorama", "Stage2C_Panorama.png", 24),
        ("CAM_RefMatch", "Stage2C_RefMatch_View.png", 28),
        ("CAM_Rock_Material", "Stage2C_LeftCliff_CrackFix.png", 36),
        ("CAM_2C_PineDeadTree", "Stage2C_Pine_And_DeadTree.png", 32),
        ("CAM_2C_IceIcicles", "Stage2C_Ice_And_Icicles.png", 36),
        ("CAM_2C_RuinBrazier", "Stage2C_Ruin_And_Brazier.png", 32),
        ("CAM_ValleyRoad", "Stage2C_ValleyRoad_Env.png", 28),
        ("CAM_2C_AssetLineup", "Stage2C_Asset_Lineup.png", 28),
    ]
    for cam_nm, fname, spp in jobs:
        out_p = os.path.join(OUT_DIR, fname)
        if os.path.exists(out_p) and os.path.getsize(out_p) > 20000:
            print("SKIP_EXISTING:", out_p)
            continue
        render_cam(scene, cam_nm, out_p, 1920, 1080, samples=spp)

    p_ref = os.path.join(OUT_DIR, "Stage2C_RefMatch_View.png")
    p_rock = os.path.join(OUT_DIR, "Stage2C_LeftCliff_CrackFix.png")
    p_vs_2b = os.path.join(OUT_DIR, "Stage2C_vs_Stage2B_Comparison.png")
    p_crack_ba = os.path.join(OUT_DIR, "Stage2C_CrackFix_Before_After.png")
    p_local_match = os.path.join(OUT_DIR, "LocalOnly_RefVsStage2C_Match.png")

    if os.path.exists(STAGE2B_REF):
        make_2way_comparison(STAGE2B_REF, p_ref, p_vs_2b)
    if os.path.exists(STAGE2B_ROCK):
        make_2way_comparison(STAGE2B_ROCK, p_rock, p_crack_ba)
    if os.path.exists(OFFICIAL_REF_IMG):
        make_2way_comparison(OFFICIAL_REF_IMG, p_ref, p_local_match)


if __name__ == "__main__":
    main()
