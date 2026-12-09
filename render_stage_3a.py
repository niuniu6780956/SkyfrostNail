"""
Stage 3A Unified Render & Before/After Comparison Pipeline (Resumable)
Outputs 6 public 1920x1080 renders in renders/stage_3a/ + LocalOnly reference match:
  1. Stage3A_Rock_Clay.png
  2. Stage3A_Rock_Material.png
  3. Stage3A_SnowRock_Detail.png
  4. Stage3A_Valley_Prototype.png
  5. Stage3A_Rock_Before_After.png  (2x2: 2F Clay | 3A Clay / 2F Mat | 3A Mat)
  6. Stage3A_Valley_Before_After.png (2F Canyon | 3A Canyon Prototype)
"""
import os
import sys
import time
import argparse
import numpy as np
import bpy

ROOT = r"D:\Projects\SkyfrostNail"
BLEND_3A = os.path.join(ROOT, "dragonspine_high_fidelity_prototype_v3a.blend")
BLEND_2F = os.path.join(ROOT, "dragonspine_final_v2f.blend")
OUT_DIR = os.path.join(ROOT, "renders", "stage_3a")
DIR_2F = os.path.join(ROOT, "renders", "stage_2f")
os.makedirs(OUT_DIR, exist_ok=True)


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--force", action="store_true")
    return p.parse_args(argv)


def is_valid(path, min_bytes=15000):
    return os.path.exists(path) and os.path.getsize(path) >= min_bytes


def configure_clean_cycles(scene, samples=48, res_x=1920, res_y=1080):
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
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.volume_bounces = 0
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.resolution_percentage = 100
    scene.render.use_motion_blur = False
    scene.render.image_settings.media_type = 'IMAGE'
    scene.render.image_settings.file_format = 'PNG'
    # Disable any compositor fog/glare so comparisons are 100% honest raw geometry & materials!
    scene.use_nodes = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -0.10


def render_cam(cam_name, out_path, samples=48, force=False):
    if not force and is_valid(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    scene = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    configure_clean_cycles(scene, samples=samples)
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[DONE] {os.path.basename(out_path)} (1920x1080 @ {samples}spp) in {time.time() - t0:.1f}s")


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
    img = bpy.data.images.new("_tmp_3a_comp", width=w, height=h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def make_side_by_side(left_path, right_path, out_path, force=False):
    if not force and is_valid(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    H, W = 1080, 1920
    hw = W // 2
    L = load_rgba(left_path)
    R = load_rgba(right_path)
    l_crop = L[:, (L.shape[1] - hw) // 2 : (L.shape[1] - hw) // 2 + hw, :] if L.shape[1] >= W else resize_nn(L, H, hw)
    r_crop = R[:, (R.shape[1] - hw) // 2 : (R.shape[1] - hw) // 2 + hw, :]
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[:, :hw, :] = l_crop
    out[:, hw:, :] = r_crop
    out[:, hw - 2 : hw + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    save_rgba(out, out_path)
    print(f"[DONE] Side-by-Side: {os.path.basename(out_path)}")


def make_quad(tl_p, tr_p, bl_p, br_p, out_path, force=False):
    if not force and is_valid(out_path):
        print(f"[SKIP] Exists: {os.path.basename(out_path)}")
        return
    H, W = 1080, 1920
    hh, hw = H // 2, W // 2
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[hh:, :hw, :] = resize_nn(load_rgba(tl_p), hh, hw)
    out[hh:, hw:, :] = resize_nn(load_rgba(tr_p), hh, hw)
    out[:hh, :hw, :] = resize_nn(load_rgba(bl_p), hh, hw)
    out[:hh, hw:, :] = resize_nn(load_rgba(br_p), hh, hw)
    out[:, hw - 2 : hw + 2, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    out[hh - 2 : hh + 2, :, :] = np.array([0.92, 0.96, 1.0, 1.0], dtype=np.float32)
    save_rgba(out, out_path)
    print(f"[DONE] Quad: {os.path.basename(out_path)}")


def make_clay_mat():
    mat = bpy.data.materials.get("MAT_V3A_NeutralClay") or bpy.data.materials.new("MAT_V3A_NeutralClay")
    nt = mat.node_tree
    nt.nodes.clear()
    ao = nt.nodes.new('ShaderNodeAmbientOcclusion')
    ao.samples = 2
    ao.inputs['Distance'].default_value = 3.5
    mix = nt.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    nt.links.new(ao.outputs['AO'], mix.inputs['Factor'])
    mix.inputs['A'].default_value = (0.28, 0.29, 0.31, 1.0)
    mix.inputs['B'].default_value = (0.60, 0.61, 0.63, 1.0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.inputs['Roughness'].default_value = 0.76
    bsdf.inputs['Specular IOR Level'].default_value = 0.25
    nt.links.new(mix.outputs['Result'], bsdf.inputs['Base Color'])
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    return mat


def main():
    args = parse_args()

    # ------------------------------------------------------------------
    # PART A: Render Stage 3A Prototype Shots (Clay, Rock Material, Snow-Rock Detail, Valley Prototype)
    # ------------------------------------------------------------------
    bpy.ops.wm.open_mainfile(filepath=BLEND_3A)
    scene = bpy.context.scene
    vl = bpy.context.view_layer
    clay_mat = make_clay_mat()

    # Helper to toggle isolated rock study (hide right cliff, snow & env assets so hero cliff is 100% unobstructed!)
    def set_rock_study_isolation(isolated=True):
        for cname in ("09_Stage16D_Volumetric_Snow", "12_Stage3A_EnvAssets", "02_Far_Sculpted_Ridges_V3A", "16_Stage2E_SkyfrostNail"):
            col = bpy.data.collections.get(cname)
            if col:
                col.hide_render = isolated
        rc = bpy.data.objects.get("HERO_V3A_RightCliff_Buttress")
        if rc:
            rc.hide_render = isolated

    # 1) Stage3A_Rock_Clay.png (PURE MATTE CLAY — proves geometric quality with ZERO texture/fog!)
    set_rock_study_isolation(True)
    vl.material_override = clay_mat
    render_cam("CAM_3A_RockHero", os.path.join(OUT_DIR, "Stage3A_Rock_Clay.png"), samples=36, force=args.force)

    # 2) Stage3A_Rock_Material.png (EXACT same camera & lighting, Dragonspine PBR rock material!)
    vl.material_override = None
    render_cam("CAM_3A_RockHero", os.path.join(OUT_DIR, "Stage3A_Rock_Material.png"), samples=40, force=args.force)

    # 3) Stage3A_SnowRock_Detail.png (Sculpted rock ledges + new adapted organic volumetric snow!)
    set_rock_study_isolation(False)
    for cname in ("12_Stage3A_EnvAssets", "16_Stage2E_SkyfrostNail"):
        col = bpy.data.collections.get(cname)
        if col:
            col.hide_render = True
    render_cam("CAM_3A_SnowRockDetail", os.path.join(OUT_DIR, "Stage3A_SnowRock_Detail.png"), samples=48, force=args.force)

    # 4) Stage3A_Valley_Prototype.png (Full Snow-Covered Path Canyon Prototype!)
    set_rock_study_isolation(False)
    render_cam("CAM_3A_ValleyPrototype", os.path.join(OUT_DIR, "Stage3A_Valley_Prototype.png"), samples=48, force=args.force)

    # ------------------------------------------------------------------
    # PART B: Render Stage 2F Baseline Left Cliff (Clay & Material) under IDENTICAL Lighting & Zero Fog!
    # ------------------------------------------------------------------
    tmp_2f_clay = os.path.join(OUT_DIR, "_tmp_2f_rock_clay.png")
    tmp_2f_mat = os.path.join(OUT_DIR, "_tmp_2f_rock_mat.png")
    if args.force or not (is_valid(tmp_2f_clay) and is_valid(tmp_2f_mat)):
        bpy.ops.wm.open_mainfile(filepath=BLEND_2F)
        vl2 = bpy.context.view_layer
        clay2 = make_clay_mat()
        # Hide snow & env assets on 2F left cliff so it's an apples-to-apples bare rock comparison!
        for cname in ("09_Stage16D_Volumetric_Snow", "12_Stage2C_EnvAssets", "15_Stage2E_DynamicWeather"):
            col = bpy.data.collections.get(cname)
            if col:
                col.hide_render = True
        vl2.material_override = clay2
        render_cam("CAM_LeftCliff_Closeup", tmp_2f_clay, samples=40, force=args.force)
        vl2.material_override = None
        render_cam("CAM_LeftCliff_Closeup", tmp_2f_mat, samples=40, force=args.force)

    # ------------------------------------------------------------------
    # PART C: Assemble Required Before/After Composites + LocalOnly Reference Match
    # ------------------------------------------------------------------
    make_quad(
        tmp_2f_clay,
        os.path.join(OUT_DIR, "Stage3A_Rock_Clay.png"),
        tmp_2f_mat,
        os.path.join(OUT_DIR, "Stage3A_Rock_Material.png"),
        os.path.join(OUT_DIR, "Stage3A_Rock_Before_After.png"),
        force=args.force,
    )

    v2f_valley = os.path.join(DIR_2F, "Stage2F_SnowCoveredPath.png")
    if os.path.exists(v2f_valley):
        make_side_by_side(
            v2f_valley,
            os.path.join(OUT_DIR, "Stage3A_Valley_Prototype.png"),
            os.path.join(OUT_DIR, "Stage3A_Valley_Before_After.png"),
            force=args.force,
        )

    ref_path = r"D:\Projects\SkyfrostNail\references\v6\landmarks\Snow-Covered_Path.png"
    if os.path.exists(ref_path):
        make_side_by_side(
            ref_path,
            os.path.join(OUT_DIR, "Stage3A_Valley_Prototype.png"),
            os.path.join(OUT_DIR, "LocalOnly_RefVsStage3A_Match.png"),
            force=args.force,
        )


if __name__ == "__main__":
    main()
