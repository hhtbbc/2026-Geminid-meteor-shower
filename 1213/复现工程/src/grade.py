from render import *
from proof import loc1,loc2
from matchpsf import mdata
def settings():
    return dict(vignette=.61,sky_level=.0240,sky_pow=1.74,sky_sat=1.05,skyred=.937,skyblue=1.083,contrast=2.6,stars=1.36,stcolor=.54,land_gain=1.20,meteor=1.20,mcolor=.67,mpow=1.28,spot_pow=1.08,starcurve=1.23,land_sat=.76,shadow=.00132)
def source(y0,y1,x0,x1,step,starfile='stars',context='context'):
    def part(name):
        a=imarr(name)[y0:y1,x0:x1]
        if step==1:return a
        return cv.resize(a,((x1-x0)//step,(y1-y0)//step),interpolation=cv.INTER_AREA)
    return tuple(part(name) for name in [('terrain' if starfile=='restored' else 'diffuse'),starfile,context])
def tones(arrs,loc,p):
    im,t,ctx=arrs
    x,y=loc
    rho2=((x-3975.5)/4778)**2+((y-2651.5)/4778)**2
    vf=1+p['vignette']*(.76*rho2+.52*rho2*rho2)
    v=im@LWT
    seam,fade=weights(x,y)
    skyweight=fade*(.32+.68*seam)
    if 'lower' in p:
        skyweight+=p['lower']*seam*(1-skyweight)
    # photometric land treatment, use the original ground and sky in all layers
    vx=(v*vf*p['land_gain']).clip(1,46000)
    b0=.036*(vx/515)**1.52
    baseL=b0/(1+1.025*b0)+p['shadow']
    # variable sky luminance compression
    stars=np.maximum(t@LWT,0.)
    sy=np.maximum(1,v)*vf/500.
    sky0=p['sky_level']*(sy**p['sky_pow'])*ctx**p['contrast']
    skyL=sky0/(1+p.get('roll',1.094)*sky0)+p.get('sky_floor',.00069)
    if 'ground' in p:
        low=(1-smoothstep((v-190)/315))
        baseL=baseL*(1+p['ground']*low*(1-.34*seam))
        baseL=baseL/(1+.073*baseL)
    baseRGB=cv.transform(im,M)
    landSat=p['land_sat']*(1-.74*smoothstep((baseL-.22)/.65))
    # keep dark foreground clean and cool
    landSat*=.58+.42*smoothstep(v/126.)
    baseRGB[:,:,2]*=1+p.get('shadowblue',.11)*(1-smoothstep(v/420))
    baseRGB[:,:,0]*=(1-p.get('shadowred',0.)*(1-smoothstep(v/510)))
    left=protect(baseRGB,baseL,landSat)
    skyRGB=cv.transform(im,M*np.array([p['skyred'],1,p['skyblue']],'f'))
    sat=p['sky_sat']*(1-.62*smoothstep((skyL-.29)/.50))
    if 'neutral' in p:sat*=1.-p['neutral']*smoothstep((ctx**p['contrast']-1.)/.75)
    right=protect(skyRGB,skyL,sat)
    # actual bright-point flux in 8796
    lights=(stars*vf*p['stars']/3420)**p['spot_pow']
    lit=.964*lights/((1+lights**p['starcurve'])**(1/p['starcurve']))
    st=cv.transform(t,M)
    # pull green-purple residuals toward the local red-blue continuum for stellar light only
    green=st[:,:,1];mid=(st[:,:,0]+st[:,:,2])*.5
    st[:,:,1]=green+.72*(mid-green)
    stcol=p['stcolor']*(1-.8*smoothstep((lit-.37)/.54))
    ld=protect(st,lit,stcol)
    return screen(left,ld),screen(right,ld),skyweight
def emission(m,id,p):
    z=(m@REC709)
    l=(z*(p['meteor']/3760.))**p['mpow']
    amp=.928*l/((1+l**1.33)**(1/1.33))
    color=m/np.maximum(.0001,z)[...,None]
    chroma=p['mcolor']*(1-.66*smoothstep((amp-.35)/.49))
    co=np.maximum(0,amp[...,None]*(1+chroma[...,None]*(color-1)))
    return np.minimum(co,.957)
def addone(b,id,p,x0=0,y0=0,step=1):
    z=mdata(id)
    i,j=int(z['x'])-x0,int(z['y'])-y0
    t=emission(z['rgb'],id,p)
    if step>1:
        dy,dx=j%step,i%step
        h,w=t.shape[:2]
        t=np.pad(t,((dy,-(dy+h)%step),(dx,-(dx+w)%step),(0,0)))
        t=cv.resize(t,(t.shape[1]//step,t.shape[0]//step),interpolation=cv.INTER_AREA)
        i,j=i//step,j//step
    h,w=t.shape[:2];yb=max(0,j);ye=min(b.shape[0],j+h);xb=max(0,i);xe=min(b.shape[1],i+w)
    if ye<=yb or xe<=xb:return
    old=b[yb:ye,xb:xe]
    old[:]=screen(old,t[yb-j:ye-j,xb-i:xe-i])
def get(p,x0,y0,w,h,step=1,met=True,fn=None,starfile='stars'):
    arrs=source(y0,y0+h,x0,x0+w,step,starfile,p.get("context","context"))
    loc=zone(x0,y0,w//step,h//step,step)
    layers=tones(arrs,loc,p)
    b=merge_min(*layers)
    if met:
        for id in INUSE:
            z=mdata(id);i,j=int(z['x']),int(z['y'])
            if i>=x0+w or i+z['rgb'].shape[1]<=x0 or j>=y0+h or j+z['rgb'].shape[0]<=y0:continue
            addone(b,id,p,x0,y0,step)
    if fn:b=fn(b)
    return srgb8(b)
def mini(p,key='v2',step=2,fn=None,starfile='stars'):
    s=480
    arr=np.vstack([get(p,0,y,W,min(y+s,H)-y,step,fn=fn,starfile=starfile) for y in range(0,H,s)])
    jpg('inspect/'+key+'.jpg',cv.resize(arr,(1988,1326),interpolation=cv.INTER_AREA))
    json.dump(p,open('cache/'+key+'.json','w'),indent=1)
    print(key,'med',np.median(arr,axis=(0,1)),'pct',np.percentile(arr,[.2,1,5,50,80,95,99.8]))
def matrix(coords,p,key,w=535,h=294,cols=3,step=1,fn=None,starfile='stars'):
    out=[]
    for i,(x,y) in enumerate(coords):
        out.append(get(p,max(0,min(W-w,x-w//2)),max(0,min(H-h,y-h//2)),w,h,step=step,fn=fn,starfile=starfile))
    arr=np.vstack([np.hstack(out[i:i+cols]) for i in range(0,len(coords),cols)])
    cv.imwrite('inspect/'+key+'.png',arr[:,:,::-1])
if __name__=='__main__':
    mini(settings())
    matrix(loc1,settings(),'v2detail')


def night():
    p=settings()
    p.update(stars=.86,stcolor=.54,starcurve=1.11,spot_pow=1.145,vignette=.66,skyblue=1.115,skyred=.91,sky_sat=1.075,sky_level=.0218,sky_pow=1.72,sky_floor=.0009,contrast=3.05,shadowblue=.19,shadowred=.075,ground=.36,land_gain=1.16,roll=1.37,land_sat=.75,shadow=.00145,meteor=1.62,mpow=1.19,mcolor=.645)
    return p

def deep():
    p=night()
    p.update(sky_level=.0228,sky_pow=1.80,skyred=.91,skyblue=1.117,sky_sat=1.09,stcolor=.59,land_sat=.85,stars=.95,spot_pow=1.14,context="winter",contrast=1.0,light_matte=.11,lower=.18,roll=1.44,neutral=.18,meteor=1.65,mcolor=.70)
    return p
