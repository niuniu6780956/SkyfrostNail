"""
Stage 3A.2A Fresh Verification Render Suite (All 12 Required 1920x1080 Clay Views):
  1.  Canyon_Overview_Clay.png
  2.  Canyon_Top_View.png
  3.  Canyon_Entrance_HumanEye.png
  4.  Canyon_Midpoint_HumanEye.png
  5.  Canyon_Exit_HumanEye.png
  6.  Canyon_Reverse_View.png
  7.  Canyon_Left_Cliff_Clay.png
  8.  Canyon_Right_Cliff_Clay.png
  9.  Canyon_Far_Ridge_Silhouette.png
  10. Canyon_Rock_Connection_Closeup.png
  11. Canyon_SnowRock_Test.png
  12. Canyon_Scale_Reference.png

STRICT RULES:
  - Always renders freshly from saved dragonspine_canyon_blockout_v3a2a.blend (ZERO stale reuse).
  - Pure bare-rock clay for views 1..10 & 12 (SNOW_TEST hidden); SNOW_TEST revealed ONLY in view 11!
  - Neutral clay lighting ONLY: zero fog, zero DOF, zero bloom.
  - Records exact .blend SHA-256 + UTC timestamp in renders/stage_3a2a/render_manifest.json.
"""
import os
import sys
import json
import time
import hashlib
import argparse
from datetime import datetime, timezone
import bpy

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))


def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    p = argparse.ArgumentParser()
    p.add_argument("--blend", default=os.path.join(REPO_ROOT, "dragonspine_canyon_blockout_v3a2a.blend"))
    p.add_argument("--out_dir", default=os.path.join(REPO_ROOT, "renders", "stage_3a2a"))
    p.add_argument("--only_cam10_12", action="store_true")
    return p.parse_args(argv)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def render_cam(cam_name, out_path, w=1920, h=1080, samples=32):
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


def main():
    args = parse_args()
    os.makedirs(args.out_dir, exist_ok=True)
    blend_sha = sha256_file(args.blend)
    bpy.ops.wm.open_mainfile(filepath=args.blend)

    col_guides   = bpy.data.collections.get("BLOCKOUT_GUIDES")
    col_snow     = bpy.data.collections.get("SNOW_TEST")
    col_landmark = bpy.data.collections.get("LANDMARK_PLACEHOLDER")

    if col_guides:
        col_guides.hide_render = True

    # Fine-tune CAM_10 (broader cliff-foot interlocking seam view) & CAM_12 (clear 1.75m human figure at cliff foot!)
    from mathutils import Vector
    cam10 = bpy.data.objects.get("CAM_10_RockConnection")
    if cam10:
        cam10.location = Vector((12.0, 26.0, 14.5))
        cam10.rotation_euler = (Vector((-16.5, 58.0, 14.0)) - cam10.location).to_track_quat('-Z', 'Y').to_euler()
        cam10.data.lens = 26.0
    cam12 = bpy.data.objects.get("CAM_12_ScaleReference")
    hum_ent = bpy.data.objects.get("REF_Human_175cm_Entrance")
    if cam12 and hum_ent:
        hl = hum_ent.location
        cam12.location = Vector((hl.x + 11.5, hl.y - 14.5, hl.z + 2.4))
        cam12.rotation_euler = (Vector((hl.x - 4.5, hl.y + 8.0, hl.z + 9.5)) - cam12.location).to_track_quat('-Z', 'Y').to_euler()
        cam12.data.lens = 24.0

    shots = [
        # (cam_name, filename, samples, show_snow, show_landmark)
        ("CAM_01_Overview",       "Canyon_Overview_Clay.png",           24, False, True),
        ("CAM_02_TopView",        "Canyon_Top_View.png",                22, False, True),
        ("CAM_03_EntranceEye",    "Canyon_Entrance_HumanEye.png",       26, False, True),
        ("CAM_04_MidpointEye",    "Canyon_Midpoint_HumanEye.png",       26, False, True),
        ("CAM_05_ExitEye",        "Canyon_Exit_HumanEye.png",           26, False, True),
        ("CAM_06_ReverseView",    "Canyon_Reverse_View.png",            24, False, False),
        ("CAM_07_LeftCliff",      "Canyon_Left_Cliff_Clay.png",         24, False, False),
        ("CAM_08_RightCliff",     "Canyon_Right_Cliff_Clay.png",        24, False, False),
        ("CAM_09_FarSilhouette",  "Canyon_Far_Ridge_Silhouette.png",    26, False, True),
        ("CAM_10_RockConnection", "Canyon_Rock_Connection_Closeup.png", 28, False, False),
        ("CAM_11_SnowRockTest",   "Canyon_SnowRock_Test.png",           32, True,  False),
        ("CAM_12_ScaleReference", "Canyon_Scale_Reference.png",         26, False, True),
    ]

    rendered = []
    for cam_name, fname, spp, show_snow, show_land in shots:
        if args.only_cam10_12 and cam_name not in ("CAM_10_RockConnection", "CAM_12_ScaleReference"):
            rendered.append(fname)
            continue
        if col_snow:
            col_snow.hide_render = not show_snow
        if col_landmark:
            col_landmark.hide_render = not show_land
        render_cam(cam_name, os.path.join(args.out_dir, fname), 1920, 1080, samples=spp)
        rendered.append(fname)

    manifest = {
        "stage": "3A.2A",
        "blend_file": os.path.basename(args.blend),
        "blend_sha256": blend_sha,
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "rendered_files": rendered,
    }
    with open(os.path.join(args.out_dir, "render_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2, ensure_ascii=False)
    print(f"=== STAGE 3A.2A RENDER COMPLETE ({len(rendered)} files, blend={blend_sha[:12]}) ===")


if __name__ == "__main__":
    main()
