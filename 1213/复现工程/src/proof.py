from render import *
def sample(x0,y0,w,h,params,meteor=True,step=1,fn=None):
    arrs=getarea(y0,y0+h,x0,x0+w,step)
    loc=zone(x0,y0,w//step,h//step,step)
    layers=layerbase(arrs,loc,params)
    b=merge_min(*layers)
    if meteor:
        for id in INUSE:add(b,id,params,x0,y0,step)
    if fn:b=fn(b)
    return srgb8(b)
def mont(coords,params,key,w=580,h=322,cols=3,step=1,fn=None):
    out=[]
    for i,(x,y) in enumerate(coords):
        out.append(sample(max(0,min(W-w,x-w//2)),max(0,min(H-h,y-h//2)),w,h,params,step=step,fn=fn))
    arr=np.vstack([np.hstack(out[i:i+cols]) for i in range(0,len(coords),cols)])
    cv.imwrite('inspect/'+key+'.png',arr[:,:,::-1])
loc1=[(1858,578),(4570,1393),(7392,1514),(2080,2242),(4341,1998),(7577,793),(6231,2747),(3720,768),(4125,3865),(1430,4780),(1510,5201),(7160,5040)]
loc2=[(3516,676),(7290,844),(4138,4220),(4321,2442),(322,3600),(6705,4320),(2190,3700),(1080,4700),(420,5110)]
if __name__=='__main__':mont(loc1,params1(),'v1details')
