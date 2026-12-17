"""End-to-end geometry, frame, image and archive QA, including an independent refit."""
from metrics import *
import csv,zipfile,sys,base64,re
from pathlib import Path
from PIL import Image
from buildkit import KIT
sys.path.insert(0,'review-tools/pdf-read')
import pypdf
ARCHIVE=ROOT/'08_提取与复现工程.zip'
MANIFEST=ROOT/'SHA256SUMS.txt'
def close_enough(a,b):
    assert type(a)==type(b),(type(a),type(b))
    if isinstance(a,dict):
        assert set(a)==set(b)
        return max([close_enough(a[k],b[k]) for k in a]+[0])
    if isinstance(a,list):
        assert len(a)==len(b)
        return max([close_enough(x,y) for x,y in zip(a,b)]+[0])
    if isinstance(a,(int,float)):return abs(a-b)
    assert a==b
    return 0
def readat(p):return json.loads(p.read_text(encoding='utf-8'))
def compare(f,refit=False,extract_only=False):
    ck=Path(f)/'work'/'cache'
    rec=readjs('audit-records')
    old=readat(ck/'audit-records.json')
    maxerr=max(np.max(abs(np.asarray(old[i]['icrs_deg'])-rec[i]['icrs_deg'])) for i in rec)
    assert maxerr<1.e-10
    assert all(old[i][k]==rec[i][k] for i in rec for k in rec[i] if k!='icrs_deg')
    for k in ['checked','plates','projection-test','exif']:
        assert sha(Path('cache')/(k+'.json'))==sha(ck/(k+'.json')),k
    if refit:
        assert readjs('seeds')==readat(ck/'redetected-seeds.json')
        assert readjs('seed')==readat(ck/'seed.json')
        for k in K+[B]:
            for name in ['mix','pts','grid']:
                assert np.array_equal(np.load(Path('cache')/(name+k+'.npy')),np.load(ck/(name+k+'.npy'))),name+k
    errors={}
    for name in ['angles','nearfield','audit-records','audit-report','multichannel','projection-test','checked','clip-samples','end-contrast','psfmatch']:
        errors[name]=close_enough(readjs(name),readat(ck/(name+'.json')))
    assert max(errors.values())<1.e-9,errors
    count=0;arrays=0
    for key in ['photos','trace','cut','mapped']+([] if extract_only else ['psd']):
        for i in (EVENTS if key in ['photos','trace','cut'] else INUSE):
            n=key+i+'.npz'
            with np.load(Path('cache',n),allow_pickle=False) as one,np.load(ck/n,allow_pickle=False) as two:
                assert set(one.files)==set(two.files)
                for j in one.files:
                    assert one[j].dtype==two[j].dtype and np.array_equal(one[j],two[j]),(f,n,j)
                    arrays+=1
            count+=1
    assert count==(114 if extract_only else 120)
    res=dict(refit=refit,redetected_seed_count=62 if refit else None,through_extraction_only=extract_only,calibration_and_plates_identical=True,ICRS_max_abs_diff_deg=float(maxerr),observed_xy_differences=0,reproduced_npz_files_with_identical_arrays=count,arrays_in_npz=arrays,max_abs_roundoff_by_record=errors)
    if not extract_only:
        other=Path(f)/'成片输出'
        copies=[MAIN,ADOBE,JPG,LAYERS,*sorted((ROOT/'07_精修备选').glob('*.tif'))]
        out={}
        for fn in copies:
            b=other/fn.relative_to(ROOT)
            out[fn.name]=sha(b)
            assert out[fn.name]==sha(fn),(b,fn)
        assert len(out)==6
        res['six_files_byte_identical_sha256']=out
        assert all(sha(p)==sha(other/p.relative_to(ROOT)) for p in CUTS.rglob('*.tif'))
        res['byte_identical_cuts']=42
        if refit:
            for name in ['measured-output.json','mask-position.json']:
                assert close_enough(readat(LOG/'参数与坐标'/name),readat(other/'06_配准与记录'/'参数与坐标'/name))<1e-8
            def image_equiv(a,b):
                with Image.open(a) as first,Image.open(b) as second:
                    return np.array_equal(np.asarray(first),np.asarray(second))
            for p in (LOG/'排查对照').glob('*.jpg'):
                assert image_equiv(p,other/p.relative_to(ROOT)),p.name
            assert image_equiv(LOG/'06_流星落点索引.jpg',other/'06_配准与记录'/'06_流星落点索引.jpg')
    print(f,'npz files',count,'compared named arrays',arrays,'max ICRS rounding',maxerr,'passed')
    return res
def gallery(rec):
    pdf=LOG/'07_影像核验册.pdf'
    reader=pypdf.PdfReader(pdf,strict=True)
    assert len(reader.pages)==7
    pages=[p.extract_text() for p in reader.pages]
    assert all(i in pages[1] for i in INUSE) and all(i in pages[4]+pages[5] for i in EVENTS if i not in INUSE)
    ims=[]
    for p in reader.pages:
        imgs=list(p.images)
        for o in imgs:o.image.load()
        ims.append(len(imgs))
    assert ims==[1,1,9,9,30,30,4]
    js=Path(ROOT,'00_验收与对照.html').read_text()
    d=json.loads(js.split('<script type="application/json" id="source">')[1].split('</script>')[0])
    assert set(d['details'])==set(rec) and set(d['shots'])==set(K)
    nimg=0
    for s in re.findall(r'data:image/jpeg;base64,([0-9A-Za-z+/=]+)',js):
        with Image.open(io.BytesIO(base64.b64decode(s))) as im:im.load()
        nimg+=1
    assert nimg==114
    assert set(d['labels'])==set(INUSE)
    assert not re.findall(r'src="https?://',js)
    for name in re.findall(r'href="([^"]+)"',js):
        assert name.startswith(('#','https://')) or (ROOT/name).exists(),name
    assert 'OK 36 events' in Path('log/checkhtml.txt').read_text()
    jpegcount=0
    for p in ROOT.rglob('*.jpg'):
        with Image.open(p) as im:im.load()
        jpegcount+=1
    print('PDF and offline gallery decoded',ims,nimg,jpegcount)
    return dict(HTML_embedded_jpegs=nimg,PDF_page_image_counts=ims,JPEG_files_decoded=jpegcount)
def tables(rec):
    rowstats={}
    for p in [*LOG.glob('*.csv'),CUTS/'裁片坐标.csv']:
        rows=list(csv.reader(p.open('r',encoding='utf-8-sig')))
        n={'01':35,'02':36,'03':35,'04':5181,'05':34}.get(p.name[:2],42)
        assert len(rows)-1==n and all(len(z)==len(rows[0]) for z in rows),p
        rowstats[p.name]=len(rows)-1
        if p.name.startswith('02'):
            for z in rows[1:]:
                assert rec[z[0]]['src']==z[1] and rec[z[0]]['show']==(z[3]=='是')
                assert round(rec[z[0]]['angle_deg'],3)==float(z[7])
        if p.name.startswith('04'):
            assert sum(int(r[-2]) for r in rows[1:])==1092
            assert len(set(r[1] for r in rows[1:] if r[-2]=='1'))==79
        if p.name=='裁片坐标.csv':
            for z in rows[1:]:
                path=CUTS/z[-1]
                assert path.is_file()
                with tf.TiffFile(path) as t:
                    assert t.pages[0].shape==(int(z[7]),int(z[6]),4)
                    assert t.asarray().dtype==np.uint16
                    assert t.pages[0].tags[34675].value==ROMM
    assert len(rowstats)==6
    return rowstats
def qa(full=True):
    rec=readjs('audit-records')
    params=LOG/'参数与坐标';logs=LOG/'处理日志'
    for j in ['master','variants','subset','checkhtml','print','stable-render','refit-audit','regenerated','single-replay','comparisons','profileaudit','detect','focus','refinesky','grade','register','records']+(['package-replay'] if full else []):
        name=j+'.txt'
        txt=Path('log',name).read_text()
        if not txt.strip(): continue
        dst=logs/name
        dst.write_text(txt,encoding='utf8')
    for f in ['extract','spans','geometry','timecheck','photometry']:
        shutil.copyfile('confirm-refit/work/log/'+f+'.txt',logs/(f+'.txt'))
    shutil.copyfile('cache/regenerated.json',params/'regenerated.json')
    assert sha('cache/checked.json')==sha('test-plates/work/cache/checked.json')
    assert len(rec)==36 and len([i for i in rec if rec[i]['show']])==6
    assert set(i[:4] for i in rec if not rec[i]['candidate'])==set(K)
    assert {i for i in rec if rec[i]['visible_fraction']==0}==set(EVENTS)-set(INUSE)
    assert {i for i in rec if rec[i]['visible_fraction']==1}=={'9783','9873','9955'}
    assert rec['9955']['span']==[-80,83]
    c=[cv.connectedComponents(((mdata(i)['rgb']@REC709)>.005*(mdata(i)['rgb']@REC709).max()).astype(np.uint8))[0]-1 for i in INUSE]
    assert c==[1]*6
    q=readjs('master')
    assert q['nonzero_pixels']==q['sum_individual']==143398
    r=readjs('regenerated')
    assert len(r)==15 and not any(x['nonidentical'] for x in r.values())
    if full:
        assert (KIT/'复现说明.md').exists()
        assert '再验完成' in Path('log/package-replay.txt').read_text()
        assert all(sha(p)==sha(Path('last-proof/work/src',p.name)) for p in (KIT/'src').glob('*.py'))
        assert sha(KIT/'reproduce.py')==sha('src/reproduce.py')
    report=gallery(rec)
    rows=tables(rec)
    filelog=readat(LOG/'文件验收.json')
    alt=readat(LOG/'备选文件验收.json')
    ext=readat(LOG/'裁片验收.json')
    for k in ['primary','secondary','jpeg','layers']:
        f=ROOT/filelog[k]['filename']
        assert sha(f)==filelog[k]['sha256'] and f.stat().st_size==filelog[k]['bytes']
    for k in ['only_background','complete_trails']:
        f=ROOT/'07_精修备选'/alt[k]['filename']
        assert sha(f)==alt[k]['sha256'] and f.stat().st_size==alt[k]['bytes']
    with tf.TiffFile('history/three-stable.tif') as t:
        assert np.array_equal(t.asarray(maxworkers=2),imarr('three16'))
        assert t.pages[0].tags[34675].value==ROMM
    assert len(ext['RGBA_16bit_ProPhoto_verified'])==42 and ext['arrays']==120
    for item in ext['RGBA_16bit_ProPhoto_verified']:assert sha(ROOT/item['file'])==item['sha256']
    zfile=CUTS/'03_浮点提取与蒙版.zip'
    assert sha(zfile)==ext['zip_sha256']
    with zipfile.ZipFile(zfile) as z:
        assert z.testzip() is None
        assert len(z.namelist())==120
        for name in z.namelist():
            assert hashlib.sha256(z.read(name)).hexdigest()==sha(Path('cache',name)),name
    assert len(list(ROOT.rglob('*.tif')))==46
    for j in ROOT.rglob('*.json'):readat(j)
    print('Output files, subset and CSV verified')
    memo={}
    memo['refit_from_original_zip']=compare('confirm-refit',True,True)
    memo['reused_calibration']=compare('reproduce-single')
    if full:memo['full_from_raw_with_refit']=compare('last-proof',True)
    print('Geometry / array / mask comparison: passed')
    val=dict(original_count=35,fish_count=34,base='DSC08845.ARW',retained=36,offframe=30,incorporated=INUSE,other_screened_windows=34,calibration_check_sha256=sha('cache/checked.json'),replay=memo,nonzero_mask_components=c,files=report,csv_record_counts=rows,PSD_and_TIFFs_verified=True,number_of_transparent_crop_tiffs=42,checked_float_archives=120,three_layer_export_identical_pixels=True,master_reconstruction_identical_buffers=len(r),mobile_import_requested=False,phone_connected=False)
    if full:dump(LOG/'交付与复现核验.json',val)
    for n in ['master.json','raw-development.json','nearfield.json','clip-samples.json','end-contrast.json','measured-output.json','mask-position.json','regenerated.json']:
        assert (params/n).exists()
    return val
def release():
    tmp=ROOT/('.partial-'+ARCHIVE.name)
    # No RAW file, oversized flattened copy or unlicensed calibration file is bundled.
    files=[]
    for p in sorted(KIT.rglob('*')):
        if p.is_file() and '__pycache__' not in str(p):files.append((p,p.relative_to(KIT.parent).as_posix()))
    for p in sorted(ROOT.rglob('*')):
        if not p.is_file() or p.name.startswith('.'):continue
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
        msg='本包提供影像对照、提取裁片、测量数据与复现脚本。\\n请打开 00_验收与对照.html 或 06_配准与记录/07_影像核验册.pdf 查看。\\n主版、Adobe RGB 兼容版、全幅 JPEG、PSD、两份备选大图以及原始 1214.zip 分别保存。\\n要使用大图链接或 choose.py，请将合集解到含 01 至 04、07 完整大图的成片文件夹副本。包内文件可用内部文件校验值.txt 比对。完整文件集合的 SHA256SUMS.txt 与合集本身也在上级成片目录单独存放。\\n脚本入口和依赖见 复现工程/复现说明.md。\\n'.replace('\\n','\n')
        z.writestr('请先阅读.txt',msg.encode('utf-8-sig'))
    with zipfile.ZipFile(tmp) as z:
        assert z.testzip() is None
        assert len(z.namelist())==len(files)+2
        for p,name in files:assert hashlib.sha256(z.read(name)).hexdigest()==sha(p),str(p)
    tmp.replace(ARCHIVE)
    print('Archive',ARCHIVE.stat().st_size,'bytes',len(files)+2,'entries')
    contents=dict(((ROOT/f.relative_to(KIT.parent)).resolve(),f) for f in KIT.rglob('*.md'))
    for f in ROOT.rglob('*.md'):contents[f.resolve()]=f
    for route,p in contents.items():
        for target in re.findall(r'\]\(([^)]+)\)',p.read_text()):
            if target.startswith('http'):continue
            dest=(route.parent/target).resolve()
            if dest==MANIFEST.resolve():continue
            assert dest.exists(),(p,target)
    allfiles=[p for p in sorted(ROOT.rglob('*')) if p.is_file() and p!=MANIFEST]
    assert not any(p.name.startswith('.') for p in allfiles)
    MANIFEST.write_text(''.join(f'{sha(p)}  {p.relative_to(ROOT).as_posix()}\n' for p in allfiles),encoding='utf-8')
    print('Files',len(allfiles)+1,'bytes',sum(p.stat().st_size for p in allfiles)+MANIFEST.stat().st_size)
    print('Confirmed Markdown hyperlinks and hashes')
if __name__=='__main__':
    if '--preflight' in sys.argv:qa(False)
    elif '--archive-only' in sys.argv:release()
    else:qa();release()
