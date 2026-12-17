"""Center the *ensemble*, never change the direction of a single event individually."""
from relocate import *
import artsearch as ar
from scipy.optimize import root
def plane_fit(v):
    # Directions of the fitted planes of the observed curves, normalized per event.
    return np.array([np.linalg.svd(t,full_matrices=False)[2][-1] for t in v])
def sphere_intersection(axes,near=A):
    n=plane_fit(axes)
    r=np.linalg.eigh(n.T@n)[1][:,0]; r*=np.sign(near@r)
    return r,np.degrees(np.arcsin(np.abs(n@r)))
def pixel_cross(paths):
    n=[];d=[]
    for q in paths:
        p=np.mean(q,axis=0)
        vec=np.linalg.svd(q-p,full_matrices=False)[2][-1]
        n.append(vec)
        d.append((p-C)@vec)
    x=np.linalg.lstsq(n,d,rcond=None)[0]
    return C+x,np.abs(np.array(d))
def setup(ids,z,s):
    v=SP[[EVENTS.index(i) for i in ids]]
    src,_=sphere_intersection(v,A0)
    f,j=unit(np.cross(A0,[0,0,1.])),unit(np.cross(A0,np.cross(A0,[0,0,1.])))
    def set_source(u):
        a=unit(src+f*u[0]+j*u[1])
        ang=np.arccos(a@A)
        ar.R0=Rot.from_rotvec(ang*unit(np.cross(a,A)))
        return a,ang
    def err(u,return_stats=False):
        orig,ang=set_source(u)
        adj=artrot(v,z,s)
        t=sensor(B,adj)
        pivot,perp=pixel_cross(t)
        if not return_stats:return pivot-C
        crossing,rad=sphere_intersection(adj)
        return dict(spherical_group_source_deg=radec(orig).tolist(),rotation_degrees=float(np.degrees(ang)),difference_from_all34_deg=float(np.rad2deg(np.arccos(orig@A0))),
            reference_px=C.tolist(),full_sequence_2d_fit_xy=pivot.tolist(),residual_px_planar=perp.tolist(),projected_great_circle_fit_xy=sensor(B,crossing[None,:])[0].tolist(),
            residual_post_warp_deg=rad.tolist(),fitted_ids=ids)
    opt=root(err,np.zeros(2),tol=1e-9)
    assert norm(err(opt.x))<.001
    return err(opt.x,True)
def create(label,z,s,ids,n,p):
    stats=setup(ids,z,s)
    print('center',stats['full_sequence_2d_fit_xy'],stats['projected_great_circle_fit_xy'])
    meta=produce(label,z,s,ids,n,params=p)
    assert min(meta['stats'][k]['percentage'] for k in ids)==100.
    meta.update(centering=stats,source_radiant_deg=stats['spherical_group_source_deg'],tone=p)
    dump(Path('inspect',label,'params.json'),meta)
    return meta
def choose(z,s,keep=40):
    ar.R0=R0
    q,e,d=landscape(z,s)
    return [k for k,x in zip(EVENTS,e) if x.min()>keep and k not in ['0048','0316b']]
def select(meta):
    ar.R0=Rot.from_rotvec(-A*np.deg2rad(meta['roll']))*Rot.from_matrix(meta['rotation'])
def settings():
    return {**P,'meteor':.775,'mpow':1.04,'mcolor':.89,'individual_exposure':{'0177':.55,'9771':1.34,'0321':1.40,'0048b':1.24,'0551':1.16,'9742':1.15,'9889':1.1,'9783':1.10}}
if __name__=='__main__':
    cases=[('main16',0,.425,57),('main17',-3,.38,50),('main13',-12,.585,70),('main12',0,.64,70),('main14',-15,.476,56),('main17b',0,.374,50)]
    for label,z,s,n in cases:
        ids=choose(z,s)
        create(label,z,s,ids,n,settings())
