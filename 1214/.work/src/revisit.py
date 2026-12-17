
from spans import *
from extract import *
def positions():
    extra=json.load(open('cache/rechecks.json'))
    SEEDS.update(extra)
    out={}
    for id in extra:
        k=id[:4]
        p,a,L=pick(id)
        if not Path('cache/photos'+id+'.npz').exists():get(id)
        c=getaxis(id)
        x=np.arange(-L,L+1);y=np.arange(-16,17)[:,None]
        wx=np.array([-26,0,26])
        q=p+np.stack([wx,c[L+wx]],1)@rot(a)
        u=skyward(k,q)
        radec0=radec(u)
        print(id,'planes',np.round(unit(np.cross(u[0],u[-1])),3),'radec', np.round(radec0[1],3))
        test=data(id)
        yx=straighten(test['obj'],c,22)
        high=straighten(test['source'],c,22)
        rr=lum(yx)
        print('    sides',np.percentile(rr[:12],[5,50,95]).round(),np.percentile(rr[-12:],[5,50,95]).round())
        y0=lum(high)
        yrgb=high[20:25].mean(0)
        print('    rel',np.round(yrgb[(x>=-18)&(x<30)].mean(0)),'width',np.round(y0[:,(x>=-18)&(x<30)].mean(1)[14:31]))
        print('    aligned peaks',np.array(yrgb[2:(len(yrgb)//12)*12+2].reshape(-1,12,3).mean(1)[:,1]).round())
    for id in ['9457s','9880s','0116s','0497s','0479b','0401s']:
        k=id[:4];p,a,L=pick(id);p=np.round(p).astype(int)
        h=215;w=402
        imgs=[]
        for j in [k]+nearest(k,3):
            y,x=np.mgrid[:h,:w]
            pt=np.dstack([x-w//2,y-h//2]).astype('f')*1.15+p
            v=lum(readrgb(j,pt));t=gb(v,1.)
            d=t-gb(v,6)
            M=np.uint8(np.clip(255*(t/4400).clip(0,1)**.72,0,255))
            G=np.uint8(np.clip(70+55*np.arcsinh(d/100.),0,255))
            out=np.hstack([M,G])
            for C in [0,w]:
                cv.putText(out,j,(4+C,16),0,.43,237,1,cv.LINE_AA)
            imgs.append(out)
        cv.imwrite('inspect/pass'+id+'.jpg',np.vstack(imgs),[1,96])
if __name__=='__main__':positions()

