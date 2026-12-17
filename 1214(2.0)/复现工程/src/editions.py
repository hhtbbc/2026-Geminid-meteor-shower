"""Alternate sky distances and native 16-bit background. Never write to 1214."""
from selections import *
from verify16 import checktiff
PLUS=ROOT/'07_精修备选'
STAGE=LOG/'小样'
COORD=LOG/'参数与坐标'
plus_files={WIDE:"12_角距64pct_ProPhoto_16bit.tif",NATIVE:"07_保留原角距_ProPhoto_16bit.tif",'plain16':'DSC08845_ProPhoto_16bit.tif'}
def alternatives():
    for x in (PLUS,STAGE,COORD):x.mkdir(parents=True,exist_ok=True)
    shutil.copyfile('src/choose.py',PLUS/'choose.py')
    previous=Path(os.environ.get('BASE1214','../../1214'))/'成片输出'
    shutil.copyfile(previous/'06_配准与记录/调色小样/final.jpg',STAGE/'1214.jpg')
    for label in ('before','final',WIDE,NATIVE):
        pic=Path('inspect',label+'.jpg')
        shutil.copyfile(pic,STAGE/('final16.jpg' if label=='final' else 'DSC08845.jpg' if label=='before' else label+'.jpg'))
    out={}
    for label,file in plus_files.items():
        fn=PLUS/file
        if label=='plain16':
            shutil.copyfile(previous/'07_精修备选'/file,fn)
            n=0
        else:
            d=Path('inspect',label)
            cfg=json.load(open(d/'params.json'))
            n=len(cfg['ids'])
            full=compose(d,cfg['ids'],cfg['tone'],savefull=True)
            np.save(Path('cache',label),full)
            tif(fn,full,ROMM,'Geminids 2.0 | Creative placement | '+str(n)+' real trails, common spherical rotation, angular scale '+str(cfg['scale'])+'. DSC08845.ARW. ProPhoto RGB.')
            del full
        check,a=checktiff(fn,ROMM,label)
        c=imarr('plain16');u,v=np.where(np.any(a!=c,axis=2))
        clearance=float(np.min(h[v]-u)) if n else None
        assert (n==0 and not len(v)) or (n>0 and clearance>=4)
        check.update(changed_pixels=len(v),min_vertical_skyline_clearance=clearance,meteor_count=n)
        if n:
            tmp=np.vstack([cv.resize(srgb8(pro2raw(a[s])),(1988,(s.stop-s.start)//4),interpolation=cv.INTER_AREA) for s in strips()])
            assert tmp.shape==(1326,1988,3)
            # Force the preview through the reopened TIFF.
            jpeg(STAGE/(label+'.jpg'),tmp,97)
            check['trails']=cfg['ids']
        del a
        out[label]=check
    dump(LOG/'备选文件验收.json',out)
    print('Finished alternate editions')
if __name__=='__main__':alternatives()

