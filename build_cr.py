import os,sys
sys.path.insert(0,os.path.dirname(__file__))
from common_cr import *
from math import sin,cos,pi,exp
from mathutils.bvhtree import BVHTree
import random,bmesh
from clean_cr import clean
from verify_canyon_expansion_v3a2b02 import audit_mesh_topology
from verify_stage_3a2b1b import measure_snow_rim_sawtooth
bpy.ops.wm.open_mainfile(filepath=str(LOD))
O=objs()
s=bpy.context.scene
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
g=bpy.context.evaluated_depsgraph_get()
def update():bpy.context.view_layer.update()
def finish(bm,m,angle):
 bm.normal_update()
 for f in bm.faces:f.smooth=True
 for e in bm.edges:e.smooth=e.calc_face_angle(0)<angle
 bm.to_mesh(m);bm.free();m.update()
def report(m):
 r=audit_mesh_topology(m)
 print(m.name,r['triangles'],r['illegal_intra_mesh_self_intersections'],r['non_manifold_edges'],flush=True)
# Recut only the ten non-frozen outcrops. Different lateral rake and depth of relief on each bench.
for j,(rake,dip,depth) in enumerate([(.15,.07,.68),(-.11,-.05,.96),(.27,.09,.57),(-.21,.12,.88),(.16,.04,.45),(-.13,.05,.75),(.24,-.07,.63),(-.13,.08,.47),(.29,.14,.52),(-.09,.05,.34)]):
 o=O['Z02C_Bed_%02d'%j];m=o.data
 bm=bmesh.new();bm.from_mesh(m)
 h=max(v.co.z for v in bm.verts)
 bmesh.ops.subdivide_edges(bm,edges=bm.edges[:],cuts=1,use_grid_fill=True)
 for k in range(3):
  bmesh.ops.smooth_vert(bm,verts=bm.verts[:],factor=.36,use_axis_x=True,use_axis_y=True,use_axis_z=True)
 for v in bm.verts:
  x,y,z=v.co
  X,Y,Z=o.matrix_world@v.co
  a=Y-.24*Z+.28*X
  b=Z-.23*Y+.16*X
  t=max(0,min(1,z/h))
  # Longitudinal flutes and staggered fracture ends in a common bedding frame.
  notch=exp(-((a-2.9*round(a/2.9))/.41)**2)
  v.co.x+=depth*(.61*sin(a*1.17)+.34*cos(2.9*a+.5*b)-.57*notch+.26*sin(2.5*b+j)) + (.7-t)*rake*y + .32*(1-t)
  v.co.y+=.21*sin(1.5*x+z*.3)+rake*(z-h*.71)
  v.co.z+=dip*y*(1-.52*t)+depth*(.39*sin(a*.69+j)+.19*sin(2.25*a+.5*x))+.13*cos(x*2.1+Y)
 bm.to_mesh(m);bm.free()
 clean(m)
 bm=bmesh.new();bm.from_mesh(m)
 finish(bm,m,.64);report(m)
update()
# Tapering mineral spurs sewn into the seam; neither touching source data nor clipping the camera.
rng=random.Random(3459)
rockcol=bpy.data.collections['Z02B_SECONDARY_FRACTURES']
def spur(i,base,axis,w,d):
 name='Z02C_Splay_%02d'%i
 bm=bmesh.new()
 N=Vector(axis).normalized()
 U=N.cross(Vector((1,0,0))).normalized()
 V=U.cross(N)
 for t,f in [(0,.38),(.28,1),(.73,.84),(1,.31)]:
  for k in range(7):
   a=k*2*pi/7+.28*t
   bm.verts.new(Vector(axis)*(t+rng.uniform(-.055,.055))+U*(w*f*cos(a)*rng.uniform(.77,1.15))+V*(d*f*sin(a)*rng.uniform(.8,1.15)))
 result=bmesh.ops.convex_hull(bm,input=bm.verts[:])
 bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 bmesh.ops.triangulate(bm,faces=bm.faces[:])
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 m=bpy.data.meshes.new(name);finish(bm,m,.54)
 m.materials.append(bpy.data.materials['MAT_3A2AR_RockClay'])
 o=bpy.data.objects.new(name,m);rockcol.objects.link(o);o.location=base
for i,row in enumerate([
 ((-31,204,33),(-2.3,5.6,11.3),3.5,2.9),
 ((-29.3,201,32),(-2,5,9),1.65,1.9),
 ((-22.4,183,26),(-.7,6,9.8),1.85,1.67),
 ((-20.1,179,24),(-2,5.3,10),1.24,1.05),
 ((-17.6,187,19),(-1.7,6.9,8.6),2.5,2.32),
 ((-16.8,184,18),(-1.2,6,6.6),1.54,1.28),
 ((-15.5,191,14.8),(-1.8,7.5,7.8),1.72,1.39),
 ((-12.5,163,13),(-1.6,5,5.7),1.45,1.18),
 ((-10.4,164,13),(-.7,4,3.6),1.15,.86),
 ((-12,181,13),(-1.1,6,4.6),1.48,1.27),
 ((-25.6,190,26),(-.6,6,11.2),1.65,1.5),
 ((-13.4,149,12.7),(-.8,5.8,4.8),1.8,1.36),
 ((-19,195,19),(-1.1,5.8,8),1.77,1.32),
 ((-28.8,207.6,33.4),(-6.7,6.2,10.7),2.86,2.36)]):spur(i,*row)
update()
# Ray-conforming elongated drifts. Radius follows each exposed shelf and stops at a drop.
snowcol=bpy.data.collections['Z02B_SNOW_TEST']
from verify_canyon_expansion_v3a2b02 import world_bvh_and_aabb
def surface(x,y,z):
 q,n,_,_=support.ray_cast((x,y,180),(0,0,-1))
 if q is None or n.z<.46:return None
 return q.z
def drift(name,x,y,z,r,l,theta,depth,n=48,rings=7):
 z0=surface(x,y,z)
 if z0 is None or z-z0>5.5:print(name,'center',z0);return False
 vec=[];radii=[]
 for k in range(n):
  a=2*pi*k/n
  dx=r*cos(a);dy=l*sin(a)
  u=dx*cos(theta)-dy*sin(theta);v=dy*cos(theta)+dx*sin(theta)
  vec.append((u,v))
  cap=1+.13*cos(3*a+1.4)+.09*sin(5*a)+.055*cos(7*a-.3)
  prev=z0;end=0
  for t in range(1,37):
   f=cap*t/36
   zz=surface(x+u*f,y+v*f,prev+.48)
   if zz is None or abs(zz-prev)>.36:break
   prev=zz;end=f
  radii.append(end*.968)
 if min(radii)<.08:print(name,'radius',min(radii));return False
 for _ in range(22):
  radii=[min(v,(radii[k-1]+2*v+radii[(k+1)%n])*.25) for k,v in enumerate(radii)]
 verts=[(x,y,z0+depth),(x,y,z0-.29)]
 for j in range(1,rings+1):
  f=j/rings
  for k,(u,v) in enumerate(vec):
   xx=x+f*radii[k]*u;yy=y+f*radii[k]*v
   prev=z0 if j==1 else verts[2+2*((j-2)*n+k)+1][2]+.29
   zz=surface(xx,yy,prev+.92)
   if zz is None or abs(zz-prev)>1.23:print(name,'jump',zz,prev);return False
   h=.047+depth*(1-f**2.8)**.8*(1+.24*sin(xx*1.4+yy*.51)+.14*cos(yy*2.2)-.17*f*cos(2*pi*k/n))
   verts.extend([(xx,yy,zz+h),(xx,yy,zz-.29)])
 faces=[]
 for j in range(rings):
  for k in range(n):
   a=2+2*(j*n+k);b=2+2*(j*n+(k+1)%n)
   for i in [0,1]:
    face=[0,a,b] if j==0 else [a-2*n,a,b,b-2*n]
    faces.append([p+i for p in (face if not i else face[::-1])])
   if j==rings-1:faces.append([a+1,b+1,b,a])
 bm=bmesh.new()
 vs=[bm.verts.new(v) for v in verts]
 for face in faces:bm.faces.new([vs[i] for i in face])
 bmesh.ops.triangulate(bm,faces=bm.faces[:])
 m=bpy.data.meshes.new('bank')
 finish(bm,m,.88)
 m.materials.append(bpy.data.materials['MAT_3A2AR_SnowTest'])
 o=bpy.data.objects.new('CR_trial',m);snowcol.objects.link(o)
 corners=measure_snow_rim_sawtooth(o)
 if corners:
  print(name,'corners',corners)
  bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(m);return False
 old=O.get(name)
 if old:
  oldm=old.data;old.data=m
  bpy.data.objects.remove(o,do_unlink=True)
  bpy.data.meshes.remove(oldm)
 else:
  old=o;old.name=name
 m.name=name
 old.hide_viewport=True
 print(name,round(z0,2),tuple(round(q,1) for q in (max(p[i] for p in verts)-min(p[i] for p in verts) for i in range(3))),flush=True)
 return True
for j,row in enumerate([
 (-26.45,191,43.8,4.6,8,.23,.57),(-15.6,192,23,3.65,6,.26,.48),
 (-14.5,169,22,3.9,6.5,.18,.44),(-17.1,199,24.9,4.2,6.4,.3,.53),
 (-24,183,41.6,3.9,7,.34,.48),(-22,189,34.2,3.8,6,.24,.4),
 (-18,185,28,3.3,5.7,.44,.42),(-14,183,21,2.4,4.3,.3,.35),
 (-11,162,18.5,2.9,4.9,.15,.39),(-12,152,18.5,2.8,4.6,.26,.33)]):
 x,y,z,r,l,theta,dep=row
 name='Z02C_SNOW_%02d'%[1,4,6,9,0,2,3,5,7,8][j]
 support=world_bvh_and_aabb(O[name.replace("SNOW","Bed")])[0]
 for dx,dy in [(0,0),(-.45,.25),(.55,-.1),(-1,-.6),(1,.7),(-1.4,.2),(0,-1.35)]:
  if drift(name,x+dx,y+dy,z,r,l,theta,dep,*((56,8) if j<4 else (36,6))):break
 else:print('No drift',name,flush=True)

for o in snowcol.objects:
 if o.name.startswith('Z02C_'):o.hide_viewport=False
update()
print(count(),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(R),compress=True)
