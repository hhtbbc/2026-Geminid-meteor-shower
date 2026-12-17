from centering import *
from reviewopt import cuts
PRIMARY='final16'
WIDE='final12'
NATIVE='exact7'
def make_primary():
    # No roll. All retained trajectories clear the frame as complete arcs.
    p=settings()
    p.update(meteor=.855,mpow=1.035,mcolor=.82)
    p['individual_exposure'].update({'9457':1.07,'9564':1.14,'9771':1.40,'0321':1.54,'0177':.535,'0048b':1.23,'0551':1.23,'9742':1.16,'0139':1.10,'9873':1.01,'9889':1.19,'9783':1.16,'0064':.94,'0116':.86})
    ids=choose(0,.425)
    assert len(ids)==16 and set(OLD_IDS)<=set(ids)
    g=create(PRIMARY,0,.425,ids,62,p)
    cuts(PRIMARY,p=p)
    return g
def make_wide():
    p=settings()
    p.update(meteor=.575,mpow=1.08,mcolor=.85)
    ids=choose(0,.64)
    assert len(ids)==12 and set(OLD_IDS)<=set(ids)
    return create(WIDE,0,.64,ids,82,p)
def make_native():
    ids=['9742','9771','9783','9955','0048b','0064','0479']
    stats=setup(ids,0,1)
    p={**P,'meteor':.45,'mpow':1.13,'mcolor':.9,'individual_exposure':{'9771':1.27,'0048b':1.12,'9783':1.4,'0064':1.05,'9742':1.06}}
    meta=produce(NATIVE,0,1,ids,104,params=p)
    meta.update(centering=stats,source_radiant_deg=stats['spherical_group_source_deg'],tone=p)
    dump(Path('inspect',NATIVE,'params.json'),meta)
    cuts(NATIVE,p=p)
    return meta
def median_width(m,level=.5):
    y,x=np.nonzero(m>m.max()*.025)
    v=np.column_stack((x,y))
    v=v-v.mean(0)
    ax=np.linalg.svd(v,full_matrices=False)[2]
    uv=v@ax.T
    u=uv[:,0]
    v=uv[:,1]
    a=np.arange(np.ceil(u.min())+4,np.floor(u.max())-4,2.)
    x0,y0=np.nonzero(m.T>m.max()*.025)
    pix=np.arange(-25.,25.01,.1)
    pts=a[:,None,None]*ax[0]+pix[None,:,None]*ax[1]+[x0.mean(),y0.mean()]
    sample=cv.remap(m.astype('f'),pts.astype('f'),None,cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
    peak=sample.max(1)
    mask=peak>m.max()*.25
    w=(sample>level*peak[:,None]).sum(1)*.1
    return np.percentile(w[mask],[10,50,90]).tolist()
def assess(label):
    d=Path('inspect',label)
    meta=json.load(open(d/'params.json'))
    out={}
    for i in meta['ids']:
        md=dict(np.load(d/f'mapped{i}.npz'))
        m=md['rgb']
        light=emission(m,i,meta['tone'])
        y,x=int(md['y']),int(md['x'])
        before=imarr('bg16')[y:y+m.shape[0],x:x+m.shape[1]]
        v=blend(before,m,i,meta['tone'])
        ylin=m@REC709
        lum=light@REC709
        delta=(srgb8(pro2raw(cc(v))).astype('f')-srgb8(pro2raw(cc(before))))@REC709
        vmax=int(np.max(v[delta>0]))
        fac=median_width(lum)
        out[i]=dict(linear_width_px_p10_p50_p90=fac,peak_delta_luma_jpg=float(delta.max()),peak_channel_u16=vmax,peak_screen_light=float(lum.max()),connected_half_pct=cv.connectedComponents(np.uint8(ylin>ylin.max()*.005))[0]-1,contrast=(np.sum(delta>20)/meta['stats'][i]['length']).item(),peak_source=float(ylin.max()))
        print(i,'width',np.round(fac,2),vmax,out[i]['connected_half_pct'],round(out[i]['contrast'],2))
    meta['measured_after_mapping']=out
    dump(d/'params.json',meta)
    return meta
def freeze(label=PRIMARY):
    d=Path('inspect',label)
    meta=json.load(open(d/'params.json'))
    for id in meta['ids']:
        shutil.copyfile(d/('mapped'+id+'.npz'),Path('cache','mapped'+id+'.npz'))
    dump('cache/chosen.json',meta)
    print('selected',label,meta['ids'])
if __name__=='__main__':
    make_primary(); assess(PRIMARY)
    make_wide(); assess(WIDE)
    make_native(); assess(NATIVE)
    freeze()
