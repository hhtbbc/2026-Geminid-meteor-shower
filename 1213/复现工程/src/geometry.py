from refine import *
from scipy.ndimage import map_coordinates
STEP=60
def buildgrids():
    for k in [B]+K:
        s=np.load('cache/mix'+k+'.npy')
        ny,nx=np.ceil(size(k)[::-1]/STEP).astype(int)+1
        yy,xx=np.mgrid[:ny,:nx]
        q=np.stack([xx,yy],axis=-1)*STEP
        valid=(s[:,7]==1)&(s[:,8]==1)
        p=s[valid,3:5]
        e=s[valid,5:7]
        d,i=cKDTree(p).query(q,k=140)
        bw=390 if k==B else 140
        w=np.exp(-.5*(d/bw)**2)/np.sqrt(1+(norm(e)/(.6 if k==B else .4))**2)[i]
        g=np.sum(e[i]*w[...,None],axis=-2)/(w.sum(axis=-1,keepdims=True)+2.)
        np.save('cache/grid'+k,g.astype('f'))
@lru_cache(None)
def grid(k):return np.load('cache/grid'+k+'.npy')
def refinepix(k,p):
    shape=p.shape
    x=p.reshape(-1,2)
    g=grid(k)
    return np.stack([map_coordinates(g[...,a],x[:,::-1].T/STEP,order=3,mode='nearest') for a in range(2)],axis=-1).reshape(shape)
@lru_cache(None)
def solution():return loadcal('plates')
def skyward(k,p):
    return tosky(k,p-refinepix(k,p),solution())
def sensor(k,s,check=True):
    q=fromsky(k,s,solution(),check)
    return q+refinepix(k,q)
def warp(k,j,p,check=True):
    return sensor(j,skyward(k,p),check)
def validate():
    m=np.load('cache/mix'+B+'.npy')
    rec={};stats=[]
    for k in K:
        a=np.load('cache/mix'+k+'.npy')
        ii,i,j=np.intersect1d(a[:,0],m[:,0],return_indices=True)
        pix=a[i,1:3]
        q=warp(k,B,pix)
        err=norm(q-m[j,1:3])
        test=(a[i,7]==0)&(m[j,7]==0)
        good=(a[i,8]==1)&(m[j,8]==1)
        rec[k]={'matched':len(i),'test':int(test.sum()),'brighttest':int((test&good).sum()),'test_err':hist(err[test]).tolist(),'bright_test_err':hist(err[test&good]).tolist()}
        arr=np.c_[ii,pix,q,m[j,1:3],err,test,good]
        stats.append(arr)
        np.save('cache/checked'+k,arr)
        print(k,rec[k],'round trip p99',hist(norm(warp(B,k,q)-pix)))
    u=np.vstack(stats)
    print('tested',len(u),int((u[:,8]*u[:,9]).sum()),hist(u[(u[:,8]==1)&(u[:,9]==1),7]),int(u[:,8].sum()),hist(u[u[:,8]==1,7]))
    json.dump(rec,open('cache/checked.json','w'),indent=1)
if __name__=='__main__':buildgrids();validate()

