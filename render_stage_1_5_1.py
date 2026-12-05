import bpy
import os

OUT_DIR     = r"D:\Projects\SkyfrostNail\renders\stage_1_5_1"
HERO_BLEND  = r"D:\Projects\SkyfrostNail\dragonspine_hero_rock_library_v1_5_1.blend"
PROTO_BLEND = r"D:\Projects\SkyfrostNail\dragonspine_terrain_prototype_v1_5_1.blend"
REF_IMG     = r"D:\Projects\SkyfrostNail\references\stage_1_5_1\Snow-Covered_Path.png"
S15_DIR     = r"D:\Projects\SkyfrostNail\renders\stage_1_5"
os.makedirs(OUT_DIR, exist_ok=True)

# ==============================================================================
# 1. RENDER HERO_8ROCKS_BARE & HERO_8ROCKS_SNOW (1920x1080)
# ==============================================================================
bpy.ops.wm.open_mainfile(filepath=HERO_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 20; s.cycles.use_denoising = True
s.render.resolution_x = 1920; s.render.resolution_y = 1080
s.camera = bpy.data.objects["CAM_Hero_Showcase"]

col_snow = bpy.data.collections["02_HeroRocks_Snow"]
for o in col_snow.objects: o.hide_render = True
s.render.filepath = os.path.join(OUT_DIR, "Hero_8Rocks_Bare.png")
bpy.ops.render.render(write_still=True)
print("Saved Hero_8Rocks_Bare.png")

for o in col_snow.objects: o.hide_render = False
s.render.filepath = os.path.join(OUT_DIR, "Hero_8Rocks_Snow.png")
bpy.ops.render.render(write_still=True)
print("Saved Hero_8Rocks_Snow.png")

# ==============================================================================
# 2. RENDER ALL 5 CANYON PROTOTYPE VIEWS (1920x1080)
# ==============================================================================
bpy.ops.wm.open_mainfile(filepath=PROTO_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.cycles.samples = 22; s.cycles.use_denoising = True
s.render.resolution_x = 1920; s.render.resolution_y = 1080

for cname, fname in [
    ("CAM_Proto_Panorama",    "Prototype_Panorama.png"),
    ("CAM_Proto_FirstPerson", "Prototype_FirstPerson.png"),
    ("CAM_Proto_Closeup",     "Prototype_Closeup_SnowRock.png"),
    ("CAM_Proto_ThirdPerson", "Prototype_ThirdPerson.png"),
    ("CAM_Proto_Overhead",    "Prototype_Overhead.png"),
]:
    cam = bpy.data.objects.get(cname)
    if cam:
        s.camera = cam
        s.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Saved {fname}")

# ==============================================================================
# 3. STITCH COMPARISON SHEETS (Using exact Blender real pixels — ZERO AI gen!)
# ==============================================================================
def stitch_horizontal(path_l, path_r, out_path, target_w=960, target_h=540):
    im_l = bpy.data.images.load(path_l); im_l.scale(target_w, target_h)
    im_r = bpy.data.images.load(path_r); im_r.scale(target_w, target_h)
    ow, oh = target_w * 2, target_h
    out = bpy.data.images.new("Comp", width=ow, height=oh, alpha=False)
    buf = [0.0] * (ow * oh * 4)
    for idx, im in enumerate((im_l, im_r)):
        px = list(im.pixels); ox = idx * target_w
        for row in range(target_h):
            s0 = row * target_w * 4
            d0 = (row * ow + ox) * 4
            buf[d0:d0 + target_w * 4] = px[s0:s0 + target_w * 4]
    out.pixels.foreach_set(buf)
    out.filepath_raw = out_path; out.file_format = 'PNG'; out.save()
    for im in (im_l, im_r, out): bpy.data.images.remove(im)

# 3A) Public-safe Before (Stage 1.5) vs After (Stage 1.5.1) 2x2 Comparison Sheet (1920x1080)
im_tl = bpy.data.images.load(os.path.join(S15_DIR, "Hero_8Rocks_Snow_1080p.png")); im_tl.scale(960, 540)
im_tr = bpy.data.images.load(os.path.join(OUT_DIR, "Hero_8Rocks_Snow.png"));       im_tr.scale(960, 540)
im_bl = bpy.data.images.load(os.path.join(S15_DIR, "Prototype_Closeup_SnowRock_1080p.png")); im_bl.scale(960, 540)
im_br = bpy.data.images.load(os.path.join(OUT_DIR, "Prototype_Closeup_SnowRock.png"));       im_br.scale(960, 540)
comp = bpy.data.images.new("BeforeAfter", width=1920, height=1080, alpha=False)
buf = [0.0] * (1920 * 1080 * 4)
for im, ox, oy in ((im_bl, 0, 0), (im_br, 960, 0), (im_tl, 0, 540), (im_tr, 960, 540)):
    px = list(im.pixels)
    for row in range(540):
        s0 = row * 960 * 4
        d0 = ((oy + row) * 1920 + ox) * 4
        buf[d0:d0 + 960 * 4] = px[s0:s0 + 960 * 4]
comp.pixels.foreach_set(buf)
comp.filepath_raw = os.path.join(OUT_DIR, "Stage_1_5_vs_1_5_1_BeforeAfter.png")
comp.file_format = 'PNG'; comp.save()
for im in (im_tl, im_tr, im_bl, im_br, comp): bpy.data.images.remove(im)
print("Saved Stage_1_5_vs_1_5_1_BeforeAfter.png")

# 3B) Local-Only Official Reference vs Real Blender Third-Person Render Comparison (1920x540, gitignored!)
if os.path.exists(REF_IMG):
    stitch_horizontal(REF_IMG, os.path.join(OUT_DIR, "Prototype_ThirdPerson.png"),
                      os.path.join(OUT_DIR, "LocalOnly_RefVsRender_SnowCoveredPath.png"), 960, 540)
    print("Saved LocalOnly_RefVsRender_SnowCoveredPath.png (local review only, gitignored)")

print("ALL STAGE 1.5.1 1920x1080 RENDERS COMPLETE!")
