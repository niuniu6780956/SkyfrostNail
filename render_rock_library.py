import bpy
import os
import math
from mathutils import Vector

BLEND_PATH = r"D:\Projects\SkyfrostNail\dragonspine_rock_asset_library.blend"
OUT_DIR    = r"D:\Projects\SkyfrostNail\renders\rock_library"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.use_denoising = True

col_bare = bpy.data.collections["01_Rocks_Bare"]
col_snow = bpy.data.collections["02_Rocks_SnowCaps"]
cam_show = bpy.data.objects["CAM_Showcase_16Rocks"]
cam_tur  = bpy.data.objects["CAM_RockInspect"]

# ==============================================================================
# 1. RENDER UNIFIED 16-ROCK SHOWCASE SHEETS (BARE & SNOW-CAPPED)
# ==============================================================================
s.camera = cam_show
s.cycles.samples = 28
s.render.resolution_x = 1600
s.render.resolution_y = 1100

# 1A) Bare Rock 16-Rock Showcase
for o in col_snow.objects:
    o.hide_render = True
s.render.filepath = os.path.join(OUT_DIR, "Showcase_16Rocks_Bare.png")
bpy.ops.render.render(write_still=True)
print("Saved Showcase_16Rocks_Bare.png")

# 1B) Snow-Capped 16-Rock Showcase
for o in col_snow.objects:
    o.hide_render = False
s.render.filepath = os.path.join(OUT_DIR, "Showcase_16Rocks_Snow.png")
bpy.ops.render.render(write_still=True)
print("Saved Showcase_16Rocks_Snow.png")

# ==============================================================================
# 2. RENDER INDIVIDUAL 3-VIEW TURNAROUND STRIPS (FRONT | SIDE | 45-DEG)
#    FOR EVERY SINGLE ONE OF THE 16 ROCK ASSETS
# ==============================================================================
s.camera = cam_tur
s.cycles.samples = 18
W, H = 480, 480
s.render.resolution_x = W
s.render.resolution_y = H

bare_objs = sorted(list(col_bare.objects), key=lambda o: o.name)
snow_map  = {o.parent: o for o in col_snow.objects if o.parent is not None}

# Hide all rocks initially, then isolate each rock cleanly for crisp studio turnaround
for o in bare_objs:
    o.hide_render = True
for o in col_snow.objects:
    o.hide_render = True

tmp_front = os.path.join(OUT_DIR, "_tmp_f.png")
tmp_side  = os.path.join(OUT_DIR, "_tmp_s.png")
tmp_45    = os.path.join(OUT_DIR, "_tmp_45.png")

for ob in bare_objs:
    rock_id = ob.name.replace("_Bare", "")
    sn = snow_map.get(ob)
    ob.hide_render = False

    # Compute exact bounding center & ortho scale so every rock fills frame cleanly
    bbox = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    min_v = Vector((min(p.x for p in bbox), min(p.y for p in bbox), min(p.z for p in bbox)))
    max_v = Vector((max(p.x for p in bbox), max(p.y for p in bbox), max(p.z for p in bbox)))
    ctr = (min_v + max_v) * 0.5
    max_dim = max(max_v.x - min_v.x, max_v.y - min_v.y, max_v.z - min_v.z)
    cam_tur.data.type = 'ORTHO'
    cam_tur.data.ortho_scale = max(4.2, max_dim * 1.32)

    # View 1: Front Orthographic (Bare Rock)
    if sn: sn.hide_render = True
    cam_tur.location = ctr + Vector((0.0, -22.0, 0.2))
    cam_tur.rotation_euler = (ctr - cam_tur.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = tmp_front
    bpy.ops.render.render(write_still=True)

    # View 2: Side Orthographic (Bare Rock)
    cam_tur.location = ctr + Vector((22.0, 0.0, 0.2))
    cam_tur.rotation_euler = (ctr - cam_tur.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = tmp_side
    bpy.ops.render.render(write_still=True)

    # View 3: 45-Deg Elevated Three-Quarter (Snow-Capped Version!)
    if sn: sn.hide_render = False
    cam_tur.location = ctr + Vector((-15.5, -15.5, 11.5))
    cam_tur.rotation_euler = (ctr - cam_tur.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = tmp_45
    bpy.ops.render.render(write_still=True)

    # Stitch into clean 3-panel horizontal sheet: [ Front (Bare) | Side (Bare) | 45-Deg (Snow) ]
    im_f  = bpy.data.images.load(tmp_front)
    im_s  = bpy.data.images.load(tmp_side)
    im_45 = bpy.data.images.load(tmp_45)
    out_w = W * 3
    strip = bpy.data.images.new(rock_id + "_3View", width=out_w, height=H, alpha=False)
    buf = [0.0] * (out_w * H * 4)
    for idx_i, im in enumerate((im_f, im_s, im_45)):
        px = list(im.pixels)
        ox = idx_i * W
        for row in range(H):
            s0 = row * W * 4
            d0 = (row * out_w + ox) * 4
            buf[d0:d0 + W * 4] = px[s0:s0 + W * 4]
    strip.pixels.foreach_set(buf)
    out_path = os.path.join(OUT_DIR, f"{rock_id}_3View.png")
    strip.filepath_raw = out_path
    strip.file_format = 'PNG'
    strip.save()

    for im in (im_f, im_s, im_45, strip):
        bpy.data.images.remove(im)

    ob.hide_render = True
    if sn: sn.hide_render = True
    print(f"Saved {rock_id}_3View.png")

for tf in (tmp_front, tmp_side, tmp_45):
    if os.path.exists(tf):
        os.remove(tf)

print("ALL 16 ROCK 3-VIEW SHEETS & 2 SHOWCASE SHEETS COMPLETE!")
