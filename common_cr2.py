import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr import *
from hashlib import sha256
P=D
D=root/'renders/stage_3a2b1cr2'
D.mkdir(exist_ok=True)
L=D/'optimized.blend'
F=root/'dragonspine_canyon_expansion_v3a2b1cr2.blend'
def save(n,data):(D/(n+'.json')).write_text(json.dumps(data,indent=2))
def read(n):return json.loads((D/(n+'.json')).read_text())
def sha(f):return sha256(f.read_bytes()).hexdigest()
def rays():
 s=bpy.context.scene;g=bpy.context.evaluated_depsgraph_get()
 info={}
 for key,us,vs in [('08',[.69,.74,.78,.82,.86,.9,.94],[.43,.51,.57,.62,.68,.72,.76]),('06',[.35,.47,.56,.65],[.24,.39,.55,.7]),('03',[.15,.3,.46,.58,.7],[.29,.48,.65]),('10',[.2,.4,.58,.76],[.3,.53,.7]),('13',[.14,.32,.47,.62],[.34,.52,.68]),('rim',[.35,.5,.65],[.4,.6])]:
  c=objs()['Link_'+key if key!='rim' else 'Z02B_CAM_16_SnowClose_R']
  a=[]
  for v in vs:
   for u in us:
    d=c.matrix_world.to_3x3()@Vector((u-.5,(.5-v)*9/16,-c.data.lens/36))
    ok,q,n,idx,o,m=s.ray_cast(g,c.location,d.normalized())
    if ok:a.append([u,v,o.name,*[round(x,3) for x in q],round((q-c.location).length,3)])
  info[key]=a
 return info
if __name__=='__main__':
 bpy.ops.wm.open_mainfile(filepath=str(R))
 print(count())
 save('rays_before',rays())
 for o in active():
  if o.name.startswith('Z02B_SNOW'):print(o.name,center(o),list(o.data.vertices[0].co))
