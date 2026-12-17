"""Reference placement with a single transform shared by all events. No constructed trail or new background."""
from artsearch import *
from matchpsf import optical
from highlight import guard0177
from scipy.interpolate import RectBivariateSpline
from scipy.ndimage import map_coordinates
psfs=readjs('observed_psf')
def position(q,k,z,s):
    return sensor(k,artrot(skyward(B,q),z,s,True),False)
def deform(x0,y0,x1,y1,k,z,s,step=7):
    # Sample the full inverse sky transform, spline just the residual displacements.
    yy=np.unique(np.r_[np.arange(y0,y1,step),y1-1])
    xx=np.unique(np.r_[np.arange(x0,x1,step),x1-1])
    v=np.stack(np.meshgrid(xx,yy),-1)
    dq=position(v,k,z,s)-v
    m=np.empty((y1-y0,x1-x0,2))
    for j in range(2):
        m[...,j]=RectBivariateSpline(yy,xx,dq[...,j])(np.arange(y0,y1),np.arange(x0,x1))
    m[...,0]+=np.arange(x0,x1)
    m[...,1]+=np.arange(y0,y1)[:,None]
    # Independent samples between knots
    vy=np.arange(y0+2,y1,31);vx=np.arange(x0+2,x1,31)
    u=np.stack(np.meshgrid(vx,vy),-1)
    err=norm(position(u,k,z,s)-m[vy[:,None]-y0,vx-x0])
    return m,float(err.max())
def localmag(t,k,z,s):
    u=observed(t,np.array([-1,1]))
    v=unit(u[1]-u[0])
    w=v[::-1]*[-1,1]
    p=t['p']
    q=sensor(B,artrot(skyward(k,np.array([p-v,p+v,p-w,p+w])),z,s),False)
    dx=(q[1]-q[0])/2;dy=(q[3]-q[2])/2
    return float(norm(dx)),float(abs(dx[0]*dy[1]-dx[1]*dy[0])/norm(dx))
def newlight(id,z,s,dir0,n=68):
    k=id[:4];t=dict(np.load('cache/trace'+id+'.npz'))
    if id=="0177":t=guard0177(t)
    q,edge,clear=landscape(z,s,SP[EVENTS.index(id)])
    ok=edge>=-130
    assert ok.any()
    lo=np.maximum(0,np.floor(q[ok].min(0)-95)).astype(int)
    hi=np.minimum([W,H],np.ceil(q[ok].max(0)+96)).astype(int)
    x0,y0=lo;x1,y1=hi
    sx,sy=localmag(t,k,z,s)
    ps=dict(**psfs[id],normal_scale=sy,long_scale=sx)
    f0,sigma,iters=optical(t,ps,n)
    src,err=deform(x0,y0,x1,y1,k,z,s)
    assert err<.005
    xy=(src-t['p'])@rot(t['a']).T
    xx,yy=xy[...,0],xy[...,1]
    c=np.interp(xx,np.arange(len(t['axis']))-int(t['L']),t['axis'])
    rgb=cv.remap(f0,(xx+t['L']).astype('f'),((yy-c)*4+f0.shape[0]//2).astype('f'),cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT).clip(min=0).astype('f')
    m=rawstrip(t,src,'mask').clip(0,1)
    clearance=h[x0:x1]-np.arange(y0,y1)[:,None]
    if np.min(clearance)<25:
        sky=smoothstep((clearance.astype('f')-4)/7)*np.float32(imarr('matte16')[y0:y1,x0:x1])/65535.
        m*=sky;rgb*=sky[...,None]
    rgb[m<.002]=0;lum=rgb@REC709
    rgb[lum<.02]=0
    alpha=(m*np.minimum(1,lum/20)).clip(0,1)
    alpha[lum<.02]=0
    y,x=np.where(alpha>0)
    assert len(x)>0
    region=np.s_[min(y):max(y)+1,min(x):max(x)+1]
    rgb=rgb[region];alpha=alpha[region]
    np.savez_compressed(dir0/f'mapped{id}.npz',x=x0+x.min(),y=y0+y.min(),mask=alpha.astype('f'),rgb=rgb)
    check=position(q[edge>=0],k,z,s)
    err0=norm(arcs[id+'_sensor'][edge>=0]-check)
    st=dict(**ps,psf_sigma_used=float(sigma),iterations=iters,peak=float(lum.max()),grid_max_sensor_px=err,roundtrip_max_sensor_px=float(err0.max()),clearance_min=float(clearance[y,x].min()),pixels=int(len(x)),bounds_xywh=[int(i) for i in [x0+min(x),y0+min(y),rgb.shape[1],rgb.shape[0]]])
    print(id,*(round(st[k],3) for k in ['long_scale','normal_scale','peak','roundtrip_max_sensor_px','clearance_min']),st['bounds_xywh'])
    return st
def metadata(z,s):
    q,e,d=landscape(z,s)
    diag={}
    for id,x,ed,cl in zip(EVENTS,q,e,d):
        ok=ed>=0
        if ok.any():
            xy=x[ok]
            seg=np.sum(norm(np.diff(xy,axis=0)))
            vis=ok.mean()
            limits=xy[[0,-1]].tolist()
            cmin=float(min(cl[ok]))
            angle=float(np.degrees(np.arctan2(*((xy[len(xy)//2]-C)[::-1])))%360)
        else:seg=0.;vis=0.;limits=[];cmin=None;angle=None
        diag[id]=dict(percentage=float(vis*100),length=float(seg),xy=limits,clearance=cmin,polar=angle)
    return diag
def blend(before,light,id,p):
    rgb=emission(light,id,p)
    after=raw2pro(screen(pro2raw(before),rgb))
    after=np.maximum(after,before)
    after[np.max(rgb,axis=2)==0]=before[np.max(rgb,axis=2)==0]
    return after
def compose(dir0,ids,p=None,savefull=False):
    if p is None:p=P
    bg=imarr('bg16')
    comp=imarr('plain16').copy() if savefull else imarr('proofbefore').copy()
    intersect=np.zeros((H,W),np.uint8)
    tmp={}
    for id in ids:
        m=dict(np.load(dir0/f'mapped{id}.npz'))
        x=int(m['x']);y=int(m['y']);height,width=m['mask'].shape
        region=np.s_[y:y+height,x:x+width]
        b=bg[region];final=cc(blend(b,m['rgb'],id,p))
        changed=(final!=cc(b)).any(2)
        intersect[region][changed]+=1
        assert intersect.max()<=1,('overlap',id,np.sum(intersect>1))
        if savefull:comp[region][changed]=final[changed]
        else:
            pro=srgb8(pro2raw(final))
            d=(pro.astype('f')-comp[region].astype('f'))@REC709
            tmp[id]=[round(float(d.max()),2),round(float(d[d>0].sum()/1000),2),int((d>30).sum())]
            comp[region][changed]=pro[changed]
    if not savefull:print('proof stats',tmp)
    return comp
def proof(label,ids=None,p=None,dst=None):
    d=Path('inspect',label)
    meta=json.load(open(d/'params.json')); ids=ids or meta['ids']
    comp=compose(d,ids,p)
    name=dst or label
    jpeg(Path('inspect',name+'.jpg'),cv.resize(comp,(1988,1326),interpolation=cv.INTER_AREA),98)
    jpeg(Path('inspect',name+'s.jpg'),cv.resize(comp,(1392,928),interpolation=cv.INTER_AREA),98)
    return comp
def produce(label,z,s,ids=None,n=68,preview=True,params=None):
    d=Path('inspect',label)
    d.mkdir(parents=True,exist_ok=True)
    stats=metadata(z,s)
    if ids is None:ids=[id for id,v in stats.items() if v['percentage']>=21 and v['length']>105 and id!='0316b']
    print(label,z,s,len(ids),ids)
    meta=dict(label=label,roll=z,scale=s,reference_center_xy=C.tolist(),source_radiant_deg=radec(A0).tolist(),rotation=orientation(z).as_matrix().tolist(),ids=ids,n=n,stats=stats,optics={})
    for id in ids:
        meta['optics'][id]=newlight(id,z,s,d,n)
    dump(d/'params.json',meta)
    if preview:proof(label,p=params)
    return meta
if __name__=='__main__':
    produce('north',0,.65)
    produce('rigid',0,1,n=96)
    produce('west',-13,.59)
    produce('polar',-60,.85)
    produce('close',0,.50,n=60)

