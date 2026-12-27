"""Additional road-height diagnostic, without saving a camera into the file."""
import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from build_canyon_v3a2ar import path_center_x
from render_stage_3a2b02 import render_cam
from render_stage_3a2b1b import apply_vis_mode_b1b
from verify_canyon_expansion_v3a2b02 import get_peak_rss_mb

bpy.ops.wm.open_mainfile(filepath=str(F))
assert read('counts')['R2']['sha256']==sha(F)
apply_vis_mode_b1b('full_snow')
s=bpy.context.scene
bpy.context.view_layer.update()
g=bpy.context.evaluated_depsgraph_get()
# Expose any foreground occlusion by retaining all candidate sight lines.
trace=[]
target=Vector((-17.25,193.6,23.1))
for y in [188,190,192,194,196,198,186,184,182]:
    x=path_center_x(y)
    ok,q,_,_,ground,_=s.ray_cast(g,Vector((x,y,150)),Vector((0,0,-1)))
    if not ok:continue
    eye=q+Vector((0,0,1.65))
    ok,p,_,_,hit,_=s.ray_cast(g,eye,(target-eye).normalized())
    trace.append(dict(eye=list(eye),ground=ground.name,target=list(target),hit=hit.name if ok else None,point=list(p)))
print(trace,flush=True)
use=next((r for r in trace if r['hit']=='Z02C_Shear08'),trace[0])
data=bpy.data.cameras.new('R2_RoadEye')
data.lens=48
data.clip_end=1500
cam=bpy.data.objects.new('R2_RoadEye',data)
s.collection.objects.link(cam)
cam.location=use['eye']
cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.context.view_layer.update()
file=D/'eye.png'
dt=render_cam(cam,str(file),1920,1080,8)
peak,rss=get_peak_rss_mb()
save('eye',dict(file='eye',camera=cam.name,lens=data.lens,samples=8,seconds=dt,peak_rss_mb=peak,
                rss_mb=rss,hash=sha(file),blend=sha(F),selected=use,rays=trace))
