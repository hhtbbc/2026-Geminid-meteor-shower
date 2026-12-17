"""An independent search of the common sky. No forced radiant during detection."""
from inspect_candidates import *
from photometry import gridref
import scipy.ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
def projection(k):
    edge=np.array([[0,0],[7951,0],[7951,3450],[0,3450],[0,0]],'d')
    bb=np.vstack([np.linspace(a,b,100) for a,b in zip(edge,edge[1:])])
    p=fromfull(warp(B,k,bb))
    mm=np.rint(p).astype(int)
    mask=np.zeros((h,w),'u1');cv.fillPoly(mask,[mm],1)
    return cv.dilate(mask,np.ones((135,135),'u1'))
def target(k):
    m=projection(k)
    # Measure variability at fixed detector pixels in neighbouring Earth-locked frames.
    # Bright ridge edges, station lights and architecture can yield spurious lines.
    a=patch(mono(k));mu=gb(a,6.)
    back=stable if k!='0551' else gb(cv.medianBlur(a,5),9.)
    grad=np.hypot(ndi.sobel(back,axis=1),ndi.sobel(back,axis=0))/np.maximum(360,back)
    obs=hp(a,.68,4.5)
    support=patchsky(k)
    if k=='0551':support=cv.erode(support,np.ones((28,28),'u1'))
    else:support=cv.dilate(support,np.ones((25,25),'u1'))
    mask=m.astype(bool)&(support==1)&(cv.dilate(grad,np.ones((5,5),'u1'))<.182)&(mu>130)&(mu<9700)
    # Form independent registered references from raw samples at native half pitch
    yy,xx=np.where(mask)
    x0=max(0,xx.min()-32);x1=min(w,xx.max()+33)
    y0=max(0,yy.min()-32);y1=min(h,yy.max()+33)
    sl=np.s_[y0:y1,x0:x1]
    mask=mask[sl];mu=mu[sl];a=a[sl]
    y,x=np.mgrid[y0:y1,x0:x1].astype('d')
    grid=tofull(np.dstack((x,y)))
    refs=[]
    for j in nearest(k,13):
        q=(gridref(k,j,grid,step=21)-.5)*.5
        p=cv.remap(stars[j],q.astype('f'),None,cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
        refs.append(p)
    ref=np.stack(refs)
    med=np.median(ref,axis=0)
    scatter=np.median(abs(ref-med[None,:]),axis=0)
    d=obs[sl]-med
    dev=np.sqrt(gb(np.minimum(d**2,np.maximum(3500,mu*20)),16))
    # suppress bright star ringing and high-variance regions
    local=np.hypot(np.hypot(dev*.83,gb(scatter,2)*.70),.13*cv.dilate(np.maximum(med,0),np.ones((3,3),'u1')))
    z=np.clip(d/np.maximum(local,8),-5,12)
    z*=cv.erode(mask.astype('u1'),np.ones((5,5),'u1'))
    b=np.zeros((h,w),'e');b[sl]=z
    np.save('cache/stable'+k,b)
    y,x=np.where(mask & (z>=cv.dilate(z,np.ones((3,3),'u1'))) & (z>1.46))
    # Always scan all angles; use pairwise separation to reject point residuals.
    directions=np.arange(90,dtype='f')*np.pi/90
    ux=np.cos(directions)[None,:];uy=np.sin(directions)[None,:]
    res=[]
    z=np.clip(z-.41*gb(z,3.2),-2.55,3.7)
    for i in range(0,len(x),1600):
        x0a=x[i:i+1600,None].astype('f');y0a=y[i:i+1600,None].astype('f')
        sideL=np.zeros((len(x0a),len(directions)),'f')
        sideR=np.zeros_like(sideL)
        record=np.zeros_like(sideL);width=record.copy()
        for u in range(1,53):
            sideL+=cv.remap(z,x0a-u*ux,y0a-u*uy,cv.INTER_LINEAR)
            sideR+=cv.remap(z,x0a+u*ux,y0a+u*uy,cv.INTER_LINEAR)
            if u in [7,11,15,21,28,37,52]:
                val=(sideL+sideR-.42*np.abs(sideL-sideR))/np.sqrt(2*u)
                ok=val>record
                record[ok]=val[ok];width[ok]=u
        j=record.argmax(1);ix=np.arange(len(j))
        res.append(np.column_stack((x0a+x0,y0a+y0,j*2,width[ix,j],record[ix,j])))
    a=np.vstack(res)
    keep=[]
    for r in a[a[:,4].argsort()[::-1]]:
        if keep and np.min(norm(np.asarray(keep)[:,:2]-r[:2]))<23:continue
        keep.append(r)
        if len(keep)==54:break
    np.save('cache/finecand'+k,np.array(keep))
    print(k,len(x),np.round(np.asarray(keep)[:6,4],2),flush=True)
def go():
    global stars,stable
    stable=np.median(np.array([gb(patch(mono(k)),7.) for k in K[1:-1:4]]),axis=0)
    stars={k:hp(mono(k),.68,4.5) for k in K}
    cv.setNumThreads(1)
    with ThreadPoolExecutor(3) as pool:list(pool.map(target,K))
def inspect():
    rows=[];faint=[]
    for k in K:
        poss=seek(k,form='finecand',thresh=5.0,expand=400,targ=True)
        for item in poss:
            j,x,y,a,s,ofs,rad,base,rd=item
            if s>=6.95 or (s>=5.20 and abs(ofs)<=2.7) or (s>=5.9 and abs(ofs)<6.5):rows.append((k,*item))
            elif j<2:faint.append((k,*item))
    print('region results',len(rows),len(faint))
    for n,chunk in enumerate([rows,faint]):
        for i in range(0,len(chunk),48):sheet2(chunk[i:i+48],'stable'+str(n)+'-'+str(i//48),w=288,h=84,tag='stable')
if __name__=='__main__':go();inspect()
