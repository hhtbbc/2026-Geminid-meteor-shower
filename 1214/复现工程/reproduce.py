"""Non-interactive reproduction of the photographic files. Python 3.12.
The default mode reuses the accepted astrometric solutions and detector search seeds.
Use --refit only for a new solve of the original matching set.
"""
import os,sys,shutil,zipfile,json,argparse,hashlib,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
def digest(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def link_one(p,d):
    try:os.link(p,d)
    except OSError:
        try:d.symlink_to(p.resolve())
        except OSError:shutil.copyfile(p,d)
def execute():
    p=argparse.ArgumentParser(description='双子座流星雨摄影工程复现。始终新建输出文件夹。')
    p.add_argument('--archive',type=Path,help='原始 1214.zip')
    p.add_argument('--raw-dir',type=Path,help='已解压的 35 张原片目录。提供后跳过解压。')
    p.add_argument('--out',type=Path,required=True,help='新的、尚不存在的输出目录')
    p.add_argument('--refit',action='store_true',help='从亮星开始重做天球解算及候选搜索')
    p.add_argument('--geometry-only',action='store_true',help='从保存的解算重验星点，无需任何照片')
    p.add_argument('--through-extraction',action='store_true',help='复核到流星分离与光学映射为止')
    args=p.parse_args()
    if args.out.exists():p.error('请选择新的目录，现有目录不会被覆盖。')
    if not args.geometry_only:
        if not args.archive or not args.archive.is_file():p.error('需要 --archive 指向原压缩包。')
        if digest(args.archive)!='2fe413f3b6ba5f20037fb3230e2b0b28d81839d89b9b0cc280fa4db98947e8eb':p.error('校验值与本次拍摄的原始 ZIP 不符。')
    root=args.out.resolve()
    w=root/'work'
    for d in ['raw','inspect','cache','log']:(w/d).mkdir(exist_ok=False,parents=True)
    shutil.copytree(HERE/'src',w/'src')
    for f in (HERE/'seed').iterdir():
        if f.is_file():shutil.copyfile(f,w/'cache'/f.name)
    env=dict(os.environ,OPENBLAS_NUM_THREADS='2',OMP_NUM_THREADS='3',MKL_NUM_THREADS='2',OUT=str(root/'成片输出'),PYTHONUTF8='1',PYTHONUNBUFFERED='1')
    env['PYTHONPATH']=str(w/'src')+os.pathsep+env.get('PYTHONPATH','')
    def call(name,cmd=None):
        file=w/'log'/(name+'.txt')
        print(name,flush=True)
        with open(file,'w',encoding='utf-8') as log:
            q=[sys.executable,'src/'+name+'.py'] if cmd is None else [sys.executable,'-c',cmd]
            r=subprocess.run(q,env=(dict(env,OMP_NUM_THREADS='1') if name=='develop' else env),cwd=w,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError('查看 '+str(file)+'\n'+file.read_text(encoding='utf-8',errors='replace')[-1200:])
    if args.geometry_only:
        call('geometry')
        print('仅重做跨镜头留出星复核。结果见',w/'cache/checked.json')
        return
    link_one(args.archive.resolve(),root/'1214.zip')
    if args.raw_dir:
        lines=(HERE/'original-checksums.txt').read_text().splitlines()
        for line in lines[1:]:
            name,sz,crc,hash0=line.split()
            f=args.raw_dir/name
            if f.stat().st_size!=int(sz) or digest(f)!=hash0:raise ValueError('原片校验失败 '+name)
            link_one(f.resolve(),w/'raw'/name)
        shutil.copyfile(HERE/'original-checksums.txt',w/'log/unpack.txt')
    else:call('unpack')
    call('exif')
    if args.refit:
        for name in ['survey','common','blind','calibration','register','refine']:call(name)
    call('geometry')
    call('timecheck')
    call('skyline')
    if args.refit:
        for name in ['detect','focus']:call(name)
        call('restudy','from seeds import make\nfrom shutil import copyfile\nimport json\ncopyfile("cache/seeds.json","cache/reviewed-seeds.json")\nmake()\ncopyfile("cache/seeds.json","cache/redetected-seeds.json")\ncopyfile("cache/reviewed-seeds.json","cache/seeds.json")')
    for name in ['photometry','ridge','spans','extract','meteorpsf','matchpsf','metrics','checksignals','validation','tails','nearfield']:call(name)
    if args.through_extraction:
        print('已重新输出',w/'cache/audit-records.json')
        return
    call('revisit')
    call('develop')
    for name in ['bayerwork','refinesky','motion','terrain','continuum','master','layers16','verify16','delivercuts','variants','records','atlas','loupe','viewer','comparisons','profileaudit']:call(name)
    shutil.copyfile(w/'src/choose.py',root/'成片输出/07_精修备选/choose.py')
    print('输出文件在',root/'成片输出')
if __name__=='__main__':execute()
