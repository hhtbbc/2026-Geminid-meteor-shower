from clean import *
from extract import *
M=ccm(B)
W,H=FULLW,FULLH
def srgb(z):
    v=np.clip(z,0,1)
    return np.where(v<.0031308,v*12.92,1.055*v**(1/2.4)-.055)
def srgb8(a):
    return np.uint8(np.clip(np.rint(255*srgb(a)),0,255))
def jpg(path,rgb,quality=97):
    from PIL import Image,ImageCms
    Image.fromarray(rgb).save(path,quality=quality,subsampling=0,optimize=True,icc_profile=ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
def protect(rgb,Y,sat):
    target=rgb/np.maximum(.5,(rgb@REC709))[...,None]
    # gentle gamut and highlight shoulder
    mi=target.min(2);mx=target.max(2)
    sat=np.minimum(sat,.935/np.maximum(1-mi,.001))
    sat=np.minimum(sat,(.985-Y)/np.maximum(Y*(mx-1),.00001))
    return Y[...,None]*(1+np.maximum(0,sat)[...,None]*(target-1))
def build_context():
    # From recovered real sky continuum only. Local contrast in log radiance.
    sky=imarr('skyY')
    wh=(W//8,H//8)
    small=cv.resize(sky,wh,interpolation=cv.INTER_AREA)
    x,y=heights(*small.shape)
    xx=x*8+3.5;yy=y*8+3.5
    seam,fade=weights(xx,yy)
    # attenuate contrast enhancement on foreground, around the branches and along the horizon
    tree1=np.hypot((xx-4040)/904,(yy-4610)/1030)
    tree2=np.hypot((xx-6490)/775,(yy-4605)/590)
    empty=smoothstep((np.minimum(tree1,tree2)-.67)/.58)
    w=empty*smoothstep((np.interp(xx,*HORIZON.T).astype('f')-yy-98)/440)
    f0=np.log(np.maximum(30.,small))
    # mirror the edges for local changes, damp outer roll-off near image edges
    a=gb(f0,2.1);b=gb(f0,9.0)
    c=gb(f0*w,32)/np.maximum(gb(w,32),1.e-4)
    z=(a-b)*1.20+(b-c)*1.30
    fadeborder=(np.minimum(xx,W-xx)/520).clip(0,1)*(yy/350).clip(0,1)
    contrast=np.exp(z.clip(-.125,.125)*w*(.12+.88*fadeborder))
    np.save('cache/context',cv.resize(contrast,(W,H),interpolation=cv.INTER_CUBIC))
    print('context',np.percentile(contrast,[1,5,25,50,75,95,99]))
def params1():
    return dict(vignette=.52,sky_level=.0246,sky_pow=1.78,sky_sat=1.13,skyred=.956,skyblue=1.049,contrast=1.7,stars=1.15,stcolor=.65,land_gain=1.12,meteor=1.,mcolor=.80)
def zone(originX,originY,w,h,step=1):
    x=(np.arange(w,dtype='f')*step+(step-1)/2+originX)[None,:]
    y=(np.arange(h,dtype='f')*step+(step-1)/2+originY)[:,None]
    return x,y
def getarea(y0,y1,x0,x1,step):
    def part(name):
        a=imarr(name)[y0:y1,x0:x1]
        if step==1:return a
        return cv.resize(a,((x1-x0)//step,(y1-y0)//step),interpolation=cv.INTER_AREA)
    return tuple(part(name) for name in ['smooth_rgb','skyY','star','context'])
def layerbase(arrs,loc,params):
    im,bg,star,context=arrs
    x,y=loc
    p=params
    rho2=((x-3975.5)/4778)**2+((y-2651.5)/4778)**2
    vf=1+p['vignette']*(.76*rho2+.52*rho2*rho2)
    v=im@LWT
    seam,fade=weights(x,y)
    skyweight=fade*(.32+.68*seam)
    # photometric land treatment, use the original ground and sky in all layers
    vx=(v*vf*p['land_gain']).clip(1,46000)
    b0=.038*(vx/515)**1.57
    b0=b0/(1+1.02*b0)
    baseL=b0+.0007
    # variable sky luminance compression
    stars0=np.maximum(v-bg,0)*star
    sy=(np.maximum(1,v-stars0)*vf/500.)
    sky0=p['sky_level']*(sy**p['sky_pow'])*context**p['contrast']
    skyL=sky0/(1+1.075*sky0)+.0005
    lights=(stars0*vf*p['stars']/3830)**1.16
    skyL+= (.976-skyL)*lights/(1+lights)
    baseRGB=cv.transform(im,M)
    landSat=.80*(1-.68*smoothstep((baseL-.35)/.56))
    left=protect(baseRGB,baseL,landSat)
    skyRGB=cv.transform(im,M*np.array([p['skyred'],1,p['skyblue']],'f'))
    bright=smoothstep((stars0/np.maximum(bg,100))/.9)
    sat=p['sky_sat']*(1-bright)+p['stcolor']*bright
    sat*=1-.78*smoothstep((skyL-.3)/.64)
    right=protect(skyRGB,skyL,sat)
    return left,right,skyweight
def merge_min(base,sky,weight):
    return base+(sky-base)*weight[...,None]
def meteor_emission(m,id,params):
    z=(m@REC709)
    # Log shoulder in radiance keeps the recorded ranking between frames.
    l=z*(params['meteor']/3400.)
    amp=.925*l/(1+l)
    color=m/np.maximum(.0001,z)[...,None]
    chroma=params['mcolor']*(1-.45*smoothstep((amp-.38)/.4))
    return np.maximum(0,amp[...,None]*(1+chroma[...,None]*(color-1)))
def screen(b,m):
    return b+m*(1.-b)
def add(b,id,params,x0=0,y0=0,step=1):
    z=win(id)
    i,j=int(z['x'])-x0,int(z['y'])-y0
    t=meteor_emission(z['rgb'],id,params)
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
def draft(params,key='v1',step=2,fn=None,save=True):
    px=np.empty((H//step,W//step,3),dtype='f')
    for y0 in range(0,H,400):
        y1=min(H,y0+400)
        arrs=getarea(y0,y1,0,W,step)
        loc=zone(0,y0,W//step,(y1-y0)//step,step)
        layers=layerbase(arrs,loc,params)
        px[y0//step:y1//step]=merge_min(*layers)
    for id in INUSE:add(px,id,params,step=step)
    if fn:px=fn(px)
    im=srgb8(px)
    if save:
        jpg('inspect/'+key+'.jpg',cv.resize(im,(1988,1326),interpolation=cv.INTER_AREA))
        json.dump(params,open('cache/'+key+'.json','w'),indent=1)
        print(key,'median',np.median(im,axis=(0,1)),np.percentile(im,[.25,1,10,50,85,97,99.9]))
    return im
if __name__=='__main__':
    build_context()
    draft(params1())

