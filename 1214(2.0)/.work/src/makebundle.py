from editions import *
project=Path('shipping/复现工程')
def prep():
    for name in ['src','seed']:(project/name).mkdir(parents=True,exist_ok=True)
    src_names='artsearch bayerwork calibration centering choose clean colors common continuum delivercuts deliverposition develop difference editions exif extract geometry grade highlight icc16 layers16 master matchpsf meteorpsf metrics motion optics photometry plate reference refine refinesky register relocate render reviewopt ridge selections skyconfirm skyline survey terrain unpack verify16'.split()
    for f in src_names:
        shutil.copyfile(Path('src',f+'.py'),project/'src'/(f+'.py'))
    for f in ['jpeg.npz','8845ex.jpg','bright.json','original-checksums.txt','hip.full.tsv','plates.json','seeds.json','spans.json','ProPhoto-v2-magic.icc','AdobeCompat-v2.icc','OpenSans-Bold.ttf']:
        shutil.copyfile(Path('seed',f),project/'seed'/f)
    for f in ['requirements.txt','stars-license.txt','profiles-license.txt','OpenSans-OFL.txt']:
        shutil.copyfile(Path('seed',f),project/f)
    for k in K+[B]:
        f='mix'+k+'.npy'
        shutil.copyfile(Path('cache',f),project/'seed'/f)
    for f in ['angles.json','audit-records.json','curves-xy.npz','clip-samples.json']:
        shutil.copyfile(Path('cache',f),project/'seed'/f)
    shutil.copyfile('../参考与定位/辐射点位置.png',project/'辐射点位置.png')
    shutil.copyfile(Path('src/rebuild.py'),project/'rebuild.py')
    allfiles=[MAIN,ADOBE,JPG,LAYERS,*(PLUS/f for f in plus_files.values()),LOG/'06_辐射中心与轨迹编号.jpg']
    dump(project/'seed/expected.json',{f.relative_to(ROOT).as_posix():sha(f) for f in allfiles})
    (project.parent/'05_流星提取').mkdir(exist_ok=True)
    shutil.copyfile(CUTS/'03_浮点提取与蒙版.zip',project.parent/'05_流星提取/03_浮点提取与蒙版.zip')
if __name__=='__main__':prep()

