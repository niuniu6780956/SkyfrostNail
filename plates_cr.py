"""Read native Cycles outputs, verify file hashes, make comparison plates without editing the panels."""
from pathlib import Path
import sys,hashlib,json
from PIL import Image,ImageDraw,ImageFont,ImageStat,ImageChops
import numpy as np
root=Path(__file__).parent
p=root/'renders/stage_3a2b1cr'
R=root/'dragonspine_canyon_expansion_v3a2b1cr.blend'
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return json.loads((p/(f+'.json')).read_text())
def save(f,d): (p/(f+'.json')).write_text(json.dumps(d,indent=2))
def img(f):
 im=Image.open(p/(f+'.png')).convert('RGB')
 assert im.size==(1920,1080)
 return im
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',34)
def plate(a,b,title,left,right):
 out=Image.new('RGB',(3840,1180),'#102031')
 d=ImageDraw.Draw(out)
 for i,(f,label) in enumerate([(a,left),(b,right)]):
  if isinstance(f,Path):
   im=Image.open(f).convert('RGB');im.thumbnail((1920,1080))
  else:im=img(f)
  out.paste(im,(1920*i+(1920-im.width)//2,100+(1080-im.height)//2))
  d.text((1920*i+42,30),label,font=font,fill='#e7f2fa')
 out.save(p/(title+'.png'))
def compare(a,b):
 A=img(a);B=img(b)
 return dict(rgb_mae=ImageStat.Stat(ImageChops.difference(A,B)).mean)
def metrics(f):
 arr=np.asarray(img(f)).mean(axis=2)
 # Identical image-space rectangles on B1C and B1C-R; a tonal diagnostic, not a geometry pass criterion.
 if f.endswith('06'):crop=arr[113:300,1430:1610]
 else:crop=arr[330:775,725:1620]
 return dict(pixels=crop.size,under_48=int((crop<48).sum()),p05=float(np.percentile(crop,5)))
if 'lod' in sys.argv:
 plate('pre/current','lod/current','16','B1C   /   1,425,214','LOD   /   1,336,022')
 plate('pre/06','lod/06','LOD_detail','B1C   /   Link 06','LOD   /   Link 06')
 save('regression',{f:compare('pre/'+f,'lod/'+f) for f in ['current','06']})
 print(read('regression'));sys.exit()
for path in p.glob('*_audit.json'):
 d=json.loads(path.read_text())
 assert d['blend_sha256']==digest(R)
 d['stage']='3A.2B.1C-R'
 d['audit_source']='verify_stage_3a2b1b.py (legacy field names)'
 if 'b1b0_lod1_optimization' in d:
  d.pop('b1b0_lod1_optimization');d['current_breakdown']=read('counts')
 if 'after_b1b_final' in d:d['after_b1cr_final']=d.pop('after_b1b_final')
 path.write_text(json.dumps(d,indent=2))
plate('pre/current','current','17','B1C   /   Z02B 13','B1C-R   /   Z02B 13')
for f in ['06','08','11','13']:
 plate('pre/'+f,f,'compare_'+f,'B1C   /   Link '+f,'B1C-R   /   Link '+f)
save('seam_diagnostics',{f:metrics(f) for f in ['pre/06','06','pre/08','08']})
if 'partial' in sys.argv:sys.exit()
plate(Path(sys.argv[1])/'Entombed_City_-_Outskirts.png','02','LocalOnly_18','HoYoverse   /   Entombed City - Outskirts','B1C-R   /   visual reference, different camera')
frames={f'{i:02}':f'Link_{i if i!=2 else 1:02}' for i in range(1,16)}
frames.update(current='Z02B_CAM_13_Transition',toe='Z02B_CAM_12_MountainFoot',rim='Z02B_CAM_16_SnowClose_R')
q=read('compare')
for cam in frames.values():assert q['baseline'][cam]==q['final'][cam]
manifest={'engine':'Cycles CPU 6 spp / AgX / OIDN','size':[1920,1080],'sha256':digest(R),'frames':{}}
out=Image.new('RGB',(1560,6*319),'#102031')
dr=ImageDraw.Draw(out);small=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',19)
for k,f in enumerate(frames):
 im=img(f)
 manifest['frames'][f]=[frames[f],digest(p/(f+'.png'))]
 x=(k%3)*520;y=(k//3)*319
 out.paste(im.resize((516,290),Image.Resampling.LANCZOS),(x,y))
 dr.text((x+12,y+292),f+'    '+frames[f],font=small,fill='#d7edff')
out.save(p/'index.jpg',quality=95)
save('frames',manifest)
