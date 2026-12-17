from calibration import *
# Coordinates in the bin-2 linear patch
ox,oy=672,48
w,h=2176,2112
origin2=np.array([ox,oy])
def tofull(coords):return (coords+origin2)*2+.5
def fromfull(coords):return (coords-.5)/2-origin2
def patch(a):return a[oy:oy+h,ox:ox+w]
def patchsky(k):
    mask=np.zeros((h,w),'uint8')
    cv.fillPoly(mask,[np.int32(fromfull(poly(k)))],1)
    return mask
def throughput(k):
    return 1.
def bulk(a,s,sz=10):
    return cv.resize(gb(cv.resize(a,(a.shape[1]//sz,a.shape[0]//sz),interpolation=cv.INTER_AREA),s/sz),a.shape[1::-1])
def nearest(k,n=8):
    return sorted([s for s in K if s!=k and s!='0551'],key=lambda s:abs(times(s)-times(k)))[:n]
def mid_beam(k,j,p,cal):
    f,r=cal[k]
    g,t=cal[j]
    pp=p-[3536.,2295.]
    p=[3536.,2295.]+pp*np.minimum(1.,2115/norm(pp))[...,None]
    return project(inverse(p,f)@(t*r.inv()).as_matrix().T,g)
def tmap(k,j,cal,step=16):
    y,x=np.mgrid[:h:step,:w:step]
    pp=np.dstack((x,y)).astype('f')+(step-1)/2
    qq=fromfull(mid_beam(k,j,tofull(pp),cal))
    offsets=cv.resize((qq-pp).astype('f'),(w,h),interpolation=cv.INTER_LINEAR)
    offsets[:,:,0]+=np.arange(w,dtype='f')[None,:]
    offsets[:,:,1]+=np.arange(h,dtype='f')[:,None]
    return offsets
def diffs():
    cal=loadcal()
    hi={};sky0={};bgr={}
    for k in K:
        a=np.ascontiguousarray(patch(mono(k)))
        hi[k]=hp(a,.74,4.2)
        bgr[k]=bulk(a,10)
        sky0[k]=bgr[k]
        print('read',k,flush=True)
    m=patchsky(k)
    for k in K:
        if Path('cache/diff'+k+'.npy').exists():continue
        hp0=hi[k];b0=bgr[k]
        others=nearest(k,8)
        stack=[]
        for j in others:
            mp=tmap(k,j,cal)
            im=cv.remap(hi[j],mp,None,cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
            # approximate smooth sky transmission gain, cap influence of skyglow
            g0=throughput(k)/throughput(j)
            bg=cv.remap(sky0[j],mp,None,cv.INTER_LINEAR)
            corr=(np.maximum(140,b0)/np.maximum(140,bg)/g0).clip(.6,1.6)**.32*g0
            stack.append(im*corr)
        # trimmed mean suppresses isolated transients in reference
        acc=np.stack(stack)
        ref=(acc.sum(0)-acc.min(0)-acc.max(0))/(len(others)-2)
        del acc,stack
        d=hp0-ref
        sd=np.sqrt(np.maximum(400,bulk(np.minimum(d*d,6000),18))*1.20)
        d=d/(sd+.25*np.maximum(0,ref))
        static=np.mean([hi[j] for j in others],axis=0)
        static_sd=bulk(np.minimum(static**2,50000),10)
        # Avoid the ground and moving trees on the rough sky boundary
        skycrit=(b0>130)&(b0<4200)&(static_sd<5500)
        mask=cv.dilate(m,np.ones((101,101),'uint8'))*skycrit
        d*=mask.astype('f')
        np.save('cache/diff'+k,d)
        print(k,np.round(np.percentile(d[m>0],[1,50,99,99.99,100]),2),flush=True)
if __name__=='__main__':diffs()
