from common import *
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation as R
from scipy.spatial import cKDTree
from functools import lru_cache
def norm(x):return np.linalg.norm(x,axis=-1)
def unit(x):return x/np.maximum(norm(x)[...,None],1e-20)
def uv(coords):
    ra,de=np.deg2rad(coords).T[:2]
    return np.column_stack([np.cos(ra)*np.cos(de),np.sin(ra)*np.cos(de),np.sin(de)])
def radec(x):
    return np.rad2deg(np.stack([np.arctan2(x[...,1],x[...,0])%(2*np.pi),np.arcsin(np.clip(unit(x)[...,2],-1,1))],axis=-1))
def catalog():
    feats=json.load(open('cache/bright.json'))['features']
    return np.array(sorted([[o['id'],*o['geometry']['coordinates'],o['properties']['mag']] for o in feats],key=lambda x:x[3]))
cat=catalog()
def pts(k):return np.load('cache/pts'+k+'.npy')
def project(v,f,lens='fish'):
    x,y,z=np.moveaxis(v,-1,0)
    r=np.hypot(x,y)
    t= np.arctan2(r,z) if lens=='fish' else r/np.maximum(1e-8,z)
    q=t**2
    F,cx,cy,k1,k2,k3,k4,tx,ty,df,shear=f
    rad=t*(1+q*(k1+q*(k2+q*(k3+q*k4))))
    xc=x*(rad/(r+1e-16)); yc=y*(rad/(r+1e-16))
    a=xc*xc;b=yc*yc;c=2*xc*yc
    return np.stack([F*(xc+(3*a+b)*tx+c*ty)+cx+shear*yc,(F+df)*(yc+(3*b+a)*ty+c*tx)+cy],axis=-1)
def inverse(p,f,lens='fish',iters=7):
    F,cx,cy,k1,k2,k3,k4,tx,ty,df,shear=f
    xs=(p[...,0]-cx)/F;ys=(p[...,1]-cy)/(F+df);x=xs;y=ys
    for _ in range(4):
        a=x*x;b=y*y;c=2*x*y
        x,y=xs-(3*a+b)*tx-c*ty-y*(shear/F),ys-(3*b+a)*ty-c*tx
    r=np.hypot(x,y)
    t=np.minimum(r,1.66) if lens=='fish' else r.copy()
    for _ in range(iters):
        if lens=='fish':t=np.minimum(t,1.87)
        q=t*t
        t=t-(t*(1+q*(k1+q*(k2+q*(k3+q*k4))))-r)/np.maximum(.05,1+q*(3*k1+q*(5*k2+q*(7*k3+q*(9*k4)))))
    if lens!='fish': t=np.arctan(t)
    s=np.sin(t)/(r+1e-16)
    return np.stack((x*s,y*s,np.cos(t)),axis=-1)
def showfit(f,r,ss,pp,lens='fish'):
    print(lens,'f',f,'center',radec(r.as_matrix()[2]))
    q=project(r.apply(ss),f,lens)
    print(np.round(np.column_stack((pp,q,pp-q,norm(q-pp))),1))
def first(k):
    seeds=json.load(open('cache/seed.json'))[k]
    ids={int(i):sid for i,sid in seeds.items() if int(i)<(35 if k!=B else 21) and sid%5!=2}
    if k!=B:
        f0=np.r_[1308.,3536.,2295.,-.03288,-.00222,-.00054,.000023,.00023,-.0001,-.1,-.268]
        lens='fish'
    else:
        f0=np.r_[5115.,3976.,2652.,-.027,.019,np.zeros(6)]
        lens='rect'
    p=pts(k)
    pp=p[list(ids),:2]
    ss=uv(np.array([cat[cat[:,0]==sid][0,1:3] for sid in ids.values()]))
    r=R.align_vectors(inverse(pp,f0,lens),ss)[0]
    showfit(f0,r,ss,pp,lens)
    def err(v):
        return (project(R.from_rotvec(v[:3]).apply(ss),np.r_[v[3:],f0[3 if len(v)==6 else 5:]],lens)-pp).ravel()
    res=least_squares(err,np.r_[r.as_rotvec(),f0[:5]],loss='soft_l1',f_scale=2,x_scale='jac')
    f=np.r_[res.x[3:],f0[5:]]
    r=R.from_rotvec(res.x[:3])
    showfit(f,r,ss,pp,lens)
    return f,r
if __name__=='__main__':
    for k in ['9457','0551',B]:first(k)

