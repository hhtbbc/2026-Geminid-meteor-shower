"""Check the delivered photo suite, archive it and record what was compared."""
from plate import *
import re, pypdf, sys
from datetime import datetime
def read(fp):return json.loads(Path(fp).read_text())
def compare(a,b):
    return a.stat().st_size==b.stat().st_size and sha(a)==sha(b)
def verified():
    # Original project and all original cached measurements are intentionally left read-only.
    prev={}
    m=old/'SHA256SUMS.txt'
    assert sha(m)=='60ddc7b10f4d23a54d2ef49c1148188971fbb75502585c3fd8924431e00f60d0'
    assert compare(m,Path('log/previous.sha256'))
    for line in m.read_text().splitlines():
        hh,f=line.split('  ',1); f=f.strip()
        assert sha(old/f)==hh
        prev[f]=True
    assert len(prev)==170
    assert compare(old/'07_精修备选'/plus_files['plain16'],PLUS/plus_files['plain16'])
    z=Path('archive-test/work/cache')
    reg={}
    for k in ['grid*.npy','trace*.npz','photos*.npz','cut*.npz','mapped*.npz','psd*.npz','plain16.npy','comp16.npy','adb16.npy','bg16.npy','land16.npy','matte16.npy','sky16.npy','proofbefore.npy','proofafter.npy']:
        v=sorted(z.glob(k));assert v
        assert all(compare(f,Path('cache',f.name)) for f in v),k
        reg[k]=len(v)
    for k in ['grid*.npy','trace*.npz','photos*.npz','cut*.npz']:
        assert all(compare(f,old.parent/'.work/cache'/f.name) for f in z.glob(k))
    print('Independent work arrays',reg)
    results={}
    for mode in ['package-check','archive-test']:
        rec=read(Path(mode)/'复现核对.json')
        assert len(rec)==8 and all(v['identical'] and v['sha256']==sha(ROOT/f) for f,v in rec.items())
        results[mode]=rec
    c=read(LOG/'裁片验收.json');assert len(c['RGBA_16bit_ProPhoto_verified'])==52
    for x in c['RGBA_16bit_ProPhoto_verified']:
        f=x['file'];assert sha(ROOT/f)==x['sha256']
        assert all(sha(Path(mode)/'成片输出'/f)==x['sha256'] for mode in results)
    ok=read(LOG/'文件验收.json');pr=ok['layers']
    assert len(pr['meteors'])==16 and pr['off_mask_pixels']==0 and pr['merged_equals_ProPhoto_TIFF']
    assert pr['max_mask_overlap']==1 and pr['changed_pixels']==93117
    assert compare(Path('../参考与定位/辐射点位置.png'),Path('shipping/复现工程/辐射点位置.png'))
    pdf=pypdf.PdfReader(LOG/'07_构图与原片核对.pdf')
    assert len(pdf.pages)==8 and all(len(q.extract_text())>210 for q in pdf.pages)
    assert not read('log/html.json')['errors'] and len(read('log/html.json')['checks'])==4
    assert len(list((ROOT/'05_流星提取').rglob('*.tif')))==52
    assert len(list((ROOT/'06_构图与记录').glob('*.csv')))==5
    with tf.TiffFile('inspect/test-6.tif') as t:
        code=t.asarray()
        assert t.pages[0].tags[34675].value==ROMM
    b=imarr('plain16').copy()
    for i in OLD_IDS:
        m=dict(np.load('cache/psd'+i+'.npz'))
        yy,xx=np.nonzero(m['mask']);idx=yy+m['y'],xx+m['x']
        b[idx]=imarr('comp16')[idx]
    assert np.array_equal(b,code)
    del b,code
    print('Prior output confirmed',len(prev),'export files',len(rec),'cuts',len(c['RGBA_16bit_ProPhoto_verified']))
    data=dict(previous_1214_manifest_sha256=sha(old/'SHA256SUMS.txt'),previous_files_match=len(prev),reference_png_sha256=sha(Path('../参考与定位/辐射点位置.png')),
        input_photo_count=35,repeat_from_accepted_measurements=results['package-check'],repeat_from_1214_zip_and_stored_star_solutions=results['archive-test'],repeat_from_1214_zip_identical_arrays=reg,identical_transparent_tiff_count_each_repeat=52,choose_script_unchanged_pixels_verified=True,choose_ids=OLD_IDS,independent_checks=dict(psd=pr['merged_equals_ProPhoto_TIFF'],pdf_pages=len(pdf.pages),html=read('log/html.json'),Lightroom_Mobile_executed=False),retested_tiff=True)
    dump(LOG/'复现核验.json',data)
    logs=LOG/'处理日志'
    logs.mkdir(exist_ok=True)
    for f in ['ref.txt','selections.txt','verify.txt','editions.txt','cuts.txt','pdf.txt','html.json','skyconfirm.txt','coord.txt','package-check.txt','archive-test.txt','subset.txt']:
        s=Path('log',f).read_text().replace(str(ROOT),'成片输出').replace(str(Path.cwd().parent),'1214(2.0)')
        (logs/f).write_text(s)
    for f in ['circle2.txt','colors.txt','timecheck.txt']:
        q=past/'处理日志'/f
        if q.is_file():shutil.copyfile(q,logs/('原配准_'+f))
    for f in ['exif','develop','bayerwork','base','geometry','measure','motion','refinesky','terrain','continuum','skyline','highlight','master','layers16','alternate']:
        q=Path('archive-test/work/log',f+'.txt')
        s=q.read_text().replace(str(Path.cwd()/'archive-test'),'原片复现').replace(str(Path.cwd().parent),'1214(2.0)')
        (logs/('复算_'+f+'.txt')).write_text(s)
def bundle():
    zf=ROOT/'08_提取与复现工程.zip'
    with zipfile.ZipFile(zf,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
        def put(f,k):
            if f.is_symlink() or not f.is_file() or '.ipynb_checkpoints' in f.parts:return
            packed=f.suffix.lower() in ('.jpg','.png','.zip','.tif','.pdf','.npz')
            z.write(f,k,compress_type=zipfile.ZIP_STORED if packed else zipfile.ZIP_DEFLATED)
        for f in sorted(Path('shipping/复现工程').rglob('*')):put(f,f.relative_to(Path('shipping')).as_posix())
        for p in [CUTS,LOG]:
            for f in sorted(p.rglob('*')):put(f,f.relative_to(ROOT).as_posix())
        for f in [ROOT/'00_成片说明.md',ROOT/'00_版本与定位对照.html',PLUS/'choose.py',PLUS/'选择建议.txt']:put(f,f.relative_to(ROOT).as_posix())
    with zipfile.ZipFile(zf) as z:
        names=z.namelist()
        assert all('..' not in Path(i).parts for i in names)
        assert len(names)==len(set(names)) and z.testzip() is None
        assert '复现工程/rebuild.py' in names and '05_流星提取/03_浮点提取与蒙版.zip' in names
        assert len([f for f in names if f.endswith('.tif')])==52
        assert z.read('复现工程/rebuild.py')==Path('package-check/work/../..','shipping/复现工程/rebuild.py').read_bytes()
        for f in Path('shipping/复现工程/src').glob('*.py'):
            assert z.read('复现工程/src/'+f.name)==f.read_bytes()==Path('package-check/work/src',f.name).read_bytes()
        print('ZIP passed',len(names),zf.stat().st_size)
def checks():
    dest=ROOT/'SHA256SUMS.txt'
    a=[f for f in sorted(ROOT.rglob('*')) if f.is_file() and f!=dest and not any(p.startswith('.') for p in f.relative_to(ROOT).parts)]
    assert all(not f.name.startswith('.') and not f.is_symlink() for f in a)
    dest.write_text(''.join(sha(f)+'  '+f.relative_to(ROOT).as_posix()+'\n' for f in a))
    # Markdown destinations are relative to the original working tree.
    for p in ROOT.rglob('*.md'):
        for q in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if not q.startswith(('https:','http:')):assert (p.parent/q).exists(),(p,q)
    for p in ROOT.rglob('*.json'):json.loads(p.read_text(encoding='utf8'))
    print('Entries',len(a),'bytes',sum(f.stat().st_size for f in a))
if __name__=='__main__':
    verified()
    bundle()
    checks()

