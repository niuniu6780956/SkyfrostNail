"""
Stage 2A.1 (85/100 Target) — 1080p Style A/B/C Comparison, Before/After & Local Reference Match
Outputs in renders/stage_2a1/ (all 1920x1080 PNG, Cycles CPU + AgX + OpenImageDenoise):
  1. Style_A.png
  2. Style_B.png
  3. Style_C.png
  4. Style_ABC_Comparison.png
  5. Rock_Before_After.png
  6. FarRidge_Before_After.png
  7. SnowRock_Interface.png
  8. Ruin_Material.png
  9. Snow_Material.png
  10. LocalOnly_RefVsStyleABC_Match.png (2x2 local-only comparison with official reference, NOT uploaded!)
"""
import os
import sys
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
sys.path.insert(0, ROOT)
import build_terrain_material_v2a1 as b2a1

OUT_DIR = os.path.join(ROOT, "renders", "stage_2a1")
os.makedirs(OUT_DIR, exist_ok=True)

V2A_BLEND = os.path.join(ROOT, "dragonspine_terrain_material_v2a.blend")
V2A_ROCK_BEFORE = os.path.join(ROOT, "renders", "stage_2a", "Stage2A_Rock_Material.png")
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
    canvas[y0:y0 + pad_h, half_w - 2:half_w + 2, :] = (0.85, 0.88, 0.94)
    save_image_top_down(canvas, out_path)
    print("SAVED_COMPOSITE:", out_path)


def make_3way_comparison(p_a, p_b, p_c, out_path, w=1920, h=1080):
    imgs = [load_image_top_down(p) for p in (p_a, p_b, p_c)]
    cell_w = w // 3
    cell_h = 540
    canvas = np.full((h, w, 3), 0.06, dtype=np.float32)
    y0 = (h - cell_h) // 2
    for idx, im in enumerate(imgs):
        ih, iw, _ = im.shape
        crop_w = int(ih * (cell_w / cell_h))
        x_start = max(0, (iw - crop_w) // 2)
        cropped = im[:, x_start:x_start + crop_w, :]
        resized = resize_nearest(cropped, cell_w, cell_h)
        x0 = idx * cell_w
        canvas[y0:y0 + cell_h, x0:x0 + cell_w, :] = resized
        if idx > 0:
            canvas[y0:y0 + cell_h, x0 - 2:x0 + 2, :] = (0.86, 0.88, 0.92)
    save_image_top_down(canvas, out_path)
    print("SAVED_3WAY:", out_path)


def make_2x2_ref_vs_abc(ref_path, p_a, p_b, p_c, out_path, w=1920, h=1080):
    hw, hh = w // 2, h // 2
    canvas = np.full((h, w, 3), 0.05, dtype=np.float32)
    quads = [(ref_path, 0, 0), (p_a, 0, hw), (p_b, hh, 0), (p_c, hh, hw)]
    for path, y0, x0 in quads:
        im = resize_nearest(load_image_top_down(path), hw, hh)
        canvas[y0:y0 + hh, x0:x0 + hw, :] = im
    canvas[hh - 2:hh + 2, :, :] = (0.88, 0.90, 0.94)
    canvas[:, hw - 2:hw + 2, :] = (0.88, 0.90, 0.94)
    save_image_top_down(canvas, out_path)
    print("SAVED_LOCAL_2X2:", out_path)


def render_cam(scene, cam_name, filepath, res_x=1920, res_y=1080, samples=22):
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
    print("RENDERED:", filepath)


def main():
    scene = bpy.context.scene

    p_a = os.path.join(OUT_DIR, "Style_A.png")
    p_b = os.path.join(OUT_DIR, "Style_B.png")
    p_c = os.path.join(OUT_DIR, "Style_C.png")
    p_abc = os.path.join(OUT_DIR, "Style_ABC_Comparison.png")
    p_local_2x2 = os.path.join(OUT_DIR, "LocalOnly_RefVsStyleABC_Match.png")

    p_rock_after = os.path.join(OUT_DIR, "_tmp_rock_after.png")
    p_rock_ba = os.path.join(OUT_DIR, "Rock_Before_After.png")

    p_far_before = os.path.join(OUT_DIR, "_tmp_far_before_2a.png")
    p_far_after = os.path.join(OUT_DIR, "_tmp_far_after_2a1.png")
    p_far_ba = os.path.join(OUT_DIR, "FarRidge_Before_After.png")

    p_sr = os.path.join(OUT_DIR, "SnowRock_Interface.png")
    p_ruin = os.path.join(OUT_DIR, "Ruin_Material.png")
    p_snow = os.path.join(OUT_DIR, "Snow_Material.png")

    # 1. Render Style A, Style B, Style C in the EXACT SAME scene, camera, lighting, exposure & samples!
    b2a1.apply_style_preset("StyleA")
    render_cam(scene, "CAM_RefMatch", p_a, 1920, 1080, samples=22)

    b2a1.apply_style_preset("StyleB")
    render_cam(scene, "CAM_RefMatch", p_b, 1920, 1080, samples=22)

    b2a1.apply_style_preset("StyleC")
    render_cam(scene, "CAM_RefMatch", p_c, 1920, 1080, samples=22)

    make_3way_comparison(p_a, p_b, p_c, p_abc)
    if os.path.exists(OFFICIAL_REF_IMG):
        make_2x2_ref_vs_abc(OFFICIAL_REF_IMG, p_a, p_b, p_c, p_local_2x2)

    # 2. Render high-quality close-ups using StyleC (Genshin stylized + warm/cool harmony)
    b2a1.apply_style_preset("StyleC")
    render_cam(scene, "CAM_Rock_Material", p_rock_after, 1920, 1080, samples=24)
    render_cam(scene, "CAM_FarRidge", p_far_after, 1920, 1080, samples=22)
    render_cam(scene, "CAM_SnowRock_Interface", p_sr, 1920, 1080, samples=24)
    render_cam(scene, "CAM_Ruin_Material", p_ruin, 1920, 1080, samples=24)
    render_cam(scene, "CAM_Snow_Material", p_snow, 1920, 1080, samples=24)

    if os.path.exists(V2A_ROCK_BEFORE):
        make_2way_comparison(V2A_ROCK_BEFORE, p_rock_after, p_rock_ba)

    # 3. Render exact same-camera FarRidge BEFORE baseline from frozen Stage 2A blend
    if os.path.exists(V2A_BLEND):
        bpy.ops.wm.open_mainfile(filepath=V2A_BLEND)
        render_cam(bpy.context.scene, "CAM_FarRidge", p_far_before, 1920, 1080, samples=16)
        make_2way_comparison(p_far_before, p_far_after, p_far_ba)

    for tmp in (p_rock_after, p_far_before, p_far_after):
        if os.path.exists(tmp):
            os.remove(tmp)


if __name__ == "__main__":
    main()
