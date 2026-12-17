from optics import *
import warnings,contextlib,io
def hist(u):
    if not len(u):return []
    return np.round(np.percentile(u,[50,68,90,95,99]),3)
def dense():
    p=Path('cache/hip.full.tsv')
    if not p.exists():return cat
    a=np.array([[float(s.strip() or 'nan') for s in l.split('\t')] for l in p.read_text().splitlines() if l.strip() and l.strip()[0].isdigit()])
    a=a[np.isfinite(a[:,:4]).all(1)]
    # proper motions (pmRA already contains cos(delta))
    a[:,1]+=np.nan_to_num(a[:,4])*26.95/3600000/np.cos(np.deg2rad(a[:,2]))
    a[:,2]+=np.nan_to_num(a[:,5])*26.95/3600000
    return a[a[:,3].argsort()]
def match(f,r,c,p,lens,dmax):
    v=r.apply(uv(c[:,1:3]))
    ok=v[:,2]>(-.08 if lens=='fish' else .57)
    ids=np.flatnonzero(ok)
    q=project(v[ok],f,lens)
    d,j=cKDTree(p[:,:2]).query(q)
    idx=np.flatnonzero(d<=dmax)
    idx=idx[d[idx].argsort()]
    idx=idx[np.unique(j[idx],return_index=True)[1]]
    return ids[idx],j[idx],d[idx]
def fit(f,r,ss,pp,lens,sig=1.,nx=11):
    def err(v):
        return (project(R.from_rotvec(v[:3]).apply(ss),np.r_[v[3:],f[nx:]],lens)-pp).ravel()
    res=least_squares(err,np.r_[r.as_rotvec(),f[:nx]],loss='soft_l1',f_scale=sig,x_scale='jac',max_nfev=50)
    return np.r_[res.x[3:],f[nx:]],R.from_rotvec(res.x[:3])
def optimize(k,f,r,c,seq=None,echo=False,train=True):
    lens='rect' if k==B else 'fish'
    p=pts(k)
    if seq is None:
        if k==B:seq=[(33,5.5,4,7),(15,6,2,11),(10,7,1.7,11),(5,8.4,1,11),(4,8.5,.8,11)]
        else:seq=[(26,5,2,6),(16,5.8,1,7),(6,6.6,.6,11),(3.5,7.3,.48,11),(2.8,8,.4,11)]
    for d,m,s,n in seq:
        cut=c[c[:,3]<m]
        i,j,old=match(f,r,cut,p,lens,d)
        # Reserve 20 percent of HIP numbers for independent validation
        ok=(cut[i,0]%5!=2) if train else np.ones_like(i,dtype=bool)
        ss=uv(cut[i,1:3])
        pp=p[j,:2]
        f,r=fit(f,r,ss[ok],pp[ok],lens,s,n)
        d2=norm(project(r.apply(ss),f,lens)-pp)
        if echo:print(k,len(i),'before',hist(old),'fit',hist(d2[ok]),'test',hist(d2[~ok]),'axis',radec(r.as_matrix()[2]).round(4))
    if echo:print(f)
    return f,r
def modeltest(f,r,k='9457',c=cat):
    p=pts(k)
    i,j,d=match(f,r,c,p,'fish',2.5)
    ss=uv(c[i,1:3]);pp=p[j,:2];tr=c[i,0]%5!=2
    rec={}
    for model in ['equidistant','equisolid','odd5','odd7','odd9+decentering']:
        a=f.copy();n=3
        a[3:]=0
        if model=='equisolid':a[3:7]=[-1/24,1/1920,-1/322560,1/92897280]
        if model.startswith('odd'):n={'odd5':5,'odd7':6,'odd9+decentering':11}[model];a[3:n]=f[3:n]
        b,t=fit(a,r,ss[tr],pp[tr],'fish',1.0 if n>3 else 5.,n)
        err=norm(project(t.apply(ss),b,'fish')-pp)
        print('check',model,'sample',len(i),len(err[~tr]),'validation',hist(err[~tr]),'fit',hist(err[tr]),b.round(6))
        rec[model]=dict(sample=int(len(i)),train=int(tr.sum()),validation=int((~tr).sum()),coef=b.tolist(),train_percentiles=hist(err[tr]).tolist(),test_percentiles=hist(err[~tr]).tolist())
    json.dump(rec,open("cache/projection-test.json","w"),indent=2)
def ref(k,c):
    with contextlib.redirect_stdout(io.StringIO()):
        f,r=first(k)
    f,r=optimize(k,f,r,c,echo=True)
    return f,r
def fish_initial():
    out={}
    f,r=ref('9457',cat)
    modeltest(f,r)
    for k in K:
        if k=='0551':
            a,b=ref(k,cat)
            out[k]=[a.tolist(),b.as_matrix().tolist()]
            continue
        t=times(k)-times('9457')
        r0=r*R.from_rotvec([0.,0.,-2*np.pi*t/86164.09])
        a,b=optimize(k,f,r0,cat,seq=[(18,5.5,1.8,0),(6,6.,.6,3),(3,6.25,.4,3)])
        i,j,d=match(a,b,cat,pts(k),'fish',2.8)
        print(k,len(i),hist(d),'axis',radec(b.as_matrix()[2]).round(4),'drift',(np.rad2deg((b*r0.inv()).as_rotvec())*60).round(2))
        assert len(i)>250,(k,'check seed')
        out[k]=[a.tolist(),b.as_matrix().tolist()]
    json.dump(out,open('cache/initial.json','w'))
def loadcal(idx='initial'):
    return {k:(np.array(f),R.from_matrix(r)) for k,(f,r) in json.load(open('cache/'+idx+'.json')).items()}
if __name__=='__main__':fish_initial()

