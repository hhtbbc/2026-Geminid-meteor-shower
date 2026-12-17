"""Retain the earlier proof, freeze only the uncertain support threshold on the detached fragment.
The calibrated plates, fits, background development and other trails are unchanged.
"""
from pathlib import Path
import hashlib,shutil,os,subprocess,sys,concurrent.futures as cf
stage_backup=Path('history/9204b-review')
stage_backup.mkdir(parents=True,exist_ok=True)
out=Path(os.environ['OUT'])
def preserve(p):
    if p.is_file():
        dst=stage_backup/p
        dst.parent.mkdir(exist_ok=True,parents=True)
        if not dst.exists():shutil.copyfile(p,dst)
for pat in ['src/*.py','cache/*9204b.*','cache/*.json','cache/comp16.npy','cache/adb16.npy','cache/proofafter.npy','cache/curves-xy.npz','inspect/final.jpg','inspect/loupe/*','log/*.txt']:
    for p in Path('.').glob(pat):preserve(p)
if not (stage_backup/'output').exists():shutil.copytree(out,stage_backup/'output')
print('Saved review in',stage_backup)
p=Path('src/extract.py')
p.write_text(p.read_text().replace("'9204b':(-45,28)","'9204b':(-35,28)"))
p=Path('src/records.py')
p.write_text(p.read_text().replace("与同帧主迹位置不同，单独提取","同帧另一条。剔除与主迹断开的微弱亮点"))
from metrics import *
from matchpsf import mapped
from meteorpsf import *
id='9204b';assert SUPPORT[id]==(-35,28)
t=denoise(id)
rec=analyze(t)
np.savez_compressed('cache/trace'+id,**t)
for a in [False,True]:
    w=window(t,a)
    assert w is not None
    tag='target' if a else 'cut'
    np.savez_compressed('cache/'+tag+id,**w)
    rec[tag+'_box_xywh']=[w['x'],w['y'],w['rgb'].shape[1],w['rgb'].shape[0]]
    rec[tag+'_peak']=float(np.max(w['rgb']@REC709))
    n,lab=cv.connectedComponents((w['rgb']@REC709>rec[tag+'_peak']*.005).astype('u1'))
    print('Components:',tag,n-1)
    assert n==2
ds=readjs('records')
dump('cache/records.json',[rec if j['id']==id else j for j in ds])
print('new',rec['display_xy'],rec['length'],rec['angle_deg'],rec['offset_deg'])
def run(sk,log,*args):
    with open('log/'+log+'.txt','w') as z:
        subprocess.run([sys.executable,'src/'+sk+'.py',*args],stdout=z,stderr=subprocess.STDOUT,check=True)
    print('OK',sk)
run('meteorpsf','metpsf')
run('matchpsf','matchpsf')
for sid in INUSE:
    z=mdata(sid)['rgb']@REC709
    n,lab=cv.connectedComponents((z>z.max()*.005).astype('u1'))
    assert n==2,(sid,n)
    if sid!=id:
        c=stage_backup/'output/05_流星提取/03_浮点提取与蒙版.zip'
        import zipfile
        with zipfile.ZipFile(c) as arc:
            old=arc.read('mapped'+sid+'.npz')
        assert np.array_equal(np.load(io.BytesIO(old))['rgb'],mdata(sid)['rgb'])
with cf.ThreadPoolExecutor(3) as workers:
    jobs=[workers.submit(run,*q) for q in [('master','master','--layers'),('metrics','metrics'),('checksignals','signals')]]
    for j in jobs:j.result()
    jobs=[workers.submit(run,*q) for q in [('layers16','layers16'),('delivercuts','delivercuts'),('loupe','loupe')]]
    for j in jobs:j.result()
old=imarr('comp16')
orig=np.load(stage_backup/'cache/comp16.npy',mmap_mode='r')
y,x=np.where(np.any(old!=orig,axis=2))
print('Changed relative to pre-review',len(x),[int(t) for t in [x.min(),y.min(),x.max(),y.max()]])
assert np.all((x>=490)&(x<809)&(y>=1734)&(y<1870))
dump('cache/tip-review.json',dict(track='9204b',measured_offsets_before=[-45,28],measured_offsets_final=[-35,28],sideband_peak_of_detached_signal=2.70,mask_components_above_0_5_percent_before=2,mask_components_after=1,affected_pixels_after_review=int(len(x)),no_change_to_other_mapped_layers=True))
run('verify16','verify16')
run('records','records')
print('Complete')
