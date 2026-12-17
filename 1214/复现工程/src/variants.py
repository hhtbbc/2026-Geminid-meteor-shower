"""Two companion renderings for adjustment on a device without layer support."""
from metrics import *
from verify16 import checktiff, getfile
ALT=ROOT/'07_精修备选'
CLEAN=ALT/'DSC08845_ProPhoto_16bit.tif'
THREE=ALT/'03_Full_trails_ProPhoto_16bit.tif'
def versions():
    ALT.mkdir(exist_ok=True)
    base=imarr('bg16')
    main=imarr('comp16')
    out=mem('plain16')
    for s in strips():out[s]=cc(base[s])
    out.flush()
    tif(CLEAN,out,ROMM,'DSC08845.ARW only. Developed with the same grade as the Geminids composite. No transferred trails. ProPhoto RGB.')
    info,a=checktiff(CLEAN,ROMM,'plain16')
    assert np.array_equal(a,out)
    v=mem('three16')
    v[:]=main
    for i in ['9742','0479','0139']:
        m=dict(np.load('cache/psd'+i+'.npz'))
        y,x=np.where(m['mask']!=0)
        ix=(y+m['y'],x+m['x'])
        v[ix]=out[ix]
    v.flush()
    tif(THREE,v,ROMM,'Geminids 2026 | Alternate. 3 measured trails contained entirely within the image. Same grade, base and positions as the full composite. Excludes 9742, 0479 and 0139. ProPhoto RGB.')
    info2,b=checktiff(THREE,ROMM,'three16')
    q=np.any(b!=a,axis=2)
    diff=np.any(b!=main,axis=2)
    overlap=0
    rec={}
    for i in INUSE:
        m=dict(np.load('cache/psd'+i+'.npz'))
        y,x=np.where(m['mask']!=0);ix=(y+m['y'],x+m['x'])
        rec[i]=int(q[ix].sum())
        assert (rec[i]>0)==(i not in ['9742','0479','0139'])
    assert q.sum()==sum(rec.values()) and (q&diff).sum()==0
    assert q.sum()+diff.sum()==readjs('master')['nonzero_pixels']
    dump(LOG/'备选文件验收.json',dict(only_background=info,complete_trails=info2,changed_pixels_by_layer=rec,remaining_trails=[k for k,v in rec.items() if v]))
    print('Alternate 3-trail rendering:',rec)
    jpeg('inspect/three.jpg',cv.resize(srgb8(pro2raw(cv.resize(b,(3976,2652),interpolation=cv.INTER_AREA))),(1988,1326),interpolation=cv.INTER_AREA),95)
    (ALT/'选择建议.txt').write_text("""同一底图、同一调色、同一构图，均为 7952 × 5304、16 位无损 ProPhoto RGB TIFF。

完整作品请使用上一层目录的 01 主版。另存的两张文件可在不能单独开关 PSD 图层时使用。

03_Full_trails_ProPhoto_16bit.tif
只保留从头至尾落在画内的 9783、9873、9955 三条轨迹。与主版相比，关闭了和边框相交的 9742、0479、0139 三个图层。其他像素均保持主版的处理。

DSC08845_ProPhoto_16bit.tif
只含 DSC08845.ARW 的星空和地景，使用与主版完全相同的基础处理和整体调色。未加入鱼眼轨迹，可供独立精修或比对。

从同目录中的 Python 脚本还可以导出任意已采用轨迹的子集。该脚本读取完整作品、仅底图的 TIFF 和原有独立蒙版，不重新解算或移动轨迹。
""",encoding='utf-8-sig')
if __name__=='__main__':versions()
