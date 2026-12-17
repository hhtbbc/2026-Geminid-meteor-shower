from grade import *
from numpy.polynomial.chebyshev import chebvander2d
def measure():
    # Wide, smooth response to measured Milky Way and sky-glow scales.
    s=8;wh=(W//s,H//s)
    def sample(name):return cv.resize(imarr(name),wh,interpolation=cv.INTER_AREA)
    diffuse=sample('terrain')
    lum=diffuse@LWT
    stars=sample('restored')@LWT
    h,w=lum.shape
    sx,sy=heights(h,w)
    xx,yy=sx*8+3.5,sy*8+3.5
    tree1=np.hypot((xx-4040)/940,(yy-4620)/1060)
    tree2=np.hypot((xx-6490)/790,(yy-4605)/610)
    empty=smoothstep((np.minimum(tree1,tree2)-.85)/.60)
    va=empty*smoothstep((np.interp(xx,*HORIZON.T).astype('f')-yy-70)/760)
    u=np.log(np.maximum(28,lum))
    keep=va>.55
    y,x=np.mgrid[-1:1:complex(0,h),-1:1:complex(0,w)]
    P=chebvander2d(x,y,[5,4]).astype('f').reshape(h,w,6,5)
    A=P[:,:,(np.indices((6,5)).sum(0)<=5)]
    sub=A[keep][::13].astype('d')
    z=u[keep][::13].astype('d')
    wt=np.ones(len(z))
    for i in range(6):
        co=np.linalg.lstsq(sub*wt[:,None],z*wt,rcond=None)[0]
        res=z-sub@co
        wt=1/np.sqrt(1+(res/.07)**2)
    fit=(A@co.astype('f'))
    print('variation',np.round(np.percentile((u-fit)[keep],[.1,1,5,15,50,85,95,99,99.9]),3))
    def nsm(im,r):
        return gb(im*va,r)/np.maximum(gb(va,r),1.e-6)
    short=nsm(u-fit,3.7)
    big=nsm(u-fit,26.)
    noise=nsm(u-fit,8)
    scale1=va*np.clip(short-big,-.08,.09)
    scale2=va*np.clip(big,-.078,.090)
    # relative luminosity and actual high-frequency stellar flux
    st=nsm(np.minimum(stars,65)/(lum**.60),7.)
    bg=nsm(st,38.)
    sig=np.log(np.maximum(st,.015))-np.log(np.maximum(bg,.015))
    print('star distribution',np.round(np.percentile(sig[keep],[1,25,50,75,99]),3))
    knownstars=va*np.clip(sig,-.35,.45)
    d=scale1+scale2
    display=lambda a:np.uint8(np.clip(a*660+112,0,255))
    cv.imwrite('inspect/faintcloud.jpg',np.vstack([display(d),display(.23*knownstars)]),[1,97])
    np.savez('cache/ranges.npz',short=scale1,broad=scale2,st=knownstars,fit=fit,weight=va)
if __name__=='__main__':measure()

def boost():
    p=dict(np.load('cache/ranges.npz'))
    local=p['short']
    # Cap local contrast around bright stars. Avoid emphasizing small-scale noise.
    fine=gb(local,2.0)
    broad=p['broad']
    t=(5.5*gb(broad,3.)+4.45*(.24*local+.76*fine)).clip(-.52,.65)
    a=np.exp(t.astype('f'))
    np.save('cache/winter.npy',cv.resize(a,(W,H),interpolation=cv.INTER_CUBIC))
    print('log density gain',np.percentile(t,[.1,2.5,10,50,90,97.5,99.9]))
if __name__=='__main__':boost()
