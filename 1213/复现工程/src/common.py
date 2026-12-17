from survey import *
import scipy.ndimage as ndi
cv.setNumThreads(3)
K=[k for k in ex.keys() if k!='8796']
B='8796'
def size(k):
    return np.array([ex[k]['PixelXDimension'],ex[k]['PixelYDimension']])
def origin(k):
    return (8,8) if k==B else (12,8)
def raw(k):
    w,h=size(k);x,y=origin(k)
    return field(k)[y:y+h,x:x+w]
def mono(k):
    a=raw(k)
    return (a[::2,::2].astype('f')+a[1::2,::2]+a[::2,1::2]+a[1::2,1::2])*.25-512
def poly(k):
    return np.array([[380,448],[385,366],[407,292],[456,221],[530,159],[620,110],[722,80],[735,188],[841,236],[968,273],[1102,301],[1146,331],[1161,384],[1154,472],[1140,520],[1070,528],[1050,586],[1076,642],[1056,678],[948,762],[882,810],[734,829],[696,798],[636,764],[598,775],[550,765],[511,730],[498,674],[475,600],[424,536],[397,496]] if k!=B else [[6,6],[1609,6],[1609,915],[1464,920],[1404,848],[1315,820],[1245,835],[1191,885],[1146,933],[1046,920],[934,888],[857,774],[796,755],[710,803],[662,915],[543,941],[399,892],[329,888],[289,923],[209,904],[124,927],[6,957]],'f')*size(k)/[1616,1080]
def sky(k,shape,extra=0):
    m=np.zeros(shape,'uint8')
    cv.fillPoly(m,[np.int32(np.rint(poly(k)*shape[::-1]/size(k)))],1)
    if extra>0:m=cv.dilate(m,np.ones((extra*2+1,)*2,'uint8'))
    return m
def gb(a,s):
    return cv.GaussianBlur(a,(0,0),s)
def hp(a,s=0.9,l=3.7):
    return gb(a,s)-gb(a,l)
def times(k):
    import datetime
    e=ex[k]
    tm=datetime.datetime.strptime(e['DateTimeOriginal'],'%Y:%m:%d %H:%M:%S')
    return (tm-datetime.datetime(2026,12,13)).total_seconds()+float('0.'+(e['SubsecTimeOriginal'] or '0'))+e['ExposureTime'][0]/e['ExposureTime'][1]*.5
def brightpoints(k):
    a=mono(k)
    ell=sky(k,a.shape)
    sig=1.3 if k==B else .86
    h=hp(a,sig,4.8)
    s2=gb(cv.resize(np.minimum(h*h,50000),(a.shape[1]//12,a.shape[0]//12),interpolation=cv.INTER_AREA),1.5)
    std=cv.resize(cv.sqrt(s2),(a.shape[1],a.shape[0]))
    y,x=np.nonzero((h==cv.dilate(h,np.ones((7,7),'uint8')))&(h>4.4*std)&(ell>0))
    p=np.array([x,y]).T
    w=5 if k==B else 4
    dy,dx=np.mgrid[-w:w+1,-w:w+1].reshape(2,-1)
    patch=a[y[:,None]+dy,x[:,None]+dx]
    bg=np.median(patch[:,dx*dx+dy*dy>w*w-1],axis=1)
    u=patch-bg[:,None]
    power=(u*(np.exp(-(dx*dx+dy*dy)/(2*sig**2*2.3)))).sum(1)
    u=np.maximum(0,u-.17*std[y,x][:,None])*(np.exp(-(dx*dx+dy*dy)/(2*sig**2*3.4)))
    offset=u@np.c_[dx,dy]/(u.sum(1)[:,None]+1e-3)
    sn=h[y,x]/std[y,x];mxy=2*(p+offset)+.5
    values=np.c_[mxy,power,sn,bg,h[y,x],np.max(u,1)/np.maximum(power,1)]
    ok=(values[:,-1]<.72)&(power>0)
    values=values[ok]
    values=values[np.argsort(-values[:,2])]
    np.save('cache/pts'+k,values)
    print(k,len(values),np.round(values[:4,:2]/size(k)*[1616,1080],1).tolist())
    if k in ['8246','8796','9222','8235']:
        im=cv.imread('inspect/'+k+'ex.jpg')
        print(k,im.shape)
        for i,d in enumerate(values[:55]):
            x,y=np.int32(np.round(d[:2]/size(k)*[im.shape[1],im.shape[0]]))
            cv.circle(im,(x,y),5,(80,180,245),1,cv.LINE_AA)
            cv.putText(im,str(i),(x+5,y-5),0,.42,(40,250,200),1,cv.LINE_AA)
        cv.imwrite('inspect/'+k+'pt.jpg',im,[1,96])
    return values
if __name__=='__main__':
    for k in ['8246','8796','9222']+[k for k in K if k not in ['8246','9222']]:
        brightpoints(k)
