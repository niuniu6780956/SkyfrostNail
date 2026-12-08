"""
Stage 2F Final Render Pipeline (Resumable: skips existing valid renders)
Usage:
  blender -b --python render_stage_2f.py -- --mode stills
  blender -b --python render_stage_2f.py -- --mode video_preview
  blender -b --python render_stage_2f.py -- --mode video
"""
import os
import sys
import time
import argparse
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
BLEND_2F = os.path.join(ROOT, "dragonspine_final_v2f.blend")
OUT_DIR = os.path.join(ROOT, "renders", "stage_2f")
DIR_2E = os.path.join(ROOT, "renders", "stage_2e")
os.makedirs(OUT_DIR, exist_ok=True)

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from build_final_env_v2e import apply_weather_preset


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["stills", "video_preview", "video", "all"], default="stills")
    p.add_argument("--force", action="store_true")
    p.add_argument("--video_res", choices=["720p", "480p", "360p"], default="480p")
    p.add_argument("--video_samples", type=int, default=6)
    return p.parse_args(argv)


def is_valid_file(path, min_bytes=15000):
    return os.path.exists(path) and os.path.getsize(path) >= min_bytes


def render_still(cam_name, out_path, res_x=1920, res_y=1080, samples=64, frame=24, use_mb=True, force=False):
    if not force and is_valid_file(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    scene = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.frame_set(frame)
    scene.render.use_motion_blur = use_mb
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05 if samples >= 96 else 0.06
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.media_type = 'IMAGE'
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[DONE] {os.path.basename(out_path)} ({res_x}x{res_y} @ {samples}spp) in {time.time() - t0:.1f}s")


def load_img_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))


def resize_nn(arr, target_h, target_w):
    yy = np.linspace(0, arr.shape[0] - 1, target_h).astype(np.int32)
    xx = np.linspace(0, arr.shape[1] - 1, target_w).astype(np.int32)
    return arr[np.ix_(yy, xx)]


def save_img_rgba(arr, out_path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("_tmp_comp_2f", width=w, height=h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def make_quad_comparison(top_l, top_r, bot_l, bot_r, out_path, force=False):
    if not force and is_valid_file(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    # Note: Blender image pixel array row 0 is BOTTOM, row H-1 is TOP!
    H, W = 1080, 1920
    hh, hw = H // 2, W // 2
    TL = resize_nn(load_img_rgba(top_l), hh, hw)
    TR = resize_nn(load_img_rgba(top_r), hh, hw)
    BL = resize_nn(load_img_rgba(bot_l), hh, hw)
    BR = resize_nn(load_img_rgba(bot_r), hh, hw)
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[hh:, :hw, :] = TL
    out[hh:, hw:, :] = TR
    out[:hh, :hw, :] = BL
    out[:hh, hw:, :] = BR
    out[:, hw - 2 : hw + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    out[hh - 2 : hh + 2, :, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    save_img_rgba(out, out_path)
    print(f"[DONE] Quad Comparison: {os.path.basename(out_path)}")


def render_stills(force=False):
    bpy.ops.wm.open_mainfile(filepath=BLEND_2F)
    apply_weather_preset("NormalWindSnow")

    shots = [
        # (camera, filename, res_x, res_y, samples, use_motion_blur)
        ("CAM_2F_SkyfrostNailHero",    "Stage2F_SkyfrostNail_HeroShot.png", 2560, 1440, 128, True),
        ("CAM_2F_SkyfrostNailCloseup", "Stage2F_SkyfrostNail_Closeup.png",  1920, 1080,  96, False),
        ("CAM_2F_SkyfrostNailWide",    "Stage2F_SkyfrostNail_Wide.png",     1920, 1080,  48, True),
        ("CAM_2F_SnowCoveredPath",     "Stage2F_SnowCoveredPath.png",       1920, 1080,  64, True),
        ("CAM_RefMatch",               "Stage2F_RefMatch_View.png",         1920, 1080,  48, True),
        ("CAM_2F_ValleyLookUp",        "Stage2F_Valley_LookUp.png",         1920, 1080,  64, True),
        ("CAM_2F_MountainDetail",      "Stage2F_Mountain_Detail.png",       1920, 1080,  64, False),
        ("CAM_2F_PineDetail",          "Stage2F_Pine_Detail.png",           1920, 1080,  64, False),
        ("CAM_2F_IceDetail",           "Stage2F_Ice_Detail.png",            1920, 1080,  64, False),
    ]
    for cam_name, fname, rx, ry, spp, mb in shots:
        render_still(cam_name, os.path.join(OUT_DIR, fname), rx, ry, samples=spp, frame=24, use_mb=mb, force=force)

    # 10th public image: 2E vs 2F Quad Comparison (Top: HeroShot 2E|2F, Bottom: SnowCoveredPath 2E|2F)
    e_hero = os.path.join(DIR_2E, "Stage2E_SkyfrostNail_HeroShot.png")
    f_hero = os.path.join(OUT_DIR, "Stage2F_SkyfrostNail_HeroShot.png")
    e_path = os.path.join(DIR_2E, "Stage2E_SnowCoveredPath.png")
    f_path = os.path.join(OUT_DIR, "Stage2F_SnowCoveredPath.png")
    if all(os.path.exists(p) for p in (e_hero, f_hero, e_path, f_path)):
        make_quad_comparison(
            e_hero, f_hero, e_path, f_path,
            os.path.join(OUT_DIR, "Stage2F_vs_Stage2E_Comparison.png"),
            force=force,
        )

    # Local-only Reference Match (NEVER uploaded to GitHub!)
    ref_path = r"D:\Projects\SkyfrostNail\references\v6\landmarks\Snow-Covered_Path.png"
    ref_nail = r"D:\Projects\SkyfrostNail\references\v6\summit_nail\Restored_Full.png"
    local_out = os.path.join(OUT_DIR, "LocalOnly_RefVsStage2F_Match.png")
    if os.path.exists(ref_path) and os.path.exists(ref_nail) and (force or not is_valid_file(local_out)):
        make_quad_comparison(
            ref_nail, f_hero,
            ref_path, os.path.join(OUT_DIR, "Stage2F_RefMatch_View.png"),
            local_out,
            force=True,
        )


def render_video_preview(force=False):
    """Render 4 stability check keyframes (frames 1, 40, 80, 120) before full MP4 animation."""
    bpy.ops.wm.open_mainfile(filepath=BLEND_2F)
    apply_weather_preset("NormalWindSnow")
    for fr in (1, 40, 80, 120):
        out_p = os.path.join(OUT_DIR, f"_tmp_preview_f{fr:03d}.png")
        render_still("CAM_2F_ValleyLookUp", out_p, 854, 480, samples=8, frame=fr, use_mb=True, force=force)


def render_final_video(res="480p", samples=6, force=False):
    out_mp4 = os.path.join(OUT_DIR, "Stage2F_WindSnow_Final.mp4")
    if not force and is_valid_file(out_mp4, min_bytes=50000):
        print(f"[SKIP] Exists: {os.path.basename(out_mp4)}")
        return
    bpy.ops.wm.open_mainfile(filepath=BLEND_2F)
    apply_weather_preset("NormalWindSnow")
    scene = bpy.context.scene
    scene.camera = bpy.data.objects.get("CAM_2F_ValleyLookUp")
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.12
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 3
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.transparent_max_bounces = 5

    if res == "720p":
        scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    elif res == "480p":
        scene.render.resolution_x, scene.render.resolution_y = 854, 480
    else:
        scene.render.resolution_x, scene.render.resolution_y = 640, 360

    scene.render.resolution_percentage = 100
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.45
    scene.render.image_settings.media_type = 'VIDEO'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'MEDIUM'
    scene.render.ffmpeg.ffmpeg_preset = 'GOOD'
    scene.render.filepath = out_mp4

    t0 = time.time()
    bpy.ops.render.render(animation=True)
    print(f"[DONE] Final Video {os.path.basename(out_mp4)} ({scene.render.resolution_x}x{scene.render.resolution_y} 120f @ {samples}spp) in {time.time() - t0:.1f}s")


def main():
    args = parse_args()
    if args.mode in ("stills", "all"):
        render_stills(force=args.force)
    if args.mode == "video_preview":
        render_video_preview(force=args.force)
    if args.mode in ("video", "all"):
        render_final_video(res=args.video_res, samples=args.video_samples, force=args.force)


if __name__ == "__main__":
    main()
