"""
Stage 3A.1R.1 Fresh Verification Render Suite (All 14 Required 1920x1080 Views):
  1.  Rock_Asset_Lineup_Clay.png
  2.  Rock_Asset_Lineup_Material.png
  3.  Assets_A01_A03_A05_Before_After.png       (3x2 unified clay comparison: 3A.1R left vs 3A.1R.1 right!)
  4.  Asset_A06_Bottom_And_MultiView_Clay.png   (2x2: Front | Oblique / Back | Bottom!)
  5.  Cliff_Assembly_Front_Clay.png
  6.  Cliff_Assembly_Oblique_Clay.png
  7.  Cliff_Assembly_Back_Clay.png
  8.  Cliff_Assembly_Top_Clay.png
  9.  Cliff_Assembly_HumanEye_Clay.png
  10. Cliff_Assembly_Material.png
  11. A02_SnowRock_Closeup_And_Side.png
  12. Stage3A1R_vs_Stage3A1R1_Cliff_Comparison.png (EXACT same camera, lighting & granite material!)
  13. Reusability_Cliff_Front_Clay.png          (54m x 25m independent reusability test — Front Clay!)
  14. Reusability_Cliff_Oblique_Clay.png        (54m x 25m independent reusability test — Oblique Clay!)

STRICT RULES:
  - Always renders freshly from the saved `dragonspine_rock_library_v3a1r1.blend` (ZERO stale reuse!).
  - Records exact `.blend` SHA-256 + UTC timestamp into `render_manifest_v3a1r1.json`.
  - Neutral lighting ONLY: zero fog, bloom, DOF, or snow particles.
"""
import os
import sys
import json
import time
import hashlib
import argparse
from datetime import datetime, timezone
import bpy
import numpy as np
from mathutils import Vector

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r1.blend"))
    p.add_argument("--blend_3a1r", default=os.path.join(REPO_ROOT, "dragonspine_rock_library_v3a1r.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a1r1"))
    p.add_argument("--only_before_after", action="store_true")
    return p.parse_args(argv)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def render_cam(cam_name, out_path, w=1920, h=1080, samples=36):
    scene = bpy.context.scene
    cam = bpy.data.objects.get(cam_name)
    if cam is None:
        raise RuntimeError(f"Camera not found: {cam_name}")
    scene.camera = cam
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = 100
    scene.cycles.samples = samples
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = out_path
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[DONE] {os.path.basename(out_path)} ({w}x{h} @ {samples}spp) in {time.time()-t0:.1f}s")


def load_rgba(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size[0], img.size[1]
    arr = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    bpy.data.images.remove(img)
    return arr


def save_rgba(arr, out_path):
    h, w, _ = arr.shape
    out = bpy.data.images.new("_tmp_save", width=w, height=h, alpha=True)
    out.pixels.foreach_set(arr.ravel())
    out.filepath_raw = out_path
    out.file_format = 'PNG'
    out.save()
    bpy.data.images.remove(out)


def stitch_2x2(p_tl, p_tr, p_bl, p_br, out_path):
    tl, tr, bl, br = load_rgba(p_tl), load_rgba(p_tr), load_rgba(p_bl), load_rgba(p_br)
    top = np.concatenate([tl, tr], axis=1)
    bot = np.concatenate([bl, br], axis=1)
    full = np.concatenate([bot, top], axis=0)  # Blender origin bottom-left
    h, w, _ = full.shape
    full[h // 2 - 2 : h // 2 + 2, :, :] = (0.94, 0.94, 0.96, 1.0)
    full[:, w // 2 - 2 : w // 2 + 2, :] = (0.94, 0.94, 0.96, 1.0)
    save_rgba(full, out_path)
    print(f"[DONE] 2x2 Sheet: {os.path.basename(out_path)}")


def stitch_1x2(p_left, p_right, out_path):
    a, b = load_rgba(p_left), load_rgba(p_right)
    if a.shape[1] == 1920:
        a = a[:, 480:1440, :]
    if b.shape[1] == 1920:
        b = b[:, 480:1440, :]
    full = np.concatenate([a, b], axis=1)
    w = full.shape[1]
    full[:, w // 2 - 2 : w // 2 + 2, :] = (0.94, 0.94, 0.96, 1.0)
    save_rgba(full, out_path)
    print(f"[DONE] 1x2 Sheet: {os.path.basename(out_path)}")


def stitch_3x2(rows_lr, out_path):
    """rows_lr = [(left_row0, right_row0), (left_row1, right_row1), (left_row2, right_row2)] top-to-bottom."""
    row_imgs = []
    for pl, pr in rows_lr:
        row_imgs.append(np.concatenate([load_rgba(pl), load_rgba(pr)], axis=1))
    # Blender image origin is bottom-left, so stack bottom row first
    full = np.concatenate([row_imgs[2], row_imgs[1], row_imgs[0]], axis=0)
    h, w, _ = full.shape
    full[:, w // 2 - 2 : w // 2 + 2, :] = (0.94, 0.94, 0.96, 1.0)
    full[h // 3 - 2 : h // 3 + 2, :, :] = (0.94, 0.94, 0.96, 1.0)
    full[(2 * h) // 3 - 2 : (2 * h) // 3 + 2, :, :] = (0.94, 0.94, 0.96, 1.0)
    save_rgba(full, out_path)
    print(f"[DONE] 3x2 Sheet: {os.path.basename(out_path)}")


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    blend_sha = sha256_file(args.blend)

    bpy.ops.wm.open_mainfile(filepath=args.blend)
    m_clay = bpy.data.materials.get("MAT_V3A1R1_NeutralClay")
    m_rock = bpy.data.materials.get("MAT_V3A1R1_CleanGranite")
    col_lib = bpy.data.collections.get("01_Rock_Asset_Library_V3A1R1")
    col_asm = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    col_reuse = bpy.data.collections.get("05_Reusability_Cliff_Test")
    col_snow = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
    floor_obj = bpy.data.objects.get("FLOOR_Studio_Main")

    def set_rock_mat(mat):
        for col in (col_lib, col_asm, col_reuse):
            if col:
                for o in col.objects:
                    if o.type == 'MESH':
                        o.data.materials.clear()
                        o.data.materials.append(mat)

    rendered = []

    # 3) Save fresh 3A.1R.1 Clay Front views for A01, A03, A05 (960x360 wide rows -> use lens=24 so FULL height fits cleanly!)
    def render_a01_a03_a05_pair_new():
        col_asm.hide_render = True
        col_reuse.hide_render = True
        col_snow.hide_render = True
        col_lib.hide_render = False
        set_rock_mat(m_clay)
        out_map = {}
        for k in ("A01", "A03", "A05"):
            for o in col_lib.objects:
                o.hide_render = not o.name.startswith(f"ROCK_{k}_")
            cam_k = bpy.data.objects.get(f"CAM_{k}_Front")
            orig_lens = cam_k.data.lens
            cam_k.data.lens = 24.0
            tp = os.path.join(args.out_dir, f"_tmp_new_{k}.png")
            render_cam(f"CAM_{k}_Front", tp, 960, 360, samples=24)
            cam_k.data.lens = orig_lens
            out_map[k] = tp
        return out_map

    if args.only_before_after:
        tmp_new_a = render_a01_a03_a05_pair_new()
        bpy.ops.wm.open_mainfile(filepath=args.blend_3a1r)
        m_clay_old = bpy.data.materials.get("MAT_V3A1R_NeutralClay")
        col_lib_old = bpy.data.collections.get("01_Rock_Asset_Library_V3A1R")
        col_asm_old = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
        col_snow_old = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")
        col_asm_old.hide_render = True
        col_snow_old.hide_render = True
        col_lib_old.hide_render = False
        tmp_old_a = {}
        for k in ("A01", "A03", "A05"):
            target_o = None
            for o in col_lib_old.objects:
                is_match = o.name.startswith(f"ROCK_{k}_")
                o.hide_render = not is_match
                if is_match:
                    target_o = o
                    o.data.materials.clear()
                    o.data.materials.append(m_clay_old)
            bb = [target_o.matrix_world @ Vector(c) for c in target_o.bound_box]
            cx = (min(v.x for v in bb) + max(v.x for v in bb)) * 0.5
            cy = (min(v.y for v in bb) + max(v.y for v in bb)) * 0.5
            cz = (min(v.z for v in bb) + max(v.z for v in bb)) * 0.5
            rad = max(max(v.x for v in bb)-min(v.x for v in bb), max(v.y for v in bb)-min(v.y for v in bb), max(v.z for v in bb)-min(v.z for v in bb))
            d = max(12.0, rad * 2.45)
            cam_k = bpy.data.objects.get(f"CAM_{k}_Front")
            cam_k.location = Vector((cx, cy - d, cz + rad * 0.08))
            cam_k.rotation_euler = (Vector((cx, cy, cz)) - cam_k.location).to_track_quat('-Z', 'Y').to_euler()
            cam_k.data.lens = 24.0
            tp = os.path.join(args.out_dir, f"_tmp_old_{k}.png")
            render_cam(f"CAM_{k}_Front", tp, 960, 360, samples=24)
            tmp_old_a[k] = tp
        stitch_3x2(
            [(tmp_old_a["A01"], tmp_new_a["A01"]),
             (tmp_old_a["A03"], tmp_new_a["A03"]),
             (tmp_old_a["A05"], tmp_new_a["A05"])],
            os.path.join(args.out_dir, "Assets_A01_A03_A05_Before_After.png"),
        )
        for k in ("A01", "A03", "A05"):
            for tp in (tmp_old_a[k], tmp_new_a[k]):
                if os.path.exists(tp):
                    os.remove(tp)
        print(f"=== UPDATED Assets_A01_A03_A05_Before_After.png (blend={blend_sha[:12]}) ===")
        return

    # 1 & 2) Lineup Clay & Material
    col_asm.hide_render = True
    col_reuse.hide_render = True
    col_snow.hide_render = True
    col_lib.hide_render = False
    set_rock_mat(m_clay)
    render_cam("CAM_Lineup", os.path.join(args.out_dir, "Rock_Asset_Lineup_Clay.png"), 1920, 1080, samples=32)
    rendered.append("Rock_Asset_Lineup_Clay.png")

    set_rock_mat(m_rock)
    render_cam("CAM_Lineup", os.path.join(args.out_dir, "Rock_Asset_Lineup_Material.png"), 1920, 1080, samples=36)
    rendered.append("Rock_Asset_Lineup_Material.png")

    tmp_new_a = render_a01_a03_a05_pair_new()

    # 4) A06 Repaired Bottom + MultiView Clay Sheet (Front | Oblique / Back | Bottom)
    for o in col_lib.objects:
        o.hide_render = not o.name.startswith("ROCK_A06_")
    a06_ps = []
    for view in ("Front", "Oblique", "Back", "Bottom"):
        # Hide studio floor ONLY for the underside Bottom view so the rock bottoms are 100% unobstructed!
        if floor_obj:
            floor_obj.hide_render = (view == "Bottom")
        tp = os.path.join(args.out_dir, f"_tmp_A06_{view}.png")
        render_cam(f"CAM_A06_{view}", tp, 960, 540, samples=24)
        a06_ps.append(tp)
    if floor_obj:
        floor_obj.hide_render = False
    stitch_2x2(a06_ps[0], a06_ps[1], a06_ps[2], a06_ps[3], os.path.join(args.out_dir, "Asset_A06_Bottom_And_MultiView_Clay.png"))
    rendered.append("Asset_A06_Bottom_And_MultiView_Clay.png")
    for tp in a06_ps:
        if os.path.exists(tp):
            os.remove(tp)

    # 5..9) 30m Cliff Assembly 5 Clay Views (Front, Oblique, Back, Top, HumanEye)
    col_lib.hide_render = True
    col_reuse.hide_render = True
    col_asm.hide_render = False
    col_snow.hide_render = True
    set_rock_mat(m_clay)
    for cname, fname, spp in (
        ("CAM_Cliff_Front",    "Cliff_Assembly_Front_Clay.png",    36),
        ("CAM_Cliff_Oblique",  "Cliff_Assembly_Oblique_Clay.png",  34),
        ("CAM_Cliff_Back",     "Cliff_Assembly_Back_Clay.png",     34),
        ("CAM_Cliff_Top",      "Cliff_Assembly_Top_Clay.png",      34),
        ("CAM_Cliff_HumanEye", "Cliff_Assembly_HumanEye_Clay.png", 36),
    ):
        render_cam(cname, os.path.join(args.out_dir, fname), 1920, 1080, samples=spp)
        rendered.append(fname)

    # 10) 30m Cliff Assembly Unified Material + ASM_09_A02 Snow Ledge!
    set_rock_mat(m_rock)
    col_snow.hide_render = False
    for o in col_snow.objects:
        o.hide_render = (o.name != "SNOW_V3A1R1_ASM_A02_Ledge")
    render_cam("CAM_Cliff_Front", os.path.join(args.out_dir, "Cliff_Assembly_Material.png"), 1920, 1080, samples=40)
    rendered.append("Cliff_Assembly_Material.png")

    # 11) A02 Snow Closeup (Front-Oblique) & Low Side Profile (100% unobstructed on Standalone A02!)
    col_asm.hide_render = True
    col_lib.hide_render = False
    for o in col_lib.objects:
        o.hide_render = not o.name.startswith("ROCK_A02_")
    for o in col_snow.objects:
        o.hide_render = (o.name != "SNOW_V3A1R1_A02_Standalone")
    p_sc = os.path.join(args.out_dir, "_tmp_a02_snow_close.png")
    p_ss = os.path.join(args.out_dir, "_tmp_a02_snow_side.png")
    render_cam("CAM_A02_SnowCloseup", p_sc, 960, 1080, samples=40)
    render_cam("CAM_A02_SnowSide",    p_ss, 960, 1080, samples=40)
    stitch_1x2(p_sc, p_ss, os.path.join(args.out_dir, "A02_SnowRock_Closeup_And_Side.png"))
    rendered.append("A02_SnowRock_Closeup_And_Side.png")
    for tp in (p_sc, p_ss):
        if os.path.exists(tp):
            os.remove(tp)

    # 13 & 14) Independent 54m x 25m Reusability Cliff Test (Front & Oblique Clay!)
    col_lib.hide_render = True
    col_asm.hide_render = True
    col_snow.hide_render = True
    col_reuse.hide_render = False
    set_rock_mat(m_clay)
    render_cam("CAM_Reuse_Front",   os.path.join(args.out_dir, "Reusability_Cliff_Front_Clay.png"),   1920, 1080, samples=36)
    rendered.append("Reusability_Cliff_Front_Clay.png")
    render_cam("CAM_Reuse_Oblique", os.path.join(args.out_dir, "Reusability_Cliff_Oblique_Clay.png"), 1920, 1080, samples=36)
    rendered.append("Reusability_Cliff_Oblique_Clay.png")

    # 3 (left) & 12) Open Stage 3A.1R .blend for EXACT unified-camera/light/material Before shots!
    bpy.ops.wm.open_mainfile(filepath=args.blend_3a1r)
    m_clay_old = bpy.data.materials.get("MAT_V3A1R_NeutralClay")
    m_rock_old = bpy.data.materials.get("MAT_V3A1R_CleanGranite")
    col_lib_old = bpy.data.collections.get("01_Rock_Asset_Library_V3A1R")
    col_asm_old = bpy.data.collections.get("02_Cliff_Assembly_Prototype")
    col_snow_old = bpy.data.collections.get("09_Stage16D_Volumetric_Snow")

    # Render 3A.1R A01, A03, A05 Clay Front shots (exact same neutral clay & distance factor 2.45!)
    col_asm_old.hide_render = True
    col_snow_old.hide_render = True
    col_lib_old.hide_render = False
    tmp_old_a = {}
    for k in ("A01", "A03", "A05"):
        target_o = None
        for o in col_lib_old.objects:
            is_match = o.name.startswith(f"ROCK_{k}_")
            o.hide_render = not is_match
            if is_match:
                target_o = o
                o.data.materials.clear()
                o.data.materials.append(m_clay_old)
        bb = [target_o.matrix_world @ Vector(c) for c in target_o.bound_box]
        cx = (min(v.x for v in bb) + max(v.x for v in bb)) * 0.5
        cy = (min(v.y for v in bb) + max(v.y for v in bb)) * 0.5
        cz = (min(v.z for v in bb) + max(v.z for v in bb)) * 0.5
        rad = max(max(v.x for v in bb)-min(v.x for v in bb), max(v.y for v in bb)-min(v.y for v in bb), max(v.z for v in bb)-min(v.z for v in bb))
        d = max(12.0, rad * 2.45)
        cam_k = bpy.data.objects.get(f"CAM_{k}_Front")
        cam_k.location = Vector((cx, cy - d, cz + rad * 0.08))
        cam_k.rotation_euler = (Vector((cx, cy, cz)) - cam_k.location).to_track_quat('-Z', 'Y').to_euler()
        cam_k.data.lens = 24.0
        tp = os.path.join(args.out_dir, f"_tmp_old_{k}.png")
        render_cam(f"CAM_{k}_Front", tp, 960, 360, samples=24)
        tmp_old_a[k] = tp

    stitch_3x2(
        [(tmp_old_a["A01"], tmp_new_a["A01"]),
         (tmp_old_a["A03"], tmp_new_a["A03"]),
         (tmp_old_a["A05"], tmp_new_a["A05"])],
        os.path.join(args.out_dir, "Assets_A01_A03_A05_Before_After.png"),
    )
    rendered.append("Assets_A01_A03_A05_Before_After.png")
    for k in ("A01", "A03", "A05"):
        for tp in (tmp_old_a[k], tmp_new_a[k]):
            if os.path.exists(tp):
                os.remove(tp)

    # Render 3A.1R Cliff Material at EXACT SAME camera (1.0, -62.0, 14.0) -> (1.0, 1.0, 12.2), lens=32!
    col_lib_old.hide_render = True
    col_asm_old.hide_render = False
    col_snow_old.hide_render = False
    for o in col_snow_old.objects:
        o.hide_render = (o.name != "SNOW_V3A1R_ASM_A02_Ledge")
    for o in col_asm_old.objects:
        if o.type == 'MESH' and m_rock_old:
            o.data.materials.clear()
            o.data.materials.append(m_rock_old)
    p_cliff_old = os.path.join(args.out_dir, "_tmp_cliff_3a1r.png")
    render_cam("CAM_Cliff_Front", p_cliff_old, 1920, 1080, samples=36)

    stitch_1x2(
        p_cliff_old,
        os.path.join(args.out_dir, "Cliff_Assembly_Material.png"),
        os.path.join(args.out_dir, "Stage3A1R_vs_Stage3A1R1_Cliff_Comparison.png"),
    )
    rendered.append("Stage3A1R_vs_Stage3A1R1_Cliff_Comparison.png")
    if os.path.exists(p_cliff_old):
        os.remove(p_cliff_old)

    # Save exact provenance manifest linking every PNG to the final .blend SHA-256
    manifest = {
        "stage": "3A.1R.1",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rendered_files": rendered,
    }
    with open(os.path.join(args.out_dir, "render_manifest_v3a1r1.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.1R.1 RENDER COMPLETE ({len(rendered)} files, blend={blend_sha[:12]}) ===")


if __name__ == "__main__":
    main()
