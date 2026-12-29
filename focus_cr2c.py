"""Camera-space diagnostics for the original ROI, local crease, and rim (0-255 RGB)."""
from plates_cr2c import *
def analyze(path):
    out={}
    im=rgb(path/'08.png')
    for name,box in [('08_original',roi['08']),('08_contact',(1300,445,1550,825))]:
        pixels=np.array(im.crop(box)).mean(2)
        out[name]=dict(box=box,dark48=dark(im,box),p01=float(np.percentile(pixels,1)),min=float(pixels.min()))
    if (path/'rim.png').exists():
        # Find narrow vertical intensity troughs. A line must be darker than both shoulders.
        box=(1160,590,1580,780)
        a=np.array(rgb(path/'rim.png').crop(box)).mean(2)
        valleys=np.minimum(a[:-10],a[10:])-a[5:-5]
        out['rim']=dict(box=box,vertical_offset=5,threshold=10,
                        pixels=int((valleys>10).sum()),columns=int((valleys>10).any(axis=0).sum()),
                        p99=float(np.percentile(valleys,99)))
    return out
if __name__=='__main__':
    stats={'R2b':analyze(prev),'R2c':analyze(d)}
    exact={}
    for f in sorted((d/'lod').glob('*.png')):
        a,b=[np.asarray(rgb(k),dtype=np.int16) for k in (f,prev/f.name)]
        delta=np.abs(a-b)
        exact[f.stem]=dict(nonidentical_pixels=int((delta>0).any(axis=2).sum()),max_channel_delta=int(delta.max()),rgb_mean=float(delta.mean()))
    assert len(exact)==7
    stats['lod_exact']=exact
    print(stats)
    if 'rim' in stats['R2c']: write('focus.json',stats)
