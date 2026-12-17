from pathlib import Path
import zipfile,hashlib,shutil,re
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
base=Path('../1214.zip')
print(base,sha(base))
with zipfile.ZipFile(base) as z:
    names=z.namelist()
    assert len(names)==len(set(names))==35 and 'DSC08845.ARW' in names
    for f in sorted(names):
        assert f=='DSC08845.ARW' or re.fullmatch(r'C5A0\d{4}\.ARW',f)
        p=Path('raw')/f
        assert z.getinfo(f).file_size<100000000
        with z.open(f) as a,p.open('xb') as b:shutil.copyfileobj(a,b,length=1024**2)
        assert p.stat().st_size==z.getinfo(f).file_size
        print(p.name,p.stat().st_size,format(z.getinfo(f).CRC,'08x'),sha(p))
