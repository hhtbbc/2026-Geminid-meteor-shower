from photometry import *
def remapstrip(image,x,y):
    return cv.remap(image,np.float32(x),np.float32(y),cv.INTER_CUBIC,borderMode=cv.BORDER_REFLECT_101)
def directed(d,sx,sy):
    return cv.GaussianBlur(d,(0,0),sx,sigmaY=sy)
def scatter(x,axis=None):
    return 1.4826*np.median(np.abs(x-np.median(x,axis=axis,keepdims=True)),axis=axis)
def guide(id,df=0,dt=0):
    k=id[:4];p,a,L=pick(id)
    xs=np.arange(-L,L+1,dtype='d')
    def points(x,y):return p+np.stack(np.broadcast_arrays(x,y),axis=-1)@rot(a)
    basis=skyward(k,points(np.array([-8.,8.]),df+np.array([-8.,8.])*dt))
    plane=unit(np.cross(*basis))
    yy=np.zeros_like(xs)
    for _ in range(4):
        g=skyward(k,points(xs,yy))@plane
        h=skyward(k,points(xs,yy+1.))@plane
        yy-=(g/(h-g)).clip(-20,20)
    return yy
def straighten(im,c,V=30):
    y,x=np.indices((2*V+1,im.shape[1]))
    return remapstrip(im,x,y+c[None,:]+(im.shape[0]//2-V))
def correct(im,idx=np.r_[-19:-9,10:20],smooth=12):
    c=im.shape[0]//2
    side=im[c+idx]
    base=np.median(side,axis=0,keepdims=True)
    m=np.median(np.abs(side-base),axis=0,keepdims=True)
    base=np.mean(np.clip(side,base-2.3*m,base+2.3*m),axis=0)
    base=ndi.gaussian_filter1d(base,smooth,axis=0)
    return im-base
def getaxis(id,echo=False):
    k=id[:4];p,a,L=pick(id)
    s=data(id)
    raw1=lum(s['source']); xs=np.arange(-L,L+1)
    c0=guide(id)
    y=np.arange(-21.,22.)[:,None]
    u=straighten(raw1,c0,21)
    r=correct(u)
    d=directed(r,3.0,1.)
    noise=scatter(d[np.abs(y[:,0])>8])
    # robust fit of centering offsets to observed, PSF-scale subpixel ridge centroids
    cc=np.zeros_like(c0)
    for rad in [6,5,4,4,4]:
        rr=np.maximum(d-1.45*noise,0)*np.clip(1-(np.abs(y-cc)/rad)**2,0.,1.)
        means=(rr*y).sum(0)/np.maximum(rr.sum(0),1.)
        wt=(rr.sum(0)/max(noise,2)).clip(0,45)**1.45
        wt*=np.where(np.abs(xs)<(L*(.85 if L>250 else .58)),1.,.2)
        if id in ['0177','0013','9873','9812','0139']:wt*=np.abs(xs)<290
        if len(id)>4 or id in ('0479','0321','9742','9771'):wt*=np.abs(xs)<68
        def fitfun(v):return np.r_[np.sqrt(wt)*(means-v[0]-v[1]*xs/100),v[0]*3.,v[1]*2.]
        sol=least_squares(fitfun,[0.,0.],loss='soft_l1',f_scale=4.)
        cc=sol.x[0]+sol.x[1]*xs/100
    c=c0+cc
    if echo:print(id,sol.x,'range',c.min(),c.max())
    return c
def prof(id,c=None):
    p,a,L=pick(id)
    s=data(id)
    if c is None:c=getaxis(id)
    raw1=lum(s['source'])
    u=correct(straighten(raw1,c,26))
    d=directed(u,3.6,1.4)
    z=d[26]
    noise=scatter(d[np.r_[0:15,38:53]])
    return z/noise,noise,c,u
def ascii(id):
    zz,n,c,u=prof(id)
    L=len(zz)//2
    def code(z):
        if z<-3.0:return '_'
        if z<.7:return ' '
        if z<2:return '.'
        if z<3:return '-'
        if z<5:return '+'
        if z<10:return 'o'
        if z<20:return 'O'
        if z<40:return '*'
        if z<80:return '#'
        return '@'
    step=8 if L>=300 else 4
    x=np.arange(-L//step+1,L//step+1)*step
    print(f'{id:>6} {step:2} {x[0]:4} '+''.join(code(z) for z in zz[x+L])+f' {x[-1]:4} max={zz.max():5.1f} at {zz.argmax()-L:4} ctr={c[L]:4.1f} rot={(c[L+40]-c[L-40])*.716:4.1f}')
if __name__=='__main__':
    for id in K+list(XTRA):ascii(id)

