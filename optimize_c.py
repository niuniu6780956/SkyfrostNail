import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from link_common import *
from render_stage_3a2b02 import render_cam
from build_canyon_v3a2ar import path_center_x,road_half_width
from verify_canyon_expansion_v3a2b02 import audit_mesh_topology
bpy.ops.wm.open_mainfile(filepath=str(B))
s=bpy.context.scene
g=bpy.context.evaluated_depsgraph_get()
print('off',[(o.name,tris(o.data)) for o in active() if o.hide_render or not o.visible_get()])
for y in range(166,204,2):
 def ray(p,d):
  ok,q,n,i,o,m=s.ray_cast(g,p,d)
  return round(q.x if d[0] else q.z,1) if ok else None
 print(y,round(path_center_x(y)-road_half_width(y),1),[ray((2,y,z),(-1,0,0)) for z in range(15,56,5)],[ray((x,y,190),(0,0,-1)) for x in range(-18,1,3)],flush=True)
def shot(n):
 print(count(),flush=True)
 render_cam(objs()['Z02B_CAM_13_Transition'],str(D/(n+'.png')),1280,720,6)
shot('before')
for o in active():
 if o.name.startswith(('Z02B_GEO','Z02B_CONN')):
  old=o.data
  mod=o.modifiers.new('Interior','DECIMATE')
  mod.ratio=.56 if 'GEO' in o.name else .65
  bpy.context.view_layer.update()
  m=bpy.data.meshes.new_from_object(o.evaluated_get(g))
  o.modifiers.clear()
  result=audit_mesh_topology(m)
  print(o.name,result,flush=True)
  if not any(v for k,v in result.items() if 'intersect' in k or 'non_manifold' in k or 'degenerate' in k):
   o.data=m
   bpy.data.meshes.remove(old)
   m.name=o.name
  else:bpy.data.meshes.remove(m)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'lod.blend'),compress=True)
shot('optimized')
