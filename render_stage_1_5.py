import bpy
import os
from mathutils import Vector

OUT_DIR    = r"D:\Projects\SkyfrostNail\renders\stage_1_5"
HERO_BLEND = r"D:\Projects\SkyfrostNail\dragonspine_hero_rock_library.blend"
PROTO_BLEND= r"D:\Projects\SkyfrostNail\dragonspine_terrain_prototype.blend"
os.makedirs(OUT_DIR, exist_ok=True)

# ==============================================================================
# PART 1: RENDER 8 HERO ROCKS SHOWCASE (BARE + SNOW) & 8 INDIVIDUAL 3-VIEW SHEETS
#         ALL OUTPUTS AT 1920x1080!
# ==============================================================================
bpy.ops.wm.open_mainfile(filepath=HERO_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.use_denoising = True

col_bare = bpy.data.collections["01_HeroRocks_Bare"]
col_snow = bpy.data.collections["02_HeroRocks_Snow"]
cam_show = bpy.data.objects["CAM_Hero_Showcase"]
cam_tur  = bpy.data.objects["CAM_Hero_Inspect"]

# Frame all 8 hero rocks generously inside 1920x1080
cam_show.location = (0.0, -64.0, 38.0)
cam_show.rotation_euler = (Vector((0.0, -1.0, 4.2)) - cam_show.location).to_track_quat('-Z', 'Y').to_euler()
cam_show.data.lens = 38.0

s.camera = cam_show
s.cycles.samples = 18
s.render.resolution_x = 1920
s.render.resolution_y = 1080

# 1A) 8 Hero Rocks Bare Showcase (1920x1080)
for o in col_snow.objects:
    o.hide_render = True
s.render.filepath = os.path.join(OUT_DIR, "Hero_8Rocks_Bare_1080p.png")
bpy.ops.render.render(write_still=True)
print("Saved Hero_8Rocks_Bare_1080p.png")

# 1B) 8 Hero Rocks Volumetric Snow Showcase (1920x1080)
for o in col_snow.objects:
    o.hide_render = False
s.render.filepath = os.path.join(OUT_DIR, "Hero_8Rocks_Snow_1080p.png")
bpy.ops.render.render(write_still=True)
print("Saved Hero_8Rocks_Snow_1080p.png")

# 1C) 8 Individual 3-View Sheets (each 1920x1080 = 3 panels of 640x1080: Front Bare | Side Bare | 45-Deg Snow)
s.camera = cam_tur
s.cycles.samples = 12
PW, PH = 640, 1080
s.render.resolution_x = PW
s.render.resolution_y = PH

bare_objs = sorted(list(col_bare.objects), key=lambda o: o.name)
snow_map  = {o.parent: o for o in col_snow.objects if o.parent is not None}

for o in bare_objs: o.hide_render = True
for o in col_snow.objects: o.hide_render = True

tmp_f  = os.path.join(OUT_DIR, "_tmp_hf.png")
tmp_s  = os.path.join(OUT_DIR, "_tmp_hs.png")
tmp_45 = os.path.join(OUT_DIR, "_tmp_h45.png")

for ob in bare_objs:
    rid = ob.name.replace("_Bare", "")
    sn  = snow_map.get(ob)
    ob.hide_render = False

    bbox = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    min_v = Vector((min(p.x for p in bbox), min(p.y for p in bbox), min(p.z for p in bbox)))
    max_v = Vector((max(p.x for p in bbox), max(p.y for p in bbox), max(p.z for p in bbox)))
    ctr = (min_v + max_v) * 0.5
    max_xy = max(max_v.x - min_v.x, max_v.y - min_v.y)
    max_z  = max_v.z - min_v.z
    # Portrait 640x1080 panel: ortho_scale sets vertical span when height > width!
    cam_tur.data.type = 'ORTHO'
    cam_tur.data.ortho_scale = max(max_z * 1.45, max_xy * 1.95)

    # Panel 1: Front Orthographic (Bare)
    if sn: sn.hide_render = True
    cam_tur.location = ctr + Vector((0.0, -32.0, 0.5))
    cam_tur.rotation_euler = (ctr - cam_tur.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = tmp_f
    bpy.ops.render.render(write_still=True)

    # Panel 2: Side Orthographic (Bare)
    cam_tur.location = ctr + Vector((32.0, 0.0, 0.5))
    cam_tur.rotation_euler = (ctr - cam_tur.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = tmp_s
    bpy.ops.render.render(write_still=True)

    # Panel 3: 45-Deg Elevated (Volumetric Snow!)
    if sn: sn.hide_render = False
    cam_tur.location = ctr + Vector((-24.0, -24.0, 17.0))
    cam_tur.rotation_euler = (ctr - cam_tur.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = tmp_45
    bpy.ops.render.render(write_still=True)

    # Stitch 3 x 640x1080 = 1920x1080 PNG
    im_f  = bpy.data.images.load(tmp_f)
    im_s  = bpy.data.images.load(tmp_s)
    im_45 = bpy.data.images.load(tmp_45)
    out_w = PW * 3
    strip = bpy.data.images.new(rid + "_3View", width=out_w, height=PH, alpha=False)
    buf = [0.0] * (out_w * PH * 4)
    for idx_i, im in enumerate((im_f, im_s, im_45)):
        px = list(im.pixels)
        ox = idx_i * PW
        for row in range(PH):
            s0 = row * PW * 4
            d0 = (row * out_w + ox) * 4
            buf[d0:d0 + PW * 4] = px[s0:s0 + PW * 4]
    strip.pixels.foreach_set(buf)
    strip.filepath_raw = os.path.join(OUT_DIR, f"{rid}_3View.png")
    strip.file_format = 'PNG'
    strip.save()

    for im in (im_f, im_s, im_45, strip):
        bpy.data.images.remove(im)

    ob.hide_render = True
    if sn: sn.hide_render = True
    print(f"Saved {rid}_3View.png (1920x1080)")

for tf in (tmp_f, tmp_s, tmp_45):
    if os.path.exists(tf):
        os.remove(tf)

# ==============================================================================
# PART 2: RENDER 3 LOCAL CANYON PROTOTYPE VIEWS AT 1920x1080
# ==============================================================================
bpy.ops.wm.open_mainfile(filepath=PROTO_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 20
s.cycles.use_denoising = True
s.render.resolution_x = 1920
s.render.resolution_y = 1080

for cname, fname in [
    ("CAM_Proto_Panorama",    "Prototype_Panorama_1080p.png"),
    ("CAM_Proto_FirstPerson", "Prototype_FirstPerson_1080p.png"),
    ("CAM_Proto_Closeup",     "Prototype_Closeup_SnowRock_1080p.png"),
]:
    cam = bpy.data.objects.get(cname)
    if cam:
        s.camera = cam
        s.render.filepath = os.path.join(OUT_DIR, fname)
        bpy.ops.render.render(write_still=True)
        print(f"Saved {fname} (1920x1080)")

print("ALL STAGE 1.5 1920x1080 RENDERS COMPLETE!")
