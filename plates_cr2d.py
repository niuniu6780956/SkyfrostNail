"""Assemble native frames, matched pairs, crops and regression data. Python + Pillow + numpy."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import hashlib, json, os, sys
import numpy as np

root = Path(__file__).resolve().parent
d = root/'renders/stage_3a2b1cr2d'
prev = d.parent/'stage_3a2b1cr2c'
refs = Path(os.getenv('SKY_ARCHIVE','D:/Projects/SkyfrostNail'))/'refs'
ink = '#112131'
ice = '#98d9dc'
def read(f):return json.loads(f.read_text(encoding='utf8'))
def write(f,data):(d/f).write_text(json.dumps(data,indent=2),encoding='utf8')
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def font(size):
    for name in ['segoeui.ttf','DejaVuSans.ttf']:
        try:return ImageFont.truetype(name,size)
        except OSError:pass
    return ImageFont.load_default()
def rgb(path):
    with Image.open(path) as im:return im.convert('RGB')
def panel(a,b,left,right,out):
    w,h=b.size
    sheet=Image.new('RGB',(2*w+6,h+70),ink)
    text=ImageDraw.Draw(sheet)
    for x,im,label in [(0,a,left),(w+6,b,right)]:
        if im.size!=b.size:im=ImageOps.pad(im,b.size,color=ink)
        sheet.paste(im,(x,70))
        text.text((x+22,12),label,font=font(32),fill=ice if x else 'white')
    if out.suffix=='.png':sheet.save(out,compress_level=3)
    else:sheet.save(out,quality=95,subsampling=0)
def diff(a,b):
    # Block SSIM with population moments, Rec.709 luma, 8x8 non-overlapping windows.
    def y(im):
        rgb=np.array(im,dtype=np.float32)
        return (.2126*rgb[:,:,0]+.7152*rgb[:,:,1]+.0722*rgb[:,:,2]).reshape(135,8,240,8)
    def mean(x):return x.mean(axis=(1,3),dtype=np.float64)
    x,z=y(a),y(b)
    u,v=mean(x),mean(z)
    ss=(2*u*v+6.5025)*(2*(mean(x*z)-u*v)+58.5225)
    ss/=(u*u+v*v+6.5025)*(mean(x*x)+mean(z*z)-u*u-v*v+58.5225)
    delta=np.abs(np.array(a,dtype=np.int16)-np.array(b,dtype=np.int16)).mean(2)
    return dict(rgb_mae=round(delta.mean(),4),p95_p99=np.percentile(delta,[95,99]).tolist(),
                pct_gt16=round(100*(delta>16).mean(),3),ssim_8x8=round(ss.mean(),5),
                worst_block_xy=[int(i*8) for i in np.unravel_index(ss.argmin(),ss.shape)[::-1]])
baseline=read(prev/'frames.json')
counts=read(d/'counts.json')
previous={r['file']:r for r in read(prev/'regression.json')['R2']['frames']}
assert baseline['sha256']==counts['R1']['sha256']
boxes={'03':(450,160,1410,700),'04':(60,90,1020,630),'06':(0,0,960,540),'07':(400,270,1360,810),'08':(960,330,1920,870),
       '09':(280,440,1240,980),'10':(600,270,1560,810),'11':(280,480,1240,1020),
       '12':(520,350,1480,890),'rim':(830,310,1790,850),'toe':(360,460,1320,1000),'high':(510,460,1470,1000)}
roi={'06':(1430,113,1610,300),'08':(725,330,1620,775)}
def dark(im,box):return int((np.array(im.crop(box)).mean(2)<48).sum())
def batch(stage,folder,expected):
    rows=[json.loads(r) for r in (folder/'timing.jsonl').read_text().splitlines() if r.strip()]
    rows=[r for r in rows if r['blend']==counts[stage]['sha256']]
    assert len(rows)==len(set(r['file'] for r in rows))==expected
    result={}
    for r in rows:
        n=r['file']
        file=folder/(n+'.png')
        assert sha(file)==r['hash']
        b=rgb(file)
        assert b.size==(1920,1080)
        if n not in baseline['frames']:continue
        camera,digest=baseline['frames'][n]
        src=prev/(n+'.png')
        assert sha(src)==digest and r['camera']==camera
        a=rgb(src)
        assert a.size==b.size
        result[n]=diff(a,b)
        if n in roi:result[n]['dark48']=[dark(a,roi[n]),dark(b,roi[n])]
        path=d/(('perf_' if stage=='LOD' else 'compare_')+n+'.jpg')
        assert previous[n]['samples']==r['samples']
        left='B1C-R2c   /   '+camera+'   /   %s spp'%r['samples']
        right=('LOD only' if stage=='LOD' else 'B1C-R2d')+'   /   '+camera+'   /   %s spp'%r['samples']
        if not path.exists() or path.stat().st_mtime<file.stat().st_mtime:
            panel(a,b,left,right,path)
        if stage=='R2' and n in boxes:
            panel(a.crop(boxes[n]),b.crop(boxes[n]),left,right,d/('crop_'+n+'.png'))
        if stage=='R2' and n=='04':
            for key,bounds in [('north',(380,60,860,330)),('mid',(170,455,650,725))]:
                panel(a.crop(bounds),b.crop(bounds),left.split('   /')[0],right.split('   /')[0],d/('crop_04_'+key+'.png'))
        if stage=='R2' and n=='08':
            panel(a.crop((0,0,960,540)),b.crop((0,0,960,540)),left,right,d/'crop_08_left.png')
    return dict(frames=rows,metrics=result,seconds=round(sum(r['seconds'] for r in rows),2),
                peak_rss_mb=max(r['peak_rss_mb'] for r in rows))

def index(items,name):
    w,h=576,324
    cols=3
    grid=Image.new('RGB',(cols*(w+20)+20,100+((len(items)+cols-1)//cols)*(h+62)),ink)
    dr=ImageDraw.Draw(grid)
    dr.text((20,18),'SKYFROSTNAIL    /    3A.2B.1C-R2d    +     WEST BANK    /    CYCLES',font=font(36),fill=ice)
    for i,(label,path) in enumerate(items):
        x,y=20+(i%cols)*(w+20),88+(i//cols)*(h+62)
        im=rgb(d/path)
        im.thumbnail((w,h),Image.Resampling.LANCZOS)
        grid.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
        dr.text((x,y+h+5),label,font=font(23),fill='white')
    grid.save(d/name,quality=94)

if __name__=='__main__':
    lod=read(prev/'lod_regression.json')
    assert len(lod['frames'])==7
    for r in lod['frames']:
        assert sha(prev/'lod'/(r['file']+'.png'))==r['hash'] and counts['LOD']['sha256']==r['blend']
    final=batch('R2',d,21)
    eye=read(d/'eye.json')
    oldeye=read(prev/'eye.json')
    assert eye['hash']==sha(d/'eye.png') and eye['blend']==counts['R2']['sha256']
    assert oldeye['hash']==sha(prev/'eye.png') and eye['selected']['eye']==oldeye['selected']['eye']
    assert rgb(d/'eye.png').size==(1920,1080)
    panel(rgb(prev/'eye.png'),rgb(d/'eye.png'),'B1C-R2c   /   Road eye','B1C-R2d   /   Road eye',d/'compare_eye.jpg')
    write('regression.json',dict(LOD=lod,R2=final,historical_dark_ROI_xyxy=roi,crops_xyxy=boxes))
    write('frames.json',dict(engine='Cycles CPU / AgX / OIDN',size=[1920,1080],sha256=counts['R2']['sha256'],
                            frames={r['file']:[r['camera'],r['hash']] for r in final['frames']}))
    names=['Canyon clay','Material study','West front','West side','Plan','North-south junction',
           'Fault face','Oblique seam','Seam profile','Toe erosion','Talus','Snow lip','Snow contact',
           'Human scale','Entrance','Up canyon','Snow rim','Foot slope','R2c LOD overview','R2c LOD close-up','Strike overview']
    paths=['01.png','02.png','03.png','04.png','05.png','compare_06.jpg','compare_07.jpg','compare_08.jpg',
           'side.png',*['compare_%02d.jpg'%i for i in range(9,14)],'14.png','15.png','compare_rim.jpg',
           'compare_toe.jpg','../stage_3a2b1cr2c/perf_01.jpg','../stage_3a2b1cr2c/perf_08.jpg','fusion.png']
    items=[('%02d    %s'%(i+1,label),path) for i,(label,path) in enumerate(zip(names,paths,strict=True))]
    extra=[('A    Seam from above','high.png'),('B    Transition','current.png')]
    if (d/'eye.png').exists():extra.append(('C    Seam at eye height','eye.png'))
    index(items+extra,'index.jpg')
    index([(r['file']+'   /   '+r['camera'],r['file']+'.png') for r in final['frames']]+
          extra[2:],'native_index.jpg')
    ref=refs/'Entombed_City_-_Outskirts.png'
    if ref.is_file():
        panel(rgb(ref),rgb(d/'02.png'),'Entombed City - Outskirts    /    project reference',
              'B1C-R2d    /    terrain study    /    different viewpoint',d/'LocalOnly_reference.jpg')
        index(items+[('22    Reference study','LocalOnly_reference.jpg')]+extra,'LocalOnly_index.jpg')
    write('index.json',items+[('22    Reference study (local only)','LocalOnly_reference.jpg')]+extra)
    print('Checked Cycles batches',lod['seconds'],final['seconds'],final['peak_rss_mb'])
