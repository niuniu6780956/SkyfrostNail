"""Independent comparison of R2, buried-skin pass and R2a using the saved projects."""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from west_cr2a import *
from collections import Counter
from bpy_extras.object_utils import world_to_camera_view

def xyz(v):return tuple(v)
def matrix(m):return tuple(tuple(r) for r in m)
def faces(o):
    # Identify upper skin and outer wall from the original paired vertices, then
    # locate by exact triangle coordinates in the simplified version.
    return Counter(tuple(sorted(xyz(o.data.vertices[i].co) for i in f.vertices))
                   for f in o.data.polygons if any(i%2==0 for i in f.vertices))
def lighting():
    s=bpy.context.scene
    v=s.view_settings
    return dict(world=s.world.name,world_color=xyz(s.world.color),view=v.view_transform,
                look=v.look,exposure=v.exposure,gamma=v.gamma,
                lamps={o.name:(matrix(o.matrix_world),o.data.type,o.data.energy,xyz(o.data.color))
                       for o in objs() if o.type=='LIGHT'})
def cameras():
    return {o.name:(o.data.name,matrix(o.matrix_world),o.data.type,o.data.lens,
                    o.data.sensor_fit,o.data.sensor_width,o.data.sensor_height,
                    o.data.shift_x,o.data.shift_y,o.data.clip_start,o.data.clip_end,
                    o.data.ortho_scale,o.data.dof.use_dof,o.data.dof.focus_distance,
                    o.data.dof.aperture_fstop) for o in objs() if o.type=='CAMERA'}
def vis():
    return {o.name:(o.hide_render,o.hide_viewport,sorted(c.name for c in o.users_collection)) for o in objs()}
def survey():
    s=bpy.context.scene
    apply_vis_mode_b1b('full_snow')
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    result={}
    for num in ['03','04','06','08','10','11','12','15','rim']:
        c=objs()['Link_'+num if num!='rim' else 'Z02B_CAM_16_SnowClose_R']
        a,b,cc,dd=c.data.view_frame(scene=s)
        hits=Counter()
        samples=[]
        for j in range(45):
            for i in range(80):
                u,v=(i+.5)/80,(j+.5)/45
                point=dd.lerp(a,u).lerp(cc.lerp(b,u),v)
                direction=c.matrix_world.to_3x3()@point
                ok,q,_,_,o,_=s.ray_cast(graph,c.location,direction.normalized())
                hits[o.name if ok else '(sky)']+=1
                if ok and num=='08' and .69<u<.95 and .42<v<.77:
                    check=world_to_camera_view(s,c,q)
                    assert abs(check.x-u)+abs(check.y-(1-v))<.0001
                    samples.append([i,j,o.name,round((q-c.location).length,4)])
        result[num]=dict(hits=hits,slot=samples)
    return result

load(R)
names=read('reduction')
upper={n:faces(objs()[n]) for n in names}
light=lighting()
cams=cameras()
visible=vis()
old=survey()
load(L)
assert cams==cameras() and light==lighting() and visible==vis()
totals={}
for name,required in upper.items():
    o=objs()[name]
    found=Counter(tuple(sorted(xyz(o.data.vertices[i].co) for i in f.vertices)) for f in o.data.polygons)
    assert not (required-found),name
    totals[name]=sum(required.values())
load(F)
assert cams==cameras() and light==lighting()
final=vis()
assert all(final[n]==item for n,item in visible.items())
new=survey()
a=old['08']['slot']
b=new['08']['slot']
assert len(a)==len(b)
summary=dict(parent=sha(R),lod=sha(L),final=sha(F),old_cameras=len(cams),
             unchanged_visibility_and_collections=len(visible),lighting=light,
             lod_exact_top_and_side_triangles=totals,ray_grid=[80,45],
             slot_samples=len(a),changed_slot_hits=sum(x!=y for x,y in zip(a,b)),
             before=old,after=new)
save('surface_checks',summary)
print('upper triangles',sum(totals.values()),'08 changed',summary['changed_slot_hits'],'of',len(a))
