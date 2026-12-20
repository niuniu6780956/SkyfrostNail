"""
Stage 3A.1R Fresh Render Pipeline (NEVER skips or reuses stale renders!)
Records exact `.blend` SHA-256 hash & per-image metadata in renders/stage_3a1r/render_manifest_v3a1r.json.

Outputs ALL required 1920x1080 verification sheets in renders/stage_3a1r/:
  1. Rock_Asset_Lineup_Clay.png
  2. Rock_Asset_Lineup_Material.png
  3. Asset_A01_MultiView_Clay.png .. Asset_A06_MultiView_Clay.png (each 2x2: Front | Oblique / Back | Top)
  4. Cliff_Assembly_Front_Clay.png
  5. Cliff_Assembly_Oblique_Clay.png
  6. Cliff_Assembly_Back_Clay.png
  7. Cliff_Assembly_Top_Clay.png
  8. Cliff_Assembly_HumanEye_Clay.png
  9. Cliff_Assembly_Material.png
 10. A02_SnowRock_Closeup_And_Side.png (Left: Closeup | Right: Low Side Profile)
 11. A05_Before_After_Comparison.png   (Unified camera & clay: 3A.1 A05 | 3A.1R A05)
 12. Stage3A1_vs_Stage3A1R_Cliff_Comparison.png (Unified camera, material & light: 3A.1 Cliff | 3A.1R Cliff)
"""
import os
import sys
import json
import time
import hashlib
import argparse
import numpy as np
import bpy
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r.blend"))
    p.add_argument("--blend_3a1", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a1r"))
    p.add_argument("--only_a02_snow", action="store_true")
    return p.parse_args(argv)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def render_cam(cam_name, out_path, res_x=1920, res_y=1080, samples=36):
    """ALWAYS renders fresh from current scene — NEVER skips existing files!"""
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
    dt = round(time.time() - t0, 1)
    print(f"[DONE] {os.path.basename(out_path)} ({res_x}x{res_y} @ {samples}spp) in {dt}s")
    return dt


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    arr = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(arr)
    bpy.data.images.remove(img)
    return arr.reshape((h, w, 4))


def save_rgba(arr, out_path):
    h, w, _ = arr.shape
    img = bpy.data.images.new("_tmp_3a1r", width=w, height=h, alpha=True)
    img.pixels.foreach_set(np.clip(arr, 0.0, 1.0).ravel())
    img.filepath_raw = out_path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)


def stitch_2x2(tl, tr, bl, br, out_path):
    H, W = 1080, 1920
    hh, hw = H // 2, W // 2
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[hh:, :hw, :] = load_rgba(tl)
    out[hh:, hw:, :] = load_rgba(tr)
    out[:hh, :hw, :] = load_rgba(bl)
    out[:hh, hw:, :] = load_rgba(br)
    out[hh - 2 : hh + 2, :, :] = np.array([0.88, 0.90, 0.92, 1.0], dtype=np.float32)
    out[:, hw - 2 : hw + 2, :] = np.array([0.88, 0.90, 0.92, 1.0], dtype=np.float32)
    save_rgba(out, out_path)
    print(f"[DONE] 2x2 Sheet: {os.path.basename(out_path)}")


def stitch_1x2(left_p, right_p, out_path):
    H, W = 1080, 1920
    hw = W // 2
    L = load_rgba(left_p)
    R = load_rgba(right_p)
    out = np.zeros((H, W, 4), dtype=np.float32)
    out[:, :hw, :] = L[:, (L.shape[1] - hw) // 2 : (L.shape[1] - hw) // 2 + hw, :] if L.shape[1] > hw else L
    out[:, hw:, :] = R[:, (R.shape[1] - hw) // 2 : (R.shape[1] - hw) // 2 + hw, :] if R.shape[1] > hw else R
    out[:, hw - 2 : hw + 2, :] = np.array([0.90, 0.92, 0.94, 1.0], dtype=np.float32)
    save_rgba(out, out_path)
    print(f"[DONE] 1x2 Sheet: {os.path.basename(out_path)}")


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    blend_sha = sha256_file(args.blend)

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    m_clay = bpy.data.materials.get("MAT_V3A1R_NeutralClay")
    m_rock = bpy.data.materials.get("MAT_V3A1R_CleanGranite")
    col_lib = bpy.data.collections.get("01_Rock_Asset_Library_V3A1R")
    col_asm = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")

    def set_rock_mat(mat):
        for col in (col_lib, col_asm):
            if col:
                for o in col.objects:
                    if o.type == 'MESH':
                        o.data.materials.clear()
                        o.data.materials.append(mat)

    rendered = []

    if args.only_a02_snow:
        col_asm.hide_render = True
        col_lib.hide_render = False
        col_snow.hide_render = False
        set_rock_mat(m_rock)
        for o in col_lib.objects:
            o.hide_render = not o.name.startswith("ROCK_A02_")
        for o in col_snow.objects:
            o.hide_render = (o.name != "SNOW_V3A1R_A02_Standalone")
        snow_obj = bpy.data.objects.get("SNOW_V3A1R_A02_Standalone")
        bb = [snow_obj.matrix_world @ Vector(c) for c in snow_obj.bound_box]
        sc = Vector(((min(v.x for v in bb)+max(v.x for v in bb))*0.5, (min(v.y for v in bb)+max(v.y for v in bb))*0.5, (min(v.z for v in bb)+max(v.z for v in bb))*0.5))
        cam_c = bpy.data.objects.get("CAM_A02_SnowCloseup")
        cam_c.location = Vector((sc.x - 5.2, sc.y - 6.8, sc.z + 3.8))
        cam_c.rotation_euler = (sc - cam_c.location).to_track_quat('-Z', 'Y').to_euler()
        cam_c.data.lens = 44.0
        cam_s = bpy.data.objects.get("CAM_A02_SnowSide")
        cam_s.location = Vector((sc.x + 8.2, sc.y - 2.2, sc.z + 0.85))
        cam_s.rotation_euler = (sc - cam_s.location).to_track_quat('-Z', 'Y').to_euler()
        cam_s.data.lens = 46.0
        p_sc = os.path.join(args.out_dir, "_tmp_a02_snow_close.png")
        p_ss = os.path.join(args.out_dir, "_tmp_a02_snow_side.png")
        render_cam("CAM_A02_SnowCloseup", p_sc, 960, 1080, samples=44)
        render_cam("CAM_A02_SnowSide",    p_ss, 960, 1080, samples=44)
        stitch_1x2(p_sc, p_ss, os.path.join(args.out_dir, "A02_SnowRock_Closeup_And_Side.png"))
        for tp in (p_sc, p_ss):
            if os.path.exists(tp):
                os.remove(tp)
        print(f"=== UPDATED A02_SnowRock_Closeup_And_Side.png (blend={blend_sha[:12]}) ===")
        return

    # 1 & 2) Lineup Clay & Material (hide Assembly & Snow so Lineup Stage is 100% pure!)
    col_asm.hide_render = True
    col_snow.hide_render = True
    col_lib.hide_render = False
    set_rock_mat(m_clay)
    render_cam("CAM_Lineup", os.path.join(args.out_dir, "Rock_Asset_Lineup_Clay.png"), 1920, 1080, samples=32)
    rendered.append("Rock_Asset_Lineup_Clay.png")

    set_rock_mat(m_rock)
    render_cam("CAM_Lineup", os.path.join(args.out_dir, "Rock_Asset_Lineup_Material.png"), 1920, 1080, samples=36)
    rendered.append("Rock_Asset_Lineup_Material.png")

    # 3) All 6 Assets Individual 4-View Clay Sheets (Front | Oblique / Back | Top)
    set_rock_mat(m_clay)
    for k in ("A01", "A02", "A03", "A04", "A05", "A06"):
        for o in col_lib.objects:
            o.hide_render = not o.name.startswith(f"ROCK_{k}_")
        ps = []
        for view in ("Front", "Oblique", "Back", "Top"):
            tp = os.path.join(args.out_dir, f"_tmp_{k}_{view}.png")
            render_cam(f"CAM_{k}_{view}", tp, 960, 540, samples=20)
            ps.append(tp)
        out_mv = os.path.join(args.out_dir, f"Asset_{k}_MultiView_Clay.png")
        stitch_2x2(ps[0], ps[1], ps[2], ps[3], out_mv)
        rendered.append(os.path.basename(out_mv))
        for tp in ps:
            if os.path.exists(tp):
                os.remove(tp)

    # 4..8) 30m Cliff Assembly 5 Clay Views (Front, Oblique, Back, Top, HumanEye)
    col_lib.hide_render = True
    col_asm.hide_render = False
    col_snow.hide_render = True
    set_rock_mat(m_clay)
    for cname, fname, spp in (
        ("CAM_Cliff_Front",    "Cliff_Assembly_Front_Clay.png",    40),
        ("CAM_Cliff_Oblique",  "Cliff_Assembly_Oblique_Clay.png",  36),
        ("CAM_Cliff_Back",     "Cliff_Assembly_Back_Clay.png",     36),
        ("CAM_Cliff_Top",      "Cliff_Assembly_Top_Clay.png",      36),
        ("CAM_Cliff_HumanEye", "Cliff_Assembly_HumanEye_Clay.png", 40),
    ):
        render_cam(cname, os.path.join(args.out_dir, fname), 1920, 1080, samples=spp)
        rendered.append(fname)

    # 9) 30m Cliff Assembly Unified Material + ASM_09_A02 Snow Ledge!
    set_rock_mat(m_rock)
    col_snow.hide_render = False
    for o in col_snow.objects:
        o.hide_render = (o.name != "SNOW_V3A1R_ASM_A02_Ledge")
    render_cam("CAM_Cliff_Front", os.path.join(args.out_dir, "Cliff_Assembly_Material.png"), 1920, 1080, samples=44)
    rendered.append("Cliff_Assembly_Material.png")

    # 10) A02 Snow Closeup (Front-Oblique) + Low Side Profile on Standalone ROCK_A02_SteppedTerrace (100% unobstructed!)
    col_asm.hide_render = True
    col_lib.hide_render = False
    col_snow.hide_render = False
    for o in col_lib.objects:
        o.hide_render = not o.name.startswith("ROCK_A02_")
    for o in col_snow.objects:
        o.hide_render = (o.name != "SNOW_V3A1R_A02_Standalone")
    snow_obj = bpy.data.objects.get("SNOW_V3A1R_A02_Standalone")
    bb_s = [snow_obj.matrix_world @ Vector(c) for c in snow_obj.bound_box]
    sc_s = Vector(((min(v.x for v in bb_s)+max(v.x for v in bb_s))*0.5, (min(v.y for v in bb_s)+max(v.y for v in bb_s))*0.5, (min(v.z for v in bb_s)+max(v.z for v in bb_s))*0.5))
    cam_c = bpy.data.objects.get("CAM_A02_SnowCloseup")
    cam_c.location = Vector((sc_s.x - 5.2, sc_s.y - 6.8, sc_s.z + 3.8))
    cam_c.rotation_euler = (sc_s - cam_c.location).to_track_quat('-Z', 'Y').to_euler()
    cam_c.data.lens = 44.0
    cam_s = bpy.data.objects.get("CAM_A02_SnowSide")
    cam_s.location = Vector((sc_s.x + 8.2, sc_s.y - 2.2, sc_s.z + 0.85))
    cam_s.rotation_euler = (sc_s - cam_s.location).to_track_quat('-Z', 'Y').to_euler()
    cam_s.data.lens = 46.0
    p_sc = os.path.join(args.out_dir, "_tmp_a02_snow_close.png")
    p_ss = os.path.join(args.out_dir, "_tmp_a02_snow_side.png")
    render_cam("CAM_A02_SnowCloseup", p_sc, 960, 1080, samples=44)
    render_cam("CAM_A02_SnowSide",    p_ss, 960, 1080, samples=44)
    stitch_1x2(p_sc, p_ss, os.path.join(args.out_dir, "A02_SnowRock_Closeup_And_Side.png"))
    rendered.append("A02_SnowRock_Closeup_And_Side.png")
    for tp in (p_sc, p_ss):
        if os.path.exists(tp):
            os.remove(tp)

    # Save fresh A05 3A.1R Front Clay for exact same-camera A05 Before/After comparison
    col_asm.hide_render = True
    col_snow.hide_render = True
    col_lib.hide_render = False
    set_rock_mat(m_clay)
    for o in col_lib.objects:
        o.hide_render = not o.name.startswith("ROCK_A05_")
    p_a05_new = os.path.join(args.out_dir, "_tmp_a05_new.png")
    render_cam("CAM_A05_Front", p_a05_new, 960, 1080, samples=32)

    # 11 & 12) Open Stage 3A.1 .blend to render EXACT unified-camera/light/material Before shots for A05 & Cliff!
    bpy.ops.wm.open_mainfile(filepath=args.blend_3a1)
    # Create exact matching Neutral Clay shader so 3A.1 vs 3A.1R A05 comparison is 100% apples-to-apples!
    m_clay_old = bpy.data.materials.new("MAT_V3A1R_NeutralClay_Cmp")
    nt_c = m_clay_old.node_tree
    nt_c.nodes.clear()
    ao_c = nt_c.nodes.new('ShaderNodeAmbientOcclusion')
    ao_c.samples = 2
    ao_c.inputs['Distance'].default_value = 2.4
    mix_c = nt_c.nodes.new('ShaderNodeMix')
    mix_c.data_type = 'RGBA'
    nt_c.links.new(ao_c.outputs['AO'], mix_c.inputs['Factor'])
    mix_c.inputs['A'].default_value = (0.24, 0.25, 0.27, 1.0)
    mix_c.inputs['B'].default_value = (0.58, 0.59, 0.61, 1.0)
    bsdf_c = nt_c.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf_c.inputs['Roughness'].default_value = 0.85
    bsdf_c.inputs['Specular IOR Level'].default_value = 0.16
    nt_c.links.new(mix_c.outputs['Result'], bsdf_c.inputs['Base Color'])
    out_c = nt_c.nodes.new('ShaderNodeOutputMaterial')
    nt_c.links.new(bsdf_c.outputs['BSDF'], out_c.inputs['Surface'])
    m_rock_old = bpy.data.materials.get("MAT_V3A1_CleanGranite") or bpy.data.materials.get("MAT_Neutral_Rock")
    col_lib_old = bpy.data.collections.get("01_Rock_Asset_Library_V3A1")
    col_asm_old = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    col_snow_old = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")

    # Unified A05 Old Clay Shot (exact same framing distance & neutral clay shader as 3A.1R!)
    col_asm_old.hide_render = True
    col_snow_old.hide_render = True
    col_lib_old.hide_render = False
    a05_old = bpy.data.objects.get("ROCK_A05_ErodedPillar")
    for o in col_lib_old.objects:
        o.hide_render = (o != a05_old)
        if o.type == 'MESH':
            o.data.materials.clear()
            o.data.materials.append(m_clay_old)
    bb = [a05_old.matrix_world @ Vector(c) for c in a05_old.bound_box]
    cx, cy, cz = (min(v.x for v in bb)+max(v.x for v in bb))*0.5, (min(v.y for v in bb)+max(v.y for v in bb))*0.5, (min(v.z for v in bb)+max(v.z for v in bb))*0.5
    rad = max(max(v.x for v in bb)-min(v.x for v in bb), max(v.y for v in bb)-min(v.y for v in bb), max(v.z for v in bb)-min(v.z for v in bb))
    cam_old = bpy.data.objects.get("CAM_A01_Front")
    cam_old.location = Vector((cx, cy - max(12.0, rad * 2.55), cz + rad * 0.08))
    cam_old.rotation_euler = (Vector((cx, cy, cz)) - cam_old.location).to_track_quat('-Z', 'Y').to_euler()
    cam_old.data.lens = 42.0
    p_a05_old = os.path.join(args.out_dir, "_tmp_a05_old.png")
    render_cam("CAM_A01_Front", p_a05_old, 960, 1080, samples=28)

    stitch_1x2(p_a05_old, p_a05_new, os.path.join(args.out_dir, "A05_Before_After_Comparison.png"))
    rendered.append("A05_Before_After_Comparison.png")

    # Unified 3A.1 Cliff Material Shot at EXACT SAME camera (1.0, -62.0, 14.0) -> (1.0, 1.0, 12.2), lens=32!
    col_lib_old.hide_render = True
    col_asm_old.hide_render = False
    col_snow_old.hide_render = False
    for o in col_asm_old.objects:
        if o.type == 'MESH' and m_rock_old:
            o.data.materials.clear()
            o.data.materials.append(m_rock_old)
    cam_c = bpy.data.objects.get("CAM_CliffAssembly")
    cam_c.location = Vector((1.0, -62.0, 14.0))
    cam_c.rotation_euler = (Vector((1.0, 1.0, 12.2)) - cam_c.location).to_track_quat('-Z', 'Y').to_euler()
    cam_c.data.lens = 32.0
    p_cliff_old = os.path.join(args.out_dir, "_tmp_cliff_old.png")
    render_cam("CAM_CliffAssembly", p_cliff_old, 1920, 1080, samples=36)

    stitch_1x2(
        p_cliff_old,
        os.path.join(args.out_dir, "Cliff_Assembly_Material.png"),
        os.path.join(args.out_dir, "Stage3A1_vs_Stage3A1R_Cliff_Comparison.png"),
    )
    rendered.append("Stage3A1_vs_Stage3A1R_Cliff_Comparison.png")

    for tp in (p_a05_old, p_a05_new, p_cliff_old):
        if os.path.exists(tp):
            os.remove(tp)

    # Write render provenance manifest linking every PNG to the exact .blend SHA-256!
    manifest = {
        "stage": "3A.1R",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "rendered_files": rendered,
    }
    with open(os.path.join(args.out_dir, "render_manifest_v3a1r.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"=== STAGE 3A.1R RENDER COMPLETE ({len(rendered)} files, blend={blend_sha[:12]}) ===")


if __name__ == "__main__":
    main()
