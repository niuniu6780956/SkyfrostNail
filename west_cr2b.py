"""R2b. Local crest, snow contact and shear revisions from the saved R2a project."""
import sys,os,json,runpy
sys.path.insert(0,os.path.dirname(__file__))
import west_cr2a as a
from west_cr2a import *
from sculpt_cr2a import bell,ramp
from bpy_extras.object_utils import world_to_camera_view
R=a.F
P=a.D
L=a.L
F=root/'dragonspine_canyon_expansion_v3a2b1cr2b.blend'
D=root/'renders/stage_3a2b1cr2b'
D.mkdir(exist_ok=True)
base.R,base.L,base.D,base.F,base.P=R,L,D,F,P
def save(n,d): (D/(n+'.json')).write_text(json.dumps(d,indent=2))
def start():
    assert sha(R)=='4b417fad76d888ecb27955e5ddbd400bbad08a64b6c7209d920ff80cbef3674d'
    load(R)
def cam(k):
    return objs()[read('frames',P)['frames'][k][0]]
def ray(k):
    s=bpy.context.scene
    g=bpy.context.evaluated_depsgraph_get()
    c=cam(k)
    aa,b,cc,d=c.data.view_frame(scene=s)
    def cast(x,y):
        p=d.lerp(aa,x/850).lerp(cc.lerp(b,x/850),y/(850*9/16))
        ok,q,n,i,o,_=s.ray_cast(g,c.location,(c.matrix_world.to_3x3()@p).normalized())
        return [o.name,i,*[round(t,3) for t in q],round((q-c.location).length,4)] if ok else []
    return cast

north='Z02B_PRIM_05_NorthTransCliff_D02'
mid='Z02B_PRIM_04_MidEscarpProw_D02'
bench='Z02B_SNOW_03_NorthLinkBench'
shear='Z02C_Shear08'
def crest(q,i):
    x,y,z=q
    t=x+.25*(y-162)
    # retreat at the exposed south tip, crossing the bench obliquely
    strip=ramp((z-70)/8)*ramp((173-y)/7)
    drop=-2.25*bell(t+47.35,2.45)-.83*bell(t+40.5,1.6)+.31*bell(t+37.3,1.35)
    q.z+=strip*drop
    q.y+=ramp((162-y)/2.4)*ramp((z-71)/6)*(.71*bell(t+47,2.2)-.35*bell(t+44,1.5))
    q.x+=.32*strip*bell(t+46.7,1.5)*ramp((162-y)/1.4)
    if i==218:q.y-=1.08
    if i==220:q.y-=.59
    if i==177:q.x+=.73
    return q
def split(q,i):
    x,y,z=q
    t=y+.24*(x+32)
    lip=ramp((z-57)/12)*ramp((x+42)/8)
    q.z+=lip*(-2.44*bell(t-135,2.45)+.72*bell(t-139.5,1.68)-1.42*bell(t-142.4,1.63))
    q.x+=lip*(.82*bell(t-138.7,1.95)-.68*bell(t-134.2,1.8))
    q.y+=lip*.47*bell(t-142.7,2.35)
    if i==218:q.x+=.96
    if i==211:q.z+=.6
    if i==232:q.z+=.42
    if i==176:q.z-=.38
    return q
def bevel(q,i):
    # Regrade the exposed first two sections of the shear. Preserve the bed under snow 04.
    d={14:(.53,.05,.08),15:(1.01,.06,.08),16:(1.19,.08,.12),17:(1.27,.03,.1),
       18:(1.02,.12,-.08),19:(.35,0,-.13),26:(-.15,-.16,.13),27:(-.14,-.18,.19),
       28:(-.23,.14,.11),29:(-.02,.21,-.1),37:(-.18,-.09,.05),38:(-.16,-.13,.11),
       39:(-.21,-.16,.14)}
    return q+Vector(d.get(i,(0,0,0)))
def deform(name,op,strength):
    o=objs()[name];m=o.data
    assert m.users==1
    w=o.matrix_world.copy();inv=w.inverted()
    old=[v.co.copy() for v in m.vertices]
    target=[inv@op(w@v.co,v.index) for v in m.vertices]
    for k in [1.,.85,.7,.55,.4,.28]:
        for v,p,q in zip(m.vertices,old,target):
            if (p-q).length>.00005:v.co=p.lerp(q,k*strength)
        m.update()
        if clean(audit_mesh_topology(m)):break
    else:raise AssertionError(name)
    print(name,k*strength,flush=True)
    return dict(strength=k*strength,moved=sum((v.co-p).length>.00005 for v,p in zip(m.vertices,old)))
def restore_drift(before,after):
    o=objs()[bench];m=o.data
    assert m.users==1 and len(m.vertices)==506
    def h(tree,q):
        p=tree.ray_cast((q.x,q.y,84),(0,0,-1))[0]
        return p.z if p else None
    xy={}
    for v in m.vertices:xy.setdefault(tuple(v.co[:2]),[]).append(v)
    top=sorted([max(vs,key=lambda v:v.co.z) for vs in xy.values()],key=lambda v:v.index)
    assert len(top)==337
    contact=[]
    for j,v in enumerate(top):
        q=o.matrix_world@v.co
        z0,z1=h(before,q),h(after,q)
        if z0 is None or z1 is None:continue
        dz=z1-z0
        for p in xy[tuple(v.co[:2])]:p.co.z+=dz
        # Feather the upper skin through the support. Leave the buried base intact.
        ring=(j+55)//56
        x,y,z=q
        lee=ramp((172-y)/2.8)*ramp((x+45.5)/1.8)
        if 2<=ring<=5:v.co.z+=.11*bell(y-168,1.28)*bell(x+37.7,1.05)
        if ring==6:
            v.co.z-=lee*(.063+.019*cos(2.4*y-.55*x)+.055*bell(y-165.5,.47))
            contact.append([v.index,round(z-z0,4),round((o.matrix_world@v.co).z-z1,4)])
        elif ring==5:
            v.co.z+=lee*(.028*sin(y*1.83+.49*x)-.022)
        elif ring>=2:
            v.co.z+=lee*(.068*bell(y-165.4,1.4)-.024*bell(x+40.3,1.3))
    m.update()
    print('rim',measure_snow_rim_sawtooth(o),audit_mesh_topology(m),flush=True)
    assert clean(audit_mesh_topology(m)) and not measure_snow_rim_sawtooth(o)
    return contact
def build():
    start()
    before=world_bvh_and_aabb(objs()[north])[0]
    stats={n:deform(n,fn,g) for n,fn,g in [(north,crest,1),(mid,split,1),(shear,bevel,1)]}
    after=world_bvh_and_aabb(objs()[north])[0]
    stats[bench]=restore_drift(before,after)
    assert count()['scene']==1273068
    write(F)
    save('edit',stats)
def preview():
    load(F)
    apply_vis_mode_b1b('full_snow')
    bpy.context.scene.render.use_persistent_data=True
    for n in sys.argv[sys.argv.index('--')+2:]:
        render_cam(cam(n),str(root.parent/('trialb_'+n+'.png')),960,540,4)
def job(n):
    runpy.run_path(str(root/(n+'_cr2.py')),run_name='__main__')
if __name__=='__main__':
    task=sys.argv[sys.argv.index('--')+1]
    if task=='build':build()
    elif task=='preview':preview()
    elif task=='inspect':
        start();save('rays_before',base.rays());job(task)
    elif task=='final':job('render')
    else:job(task)
