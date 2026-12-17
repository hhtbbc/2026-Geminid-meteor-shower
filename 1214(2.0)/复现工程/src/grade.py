from render import *
from matchpsf import mdata
def deep():
    return {'vignette': 0.37, 'sky_level': 0.0142, 'sky_pow': 1.61, 'sky_sat': 1.04, 'skyred': 0.963, 'skyblue': 1.085, 'contrast': 1.6, 'stars': 1.39, 'stcolor': 0.66, 'land_gain': 1.255, 'meteor': 0.395, 'mcolor': 0.95, 'mpow': 1.17, 'spot_pow': 1.13, 'starcurve': 1.21, 'land_sat': 0.69, 'shadow': 0.00116, 'context': 'winter', 'roll': 2.04, 'sky_floor': 0.00072, 'shoulder': 1.4, 'land_level': 0.0315, 'land_pow': 1.295, 'shadowblue': 0.14, 'shadowred': 0.045, 'neutral': 0.12}
def source(y0,y1,x0,x1,step,starfile='restored',context='winter'):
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
    # Compress the bright horizon with the same continuous highlight response on both sides of the ridge.
    height=np.interp(x,*HORIZON.T).astype('f')-y
    # Luminance-guided matte on both sides of the silhouetted ridge.
    skyweight=smoothstep((height+4)/9)
    skyweight+=smoothstep((v-650)/710)*smoothstep((height+128)/95)*(1.-skyweight)
    vx=(v*vf*p['land_gain']).clip(1,48000)
    b0=p['land_level']*(vx/515)**p['land_pow']
    baseL=b0/(1+p['shoulder']*b0)+p['shadow']
    stars=np.maximum(t@LWT,0.)
    sy=np.maximum(1,v)*vf/500.
    sky0=p['sky_level']*(sy**p['sky_pow'])*ctx**p['contrast']
    skyL=sky0/(1+p['roll']*sky0)+p['sky_floor']
    # Prevent edge halos at towers and points of light. Do not use the meteor images for any landscape adjustment.
    highter=smoothstep((v-510)/695)*smoothstep((np.interp(x,*HORIZON.T).astype('f')-y+118)/107)
    baseL=baseL+(skyL-baseL)*highter
    baseRGB=cv.transform(im,M)
    landSat=p['land_sat']*(1-.65*smoothstep((baseL-.26)/.60))
    landSat*=.22+.78*smoothstep((v-36)/116.)
    baseRGB[:,:,2]*=1+p['shadowblue']*(1-smoothstep(v/490))
    baseRGB[:,:,0]*=1-p['shadowred']*(1-smoothstep(v/490))
    landSat*=1.-.985*smoothstep((im[:,:,1]-6900)/6900)
    # Desaturate red/blue channel crossover in lamps approaching CFA saturation.
    high=smoothstep((v-4550)/7500)
    rg=baseRGB[:,:,0];gg=baseRGB[:,:,1];bb=baseRGB[:,:,2]
    mag=np.maximum(0,np.minimum(rg,bb)-gg)
    baseRGB[:,:,1]=gg+.91*high*mag
    left=protect(baseRGB,baseL,landSat)
    skyRGB=cv.transform(im,M*np.array([p['skyred'],1,p['skyblue']],'f'))
    sat=p['sky_sat']*(1-.51*smoothstep((skyL-.165)/.53))
    sat*=1.-p['neutral']*smoothstep((ctx-1.)/.24)
    right=protect(skyRGB,skyL,sat)
    # Both full-size layers include the original star field; only the masked layer carries the refined sky grade.
    # Actual resolved stellar flux in the base exposure.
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
    gain=p.get('individual_exposure',{}).get(id,1.)
    l=(z*(gain*p['meteor']/3760.))**p['mpow']
    amp=.928*l/((1+l**1.33)**(1/1.33))
    color=m/np.maximum(.0001,z)[...,None]
    chroma=p['mcolor']*(1-.59*smoothstep((amp-.35)/.52))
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
def get(p,x0,y0,w,h,step=1,met=True,fn=None,starfile='restored'):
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
def mini(p,key='v2',step=2,fn=None,starfile='restored'):
    s=480
    arr=np.vstack([get(p,0,y,W,min(y+s,H)-y,step,fn=fn,starfile=starfile) for y in range(0,H,s)])
    jpg('inspect/'+key+'.jpg',cv.resize(arr,(1988,1326),interpolation=cv.INTER_AREA))
    json.dump(p,open('cache/'+key+'.json','w'),indent=1)
    print(key,'med',np.median(arr,axis=(0,1)),'pct',np.percentile(arr,[.2,1,5,50,80,95,99.8]))
def matrix(coords,p,key,w=535,h=294,cols=3,step=1,fn=None,starfile='restored'):
    out=[]
    for i,(x,y) in enumerate(coords):
        out.append(get(p,max(0,min(W-w,x-w//2)),max(0,min(H-h,y-h//2)),w,h,step=step,fn=fn,starfile=starfile))
    arr=np.vstack([np.hstack(out[i:i+cols]) for i in range(0,len(coords),cols)])
    cv.imwrite('inspect/'+key+'.png',arr[:,:,::-1])

TEST=[(72,80),(754,245),(3810,392),(4404,1038),(6798,714),(6770,96),(1310,2460),(5920,1807),(3600,3200),(6710,3170),(4180,3700),(2400,4120)]
if __name__=='__main__':
    mini(deep(),'v4',4)
    matrix(TEST,deep(),'v4detail')
