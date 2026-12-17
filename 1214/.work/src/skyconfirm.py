"""Independent plate solution for the exact camera JPEG used in the annotated PNG.
Deliberately does not import or read any of the previous optical or meteor solutions."""
import numpy as np, cv2 as cv, json, hashlib
from pathlib import Path
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
import itertools,tifffile
ROOT=Path('..')
DOCS=ROOT/'辐射点复核'
DOCS.mkdir(exist_ok=True)
D=Path('inspect/radiant');D.mkdir(exist_ok=True)
def get(a):return np.array(a,dtype=float)
def norm(a):return np.linalg.norm(a,axis=-1)
def uv(angles):
    a,d=np.radians(angles).T
    return np.column_stack((np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)))
def rd(q):
    return np.degrees(np.column_stack([np.arctan2(q[:,1],q[:,0])%(2*np.pi),np.arctan2(q[:,2],np.hypot(q[:,0],q[:,1]))]))
def unit(a):return a/norm(a)[...,None]
def cat():
    text=Path('cache/hip.full.tsv').read_text()
    a=get([[float(t.strip() or 'nan') for t in l.split('\t')[:6]] for l in text.splitlines() if l.strip() and l.strip()[0].isdigit()])
    a=a[np.isfinite(a[:,:4]).all(1)]
    a[:,1]+=np.nan_to_num(a[:,4])*26.95/3600000/np.cos(np.radians(a[:,2]))
    a[:,2]+=np.nan_to_num(a[:,5])*26.95/3600000
    return a[a[:,3].argsort()]
def stars(image):
    b=cv.cvtColor(image,cv.COLOR_BGR2GRAY).astype('f')
    l=cv.GaussianBlur(b,(0,0),.86)-cv.GaussianBlur(b,(0,0),3.6)
    mask=(l>3.75)&(cv.dilate(l,np.ones((7,7),'u1'))==l)
    mask[:7]=0;mask[618:]=0;mask[:,:7]=0;mask[:,-7:]=0
    y,x=np.where(mask)
    dy,dx=np.mgrid[-5:6,-5:6]
    patch=b[y[:,None,None]+dy,x[:,None,None]+dx]
    v=patch-np.median(patch[:,np.hypot(dx,dy)>4],1)[:,None,None]
    tot=(v*np.exp(-.5*(dx*dx+dy*dy)/2.6**2)).sum((1,2))
    w=v.clip(min=0)*np.exp(-.5*(dx*dx+dy*dy)/1.42**2)
    offsets=w.reshape(len(y),-1)@get([dx.ravel(),dy.ravel()]).T/w.sum((1,2))[:,None]
    pt=np.column_stack((x,y))+offsets
    return pt[tot.argsort()[::-1]]
def basis(a,b):
    w=unit(np.cross(a,b))
    return np.stack([a,np.cross(w,a),w],axis=-1)
def blind(pts,c):
    # pose candidates from all ordered pairs of the 185 brightest stars on the whole sky
    s=uv(c[:320,1:3]);tree=cKDTree(s)
    pix=unit(np.c_[(pts[:46]-[807.5,539.5])/1033.,np.ones(46)])
    a,b=np.where(~np.eye(185,dtype=bool))
    z=(s[a]*s[b]).sum(1);v=basis(s[a],s[b])
    result=[]
    for p,q in itertools.combinations(pix[:9],2):
        cand=np.flatnonzero(abs(z-p@q)<.022)
        mat=basis(p,q)@v[cand].transpose(0,2,1)
        nearest=tree.query(pix@mat,distance_upper_bound=.013)[0]
        count=(nearest<.013).sum(1)
        med=np.minimum(nearest,.013).mean(1)
        j=np.argmax(count-med/.02)
        result.append((count[j],med[j],mat[j]))
    best=sorted(result,key=lambda r:(-r[0],r[1]))[0]
    print('blind seed, votes',best[0],rd(best[2][2:]))
    return np.r_[Rotation.from_matrix(best[2]).as_rotvec(),1033.,1033.,807.5,539.5,np.zeros(6)]
def fwd(v,p):
    u=v@Rotation.from_rotvec(p[:3]).as_matrix().T
    ab=u[:,:2]/np.maximum(.03,u[:,2:])
    return ab,pix(ab,p)
def pix(ab,p):
    x,y=ab.T;fx,fy,cx,cy,k1,k2,k3,tx,ty,h=p[3:]
    r=x*x+y*y
    d=1+r*(k1+r*(k2+k3*r))
    return np.c_[cx+fx*(d*x+tx*(r+2*x*x)+ty*2*x*y)+h*y,cy+fy*(d*y+ty*(r+2*y*y)+tx*2*x*y)]
def reverse(pt,p):
    ab=(pt-p[5:7])/p[3:5]
    for _ in range(9):ab+=(pt-pix(ab,p))/p[3:5]
    return unit(np.c_[ab,np.ones(len(pt))])@Rotation.from_rotvec(p[:3]).as_matrix()
def solve(pts,c,p):
    tree=cKDTree(pts)
    for mag,t,n,z in [(4.5,19,5,3),(5.4,8,8,1),(6.,3,12,.6),(6.8,1.9,13,.3),(7.1,1.5,13,.25),(7.5,1.15,13,.24)]:
        cv0=c[c[:,3]<mag]
        vv=uv(cv0[:,1:3])
        keep=(vv@Rotation.from_rotvec(p[:3]).as_matrix()[2])>.62
        v=vv[keep];tab=cv0[keep]
        _,h=fwd(v,p)
        d,j=tree.query(h,distance_upper_bound=t)
        ok=np.flatnonzero(d<t)
        ii=ok[np.argsort(d[ok])]
        ii=ii[np.unique(j[ii],return_index=True)[1]]
        a=v[ii];b=pts[j[ii]]
        hip=tab[ii,0].astype(int)
        m=(hip%4!=1)&~np.isin(hip,[37279,32349,49669,30324,36188,50583,36850,37826,35550,31681,32362])
        def err(q):return (fwd(a[m],np.r_[q,p[n:]])[1]-b[m]).ravel()
        if m.sum()<=n:raise ValueError(m.sum())
        p[:n]=least_squares(err,p[:n],loss='soft_l1',f_scale=z,x_scale='jac').x
        er=norm(fwd(a,p)[1]-b)
        print(mag,len(er),m.sum(),'test err',np.round(np.percentile(er[~m],[50,95,100]),3))
    return p,np.column_stack((hip,tab[ii,1:4],b,er,m.astype(int)))
def main():
    with tifffile.TiffFile('raw/DSC08845.ARW') as f:
        pos,sz=[int(np.ravel(f.pages[0].tags.valueof(i))[0]) for i in (513,514)]
    with open('raw/DSC08845.ARW','rb') as f:
        f.seek(pos);jpeg=f.read(sz)
    assert jpeg==Path('inspect/8845ex.jpg').read_bytes()
    original=cv.imdecode(np.frombuffer(jpeg,'u1'),cv.IMREAD_COLOR)
    u=cv.imread('../DSC08845_gemini_annotated.png')
    assert original.shape==u.shape==(1080,1616,3)
    diff=(original!=u).any(2)
    assert not diff[319:].any()
    print('changed',diff.sum(),diff.size)
    pts=stars(original);c=cat();p,pairs=solve(pts,c,blind(pts,c))
    for hip in [37279,32349,49669,30324,36188,50583]:
        print('landmark',hip,pairs[pairs[:,0]==hip].round(3))
    print('center',rd(reverse(get([[807.5,539.5]]),p)))
    marks=get([[837,270],[830,141],[824,232],[992,108],[1223,151],[1255,63]])
    sc=reverse(marks,p)
    print('marks',rd(sc))
    print('model',p)
    np.savez(D/'jpeg.npz',p=p,pairs=pairs,marks=marks,sky=sc)
    np.savetxt(DOCS/'预览图恒星实测.csv',pairs,fmt=['%d','%.6f','%.6f','%.2f','%.3f','%.3f','%.4f','%d'],delimiter=',',header='HIP,RA_deg,Dec_deg,Vmag,x_preview,y_preview,residual_px,used_in_fit_1_yes',comments='')
    return p,pairs
if __name__=='__main__':main()

