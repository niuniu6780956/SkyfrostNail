import sys,os,hashlib
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from verify_canyon_expansion_v3a2b02 import world_bvh_and_aabb,aabb_overlap,audit_mesh_topology
from lock_baseline_v3a2b02 import obj_transform_sig
from build_canyon_v3a2ar import path_center_x,road_half_width
from render_stage_3a2b1b import apply_vis_mode_b1b
import numpy as np
def save(name,data):
 (D/(name+'.json')).write_text(json.dumps(data,indent=2))
def state():
 hashes={}
 def sig(m):
  if m not in hashes:
   h=hashlib.sha256()
   for seq,key,n,d in [(m.vertices,'co',3,np.float32),(m.loops,'vertex_index',1,np.int32),(m.polygons,'loop_start',1,np.int32)]:
    a=np.empty(len(seq)*n,dtype=d);seq.foreach_get(key,a);h.update(a.tobytes())
   hashes[m]=h.hexdigest()
  return hashes[m]
 return {o.name:[obj_transform_sig(o),sig(o.data) if o.type=='MESH' else None,o.hide_render,o.hide_viewport,[o.data.type,o.data.lens,o.data.ortho_scale,o.data.shift_x,o.data.shift_y,o.data.sensor_width,o.data.sensor_height,o.data.clip_start,o.data.clip_end,o.data.dof.use_dof,o.data.dof.focus_distance,o.data.dof.aperture_fstop,o.data.sensor_fit] if o.type=="CAMERA" else None] for o in objs()}
perf={}
for name,path in [('R1',R),('LOD',L),('R2',F)]:
 bpy.ops.wm.open_mainfile(filepath=str(path))
 perf[name]=count()
 perf[name]['file_bytes']=path.stat().st_size
 perf[name]['sha256']=sha(path)
 if name=='R2':save('rays_after',rays())
 if name=='R1':before=state()
 if name=='R2':after=state()
 apply_vis_mode_b1b('full_snow');bpy.context.view_layer.update()
 perf[name]['full_snow_instances']=count()['expanded']
save('counts',perf)
changed=[n for n in before if before[n]!=after.get(n)]
assert not set(before)-set(after)
assert all(before[n]==after[n] for n in before if before[n][-1])
print('changed',len(changed),flush=True)
save('compare',dict(changed=changed,baseline=before,final=after))
a=active()
save('inventory',{o.name:dict(mesh=o.data.name,triangles=tris(o.data),center=list(center(o)),size=list(o.dimensions),collection=o.users_collection[0].name) for o in a})
new=[o for o in a if o.name.startswith('Z02C_')]
geo={o:world_bvh_and_aabb(o) for o in a if 'SNOW' not in o.name and not o.name.startswith(('REF','BLOCKOUT'))}
contact={}
for o in new:
 if o not in geo:continue
 b,bb=geo[o]
 contact[o.name]={q.name:k for q,(t,tb) in geo.items() if q!=o and aabb_overlap(bb,tb) and (k:=len(b.overlap(t)))}
roots=set(q.name for q in geo if q not in new)
while True:
 extra={n for n,x in contact.items() if roots.intersection(x)}-roots
 if not extra:break
 roots.update(extra)
free=sorted(set(contact)-roots)
gap=min((path_center_x(p.y)-road_half_width(p.y)-p.x,o.name) for o in new for v in o.data.vertices for p in [o.matrix_world@v.co])
print('free',free,'gap',gap,flush=True)
save('support',dict(unanchored=free,min_vertex_gap_to_west_road=gap,contacts=contact))
topo={}
for m in {o.data for o in a}:
 topo[m.name]=audit_mesh_topology(m)
save('all_meshes',topo)
print('anomalies',[n for n,r in topo.items() if not r['is_closed_manifold'] or r['illegal_intra_mesh_self_intersections'] or r['degenerate_faces'] or r['inconsistent_normal_edges']],flush=True)
