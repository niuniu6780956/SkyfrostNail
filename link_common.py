import bpy,sys,os,json,math
from pathlib import Path
from mathutils import Vector
root=Path(__file__).parent
sys.path.insert(0,str(root))
D=root/'renders/stage_3a2b1c'
B=root/'dragonspine_canyon_expansion_v3a2b1b.blend'
C=root/'dragonspine_canyon_expansion_v3a2b1c.blend'
def objs():return bpy.data.objects
def active():
 return [o for o in objs() if o.type=='MESH' and not any(c.name.endswith('BASELINE_REFERENCE') for c in o.users_collection)]
def tris(m):return len(m.loops)-2*len(m.polygons)
def count():
 a=active()
 g=bpy.context.evaluated_depsgraph_get()
 return dict(objects=len(a),scene=sum(tris(o.data) for o in a),unique=sum(map(tris,{o.data for o in a})),expanded=sum(tris(i.object.data) for i in g.object_instances if i.object.type=='MESH' and not i.object.hide_render and i.object.original in a),incl_archive=sum(tris(o.data) for o in objs() if o.type=='MESH'))
def center(o):return o.matrix_world @ (sum(map(Vector,o.bound_box),Vector())/8)
if __name__=='__main__':
 bpy.ops.wm.open_mainfile(filepath=str(B))
 print(count())
 for o in active():
  if not o.name.startswith(('R1','Z01','Z02A')):print(o.name,tris(o.data),*map(round,center(o)),*map(round,o.dimensions))
 print([o.name for o in objs() if o.type=='CAMERA' and ('Z02B' in o.name or 'Entrance' in o.name)])
 print([(m.name,tuple(m.diffuse_color)) for m in bpy.data.materials][:10])
