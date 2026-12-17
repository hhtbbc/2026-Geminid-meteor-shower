from difference import *
from concurrent.futures import ThreadPoolExecutor
from transient import rotate_patch,scan
from secondpass import nscan
import os,time
def calculated():
    cv.setNumThreads(2)
    cal=loadcal('plates')
    f={};sky0={}
    for k in K:
        a=np.ascontiguousarray(patch(mono(k)))
        f[k]=hp(a,.73,5.5)
        sky0[k]=bulk(a,9)
    start=time.time()
    def frame(k):
        if Path('cache/diff'+k+'.npy').exists():return
        b=sky0[k]
        sky=patchsky(k)
        mask=cv.dilate(sky,np.ones((69,69),'u1'))
        wide=cv.dilate(sky,np.ones((153,153),'u1'))
        stack=[]
        for j in nearest(k,10):
            mp=tmap(k,j,cal)
            im=cv.remap(f[j],mp,None,cv.INTER_CUBIC,borderMode=cv.BORDER_CONSTANT)
            stack.append(im)
        acc=np.stack(stack)
        ref=(acc.sum(0)-acc.min(0)-acc.max(0))/(len(stack)-2)
        del acc,stack
        d=f[k]-ref
        noise=bulk(np.minimum(d*d,140*140),10)
        sigma=np.sqrt(np.maximum(55,noise))
        signal=d/np.hypot(sigma,.14*cv.dilate(ref.clip(min=0),np.ones((3,3),'u1')))
        # Broad preliminary search and stricter main search in parallel.
        quality=(b>90)&(b<10800)
        d1=signal*(cv.erode(sky,np.ones((6,6),'u1'))*quality)
        d2=(d/np.maximum(8,np.sqrt(np.maximum(30,bulk(np.minimum(d*d,110**2),22)))+.21*np.maximum(ref,0)))*(wide*quality)
        np.save('cache/diff'+k,d1.astype('f'))
        np.save('cache/second'+k,d2.astype('e'))
        print('differenced',k,round(time.time()-start,1),np.percentile(signal[sky>0],[.2,1,50,99,99.99,100]).round(1),flush=True)
    cv.setNumThreads(1)
    with ThreadPoolExecutor(3) as pool:list(pool.map(frame,K))
def detect():
    cv.setNumThreads(1)
    with ThreadPoolExecutor(3) as p:
        list(p.map(lambda k:scan(k,True),K))
        list(p.map(nscan,K))
def sheet(keys,idx,start=0,count=5,primary=True,cache='select'):
    U,V=296,94
    m=np.full((V*len(keys),count*U,3),12,'uint8')
    for i,k in enumerate(keys):
        d=np.load('cache/second'+k+'.npy').astype('f')
        c=np.load('cache/'+('canda' if primary else 'keep')+k+'.npy')
        for j,(x,y,a,r,S) in enumerate(c[start:start+count]):
            u=rotate_patch(d,x,y,a,U-2,V-2,.74)
            g=np.uint8(np.clip(53+u*27,0,255))
            im=cv.cvtColor(g,cv.COLOR_GRAY2BGR)
            cv.putText(im,f'{k} {j+start}   {int(x)},{int(y)}  {int(a)} / {S:.1f}',(2,14),0,.39,(95,225,232),1,cv.LINE_AA)
            m[i*V:i*V+V-2,j*U:j*U+U-2]=im
    cv.imwrite(f'inspect/{cache}{idx}.jpg',m,[1,95])
def review():
    for i in range(0,len(K),12):
        sheet(K[i:i+12],i//12,primary=True,cache='prime')
        sheet(K[i:i+12],i//12,primary=False,cache='wide')
if __name__=='__main__':calculated();detect();review()
