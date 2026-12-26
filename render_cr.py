import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from common_cr import *
from render_stage_3a2b02 import render_cam
from render_stage_3a2b1b import apply_vis_mode_b1b
from hashlib import sha256
mode=sys.argv[sys.argv.index('--')+1]
file={'pre':C,'lod':LOD}.get(mode,R)
if mode=='final':
 a=json.loads((D/'snow_physics_audit.json').read_text())
 assert a['blend_sha256']==sha256(R.read_bytes()).hexdigest() and a['summary']['overall']=='PASS'
 assert json.loads((D/'frozen_asset_integrity_audit.json').read_text())['overall_frozen_integrity']
 assert not json.loads((D/'support.json').read_text())['unanchored']
 assert not json.loads((D/'geology_connection_audit.json').read_text())['summary']['floating_rocks']
 assert json.loads((D/'counts.json').read_text())['B1C-R']['full_snow_instances']<=1500000
bpy.ops.wm.open_mainfile(filepath=str(file))
s=bpy.context.scene
s.render.use_persistent_data=True
O=objs()
p=D if mode=='final' else D/mode
p.mkdir(exist_ok=True)
def shot(camera,name):
 path=p/(name+'.png')
 if mode!='draft' and path.exists() and path.stat().st_mtime>file.stat().st_mtime:return
 render_cam(O[camera],str(path),*((560,315,2) if mode=='draft' else (1920,1080,6)))
if mode!='draft':shot('Z02B_CAM_13_Transition','current')
apply_vis_mode_b1b('full_snow')
for i in {'pre':[6,8,11,13],'lod':[6],'draft':[6,7,8,9,10,11,12,13]}.get(mode,[6,7,8,9,10,11,12,13,1,3,4,5,14,15]):
 shot('Link_%02d'%i,'%02d'%i)
if mode=='final':
 shot('Z02B_CAM_12_MountainFoot','toe')
 shot('Z02B_CAM_16_SnowClose_R','rim')
 for m in bpy.data.materials:
  if m.node_tree:
   for n in m.node_tree.nodes:
    if n.type=='BSDF_PRINCIPLED':
     color=next((v for k,v in [('Snow',(.83,.9,.97)),('Rock',(.15,.21,.29)),('Geology',(.24,.32,.41)),('Terrain',(.53,.65,.76))] if k in m.name),None)
     if color:
      for link in list(n.inputs['Base Color'].links):m.node_tree.links.remove(link)
      n.inputs['Base Color'].default_value=(*color,1)
 shot('Link_01','02')
