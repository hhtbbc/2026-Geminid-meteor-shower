# LibRaw DHT can vary at a few pixels with parallel OpenMP scheduling.
# Set the process defaults before loading any shared libraries.
import os
if __name__=='__main__':os.environ['OMP_NUM_THREADS']='1'
from colors import *
from extract import REC709
import rawpy
def cleanhot(t):
    u=t.raw_image
    # Isolated bright photosites with no nearby light. Reject only extreme outliers also absent in neighbouring Bayer samples.
    n=0
    for dy in [0,1]:
        for dx in [0,1]:
            a=u[dy::2,dx::2]
            lo=cv.medianBlur(a,3)
            high=cv.dilate(a,np.uint8([[1,1,1],[1,0,1],[1,1,1]]))
            by,bx=np.where((a>lo.astype('f')+780)&(a>high.astype('f')*1.6+200))
            y,x=by*2+dy,bx*2+dx
            j=(y>4)&(x>4)&(y<u.shape[0]-4)&(x<u.shape[1]-4)
            y,x=y[j],x[j]
            neighbors=np.array([u[y+i,x+j] for i in range(-1,2) for j in range(-1,2) if i or j]).astype('f')
            yy,xx=y//2,x//2
            same=a[yy,xx].astype('f')
            ok=((neighbors.max(0)-512)<.46*(same-512))&((neighbors.mean(0)-512)<.23*(same-512))
            a[yy[ok],xx[ok]]=lo[yy[ok],xx[ok]]
            n+=int(ok.sum())
    return n
def decode(method='DCB'):
    path=Path("cache/linear"+method+".npy")
    if path.exists():return
    with rawpy.imread("raw/"+ex[B]['FileName']) as t:
        print('input',t.sizes,t.camera_whitebalance,t.white_level,t.black_level_per_channel,'outliers fixed',cleanhot(t))
        a=t.postprocess(demosaic_algorithm=getattr(rawpy.DemosaicAlgorithm,method),dcb_iterations=2,dcb_enhance=False,
           user_wb=[1.,1.,1.,1.],use_auto_wb=False,use_camera_wb=False,output_bps=16,gamma=(1,1),output_color=rawpy.ColorSpace.raw,
           no_auto_bright=True,highlight_mode=rawpy.HighlightMode.Clip,user_flip=0,median_filter_passes=0)
        x,y=origin(B);w,h=size(B)
        a=a[y:y+h,x:x+w]
        print('demosaiced',method,a.shape,a.dtype,'level',np.median(a[2410:2520,3950:4070,:],axis=(0,1)),'reference',np.median(raw(B)[2410:2520,3950:4070].reshape(55,2,60,2),axis=(0,2))-512,'max',np.max(a))
        np.save(path,a)
def linear(method='DCB'):
    return np.load('cache/linear'+method+'.npy',mmap_mode='r')
def psf():
    a=np.load('cache/mix8845.npy')
    # unclipped, bright and isolated stars 
    p=np.round(a[(a[:,10]>12)&(a[:,8]==1),1:3]/2).astype(int)*2
    rad=14
    y,x=np.mgrid[-rad:rad+1,-rad:rad+1]
    vals=raw(B)[p[:,1,None,None]+y,p[:,0,None,None]+x].astype('f')-512
    keep=(vals.max(axis=(1,2))<14900)
    p=p[keep];vals=vals[keep]
    samples=[]
    for c in [0,1,2]:
        ii=(x%2+y%2)==c;r=np.hypot(x,y)
        outer=ii&(r>11)
        mid=ii&(r<8)
        bg=np.median(vals[:,outer],axis=1,keepdims=True)
        w=vals[:,mid]-bg
        x0,y0=x[mid],y[mid]
        stat=(w@np.stack([x0,y0,x0**2,x0*y0,y0**2],axis=1))/np.maximum(w.sum(1,keepdims=True),1)
        samples.append(stat)
    R,G,B0=samples
    rho=norm(p-[3976,2652])
    radial=unit(p-[3976,2652]);tang=radial[:,::-1]*[-1,1]
    for j in range(0,4800,600):
        ok=(rho>=j)&(rho<j+600)
        print('PSF',j,ok.sum())
        if not ok.any():continue
        for n,s in zip('RGB',samples):
            d=s[:,:2]-G[:,:2]
            dr=np.sum(d*radial,1)
            dt=np.sum(d*tang,1)
            print(n,np.percentile(dr[ok],[25,50,75]).round(2),round(np.median(dt[ok]),2),np.median(s[ok,2:],0).round(1))
    np.savez('cache/ca.npz',p=p,r=R,g=G,b=B0)
if __name__=='__main__':
    psf()
    for m in ['DCB','DHT']:decode(m)

