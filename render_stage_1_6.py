import bpy
import os

OUT_DIR   = r"D:\Projects\SkyfrostNail\renders\stage_1_6"
V16_BLEND = r"D:\Projects\SkyfrostNail\dragonspine_terrain_blockout_v16.blend"
S15_PANO  = r"D:\Projects\SkyfrostNail\renders\stage_1_5\Prototype_Panorama_1080p.png"
REF_IMG   = r"D:\Projects\SkyfrostNail\references\v6\landmarks\Snow-Covered_Path.png"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=V16_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 22; s.cycles.use_denoising = True
s.render.resolution_x = 1920; s.render.resolution_y = 1080

for cname, fname in [
    ("CAM_V16_Panorama",     "Stage16_Panorama.png"),
    ("CAM_V16_RefMatch",     "Stage16_RefMatch_View.png"),
    ("CAM_V16_FirstPerson",  "Stage16_FirstPerson_165cm.png"),
    ("CAM_V16_Stage15Match", "_tmp_s15match.png"),
]:
    cam = bpy.data.objects.get(cname)
    if cam:
        s.camera = cam
        s.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Saved {fname}")

# Render 960x1080 Side & Overhead orthographic panels and stitch into 1920x1080 Stage16_Side_And_Overhead.png
s.render.resolution_x = 960; s.render.resolution_y = 1080
s.cycles.samples = 18
tmp_side = os.path.join(OUT_DIR, "_tmp_side.png")
tmp_ovh  = os.path.join(OUT_DIR, "_tmp_ovh.png")
s.camera = bpy.data.objects["CAM_V16_Side_Ortho"]
s.render.filepath = tmp_side; bpy.ops.render.render(write_still=True)
s.camera = bpy.data.objects["CAM_V16_Overhead_Ortho"]
s.render.filepath = tmp_ovh;  bpy.ops.render.render(write_still=True)

def stitch_lr(path_l, path_r, out_path, pw, ph):
    im_l = bpy.data.images.load(path_l); im_l.scale(pw, ph)
    im_r = bpy.data.images.load(path_r); im_r.scale(pw, ph)
    ow = pw * 2
    out = bpy.data.images.new("Stitch", width=ow, height=ph, alpha=False)
    buf = [0.0] * (ow * ph * 4)
    for idx, im in enumerate((im_l, im_r)):
        px = list(im.pixels); ox = idx * pw
        for row in range(ph):
            s0 = row * pw * 4
            d0 = (row * ow + ox) * 4
            buf[d0:d0 + pw * 4] = px[s0:s0 + pw * 4]
    out.pixels.foreach_set(buf)
    out.filepath_raw = out_path; out.file_format = 'PNG'; out.save()
    for im in (im_l, im_r, out): bpy.data.images.remove(im)

stitch_lr(tmp_side, tmp_ovh, os.path.join(OUT_DIR, "Stage16_Side_And_Overhead.png"), 960, 1080)
print("Saved Stage16_Side_And_Overhead.png")

# Public-safe Stage 1.5 vs Stage 1.6 Same-Angle Comparison (1920x1080)
tmp_s15m = os.path.join(OUT_DIR, "_tmp_s15match.png")
if os.path.exists(S15_PANO):
    stitch_lr(S15_PANO, tmp_s15m, os.path.join(OUT_DIR, "Stage16_vs_Stage15_Comparison.png"), 960, 540)
    print("Saved Stage16_vs_Stage15_Comparison.png")

# Local-only Official Reference vs Stage 1.6 RefMatch Render (gitignored!)
if os.path.exists(REF_IMG):
    stitch_lr(REF_IMG, os.path.join(OUT_DIR, "Stage16_RefMatch_View.png"),
              os.path.join(OUT_DIR, "LocalOnly_RefVsStage16_Match.png"), 960, 540)
    print("Saved LocalOnly_RefVsStage16_Match.png (local review only)")

for tf in (tmp_side, tmp_ovh, tmp_s15m):
    if os.path.exists(tf):
        os.remove(tf)

print("ALL STAGE 1.6B RENDERS COMPLETE!")
