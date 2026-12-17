"""All optical inspection tiles use a single observed frame. No synthetic scene content."""
from records import *
from geometry import warp
from PIL import Image,ImageDraw,ImageFont
import base64
A=Path('inspect/loupe');A.mkdir(exist_ok=True,parents=True)
N=436
def b64(data):return 'data:image/jpeg;base64,'+base64.b64encode(data).decode()
def imgstr(a,q=92):
    s=io.BytesIO()
    Image.fromarray(a).save(s,format='JPEG',quality=q,optimize=True,subsampling=0,icc_profile=SRGB)
    return b64(s.getvalue())
def tile(a,n=N):
    return cv.resize(a,(n,n),interpolation=cv.INTER_AREA if a.shape[0]>n else cv.INTER_CUBIC)
def bounds(roi,base=False):
    x,y,w,h=roi
    maxx,maxy=(W,H) if base else size('8246')
    shortmin=280 if base else 104
    side=max(shortmin,int(max(w,h)*1.245+16))
    ii=int(np.clip(x+(w-side)/2,0,maxx-side))
    jj=int(np.clip(y+(h-side)/2,0,maxy-side))
    return ii,jj,side
def original(k,roi):
    x,y,L=bounds(roi)
    a=raw(k)[y-24:y+L+24,x-24:x+L+24].astype('f')-512
    t=gb(a,1.08)
    # Native orientation. Suppress only large-scale sky gradient, monotonic local stretch.
    q=t-gb(t,max(13.,L/12.))
    m=np.median(q)
    sig=max(3.5,np.median(abs(q-m))*1.4826)
    v=70.+47*np.arcsinh((q-m)/(1.75*sig))
    y1=np.uint8(np.clip(v,0,255))[24:-24,24:-24]
    return tile(y1)
def solo(id,roi):
    x,y,L=bounds(roi)
    a=win(id,False)
    vx,vy,w,h=roi
    pct=np.max(a['rgb']@REC709)
    RGB=emission(a['rgb']*np.clip(3080./pct,.23,5.),id,P)
    bg=np.zeros((L,L,3),'f')
    bg[:]=[.0030,.0056,.0115]
    dest=bg[vy-y:vy-y+h,vx-x:vx-x+w]
    dest[:]=screen(dest,RGB)
    return tile(srgb8(bg))
def target(r,a):
    x,y,L=bounds(r['target_box_xywh'],True)
    return tile(a[y:y+L,x:x+L])
FISH=(1378,136,4304)
def wide(k):
    ox,oy,w=FISH
    v=mono(k)[oy//2:(oy+w)//2,ox//2:(ox+w)//2]
    # preserve star cores in a context-only reduction
    a=np.maximum(0,v)
    compact=.72*cv.resize(a,(N,N),interpolation=cv.INTER_AREA)+.28*cv.resize(cv.dilate(a,np.ones((5,5),'u1')),(N,N),interpolation=cv.INTER_AREA)
    q=np.median(a[a>190])
    g=np.uint8(np.clip(94.*(compact/max(q,30))**.55,0,255))
    return g
def boundary(k):
    ox,oy,w=FISH
    def line(p,q):
        return np.linspace(p,q,101)
    pts=[[-.5,-.5],[W-.5,-.5],[W-.5,H-.5],[-.5,H-.5],[-.5,-.5]]
    border=np.vstack([line(p,q) for p,q in zip(pts,pts[1:])])
    fish=warp(B,k,border)
    good=np.isfinite(fish).all(1)&(norm(fish-[3529.9,2287.3])<=2093.52)
    rev=(fish+.5-[ox,oy])*N/w
    path=''
    for i in np.flatnonzero(good):
        u,v=rev[i]
        path+=('L' if i>0 and good[i-1] else 'M')+f'{u:.1f} {v:.1f} '
    return path
def pip(r):
    ox,oy,w=FISH
    x,y=(np.asarray(r['sensor_xy'][1])+.5-[ox,oy])*N/w
    return [round(x,2),round(y,2)]
def build():
    ds=readjs('audit-records')
    img=imarr('proofafter')
    table={}
    shots={}
    whileorder=INUSE+[i for i in EVENTS if i not in INUSE]+WEAK
    for id in whileorder:
        r=ds[id];k=id[:4];e=ex[k]
        roi=r['cut_box_xywh']
        if k not in shots:
            a=wide(k)
            shots[k]=dict(d=boundary(k),im=imgstr(a,89))
        first=original(k,roi); second=solo(id,roi)
        row=dict(id=id,name=r['src'],frame=k,date=date(k)[11:],exposure=num(e['ExposureTime']),iso=e['ISOSpeedRatings'],pos=pip(r),raw=imgstr(first,93),cut=imgstr(second,95),desc=reason(id),status=status(id),theta=round(r['angle_deg'],2),shown=id in INUSE,hidden=id in WEAK,length=round(r['source_length'],1),xy0=np.round(r['sensor_xy'][1],1).tolist(),off=round(abs(r['offset_deg']),2),gap=round(r.get('min_gap_to_image_deg',0),2),pct=round(r.get('visible_fraction_denser',0)*100,1),astar=round(r.get('local_star_test_px',[0])[0],2),px=round(r.get('visible_length_denser_px',0)),center=[round(float(x),1) for x in np.mean(r.get('visible_limit_xy',[[0,0]]),axis=0)],axis=round(r.get('position_angle_xy_deg_mod180',0),1))
        inspect=[cv.cvtColor(first,cv.COLOR_GRAY2RGB),second]
        if id in INUSE:
            t=target(r,img);row['targ']=imgstr(t,94);inspect.append(t)
        jpeg(A/(id+'.jpg'),np.hstack(inspect),94)
        table[id]=row
    dump(A/'table.json',{'shots':shots,'details':table,'ids':whileorder})
    print('Loupe byte count', (A/'table.json').stat().st_size)
if __name__=='__main__':build()
