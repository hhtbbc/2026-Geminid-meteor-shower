"""Quantitative archive and independent angular/frame boundary validation."""
from delivercuts import *
from geometry import skyward,sensor,solution,radec,cKDTree,R,uv,norm, hist
from geometry import STEP,grid,pts
import shutil,itertools
CEN=np.array([(W-1)/2,(H-1)/2])
def dump(fp,thing):
    Path(fp).write_text(json.dumps(thing,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
def readjs(key):
    return json.loads(Path('cache',key+'.json').read_text())
def open_records():
    return {a['id']:a for a in readjs('records')}
def date(k):
    e=ex[k];s=e['DateTimeOriginal']
    return s[:10].replace(':','-')+' '+s[11:]+('.'+e['SubsecTimeOriginal'] if e['SubsecTimeOriginal'] else '')
def num(q):return float(q[0])/q[1]
def rotation(v):
    return np.rad2deg(np.arccos(np.clip(v,-1,1)))
def crossing():
    a=np.concatenate([np.load('cache/checked'+k+'.npy') for k in K])
    tt=a[a[:,8]==1];gg=tt[tt[:,9]==1]
    p=np.array([[-.5,CEN[1]],[W-.5,CEN[1]],[CEN[0],-.5],[CEN[0],H-.5],[-.5,-.5],[W-.5,H-.5],[-.5,H-.5],[W-.5,-.5]])
    v=skyward(B,p)
    fov=rotation((v[::2]*v[1::2]).sum(-1))
    fit=np.array([solution()[k][0] for k in K])
    return dict(matched=len(a),test=len(tt),test_unique_hip=len(set(tt[:,0])),cross_p50_68_90_95_99=hist(tt[:,7]).tolist(),bright_test=len(gg),bright_p50_68_90_95_99=hist(gg[:,7]).tolist(),fov_horizontal_vertical_diagonals_deg=fov.tolist(),fit_F_cx_cy_mean=fit[:,:3].mean(0).tolist(),fit_F_cx_cy_std=fit[:,:3].std(0).tolist(),optical_axis_deg={k:radec(solution()[k][1].as_matrix()[2]).tolist() for k in K+[B]})
def perim():
    x=np.arange(-.5,W,.5);x=x[x<=W-.5]
    y=np.arange(-.5,H,.5);y=y[y<=H-.5]
    pp=np.vstack([np.c_[x,x*0-.5],np.c_[x,x*0+H-.5],np.c_[0*y-.5,y],np.c_[0*y+W-.5,y]])
    return cKDTree(skyward(B,pp)),pp
def detail():
    ds=open_records()
    tree,edge=perim()
    ctr=solution()[B][1].as_matrix()[2]
    lines={};export={}
    zaxis=uv(np.array([[180.,89.85]]))[0]
    for id,r in ds.items():
        k=id[:4]
        t=dict(np.load('cache/trace'+id+'.npz'))
        x=np.linspace(int(t['lo']),int(t['hi']),4001)
        src=observed(t,x)
        v=skyward(k,src);q=sensor(B,v)
        # 4x denser than extraction. Include only the original 8796 frame.
        ok=((q>=-.5)&(q<size(B)-.5)).all(1)
        export[id+'_sensor']=src[::4].astype('f')
        export[id+'_sky_deg']=radec(v[::4])
        export[id+'_inside']=ok[::4]
        export[id+'_base']=np.where(ok[::4,None],q[::4],np.nan).astype('f')
        assert abs(r['visible_fraction']-np.mean(ok))<=.0011
        r['axis_distance_range_deg']=np.percentile(rotation(v@ctr),[0,100]).tolist()
        if ok.any():
            vis=q[ok]
            near=cKDTree(vis)
            r['visible_length_denser_px']=float(norm(vis[1:]-vis[:-1]).sum())
            r['visible_limit_xy']=vis[[0,-1]].tolist()
            r['position_angle_xy_deg_mod180']=float(np.rad2deg(np.arctan2(*(vis[-1]-vis[0])[::-1]))%180)
            m=.5*num(ex[k]['ExposureTime'])
            displacements=[]
            for sign in [-1,+1]:
                rt=R.from_rotvec(sign*zaxis*2*np.pi*m/86164.09)
                displacements.append(norm(sensor(B,rt.apply(v[ok]))-vis))
            r['timing_half_exposure_s']=m
            r['timing_half_exposure_max_px']=float(np.max(displacements))
            r['visible_fraction_denser']=float(ok.mean())
            d=mdata(id)
            oy,ox=np.nonzero((d['rgb']@REC709)>0)
            xx=ox+int(d['x']);yy=oy+int(d['y'])
            # Compare against hand-checked conservative clear sky below the trails.
            ceiling=np.interp(xx,*HORIZON.T)
            r['clearance_over_ridge_min_px']=float(np.min(ceiling-yy))
            r['bottom_y']=int(yy.max())
            assert np.all(yy<3520) and np.all(ceiling-yy>800)
            if id in INUSE:lines[id]=vis
            print(id,'visible',round(ok.mean(),4),'angle',round(r['position_angle_xy_deg_mod180'],1),'timebound',round(r['timing_half_exposure_max_px'],2))
        else:
            d,ix=tree.query(v)
            best=np.argmin(d)
            r['min_gap_to_image_deg']=float(np.degrees(2*np.arcsin(d[best]/2)))
            r['nearest_border_xy']=edge[ix[best]].tolist()
            assert r['min_gap_to_image_deg']>1
            print(id,'out by',round(r['min_gap_to_image_deg'],2))
    spacing=[]
    for i,j in itertools.combinations(INUSE,2):
        dist=cKDTree(lines[i]).query(lines[j])[0].min()
        spacing.append([float(dist),i,j])
    report=crossing()
    report['nearest_visible_axis_pair_px_id_id']=min(spacing)
    report['separation_to_ridge_min_px']=min(ds[id]['clearance_over_ridge_min_px'] for id in INUSE)
    report['timing_excursion_for_visible_tracks_px']=np.percentile([ds[id]['timing_half_exposure_max_px'] for id in INUSE],[0,100]).tolist()
    report['min_offframe_gap_deg']=min(d['min_gap_to_image_deg'] for d in ds.values() if not d['visible_fraction'])
    print('summary',str({k:v for k,v in report.items() if k!='optical_axis_deg'})[:1100])
    dump('cache/audit-records.json',ds)
    dump('cache/audit-report.json',report)
    np.savez_compressed('cache/curves-xy.npz',**export)
    return ds,report
if __name__=='__main__':detail()
