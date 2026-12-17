from extract import *
def stellar_psf(id):
    k=id[:4];p,a,L=pick(id)
    ds=np.load('cache/mix'+k+'.npy')
    ix=((ds[:,10]>12.)&(ds[:,9]<6.4))
    q=ds[ix,1:3]
    q=q[np.argsort(norm(q-p))[:48]]
    y,x=np.mgrid[-10:11,-10:11]
    source=raw(k)
    p0=np.rint(q/2).astype(int)*2
    peaks=source[p0[:,1,None,None]+y,p0[:,0,None,None]+x].max(axis=(1,2))
    q=q[peaks<14900]
    arc=np.dstack([x,y])@rot(a)
    values=np.stack([lum(readrgb(k,qp+arc)) for qp in q])
    bkg=np.median(values[:,np.hypot(x,y)>7.7],axis=1)
    f=values-bkg[:,None,None]
    kernel=f[:,:,6:15].mean(axis=2)
    ok=(kernel[:,8:13].max(axis=1)>340)
    normed=kernel[ok]/np.maximum(100,kernel[ok,8:13].max(1))[:,None]
    if not len(normed):return [0,0,0,0]
    profile=np.median(normed,axis=0)
    g=np.arange(-10,11)
    def fit(z):
        return z[0]*np.exp(-.5*((g-z[1])/z[2])**2)+z[3]-profile
    res=least_squares(fit,[1.,0,1.3,0.],loss='huber',f_scale=.05)
    return [int(len(normed)),float(res.x[2]),float(np.max(norm(q-p))),float(res.x[1])]
def scales(id):
    k=id[:4];p,a,L=pick(id)
    c=getaxis(id);t=dict(p=p,axis=c,L=L,a=a)
    y=observed(t,np.arange(-1,2))
    v=unit(y[-1]-y[0]);w=v[::-1]*[-1,1]
    xy=np.array([p-v,p+v,p-w,p+w])
    q=warp(k,B,xy)
    dx=(q[1]-q[0])/2;dy=(q[3]-q[2])/2
    return norm(dx),abs(dx[0]*dy[1]-dx[1]*dy[0])/norm(dx)
def allpsf():
    rec={}
    for id in INUSE+WEAK:
        n,sg,d,z=stellar_psf(id)
        sx,sy=scales(id)
        t=np.load('cache/trace'+id+'.npz')
        x=t['soft']@REC709
        profile=x.sum(1)/x.sum()
        orig=np.sqrt(((np.arange(len(profile))-len(profile)//2)**2*profile).sum())
        rec[id]=dict(sample=n,source_psf=sg,radius=d,cen=z,source_norm_sigma=orig,long_scale=sx,normal_scale=sy)
        print(id,n,np.round([sg,d,z,orig,sx,sy,sy*orig*2.35],2))
    json.dump(rec,open('cache/stellarpsf.json','w'),indent=1)
if __name__=='__main__':allpsf()
