"""Final independent content, gallery, data-link and archive audit."""
from metrics import *
import csv,zipfile,sys,base64,re
from pathlib import Path
from PIL import Image
from buildkit import KIT
sys.path.insert(0,'review-tools/pdf-read')
import pypdf
ARCHIVE=ROOT/'08_提取与复现工程.zip'
MANIFEST=ROOT/'SHA256SUMS.txt'
def qa():
    rec=readjs('audit-records')
    # The split measurement of 9204b was refined after the initial diagnostic.
    params=LOG/'参数与坐标'
    logs=LOG/'处理日志'
    for j in ['tip-review.json']:shutil.copyfile('cache/'+j,params/j)
    for j in ['master','variants','subset','checkhtml','print']:
        shutil.copyfile('log/'+j+'.txt',logs/(j+'.txt'))
    shutil.copyfile('test-recipe-check/work/log/extract.txt',logs/'extract.txt')
    old=json.loads(Path('test-recipe-check/work/cache/audit-records.json').read_text())
    maxerr=max(np.max(abs(np.asarray(old[i]['icrs_deg'])-rec[i]['icrs_deg'])) for i in rec)
    assert maxerr<1.e-10
    assert all(old[i][k]==rec[i][k] for i in rec for k in rec[i] if k!='icrs_deg')
    assert sha('cache/checked.json')==sha('test-recipe-01/work/cache/checked.json')
    count=0
    for key in ['photos','trace','mapped','cut']:
        for p in Path('cache').glob(key+'*.npz'):
            q=Path('test-recipe-check/work/cache',p.name)
            with np.load(p) as one,np.load(q) as two:
                assert set(one.files)==set(two.files)
                assert all(np.array_equal(one[j],two[j]) for j in one.files)
            count+=1
    assert count==107
    q=readjs('master')
    assert q['nonzero_pixels']==128036
    assert len(rec)==28 and len([i for i in rec if rec[i]['show']])==13
    assert set(i[:4] for i in rec if not rec[i]['candidate'])==set(K)
    assert {i for i in rec if rec[i]['visible_fraction']==0}==set(EVENTS)-set(INUSE)
    assert abs(rec['9204b']['angle_deg']-2.82784327)<1.e-6
    c=[cv.connectedComponents(((mdata(i)['rgb']@REC709)>.005*(mdata(i)['rgb']@REC709).max()).astype(np.uint8))[0]-1 for i in INUSE]
    assert c==[1]*13
    print('Geometry / array / mask comparison: passed')
    pdf=LOG/'07_影像核验册.pdf'
    reader=pypdf.PdfReader(pdf,strict=True)
    assert len(reader.pages)==6
    pages=[p.extract_text() for p in reader.pages]
    assert all(i in pages[1] for i in INUSE) and all(i in pages[4] for i in EVENTS if i not in INUSE)
    assert all(i in pages[5] for i in WEAK)
    ims=[]
    for p in reader.pages:
        imgs=list(p.images)
        for o in imgs:o.image.load()
        ims.append(len(imgs))
    assert ims==[1,1,21,18,24,10]
    js=Path(ROOT,'00_验收与对照.html').read_text()
    d=json.loads(js.split('<script type="application/json" id="source">')[1].split('</script>')[0])
    assert set(d['details'])==set(rec)
    nimg=0
    for s in re.findall(r'data:image/jpeg;base64,([0-9A-Za-z+/=]+)',js):
        with Image.open(io.BytesIO(base64.b64decode(s))) as im:im.load()
        nimg+=1
    assert nimg==94
    assert set(d['labels'])==set(INUSE)
    print('PDF and offline gallery decoded',ims,nimg)
    for p in [*LOG.glob('*.csv'),CUTS/'裁片坐标.csv']:
        rows=list(csv.reader(p.open('r',encoding='utf-8-sig')))
        n={'01':24,'02':28,'03':24,'04':17369,'05':7}.get(p.name[:2],44)
        assert len(rows)-1==n and all(len(z)==len(rows[0]) for z in rows),p
        if p.name.startswith('02'):
            for z in rows[1:]:
                assert rec[z[0]]['src']==z[1] and rec[z[0]]['show']==(z[3]=='是')
                assert round(rec[z[0]]['angle_deg'],3)==float(z[7])
        if p.name=='裁片坐标.csv':
            for z in rows[1:]:
                path=CUTS/z[-1]
                assert path.is_file()
                with tf.TiffFile(path) as t:assert t.pages[0].shape[:2]==(int(z[7]),int(z[6]))
    filelog=json.loads((LOG/'文件验收.json').read_text())
    alt=json.loads((LOG/'备选文件验收.json').read_text())
    ext=json.loads((LOG/'裁片验收.json').read_text())
    for k in ['primary','secondary','jpeg','layers']:
        f=ROOT/filelog[k]['filename']
        assert sha(f)==filelog[k]['sha256'] and f.stat().st_size==filelog[k]['bytes']
    for k in ['only_background','direction_compatible']:
        f=ROOT/'07_精修备选'/alt[k]['filename']
        assert sha(f)==alt[k]['sha256'] and f.stat().st_size==alt[k]['bytes']
    assert len(ext['RGBA_16bit_ProPhoto_verified'])==44
    for item in ext['RGBA_16bit_ProPhoto_verified']:assert sha(ROOT/item['file'])==item['sha256']
    assert sha(CUTS/'03_浮点提取与蒙版.zip')==ext['zip_sha256']
    assert len(list(ROOT.rglob('*.tif')))==48
    for j in ROOT.rglob('*.json'):json.loads(j.read_text())
    print('Output files and CSV: passed')
    for n in ['01','02','03','04','05']:
        assert len(list(LOG.glob(n+'*.csv')))==1
    val=dict(calibration_check_sha256=sha('cache/checked.json'),reproduced_npz_files_with_identical_arrays=count,ICRS_max_abs_diff_deg=float(maxerr),observed_xy_differences=0,nonzero_mask_components=c,HTML_embedded_jpegs=nimg,PDF_page_image_counts=ims,PSD_and_TIFFs_verified=True,number_of_transparent_crop_tiffs=44,mobile_import_requested=False)
    dump(LOG/'交付与复现核验.json',val)
    # Isolate original-file metadata from portable script fixtures.
    for n in ['master.json','raw-development.json','tip-review.json']:
        assert (params/n).exists()
def release():
    tmp=ROOT/('.partial-'+ARCHIVE.name)
    # No RAW file, oversized flattened copy or unlicensed calibration file is bundled.
    files=[]
    for p in sorted(KIT.rglob('*')):
        if p.is_file() and '__pycache__' not in str(p):files.append((p,p.relative_to(KIT.parent).as_posix()))
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or str(p).startswith(str(ROOT/'.')) and p.name.startswith('.'):continue
        rel=p.relative_to(ROOT)
        if rel.parts[0][:2] in ('05','06') or (rel.parts[0][:2]=='07' and p.suffix!='.tif') or p.name.startswith('00_'):
            files.append((p,rel.as_posix()))
    assert not any(p.suffix.lower() in ['.arw','.lcp','.psd'] for p,name in files)
    assert len(set(name for p,name in files))==len(files)
    with zipfile.ZipFile(tmp,'w') as z:
        for p,name in files:
            method=zipfile.ZIP_STORED if p.suffix in ('.npz','.jpg','.zip','.tif','.pdf') else zipfile.ZIP_DEFLATED
            z.write(p,name,compress_type=method)
        body=''.join(f'{sha(p)}  {name}\n' for p,name in files)
        z.writestr('内部文件校验值.txt',body,compress_type=zipfile.ZIP_DEFLATED)
        msg='本包提供影像对照、提取裁片、测量数据与复现脚本。\\n请打开 00_验收与对照.html 或 06_配准与记录/07_影像核验册.pdf 查看。\\n主版、Adobe RGB 兼容版、全幅 JPEG、PSD、两份备选大图以及原始 1213.zip 分别保存。\\n要使用大图链接或 choose.py，请将合集解到含 01 至 04、07 完整大图的成片文件夹副本。\\n脚本入口和依赖见 复现工程/复现说明.md。\\n'.replace('\\n','\n')
        z.writestr('请先阅读.txt',msg.encode('utf-8-sig'))
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)+2
        for p,name in files:assert hashlib.sha256(z.read(name)).hexdigest()==sha(p),str(p)
    tmp.replace(ARCHIVE)
    print('Archive',ARCHIVE.stat().st_size,'bytes',len(files)+2,'entries')
    for p in ROOT.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if target.startswith('http'):continue
            assert (p.parent/target).exists(),(p,target)
    allfiles=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and p!=MANIFEST]
    assert not any(p.name.startswith('.') for p in allfiles)
    MANIFEST.write_text(''.join(f'{sha(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in allfiles),encoding='utf-8')
    print('Files',len(allfiles)+1,'bytes',sum(p.stat().st_size for p in allfiles)+MANIFEST.stat().st_size)
    print('Confirmed Markdown hyperlinks and hashes')
if __name__=='__main__':qa();release()
