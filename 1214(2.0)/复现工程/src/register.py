from calibration import *
from itertools import product
def centroid(k,p):
    im=mono(k)
    n=7 if k==B else 5
    sg=1.60 if k==B else 1.44
    dy,dx=np.mgrid[-n:n+1,-n:n+1].reshape(2,-1)
    x,y=((p[:,:2]-.5)/2).T
    xi,yi=np.rint(x).astype(int),np.rint(y).astype(int)
    a=im[yi[:,None]+dy,xi[:,None]+dx]
    bg=np.median(a[:,dx*dx+dy*dy>=n*n-1],axis=1,keepdims=True)
    a-=bg
    xx=x-xi;yy=y-yi
    for it in range(4):
        sx=dx-xx[:,None];sy=dy-yy[:,None]
        wt=np.exp(-(sx*sx+sy*sy)/(2*sg*sg))*a
        denom=np.maximum(wt.sum(1),1)
        xx+=np.clip((wt*sx).sum(1)/denom,-.55,.55)
        yy+=np.clip((wt*sy).sum(1)/denom,-.55,.55)
    o=p.copy()
    o[:,:2]=(np.c_[xi+xx,yi+yy]*2+.5)
    return o
def register(k,cal,c):
    lens='rect' if k==B else 'fish'
    p=pts(k)
    h=centroid(k,p)
    if k==B:
        with contextlib.redirect_stdout(io.StringIO()):f,r=ref(k,c)
    else:f,r=cal[k]
    i,j,d=match(f,r,c,p,lens,5.5 if k==B else 3.25)
    ss=uv(c[i,1:3])
    train=c[i,0]%5!=2
    for v in [p,h]:
        ok=(v[j,3]>=7.0)&train&(c[i,3]<=(7.65 if k==B else 6.6))
        pp=v[j,:2]
        t,u=fit(f,r,ss[ok],pp[ok],lens,.45 if k!=B else .61)
        e=project(u.apply(ss),t,lens)-pp
        val=~train
        print(k,'original' if v is p else 'recalc',len(i),ok.sum(),'test',hist(norm(e[val])),'bright test',hist(norm(e[val&(v[j,3]>=7)])))
    return t,u,h
def normcoord(k,p):
    center,scale=([3976,2652],[3976,2652]) if k==B else ([3527,2288],[1800,1800])
    return (p-center)/scale
def fit2(k,f,r,c,pp):
    base=k==B;lens='rect' if base else 'fish'
    i,j,d=match(f,r,c,pp,lens,4.5 if base else 2.6)
    ss=uv(c[i,1:3])
    train=c[i,0]%5!=2
    good=(pp[j,3]>=6.3)&(c[i,3]<=(7.85 if base else 6.95))
    ok=train&good
    p=pp[j,:2]
    t,u=fit(f,r,ss[ok],p[ok],lens,.4 if base else .29)
    q=project(u.apply(ss),t,lens)
    err=p-q
    val=(~train)&good
    return t,u,np.column_stack((c[i,0],p,q,err,train,good,c[i,3],pp[j,3]))
def finalcal():
    c=dense();assert c.shape[1]>4
    cal=loadcal()
    out={}
    rec={}
    for k in [B]+K:
        f,r,p=register(k,cal,c)
        g,v,stats=fit2(k,f,r,c,p)
        train=stats[:,7].astype(bool)
        good=stats[:,8].astype(bool)
        e=norm(stats[:,5:7])
        rec[k]={'bright_train':int((train&good).sum()),'bright_test':int((~train&good).sum()),'test':int((~train).sum()),'bright_test_err':hist(e[~train&good]).tolist(),'all_test_err':hist(e[~train]).tolist()}
        out[k]=[g.tolist(),v.as_matrix().tolist()]
        np.save('cache/matches'+k,stats)
    json.dump(out,open('cache/finesky.json','w'),indent=1)
    json.dump(rec,open('cache/fitstat.json','w'),indent=1)
def tosky(k,pp,cal):
    f,r=cal[k]
    return inverse(pp,f,'rect' if k==B else 'fish')@r.as_matrix()
def fromsky(k,s,cal,check=True):
    f,r=cal[k]
    v=s@r.as_matrix().T
    ok=v[...,2]>(.35 if k==B else -.15)
    q=project(v,f,'rect' if k==B else 'fish')
    if check:q[~ok]=np.nan
    return q
def travel(k,j,p,cal):return fromsky(j,tosky(k,p,cal),cal)
def crosscheck(cal,write=True):
    m=np.load('cache/matches'+B+'.npy')
    rec={}
    for k in K:
        a=np.load('cache/matches'+k+'.npy')
        ii,i,j=np.intersect1d(a[:,0],m[:,0],return_indices=True)
        q=travel(k,B,a[i,1:3],cal)
        err=norm(q-m[j,1:3])
        test=(a[i,7]==0)&(m[j,7]==0)
        good=(a[i,8]==1)&(m[j,8]==1)
        rec[k]={'matched':len(i),'test':int(test.sum()),'brighttest':int((test&good).sum()),'test_err':hist(err[test]).tolist(),'bright_test_err':hist(err[test&good]).tolist()}
        print('direct',k,len(i),(test&good).sum(),hist(err[test&good]),test.sum(),hist(err[test]))
        if write:np.save('cache/cross'+k,np.c_[ii,a[i,1:3],q,m[j,1:3],err,test,good])
    if write:json.dump(rec,open('cache/cross.json','w'),indent=1)
if __name__=='__main__':
    finalcal()
    crosscheck(loadcal('finesky'))

