"""Spatial verification on decoded master TIFF and no-trail TIFF.
Sample actual changes normal to the independent sky-registered centre curves.
"""
from metrics import *
def assay():
    baseline=tf.imread(ROOT/'07_精修备选'/'DSC08845_ProPhoto_16bit.tif',maxworkers=3)
    main=tf.imread(MAIN,maxworkers=3)
    profiles={}
    zero=0; nonzero=0; below=0
    yb=np.load('cache/skyline.npy')
    actual=np.zeros((H,W),'u1')
    for i in INUSE:
        z=dict(np.load('cache/psd'+i+'.npz'))
        a,b=np.nonzero(z['mask'])
        actual[a+z['y'],b+z['x']]+=1
    assert actual.max()==1
    for s in strips():
        w=np.any(baseline[s]!=main[s],-1)
        assert np.array_equal(w,actual[s]>0)
        assert np.all(baseline[s]<=main[s])
        below+=np.count_nonzero(w&(np.arange(s.start,s.stop)[:,None]>=yb[None,:]))
        nonzero+=w.sum()
        zero+=np.count_nonzero(~w)
    res={'total_pixels':int(W*H),'unchanged_pixels':int(zero),'changed_pixels':int(nonzero),'max_overlap':int(actual.max()),'at_or_below_ridge':int(below),'exact_changed_area_equals_masks':True,'off_mask_changes':0}
    assert nonzero==readjs('master')['nonzero_pixels'] and below==0
    print(res)
    curves=np.load('cache/curves-xy.npz')
    for i in INUSE:
        vals=curves[i+'_base']
        v=vals[np.isfinite(vals).all(1)].astype('d')
        length=np.cumsum(np.r_[0,norm(v[1:]-v[:-1])])
        m=np.arange(4,length[-1]-4,1.)
        c=np.array([np.interp(m,length,t) for t in v.T]).T
        tang=np.gradient(c,axis=0);tang/=norm(tang)[:,None]
        normal=tang[:,::-1]*np.array([-1,1])
        step=.25
        a=np.arange(-24,24.01,step)
        q=c[:,None,:]+normal[:,None,:]*a[None,:,None]
        valid=np.all((q>=1)&(q<np.array([W,H])-2),axis=(1,2))
        q=q[valid]
        p=np.floor(q.min((0,1))).astype(int)-1
        edge=np.ceil(q.max((0,1))).astype(int)+2
        s=np.s_[p[1]:edge[1],p[0]:edge[0]]
        l=pro2raw(baseline[s])@REC709
        h=pro2raw(main[s])@REC709
        def sample(x):return cv.remap(x,(q-p).astype('f'),None,cv.INTER_LINEAR)
        d=sample(h-l).clip(0.)
        # Along each section keep the strongest 60% of the peak range.
        peak=d.max(1)
        clean=(sample(l).max(1)<.15)
        ok=(peak>=.4*peak.max())&clean
        if ok.sum()<5:raise ValueError((i,ok.sum()))
        u=d[ok]
        offset=(u@a)/np.maximum(1.e-9,u.sum(1))
        left=u[:,:-1]-u.max(1)[:,None]*.5
        right=u[:,1:]-u.max(1)[:,None]*.5
        row=np.arange(len(u))
        lo=((left<0)&(right>=0)).argmax(1)
        hi=len(a)-2-((left>=0)&(right<0))[:,::-1].argmax(1)
        def cross(idx):
            l=left[row,idx];r=right[row,idx]
            return idx-l/(r-l)
        width=(cross(hi)-cross(lo))*step
        assert np.isfinite(width).all() and np.all(width>0.)
        dd=norm(np.diff(v,axis=0))
        r=dict(total_cross_sections=len(q),kept_bright_sections=int(ok.sum()),axis_step_px=1.0,transverse_step_px=step,exclude_baseline_if_brighter_than=.15,min_peak_fraction=.4,centroid_abs_offset_p50_p95_p100_px=np.percentile(abs(offset),[50,95,100]).tolist(),linear_difference_fwhm_px_p25_p50_p75=np.percentile(width,[25,50,75]).tolist(),median_signed_offset_px=float(np.median(offset)),median_reference_fwhm_px=readjs('width-eval')[i]['fwhm_percentiles'][1])
        print(i,len(q),ok.sum(),np.round(r['centroid_abs_offset_p50_p95_p100_px'],2),np.round(r['linear_difference_fwhm_px_p25_p50_p75'],2),round(r['median_reference_fwhm_px'],2))
        profiles[i]=r
    dump(LOG/'参数与坐标'/'measured-output.json',dict(canvas=res,traces=profiles))
if __name__=='__main__':assay()

