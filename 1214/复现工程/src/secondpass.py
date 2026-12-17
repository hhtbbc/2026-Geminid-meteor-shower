from transient import *
def nscan(k):
    d=np.load('cache/second'+k+'.npy').astype('f')
    d0=(d-.48*gb(d,2.6)).clip(-2.8,3.8)
    y,x=np.nonzero((d>=cv.dilate(d,np.ones((3,3),'uint8')))&(d>2.05))
    angles=np.arange(0,180,2,dtype='f')
    aa=np.deg2rad(angles)
    records=[]
    for s in range(0,len(x),4000):
        xx=x[s:s+4000].astype('f')[:,None];yy=y[s:s+4000].astype('f')[:,None]
        left=np.zeros((len(xx),len(aa)),np.float32)
        right=left.copy()
        peak=np.full_like(left,-100); lng=peak.copy()
        for r in range(1,46):
            tx=r*np.cos(aa)[None,:];ty=r*np.sin(aa)[None,:]
            left+=cv.remap(d0,xx-tx,yy-ty,cv.INTER_LINEAR)
            right+=cv.remap(d0,xx+tx,yy+ty,cv.INTER_LINEAR)
            if r in [4,7,11,17,25,35,45]:
                score=(left+right-.25*abs(left-right))/np.sqrt(2*r)
                use=score>peak
                lng[use]=r;peak[use]=score[use]
        j=peak.argmax(axis=1);i=np.arange(len(j))
        records.append(np.column_stack((xx,yy,angles[j],lng[i,j],peak[i,j])))
    rec=np.vstack(records)
    rec=rec[np.argsort(-rec[:,4])]
    keep=[]
    for v in rec:
        if keep and np.min(norm(np.array(keep)[:,:2]-v[:2]))<24:continue
        keep.append(v)
        if len(keep)>=65:break
    keep=np.array(keep)
    np.save('cache/keep'+k,keep)
