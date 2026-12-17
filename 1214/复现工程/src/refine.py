from register import *
# Use measured PSF first moments at high S/N, limit freedom of noisy centers.
def blend(k):
    p=pts(k)
    h=centroid(k,p)
    weight=np.clip((p[:,3]-4.5)/12,0,.92)
    delta=h[:,:2]-p[:,:2]
    w=weight/(1+(norm(delta)/(1.6 if k==B else 1.1))**4)
    p[:,:2]+=delta*w[:,None]
    return p
def ncal():
    cal=loadcal('finesky')
    c=dense()
    rec={};out={}
    for k in [B]+K:
        f,r=cal[k]
        p=blend(k)
        g,v,stats=fit2(k,f,r,c,p)
        train=stats[:,7].astype(bool)
        good=stats[:,8].astype(bool)
        e=norm(stats[:,5:7])
        rec[k]={'bright_train':int((train&good).sum()),'bright_test':int((~train&good).sum()),'test':int((~train).sum()),'bright_test_err':hist(e[~train&good]).tolist(),'all_test_err':hist(e[~train]).tolist()}
        print('mix',k,rec[k]['bright_test_err'],rec[k]['all_test_err'])
        out[k]=[g.tolist(),v.as_matrix().tolist()]
        np.save('cache/mix'+k,stats)
    json.dump(out,open('cache/plates.json','w'),indent=1)
    json.dump(rec,open('cache/mixedfit.json','w'),indent=1)
def correction(k,q,s,bw):
    if bw==0:return q
    valid=(s[:,7]==1)&(s[:,8]==1)
    p=s[valid,3:5]
    e=s[valid,5:7]
    d,i=cKDTree(p).query(q,k=50)
    w=np.exp(-.5*(d/bw)**2)/np.sqrt(1+(norm(e)/(.6 if k==B else .4))**2)[i]
    return q+np.sum(e[i]*w[...,None],axis=-2)/(w.sum(axis=-1,keepdims=True)+2.)
def cross2(k,cal,bw,m,a):
    ii,i,j=np.intersect1d(a[:,0],m[:,0],return_indices=True)
    pix=a[i,1:3]
    p=2*pix-correction(k,pix,a,bw)
    q=travel(k,B,p,cal)
    q=correction(B,q,m,bw*2.8)
    err=norm(q-m[j,1:3])
    test=(a[i,7]==0)&(m[j,7]==0)
    good=(a[i,8]==1)&(m[j,8]==1)
    r={'matched':len(i),'test':int(test.sum()),'brighttest':int((test&good).sum()),'test_err':hist(err[test]).tolist(),'bright_test_err':hist(err[test&good]).tolist()}
    arr=np.c_[ii,pix,q,m[j,1:3],err,test,good]
    return r,arr
def test():
    cal=loadcal('plates')
    m=np.load('cache/mix'+B+'.npy')
    for bw in [0,90,165,255,400]:
        rec={};stats=[]
        for k in K:
            a=np.load('cache/mix'+k+'.npy')
            rec[k],arr=cross2(k,cal,bw,m,a)
            stats.append(arr)
            if bw==0:np.save('cache/finalcross'+k,arr)
        u=np.vstack(stats)
        print('width',bw,'tested',len(u),hist(u[(u[:,8]==1)&(u[:,9]==1),7]),hist(u[u[:,8]==1,7]))
        if bw==0:json.dump(rec,open('cache/xcheck.json','w'),indent=1)
if __name__=='__main__':ncal();test()

