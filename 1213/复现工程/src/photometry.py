from geometry import *
from candidates import candidate
from difference import tofull,fromfull,nearest,throughput
# start and angle are from matched-filter maxima, refine against actual samples below
XTRA={'8235b':(252,706,50),'8246b':(1748,921,136),'8248b':(1329,1378,132),'8248c':(1517,866,124),'8543b':(1072,1459,110),'8636b':(373,433,138),'8953b':(804,1306,9),'9192b':(1157,1615,162),'9204b':(1024,1398,112),'9204c':(1010,1649,170),'9207b':(972,1654,168),'9192c':(946,1571,110)}
def pick(id):
    k=id[:4]
    if id in XTRA:x,y,a=XTRA[id]
    elif id=='9192':x,y,a,_,_=candidate(k,1)
    else:x,y,a,_,_=candidate(k,0,k!='8235')
    L={'8235':365,'9131':440,'8778':490,'8542':245,'8248':225,'9022':248,'8415':228,'8575':218}.get(id,185 if id==k else 118)
    return np.array(tofull(np.array([x,y]))),float(a),L
def rot(a):
    c,s=np.cos(np.deg2rad(a)),np.sin(np.deg2rad(a))
    return np.array([[c,s],[-s,c]])
@lru_cache(24)
def sens(k):return raw(k)
def readrgb(k,q):
    a=sens(k)
    x0,y0=np.floor(np.nanmin(q,axis=(0,1))/2).astype(int)-6
    x1,y1=np.ceil(np.nanmax(q,axis=(0,1))/2).astype(int)+6
    x0=max(0,x0);y0=max(0,y0)
    b=a[y0*2:y1*2,x0*2:x1*2].astype('f')-512
    if b.size==0:return np.zeros((*q.shape[:-1],3),'f')
    m=(q*.5-[x0,y0]).astype('f')
    r,ga,gb,bl=[cv.remap(b[dy::2,dx::2],m-np.array([dx*.5,dy*.5],'f'),None,cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT) for dy in [0,1] for dx in [0,1]]
    return np.stack((r,.5*(ga+gb),bl),axis=-1)
def gridref(k,j,q,step=9):
    # smooth mappings sampled on grid and bicubic interpolation on only the displacement
    h,w=q.shape[:2]
    yy=np.unique(np.r_[np.arange(0,h,step),h-1]);xx=np.unique(np.r_[np.arange(0,w,step),w-1])
    v=q[yy[:,None],xx]
    mp=warp(k,j,v,False)
    from scipy.interpolate import RectBivariateSpline
    m=q+np.stack([RectBivariateSpline(yy,xx,t)(np.arange(h),np.arange(w)) for t in (mp-v).transpose(2,0,1)],axis=-1)
    return m
def background(a):
    return cv.GaussianBlur(a,(0,0),16,borderType=cv.BORDER_REFLECT)
def get(id,extra=False):
    k=id[:4];p,a,L=pick(id);W=48
    y,x=np.mgrid[-W:W+1,-L:L+1]
    q=p+np.stack([x,y],axis=2)@rot(a)
    obj=readrgb(k,q)
    stack=[];visits=[]
    for j in nearest(k,12):
        mp=gridref(k,j,q)
        if not np.all(np.isfinite(mp)):continue
        rgb=readrgb(j,mp)
        bkg=background(rgb)
        sg=(rgb-bkg)*(throughput(k)/throughput(j))
        stack.append(sg);visits.append(j)
    if not stack:raise ValueError(id)
    stack=np.stack(stack)
    # leave out extremes, reject planes, hot pixel spikes and non-astronomical light
    ref=np.sort(stack,axis=0)[1:-2].mean(0)
    source=obj-background(obj)-ref
    # sidebands refine residual background around the trace, avoid chopping off its wings.
    out=dict(p=p,a=a,L=L,source=source,reference=ref,obj=obj,visits=visits)
    np.savez_compressed('cache/photos'+id,**out)
    print(id,p,a,L,len(visits),np.percentile(source[...,1],[1,50,99,99.9,100]).round(1))
    return out
def data(id):return dict(np.load('cache/photos'+id+'.npz'))
def lum(img):return img@np.array([.69,1.18,.86],'f')/2.73
def display(ids,index,sc=1.):
    imgs=[]
    for id in ids:
        o=data(id)
        d=lum(o['source']);a=lum(o['obj']);ref=lum(o['reference'])
        s=gb(d,1.0)
        sig=np.median(np.abs(s[:30]))*1.4826
        u=gb(a,.8)
        g=np.asarray(np.clip(72+52*np.arcsinh(s/(sig*1.35)),0,255),'uint8')
        p=np.asarray(np.clip(72+52*np.arcsinh((u-np.median(u))/(sig*1.35)),0,255),'uint8')
        m=gb(o['source'],1.35)*np.array([2.48,1.,1.54])
        m=np.asarray(np.clip(49+56*np.arcsinh(m/(sig*3.4)),0,255),'uint8')[:,:,::-1]
        out=np.hstack([cv.cvtColor(v,cv.COLOR_GRAY2BGR) for v in (p,g)]+[m])
        out=cv.resize(out,(1536,112),interpolation=cv.INTER_CUBIC)
        cv.putText(out,id,(4,16),0,.54,(40,220,249),1,cv.LINE_AA)
        out[:2]=0;imgs.append(out)
    cv.imwrite('inspect/photo'+str(index)+'.jpg',np.vstack(imgs),[1,97])
if __name__=='__main__':
    ids=K+list(XTRA)
    for k in ids:
        if not Path('cache/photos'+k+'.npz').is_file():get(k)
    display(K[:12],1);display(K[12:],2);display(list(XTRA),3)

