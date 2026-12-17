"""Keep the principal 1214 cache, RAW, outputs, scripts, reviews and history intact.
Only auxiliary copies made by the runs listed here are eligible. No link to
the masters is left startable as an output. Save reversible per-file deltas
for the large, very similar .npy comparison buffers and retain exact hashes.
"""
import hashlib,os,io,sys,zlib,struct,json
from pathlib import Path as P
import numpy as np
WORK=P(__file__).resolve().parent.parent
OUT=WORK.parent/'成片输出'
TESTS='test-render confirm-final confirm-refit reproduce-single last-proof'.split()
def digest(f):
    with f.open('rb') as g:return hashlib.file_digest(g,'sha256').hexdigest()
def items(name):
    for d,ref in [('work/cache',WORK/'cache'),('work/raw',WORK/'raw'),('成片输出',OUT),('work/inspect',WORK/'inspect')]:
        path=WORK/name/d
        for f in sorted(path.rglob('*')):
            rel=f.relative_to(path)
            g=ref/rel
            if f.is_file() and f.stat().st_size>=1024*1024 and g.is_file():
                yield f,g
    yield WORK/name/'1214.zip',WORK.parent/'1214.zip'
def compare(f,g):
    if not f.is_file() or f.is_symlink() or f.stat().st_size!=g.stat().st_size:return
    m=f.stat()
    if m.st_ino==g.stat().st_ino and m.st_dev==g.stat().st_dev:
        return dict(sha=digest(g),mode='identical')
    if f.suffix!='.npy':
        if digest(f)==digest(g):return dict(sha=digest(g),mode='identical')
        return
    a=hashlib.sha256();b=hashlib.sha256();r=hashlib.sha256()
    buf=io.BytesIO()
    with f.open('rb') as orig,g.open('rb') as ref:
        while v:=orig.read(4*1024**2):
            q=ref.read(len(v))
            a.update(v);b.update(q)
            if v==q:r.update(q);buf.write(struct.pack('<I',0));continue
            mask=np.bitwise_xor(np.frombuffer(v,'u1'),np.frombuffer(q,'u1'))
            if np.count_nonzero(mask)>len(v)//4:return
            diff=zlib.compress(mask.tobytes(),3)
            tmp=np.bitwise_xor(np.frombuffer(q,'u1'),np.frombuffer(zlib.decompress(diff),'u1'))
            assert tmp.tobytes()==v;r.update(tmp.tobytes())
            buf.write(struct.pack('<I',len(diff)));buf.write(diff)
    assert a.digest()==r.digest()
    if a.digest()==b.digest():return dict(sha=a.hexdigest(),mode='identical')
    dst=f.with_name(f.name+'.check-xor')
    if dst.exists():assert dst.read_bytes()==buf.getvalue()
    else:
        with dst.open('xb') as x:x.write(buf.getvalue())
    assert dst.read_bytes()==buf.getvalue()
    return dict(sha=a.hexdigest(),mode='sparse-check',source_sha=b.hexdigest(),diff_sha=digest(dst))
def save():
    assert WORK.name=='.work' and WORK.parent.name=='1214'
    assert len((WORK/'log/checksums.txt').read_text().splitlines())==170
    assert 'outer case matched 170' in (WORK/'log/packedcheck.txt').read_text()
    for n in TESTS:
        p=WORK/n
        index=p/'verification-copies.json'
        if index.exists():continue
        assert p.is_dir() and not p.is_symlink()
        record={}
        for f,g in items(n):
            if not f.is_file():continue
            assert f.parent.resolve().is_relative_to(p.resolve()) and g.resolve()!=f.resolve()
            stat=f.stat()
            # The official 1214 zip and decoded raw files are always reference data only.
            if f.suffix.lower() in ('.zip','.arw') and f.stat().st_ino==g.stat().st_ino:
                key=g.relative_to(WORK.parent).as_posix()
                row={'mode':'identical','sha':originals[key]}
            else:row=compare(f,g)
            if not row:continue
            record[f.relative_to(p).as_posix()]=dict(row,reference=g.relative_to(WORK.parent).as_posix(),bytes=stat.st_size,mtime_ns=stat.st_mtime_ns,ino=stat.st_ino)
        with index.open('x') as z:json.dump(record,z,ensure_ascii=False,indent=2)
        assert json.loads(index.read_text())==record
        touched=0
        for rel,row in record.items():
            f=p/rel
            g=WORK.parent/row['reference']
            assert f.is_file() and not f.is_symlink() and g.exists() and g.stat().st_size==row['bytes']
            assert f.stat().st_ino==row['ino'] and f.stat().st_mtime_ns==row['mtime_ns']
            if f.stat().st_nlink==1:touched+=row['bytes']
            f.unlink()
        print(n,len(record),'files archived by reference and checked difference',round(touched/(1024**3),2),'GiB freed',flush=True)
def restore(n,where=None):
    assert n in TESTS
    p=WORK/n
    table=json.loads((p/'verification-copies.json').read_text())
    if where:where.mkdir(exist_ok=False,parents=True)
    for path,row in table.items():
        g=WORK.parent/row['reference']
        assert g.resolve().is_relative_to(WORK.parent.resolve())
        assert (p/path).resolve().is_relative_to(p.resolve())
        dest=where/path if where else None
        if dest:dest.parent.mkdir(exist_ok=True,parents=True)
        delta=row['mode']=='sparse-check'
        if delta:
            di=p/(path+'.check-xor')
            assert digest(di)==row['diff_sha']
            diff=io.BytesIO(di.read_bytes())
        h=hashlib.sha256()
        z=dest.open('xb') if where else None
        try:
            with g.open('rb') as ref:
                while q:=ref.read(4*1024**2):
                    if delta:
                        l=struct.unpack('<I',diff.read(4))[0]
                        if l:q=np.bitwise_xor(np.frombuffer(q,'u1'),np.frombuffer(zlib.decompress(diff.read(l)),'u1')).tobytes()
                    h.update(q)
                    if z:z.write(q)
            assert h.hexdigest()==row['sha'],path
        finally:
            if z:z.close()
    print(n,'reconstructed and compared',len(table),'files',flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['--archive-redundant-checks']:
        inputs=json.loads((OUT/'06_配准与记录/文件验收.json').read_text())['inputs']
        originals={'.work/raw/'+r['filename']:r['sha256'] for r in inputs['raw']}
        originals['1214.zip']=inputs['archive']['sha256']
        for name,hash0 in originals.items():assert digest(WORK.parent/name)==hash0
        save()
    elif sys.argv[1:]==['--verify']:
        for n in TESTS:restore(n)
    elif len(sys.argv)==3:restore(sys.argv[1],P(sys.argv[2]).resolve())
    else:raise SystemExit('Use --verify or NAME NEW_OUTPUT_DIRECTORY')

