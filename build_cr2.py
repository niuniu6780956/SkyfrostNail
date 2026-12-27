import sys,os,bmesh,random
from math import sin,cos,pi,exp
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from verify_canyon_expansion_v3a2b02 import world_bvh_and_aabb,audit_mesh_topology
from verify_stage_3a2b1b import measure_snow_rim_sawtooth
bpy.ops.wm.open_mainfile(filepath=str(L))
O=objs();s=bpy.context.scene
from tip_cr2 import protect_tip
protect_tip()
def update():bpy.context.view_layer.update()
def finish(bm,m,angle):
 bm.normal_update()
 for f in bm.faces:f.smooth=True
 for e in bm.edges:e.smooth=e.calc_face_angle(0)<angle
 bm.to_mesh(m);bm.free();m.update()
# Cross-sections measured in world metres. Y stations climb north across the lower strike.
col=bpy.data.collections['Z02B_CONNECTION_GEOMETRY']
def outcrop(name,sections,scale=1):
 bm=bmesh.new()
 # top shelf retreats towards the core; the toe is buried behind the road-facing skin.
 profile=[(-1.4,.06),(-.15,-.09),(.14,.14),(.04,.32),(.12,.49),(-.04,.55),(.09,.59),(-.02,.85),(-.18,.97),(-.62,1.02),(-1.45,.78)]
 prev=None
 for j,(y,x,z,xt,zt,d) in enumerate(sections):
  vs=[]
  for k,(a,b) in enumerate(profile):
   cut=(.13*sin(y*.94+b*3.6)+.07*sin(y*2.4+b*7)+.05*cos(y*.55+b*19))
   if j in [0,len(sections)-1]:cut*=.3
   if 3<=k<=7:
    # Grade the lower lip into the buttress. Keep the secondary break discontinuous.
    strength=.5+.5*sin(.53*y+.23*sections[0][0])
    a=(.065,.075,.065-.048*strength,.067-.018*strength,-.02)[k-3]
    cut=.58*cut+.045*cos(y*1.16+2*b)
    b+=.085*sin(.38*y+.2*sections[0][0])*sin(pi*b)
   X=x+(xt-x)*b+d*(a+cut)
   if name=='Z02C_Strike_North':
    X-=max(0,1-b/.53)**1.7*(.8+7.9*exp(-((y-172)/7.8)**2))
   if name=='Z02C_Strike_Saddle':
    # Recess the saddle where the old 00/01 bench runs into the northern wall.
    X-=4.9*exp(-((y-190)/7.5)**4)*exp(-((z+(zt-z)*b-41)/8)**4)
   if name=='Z02C_Shear08':
    X+=.13*cos(1.45*y+4*b)
   Z=z+(zt-z)*(b+.029*sin(y*1.13+b*3.33)+.009*cos(y*1.9+k))
   vs.append(bm.verts.new((X,y+scale*(.52*sin(k*.78+y*.45)+.48*b),Z)))
  if prev:
   for i in range(len(vs)):bm.faces.new([prev[i-1],prev[i],vs[i],vs[i-1]])
  else:bm.faces.new(vs)
  prev=vs
 bm.faces.new(prev[::-1])
 bmesh.ops.triangulate(bm,faces=bm.faces[:])
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
 m=bpy.data.meshes.new(name);finish(bm,m,.82 if name.endswith('Shear08') else .56)
 m.materials.append(bpy.data.materials['MAT_3A2AR_RockClay'])
 o=bpy.data.objects.new(name,m);col.objects.link(o)
 from clean_cr2 import clean
 clean(m)
 t=audit_mesh_topology(m)
 print(name,t['illegal_intra_mesh_self_intersections'],t['triangles'],flush=True)
 return o
# Feeder ribs diverge from one coherent fault, connecting the pendulous front walls to their foot.
outcrop('Z02C_Strike_South',[
 (124,-30,24,-34,35,4),(127,-24,22,-27,39,5),(131,-22,21,-25,45,6),(134,-23,24,-28,42,6),(137,-22,24,-30,40,7),(141,-24,28,-32,46,7),(144,-25,30,-31,48,6),(148,-28,36,-32,51,4)])
outcrop('Z02C_Strike_Mid',[
 (137,-29,20,-33,32,5),(141,-22,22,-26,33,6),(145,-20,22,-23,39,7),(148,-19,24,-25,43,7),(151,-20,25,-22,41,7),(154,-19,25,-22,44,6),(157,-21,28,-25,48,6),(159,-22,27,-28,45,6),(163,-27,34,-32,48,4)])
outcrop('Z02C_Strike_Hinge',[
 (152,-30,36,-42,51,5),(156,-26,37,-37,57,7),(159,-25,38,-34,62,8),(162,-28,40,-35,61,7),(167,-29,44,-33,62,5),(170,-32,47,-35,58,5)])
outcrop('Z02C_Strike_North',[
 (157,-26,23,-31,34,6),(161,-20,22,-27,39,7),(165,-21,24,-29,49,8),(168,-18,24,-27,53,7),(171,-19,25,-24,58,8),(174,-18,28,-25,54,8),(177,-19,31,-23,49,7),(180,-21,30,-25,48,6),(184,-24,34,-30,45,5)])
outcrop('Z02C_Strike_Saddle',[
 (180,-27,36,-31,46,4),(184,-23,37,-28,52,6),(187,-23,40,-33,54,7),(190,-24,38,-31,51,7),(194,-23,32,-26,46,6),(197,-24,34,-27,48,7),(201,-26,34,-33,49,6),(204,-30,36,-35,47,5)])
outcrop('Z02C_Strike_Return',[
 (195,-26,25,-32,39,5),(199,-20,24,-25,40,7),(203,-21,25,-27,45,8),(206,-23,26,-28,49,7),(210,-20,23,-26,45,8),(214,-24,26,-29,47,8),(218,-28,29,-34,50,7),(221,-35,35,-39,46,6)])
# Local fractured fillet at the measured Splay_04 / Bed_02 / northern core discontinuity.
outcrop('Z02C_Shear08',[
 (190,-20,20,-21,24,1.8),(191.4,-17.4,20,-18.7,25,2.5),(192.4,-16.2,19,-17.6,26,2.85),(193.4,-16.1,19.5,-18.2,26.5,3.3),(194.6,-16.7,19.8,-19.8,25.3,3.1),(196.2,-18.5,20,-20,24,2.7),(197,-21,20,-23,22.7,1.4)],.35)
# Three abraded shoulders. Their lower edges terminate inside the existing west slope.
outcrop('Z02C_Wash_North',[
 (180,-12,13,-14,16,2),(182,-8.2,13.2,-11,17.1,3.1),(184,-7.6,13.5,-10.6,16.2,3),(185,-9.2,13.2,-11.7,16,3),(186.4,-8.3,13.5,-11.8,17.3,3.2),(188,-7.1,13.7,-10.3,16.1,3),(190,-9.6,13.6,-12,16,2.8),(192,-12,13.6,-14,16.1,2)],.35)
outcrop('Z02C_Wash_Middle',[(158,-11,11,-13,14,2),(161,-8,12,-11,15.3,3),(164,-6,12,-9,15.1,2.8),(166,-7.8,12,-10.5,15.7,2.7),(169,-8,12,-11,15.4,3),(172,-12,13,-13,15.7,2.3)],.45)
outcrop('Z02C_Wash_Lower',[(143,-14,10,-16,13,2),(146,-9,10.5,-12,14,3),(149,-6.2,11,-10,13.7,3),(151,-7,11,-11,14.5,3),(154,-6.6,11,-9,13.3,3),(157,-10,11,-12,13.6,2.4)],.4)
# Individualize the five source fragments and grade along the existing fall lines.
# A point of the non-frozen secondary rib pierced the junction of drifts 04 and 09.
rib=O['Z02C_Splay_06']
assert rib.data.users==1
for v in rib.data.vertices:
 q=rib.matrix_world@v.co
 if q.z>20:
  q.z-=.44*min(1,(q.z-20)/1.5)*exp(-((q.y-196.25)/3.2)**2)
  v.co=rib.matrix_world.inverted()@q
rib.data.update()
rng=random.Random(218)
chips=[o for o in active() if o.name.startswith(('Z02C_Chip','Z02C_Flake'))]
for j,m in enumerate(sorted({o.data for o in chips},key=lambda m:m.name)):
 for v in m.vertices:
  x,y,z=v.co
  v.co.x=x*(1+.22*sin(y*3.2+j)+.14*cos(z*4+j))+.16*z
  v.co.y=y*(1+.14*sin(x*4+j))+.08*sin(z*3+j)
  v.co.z=z*(.84+.19*cos(j))+.11*y-.075*x+.075*sin(3*x+2*y+j)
for o in chips:
 x,y,z=o.location
 source=min((151,166,183,188,192),key=lambda k:abs(y-k))
 o.rotation_euler.z=.6*(y-source)+rng.uniform(-.72,.72)
 o.scale.y*=rng.uniform(1.07,1.44)
 o.scale.x*=rng.uniform(.71,1.18)
 o.scale.z*=.85+max(0,-x-4)*.05
 o.location.z+=.05*o.scale.z
update()
# Anchor each clast to the uppermost exposed toe below its original seat.
bvh=[world_bvh_and_aabb(o) for o in active() if o not in chips and 'SNOW' not in o.name and o.name.startswith(('Z02','TERRAIN','GEO_'))]
for o in chips:
 x,y,z=o.location
 hits=[q.z for t,_ in bvh for q,_,_,_ in [t.ray_cast((x,y,z+1.7),(0,0,-1))] if q]
 if hits:o.location.z=max(hits)-.39*o.scale.z
update()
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
  cap=1+.16*cos(3*a+1.1)+.095*sin(5*a-.2)+.06*cos(7*a-.38)
  prev=z0;end=0
  for t in range(1,37):
   f=cap*t/36
   zz=surface(x+u*f,y+v*f,prev+.48)
   if zz is None or abs(zz-prev)>.36:break
   prev=zz;end=f
  radii.append(end*.94)
 if min(radii)<.08:print(name,'radius',min(radii));return False
 for _ in range(27):
  radii=[min(v,(radii[k-1]+2*v+radii[(k+1)%n])*.25) for k,v in enumerate(radii)]
 verts=[(x,y,z0+depth),(x,y,z0-.29)]
 for j in range(1,rings+1):
  f=1-(1-j/rings)**1.32
  for k,(u,v) in enumerate(vec):
   xx=x+f*radii[k]*u;yy=y+f*radii[k]*v
   prev=z0 if j==1 else verts[2+2*((j-2)*n+k)+1][2]+.29
   zz=surface(xx,yy,prev+.92)
   if zz is None or abs(zz-prev)>1.23:print(name,'jump',zz,prev);return False
   slope=support.ray_cast((xx,yy,180),(0,0,-1))[1].z
   lee=.75+.25*cos(2*pi*k/n+.4)
   hollow=max(-.12,min(.19,(z0-zz)*.22))
   h=.017+(depth*(.72+.38*lee+.13*cos(xx*1.32-yy*.91))*(.36+.64*slope)+hollow)*(1-f**3.5)**1.20
   h+=.026*(1-f)*sin(yy*2.1+xx*.73)
   if j==rings-1:h+=.043*lee
   if j==rings:h=.004+.008*lee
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
 old.hide_viewport=False
 print(name,round(z0,2),tuple(round(q,1) for q in (max(p[i] for p in verts)-min(p[i] for p in verts) for i in range(3))),flush=True)
 return True
snowcol=bpy.data.collections['Z02B_SNOW_TEST']
for target,base,x,y,z,rx,ry,angle,depth in [
 ('Z02C_SNOW_09','Z02C_Bed_09',-17.7,199.3,25,5.5,7.6,-.03,.47),
 ('Z02C_SNOW_01','Z02C_Bed_01',-26.9,191.2,45,5.5,8.9,.45,.49),
 ('Z02B_SNOW_03_NorthLinkBench','Z02B_PRIM_05_NorthTransCliff_D02',-41.25,165.4,81,5.4,9.7,-.26,.51),
 ('Z02C_SNOW_04','Z02C_Bed_04',-15.4,192.5,24,4.3,6.9,.22,.44)]:
 support=world_bvh_and_aabb(O[base])[0]
 for dx,dy,factor in [(dx,dy,r) for r in (1,.91,.8) for dx,dy in [(0,0),(.38,-.22),(-.45,.16),(.55,.69),(0,-.7),(.2,1.2),(.6,-.3),(-.6,.85),(.91,.13)]]:
  if drift(target,x+dx,y+dy,z,rx*factor,ry*factor,angle,depth,56,6):break
 else:raise RuntimeError('no bank '+target)
# Wind scour on the other ledges. Keep contact rings in place.
for o in snowcol.objects:
 if o.name.startswith('Z02C_SNOW_') and not o.name.endswith(('09','01','04')):
  m=o.data
  for j in range(0,len(m.vertices),2):
   a,b=m.vertices[j:j+2]
   h=a.co.z-b.co.z-.29
   if h<.09:a.co.z-=.025
   else:a.co.z+=min(.12,h*.24)*sin(.92*a.co.y+.45*a.co.x)
  m.update()
def camera(name,eye,target,lens):
 d=bpy.data.cameras.new(name);d.lens=lens;d.clip_end=1500
 o=bpy.data.objects.new(name,d);s.collection.objects.link(o);o.location=eye
 o.rotation_euler=(Vector(target)-Vector(eye)).to_track_quat('-Z','Y').to_euler()
camera('R2_Seam_Profile',(-8,183,23),(-18,193,23),44)
camera('R2_Seam_High',(-5,197,36),(-18,193,23.5),47)
camera('R2_Bank_Structure',(13,133,56),(-30,170,39),25)
update()
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.resolution_percentage=100
print(count(),flush=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(F),compress=True)
