from grade import *
from geometry import skyward,sensor
from scipy.interpolate import RectBivariateSpline
def fieldmap():
    # sidereal track of a fixed sky direction in the uncorrected Tamron frame
    y,x=np.mgrid[0:H+80:80,0:W+80:80]
    points=np.stack([x,y],axis=2)
    v=skyward(B,points)
    omega=uv(np.array([[180.,89.85]]))[0]*2*np.pi*3.2/86164.09
    d=sensor(B,v@R.from_rotvec(.5*omega).as_matrix().T)-sensor(B,v@R.from_rotvec(-.5*omega).as_matrix().T)
    return [RectBivariateSpline(y[:,0],x[0],comp) for comp in d.transpose(2,0,1)]
def deblur(t,fields,x0,y0,n=3,scale=.83):
    Y=t@LWT
    h,w=Y.shape
    dx,dy=[field(np.arange(y0,y0+h),np.arange(x0,x0+w)).astype('f')*scale for field in fields]
    y,x=np.indices(Y.shape,dtype='f')
    # seven midpoint samples of the exposure. Boundary handling is reflective for the deconvolution.
    maps=[cv.convertMaps(x+dx*o,y+dy*o,cv.CV_16SC2) for o in np.array([-3,-2,-1,1,2,3],dtype='f')/7.]
    def avg(a):
        z=a.copy()
        for m1,m2 in maps:z+=cv.remap(a,m1,m2,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        return z*(1/7)
    reg=11.
    est=Y.copy()
    for j in range(n):
        step=avg(np.minimum((Y+reg)/(avg(est)+reg),2.4))
        est*=step
    # preserve dim flux, protect the profiles of saturated objects from ringing 
    wt=.90*smoothstep(gb(Y,1.3)/170.)
    wt*=1-.59*smoothstep((gb(Y,2.25)-3700.)/7200)
    ratio=np.clip((est+1)/(Y+1),.06,2.45)
    return t*(1+wt*(ratio-1))[...,None]
def doall(n=3,scale=.83):
    m=fieldmap()
    f=imarr('stars')
    a=np.lib.format.open_memmap('cache/restored.npy',mode='w+',shape=f.shape,dtype='f')
    for i in range(0,H,420):
        j=min(H,i+420);lo=max(0,i-48);hi=min(H,j+48)
        r=deblur(f[lo:hi],m,0,lo,n,scale)
        a[i:j]=r[i-lo:j-lo]
        print(i,j,float(a[i:j].sum()/f[i:j].sum()) if np.max(f[i:j])>0 else 1.)
    a.flush()
def evaluate():
    sol=fieldmap()
    s=np.load('cache/mix8845.npy')
    q=s[(s[:,9]<7)&(s[:,10]>12),1:3]
    q=q[q[:,1]<3570]
    v=np.stack([spline(q[:,1],q[:,0],grid=False) for spline in sol],axis=1)
    y,x=np.mgrid[-10:11,-10:11]
    i,j=np.round(q.T).astype(int)
    i,j=i[:,None,None],j[:,None,None]
    out=[]
    for path in ['stars','restored']:
        t=imarr(path)
        a=t[j+y,i+x]@LWT
        sel=(a.max((1,2))<12400)&(a.max((1,2))>600)
        z=a[sel].copy()
        z*=np.hypot(x,y)<8.5
        p=unit(v[sel])[:,None,None]
        track=p[:,:,:,0]*x+p[:,:,:,1]*y
        tran=-p[:,:,:,1]*x+p[:,:,:,0]*y
        wt=z/z.sum((1,2))[:,None,None]
        def cov(u):
            m=(wt*u).sum((1,2));return np.sqrt((wt*u*u).sum((1,2))-m*m)
        print(path,sel.sum(),'motion expected in pixels',hist(norm(v[sel])),'along/across (rms)',hist(cov(track)),hist(cov(tran)))
        out.append(((a*x).sum((1,2))/np.maximum(1,a.sum((1,2))),(a*y).sum((1,2))/np.maximum(1,a.sum((1,2)))))
    print('centre shift percentiles in px',hist(norm(np.array(out[1]).T-np.array(out[0]).T)))
if __name__=='__main__':doall();evaluate()

