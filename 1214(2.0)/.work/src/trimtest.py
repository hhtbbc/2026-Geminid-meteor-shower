"""Remove only duplicate bytes in *this run's* isolated test trees. Never follow raw symlinks for deletion."""
from pathlib import Path
import hashlib,os,json
cwd=Path.cwd()
assert cwd.name=='.work' and cwd.parent.name=='1214(2.0)'
assert (cwd/'log/new-checked.txt').read_text().strip()=='PASS'
out=cwd.parent/'成片输出'
assert (out/'06_构图与记录/复现核验.json').is_file()
prev=cwd.parent.parent/'1214'
assert prev.is_dir()
def sha(f):
    with f.open('rb') as z:return hashlib.file_digest(z,'sha256').hexdigest()
oldhash={}
def known(p):
    key=(str(p),p.stat().st_size)
    if key not in oldhash:oldhash[key]=sha(p)
    return oldhash[key]
folders=['archive-test','review-rebuild','review-project','package-check']
total=0
records={}
for folder in folders:
    p=cwd/folder
    assert p.resolve()==p and not p.is_symlink()
    assert (p/'1214.zip').is_symlink() and (p/'1214.zip').samefile(prev/'1214.zip')
    record={}
    # Preserve all logs, plus every report and any non-identical files.
    for sub,sources in [('work/raw',[prev/'.work/raw']),('work/cache',[cwd/'cache',prev/'.work/cache',cwd/'seed']),('work/inspect',[cwd/'inspect',prev/'.work/inspect']),('成片输出',[out]),('参考与定位',[cwd.parent/'参考与定位'])]:
        q=p/sub
        assert q.resolve()==q and not q.is_symlink()
        for f in q.rglob('*'):
            if not f.is_file() or f.is_symlink():continue
            assert f.parent.resolve()==f.parent and cwd/folder in f.parents
            if f.stat().st_size<100000:continue
            rel=f.relative_to(q)
            candidates=[r/rel for r in sources]
            if sub=='work/inspect' and f.name=='8845ex.jpg':candidates.append(cwd/'seed/8845ex.jpg')
            for t in candidates:
                if not t.is_file() or t.stat().st_size!=f.stat().st_size:continue
                assert p not in t.resolve().parents and t!=f
                if known(t)!=sha(f):continue
                length=f.stat().st_size;record[f.relative_to(p).as_posix()]={'bytes':length,'sha256':known(t),'match':str(t.relative_to(cwd.parent.parent))}
                f.unlink()
                total+=length;break
    print(folder,'identical temporary duplicates',len(record),'cumulative bytes',total)
    records[folder]=record
Path('log/identical-test-copies.json').write_text(json.dumps(records,ensure_ascii=False))
print('reclaimed',total)

