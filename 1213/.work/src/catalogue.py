import concurrent.futures as cf,subprocess,sys,hashlib,json
from pathlib import Path
url='https://vizier.cds.unistra.fr/viz-bin/asu-tsv?-source=I/239/hip_main&-out=HIP,RAdeg,DEdeg,Vmag,pmRA,pmDE,B-V&Vmag=%3C8.25&-out.max=unlimited'
dl={'hip.tsv':url,'bright.json':'https://cdn.jsdelivr.net/gh/ofrohn/d3-celestial@master/data/stars.6.json','hip2.tsv':url.replace('vizier.cds.unistra.fr','vizier.cfa.harvard.edu').replace('8.25','7.35')}
def get(c):
    p=Path('cache')/c
    if not p.exists():
        r=subprocess.run(['curl','--fail','--compressed','--max-time','600','--connect-timeout','30','--retry','1','-LsS',dl[c],'-o',str(p)+'.part'])
        if r.returncode:print('failed',c);return
        Path(str(p)+'.part').rename(p)
    print(c,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest(),p.read_text(errors='ignore')[:1600])
if __name__=='__main__':
    with cf.ThreadPoolExecutor(3) as pool: list(pool.map(get,dl))
