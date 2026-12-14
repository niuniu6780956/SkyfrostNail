"""
Stage 3A.1 Snow Physics Audit + 7 Neutral Studio Renders
Outputs in D:\\Projects\\SkyfrostNail\\renders\\stage_3a1\\:
  1. Rock_Asset_Lineup_Clay.png
  2. Rock_Asset_Lineup_Material.png
  3. Hero_Rock_MultiView.png       (2x3: A01 Front|Side|3/4 + A03 Front|Side|3/4)
  4. Cliff_Assembly_Clay.png
  5. Cliff_Assembly_Material.png
  6. SnowRock_Closeup.png
  7. Stage3A_vs_Stage3A1_Comparison.png
  + snow_physics_audit_v3a1.json   (via unmodified verify_snow_physics.verify_snow_object)
"""
import os
import sys
import json
import time
import argparse
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
BLEND_3A1 = os.path.join(ROOT, "dragonspine_rock_library_v3a1.blend")
OUT_DIR = os.path.join(ROOT, "renders", "stage_3a1")
DIR_3A = os.path.join(ROOT, "renders", "stage_3a")
os.makedirs(OUT_DIR, exist_ok=True)

if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
import verify_snow_physics as vsp


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--force", action="store_true")
    return p.parse_args(argv)


def is_valid(path, min_bytes=12000):
    return os.path.exists(path) and os.path.getsize(path) >= min_bytes


def run_snow_physics_audit():
    col_asm = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    snow_obj = bpy.data.objects.get("SNOW_V3A1_LedgeTest")
    sup_entries = []
    if col_asm:
        for o in sorted(col_asm.objects, key=lambda x: x.name):
            if o.type == 'MESH':
                bvh, aabb = vsp.build_world_bvh(o)
                sup_entries.append((o.name, bvh, aabb, False))
    res = vsp.verify_snow_object(snow_obj, sup_entries)
    payload = {
        "engine": "unmodified verify_snow_physics.verify_snow_object",
        "blend_file": os.path.basename(bpy.data.filepath),
        "result": res,
    }
    out_j = os.path.join(OUT_DIR, "snow_physics_audit_v3a1.json")
    with open(out_j, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    print(f"=== V3A.1 SNOW PHYSICS AUDIT ===")
    print(f"  {snow_obj.name}: {res['status']} reasons={res['failure_reasons']} samples={res['total_sample_count']} maxGap={res['max_hover_gap_m']}m floatArea={res['floating_area_ratio']*100:.1f}% regions={res['contiguous_floating_region_count']}")
    return res


def render_cam(cam_name, out_path, res_x=1920, res_y=1080, samples=40, force=False):
    if not force and is_valid(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    scene = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.05
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    scene.cycles.max_bounces = 4
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    scene.render.image_settings.media_type = 'IMAGE'
    scene.render.image_settings.file_format = 'PNG'
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.10
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[DONE] {os.path.basename(out_path)} ({res_x}x{res_y} @ {samples}spp) in {time.time() - t0:.1f}s")


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))


def resize_nn(arr, th, tw):
    yy = np.linspace(0, arr.shape[0] - 1, th).astype(np.int32)
    xx = np.linspace(0, arr.shape[1] - 1, tw).astype(np.int32)
    return arr[np.ix_(yy, xx)]


def save_rgba(arr, out_path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("_tmp_3a1", width=w, height=h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def main():
    args = parse_args()
    bpy.ops.wm.open_mainfile(filepath=BLEND_3A1)
    run_snow_physics_audit()

    vl = bpy.context.view_layer
    m_clay = bpy.data.materials.get("MAT_V3A1_NeutralClay")
    m_rock = bpy.data.materials.get("MAT_V3A1_CleanGranite")
    col_lib = bpy.data.collections.get("01_Rock_Asset_Library_V3A1")
    col_asm = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")

    def set_rock_materials(mat):
        for col in (col_lib, col_asm):
            if col:
                for o in col.objects:
                    if o.type == 'MESH':
                        o.data.materials.clear()
                        o.data.materials.append(mat)

    # 1) Rock_Asset_Lineup_Clay.png (hide Cliff Assembly & Snow so Lineup Stage is 100% clean!)
    if col_asm:
        col_asm.hide_render = True
    if col_snow:
        col_snow.hide_render = True
    set_rock_materials(m_clay)
    render_cam("CAM_Lineup", os.path.join(OUT_DIR, "Rock_Asset_Lineup_Clay.png"), 1920, 1080, samples=36, force=args.force)

    # 2) Rock_Asset_Lineup_Material.png
    set_rock_materials(m_rock)
    render_cam("CAM_Lineup", os.path.join(OUT_DIR, "Rock_Asset_Lineup_Material.png"), 1920, 1080, samples=40, force=args.force)

    # 3) Hero_Rock_MultiView.png (2x3: A01 Front|Side|Oblique + A03 Front|Side|Oblique, isolated in Neutral Clay!)
    mv_out = os.path.join(OUT_DIR, "Hero_Rock_MultiView.png")
    if args.force or not is_valid(mv_out):
        set_rock_materials(m_clay)
        panels = []
        for target_name, cams in (
            ("ROCK_A01_TiltedFaultWall", ("CAM_A01_Front", "CAM_A01_Side", "CAM_A01_Oblique")),
            ("ROCK_A03_JaggedRidgePeak", ("CAM_A03_Front", "CAM_A03_Side", "CAM_A03_Oblique")),
        ):
            for o in col_lib.objects:
                o.hide_render = (o.name != target_name)
            for cname in cams:
                p = os.path.join(OUT_DIR, f"_tmp_{cname}.png")
                render_cam(cname, p, 640, 540, samples=28, force=args.force)
                panels.append(p)
        for o in col_lib.objects:
            o.hide_render = False
        out = np.zeros((1080, 1920, 4), dtype=np.float32)
        for i in range(3):
            out[540:, i * 640 : (i + 1) * 640, :] = load_rgba(panels[i])
            out[:540, i * 640 : (i + 1) * 640, :] = load_rgba(panels[3 + i])
        out[538:542, :, :] = np.array([0.88, 0.90, 0.92, 1.0], dtype=np.float32)
        out[:, 638:642, :] = np.array([0.88, 0.90, 0.92, 1.0], dtype=np.float32)
        out[:, 1278:1282, :] = np.array([0.88, 0.90, 0.92, 1.0], dtype=np.float32)
        save_rgba(out, mv_out)
        print(f"[DONE] MultiView: {os.path.basename(mv_out)}")

    # 4) Cliff_Assembly_Clay.png (show Cliff Assembly, hide Lineup & Snow so 100% of bare rock assembly is judged!)
    if col_asm:
        col_asm.hide_render = False
    if col_lib:
        col_lib.hide_render = True
    set_rock_materials(m_clay)
    if col_snow:
        col_snow.hide_render = True
    render_cam("CAM_CliffAssembly", os.path.join(OUT_DIR, "Cliff_Assembly_Clay.png"), 1920, 1080, samples=44, force=args.force)

    # 5) Cliff_Assembly_Material.png (Clean Granite + Smooth Snow Ledge!)
    set_rock_materials(m_rock)
    if col_snow:
        col_snow.hide_render = False
    render_cam("CAM_CliffAssembly", os.path.join(OUT_DIR, "Cliff_Assembly_Material.png"), 1920, 1080, samples=48, force=args.force)

    # 6) SnowRock_Closeup.png (High-clarity closeup of smooth contoured volumetric snow on A02 rock ledge!)
    render_cam("CAM_SnowRockCloseup", os.path.join(OUT_DIR, "SnowRock_Closeup.png"), 1920, 1080, samples=56, force=args.force)

    # 7) Stage3A_vs_Stage3A1_Comparison.png (Side-by-side Clay: Stage 3A rounded voxel blocks vs Stage 3A.1 fractured granite!)
    p_3a = os.path.join(DIR_3A, "Stage3A_Rock_Clay.png")
    p_3a1 = os.path.join(OUT_DIR, "Cliff_Assembly_Clay.png")
    comp_out = os.path.join(OUT_DIR, "Stage3A_vs_Stage3A1_Comparison.png")
    if os.path.exists(p_3a) and os.path.exists(p_3a1) and (args.force or not is_valid(comp_out)):
        L = load_rgba(p_3a)
        R = load_rgba(p_3a1)
        out = np.zeros((1080, 1920, 4), dtype=np.float32)
        out[:, :960, :] = L[:, 480:1440, :]
        out[:, 960:, :] = R[:, 480:1440, :]
        out[:, 958:962, :] = np.array([0.92, 0.94, 0.96, 1.0], dtype=np.float32)
        save_rgba(out, comp_out)
        print(f"[DONE] Comparison: {os.path.basename(comp_out)}")


if __name__ == "__main__":
    main()
