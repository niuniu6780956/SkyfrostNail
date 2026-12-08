"""
Stage 2E Render Pipeline (Resumable: skips existing valid renders)
Usage:
  blender -b --python render_stage_2e.py -- --mode stills
  blender -b --python render_stage_2e.py -- --mode video
  blender -b --python render_stage_2e.py -- --mode all
"""
import os
import sys
import time
import argparse
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
BLEND_2E = os.path.join(ROOT, "dragonspine_final_env_v2e.blend")
BLEND_2D = os.path.join(ROOT, "dragonspine_lighting_env_v2d.blend")
OUT_DIR = os.path.join(ROOT, "renders", "stage_2e")
DIR_2D = os.path.join(ROOT, "renders", "stage_2d")
os.makedirs(OUT_DIR, exist_ok=True)

# Import weather preset helper from build_final_env_v2e
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
from build_final_env_v2e import apply_weather_preset, upsert_camera


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["stills", "video", "all"], default="stills")
    p.add_argument("--force", action="store_true")
    p.add_argument("--video_res", choices=["720p", "480p", "360p"], default="360p")
    p.add_argument("--video_samples", type=int, default=4)
    return p.parse_args(argv)


def is_valid_file(path, min_bytes=15000):
    return os.path.exists(path) and os.path.getsize(path) >= min_bytes


def render_still(cam_name, out_path, res_x=1920, res_y=1080, samples=48, frame=24, force=False):
    if not force and is_valid_file(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    scene = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.frame_set(frame)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.06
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


def save_img_rgba(arr, out_path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("_tmp_comp", width=w, height=h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def make_side_by_side(left_path, right_path, out_path, force=False):
    if not force and is_valid_file(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    L = load_img_rgba(left_path)
    R = load_img_rgba(right_path)
    h, w, _ = R.shape
    # Center-crop left & right halves to 960x1080 each with a crisp 4px divider
    half = w // 2
    l_crop = L[:, (L.shape[1] - half) // 2 : (L.shape[1] - half) // 2 + half, :]
    r_crop = R[:, (R.shape[1] - half) // 2 : (R.shape[1] - half) // 2 + half, :]
    out = np.zeros((h, w, 4), dtype=np.float32)
    out[:, :half, :] = l_crop
    out[:, half:, :] = r_crop
    out[:, half - 2 : half + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    save_img_rgba(out, out_path)
    print(f"[DONE] Composite: {os.path.basename(out_path)}")


def make_triptych(p1, p2, p3, out_path, force=False):
    if not force and is_valid_file(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    A = load_img_rgba(p1)
    B = load_img_rgba(p2)
    C = load_img_rgba(p3)
    h, pw, _ = A.shape
    out = np.concatenate([A, B, C], axis=1)
    # 4px clean white dividers between the 3 weather presets
    out[:, pw - 2 : pw + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    out[:, 2 * pw - 2 : 2 * pw + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    save_img_rgba(out, out_path)
    print(f"[DONE] Triptych: {os.path.basename(out_path)}")


def render_stills(force=False):
    # Step A: Render exact-camera 2D "Before" pine shot once for honest Before/After comparison
    pine_before = os.path.join(OUT_DIR, "_tmp_2d_pine_before.png")
    if force or not is_valid_file(pine_before):
        bpy.ops.wm.open_mainfile(filepath=BLEND_2D)
        upsert_camera("CAM_2E_PineCloseup", (4.5, 11.5, 16.8), (13.5, 22.0, 16.6), lens=44.0)
        render_still("CAM_2E_PineCloseup", pine_before, 1920, 1080, samples=32, frame=1, force=force)

    # Step B: Open Stage 2E final .blend and render all primary 1920x1080 stills
    bpy.ops.wm.open_mainfile(filepath=BLEND_2E)
    apply_weather_preset("NormalWindSnow")

    shots = [
        ("CAM_2E_PineCloseup",     "Stage2E_Pine_Closeup.png",           64, False),
        ("CAM_2E_IceCloseup",      "Stage2E_Ice_Closeup.png",            64, False),
        ("CAM_2E_SkyAtm",          "Stage2E_Sky_Atmosphere.png",         32, True),
        ("CAM_RefMatch",           "Stage2E_RefMatch_View.png",          36, True),
        ("CAM_2E_SnowCoveredPath", "Stage2E_SnowCoveredPath.png",        64, True),
        ("CAM_2E_SkyfrostNailWide","Stage2E_SkyfrostNail_Wide.png",      36, True),
        ("CAM_2E_SkyfrostNailHero","Stage2E_SkyfrostNail_HeroShot.png",  64, True),
    ]
    for cam_name, fname, spp, use_mb in shots:
        bpy.context.scene.render.use_motion_blur = use_mb
        render_still(cam_name, os.path.join(OUT_DIR, fname), 1920, 1080, samples=spp, frame=24, force=force)
    bpy.context.scene.render.use_motion_blur = True

    # Step C: 3-Way Weather Comparison (LightSnow | NormalWindSnow | StrongWindSnow)
    w_comp = os.path.join(OUT_DIR, "Stage2E_Weather_Comparison.png")
    if force or not is_valid_file(w_comp):
        panels = []
        for preset in ("LightSnow", "NormalWindSnow", "StrongWindSnow"):
            apply_weather_preset(preset)
            p_path = os.path.join(OUT_DIR, f"_tmp_weather_{preset}.png")
            render_still("CAM_2E_SnowCoveredPath", p_path, 640, 1080, samples=32, frame=24, force=force)
            panels.append(p_path)
        apply_weather_preset("NormalWindSnow")
        make_triptych(panels[0], panels[1], panels[2], w_comp, force=True)

    # Step D: Before/After Composites
    make_side_by_side(
        pine_before,
        os.path.join(OUT_DIR, "Stage2E_Pine_Closeup.png"),
        os.path.join(OUT_DIR, "Stage2E_Pine_Before_After.png"),
        force=force,
    )
    ref_2d = os.path.join(DIR_2D, "Stage2D_RefMatch_View.png")
    if os.path.exists(ref_2d):
        make_side_by_side(
            ref_2d,
            os.path.join(OUT_DIR, "Stage2E_RefMatch_View.png"),
            os.path.join(OUT_DIR, "Stage2E_vs_Stage2D_Comparison.png"),
            force=force,
        )

    # Step E: Local-Only Reference Match (NEVER uploaded to GitHub!)
    ref_candidates = [
        r"D:\Projects\SkyfrostNail\references\v6\landmarks\Snow-Covered_Path.png",
        r"D:\Projects\SkyfrostNail\references\v6\distant_views\Dragonspine.png",
    ]
    ref_img = next((p for p in ref_candidates if os.path.exists(p)), None)
    if ref_img:
        local_out = os.path.join(OUT_DIR, "LocalOnly_RefVsStage2E_Match.png")
        if force or not is_valid_file(local_out):
            # Resize reference cleanly to 960x1080 alongside 960x1080 Stage 2E RefMatch
            L = load_img_rgba(ref_img)
            R = load_img_rgba(os.path.join(OUT_DIR, "Stage2E_RefMatch_View.png"))
            h, w, _ = R.shape
            half = w // 2
            # Nearest/bilinear resize of L to (h, half)
            yy = np.linspace(0, L.shape[0] - 1, h).astype(np.int32)
            xx = np.linspace(0, L.shape[1] - 1, half).astype(np.int32)
            L_rs = L[np.ix_(yy, xx)]
            r_crop = R[:, (w - half) // 2 : (w - half) // 2 + half, :]
            out = np.zeros((h, w, 4), dtype=np.float32)
            out[:, :half, :] = L_rs
            out[:, half:, :] = r_crop
            out[:, half - 2 : half + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
            save_img_rgba(out, local_out)
            print(f"[DONE] LocalOnly RefMatch: {os.path.basename(local_out)}")


def render_wind_snow_video(res="720p", samples=6, force=False):
    out_mp4 = os.path.join(OUT_DIR, "Stage2E_WindSnow_Test.mp4")
    if not force and is_valid_file(out_mp4, min_bytes=50000):
        print(f"[SKIP] Exists: {os.path.basename(out_mp4)}")
        return
    bpy.ops.wm.open_mainfile(filepath=BLEND_2E)
    apply_weather_preset("NormalWindSnow")
    scene = bpy.context.scene
    scene.camera = bpy.data.objects.get("CAM_2E_SnowCoveredPath")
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
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
    elif res == "480p":
        scene.render.resolution_x = 854
        scene.render.resolution_y = 480
    else:
        scene.render.resolution_x = 640
        scene.render.resolution_y = 360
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
    print(f"[DONE] Video {os.path.basename(out_mp4)} ({scene.render.resolution_x}x{scene.render.resolution_y} 120f @ {samples}spp) in {time.time() - t0:.1f}s")


def main():
    args = parse_args()
    if args.mode in ("stills", "all"):
        render_stills(force=args.force)
    if args.mode in ("video", "all"):
        render_wind_snow_video(res=args.video_res, samples=args.video_samples, force=args.force)


if __name__ == "__main__":
    main()
