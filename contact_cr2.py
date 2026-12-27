"""Trace the slanted foreground fragment in 10 and measure terrain contact."""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from verify_canyon_expansion_v3a2b02 import world_bvh_and_aabb
from render_stage_3a2b1b import apply_vis_mode_b1b
bpy.ops.wm.open_mainfile(filepath=str(F))
apply_vis_mode_b1b('full_snow')
bpy.context.view_layer.update()
s=bpy.context.scene
g=bpy.context.evaluated_depsgraph_get()
c=objs()['Link_10']
support=read('support')['contacts']
out={}
for u in [.54,.56,.58,.60,.62]:
 for v in [.53,.55,.57,.59,.61]:
  direction=c.matrix_world.to_3x3()@Vector((u-.5,(.5-v)*9/16,-c.data.lens/36))
  ok,q,_,_,obj,_=s.ray_cast(g,c.location,direction.normalized())
  if not ok or not obj.name.startswith(('Z02C_Flake','Z02C_Chip')):continue
  if obj.name not in out:
   o=objs()[obj.name]
   seats={}
   for name,pairs in support[o.name].items():
    t=world_bvh_and_aabb(objs()[name])[0]
    offsets=[]
    for vertex in o.data.vertices:
     x,y,z=o.matrix_world@vertex.co
     p=t.ray_cast((x,y,z+2),(0,0,-1))[0]
     if p is not None:offsets.append(z-p.z)
    seats[name]=dict(pairs=pairs,vertex_height_range_m=[min(offsets),max(offsets)] if offsets else None)
   out[obj.name]=dict(support=seats,rays=[])
  out[obj.name]['rays'].append([u,v])
print(out)
save('toe_contact',dict(sha256=sha(F),camera=c.name,objects=out))
