import bpy
import os
import mathutils

OUT_DIR  = r"D:\Projects\SkyfrostNail\renders\v6"
V6_BLEND = r"D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene_v6.blend"
V5_BLEND = r"D:\Projects\SkyfrostNail\dragonspine_whitemodel_scene.blend"
os.makedirs(OUT_DIR, exist_ok=True)

# 1. Render all 7 V6 cameras
bpy.ops.wm.open_mainfile(filepath=V6_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 24
s.cycles.use_denoising = True
s.render.resolution_x = 1024
s.render.resolution_y = 768

for cname in ["CAM_Front", "CAM_Back", "CAM_Left", "CAM_Right", "CAM_Top", "CAM_Hero", "CAM_Summit"]:
    cam = bpy.data.objects.get(cname)
    if cam:
        s.camera = cam
        s.render.filepath = os.path.join(OUT_DIR, f"{cname}.png")
        bpy.ops.render.render(write_still=True)
        print(f"Rendered V6 {cname}.png")

# 2. Render matching V5 comparison angles (Front Ortho, Top Ortho, Hero Perspective)
bpy.ops.wm.open_mainfile(filepath=V5_BLEND)
s = bpy.context.scene
s.render.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 20
s.cycles.use_denoising = True
s.render.resolution_x = 1024
s.render.resolution_y = 768

cam = s.camera
cam.data.clip_end = 1500.0

# V5 Front Ortho (same framing as V6 CAM_Front)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 142.0
cam.location = (0.0, -170.0, 44.0)
cam.rotation_euler = (mathutils.Vector((0.0, 0.0, 44.0)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
s.render.filepath = os.path.join(OUT_DIR, "V5_Compare_Front.png")
bpy.ops.render.render(write_still=True)

# V5 Top Ortho (same framing as V6 CAM_Top)
cam.data.type = 'ORTHO'
cam.data.ortho_scale = 118.0
cam.location = (0.0, 0.0, 190.0)
cam.rotation_euler = (0.0, 0.0, 0.0)
s.render.filepath = os.path.join(OUT_DIR, "V5_Compare_Top.png")
bpy.ops.render.render(write_still=True)

# 3. Stitch 2x2 V5 vs V6 Side-by-Side Comparison Sheet (Left=V5, Right=V6; TopRow=Front Ortho, BotRow=Top Ortho)
w, h = 1024, 768
img_v5_f = bpy.data.images.load(os.path.join(OUT_DIR, "V5_Compare_Front.png"))
img_v6_f = bpy.data.images.load(os.path.join(OUT_DIR, "CAM_Front.png"))
img_v5_t = bpy.data.images.load(os.path.join(OUT_DIR, "V5_Compare_Top.png"))
img_v6_t = bpy.data.images.load(os.path.join(OUT_DIR, "CAM_Top.png"))

out_w, out_h = w * 2, h * 2
comp = bpy.data.images.new("V5_vs_V6_Comparison", width=out_w, height=out_h, alpha=False)
buf = [0.0] * (out_w * out_h * 4)

def blit(src_img, ox, oy):
    px = list(src_img.pixels)
    for row in range(h):
        src_start = row * w * 4
        dst_start = ((oy + row) * out_w + ox) * 4
        buf[dst_start:dst_start + w * 4] = px[src_start:src_start + w * 4]

# Bottom row: Top-Down Orthographic (V5 left, V6 right)
blit(img_v5_t, 0, 0)
blit(img_v6_t, w, 0)
# Top row: Front Orthographic (V5 left, V6 right)
blit(img_v5_f, 0, h)
blit(img_v6_f, w, h)

comp.pixels.foreach_set(buf)
comp.filepath_raw = os.path.join(OUT_DIR, "V5_vs_V6_Comparison.png")
comp.file_format = 'PNG'
comp.save()
print("Saved V5_vs_V6_Comparison.png!")
