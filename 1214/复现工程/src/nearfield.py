
"""Local sky-to-sky check around six events, in native source pixels.
Align patches of background stars, ignoring magnitude and excluding the meteor.
Assess the transform as fitted. Never apply an ad hoc shift to the trails.
"""
from metrics import *
from difference import patchsky,fromfull
from scipy.optimize import minimize
from scipy.ndimage import map_coordinates,gaussian_filter,maximum_filter
import cv2 as cv
def trial(id,other=False):
    r=readjs('audit-records')[id]
    k=id[:4]
    s=np.load('cache/checked'+k+'.npy')
    t=dict(np.load('cache/trace'+id+'.npz'))
    qb=np.load('cache/curves-xy.npz')[id+'_base']
    qb=qb[np.isfinite(qb).all(1)]
    tree=cKDTree(qb)
    # Independent faint-star sampling from the detector map of the background frame.
    # Real flux only; no model star image is used.
    p=pts(B)
    a=np.load('cache/mix'+B+'.npy')
    b=np.load('cache/mix'+k+'.npy')
    loc=tree.query(p[:,:2])[0]
    base_training=cKDTree(a[(a[:,7]==1)&(a[:,8]==1),1:3])
    fish_training=cKDTree(b[(b[:,7]==1)&(b[:,8]==1),1:3])
    selection=(loc>65)&(loc<1200)&(p[:,3]>=4.75)
    star=p[selection]
    # Use full measured subpixel reference centres in the background frame.
    refined=centroid(B,star)[:,:2]
    src=warp(B,k,refined)
    isolation=(base_training.query(refined)[0]>10)&(fish_training.query(src)[0]>4)
    if other:selection=isolation
    else:selection=np.ones(len(star),bool)
    refined=refined[selection]
    src=src[selection];star=star[selection]
    # sample the local contrast of fish RAW around each predicted star centre
    x0,y0=np.floor(src.min(0)-40).astype(int)//2*2
    x1,y1=np.ceil(src.max(0)+40).astype(int)//2*2
    # Direct measurement in linear 2x2 Bayer blocks
    block=raw(k)[y0:y1,x0:x1].astype('f')-512
    a=cv.resize(block,None,fx=.5,fy=.5,interpolation=cv.INTER_AREA)
    h=gb(a,.48)-gb(a,3.1)
    y,x=np.mgrid[-8.:8.2:.4,-8.:8.2:.4].astype('f')
    f=(src-[x0+.5,y0+.5])*.5
    g=np.stack([x,y],-1)*.5
    samples=cv.remap(h,(f[:,None,None,:]+g).reshape(len(f),-1,2).astype('f'),None,cv.INTER_CUBIC)
    d=samples.reshape(len(src),*x.shape)
    far=np.hypot(x,y)>5.
    med=np.median(d[:,far],axis=1)
    scale=np.maximum(15,np.std(d[:,far],axis=1))
    z=(d-med[:,None,None])/scale[:,None,None]
    # Reject by proximity to bright stationary objects or streaks on the fish sensor
    mask=patchsky(k)
    v=np.rint(fromfull(src)).astype(int)
    ok=(cv.erode(mask,np.ones((10,10),'u1'))[v[:,1],v[:,0]]==1)
    ok&=(np.max(np.abs(z[:,far]),1)<7.)
    z=z[ok]; ref=refined[ok]; source=src[ok]
    # points selected by base brightness only. In particular do not discard points
    # by their position residual in the validation image.
    w=np.minimum((np.maximum(star[ok,2],1.)/np.median(star[ok,2]))**.63,4)
    def stack(ix):
        if not len(ix):return
        pr=np.clip(z[ix],-3.5,11.)
        return (w[ix]@pr.reshape(len(ix),-1)).reshape(x.shape)/np.sum(w[ix])
    def offset(st):
        if st is None:return
        i,j=np.unravel_index(st.argmax(),x.shape)
        q=np.array([x[i,j],y[i,j]])
        for kk in range(7):
            weight=np.exp(-((x-q[0])**2+(y-q[1])**2)/(2*1.66**2))*np.maximum(st,0)
            q=np.array([(x*weight).sum(),(y*weight).sum()])/(1.e-9+weight.sum())
        return q
    ids=np.arange(len(z));st=stack(ids)
    delta=offset(st)
    # return typical linearised shift in the background pixel system
    delta_base=warp(k,B,source+delta)-ref
    vec=np.median(delta_base,0)
    depth=float(st.max()/max(.02,np.std(st[far])))
    rnd=np.random.default_rng(int(k)+int(other)*2026)
    # local sensitivity to specific reference stars, not a confidence interval
    sub=[]
    for m in range(100):
        keep=rnd.choice(ids,len(ids),replace=True)
        shift=offset(stack(keep))
        sub.append(shift)
    subset=np.percentile(norm(np.array(sub)-delta),[50,90]).tolist()
    print(id,'spare' if other else 'all',len(z),'contrast',round(depth,2),'delta (fish)',delta.round(3),'base',vec.round(2),'sens.',np.round(subset,3),'peak',round(float(st.max()),2))
    return dict(points=len(z),peak_to_surround_std=depth,offset_source_xy=delta.tolist(),approx_offset_base_xy=vec.tolist(),resample_sensitivity_p50p90_source_px=subset,mean_profile_peak=float(st.max()),excluded_training_points=other)
def compute():
    results={}
    for id in INUSE:results[id]={'joint':trial(id),'unused':trial(id,True)}
    dump('cache/nearfield.json',results)
if __name__=='__main__':compute()

