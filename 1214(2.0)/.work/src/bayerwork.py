from develop import *
from extract import smoothstep
from scipy.interpolate import PchipInterpolator
FULLW,FULLH=size(B)
BASEWB=np.array([2.10,1.,1.96],np.float32)
LWT=np.array([.19,.605,.205],'f')
def radial():
    stats=np.load('cache/ca.npz')
    p=stats['p']
    radius=norm(p-[3976,2652])
    nr=unit(p-[3976,2652])
    result=[]
    for c in ['r','b']:
        d=np.sum(nr*(stats[c][:,:2]-stats['g'][:,:2]),axis=1)
        m=[np.median(d[(radius>=j)&(radius<j+600)]) for j in range(0,4800,600)]
        x=np.r_[0,np.arange(300,4800,600),4900]
        m=np.array(m);valid=np.isfinite(m)
        m=np.interp(x[1:-1],x[1:-1][valid],m[valid]);m=np.clip(m,-2.5,2.5)
        curve=PchipInterpolator(x,np.r_[0,m,m[-1]*1.06])(np.arange(5001))
        result.append(curve/np.maximum(1.,np.arange(len(curve))))
    return np.array(result,'f')
def prep():
    right=FULLW
    rr=radial()
    a=linear('DCB');b=linear('DHT')
    out=np.lib.format.open_memmap('cache/aligned.npy',mode='w+',shape=(FULLH,FULLW,3),dtype='f')
    for i in range(0,FULLH,384):
        j=min(i+384,FULLH)
        lo=max(0,i-6);hi=min(FULLH,j+6)
        im=a[lo:hi].astype('f')*(.58*15871/65535)+b[lo:hi].astype('f')*(.42*15871/65535)
        yy,xx=np.mgrid[i:j,:right].astype('f')
        dx=xx-3975.5;dy=yy-2651.5
        ir=np.rint(cv.magnitude(dx,dy)).astype('i')
        for ci,s in [(0,rr[0]),(2,rr[1])]:
            g=s[ir]
            out[i:j,:,ci]=cv.remap(im[:,:,ci],xx+dx*g,yy-lo+dy*g,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE).clip(0,15871)
        out[i:j,:,1]=im[i-lo:j-lo,:,1]
    out.flush()
def aligned():return np.load('cache/aligned.npy',mmap_mode='r')
def noise():
    a=aligned()
    for x,y in [(240,110),(1250,1440),(2540,825),(4010,2015),(3160,2800),(185,4000),(6200,3400),(7510,4100),(1350,4770),(4572,5030),(7000,5060)]:
        b=(a[y:y+152,x:x+238]*BASEWB)
        l=b@LWT
        s=np.sqrt(l+47.)
        print(x,y,'med',round(np.median(l)),'dev Y',np.round(scatter(l),2),'dev sqrt',round(scatter(s),3),'wav',np.round([scatter(s-gb(s,1.)),scatter(gb(s,1)-gb(s,2)),scatter(gb(s,2)-gb(s,4)),scatter(gb(s,4)-gb(s,8)),scatter(gb(s,8)-gb(s,16))],3),'points',round(scatter(gb(s,1.2)-gb(s,4.6)),3),'RGB',np.round(scatter(b,axis=(0,1)),1))
if __name__=='__main__':prep();noise()
