import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from lock_stage_3a2b1b_baseline import B1B0_FAR_LOD1_TARGETS as far
from verify_canyon_expansion_v3a2b02 import audit_mesh_topology
bpy.ops.wm.open_mainfile(filepath=str(R))
snap=json.loads((root/'renders/stage_3a2b1b/baseline_lock_v3a2b1b.json').read_text())
g=bpy.context.evaluated_depsgraph_get()
from clean_cr2 import clean
before=count()
cache={}
log={}
for o in active():
 n=o.name
 if n.startswith('Z02B_PRIM_03'):continue
 if n in far:ratio=.285
 elif n.startswith('Z02B_PRIM'):ratio=.48 if 'D02' in n else .34
 elif n.startswith('Z02B_SEC'):ratio=.32
 elif n.startswith('Z02B_TAL'):ratio=.24 if 'A04' in n else .164
 elif n.startswith('Z02B_GEO'):ratio=.32
 elif n.startswith('Z02B_CONN'):ratio=.30
 elif n.startswith('Z02C_Bed'):ratio=.66
 elif n.startswith('Z02C_Chip'):ratio=.63
 elif n.startswith('Z02C_Flake'):ratio=.36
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
    m.name='R2_'+src.name
    cache[key]=m
    break
   bpy.data.meshes.remove(m)
  else:cache[key]=src
 o.data=cache[key]
 log[o.name]=[src.name,tris(src),o.data.name,tris(o.data)]
bpy.context.view_layer.update()
# Preserve the rim and both skins as independent closed rings.
import bmesh
from verify_stage_3a2b1b import measure_snow_rim_sawtooth
for o in active():
 if o.name.startswith('Z02B_SNOW_02'):continue
 if not o.name.startswith(('Z02C_SNOW','Z02B_SNOW')):continue
 src=o.data
 n,r={1584:(44,9),1792:(56,8),864:(36,6)}[tris(src)]
 N=36 if n>36 else 30
 h=5 if r>=8 else 4
 bm=bmesh.new()
 vv=[]
 for u in src.vertices[:2]:vv.append(bm.verts.new(u.co))
 for j in range(1,h+1):
  ring=round(r*j/h)
  for i in range(N):
   ix=2+2*((ring-1)*n+round(i*n/N)%n)
   for k in range(2):vv.append(bm.verts.new(src.vertices[ix+k].co))
 for j in range(h):
  for i in range(N):
   a=2+2*(j*N+i);b=2+2*(j*N+(i+1)%N)
   for k in [0,1]:
    face=[0,a,b] if not j else [a-2*N,a,b,b-2*N]
    bm.faces.new([vv[x+k] for x in (face if not k else face[::-1])])
   if j==h-1:bm.faces.new([vv[x] for x in (a+1,b+1,b,a)])
 bmesh.ops.triangulate(bm,faces=bm.faces[:]);bm.normal_update()
 for f in bm.faces:f.smooth=True
 for e in bm.edges:e.smooth=e.calc_face_angle(0)<.88
 m=bpy.data.meshes.new('R2_'+src.name);m.materials.append(src.materials[0])
 bm.to_mesh(m);bm.free();o.data=m
 if measure_snow_rim_sawtooth(o)>0:
  o.data=src;bpy.data.meshes.remove(m)
 log[o.name]=[src.name,tris(src),o.data.name,tris(o.data)]
bpy.context.view_layer.update()
print(before,count(),flush=True)
(D/'lod.json').write_text(json.dumps(log,indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(L),compress=True)
