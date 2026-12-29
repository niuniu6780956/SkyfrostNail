"""Camera-space diagnostics for the original ROI, local crease, and rim (0-255 RGB)."""
from plates_cr2b import *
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
    stats={'R2a':analyze(prev),'R2b':analyze(d)}
    print(stats)
    if 'rim' in stats['R2b']: write('focus.json',stats)
