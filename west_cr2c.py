"""R2c. Local crest, snow contact and shear revisions from the saved R2b project."""
import sys,os,json,runpy
sys.path.insert(0,os.path.dirname(__file__))
import west_cr2a as a
from west_cr2a import *
from sculpt_cr2a import bell,ramp
from bpy_extras.object_utils import world_to_camera_view
R=root/'dragonspine_canyon_expansion_v3a2b1cr2b.blend'
P=root/'renders/stage_3a2b1cr2b'
F=root/'dragonspine_canyon_expansion_v3a2b1cr2c.blend'
D=root/'renders/stage_3a2b1cr2c'
L=D/'optimized.blend'
D.mkdir(exist_ok=True)
base.R,base.L,base.D,base.F,base.P=R,L,D,F,P
def save(n,d): (D/(n+'.json')).write_text(json.dumps(d,indent=2))
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
def start():
    assert sha(R)=='35172a3900529fdde2817dc0cd86c3442000927eddf20e3d646aa9f7e3edfa7f'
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


def reduce_inner(o,tree):
    m=o.data
    assert m.users==1
    bm=bmesh.new();bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    w=o.matrix_world
    candidates=[]
    for v in bm.verts:
        p=w@v.co
        r=max((p-w@e.other_vert(v).co).length for e in v.link_edges)
        q,n,idx,d=tree.find_nearest(p)
        if q and d>r+.25 and (p-q).dot(n)<0 and 3<=len(v.link_edges)<=8:
            if all((hit:=tree.ray_cast(p,u))[0] is not None and hit[1].dot(u)>0
                   for u in [Vector((1,.17,.38)),Vector((-.65,-1,-.42)),Vector((-.09,.35,1))]):
                candidates.append((d-r,v.index,r,v))
    bm.free()
    before=tris(m)
    # Test each closed fan independently. Its replacement diagonals stay inside the ball.
    old=[v.co.copy() for v in m.vertices]
    keep=[];locked=set()
    for margin,i,r,_ in sorted(candidates,reverse=True):
        if i in {63,208,220,176,164,177,137,218,84,185,155} or tuple(old[i]) in locked:continue
        bm=bmesh.new();bm.from_mesh(m)
        v=next(v for v in bm.verts if v.co==old[i])
        near={tuple(e.other_vert(v).co) for e in v.link_edges}
        bmesh.ops.dissolve_verts(bm,verts=[v],use_face_split=False)
        bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
        test=m.copy();bm.to_mesh(test);test.update()
        if tris(test)==tris(m)-2 and clean(audit_mesh_topology(test)):
            bm.to_mesh(m);m.update();locked.update(near)
            keep.append((margin,i,r))
        bpy.data.meshes.remove(test);bm.free()
        if len(keep)==44:break
    print(o.name,before,tris(m),len(keep),audit_mesh_topology(m),flush=True)
    assert clean(audit_mesh_topology(m)) and before-tris(m)==2*len(keep)
    return dict(before=before,after=tris(m),margin_index_radius=keep)
def optimize():
    start()
    parent=objs()['Z02B_GEO_Core_WestSouth_Sculpted']
    assert clean(audit_mesh_topology(parent.data))
    tree=world_bvh_and_aabb(parent)[0]
    save('reduction',{n:reduce_inner(objs()[n],tree) for n in [north,mid]})
    write(L)

def rock(o,src):
    m=o.data;bm=bmesh.new();bm.from_mesh(m)
    bypos={tuple(v.co):v for v in bm.verts}
    orig={i:bypos.get(p) for i,p in enumerate(src)}
    pairs=[(176,63),(220,63),(220,208),(164,63),(177,63),(177,137)]
    edges=[bm.edges.get((orig[i],orig[j])) for i,j in pairs]
    assert all(edges)
    before=set(bypos)
    bmesh.ops.subdivide_edges(bm,edges=edges,cuts=3,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
    w=o.matrix_world;inv=w.inverted()
    extra=[v for v in bm.verts if tuple(v.co) not in before]
    print('added vertices',len(extra),flush=True)
    moves=[]
    # Use inclined beds, an erosion recess and an asymmetric break across the front.
    for v in extra:
        p=w@v.co
        x,y,z=p
        if o.name==north:
            t=z-74.1-.38*(x+42)
            mask=ramp((78.55-z)/1.8)*ramp((z-68.45)/2.3)
            d=mask*(.89*bell(t-.65,2.1)-.27*bell(t+1.9,1.55))
            d*=ramp((x+45.6)/2.8)*ramp((-36.7-x)/2.7)
            offset=Vector((.42*d,-d,.18*d))
        else:
            t=z-66.6+.42*(y-139)
            mask=ramp((70.7-z)/2)*ramp((z-60)/1.9)
            d=mask*(.94*bell(t-.75,1.92)-.26*bell(t+1.7,1.36))
            d*=ramp((y-135.1)/2.2)*ramp((145-y)/2.8)
            offset=Vector((d,-.27*d,.19*d))
        moves.append((v,v.co.copy(),inv.to_3x3()@offset))
    old=tris(m)
    for k in (1.,.8,.6,.4,.25):
        for v,p,off in moves:v.co=p+off*k
        bm.normal_update()
        for v in extra:
            for e in v.link_edges:e.smooth=e.calc_face_angle(0)<(.44 if o.name==north else .34)
        bm.to_mesh(m);m.update()
        if clean(audit_mesh_topology(m)):break
        print(k,audit_mesh_topology(m),flush=True)
    else:raise ValueError(o.name)
    bm.free()
    return dict(before=old,after=tris(m),strength=k)
def detail(o,offsets):
    m=o.data
    assert m.users==1
    for i,delta in offsets.items():
        m.vertices[i].co+=o.matrix_world.inverted().to_3x3()@Vector(delta)
    m.update()
    assert clean(audit_mesh_topology(m)),o.name
    return offsets
def build():
    start()
    pts={n:[tuple(v.co) for v in objs()[n].data.vertices] for n in (north,mid)}
    load(L)
    stats={n:rock(objs()[n],pts[n]) for n in (north,mid)}
    # Lower the exposed snow-wall triangle at the change in slope, easing its neighbours.
    stats[bench]=detail(objs()[bench],{i:(0,0,z) for i,z in
        [(394,-.014),(396,-.058),(398,-.061),(400,-.015),(339,-.019),(340,-.024)]})
    assert not measure_snow_rim_sawtooth(objs()[bench])
    # Recess the toe at the snow intersection and splay the intermediate fracture.
    stats[shear]=detail(objs()[shear],{
        35:(-.31,-.14,.02),36:(-.32,-.13,.08),37:(.10,.06,-.18),38:(.05,.09,-.05),
        46:(-.04,.02,.04),47:(.16,-.06,.13),48:(.13,-.09,.04),26:(.036,.05,.05)})
    print(stats,flush=True)
    assert count()['scene']<=1273068
    save('edit',stats)
    write(F)
def preview():
    load(F)
    apply_vis_mode_b1b('full_snow')
    bpy.context.scene.render.use_persistent_data=True
    for n in sys.argv[sys.argv.index('--')+2:]:
        render_cam(cam(n),str(root.parent/('trialc_'+n+'.png')),960,540,4)
def job(n):
    runpy.run_path(str(root/(n+'_cr2.py')),run_name='__main__')
if __name__=='__main__':
    task=sys.argv[sys.argv.index('--')+1]
    if task=='optimize':optimize()
    elif task=='build':build()
    elif task=='lod':
        a.D,a.P,a.L,a.load=D,P,L,load
        a.lod_views()
    elif task=='preview':preview()
    elif task=='inspect':
        start();save('rays_before',base.rays());job(task)
    elif task=='final':job('render')
    else:job(task)
