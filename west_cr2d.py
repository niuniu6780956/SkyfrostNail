"""R2d. Local crest, snow contact and shear revisions from the saved R2c project."""
import sys,os,json,runpy
sys.path.insert(0,os.path.dirname(__file__))
import west_cr2a as a
from west_cr2a import *
from sculpt_cr2a import bell,ramp
from bpy_extras.object_utils import world_to_camera_view
R=root/'dragonspine_canyon_expansion_v3a2b1cr2c.blend'
P=root/'renders/stage_3a2b1cr2c'
F=root/'dragonspine_canyon_expansion_v3a2b1cr2d.blend'
D=root/'renders/stage_3a2b1cr2d'
L=P/'optimized.blend'
D.mkdir(exist_ok=True)
base.R,base.L,base.D,base.F,base.P=R,L,D,F,P
def save(n,d): (D/(n+'.json')).write_text(json.dumps(d,indent=2))
def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
def start():
    assert sha(R)=='03534e19ba031963c7659f12b23a3ee6bbd6322d24d3a976b1898f066fca8ca7'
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



def revise(o,offsets,creases,blend):
    m=o.data
    assert m.users==1
    bm=bmesh.new();bm.from_mesh(m)
    bm.verts.ensure_lookup_table()
    inv=o.matrix_world.inverted().to_3x3()
    for i,delta in offsets.items():bm.verts[i].co+=inv@Vector(delta)
    bm.normal_update()
    record=[]
    for i,j in creases+blend:
        e=bm.edges.get((bm.verts[i],bm.verts[j]))
        if e is None:raise ValueError((i,j))
        e.smooth=(i,j) in blend
        record.append([i,j,e.smooth,round(math.degrees(e.calc_face_angle()),3)])
    bm.to_mesh(m);m.update();bm.free()
    assert clean(audit_mesh_topology(m)),o.name
    return dict(world_offsets_m=offsets,edges_i_j_smooth_angle=record)

def build():
    start()
    stats={}
    # Open the pointed return of the old fracture. The six crest points and snow bed stay put.
    stats[north]=revise(objs()[north],{
        655:(-.05,-.07,-.19),654:(-.04,-.15,.12),658:(.04,.06,-.27),
        651:(-.12,.09,.39),657:(-.06,-.26,.19),653:(.07,-.14,.02),
        659:(-.19,-.10,-.12),660:(-.14,-.07,.05),652:(-.04,-.24,.18)},
        [(655,658),(658,651),(651,659)],[(213,655),(654,655),(654,658),(213,658)])
    # Pull out the middle bed, recess its weathered foot, and let the crest taper into the east return.
    stats[mid]=revise(objs()[mid],{
        663:(.16,-.17,-.13),666:(.79,-.19,-.05),659:(.55,-.18,.24),
        658:(.06,-.13,-.39),667:(.17,.04,-.27),668:(.29,-.03,.34),
        662:(-.18,.12,.19),665:(-.18,.09,.15),660:(.06,.02,.48),
        661:(.55,.06,-.21),664:(.59,.06,-.26),669:(.22,.03,.08),
        674:(.16,-.03,.18),675:(.29,-.09,-.04)},
        [(663,666),(666,659),(659,668),(665,660),(660,669)],[(662,663),(658,659),(661,662)])
    assert count()['scene']==1272980
    save('edit',stats)
    write(F)
def preview():
    load(F)
    apply_vis_mode_b1b('full_snow')
    bpy.context.scene.render.use_persistent_data=True
    for n in sys.argv[sys.argv.index('--')+2:]:
        render_cam(cam(n),str(root.parent/('triald_'+n+'.png')),960,540,4)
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
