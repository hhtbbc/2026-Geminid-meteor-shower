from clean import *
def colmultiply(x,a):return cv.multiply(x,cv.merge([a,a,a])) if False else x*a[...,None]
def estimate(b,start):
    h,w=b.shape[:2]
    x,y=heights(h,w,start)
    roof=np.interp(x,*HORIZON.T).astype('f')
    tree1=np.hypot((x-4025)/849,(y-4610)/940)
    tree2=np.hypot((x-6475)/706,(y-4610)/560)
    tree3=np.hypot((x-5400)/520,(y-4820)/285)
    avoid=smoothstep((np.minimum(np.minimum(tree1,tree2),tree3)-.88)/.39)
    gm=smoothstep((roof-y-20)/135)*(.11+.89*avoid)
    l=b@LWT
    # continuum and stellar detail kept separately, both from the same data
    s=cv.sqrt(l+47)
    u=gb(s,1.12);v=gb(s,2.04)
    d=normblur(s,7.8,2)
    # robust two-step smooth sky, zero use of star catalogue intensity
    w1=1/(1+(np.maximum(0,u-d)/1.83)**3)
    lo=normblur(w1*s,9.,2)/normblur(w1,9.,2)
    w2=1/(1+(np.maximum(0,v-lo)/1.22)**3+(np.maximum(0,u-lo)/1.60)**4)
    den=normblur(w2,8.4,2)
    med=normblur(s*w2,8.4,2)/np.maximum(.00001,den)
    med=np.minimum(np.maximum(med,lo-.55),lo+.4)
    noise=(1.00+.18*smoothstep((med-15.)/10.)-.07*smoothstep((12.-med)/3.))
    sc=med
    # residual high-frequency background grain, with bounded response at isolated outliers
    e1=np.minimum(np.maximum(s-sc,-3.5),3.5)
    e2=np.minimum(np.maximum(u-sc,-1.85),1.85)
    e3=np.minimum(np.maximum(v-sc,-1.2),1.2)
    gl=normblur(med,13.,3)
    b0=.151*e1+.105*e2+.15*e3+med+.25*np.clip(gl-med,-.7,.7)
    sy=b0*b0-47+3.4*noise**2
    # matched sky response. Very low S/N structures remain in the diffuse image.
    sn=np.maximum((u-med)/(.66*noise),(v-med)/(.459*noise))
    support=gb(smoothstep((sn-1.8)/3.65),.64)
    peak=smoothstep((sn-5.)/7.)
    soft=gb(l,1.03)
    tight=gb(l,.625)
    high=soft+(tight-soft)*peak
    sig=np.maximum(0,high-sy-(.28*noise*sc))
    flux=gb(support*sig,.40)
    # photometric colour of the continuum, reject all bright point flux
    w3=w2/(1.+(np.maximum(0,s-med)/3.5)**3)
    bk=normblur(b*w3[...,None],17,4)/np.maximum(.00001,normblur(w3,17,4))[...,None]
    skycol=bk/np.maximum((bk@LWT)[...,None],1)
    # average colour from each measured star's local illuminated area
    bb=gb(b,2.7);dl=bb-bk
    excess=dl@LWT
    fullweight=gb(np.maximum(excess,0),2.5)
    starcol=gb(dl,2.5)/np.maximum(fullweight[...,None],1.)
    starcol=np.clip(starcol,.12,2.30)
    rel=fullweight/np.maximum(sc,3)
    steady=smoothstep((rel-.85)/5.6)
    highlight=smoothstep((gb(b[:,:,1],2.1)-7300)/5400)
    reliability=(.16+.84*steady)*(1-.86*highlight)
    mean=np.array([.927,1.,1.097],'f')
    starcol=mean+(starcol-mean)*reliability[...,None]
    starcol/=np.maximum((starcol@LWT)[...,None],.3)
    # Earthbound subjects are treated separately with continuous local variance shrinkage
    power1=gb(np.minimum(((u-v)/noise)**2,4.),2.)
    power2=gb(np.minimum(((v-med)/noise)**2,1.9),3.0)
    texture=smoothstep((power1-.226)/.9)
    detail=smoothstep((power2-.134)/.66)
    edge=smoothstep((np.abs(u-med)/noise-1.4)/4.2)
    w1=.17+.54*texture+.17*edge
    w2=.29+.52*np.maximum(detail,texture)+.15*edge
    w3=.50+.48*detail
    subject=(s-u)*w1+(u-v)*w2+(v-med)*w3+.84*med+.16*gl
    gy=np.maximum(1.,subject**2-47+2.8*noise**2)
    fg=normblur(b,9.6,3)
    fr=fg/np.maximum((fg@LWT)[...,None],1)
    mid=gb(b,3.1)
    mr=mid/np.maximum((mid@LWT)[...,None],1)
    fine=gb(b,1.17)
    pr=fine/np.maximum((fine@LWT)[...,None],1)
    strength=smoothstep((gy-125)/500)
    hix=smoothstep((gy-500)/1600)
    fgcol=fr+(mr-fr)*(.14+.44*strength+.23*detail)[...,None]
    fgcol+= (pr-fgcol)*(.69*hix+.20*edge)[...,None]
    land=fgcol*gy[...,None]
    diffuse=skycol*np.maximum(1,sy)[...,None]
    diffuse=land+(diffuse-land)*gm[...,None]
    stars=starcol*(flux*gm)[...,None]
    return diffuse.astype('f'),stars.astype('f')
def skyclean():
    a=aligned()
    dims=(FULLH,FULLW,3)
    out=np.lib.format.open_memmap('cache/diffuse.npy',mode='w+',shape=dims,dtype='f')
    lights=np.lib.format.open_memmap('cache/stars.npy',mode='w+',shape=dims,dtype='f')
    for i in range(0,FULLH,528):
        j=min(i+528,FULLH);top=max(i-108,0);bottom=min(j+108,FULLH)
        diffuse,stars=estimate(a[top:bottom]*BASEWB,top)
        out[i:j],lights[i:j]=[z[i-top:j-top] for z in (diffuse,stars)]
        print('processed',i,j,np.mean(stars),np.mean(diffuse))
    out.flush();lights.flush()
if __name__=='__main__':skyclean()
