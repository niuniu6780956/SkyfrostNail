from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageStat
import hashlib,json,sys
root=Path(__file__).parent
d=root/'renders/stage_3a2b1c'
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
blend=root/'dragonspine_canyon_expansion_v3a2b1c.blend'
for file in d.glob('*_audit.json'):
 data=json.loads(file.read_text())
 assert data['blend_sha256']==sha(blend)
 data['stage']='3A.2B.1C'
 data['audit_source']='verify_stage_3a2b1b.py (B1B field names retained for compatibility)'
 if 'after_b1b_final' in data:data['after_b1c_final']=data.pop('after_b1b_final')
 file.write_text(json.dumps(data,indent=2))
def pair(name,paths,labels):
 out=Image.new('RGB',(2560,798),'#101c29')
 draw=ImageDraw.Draw(out)
 font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',28)
 for j,(file,label) in enumerate(zip(paths,labels)):
  im=Image.open(file).convert('RGB');im.thumbnail((1280,720))
  out.paste(im,(1280*j+(1280-im.width)//2,78+(720-im.height)//2))
  draw.text((1280*j+32,23),label,fill='#e1eeff',font=font)
 out.save(d/name)
pair('16.png',[d/'before.png',d/'optimized.png'],['B1B    /    1,430,968 tris','LOD    /    1,410,590 tris'])
pair('17.png',[d/'before.png',d/'current.png'],['B1B    /    West bank','B1C    /    West bank'])
a,b=[Image.open(d/f).convert('RGB') for f in ['before.png','optimized.png']]
print('MAE',ImageStat.Stat(ImageChops.difference(a,b)).mean)
if 'early' in sys.argv:sys.exit()
ref=Path(sys.argv[1])/'Entombed_City_-_Outskirts.png'
pair('LocalOnly_18.png',[ref,d/'02.png'],['Genshin Impact    /    Entombed City - Outskirts    /    HoYoverse','B1C    /    Valley study    /    different viewpoint'])
cams={f'{j:02}.png':f'Link_{j:02}' if j!=2 else 'Link_01' for j in range(1,16)}
cams.update({'current.png':'Z02B_CAM_13_Transition','toe.png':'Z02B_CAM_12_MountainFoot','rim.png':'Z02B_CAM_16_SnowClose_R'})
manifest={'sha256':sha(blend),'cycles':'CPU 6 spp OIDN','frames':{}}
for f,c in cams.items():
 im=Image.open(d/f);im.load();assert im.size==(1280,720)
 manifest['frames'][f]=dict(camera=c,sha256=sha(d/f))
manifest['comparisons']={'16':['before.png','optimized.png'],'17':['before.png','current.png'],'18':[ref.name,'02.png']}
(d/'frames.json').write_text(json.dumps(manifest,indent=2))
proof=Image.new('RGB',(1440,6*228),'#14212f')
draw=ImageDraw.Draw(proof)
for j,f in enumerate(list(cams)[:15]+['16.png','17.png','LocalOnly_18.png']):
 im=Image.open(d/f);im.thumbnail((478,201))
 x=j%3*480;y=j//3*228
 proof.paste(im,(x+(480-im.width)//2,y))
 draw.text((x+12,y+203),f'{j+1:02}    '+cams.get(f,'Comparison'),fill='#ccdeee',font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',17))
proof.save(d/'LocalOnly_index.jpg',quality=93)
