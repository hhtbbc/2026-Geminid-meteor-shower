from refinesky import *
def denoise_land(b,orig,y0):
    h,w=b.shape[:2];x,y=heights(h,w,y0)
    # Limit this refinement to foreground and transition region
    sky0,fall=weights(x,y)
    wter=1.-fall
    # Use local luminance similarity to average chroma while protecting small distant lights
    l=b@LWT
    mv=cv.sqrt(l+47.)
    z=np.log((l+15)/64)
    lum0=orig@LWT
    z0=(b+orig)*.5
    hD,wD=h//4,w//4
    zm=cv.resize(z,(wD,hD),interpolation=cv.INTER_AREA)
    sigRGB=cv.resize(z0,(wD,hD),interpolation=cv.INTER_AREA)
    hue=sigRGB/np.maximum((sigRGB@LWT)[...,None],1)
    acc=np.zeros_like(hue);wt=np.zeros_like(zm)
    for c in np.arange(-1.4,5.3,.39):
        kernel=np.exp(-((zm-c)/.53)**2)
        val=gb(kernel[...,None]*hue,4.4)
        acc+=val*kernel[...,None]
        wt+=kernel*gb(kernel,4.4)
    wide=cv.resize(acc/np.maximum(wt[...,None],1.e-5),(w,h),interpolation=cv.INTER_LINEAR)
    ratio=b/np.maximum(l[...,None],1)
    blend=(1-smoothstep((l-1200)/1800))*(.91-.24*smoothstep((l-400)/760))
    blend*=.72+.28*sky0
    col=ratio+(wide-ratio)*blend[...,None]
    # damp residual magenta-green fluctuations where there is little chromatic information
    avg=(col[:,:,0]+col[:,:,2])*.5
    weight=(1-smoothstep(l/165.))*.5
    col[:,:,1]+=weight*(avg-col[:,:,1])
    col/=np.maximum(.1,(col@LWT)[...,None])
    # patch denoising at the noise scale on the original RAW luminance, restrained blend
    vse=cv.sqrt(lum0+47.)
    q=np.clip((vse-6.)*5.3,0,255).astype('uint8')
    r=cv.fastNlMeansDenoising(q,None,8.85,7,17).astype('f')/5.3+6.08
    clean=np.maximum(0,r*r-47.+2.35)
    mix=.48*(1.-smoothstep((l-280)/530))*(1-smoothstep((np.abs(l-clean)-30)/105))
    yg=l+(clean-l)*mix
    # add limited mid-scale foreground contrast from measured luminance
    g=normblur(yg,12.,3)
    ds=np.clip(yg-g,-.32*yg,.45*yg)
    yg+=.115*(1-smoothstep((l-250)/520))*ds
    # Edge-aware chroma in the narrow strip where the diffuse sky and ground treatments meet.
    roof=np.interp(x,*HORIZON.T).astype('f')
    near=smoothstep((y-roof+198)/76)*(1-smoothstep((y-roof-37)/57))
    if near.max()>0:
        # Contrast-guided smoothing, avoid coloured hot edge artefacts around towers
        tone=gb(np.log((yg+20.)/200),1.4)
        base=cv.bilateralFilter(tone,11,.047,3.)
        sub=np.clip((tone-base)*.34,-.018,.018)
        ya=np.exp(base+sub)*200-20
        smooth=gb(cv.dilate(np.abs(tone-gb(tone,2.6)),np.ones((5,5),'u1')),1.8)
        yg+=near*(.71-.56*smoothstep((smooth-.018)/.081))*(ya-yg)
        col+=(wide-col)*(.77*near)[...,None]
        col/=np.maximum(.1,(col@LWT)[...,None])
    return b+(col*yg[...,None]-b)*wter[...,None]
def land():
    a=aligned();u=imarr('diffuse')
    out=np.lib.format.open_memmap('cache/terrain.npy',mode='w+',shape=u.shape,dtype='f')
    i0=2112
    out[:i0]=u[:i0]
    for i in range(i0,FULLH,408):
        j=min(i+408,FULLH);t=max(0,i-96);f=min(FULLH,j+96)
        processed=denoise_land(u[t:f],a[t:f]*BASEWB,t)
        out[i:j]=processed[i-t:j-t]
        print(i,j,processed.min(),processed.max())
    out.flush()
if __name__=='__main__':land()
