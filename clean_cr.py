import bmesh
from mathutils.bvhtree import BVHTree
def clean(m):
 bm=bmesh.new()
 bm.from_mesh(m)
 bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.0001)
 bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=.0001)
 bmesh.ops.triangulate(bm,faces=bm.faces[:])
 for _ in range(10):
  bm.faces.ensure_lookup_table()
  tree=BVHTree.FromBMesh(bm)
  bad=set()
  for i,j in tree.overlap(tree):
   if i>=j:continue
   a,b=bm.faces[i],bm.faces[j]
   if set(a.verts).isdisjoint(b.verts):
    bad.update(a.verts);bad.update(b.verts)
  if not bad:break
  bmesh.ops.smooth_vert(bm,verts=list(bad),factor=.46,use_axis_x=True,use_axis_y=True,use_axis_z=True)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 bm.to_mesh(m);bm.free()
