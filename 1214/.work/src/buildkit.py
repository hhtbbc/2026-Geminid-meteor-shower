"""Package a compact offline seed and code without including camera originals or large scene buffers."""
from pathlib import Path
import shutil,sys,os,hashlib,zipfile
KIT=Path('distribution/复现工程')
OUT=Path(os.environ['OUT'])
def prepare():
    orig=Path('src')
    seed=KIT/'seed';src=KIT/'src'
    for path in (seed,src):path.mkdir(exist_ok=True,parents=True)
    include='unpack exif survey common optics blind calibration difference transient secondpass inspect_candidates register refine geometry timecheck detect focus seeds skyline photometry ridge spans colors extract meteorpsf matchpsf develop bayerwork clean render refinesky terrain motion continuum grade icc16 master layers16 verify16 delivercuts metrics checksignals validation records loupe atlas variants choose viewer revisit tails nearfield calwidth comparisons profileaudit'.split()
    for k in include:
        f=orig/(k+'.py')
        compile(f.read_text(),f.name,'exec')
        shutil.copyfile(f,src/f.name)
    shutil.copyfile(orig/'viewer.html',src/'viewer.html')
    shutil.copyfile(orig/'reproduce.py',KIT/'reproduce.py')
    for k in ['pts*.npy','mix*.npy','seed.json','seeds.json','spans.json','rechecks.json','width-eval.json','initial.json','plates.json','finesky.json','projection-test.json','mixedfit.json','exif.json','bright.json','hip.full.tsv','ProPhoto-v2-magic.icc','AdobeCompat-v2.icc']:
        fs=list(Path('cache').glob(k));assert len(fs)>0,k
        for f in fs:shutil.copyfile(f,seed/f.name)
    shutil.copyfile(Path('/tmp/fonts/fonts/Open_Sans/OFL.txt'),KIT/'OpenSans-OFL.txt')
    shutil.copyfile(Path('/tmp/fonts/fonts/Open_Sans/OpenSans-Bold.ttf'),seed/'OpenSans-Bold.ttf')
    for name in ['stars-license.txt','profiles-license.txt','OFL.txt']:
        shutil.copyfile(Path('cache',name),KIT/name)
    shutil.copyfile('log/unpack.txt',KIT/'original-checksums.txt')
    (KIT/'requirements.txt').write_text('numpy==1.26.4\nopencv-python-headless==4.10.0.84\nscipy==1.17.1\npillow==12.0.0\ntifffile==2026.3.3\nrawpy==0.28.0\npsd-tools==1.28.0\n')
    print('Prepared',len(include),'Python modules and',len(list(seed.glob('*'))),'seed files')
if __name__=='__main__':prepare()
