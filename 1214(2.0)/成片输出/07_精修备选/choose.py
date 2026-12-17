"""按原片编号选出轨迹。依赖 Python 3.11+、numpy 和 tifffile。
在输出目录中运行
python3 07_精修备选/choose.py --keep 9783 9873 9955 --out 我的三条.tif
python3 07_精修备选/choose.py --drop 9742 0139 --out 我的十四条.tif
不改变源文件或已有成片。只使用已核验的 16 层。
"""
from pathlib import Path
import argparse,io,json,zipfile,hashlib
import numpy as np,tifffile as tf
def cli():
    arg=argparse.ArgumentParser(description='从原合成的 16 条轨迹中选择任意子集。不同编号之间用空格隔开。')
    m=arg.add_mutually_exclusive_group(required=True)
    m.add_argument('--keep',nargs='+',help='只保留这些编号')
    m.add_argument('--drop',nargs='+',help='只关闭这些编号')
    arg.add_argument('--out',type=Path,required=True,help='新建 TIFF 的文件路径')
    p=arg.parse_args()
    if p.out.suffix.lower() not in ['.tif','.tiff'] or p.out.exists():arg.error('输出须为尚不存在的 .tif 或 .tiff 文件')
    root=Path(__file__).resolve().parent.parent
    log=root/'06_构图与记录'
    masks=root/'05_流星提取'/'03_浮点提取与蒙版.zip'
    main=root/'01_Geminids_2.0_ProPhoto_16bit.tif'
    bg=root/'07_精修备选'/'DSC08845_ProPhoto_16bit.tif'
    info=json.loads((log/'参数与坐标'/'master.json').read_text(encoding='utf-8'))
    ids=info['order']
    chosen=set(p.keep or p.drop)
    if chosen-set(ids):arg.error('可选的编号有 '+' '.join(ids))
    if p.drop:chosen=set(ids)-chosen
    with tf.TiffFile(bg) as f:
        b=f.asarray()
        prof=f.pages[0].tags[34675].value
    with tf.TiffFile(main) as f:
        a=f.asarray()
        if a.shape!=b.shape or a.dtype!=np.uint16 or a.dtype!=b.dtype or prof!=f.pages[0].tags[34675].value:raise ValueError('底图与主版的规格不一致')
    unequal=np.any(a!=b,axis=2)
    with zipfile.ZipFile(masks) as z:
        for i in ids:
            with np.load(io.BytesIO(z.read('psd'+i+'.npz')),allow_pickle=False) as q:
                y,x=np.nonzero(q['mask'])
                ind=(y+q['y'],x+q['x'])
                if i in chosen:b[ind]=a[ind]
                unequal[ind]=False
    if unequal.any():raise ValueError('蒙版以外像素存在差异，请使用原始输出文件')
    title='Geminids 2026 | 2.0 creative subset - '+', '.join(i for i in ids if i in chosen)
    with p.out.open('xb') as f:
        tf.imwrite(f,b,photometric='rgb',compression='adobe_deflate',predictor=2,metadata=None,iccprofile=prof,rowsperstrip=64,resolution=(300,300),resolutionunit='INCH',maxworkers=3,extratags=[(274,'H',1,1,False)],description=title,software='Geminids - 2.0 creative layer selection')
    with tf.TiffFile(p.out) as f:
        if not(np.array_equal(f.asarray(),b) and f.pages[0].tags[34675].value==prof):
            raise ValueError('写入复核失败')
    print('已导出并验证',len(chosen),'条。',p.out)
if __name__=='__main__':cli()
