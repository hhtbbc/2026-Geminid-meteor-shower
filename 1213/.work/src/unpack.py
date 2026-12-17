from pathlib import Path
import zipfile,hashlib,shutil
base=Path('../1213.zip')
print(base,hashlib.file_digest(base.open('rb'),'sha256').hexdigest())
wanted="8235 8246 8248 8385 8415 8542 8543 8575 8619 8636 8778 8953 9009 9022 9067 9073 9131 9153 9173 9192 9204 9207 9222".split()
with zipfile.ZipFile(base) as z:
    expect=['C5A0'+i+'.ARW' for i in wanted]+['DSC08796.ARW']
    assert sorted(z.namelist())==sorted(expect)
    for f in expect:
        p=Path('raw')/f
        with z.open(f) as a,p.open('xb') as b:
            shutil.copyfileobj(a,b,length=1024**2)
        assert p.stat().st_size==z.getinfo(f).file_size
        print(p.name,p.stat().st_size,format(z.getinfo(f).CRC,'08x'),hashlib.file_digest(p.open('rb'),'sha256').hexdigest())
