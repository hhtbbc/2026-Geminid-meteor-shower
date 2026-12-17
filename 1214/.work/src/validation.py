
"""Direction checks independent of the detector. No directions are changed in this step."""
from metrics import *
from photometry import SEEDS
from ridge import pick,rot,prof,guide
def plane(id):
    p,a,L=pick(id)
    if id in EVENTS:
        t=dict(np.load('cache/trace'+id+'.npz'))
        q=observed(t,np.linspace(t['lo'],t['hi'],3))
    else:
        z,n,c,u=prof(id)
        lo,hi=readjs('spans')[id]
        x=np.linspace(lo,hi,3)
        q=p+np.column_stack((x,np.interp(x,np.arange(len(c))-L,c)))@rot(a)
    v=skyward(id[:4],q)
    normal=unit(np.cross(v[0],v[-1]))
    return normal,v[1]
def checkangles():
    info=readjs('audit-records')
    groups=['9873p 9880p 9889p','0025p 0034p 0048p','0096p 0116p 0126p','0253p 0274p','0479p 0497p 0551p']
    coords={}
    for id in SEEDS:
        v,m=plane(id)
        coords[id]=dict(normal=v.tolist(),center=radec(m).tolist())
    A=np.array([coords[id]['normal'] for id in K])
    def res(r):
        return np.rad2deg(np.arcsin(A@uv(r[None,:])[0]))
    seed=np.array([112.45,32.94])
    fit=least_squares(res,seed,loss='soft_l1',f_scale=.5)
    direction=uv(fit.x[None,:])[0]
    print('direction, P50, 95, max',fit.x,np.percentile(abs(fit.fun),[50,95,100]))
    for id,d in coords.items():
        d['distance_to_group_deg']=float(np.degrees(np.arcsin(np.dot(d['normal'],direction))))
    measured={'reference_deg':seed.tolist(),'apparent_intersection_of_34_main_great_circles_deg':fit.x.tolist(),'deviation_P50_95_100_deg':np.percentile(abs(fit.fun),[50,95,100]).tolist(),'cross_frame_groups':{},'trail_great_circle_diagnostics':coords,'notes':'Robust least squares intersection of observed great circles is a direction check, not a constraint or a meteor orbit. Angle between axes ignores the normal sign.'}
    for g in groups:
        j=g.split()
        u=np.array([coords[i]['normal'] for i in j])
        pair=np.max(np.rad2deg(np.arccos(np.clip(np.abs(u@u.T),0,1))))
        v=uv(np.array([coords[i]['center'] for i in j]))
        step=np.rad2deg(np.arccos((v[:-1]*v[1:]).sum(1)))
        t=np.diff([times(i[:4]) for i in j])
        measured['cross_frame_groups'][g]=dict(max_normal_separation_deg=float(pair),step_s=t.tolist(),arc_steps_deg=step.tolist())
        print('group',g,round(pair,2),'arc',step.round(2),'time',t)
    for i in INUSE:print('adopted',i,round(coords[i]['distance_to_group_deg'],3))
    dump('cache/angles.json',measured)
if __name__=='__main__':checkangles()

