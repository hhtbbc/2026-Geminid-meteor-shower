"""Audit precisely the archive that ships, not an earlier staging copy."""
from pathlib import Path
import os,zipfile,hashlib,shutil,subprocess,sys,re
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def review(work):
    out=Path(os.environ['OUT']).resolve()
    arc=out/'08_提取与复现工程.zip'
    work.mkdir()
    root=work/'delivered'
    with zipfile.ZipFile(arc) as z:
        assert not any((Path(k).is_absolute() or '..' in Path(k).parts) for k in z.namelist())
        assert z.testzip() is None
        z.extractall(root)
    lines=(root/'内部文件校验值.txt').read_text().splitlines()
    assert len(lines)==len(list(l for l in root.rglob('*') if l.is_file()))-2
    for line in lines:
        digest,name=line.split('  ',1)
        assert sha(root/name)==digest
    print('Files checked',len(lines))
    for path in root.rglob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text()):
            if target.startswith("https://"):continue
            q=(path.parent/target).resolve()
            if not q.exists():
                ref=q.relative_to(root)
                assert ((ref.suffix.lower() in ['.tif','.psd','.jpg'] and (out/ref).exists()) or str(ref) in [arc.name,'SHA256SUMS.txt']),(path,target)
    env=dict(os.environ)
    env['PYTHONPATH']=os.pathsep.join(p for p in env['PYTHONPATH'].split(os.pathsep) if Path(p).resolve()!=Path('src').resolve())
    subprocess.run([sys.executable,str(root/'复现工程/reproduce.py'),'--geometry-only','--out',str(work/'from-archive')],check=True,env=env)
    restored=work/'from-archive/work/cache/checked.json'
    assert sha(restored)==sha(out/'06_配准与记录/参数与坐标/checked.json')
    print('Archive solve matches',sha(restored))
    checks=(out/'SHA256SUMS.txt').read_text().splitlines()
    assert len(checks)==len(list(p for p in out.rglob('*') if p.is_file()))-1
    assert all(sha(out/p)==d for d,p in [l.split('  ',1) for l in checks])
    print('Archive file hash',sha(arc),'outer case matched',len(checks))
if __name__=='__main__':review(Path(sys.argv[1]).resolve())

