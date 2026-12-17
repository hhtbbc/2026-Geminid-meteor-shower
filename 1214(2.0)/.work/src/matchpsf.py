from meteorpsf import *
def optical(t,psf,n=12):
    # pad and oversample ONLY the coordinate normal to the observed trace to avoid phase quantisation.
    raw=t['soft']@REC709
    r,c=raw.shape
    y,x=np.mgrid[:4*(r-1)+1,:c].astype('f')
    obs=np.maximum(0,ndi.map_coordinates(raw,np.stack((y*.25,x)),order=3))
    obs=obs*(raw.sum(0)/np.maximum(obs.sum(0)*.25,1.e-6))[None,:]
    fac=psf['normal_scale']
    sigma=min(.97*psf['source_psf'],np.sqrt(max(.001,psf['source_norm_sigma']**2-(1.23/fac)**2)))
    scale=sigma*4
    iters=int(round(n*min(fac/3.4,1.25)))
    def blur(a):return ndi.gaussian_filter1d(a,scale,axis=0)
    est=obs.copy()
    for j in range(iters):
        step=blur(np.minimum(2.2,obs/np.maximum(blur(est),.025)))
        est*=step
    # Integrated longitudinal flux is re-applied per sensor column, retaining
    # fluctuations from the RAW even where transverse deconvolution would amplify mottling.
    # Never use a theoretical line profile in place of measured transverse light.
    fx=est.sum(0)
    rel=ndi.gaussian_filter1d(est,4.35,axis=1)/np.maximum(ndi.gaussian_filter1d(fx,4.35),.001)[None,:]
    est=.24*est+.76*rel*fx[None,:]
    # keep faint wings from the same exposure; no analytic line/kernel replaces the samples
    f0=est*.947+obs*.053
    f0*=np.minimum(1.,obs/.075)
    f0*=raw.sum(0)/np.maximum(f0.sum(0)*.25,1.e-6)
    cc=t['actual_rgb']
    color=cc/(cc@REC709)[:,None].clip(.1)
    return f0[...,None]*color[None,:,:],sigma,iters
def mapped(id,psf,n=12):
    t=dict(np.load('cache/trace'+id+'.npz'))
    f0,sigma,iters=optical(t,psf,n)
    soft=win(id)
    left,top=int(soft['x']),int(soft['y'])
    h,w=soft['mask'].shape
    y,x=np.mgrid[top:top+h,left:left+w]
    q=gridref(B,id[:4],np.dstack([x,y]),step=7)
    xy=(q-t['p'])@rot(t['a']).T
    xx=xy[:,:,0];yy=xy[:,:,1]
    c=np.interp(xx,-t['L']+np.arange(len(t['axis'])),t['axis'])
    rgb=cv.remap(f0,(xx+t['L']).astype('f'),((yy-c)*4+f0.shape[0]//2).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
    rgb=np.maximum(0,rgb)
    rgb[soft['mask']<.002]=0
    z=rgb@REC709
    rgb[z<.02]=0
    alpha=np.clip(soft['mask']*np.minimum(1.,z/20.),0,1)
    np.savez_compressed('cache/mapped'+id,x=left,y=top,mask=alpha,rgb=rgb)
    print(id,'deconv',round(sigma,3),iters,'flux ratio',round(float(z.sum()/(soft['rgb']@REC709).sum()),4),'peak',round(float(z.max()),1))
    return dict(sigma=float(sigma),iter=iters,peak=float(z.max()),ratio=float(z.sum()/(soft['rgb']@REC709).sum()))
def remap(n=94):
    psf=json.load(open('cache/stellarpsf.json'))
    runs={'9873':97,'9742':100,'0139':109,'0479':120}
    rec={id:mapped(id,psf[id],runs.get(id,n)) for id in INUSE+WEAK}
    json.dump(rec,open('cache/psfmatch.json','w'),indent=1)
def mdata(id):return dict(np.load('cache/mapped'+id+'.npz'))
if __name__=='__main__':remap()

