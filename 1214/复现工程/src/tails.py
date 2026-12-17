
"""Independent 19-frame Bayer end-segment check. Does not generate pixels."""
from metrics import *
from ridge import prof
def evaluate_tail(i,seg):
    t=dict(np.load('cache/trace'+i+'.npz'))
    lo,hi=min(a for a,b in seg),max(b for a,b in seg)
    xx=np.arange(lo,hi+1);y=np.arange(-65,66)
    q=observed(t,xx)[None,:]+y[:,None,None]*rot(t['a'])[1]
    def sr(j,q):
        b=raw(j)
        tl=np.floor(np.min(q,axis=(0,1))*.5).astype(int)-6
        br=np.ceil(np.max(q,axis=(0,1))*.5).astype(int)+7
        v=b[tl[1]*2:br[1]*2,tl[0]*2:br[0]*2].astype('f')-512
        return np.stack([cv.remap(v[i::2,k::2],((q-[k,i])*.5-tl).astype('f'),None,cv.INTER_LINEAR) for i in range(2) for k in range(2)],-1)
    z=sr(i[:4],q)
    nei=nearest(i[:4],19)
    aligned=[sr(j,gridref(i[:4],j,q,step=4)) for j in nei]
    d=z-np.median(aligned,axis=0)
    d=d-gb(d,9)
    a=ndi.gaussian_filter1d(d,1.35,axis=0)
    details=[]
    for x0,x1 in seg:
        p=a[:,(xx>=x0)&(xx<x1)].mean(1)
        p-=np.median(p,axis=0)
        v=p.mean(1)
        s=np.std(p[abs(y)>7],axis=0)
        details.append(dict(lo=x0,hi_exclusive=x1,channel_contrast_RGGB=(p[65]/s).tolist(),contrast=float(v[65]/np.std(v[abs(y)>7])),peak_row=int(v.argmax()-65)))
        print(i,x0,x1,np.round(p[65]/s,1),np.round(v[65]/np.std(v[abs(y)>7]),2),v.argmax()-65)
    return details
def diagnostics():
    segment={}
    segment['9955']=[(-105,-96),(-92,-83),(-90,-85),(-84,-78),(-78,-73),(-74,-65)]
    segment['9742']=[(-65,-52),(-52,-43),(-42,-30),(-30,-21),(-49,-25)]
    for i in ['9844','0064','0177']:
        lo,hi=SUPPORT[i]
        segment[i]=[(a,a+8) for a in [lo-4,lo+4,lo+12,lo+20,hi-28,hi-20,hi-12,hi-4]]
    out={i:evaluate_tail(i,g) for i,g in segment.items()}
    dump('cache/end-contrast.json',out)
def safety():
    out={}
    for i in EVENTS:
        t=dict(np.load('cache/trace'+i+'.npz'))
        x=np.arange(t['lo'],t['hi']+1)
        coord=observed(t,x)
        ii,jj=np.round(coord.T).astype(int)
        dy,dx=np.mgrid[-5:6,-5:6]
        p=np.unique(np.stack(np.broadcast_arrays(ii[:,None,None]+dx,jj[:,None,None]+dy),-1).reshape(-1,2),axis=0)
        p=p[cKDTree(coord).query(p)[0]<=3.5]
        s=raw(i[:4])[p[:,1],p[:,0]]
        sat=s>=16383
        count=np.bincount((p[sat,0]%2+2*(p[sat,1]%2)),minlength=4)
        out[i]={'samples':len(s),'clip_RGGB':count.tolist(),'saturated_count':int(sat.sum()),'highest_code':int(s.max())}
        if i in INUSE:
            d=mdata(i)
            v=d['rgb']@REC709
            out[i]['components_above_0.5pct']=cv.connectedComponents((v>.005*v.max()).astype('u1'))[0]-1
        print(i,len(s),count,s.max())
    dump('cache/clip-samples.json',out)
if __name__=='__main__':diagnostics();safety()

