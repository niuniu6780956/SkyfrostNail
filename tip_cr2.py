import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from verify_canyon_expansion_v3a2b02 import audit_mesh_topology
from clean_cr2 import clean
def protect_tip():
 name='Z02B_TAL_03_NorthTransBlock_A04'
 o=objs()[name]
 # Use the parent coordinates and triangles, preserving the terminal face visible in Link_08.
 mesh=read('lod')[name][0]
 with bpy.data.libraries.load(str(R),link=False) as (src,dst):dst.meshes=[mesh]
 src=dst.meshes[0]
 old=o.data
 src.materials.clear()
 for mat in old.materials:src.materials.append(mat)
 o.data=src
 anchor=Vector((-11.8,181.4,23.1))
 pts=[(v.index,(o.matrix_world@v.co-anchor).length) for v in src.vertices]
 vg=o.vertex_groups.new(name='R2_HiddenBack')
 for rad in [4.1,3.5,3,2.5,2,1.6]:
  for i,d in pts:vg.add([i],min(1,max(0,(d-rad)/1.5)),'REPLACE')
  mod=o.modifiers.new('Retain front','DECIMATE')
  mod.ratio=.402;mod.vertex_group=vg.name;mod.vertex_group_factor=12
  bpy.context.view_layer.update()
  m=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
  o.modifiers.clear()
  clean(m)
  r=audit_mesh_topology(m)
  print(rad,tris(m),r['illegal_intra_mesh_self_intersections'])
  if tris(m)<=844 and r['is_closed_manifold'] and not any(r[k] for k in ['degenerate_faces','inconsistent_normal_edges','illegal_intra_mesh_self_intersections']):break
  bpy.data.meshes.remove(m)
 else:raise RuntimeError('no clean tip')
 o.vertex_groups.remove(vg);o.data=m;m.name='R2_NorthTransBlock_ProtectedFace'
 coords={tuple(v.co) for v in m.vertices}
 info=dict(radius=rad,before=tris(old),after=tris(m),vertices_in_radius=sum(d<rad for i,d in pts),exact_matches=sum(tuple(src.vertices[i].co) in coords for i,d in pts if d<rad))
 print(info);save('tip',info)
 bpy.data.meshes.remove(src)
 bpy.context.view_layer.update()
if __name__=='__main__':
 bpy.ops.wm.open_mainfile(filepath=str(F))
 protect_tip()
 print(count())
