from ridge import *
from inspect_candidates import RAD
def startend(id,show=False):
    z,n,c,u=prof(id);p,a,L=pick(id)
    x=np.arange(-L,L+1)
    # continuous moderate evidence interval near seed with small gaps
    aa=ndi.gaussian_filter1d(z,2.6)
    core=np.maximum(aa,0)
    d=ndi.maximum_filter1d(core,12)
    support=ndi.label(d>2.15)[0]
    j=np.argmax(d-.16*abs(x))
    j=L if support[L] else j
    locs=np.flatnonzero(support==support[j])-L
    lo=int(locs.min()+3);hi=int(locs.max()-4)
    t=np.arange(max(-L,lo),min(hi+1,L))
    q=p+np.stack((t,c[L+t]),1)@rot(a)
    sky=skyward(id[:4],q)
    b=unit(np.cross(sky[0],sky[-1]))
    of=np.degrees(np.arcsin(b@RAD))
    vals=warp(id[:4],B,q)
    inside=((vals>=0)&(vals<size(B))).all(1)
    ok=vals[inside]
    q0=lum(directed(u,2.,1.)) if u.ndim==3 else directed(u,2.,1.)
    core0=np.maximum(0,aa[t+L])
    grad=max(4,min(10,len(t)//6))
    dif=np.percentile(core0,[98])[0]
    drop=max(core0[:grad].mean(),core0[-grad:].mean())/dif
    total=np.nanmax(d)
    txt=''
    if show:txt=' '.join(str(int(r)) for r in aa[t[0]+L:t[-1]+L:9])
    print(f'{id:6s} {lo:4d} {hi:4d} {len(t):3d}  {of:6.2f} {total:5.1f}  {drop:.2f}',(' '.join(str(q.round().astype(int)) for q in ok[[0,-1]]) if len(ok) else 'out'),txt)
    return [lo,hi]
if __name__=='__main__':
    rec={id:startend(id,id in ['0177','9742','9873','0139','0479','0048p','9889p','0316b','0551b','0497b','0479b']) for id in SEEDS}
    # Independent check of raw CFA confirms a break between a tiny speck and 9955.
    # Retain the signed measurements but exclude the disconnected speck from both cuts.
    if rec['9955'][0]<-80:
        print('9955 measured endpoint review',rec['9955'],'to',[-80,rec['9955'][1]])
        rec['9955'][0]=-80
    json.dump(rec,open('cache/spans.json','w'),indent=1)
