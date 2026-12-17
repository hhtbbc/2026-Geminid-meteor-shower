"""A second detector check. Four Bayer planes, matched directions set by the original extraction.
Measured contrast is a diagnostic only, not a post-selection probability.
"""
from metrics import *
from photometry import XTRA,rot,pick,gridref,nearest,throughput,sens
from ridge import getaxis,correct
def evaluate(id):
    k=id[:4]
    p,a,L=pick(id)
    extra={'8246b':(-22,55),'9192c':(-59,36),'8636b':(-11,11),'8953b':(-55,46),'9192b':(-14,14),'9204c':(-14,14),'9207b':(-14,14)}
    if id in extra:
        lo,hi=extra[id]
        axis=getaxis(id)
    else:
        lo,hi=SUPPORT[id]
        axis=np.load('cache/trace'+id+'.npz')['axis']
    # More conservative end guard. No trace brightness or colors from the extracted image are used.
    x=np.arange(lo,hi+1)
    y=np.arange(-65,66)
    dx,dy=np.meshgrid(x,y)
    q=p+np.stack([dx,dy+axis[dx+L]],axis=-1)@rot(a)
    def plane(j,s):
        arr=sens(j)
        low=(np.floor(s.min((0,1))*.5)-8).astype(int)*2
        high=(np.ceil(s.max((0,1))*.5)+9).astype(int)*2
        u,v=low;u1,v1=high
        m=arr[v:v1,u:u1].astype('f')-512
        sub=(s-low).astype('f')
        planes=[cv.remap(m[b::2,c::2],(sub-(c,b)).astype('f')*.5,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT) for b in range(2) for c in range(2)]
        return np.stack(planes,-1)
    native=plane(k,q)
    def process(a):return a-gb(a,7)
    ref=[]
    for j in nearest(k,10):
        pos=gridref(k,j,q,7)
        z=plane(j,pos)
        ref.append(process(z)*throughput(k)/throughput(j))
    model=np.median(np.stack(ref),axis=0)
    # Different background, interpolation, width and sample size from extraction
    photo=process(native)-model
    mdir=np.zeros(4)
    t=ndi.gaussian_filter1d(photo.mean(1),1.55,axis=0)
    adjacent=t[(abs(y)>=8)&(abs(y)<=54)]
    sn=(t[65]-np.median(adjacent,axis=0))/np.maximum(1.,np.std(adjacent,axis=0))
    profile=ndi.gaussian_filter1d(photo,1.5,axis=0)
    luma=profile@np.float32([.19,.30,.30,.21])
    z=ndi.gaussian_filter1d(luma,2.,axis=1)
    sel=(abs(y)>=8)&(abs(y)<=54)
    coverage=np.mean(z[65]>np.std(z[sel]))
    peak=np.max(z[65])/np.std(z[sel])
    vec=np.mean(z,1)
    conc=(vec[65]-np.mean(vec[sel]))/np.std(vec[sel])
    mean_color=t[65]
    peakcolor=np.max(ndi.gaussian_filter1d(photo,2.,axis=1)[65],axis=0)
    print(id,round(conc,1),round(coverage,2),round(peak,1),sn.round(1),'avg',mean_color.round())
    return dict(id=id,test_span=[lo,hi],positive_coverage=float(coverage),peak_contrast=float(peak),channel_contrast_RGGB=sn.tolist(),cross_contrast=float(conc),mean_rg_gb=mean_color.tolist(),peak_rg_gb=peakcolor.tolist(),raw_background_grad=np.round(np.median(native[:12],axis=(0,1))-np.median(native[-12:],axis=(0,1)),2).tolist())
def verify():
    ids=EVENTS+WEAK+[t for t in XTRA if t not in SUPPORT]
    stats={i:evaluate(i) for i in ids}
    dump('cache/multichannel.json',stats)
    obs=[('9192b','9204c'),('9204c','9207b')]
    for i,j in obs:
        dp=pick(j)[0]-pick(i)[0]
        dt=times(j[:4])-times(i[:4])
        print('link',i,j,'pixels/s',round(float(norm(dp)/dt),3),'xy angle',round(float(np.degrees(np.arctan2(*dp[::-1]))%180),1))
if __name__=='__main__':verify()
