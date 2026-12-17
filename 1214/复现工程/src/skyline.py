from geometry import *
from scipy.ndimage import median_filter
def measure():
    # upper boundary of the solid ridge, elevations allowed to vary per column
    a=mono(B)
    b=np.log(np.maximum(10,gb(a,1.9)))
    y,x=np.mgrid[1490:1770,:b.shape[1]]
    vv=(b[y-3,x]-b[y+3,x])+.45*(b[y-12,x]-b[y+12,x])
    idx=vv.argmax(0)+1490
    quality=vv.max(0)
    m=median_filter(idx,size=15)
    ii=abs(idx-m)>6
    idx[ii]=m[ii]
    mask=gb((np.arange(len(a))[:,None]<idx[None,:]).astype('f'),1.6)
    # refine in full resolution, preserve spires & lights as part of the scene
    full=raw(B)[2912:3592].astype('f')-512
    lp=np.log(np.maximum(12,gb(full,2.3)))
    p=np.interp(np.arange(size(B)[0]),np.arange(len(idx))*2+.5,idx*2+.5)
    delta=np.arange(-12,13)[:,None]
    yy=delta+np.rint(p[None,:]).astype(int)-2912
    xx=np.arange(len(p))[None,:]
    w=lp[yy-4,xx]-lp[yy+4,xx]-.012*np.abs(delta)
    level=(yy[w.argmax(0),xx]+2912+.5).ravel()
    level=median_filter(level,size=7)
    print('sky bounds',level.min(),level.max(),'quality',np.percentile(quality,[0,5,50,95]))
    np.save('cache/skyline',level.astype('f'))
    np.save('cache/horiz',np.c_[np.arange(len(level)),level])
    normed=np.clip((lp-2.65)/6.6,0,1)
    m=np.repeat(np.uint8(normed*255)[:,:,None],3,axis=2)
    m[np.clip(level.astype(int)[:,None]-2912+np.arange(-2,3),0,m.shape[0]-1),np.arange(len(level))[:,None]]=[20,185,253]
    cv.imwrite('inspect/ridge.jpg',cv.resize(m,(1988,170),interpolation=cv.INTER_AREA),[1,97])
if __name__=='__main__':measure()
