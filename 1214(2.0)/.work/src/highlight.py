"""Guard color only where the measured G channel of the bright fireball is clipped.
Leave the original native photometric arrays unmodified. No generating luminous pixels.
"""
from extract import *
def guard0177(t,record=False):
    from scipy.ndimage import gaussian_filter1d, maximum_filter1d
    a=data('0177')
    src=correct(straighten(a['source'],t['axis'],25))
    obj=straighten(a['obj'],t['axis'],25)
    bg=correct(straighten(a['reference'],t['axis'],25))
    i=np.arange(len(t['axis']))-int(t['L'])
    r=np.abs(np.arange(-25,26))
    width=float(t['width'])
    m=smoothstep((width*2.55-r)/width)
    flux=(src*m[:,None,None]).sum(0)
    peak=obj[22:29].max((0,2))
    field=bg[22:29].max((0,2))
    sel=(i>=int(t['lo']))&(i<=int(t['hi']))
    bounds=[[-192,-132],[156,218]]
    rgb=[]
    count=[]
    for u,v in bounds:
        good=(i>=u)&(i<=v)&(peak<13100)&(field<800)&(flux[:,1]>2000)
        count.append(int(good.sum()))
        # Integrate the two clean parts of this event in camera-linear channels.
        f=flux[good].sum(0)
        rawc=(f/f[1]*WB)@cfa_ccm().T
        rgb.append(rawc/(rawc@REC709))
    assert min(count)>25
    f=smoothstep((i+132.)/(156+132.))
    target=(np.outer(1-f,rgb[0])+np.outer(f,rgb[1]))
    # No extrapolation of clipped light. Retain mild local color changes, taper chroma of the clipped core.
    clipped=gaussian_filter1d(maximum_filter1d(smoothstep((peak-12800)/2400)*(i>-165)*(i<162),size=15),8)
    star=gaussian_filter1d(maximum_filter1d(smoothstep((field-1750)/3300)*(i>215),size=33),8)
    weight=np.maximum(.975*clipped,.95*star)
    c=t['actual_rgb']
    orig=c/np.maximum(.1,c@REC709)[:,None]
    patched=(1-weight[:,None])*orig+weight[:,None]*(1+.74*(target-1))
    # Reject only positive excess at the star in the tail, restricted to existing pixels.
    signal=(t['soft']@REC709).sum(0)
    local=gaussian_filter1d(signal,6.)
    damp=1.-smoothstep((field-300)/3000)*(i>224)*(1.-np.minimum(1.,local/np.maximum(.01,signal)))
    t={**t,'actual_rgb':patched.astype('f'),'soft':np.float32(t['soft']*damp[None,:,None])}
    if record:
        out=dict(id='0177',method='Observed unsaturated intervals on either side of the clipped core. Chromaticity only, no extra flux. Mask positive residual at a stationary star in the weak tail.',raw_intervals_inclusive=bounds,accepted=count,
        linear_chromaticities=np.array(rgb).tolist(),weight_peak=float(weight.max()),weight_gt_half=list(map(int,[i[weight>.5].min(),i[weight>.5].max()])),
        core_attenuation=.74,max_chroma_weight=.975,delta_flux_fraction=float((damp@signal)/signal.sum()-1),
        reduced_tail_columns=i[(damp<.9999)&sel].tolist())
        np.savez_compressed('cache/colour0177.npz',x=i,peak=peak,reference_peak=field,before=orig,after=patched,weight=weight,damp=damp)
        Path('cache/colour0177.json').write_text(json.dumps(out,indent=2,allow_nan=False))
        print(out)
    return t
if __name__=='__main__':guard0177(dict(np.load('cache/trace0177.npz')),True)

