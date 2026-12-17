from transient import *
def outer_mask():
    # Conservative trace of horizon on unrotated 1616 px embedded preview for discovery only
    p=np.array([[370,415],[383,358],[397,312],[422,259],[448,222],[489,188],[539,153],[580,134],[614,115],[639,92],[700,80],[735,74],[746,110],[737,172],[768,194],[801,200],[844,226],[899,225],[946,261],[1007,257],[1039,272],[1094,281],[1133,300],[1164,322],[1177,360],[1182,399],[1170,417],[1157,445],[1169,478],[1168,531],[1153,532],[1132,516],[1094,539],[1075,555],[1073,604],[1097,634],[1096,665],[1081,680],[1058,699],[1030,720],[989,740],[950,771],[929,800],[900,809],[855,821],[803,830],[751,835],[715,831],[678,796],[632,777],[598,778],[591,798],[554,791],[529,772],[499,742],[495,692],[485,654],[465,613],[451,578],[420,557],[410,523],[393,481],[374,461]])
    mask=np.zeros((h,w),'uint8')
    cv.fillPoly(mask,[np.int32(fromfull(p*size('8246')/[1616,1080]))],1)
    return mask
def second():
    cal=loadcal('finesky' if Path('cache/finesky.json').is_file() else 'initial')
    hi={};bgr={}
    for k in K:
        a=np.ascontiguousarray(patch(mono(k)))
        hi[k]=hp(a,.69,5.)
        bgr[k]=bulk(a,9)
    m=outer_mask()
    for k in K:
        hp0=hi[k];b0=bgr[k]
        others=nearest(k,10)
        stack=[]
        for j in others:
            mp=tmap(k,j,cal)
            im=cv.remap(hi[j],mp,None,cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
            corr=throughput(k)/throughput(j)
            stack.append(im*corr)
        acc=np.stack(stack)
        ref=(acc.sum(0)-acc.min(0)-acc.max(0))/(len(others)-2)
        del acc,stack
        d=hp0-ref
        # Robust noise from mosaic residuals and a local shot noise term near stars
        sd0=np.sqrt(np.maximum(160,bulk(np.minimum(d*d,8000 if k!='8235' else 4500),20))*1.1)
        d=d/np.hypot(sd0,.17*cv.dilate(ref.clip(min=0),np.ones((3,3),'uint8')))
        d*=m.astype('f')
        np.save('cache/second'+k,np.float16(d))
        print(k,np.round(np.percentile(d[m>0],[1,50,99,99.99,100]),2))
def nscan(k):
    d=np.load('cache/second'+k+'.npy').astype('f')
    d0=(d-.48*gb(d,2.6)).clip(-2.8,3.8)
    y,x=np.nonzero((d>=cv.dilate(d,np.ones((3,3),'uint8')))&(d>2.05))
    angles=np.arange(0,180,2,dtype='f')
    aa=np.deg2rad(angles)
    records=[]
    for s in range(0,len(x),4000):
        xx=x[s:s+4000].astype('f')[:,None];yy=y[s:s+4000].astype('f')[:,None]
        left=np.zeros((len(xx),len(aa)),np.float32)
        right=left.copy()
        peak=np.full_like(left,-100); lng=peak.copy()
        for r in range(1,46):
            tx=r*np.cos(aa)[None,:];ty=r*np.sin(aa)[None,:]
            left+=cv.remap(d0,xx-tx,yy-ty,cv.INTER_LINEAR)
            right+=cv.remap(d0,xx+tx,yy+ty,cv.INTER_LINEAR)
            if r in [4,7,11,17,25,35,45]:
                score=(left+right-.25*abs(left-right))/np.sqrt(2*r)
                use=score>peak
                lng[use]=r;peak[use]=score[use]
        j=peak.argmax(axis=1);i=np.arange(len(j))
        records.append(np.column_stack((xx,yy,angles[j],lng[i,j],peak[i,j])))
    rec=np.vstack(records)
    rec=rec[np.argsort(-rec[:,4])]
    keep=[]
    for v in rec:
        if keep and np.min(norm(np.array(keep)[:,:2]-v[:2]))<24:continue
        keep.append(v)
        if len(keep)>=65:break
    keep=np.array(keep)
    np.save('cache/keep'+k,keep)
    print(k,' '.join(f'{int(x)},{int(y)}/{a:.0f}={s:.1f}' for x,y,a,r,s in keep[:6]))
def details():
    from concurrent.futures import ThreadPoolExecutor
    cv.setNumThreads(1)
    with ThreadPoolExecutor(3) as pool:list(pool.map(nscan,K))
if __name__=='__main__':second();details()
