"""Verify the independently downloaded LFS object, then optionally bundle a local review copy."""
from pathlib import Path
from hashlib import sha256
import json, zipfile, subprocess, sys

def digest(f):return sha256(f.read_bytes()).hexdigest()
def git(*args):return subprocess.check_output(['git',*args],text=True).strip()
def read(f):return json.loads(f.read_text(encoding='utf8'))
p=Path('renders/stage_3a2b1cr2d')
r=p.parent/'stage_3a2b1cr2c'
files=[Path('dragonspine_canyon_expansion_v3a2b1cr2d.blend')]
data={}
for path in files:
    h=digest(path)
    assert h in git('show','HEAD:'+path.as_posix())
    verify=Path('.git/lfs-verify-r2d/objects')/h[:2]/h[2:4]/h
    assert digest(verify)==h
    data[path.as_posix()]={'sha256':h,'bytes':verify.stat().st_size,'remote_readback_matches':True}
print(data)
if '--lfs' in sys.argv:
    (p/'lfs.json').write_text(json.dumps(data,indent=2))
    sys.exit()
assert read(p/'lfs.json')==data
branch=git('branch','--show-current')
commit=git('rev-parse','HEAD')
assert branch=='stage-3a2b1c-r2-final-west-fusion'
assert git('ls-remote','origin','refs/heads/'+branch).split()[0]==commit
assert not git('status','--porcelain')
for folder,n in [(r,21),(p,21)]:
    frames=read(folder/'frames.json')['frames']
    assert len(frames)==n
    for name,v in frames.items():assert digest(folder/(name+'.png'))==v[1]
for name,f in read(p/'index.json'):assert (p/f).is_file(),name
assert read(p/'surface_checks.json')['final']==digest(files[0])==read(p/'recheck.json')['blend_sha256']
for name in ['01','03','08','11','12','13','rim']:
    assert (r/('perf_'+name+'.jpg')).exists() and (r/'lod'/(name+'.png')).exists()
for name in [*read(p/'frames.json')['frames'],'eye']:
    for folder in [p,r]:assert (folder/(name+'.png')).exists()
    assert (p/('compare_'+name+'.jpg')).exists()
assert len(list(p.glob('crop_*.png')))==15
assert digest(p/'eye.png')==read(p/'eye.json')['hash']
assert digest(files[0])==read(p/'eye.json')['blend']
files+=[f for f in p.rglob('*') if f.is_file() and not f.name.endswith('blend1')]
files+=list(Path('.').glob('*.py'))+[Path('STAGE_3A2B1CR2D_REPORT.md'),Path('dragonspine_canyon_expansion_v3a2b1cr2c.blend'),
        Path('.gitattributes'),Path('renders/stage_3a2b1b/baseline_lock_v3a2b1b.json'),
        Path('renders/stage_3a2b1b/performance_baseline_breakdown.json'),r/'frames.json',r/'snow_physics_audit.json',
        r/'support.json',r/'inventory.json',r/'eye.json',r/'eye.png',r/'regression.json',r/'recheck.json']
files+=[r/(n+'.png') for n in read(r/'frames.json')['frames']]
files+=[r/'optimized.blend',r/'lod_regression.json',r/'counts.json',r/'lfs.json',r/'surface_checks.json']
files+=list(r.glob('perf_*.jpg'))+[f for f in (r/'lod').iterdir() if f.is_file()]
files=sorted(set(files))
summary=dict(branch=branch,commit=commit,lfs_independent_fetch=data,files={f.as_posix():digest(f) for f in files})
out=Path('../SkyfrostNail-B1C-R2d.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=2) as z:
    for f in files:z.write(f)
    z.writestr('delivery.json',json.dumps(summary,indent=2))
with zipfile.ZipFile(out) as z:
    assert z.testzip() is None
    for f,h in summary['files'].items():assert sha256(z.read(f)).hexdigest()==h
    print('verified',len(z.namelist()),out.stat().st_size,commit)
summary['zip_sha256']=digest(out)
Path('../B1C-R2d-delivery.json').write_text(json.dumps(summary,indent=2))
print(summary['zip_sha256'])
