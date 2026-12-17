"""Reproduce the 2.0 photographic files. Run the packaged copy, in a new folder only."""
from pathlib import Path
import os,hashlib,shutil,sys,subprocess,json,argparse,zipfile
HERE=Path(__file__).resolve().parent
def sha(f):
    with open(f,'rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
def local(f,d):
    # Link only immutable RAWs, never reuse a writable intermediate.
    try:d.symlink_to(f.resolve())
    except OSError:shutil.copyfile(f,d)
def main():
    ap=argparse.ArgumentParser(description='复现 1214(2.0) 的摄影输出。新目录中运行，不修改原图。')
    src=ap.add_mutually_exclusive_group(required=True)
    src.add_argument('--project',type=Path,help='原 1214 文件夹，复用已解压原片和审定底图')
    src.add_argument('--archive',type=Path,help='1214.zip 原始摄影包，重新显影及提取')
    ap.add_argument('--new',type=Path,required=True,help='新的输出目录')
    args=ap.parse_args()
    origin=args.project.resolve() if args.project else None
    archive=origin/'1214.zip' if origin else args.archive.resolve()
    dest=args.new.resolve()
    if dest.exists():ap.error('目标目录已存在')
    if origin and (origin in dest.parents):ap.error('请选择原工程以外的新目录')
    seed=HERE/'seed'
    checks=(seed/'original-checksums.txt').read_text(encoding='utf-8').splitlines()
    if sha(archive)!=checks[0].split()[-1]:ap.error('原片压缩包校验失败')
    w=dest/'work'
    for d in ('cache','inspect','log','raw','seed'):(w/d).mkdir(parents=True)
    (dest/'参考与定位').mkdir()
    shutil.copyfile(HERE/'辐射点位置.png',dest/'参考与定位/辐射点位置.png')
    shutil.copytree(HERE/'src',w/'src')
    for f in seed.iterdir():
        if not f.is_file():continue
        p=w/('seed' if f.name in ['8845ex.jpg','jpeg.npz','original-checksums.txt','expected.json','OpenSans-Bold.ttf'] else 'cache')/f.name
        shutil.copyfile(f,p)
    local(archive,dest/'1214.zip')
    env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='3',MKL_NUM_THREADS='2',OUT=str(dest/'成片输出'),BASE1214=str(dest),PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',PYTHONUNBUFFERED='1')
    env['PYTHONPATH']=str(w/'src')+os.pathsep+env.get('PYTHONPATH','')
    def stage(name,s=None):
        print(name,flush=True)
        p=w/'log'/(name+'.txt')
        cmd=[sys.executable]+(['-c',s] if s else ['src/'+name+'.py'])
        with p.open('w',encoding='utf8') as dst:
            proc=subprocess.run(cmd,cwd=w,env={**env,'OMP_NUM_THREADS':'1'} if name=='develop' else env,stdout=dst,stderr=subprocess.STDOUT)
        if proc.returncode:raise RuntimeError(str(p)+'\n'+p.read_text(encoding='utf8',errors='replace')[-1100:])
    if origin:
        for ln in checks[1:]:
            name,sz,crc,digest=ln.split()
            original=origin/'.work/raw'/name
            if sha(original)!=digest:raise ValueError('原片校验失败 '+str(original))
            local(original,w/'raw'/name)
        old=origin/'.work/cache'
        files=['bg16.npy','plain16.npy','land16.npy','sky16.npy','matte16.npy','proofbefore.npy']
        for name in files:shutil.copyfile(old/name,w/'cache'/name)
        with zipfile.ZipFile(HERE.parent/'05_流星提取/03_浮点提取与蒙版.zip') as z:
            for f in z.namelist():
                if Path(f).name==f and f.startswith(('photos','cut','trace')) and f.endswith('.npz'):
                    (w/'cache'/f).write_bytes(z.read(f))
    else:stage('unpack')
    for name in ('exif','geometry','skyline'):stage(name)
    if not origin:
        stage('measure','from extract import *\nfrom photometry import get\nfor id in EVENTS:get(id)\nextract()')
        stage('rebuild_axes',"""from extract import *
axes={}
for k in EVENTS:
    t=dict(np.load('cache/trace'+k+'.npz'))
    v=observed(t,np.linspace(t['lo'],t['hi'],4001))
    p=skyward(k[:4],v)
    axes[k+'_sky_deg']=radec(p[::4])
    axes[k+'_sensor']=v[::4].astype('f')
np.savez_compressed('cache/curves-xy.npz',**axes)""")
        for name in ('develop','bayerwork','refinesky','motion','terrain','continuum'):stage(name)
        stage('base',"""from master import *
backdrop()
base=mem('plain16')
proof=mem('proofbefore',SHAPE,np.uint8)
for s in strips():
    base[s]=cc(imarr('bg16')[s])
    proof[s]=srgb8(pro2raw(base[s]))
base.flush()
proof.flush()""")
    for n in ('reference','highlight','selections','master','layers16','delivercuts','verify16'):stage(n)
    stage('alternate',"""from editions import *
PLUS.mkdir(exist_ok=True)
COORD.mkdir(exist_ok=True)
shutil.copyfile('cache/master.json',COORD/'master.json')
shutil.copyfile('src/choose.py',PLUS/'choose.py')
tif(PLUS/plus_files['plain16'],imarr('plain16'),ROMM,'DSC08845.ARW only. Developed with the same grade as the Geminids composite. No transferred trails. ProPhoto RGB.')
for label in (WIDE,NATIVE):
    d=Path('inspect',label)
    cfg=json.load(open(d/'params.json'))
    full=compose(d,cfg['ids'],cfg['tone'],savefull=True)
    n=len(cfg['ids'])
    tif(PLUS/plus_files[label],full,ROMM,'Geminids 2.0 | Creative placement | '+str(n)+' real trails, common spherical rotation, angular scale '+str(cfg['scale'])+'. DSC08845.ARW. ProPhoto RGB.')
    assert np.array_equal(tf.imread(PLUS/plus_files[label]),full)
from deliverposition import reread,coordrows
coordrows()
reread()
from plate import chart
chart()""")
    expected=json.loads((w/'seed/expected.json').read_text())
    actual={k:sha(dest/'成片输出'/k) for k in expected}
    result={n:{'identical':actual[n]==expected[n],'sha256':actual[n]} for n in expected}
    (dest/'复现核对.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
    print('字节一致',sum(r['identical'] for r in result.values()),'/',len(result),'文件位置',dest/'成片输出')
if __name__=='__main__':main()

