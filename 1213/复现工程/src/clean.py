from bayerwork import *
# A few coarse exclusion contours only for photometric weighting. No pixels are moved.
HORIZON=np.array([[0,1216],[100,1196],[168,1195],[220,1168],[262,1126],[310,1156],[343,1156],[406,1135],[424,1116],[459,1115],[485,1120],[517,1134],[637,1165],[664,1175],[714,1166],[760,1179],[792,1180],[825,1203],[910,1211],[987,1217],[1096,1215],[1173,1210],[1230,1204],[1280,1210],[1334,1221],[1390,1210],[1474,1203],[1540,1193],[1612,1190],[1660,1181],[1772,1179],[1855,1158],[1914,1159],[1988,1153]])*4
def heights(h,w,start=0):
    x=np.arange(w,dtype='f')[None,:]
    y=np.arange(start,start+h,dtype='f')[:,None]
    return x,y
def weights(x,y):
    roof=np.interp(x,*HORIZON.T).astype('f')
    d=roof-y
    return smoothstep((d+52)/134),smoothstep((d+460)/1080)
def normblur(img,s,scale=4):
    h,w=img.shape[:2]
    z=cv.resize(img,(w//scale,h//scale),interpolation=cv.INTER_AREA)
    return cv.resize(gb(z,s/scale),(w,h),interpolation=cv.INTER_LINEAR)
def process(b,y0):
    h,w=b.shape[:2]
    x,y=heights(h,w,y0)
    # A square-root variance stabilizer based on the measured sky noise.
    lum0=b@LWT
    s=cv.sqrt(lum0+47.)
    a=gb(s,1.01);u=gb(s,2.03);v=gb(s,4.1);d=normblur(s,8.0,2);e=normblur(s,16.,4)
    ms=weights(x,y)[1]
    noise=1.04+.12*np.clip((e-15)/9.,0.,1.)-.25*np.clip((11-e)/3,0.,1.)
    shape=(a-v)/noise
    # retain positive point-like signals, even where the core is small
    star=gb(cv.dilate(smoothstep((shape-1.48)/1.9),np.ones((3,3),'uint8')),.74)
    strong=smoothstep((np.abs(u-d)/noise-.68)/1.55)
    edge=np.maximum(star,strong)
    local=gb(((a-u)/noise)**2,1.7)
    detail=smoothstep((local-.35)/1.05)
    edge=np.maximum(edge,detail)
    ground=1-ms
    texture=gb(np.minimum(((u-v)/noise)**2,.65),3.)
    text=smoothstep((texture-.087)/.20)
    detail1=np.clip(.115+.10*ground+.34*text+.53*edge,0,.90)
    detail2=np.clip(.195+.15*ground+.37*text+.71*edge,0,1)
    detail3=np.clip(.31+.24*ground+.45*text+.68*edge,0,1)
    detail4=np.clip(.60+.20*ground+.29*text+.4*edge,0,1)
    rough=(s-a)*detail1+(a-u)*detail2+(u-v)*detail3+(v-d)*detail4+(d-e)*(.85+.15*ground)+e
    # restore small square-root transform bias, avoid negative values
    clean=(rough*rough-47.+noise**2*2).clip(min=0)
    del s,shape,a,u,v,detail1,detail2,detail3,detail4,detail
    # distinguish the local sky continuum from the star flux. This is a detector, not a star catalogue render.
    w0=1.-.982*star
    den=normblur(w0,8.,2)
    med=normblur(lum0*w0,8.,2)/den
    wc=(1./(1.+(np.maximum(lum0-med,0)/(1.8*med+60))**2))*w0
    den2=normblur(wc,13.,3)
    base=normblur(b*wc[...,None],13.,3)/den2[...,None]
    skyY=base@LWT
    smoothratio=base/np.maximum(skyY[...,None],5)
    # use a nearer estimate for terrestrial tones and chromatically distinct objects
    mid=gb(b,3.6)
    midY=mid@LWT
    near=mid/np.maximum(midY[...,None],5.)
    err=np.abs(smoothratio-near)
    excess=smoothstep((err.max(2)*np.sqrt(midY.clip(1,3000))-2.9)/5.5)
    wmid=np.clip(.07+.17*ground+.42*excess,0,.63)
    ratio=smoothratio+(near-smoothratio)*wmid[...,None]
    # average measured flux within stars without amplifying core clipping
    flux=gb(b,2.45)
    fx=flux-base
    fy=fx@LWT
    rel=fx/np.maximum(fy[...,None],1.)
    sn=fy/np.sqrt(skyY+47.)
    confident=smoothstep((sn-1.9)/5.5)
    rel=np.clip(rel,.14,2.55)
    cr=.92*confident[...,None]*rel+(.08+.92*(1-confident[...,None]))*np.array([.92,1.,1.12],'f')
    cr/=np.maximum((cr@LWT)[...,None],.1)
    # reduce false magenta from green-channel clipping, based on local clipping
    clip=gb(smoothstep((b[:,:,1]-12100)/3000),2.6)
    spotcol=cr+(1-cr)*smoothstep(clip*3.)[...,None]*.89
    # high-contrast land, including warm shoreline lights
    far=gb(b,1.1)
    fr=far/np.maximum((far@LWT)[...,None],1)
    hotground=ground*smoothstep((clean-skyY*.6-80)/620.)
    spotcol+=hotground[...,None]*(fr-spotcol)*.71
    spot=star*np.maximum(clean-skyY,0)
    out=ratio*(clean-spot)[...,None]+spotcol*spot[...,None]
    return out.astype('f'),skyY.astype('f'),star.astype('f')
def run():
    data=aligned()
    out=np.lib.format.open_memmap('cache/smooth_rgb.npy',mode='w+',shape=data.shape,dtype='f')
    light=np.lib.format.open_memmap('cache/skyY.npy',mode='w+',shape=data.shape[:2],dtype='f')
    mask=np.lib.format.open_memmap('cache/star.npy',mode='w+',shape=data.shape[:2],dtype='f')
    for i in range(0,FULLH,440):
        j=min(i+440,FULLH);top=max(i-100,0);bottom=min(j+100,FULLH)
        # match the phase for downsampled low frequency layers
        top-=top%12;bottom=min((bottom+11)//12*12,FULLH)
        rgb,bg,a=process(data[top:bottom]*BASEWB,top)
        out[i:j],light[i:j],mask[i:j]=[z[i-top:j-top] for z in (rgb,bg,a)]
        print('denoise',i,j,np.round(np.mean(a),4))
    out.flush();light.flush();mask.flush()
def imarr(name):
    return np.load('cache/'+name+'.npy',mmap_mode='r')
if __name__=='__main__':run()
