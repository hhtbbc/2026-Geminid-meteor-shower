from colors import *
from scipy.interpolate import CubicSpline
# Conservative support on the observed profiles. Values are signed raw-pixel offsets in a local strip.
SUPPORT={'8235':(-201,181),'8246':(-71,77),'8248':(-82,139),'8385':(-58,64),'8415':(-72,165),
 '8542':(-86,167),'8543':(-36,49),'8575':(-77,112),'8619':(-68,102),'8636':(-74,162),'8778':(-249,206),
 '8953':(-53,41),'9009':(-87,139),'9022':(-92,140),'9067':(-44,54),'9073':(-63,64),'9131':(-221,231),
 '9153':(-67,111),'9173':(-28,21),'9192':(-33,23),'9204':(-36,59),'9207':(-50,20),'9222':(-43,43),
 '8235b':(-49,55),'9204b':(-35,28),'8543b':(-24,13),'8248b':(-53,14),'8248c':(-28,21)}
WEAK=['8543b','8248b','8248c']
EVENTS=[i for k in K for i in (k,k+'b',k+'c') if i in SUPPORT and i not in WEAK]
INUSE=['8385','8543','8575','8619','8953','9067','9131','9153','9192','9204','9204b','9207','9222']
WB=np.array([2.13,1,2.25],'f')
REC709=np.array([.2126,.7152,.0722],'f')
def smoothstep(v):
    t=np.clip(v,0.,1.)
    return t*t*(3-2*t)
def blurx(x,s):
    return ndi.gaussian_filter1d(x,s,axis=0)
@lru_cache(None)
def cfa_ccm():return ccm('8246')
def denoise(id):
    k=id[:4];p,a,L=pick(id)
    st=data(id)
    lo,hi=SUPPORT[id]
    c=getaxis(id)
    x=np.arange(-L,L+1);sel=(x>=lo)&(x<=hi)
    y=np.arange(-25,26)[:,None]
    # Only measured radiance passes through. The transverse profile is used to set weights, not to draw a streak.
    source=correct(straighten(st['source'],c,25))
    ref=straighten(st['reference'],c,25)
    rr=lum(source)
    sig=max(1.,scatter(directed(rr,3.4,1.15)[np.abs(y[:,0])>8]))
    local=directed(rr,3.4,1.15)
    sn=np.maximum(local[24:27].mean(0),0)/sig
    snmed=np.median(sn[sel])
    # actual width estimate, evaluate narrow masks conservatively
    flx=np.mean(rr[:,sel],axis=1)
    wpos=np.maximum(flx,0)*(abs(y[:,0])<=5)
    width=np.sqrt((wpos*y[:,0]**2).sum()/wpos.sum()).clip(1.08,2.5)
    longtaper=smoothstep(np.minimum(x-lo,hi-x)/min(5.,.08*(hi-lo)))
    support=smoothstep((width*3.15-abs(y))/(width*1.25))
    # near faint signal favour averaging along the trail
    den=directed(rr,2.9,.63)
    d0=directed(rr,1.25,.50)
    hiwt=smoothstep((sn-5)/23)
    if id=='8235':hiwt[:]=1
    val=den+(d0-den)*hiwt[None,:]
    # Local flux-normalized averaging across adjacent columns. This averages
    # measured transverse samples of this exposure; it never synthesizes a PSF.
    if id!='8235':
        amp=np.maximum(directed(rr,2.6,1.22)[24:27].mean(0),0)*longtaper
        weight=amp/np.maximum(amp.max(),1)
        den2=blurx(amp*weight,13.)
        near=ndi.gaussian_filter1d(val*weight[None,:],13.,axis=1)/np.maximum(den2[None,:],1.e-6)
        # Lower local rank only where photon noise dominates
        fn=near*amp[None,:]
        reliability=.095+.29*smoothstep((sn-8)/35)
        val=fn+(val-fn)*reliability[None,:]
        val=ndi.gaussian_filter1d(val,.8,axis=1)
    noise=sig*(.57+.31*hiwt)
    filt=np.maximum(val-noise[None,:]*.32,0)
    confidence=np.maximum(0,directed(val,2.1,.74))
    alpha=support*longtaper*np.clip((confidence/(sig*.90))**2/(1+(confidence/(sig*.90))**2),0,1)
    # quality gating and modest colour regularisation, use the trail's own running flux ratios
    w=smoothstep((2.55*width-abs(y))/width)
    rgb=np.sum(source*w[...,None],axis=0)
    whole=np.sum(rgb*longtaper[:,None],axis=0)
    whole=np.maximum(0.,whole)/max(lum(whole),1.)
    blur=11.0 if snmed>9 else 15.5
    flux=blurx(rgb*longtaper[:,None],blur)
    weight=np.clip(lum(flux)/(sig*17+1),0,20)
    mix=weight/(weight+1.05)
    if id in WEAK:mix*=.45
    coeff=np.maximum(flux/np.maximum(lum(flux)[:,None],.75*sig),.0)
    coeff=coeff*mix[:,None]+whole[None,:]*(1-mix[:,None])
    coeff/=np.maximum(lum(coeff)[:,None],.05)
    color=(coeff*WB)@cfa_ccm().T
    # gentle gamut protection in the brightest emission bands with no added glow
    Y=color@REC709
    color=Y[:,None]+(color-Y[:,None])*.80
    color=np.maximum(color,Y[:,None]*.045)
    masked=filt*alpha
    # PSF matching in intensity only. A small measured optical footprint remains at output.
    # 3 damped Richardson-Lucy iterations on the transverse axis
    rv=masked.copy()
    for iteration in range(3):
        ratio=masked/(ndi.gaussian_filter1d(rv,.80,axis=0)+1.e-5)
        rv*=ndi.gaussian_filter1d(np.minimum(ratio,2.4),.80,axis=0)
    final=np.maximum(.18*masked+.82*rv,0.)
    total=final[...,None]*color[None,:,:]
    ct=masked[...,None]*color[None,:,:]
    # empirical contrasts against adjacent strips
    wide=correct(straighten(st['source'],c,36))
    av=ndi.gaussian_filter1d(wide,1.35,axis=0)[:,sel].mean(1)
    t=lum(av);o=np.abs(np.arange(-36,37))>7
    contrast=(t[36]-np.mean(t[o]))/np.std(t[o])
    return dict(id=id,axis=c,p=p,a=a,L=int(L),lo=int(lo),hi=int(hi),strip=total.astype('f'),soft=ct.astype('f'),mask=alpha.astype('f'),width=float(width),contrast=float(contrast),whole=whole,actual_rgb=color.astype('f'),profile=sn)
def observed(t,x):
    r=CubicSpline(np.arange(-int(t['L']),int(t['L'])+1),t['axis'])
    return t['p']+np.stack([x,r(x)],axis=-1)@rot(t['a'])
def rawstrip(t,q,which='strip'):
    xy=(q-t['p'])@rot(t['a']).T
    x=xy[...,0];y=xy[...,1]
    c=np.interp(x,-t['L']+np.arange(len(t['axis'])),t['axis'])
    im=t[which]
    a=cv.remap(im,(x+t['L']).astype('f'),(y-c+(im.shape[0]-1)/2).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
    return a.clip(min=0)
def window(t,aligned):
    k=str(t['id'])[:4]
    x=np.linspace(t['lo'],t['hi'],401)
    p=observed(t,x);g=warp(k,B,p) if aligned else p
    ok=np.isfinite(g).all(1)
    if not ok.any():return
    margin=85 if aligned else 12
    w,h=size(B if aligned else k)
    left,top=np.maximum(0,np.floor(g[ok].min(0)-margin).astype(int))
    right,bottom=np.minimum([w,h],np.ceil(g[ok].max(0)+margin).astype(int))
    if right<=left or bottom<=top:return
    # work only in the local region of interest
    y,x=np.mgrid[top:bottom,left:right]
    q=np.dstack([x,y])
    if aligned:
        # Subpixel inverse remap of pixel centres in the base camera.
        q=gridref(B,k,q,step=8)
    m=rawstrip(t,q,'mask').clip(0,1.)
    rgb=rawstrip(t,q,'strip' if aligned else 'soft')
    rgb[m<.001]=0
    m[np.max(rgb,axis=2)<.025]=0
    rgb[m==0]=0
    yy,xx=np.where(m>0)
    if not len(yy):return
    reg=np.s_[yy.min():yy.max()+1,xx.min():xx.max()+1]
    return dict(x=int(left+xx.min()),y=int(top+yy.min()),mask=m[reg],rgb=rgb[reg])
def win(id,mapped=True):return dict(np.load('cache/'+('target' if mapped else 'cut')+id+'.npz'))
def analyze(t):
    id=t['id'];k=id[:4]
    x=np.linspace(t['lo'],t['hi'],1001)
    p=observed(t,x)
    v=skyward(k,p)
    d=radec(v)
    q=sensor(B,v)
    q0=v@solution()[B][1].as_matrix().T
    visible=((q>=-.5)&(q<size(B)-.5)).all(1)
    rad=uv(np.array([[111.55,32.85]]))[0]
    normal=unit(np.cross(v[0],v[-1]))
    off=np.rad2deg(np.arcsin(normal@rad))
    a_len=np.rad2deg(np.arccos(v[0]@v[-1]))
    step=np.array([0,500,1000])
    rec=dict(id=id,src=ex[k]['FileName'],candidate=id in WEAK,show=id in INUSE,span=[t['lo'],t['hi']],sensor_xy=p[step].tolist(),icrs_deg=d[step].tolist(),angle_deg=float(a_len),offset_deg=float(off),contrast=float(t['contrast']),band_sigma=float(t['width']),visible_fraction=float(visible.mean()),source_length=float(norm(p[1:]-p[:-1]).sum()),camera_z=q0[step,2].tolist(),ref_ids=nearest(k,12))
    if np.isfinite(q[step]).all(): rec.update(target_xy=q[step].tolist())
    if visible.any():
        line=q[visible]
        pts0=line[[0,-1]]
        rec.update(display_xy=pts0.tolist(),length=float(norm(line[1:]-line[:-1]).sum()))
        rel=np.load('cache/checked'+k+'.npy')
        near=rel[rel[:,8]==1];w=np.argsort(norm(near[:,5:7]-np.mean(pts0,axis=0)))[:15]
        rec.update(local_star_test_px=hist(near[w,7]).tolist(),test_radius=float(np.max(norm(near[w,5:7]-np.mean(pts0,axis=0)))))
    return rec
def extract():
    records=[]
    for id in EVENTS+WEAK:
        t=denoise(id)
        rec=analyze(t)
        np.savez_compressed('cache/trace'+id,**t)
        for a in [False,True]:
            if a and not rec['visible_fraction']:continue
            w=window(t,a)
            assert w is not None
            tag='target' if a else 'cut'
            np.savez_compressed('cache/'+tag+id,**w)
            rec[tag+'_box_xywh']=[w['x'],w['y'],w['rgb'].shape[1],w['rgb'].shape[0]]
            rec[tag+'_peak']=float(np.max(w['rgb']@REC709))
        print(id,round(rec['angle_deg'],2),round(rec['contrast'],1),round(rec['visible_fraction'],3),rec.get('target_box_xywh'),np.round(rec.get('target_peak',0)),np.round(rec.get('length',0)),np.round(rec['offset_deg'],2))
        records.append(rec)
    json.dump(records,open('cache/records.json','w'),indent=1)
if __name__=='__main__':extract()

