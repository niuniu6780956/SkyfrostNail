"""Compare inherited camera and lamp state, shelf profile, rim support and seam depths."""
import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from west_cr2d import *
from collections import Counter
from bpy_extras.object_utils import world_to_camera_view

def xyz(v):return tuple(v)
def matrix(m):return tuple(tuple(r) for r in m)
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

def profile(source=None):
    o=objs()[north]
    out=[]
    for idx in (228,232,176,164,161,155,163,154):
        p=o.matrix_world@o.data.vertices[idx].co if source is None else o.matrix_world@min(o.data.vertices,key=lambda v:((o.matrix_world@v.co)-Vector(dict((i,p) for i,p,_ in source)[idx])).length).co
        uv=world_to_camera_view(bpy.context.scene,cam('04'),p)
        out.append((idx,list(p),[round(1920*uv.x,2),round(1080*(1-uv.y),2)]))
    return out
def dense():
    # Same full resolution image window, 2-pixel step. Both directions of the depth field matter.
    import numpy as np
    cast=ray('08')
    hits=Counter()
    z=[]
    for y in range(445,825,2):
        row=[]
        for x in range(1300,1550,2):
            r=cast((x+.5)*850/1920,(y+.5)*850/1920)
            hits[r[0]]+=1
            row.append(r[-1])
        z.append(row)
    z=np.array(z)
    return dict(roi=[1300,445,1550,825],step=2,hits=hits,depth_min_max_m=[float(z.min()),float(z.max())],
                depth_jump_pairs_over_25cm=[int((np.abs(np.diff(z,axis=k))>.25).sum()) for k in [0,1]],
                median_depth_m=round(float(np.median(z)),4))
def connectivity():
    return {n:[list(f.vertices) for f in objs()[n].data.polygons] for n in (bench,shear,north,mid)}
def facet():
    result={}
    for n,ids in [(north,(213,655,654,658,651,659)),(mid,(663,666,659,668,665,660))]:
        o=objs()[n]
        bm=bmesh.new()
        bm.from_mesh(o.data);bm.transform(o.matrix_world);bm.normal_update();bm.verts.ensure_lookup_table()
        points={}
        edges=[]
        for i in ids:
            v=bm.verts[i]
            x,y,_=world_to_camera_view(bpy.context.scene,cam('04'),v.co)
            points[i]=dict(world=list(v.co),uv_px=[round(x*1920,2),round((1-y)*1080,2)])
            for e in v.link_edges:
                j=e.other_vert(v).index
                if j in ids and i<j:edges.append([i,j,round(math.degrees(e.calc_face_angle()),2),e.smooth])
        bm.free()
        result[n]=dict(points=points,edge_angle_and_smooth=edges)
    return result
start()
initial=facet()
light=lighting()
cams=cameras()
visible=vis()
conn=connectivity()
old=survey()
oldprofile=profile()
prior=dense()
load(F)
assert cams==cameras() and light==lighting() and visible==vis()
assert conn==connectivity()
new=survey()
a0=old['08']['slot']
b0=new['08']['slot']
assert len(a0)==len(b0)
summary=dict(facet_before=initial,facet_after=facet(),parent=sha(R),final=sha(F),old_cameras=len(cams),same_face_indices=list(conn),
             unchanged_visibility_and_collections=len(visible),lighting=light,
             ray_grid=[80,45],profile_before=oldprofile,profile_after=profile(oldprofile),
             seam_before=prior,seam_after=dense(),slot_samples=len(a0),
             changed_slot_hits=sum(x!=y for x,y in zip(a0,b0)),before=old,after=new)
save('surface_checks',summary)
print('08 changed',summary['changed_slot_hits'],'of',len(a0),prior,summary['seam_after'])
