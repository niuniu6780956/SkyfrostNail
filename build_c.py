import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from link_common import *
import bmesh,random
from build_stage_3a2b1b import build_smooth_polar_snowpack
from verify_stage_3a2b1b import measure_snow_rim_sawtooth
from build_canyon_v3a2ar import path_center_x
bpy.ops.wm.open_mainfile(filepath=str(D/'lod.blend'))
s=bpy.context.scene
O=objs()
O['Z02B_TAL_02_MidBendBlock_A04'].location.z-=.55
rng=random.Random(419)
col=bpy.data.collections.new('Z02C_Scree')
s.collection.children.link(col)
# Fractured beds. Sections follow the measured west wall, with a shared northward rise.
def bed(name,p,w,l,h,lean,turn,seed,collection):
 r=random.Random(seed)
 m=bpy.data.meshes.new(name)
 bm=bmesh.new()
 outline=[(-.94,-.71),(-.43,-1),(.49,-.93),(.91,-.52),(1,-.17),(.84,.21),(.88,.6),(.39,1),(-.48,.87),(-1,.52)]
 prev=None
 profile=[(0,.77),(.4,1),(1,.65)]
 if name.startswith("Z02C_Bed"):
  a=.36+.09*math.sin(seed)
  profile=[(0,.78),(.17,1),(a,.96),(a+.042,.84),(a+.093,1.025),(.65,.93),(.69,.88),(.75,.96),(.91,.88),(1,.68)]
 for t,k in profile:
  loop=[]
  for i,(a,b) in enumerate(outline):
   x=a*k+r.uniform(-.065,.065)+(.093*math.cos(i*4+seed) if t<.9 else 0)
   y=b*k+r.uniform(-.06,.06)
   z=t+r.uniform(-.016,.016)+(.041*math.sin(i*2+seed) if t<.9 else 0)
   loop.append(bm.verts.new((w*x-lean*t,l*y,h*z+.16*l*y-.1*w*x)))
  if prev:
   for i in range(len(loop)):bm.faces.new([prev[i-1],prev[i],loop[i],loop[i-1]])
  else:bm.faces.new(loop[::-1])
  prev=loop
 bm.faces.new(loop)
 bm.normal_update()
 bmesh.ops.triangulate(bm,faces=bm.faces[:])
 bm.to_mesh(m);bm.free()
 m.materials.append(bpy.data.materials['MAT_3A2AR_RockClay'])
 o=bpy.data.objects.new(name,m);collection.objects.link(o)
 o.location=p;o.rotation_euler.z=math.radians(turn)
 return o
beds=[]
for j,row in enumerate([
 (-24,183,25,5.9,8.7,14,3.6,-13),(-27,191,29,6.4,8.3,13,3.1,-9),
 (-22,189,21,5.2,7.7,11,2.7,-14),(-18,185,17,5.1,6.2,9,2.2,-18),
 (-16,192,14,4.6,7.1,7,1.7,-12),(-14,183,13,4,4.6,6,1.5,-14),
 (-14,169,13,4.2,6.7,7,2,-18),(-11,162,12,3.6,5.3,5,1.3,-16),
 (-12,152,11.6,4,5,5.4,1.4,-18),(-17,199,14,4.8,5,9,2,-10)]):
 x,y,z,*dims=row
 beds.append(bed('Z02C_Bed_%02d'%j,(x,y,z),*dims,72+j,bpy.data.collections['Z02B_SECONDARY_FRACTURES']))
bpy.context.view_layer.update()
g=bpy.context.evaluated_depsgraph_get()
def down(x,y):
 return s.ray_cast(g,(x,y,210),(0,0,-1))
# Linked clasts graded along the wash, anchored individually on the existing surface.
src=[]
for j in range(5):
 o=bed('Z02C_Chip_%02d'%j,(0,0,-100),.78,1, rng.uniform(.62,1.34),.23,0,110+j,col)
 src.append(o)
sites=[]
for x,y,amount in [(-8.3,185,24),(-10.6,191,14),(-7.8,166,18),(-6,152,14),(-10,180,11)]:
 for i in range(amount):
  a=x+rng.uniform(-2.7,3.5);b=y+rng.uniform(-4,4)
  size=rng.uniform(.26,1.22) * (1 if a<x else .62)
  if any((a-u)**2+(b-v)**2<(.8*(size+k))**2 for u,v,k in sites):continue
  hit,q,n,_,obj,_=down(a,b)
  if not hit or n.z<.63 or q.z>19:continue
  sites.append((a,b,size))
  idx=len(sites)-1
  if idx<5:o=src[idx]
  else:
   o=bpy.data.objects.new('Z02C_Chip_%02d'%idx,rng.choice(src).data);col.objects.link(o)
  o.location=(a,b,q.z-.38*size);o.scale=(size,size*rng.uniform(.83,1.46),size)
  o.rotation_euler=(rng.uniform(-.27,.27),rng.uniform(-.26,.26),rng.uniform(-1.2,.65))
bpy.context.view_layer.update()
for j,(x,y,k) in enumerate(sites[::2]):
 for z in range(3):
  a=x+rng.uniform(-1.7,1.7);b=y+rng.uniform(-1.6,1.6)
  hit,q,n,_,obj,_=down(a,b)
  if not hit or n.z<.72 or obj.name.startswith('Z02C_Chip'):continue
  o=bpy.data.objects.new('Z02C_Flake_%02d_%d'%(j,z),rng.choice(src).data);col.objects.link(o)
  u=rng.uniform(.085,.25)
  o.scale=(u,1.5*u,.75*u);o.rotation_euler.z=rng.uniform(-2,2);o.location=(a,b,q.z-u*.24)
bpy.context.view_layer.update()
for j in [0,1,2,3,4,6,8,9]:
 rock=beds[j]
 for dx,dy in [(0,0),(1,0),(0,1),(1,-1),(.6,1.5)]:
  x=rock.location.x+dx;y=rock.location.y+dy
  try:
   o=build_smooth_polar_snowpack('Z02C_SNOW_%02d'%j,rock,(x,y),max_r=3.6 if j<3 else 2.7,thick_back=.49,thick_front=.105)
  except RuntimeError:continue
  print(o.name,center(o),measure_snow_rim_sawtooth(o),flush=True);break
bpy.context.view_layer.update()
for name in ['Z02B_SNOW_03_NorthLinkBench','Z02C_SNOW_09']:
 old=O[name]
 xy=(old.matrix_world@old.data.vertices[0].co).xy
 old.hide_viewport=True
 bpy.context.view_layer.update()
 rock=down(*xy)[4]
 old.hide_viewport=False
 for radius in ([3.48,3.32,3.15,3.0] if 'Z02B' in name else [2.57,2.45,2.3,2.14]):
  try: trial=build_smooth_polar_snowpack('trial',rock,xy,max_r=radius,thick_back=.64 if 'Z02B' in name else .49)
  except RuntimeError:continue
  good=measure_snow_rim_sawtooth(trial)==0
  m=trial.data
  if good:
   prev=old.data;old.data=m;bpy.data.meshes.remove(prev);m.name=name
   print('rim corrected',name,radius)
  bpy.data.objects.remove(trial,do_unlink=True)
  if good:break
  bpy.data.meshes.remove(m)
bpy.context.view_layer.update()
for n in ('Z02C_Flake_01_1','Z02C_Flake_01_2','Z02C_Flake_04_0'):
 bpy.data.objects.remove(O[n],do_unlink=True)
def camera(i,p,t,lens):
 name='Link_%02d'%i
 cam=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,cam);s.collection.objects.link(o)
 o.location=p;o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
 cam.lens=lens;cam.clip_end=2000
 return o
for i,p,t,l in [
 (1,(21,54,128),(0,189,38),24),
 (3,(19,180,62),(-42,180,56),13),
 (4,(9,114,90),(-40,193,46),24),
 (5,(-43,182,205),(-43,183,0),27),
 (6,(12,170,46),(-23,185,33),29),
 (7,(1,170,27),(-24,188,32),37),
 (8,(2,199,23),(-18,186,24),38),
 (9,(2,157,19),(-11,165,16),39),
 (10,(-.6,180,16.8),(-8,185,15),40)]:
 camera(i,p,t,l)
for i,y,t in [(13,174,(-11,193,20)),(14,20,(3,78,14)),(15,186,(-29,187,50))]:
 x=path_center_x(y)
 camera(i,(x,y,down(x,y)[1].z+1.65),t,20)
snow=[o for o in active() if o.name.startswith('Z02C_SNOW')]
for i,o in zip([11,12],[snow[-1],snow[0]]):
 q=center(o);print('snow aim',q,flush=True)
 camera(i,q+Vector((6,-3,3) if i==11 else (8,4,3)),q,43)
s.camera=O['Link_01']
bpy.context.view_layer.update()
print(count(),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True)

