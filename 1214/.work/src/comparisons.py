"""Visual evidence for rejected windows and for crossings in the final render.
Only annotation, raw samples and actual 100% crops. No changes to either composite.
"""
from atlas import *
from photometry import data,lum
D=LOG/'排查对照'
D.mkdir(exist_ok=True,parents=True)
ink=(228,237,244); teal=(132,207,202); gold=(244,202,146); bg=(10,20,33)
def put(im,x,y,text,size,color=ink):
    ImageDraw.Draw(im).text((x,y),text,font=font(size),anchor='lm',fill=color)
def diagnostics():
    keys=list((reject() | reviewmore()).keys())
    order=keys[:14]+keys[17:]+keys[14:17]
    assert len(set(order))==len(order)==34
    for j,start in enumerate([0,8,14,21,28]):
        stop=[8,14,21,28,34][j]
        ids=order[start:stop]
        im=Image.new('RGB',(1600,155+173*len(ids)),bg)
        put(im,42,44,'GEMINIDS    /    SCREENING     %02d     -     %02d'%(start+1,stop),23,teal)
        put(im,1524,44,'%02d'% (j+1),23,teal)
        put(im,42,102,'FRAME',17)
        put(im,251,102,'SENSOR   /   RGB',17)
        put(im,692,102,'REFERENCE   /   HIGH PASS',17)
        put(im,1132,102,'DIFFERENCE   /   SIGNED',17)
        for m,i in enumerate(ids):
            a=data(i)
            assert len(a['visits'])==12
            u=a['obj'];r=a['reference'];s=a['source']
            raw0=(gb(u,1.0)-np.median(u,axis=(0,1)))*WB
            rgb=raw0@cfa_ccm().T
            noise=max(2.,1.4826*np.median(np.abs(gb(lum(s),1.1))))
            raw1=np.uint8(np.clip(61+47*np.arcsinh(rgb/(noise*3.6)),0,255))
            def stretch(v):
                y=gb(lum(v),1.0)
                return np.uint8(np.clip(78+48*np.arcsinh(y/(noise*2.2)),0,255))
            y=140+173*m
            put(im,42,y+28,i,31,gold if i[-1]!='p' else teal)
            put(im,42,y+77,date(i[:4])[11:],16)
            put(im,42,y+110,'%d px    %d deg'%(int(a['L'])*2+1,int(a['a'])),16)
            for n,v in enumerate([raw1,stretch(r),stretch(s)]):
                hh=int(round(v.shape[1]*144/414))
                v=v[48-hh//2:48+(hh+1)//2]
                img=Image.fromarray(cv.resize(v,(414,144),interpolation=cv.INTER_CUBIC))
                im.paste(img,(251+440*n,y))
        jpeg(D/f'窗口_{j+1:02}.jpg',np.asarray(im),96)
def stars():
    z=imarr('comp16');bg16=imarr('plain16')
    sky=np.load('cache/mix'+B+'.npy')
    table={}
    im=Image.new('RGB',(1472,158+281*6),bg)
    put(im,36,46,'GEMINIDS    /    ORIGINAL STARS WITHIN THE TRAIL MASKS',24,teal)
    put(im,36,107,'FRAME   /   X, Y',18)
    for n,txt in enumerate(['DSC08845    /    100%','COMPOSITE    /    100%','CHANGED LIGHT   x 2.5']):
        put(im,229+414*n,107,txt,18)
    for j,i in enumerate(INUSE):
        q=dict(np.load('cache/psd'+i+'.npz'))
        y,x=np.nonzero(q['mask']);y+=q['y'];x+=q['x']
        lev=bg16[y,x]@REC709
        best=int(lev.argmax());x0=int(x[best]);y0=int(y[best])
        d=norm(sky[:,1:3]-[x0,y0])
        col=int(d.argmin())
        HIP=int(sky[col,0])
        table[i]=dict(brightest_background_inside_mask_xy=[x0,y0],nearest_catalog_star=HIP,separation_from_star_px=float(d[col]),vertical_clearance_final_px=float(np.min(HORIZON[x,1]-y)),pixels=len(y))
        print(i,table[i])
        xmin=max(0,min(x0-195,W-390))
        ymin=max(0,min(y0-125,H-250))
        cut=np.s_[ymin:ymin+250,xmin:xmin+390]
        one=pro2raw(bg16[cut]);two=pro2raw(z[cut])
        change=np.maximum(two-one,0.)
        oy=144+j*281
        put(im,36,oy+39,i,29,teal)
        put(im,36,oy+86,f'{x0}, {y0}',19)
        if d[col]<8:put(im,36,oy+135,f'HIP {HIP}',17,gold)
        for n,v in enumerate([one,two,2.5*change]):
            im.paste(Image.fromarray(srgb8(v)),(229+n*414,oy))
    dump(LOG/'参数与坐标'/'mask-position.json',table)
    jpeg(D/'底图亮点与流星.jpg',np.asarray(im),98)
if __name__=='__main__':
    diagnostics()
    stars()
    for k in ['ridge','wall','pass9457s','pass9880s','pass0116s','pass0401s','pass0479b','pass0497s']:
        f=Path('inspect',k+'.jpg')
        if f.is_file():shutil.copyfile(f,D/f.name)

