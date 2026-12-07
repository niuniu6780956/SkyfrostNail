"""
Stage 2B — Full-Scene 1080p Renderer (64 spp on Key Close-ups, 32 spp on Wide Views)
Outputs in renders/stage_2b/ (all 1920x1080 PNG, Cycles CPU + AgX + OpenImageDenoise):
  1.  Stage2B_Panorama.png            (32 spp)
  2.  Stage2B_RefMatch_View.png       (32 spp)
  3.  Stage2B_LeftMountain.png        (32 spp)
  4.  Stage2B_RightMountain.png       (32 spp)
  5.  Stage2B_Rock_Closeup.png        (64 spp)
  6.  Stage2B_Snow_Closeup.png        (64 spp)
  7.  Stage2B_SnowRock_Interface.png  (64 spp)
  8.  Stage2B_ValleyRoad.png          (64 spp)
  9.  Stage2B_Ruin_Closeup.png        (64 spp)
  10. Stage2B_vs_Stage2A1_Comparison.png
  11. LocalOnly_RefVsStage2B_Match.png (local-only, excluded from GitHub!)
"""
import os
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
OUT_DIR = os.path.join(ROOT, "renders", "stage_2b")
os.makedirs(OUT_DIR, exist_ok=True)

STAGE2A1_STYLEC = os.path.join(ROOT, "renders", "stage_2a1", "Style_C.png")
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


def render_cam(scene, cam_name, filepath, res_x=1920, res_y=1080, samples=32):
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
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
    print(f"RENDERED ({samples} spp): {filepath}")


def main():
    scene = bpy.context.scene
    jobs = [
        ("CAM_Panorama", "Stage2B_Panorama.png", 32),
        ("CAM_RefMatch", "Stage2B_RefMatch_View.png", 32),
        ("CAM_LeftCliff_Closeup", "Stage2B_LeftMountain.png", 32),
        ("CAM_RightCliff_Closeup", "Stage2B_RightMountain.png", 32),
        ("CAM_Rock_Material", "Stage2B_Rock_Closeup.png", 64),
        ("CAM_Snow_Material", "Stage2B_Snow_Closeup.png", 64),
        ("CAM_SnowRock_Interface", "Stage2B_SnowRock_Interface.png", 64),
        ("CAM_ValleyRoad", "Stage2B_ValleyRoad.png", 64),
        ("CAM_Ruin_Material", "Stage2B_Ruin_Closeup.png", 64),
    ]
    for cam_nm, fname, spp in jobs:
        render_cam(scene, cam_nm, os.path.join(OUT_DIR, fname), 1920, 1080, samples=spp)

    p_ref = os.path.join(OUT_DIR, "Stage2B_RefMatch_View.png")
    p_vs_2a1 = os.path.join(OUT_DIR, "Stage2B_vs_Stage2A1_Comparison.png")
    p_local_match = os.path.join(OUT_DIR, "LocalOnly_RefVsStage2B_Match.png")

    if os.path.exists(STAGE2A1_STYLEC):
        make_2way_comparison(STAGE2A1_STYLEC, p_ref, p_vs_2a1)
    if os.path.exists(OFFICIAL_REF_IMG):
        make_2way_comparison(OFFICIAL_REF_IMG, p_ref, p_local_match)


if __name__ == "__main__":
    main()
