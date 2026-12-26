import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr import *
from lock_stage_3a2b1b_baseline import B1B0_FAR_LOD1_TARGETS as far
from verify_canyon_expansion_v3a2b02 import audit_mesh_topology
bpy.ops.wm.open_mainfile(filepath=str(C))
snap=json.loads((root/'renders/stage_3a2b1b/baseline_lock_v3a2b1b.json').read_text())
g=bpy.context.evaluated_depsgraph_get()
from clean_cr import clean
before=count()
cache={}
log={}
for o in active():
 if o.name in far:ratio=.38
 elif o.name.startswith('Z02B_PRIM'):ratio=.33
 elif o.name.startswith('Z02B_SEC'):ratio=.32
 elif o.name.startswith('Z02B_TAL'):ratio=.38
 else:continue
 assert o.name not in snap['strict_frozen_mesh_objects'] and not o.modifiers
 src=o.data
 key=(src,ratio)
 if key not in cache:
  for q in [ratio,ratio+.035,ratio+.08,ratio+.18]:
   dec=o.modifiers.new('Coverage LOD','DECIMATE')
   dec.ratio=q
   bpy.context.view_layer.update()
   m=bpy.data.meshes.new_from_object(o.evaluated_get(g))
   o.modifiers.clear()
   clean(m)
   t=audit_mesh_topology(m)
   if t['is_closed_manifold'] and not any(t[k] for k in ['degenerate_faces','inconsistent_normal_edges','illegal_intra_mesh_self_intersections']):
    m.name='CR_'+src.name
    cache[key]=m
    break
   bpy.data.meshes.remove(m)
  else:cache[key]=bpy.data.meshes.get(src.name[:8]+'_LOD1_Far',src)
 o.data=cache[key]
 log[o.name]=[src.name,tris(src),o.data.name,tris(o.data)]
bpy.context.view_layer.update()
print(before,count(),flush=True)
(D/'lod.json').write_text(json.dumps(log,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(LOD),compress=True)
