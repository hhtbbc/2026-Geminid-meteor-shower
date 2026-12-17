from metrics import *
from scipy.spatial.transform import Rotation as Rot
from skyconfirm import reverse
a_jpeg=np.load('seed/jpeg.npz')
mp=np.array([[837.,270.]])
A0=uv(np.array([readjs('angles')['apparent_intersection_of_34_main_great_circles_deg']]))[0]
A=reverse(mp,a_jpeg['p'])[0]
C=sensor(B,A[None,:])[0];ANG=np.arccos(A0@A)
R0=Rot.from_rotvec(ANG*unit(np.cross(A0,A)))
def orientation(roll):return Rot.from_rotvec(A*np.radians(roll))*R0
rec=readjs('audit-records')
arcs=np.load('cache/curves-xy.npz')
SP=np.array([uv(arcs[i+'_sky_deg']) for i in EVENTS])
h=np.load('cache/skyline.npy')
def artrot(v,z,scale=1,inv=False):
    if inv:
        if scale!=1:
            w=v@A
            theta=np.arccos(np.clip(w,-1,1))/scale
            v=np.cos(theta)[...,None]*A+np.sin(theta)[...,None]*unit(v-w[...,None]*A)
        return v@orientation(z).as_matrix()
    p=v@orientation(z).as_matrix().T
    if scale!=1:
        w=p@A
        theta=np.arccos(np.clip(w,-1,1))*scale
        p=np.cos(theta)[...,None]*A+np.sin(theta)[...,None]*unit(p-w[...,None]*A)
    return p
def landscape(z,scale=1,points=SP,fast=False):
    v=artrot(points,z,scale)
    if fast:
        f,rt=solution()[B]
        x=v@rt.as_matrix().T
        q=project(x,f,'rect')
        q[x[...,2]<.6]=np.nan
    else:q=sensor(B,v)
    clearance=np.interp(q[...,0],np.arange(W),h)-q[...,1]
    edge=np.minimum(np.minimum(q[...,0],W-1-q[...,0]),np.minimum(q[...,1],clearance))
    return q,edge,clearance
def listing(z=0,scale=1,all0=False):
    q,e,d=landscape(z,scale)
    print('roll',z,scale)
    for i,x,r,cl in zip(EVENTS,q,e,d):
        ok=r>=0
        if not ok.any() and not all0:continue
        q1=x[[0,-1]]
        ang=np.degrees(np.arctan2(*(x[500]-C)[::-1]))%360
        vals=x[ok]
        rr=norm(vals[-1]-vals[0]) if ok.any() else 0
        print('%5s %6i %5.1f %4i %5i %6i %4i %4i   %5i %6i  %3i'% (i,rec[i]['cut_peak'],rec[i]['angle_deg'],ok.sum(),rr,np.nan_to_num(r.min(),nan=-9999),np.nan_to_num(cl.min(),nan=-9999),np.nan_to_num(q1[0,0],nan=-9999),np.nan_to_num(q1[0,1],nan=-9999),np.nan_to_num(q1[1,0],nan=-9999),np.nan_to_num(q1[1,1],nan=-9999)),round(ang,1))
def examine(scale):
    stats=[]; E=SP[:,::20]
    for z in np.arange(-180,180,1):
        q,e,d=landscape(z,scale,E,True)
        ok=e>=0
        allok=e>=75
        ids=tuple(i for i,v in zip(EVENTS,ok) if v.any())
        complete=tuple(i for i,v in zip(EVENTS,allok) if v.all())
        width=np.array([rec[i]['angle_deg'] for i in EVENTS])
        level=np.minimum(1,(np.array([rec[i]['cut_peak'] for i in EVENTS])/2800)**.57)
        pos=(q[:,len(q[0])//2]-C);r=np.degrees(np.arctan2(pos[:,1],pos[:,0]))%360
        n_good=allok.all(1)
        w=level*((width/6)**.52)*(.45*ok.mean(1)+.55*n_good)
        hist=np.histogram(r[n_good],np.arange(0,361,60),weights=w[n_good])[0]
        stats.append((int(z),len(ids),len(complete),float(w.sum()),round(float(np.sqrt(hist).sum()),2),ids,complete))
    print('Scale',scale)
    for metric in range(1,5):
        top=[];print('metric',metric)
        for k in sorted(stats,key=lambda s:-s[metric]):
            if any(abs(k[0]-q[0])<19 for q in top):continue
            top.append(k)
            if len(top)>=5:break
        print('; '.join(f'{x[0]}° {x[1]}/{x[2]} {x[3]:.1f} {x[4]}' for x in top))
    Path(f'cache/roll{scale}.json').write_text(json.dumps(stats))
if __name__=='__main__':
    for scale in [1,.85,.75,.65,.55]:examine(scale)

