import numpy as np, tifffile as tf, cv2 as cv, json
from pathlib import Path
ex=json.load(open('cache/exif.json'))
def field(k):
    p=Path('raw')/ex[k]['FileName']
    with tf.TiffFile(p) as t:
        a=t.pages[0].pages[0]
        assert len(a.dataoffsets)==1 and a.compression==1 and sum(a.databytecounts)==2*a.shape[0]*a.shape[1]
        return np.memmap(p,dtype='<u2',mode='r',shape=a.shape,offset=a.dataoffsets[0])
if __name__=='__main__':
    for k in ['0001','8845','9457','0551']:
        with tf.TiffFile(Path('raw')/ex[k]['FileName']) as t:
            a=t.pages[0].pages[0]
            print(k,a.shape,len(a.dataoffsets),a.dataoffsets[:2],sum(a.databytecounts))
            if k in ['0001','8845']:
                print(*[(i.name,str(i.value)[:80]) for i in a.tags.values()])
        ar=field(k)
        h,w=ar.shape
        for y,x in [(h//2,w//2),(h//4,w//4),(h//2,80),(h-170,w//2)]:
            b=ar[y:y+96,x:x+96].reshape(48,2,48,2)
            print(y,x,np.percentile(b,[1,50,99],axis=(0,2)).reshape(3,4).round(1))
        print(ar.max(),np.mean(ar,axis=0)[:42].round())
    ar=field('0001')
    y,x=np.indices((ar.shape[0]//2,ar.shape[1]//2))
    a=ar.reshape(ar.shape[0]//2,2,ar.shape[1]//2,2).mean((1,3)).astype('f')
    cen=np.array([1760.,1150.])
    r=np.arange(915.,1120.,.5)
    t=np.arange(0,2*np.pi,.003)
    dx=np.array([np.cos(t),np.sin(t)]).T
    xy=cen+dx[:,None,:]*r[None,:,None]
    v=cv.remap(cv.GaussianBlur(a,(11,11),2.5),xy.astype('f'),None,cv.INTER_LINEAR)
    from scipy.optimize import least_squares
    for thresh in [3,8,15,25,50,100,200]:
        z=np.where(v>np.median(a[100:400,:350])+thresh,np.arange(len(r)),0).max(1)
        ok=(z>10)&(z<len(r)-5)
        p=xy[np.where(ok)[0],z[ok]]
        if ok.sum()<4:continue
        res=least_squares(lambda c:np.linalg.norm(p-c[:2],axis=1)-c[2],np.r_[cen,1040.],loss='cauchy',f_scale=4.)
        print(thresh,len(p),res.x*2,np.percentile(res.fun,[10,50,90])*2)
