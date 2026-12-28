"""West bank R2 follow-up. Run with Blender -b -P west_cr2a.py -- <step>."""
import os,sys,runpy,json,hashlib,math,bmesh
from pathlib import Path
sys.path.insert(0,os.path.dirname(__file__))
import common_cr2 as base
from common_cr2 import bpy,Vector,root,sha,count,active,tris,objs
from verify_canyon_expansion_v3a2b02 import audit_mesh_topology,world_bvh_and_aabb
from verify_stage_3a2b1b import measure_snow_rim_sawtooth
from render_stage_3a2b1b import apply_vis_mode_b1b
from render_stage_3a2b02 import render_cam
from math import sin,cos,pi,exp

R=base.F
P=base.D
D=root/'renders/stage_3a2b1cr2a'
D.mkdir(exist_ok=True)
F=root/'dragonspine_canyon_expansion_v3a2b1cr2a.blend'
L=D/'optimized.blend'
def read(name,where=D):return json.loads((where/(name+'.json')).read_text())
def save(name,data):(D/(name+'.json')).write_text(json.dumps(data,indent=2))
def load(path):
    assert sha(R)=='554871bfe6e0c431504915e76c392dc02b37788ec5e4a3517a02afe75edc35f0'
    bpy.ops.wm.open_mainfile(filepath=str(path))
def write(f):
    bpy.context.view_layer.update()
    print('results',count(),flush=True)
    assert count()['scene']<=1275000
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
def clean(t):
    return t['is_closed_manifold'] and not any(t[k] for k in ('illegal_intra_mesh_self_intersections','degenerate_faces','inconsistent_normal_edges'))
def under(o,n,h,rings):
    # Keep the original upper triangles, outer wall and lower rim. Reconnect interior rings only.
    src=o.data
    assert len(src.vertices)==2+n*h*2 and src.users==1
    bm=bmesh.new()
    vs=[bm.verts.new(v.co) for v in src.vertices]
    for face in src.polygons:
        if any(i%2==0 for i in face.vertices):
            f=bm.faces.new([vs[i] for i in face.vertices])
            f.smooth=face.use_smooth
    for edge in src.edges:
        if edge.use_edge_sharp:
            e=bm.edges.get(tuple(vs[i] for i in edge.vertices))
            if e:e.smooth=False
    prev=None
    for j in rings:
        ring=[vs[3+2*((j-1)*n+i)] for i in range(n)]
        for i in range(n):
            face=[vs[1],ring[i],ring[i-1]] if prev is None else [prev[i-1],prev[i],ring[i],ring[i-1]]
            bm.faces.new(face).smooth=True
        prev=ring
    bmesh.ops.delete(bm,geom=[v for v in vs if not v.link_faces],context='VERTS')
    bmesh.ops.triangulate(bm,faces=bm.faces[:])
    bm.normal_update()
    m=bpy.data.meshes.new('A_'+src.name)
    bm.to_mesh(m);bm.free();m.update()
    for mat in src.materials:m.materials.append(mat)
    o.data=m
    if not clean(audit_mesh_topology(m)) or measure_snow_rim_sawtooth(o):
        o.data=src;bpy.data.meshes.remove(m)
        return False
    return True

def optimize():
    load(R)
    print('before',count())
    results={}
    for o in active():
        if not o.name.startswith(('Z02B_SNOW','Z02C_SNOW')) or o.name.startswith('Z02B_SNOW_02'):continue
        src=o.data
        n,h={1344:(56,6),720:(36,5),480:(30,4),864:(36,6)}[tris(src)]
        for rings in [list(range(h,0,-2))[::-1],list(range(1,h-1))+[h]]:
            if under(o,n,h,rings):
                results[o.name]=dict(original=tris(src),after=tris(o.data),kept_bottom_rings=rings,n=n,h=h,
                    top_vertices=[0]+list(range(2,2+2*n*h,2)))
                break
    save('reduction',results)
    write(L)

def inherit(job):
    # Bind the established R2 harness to this independent pair of files and its output directory.
    base.R,base.L,base.D,base.F,base.P=R,L,D,F,P
    if job=='inspect':
        load(R);save('rays_before',base.rays())
    runpy.run_path(str(root/(job+'_cr2.py')),run_name='__main__')

def preview():
    load(F)
    apply_vis_mode_b1b('full_snow')
    bpy.context.scene.render.use_persistent_data=True
    for n in sys.argv[sys.argv.index('--')+2:]:
        cam={'rim':'Z02B_CAM_16_SnowClose_R','toe':'Z02B_CAM_12_MountainFoot','fusion':'R2_Bank_Structure'}.get(n,'Link_'+n)
        render_cam(objs()[cam],str(root.parent/('trial_'+n+'.png')),736,414,3)

def lod_views():
    from verify_canyon_expansion_v3a2b02 import get_peak_rss_mb
    folder=D/'lod'
    audit=read('snow_physics_audit',folder)
    assert audit['blend_sha256']==sha(L) and audit['summary']['overall']=='PASS'
    load(L)
    bpy.context.scene.render.use_persistent_data=True
    apply_vis_mode_b1b('full_snow')
    for n in ['11','12','08','rim','01','03','13']:
        cam=read('frames',P)['frames'][n][0]
        src=next(row for row in read('regression',P)['R2']['frames'] if row['file']==n)
        file=folder/(n+'.png')
        if file.exists() and file.stat().st_mtime>L.stat().st_mtime:continue
        dt=render_cam(objs()[cam],str(file),1920,1080,src['samples'])
        peak,rss=get_peak_rss_mb()
        with (folder/'timing.jsonl').open('a') as f:
            print(json.dumps(dict(file=n,camera=cam,samples=src['samples'],hash=sha(file),blend=sha(L),
                                  seconds=dt,peak_rss_mb=peak,rss_mb=rss)),file=f)

if __name__=='__main__':
    task=sys.argv[sys.argv.index('--')+1]
    if task=='optimize':optimize()
    elif task=='build':
        load(L)
        from sculpt_cr2a import refine
        refine();write(F)
    elif task=='preview':preview()
    elif task=='lod':lod_views()
    elif task=='final':
        inherit('render')
    else:inherit(task)
