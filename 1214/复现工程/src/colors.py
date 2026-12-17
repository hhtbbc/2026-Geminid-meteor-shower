from ridge import *
def measure(k):
    a=np.load('cache/mix'+k+'.npy')
    stars=a[(a[:,9]<7.5)&(a[:,10]>5.0)]
    radius=13 if k==B else 10
    dy,dx=np.mgrid[-radius:radius+1,-radius:radius+1]
    p=np.round(stars[:,1:3]/2).astype(int)*2
    r=raw(k)
    arr=r[p[:,1,None,None]+dy,p[:,0,None,None]+dx].astype('f')-512
    uns=arr.max((1,2))<15100
    out=[]
    for xn,yn in [(0,0),(1,0),(0,1),(1,1)]:
        ii=(dy%2==yn)&(dx%2==xn);rho=np.hypot(dx,dy)
        y=arr[:,ii&(rho<radius*.53)];u=arr[:,ii&(rho>radius*.79)]
        out.append(y.mean(1)-u.mean(1))
    a,b,c,d=out
    g=.5*(b+c)
    rgb=np.c_[a,g,d]/np.maximum(.01,g[:,None])
    return {int(stars[j,0]):rgb[j] for j in np.where(uns&(g>50)&(np.min(rgb,1)>.08))[0]}
def star_wb():
    base=measure(B)
    A=[]
    for k in K:
        f=measure(k)
        ab=np.array([[base[i],f[i]] for i in f if i in base])
        if len(ab):
            print(k,len(ab),np.round(np.median(ab[:,0]/ab[:,1],axis=0),3),np.round(np.median(ab[:,1],axis=0),3))
            A.append(ab)
    a=np.vstack(A)
    print('base',len(base),np.median(list(base.values()),axis=0),'ratio',np.median(a[:,0]/a[:,1],axis=0))
def ccm(k):
    import rawpy
    with rawpy.imread("raw/"+ex[k]['FileName']) as r:
        xyz=r.rgb_xyz_matrix[:3]
    rawmat=xyz@np.array([[0.4124564,0.3575761,0.1804375],[0.2126729,0.7151522,0.0721750],[0.0193339,0.1191920,0.9503041]])
    return np.linalg.inv(rawmat/rawmat.sum(1)[:,None]).astype('f')
if __name__=='__main__':star_wb()
