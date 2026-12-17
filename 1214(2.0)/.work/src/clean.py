from bayerwork import *
# Photometric guidance only. Keep the underlying pixels in place.
HORIZON=np.load('cache/horiz.npy')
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
def imarr(name):
    return np.load('cache/'+name+'.npy',mmap_mode='r')
