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
def zone(originX,originY,w,h,step=1):
    x=(np.arange(w,dtype='f')*step+(step-1)/2+originX)[None,:]
    y=(np.arange(h,dtype='f')*step+(step-1)/2+originY)[:,None]
    return x,y
def merge_min(base,sky,weight):
    return base+(sky-base)*weight[...,None]
def screen(b,m):
    return b+m*(1.-b)
