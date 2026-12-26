import sys,os
sys.path.insert(0,os.path.dirname(__file__))
from link_common import *
from render_stage_3a2b02 import render_cam
from render_stage_3a2b1b import apply_vis_mode_b1b
draft='draft' in sys.argv
p=D/'draft' if draft else D
p.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(C))
s=bpy.context.scene

s.cycles.use_denoising=not draft
s.render.use_persistent_data=True
if not draft:
 import hashlib
 check=json.loads((D/'snow_physics_audit.json').read_text())
 assert check['blend_sha256']==hashlib.sha256(C.read_bytes()).hexdigest() and check['summary']['overall']=='PASS'
 assert not json.loads((D/'support.json').read_text())['unanchored']
 assert json.loads((D/'frozen_asset_integrity_audit.json').read_text())['overall_frozen_integrity']
 if 'only' not in sys.argv:render_cam(objs()['Z02B_CAM_13_Transition'],str(D/'current.png'),1280,720,6)
apply_vis_mode_b1b('full_snow')
O=objs()
def render(cam,name):
 render_cam(cam,str(p/(name+'.png')),*( (416,234,1) if draft else (1280,720,6)))
for i in range(1,16):
 if i==2:continue
 if 'only' in sys.argv and str(i) not in sys.argv:continue
 render(O['Link_%02d'%i],'%02d'%i)

if 'only' not in sys.argv:
 render(O['Z02B_CAM_12_MountainFoot'],'toe')
 render(O['Z02B_CAM_16_SnowClose_R'],'rim')
for m in bpy.data.materials:
 if m.node_tree:
  for n in m.node_tree.nodes:
   if n.type=='BSDF_PRINCIPLED':
    color=next((v for k,v in [('Snow',(.83,.9,.97)),('Rock',(.15,.21,.29)),('Geology',(.24,.32,.41)),('Terrain',(.53,.65,.76))] if k in m.name),None)
    if color:
     for link in list(n.inputs['Base Color'].links):m.node_tree.links.remove(link)
     n.inputs['Base Color'].default_value=(*color,1)
render(O['Link_01'],'02')
