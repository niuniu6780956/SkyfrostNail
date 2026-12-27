import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr2 import *
from verify_canyon_expansion_v3a2b02 import get_peak_rss_mb
from render_stage_3a2b02 import render_cam
from render_stage_3a2b1b import apply_vis_mode_b1b
from hashlib import sha256
mode=sys.argv[sys.argv.index('--')+1]
file={'lod':L}.get(mode,F)
if mode=='final':
 a=json.loads((D/'snow_physics_audit.json').read_text())
 assert a['blend_sha256']==sha256(F.read_bytes()).hexdigest() and a['summary']['overall']=='PASS'
 assert json.loads((D/'frozen_asset_integrity_audit.json').read_text())['overall_frozen_integrity']
 assert not json.loads((D/'support.json').read_text())['unanchored']
 assert not json.loads((D/'geology_connection_audit.json').read_text())['summary']['floating_rocks']
 assert json.loads((D/'counts.json').read_text())['R2']['full_snow_instances']<=1500000
bpy.ops.wm.open_mainfile(filepath=str(file))
s=bpy.context.scene
s.render.use_persistent_data=True
O=objs()
p=D if mode=='final' else D/mode
p.mkdir(exist_ok=True)
def shot(camera,name):
 path=p/(name+'.png')
 if mode!='draft' and path.exists() and path.stat().st_mtime>file.stat().st_mtime:return
 samples=12 if mode=='final' and name in ['06','07','08','09','10','11','12','rim','side'] else 6
 w,h,n=(640,360,2) if mode=='draft' else (1920,1080,samples)
 dt=render_cam(O[camera],str(path),w,h,n)
 peak,rss=get_peak_rss_mb()
 with (p/'timing.jsonl').open('a') as f:
  print(json.dumps(dict(file=name,camera=camera,samples=n,seconds=dt,peak_rss_mb=peak,rss_mb=rss,hash=sha(path),blend=sha(file))),file=f)

apply_vis_mode_b1b('full_snow')
for i in {'pre':[6,8,11,13],'lod':[1,3,8,11,13],'draft':[8,6,7,3,4,9,10,11,12,13,15]}.get(mode,[8,11,12,13,3,6,7,4,9,10,15,1,5,14]):
 shot('Link_%02d'%i,'%02d'%i)
if mode=='final':
 apply_vis_mode_b1b('full_snow')
 for old in ('R1_SNOW_ExitTerrace','SNOW_3A2AR_FG_Terrace','SNOW_3A2AR_Mid_Ledge'):O[old].hide_render=True
 shot('Z02B_CAM_13_Transition','current')
 apply_vis_mode_b1b('full_snow')
if mode!='lod':
 shot('R2_Seam_Profile','side')
 shot('R2_Bank_Structure','fusion')
 shot('R2_Seam_High','high')
 shot('Z02B_CAM_12_MountainFoot','toe')
 shot('Z02B_CAM_16_SnowClose_R','rim')
if mode=='final':
 for m in bpy.data.materials:
  if m.node_tree:
   for n in m.node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED':
     color=next((v for k,v in [('Snow',(.83,.9,.97)),('Rock',(.15,.21,.29)),('Geology',(.24,.32,.41)),('Terrain',(.53,.65,.76))] if k in m.name),None)
     if color:
      for link in list(n.inputs['Base Color'].links):m.node_tree.links.remove(link)
      n.inputs['Base Color'].default_value=(*color,1)
 shot('Link_01','02')
