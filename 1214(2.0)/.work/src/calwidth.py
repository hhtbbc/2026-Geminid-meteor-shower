
from matchpsf import *
from grade import emission,deep
def over_cut(id):
    t=dict(np.load('cache/trace'+id+'.npz'))
    psf=json.load(open('cache/stellarpsf.json'))[id]
    rec={a['id']:a for a in json.load(open('cache/records.json'))}[id]
    def width(x,step):
        y=x.max(0)
        ok=np.flatnonzero((y>.38*y.max()) & (y<=np.percentile(y[y>0],99.99)*1.1))
        t=np.median((x[:,ok]>=.5*y[None,ok]).sum(0)*step)
        w=np.median((x[:,ok]>=.12*y[None,ok]).sum(0)*step)
        return np.round([float(t),float(w),float(y.max())],2).tolist()
    # sample the measured point response of unsaturated stars near this locus
    q=np.array(rec['display_xy'])
    p=q.mean(0);tangent=unit(q[1]-q[0]);normal=tangent[::-1]*[-1,1]
    s=np.load('cache/mix'+B+'.npy')
    loc=s[s[:,10]>10,1:3]
    loc=loc[np.argsort(norm(loc-p))[:66]]
    pts=np.rint(loc).astype(int)
    dx,dy=np.mgrid[-11:12,-11:12]
    n=normal[0]*dx+normal[1]*dy
    img=raw(B)
    a=img[pts[:,1,None,None]+dy,pts[:,0,None,None]+dx].astype('f')-512
    keep=(a.max((1,2))<14500)&(a.max((1,2))>1000)
    a=a[keep]
    a=a-np.median(a[:,np.hypot(dx,dy)>8.4],axis=1)[:,None,None]
    # collapsed normal profiles, each star fitted independently
    sh=[]
    for m in a:
        def cost(x):
            yc=np.stack([dx-x[0],dy-x[1]],-1)
            q0=(yc@normal)/x[2]
            q1=(yc@tangent)/x[3]
            return (np.exp(-.5*(q0*q0+q1*q1))*x[4]-m+x[5]).ravel()
        res=least_squares(cost,[0.,0.,2.,2.,m.max(),0],loss='soft_l1',f_scale=250)
        if res.success and np.all(abs(res.x[:2])<1.8) and .75<res.x[2]<4:sh.append(res.x[2]*2.355)
    print(id,'nearby unsat stars',len(sh),'FWHM',np.round(np.percentile(sh,[25,50,75]),3),'rmax',int(np.max(norm(loc-p))))
    dy,dx=np.mgrid[-25:25.01:.25,-int(t['L']):int(t['L'])+1]
    q=warp(id,B,observed(t,dx[0]))
    inside=((q>=0)&(q<size(B))).all(1)
    scores=[]
    for iters in [12,37,66,120,250]:
        m,sig,n=optical(t,psf,iters)
        f=m[:,inside]@REC709;scaled=width(f,psf['normal_scale']/4)
        props=deep();props.update(meteor=.69*(12./iters)**.177,mpow=1.17)
        w=width(emission(m[:,inside].astype('f'),id,props)@REC709,psf['normal_scale']/4)
        scores.append([int(n),*scaled,*w])
    print(scores)
    return dict(nstars=len(sh),fwhm_percentiles=np.percentile(sh,[25,50,75]).tolist(),scores=scores)
if __name__=='__main__':
    json.dump({id:over_cut(id) for id in INUSE},open('cache/width-eval.json','w'),indent=2)

