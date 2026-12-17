from difference import *
def rotate_patch(im,x,y,angle,U,V,scale=1.0):
    th=np.deg2rad(angle)
    a,b=np.cos(th),np.sin(th)
    return cv.warpAffine(im,np.array([[a*scale,-b*scale,x-scale*(a*(U//2)-b*(V//2))],[b*scale,a*scale,y-scale*(b*(U//2)+a*(V//2))]],'d'),(U,V),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP)
def scan(k,alt=False):
    d=np.load('cache/diff'+k+'.npy')
    m=patchsky(k)
    wide=cv.dilate(m,np.ones((81,81),'uint8'))
    if alt:wide=cv.erode(m,np.ones((21,21),'uint8'))
    d0=(d-0.58*gb(d,2.25)).clip(-2.75,4.0)
    y,x=np.nonzero((d>=cv.dilate(d,np.ones((3,3),'uint8')))&(d>2.1 if alt else d>2.5)&(wide>0))
    angles=np.arange(0,180,3,dtype='f')
    aa=np.deg2rad(angles)
    records=[]
    for s in range(0,len(x),3500):
        xx=x[s:s+3500].astype('f')[:,None];yy=y[s:s+3500].astype('f')[:,None]
        # Matched line filter on local maxima of temporal residuals.
        columns=np.zeros((len(xx),len(aa)),np.float32)
        peak=np.full_like(columns,-100); lng=peak.copy()
        for r in range(32):
            if r==0:columns+=d0[yy.astype(int),xx.astype(int)]
            else:
                tx=r*np.cos(aa)[None,:];ty=r*np.sin(aa)[None,:]
                columns+=cv.remap(d0,xx+tx,yy+ty,cv.INTER_LINEAR)+cv.remap(d0,xx-tx,yy-ty,cv.INTER_LINEAR)
            if r in [3,5,9,15,23,31]:
                score=columns/np.sqrt(2*r+1)
                use=score>peak
                lng[use]=r;peak[use]=score[use]
        j=peak.argmax(axis=1);i=np.arange(len(j))
        records.append(np.column_stack((xx,yy,angles[j],lng[i,j],peak[i,j])))
    rec=np.vstack(records)
    rec=rec[np.argsort(-rec[:,4])]
    keep=[]
    for v in rec:
        if keep and np.min(norm(np.array(keep)[:,:2]-v[:2]))<26:continue
        keep.append(v)
        if len(keep)>=90:break
    keep=np.array(keep)
    np.save('cache/cand'+('a' if alt else '')+k,keep)
    print(k,len(x),'scores',keep[:6,4].round(1),'first',keep[0,:4],'P',tofull(keep[0,:2]).round(1))
    return keep
def sheet(keys,idx,alt=False,start=0,count=6):
    U,V=254,91
    m=np.full((V*len(keys),count*U,3),32,'uint8')
    for i,k in enumerate(keys):
        d=np.load('cache/diff'+k+'.npy')
        c=np.load('cache/cand'+('a' if alt else '')+k+'.npy')
        for j,(x,y,a,r,S) in enumerate(c[start:start+count]):
            u=rotate_patch(d,x,y,a,U-2,V-2,.63)
            g=np.uint8(np.clip(46+u*26,0,255))
            im=cv.cvtColor(g,cv.COLOR_GRAY2BGR)
            cv.putText(im,f'{k} {j+start}   {int(x)},{int(y)}  {int(a)} / {S:.1f}',(2,13),0,.39,(95,225,232),1,cv.LINE_AA)
            m[i*V:i*V+V-2,j*U:j*U+U-2]=im
    cv.imwrite('inspect/trails'+str(idx)+'.jpg',m,[1,96])
if __name__=='__main__':
    from concurrent.futures import ThreadPoolExecutor
    cv.setNumThreads(1)
    with ThreadPoolExecutor(3) as pool:list(pool.map(scan,K))
    sheet(K[:12],1);sheet(K[12:],2)

