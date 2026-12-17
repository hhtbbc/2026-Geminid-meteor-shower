from register import *
from difference import tofull
def terrestrial(k,p,delay,cal):
    s=tosky(B,p,cal)
    zaxis=uv(np.array([[180,89.85]]))[0]
    dt=times(B)-times(k)+delay
    t=R.from_rotvec(-zaxis*dt*2*np.pi/86164.09)
    return fromsky(k,s@t.as_matrix().T,cal)
def show():
    cal=loadcal('finesky')
    xx,yy=np.meshgrid(np.arange(0,7952,6),np.arange(3600,5303,6))
    p=np.dstack([xx,yy])
    imgs=[]
    for k,delay in [(B,0),('9222',0),('9222',3600),('8246',0),('8246',3600)]:
        m=mono(k)
        q=terrestrial(k,p,delay,cal)
        im=cv.remap(m,((q-.5)/2).astype('f'),None,cv.INTER_LINEAR)
        v=np.percentile(im,[1,50,99]);print(k,delay,v)
        a=np.uint8(255*(im.clip(0,v[-1])/v[-1])**.48)
        cv.putText(a,f'{k}   {delay:+d}s',(8,27),0,.75,253,2,cv.LINE_AA)
        a[0:2]=0
        imgs.append(a)
    cv.imwrite('inspect/wall.jpg',np.vstack(imgs),[1,93])
if __name__=='__main__':show()
def ridgecheck():
    cal=loadcal('plates')
    x,y=np.meshgrid(np.arange(120,3400,11),np.arange(4280,4980,11))
    p=np.dstack([x,y])
    fixed=cv.remap(mono(B),((p-.5)/2).astype('f'),None,cv.INTER_LINEAR)
    def skyline(a):
        s=np.log(gb(a,.71).clip(min=6))
        return (s[2:]-s[:-2]).clip(-1,0)
    record={}
    for k in ['8246','8543','8953','9222']:
        m=mono(k)
        def offset(delay):
            q=terrestrial(k,p,delay,cal)
            im=cv.remap(m,((q-.5)/2).astype('f'),None,cv.INTER_LINEAR)
            return np.corrcoef(skyline(fixed).ravel(),skyline(im).ravel())[0,1]
        a={str(s):round(float(offset(s)),5) for s in list(range(-60,271,5))+[3600]}
        record[k]=a
        print(k,max(a,key=a.get),max(a.values()),a['0'],a['3600'])
    json.dump(record,open('cache/terrain.json','w'),indent=1)
if __name__=='__main__':ridgecheck()
