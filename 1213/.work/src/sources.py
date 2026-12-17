import concurrent.futures as cf,subprocess,zipfile,hashlib,sys
from pathlib import Path
sources={
 'AstrHori_6mmF2.8.zip':'https://cdn.shopify.com/s/files/1/0698/5046/4568/files/AstrHori_6mmF2.8.zip?v=1778148588',
 'stars.6.json':'https://raw.githubusercontent.com/ofrohn/d3-celestial/master/data/stars.6.json',
 'stars.8.json':'https://raw.githubusercontent.com/ofrohn/d3-celestial/master/data/stars.8.json',
 'ProPhoto-v2.icc':'https://raw.githubusercontent.com/saucecontrol/Compact-ICC-Profiles/master/profiles/ProPhoto-v2.icc',
 'CompatibleWithAdobeRGB1998.icc':'https://raw.githubusercontent.com/saucecontrol/Compact-ICC-Profiles/master/profiles/CompatibleWithAdobeRGB1998-v2.icc',
 'srgb.icc':'https://raw.githubusercontent.com/saucecontrol/Compact-ICC-Profiles/master/profiles/sRGB-v2-micro.icc',
}
def get(k):
    p=Path('cache')/k
    if not p.exists():
        r=subprocess.run(['curl','--fail','-L','--max-time','1500','--retry','2','-sS',sources[k],'-o',str(p)+'.part'])
        if r.returncode:print('failed',k);return
        Path(str(p)+'.part').rename(p)
    print(k,p.stat().st_size,hashlib.sha256(p.read_bytes()).hexdigest())
    if k.endswith('.zip'):
        with zipfile.ZipFile(p) as z:
            for e in z.infolist():
                print(e.filename,e.file_size)
                if e.filename.lower().endswith(('.lcp','.xml')) and not '__MACOSX' in e.filename:
                    data=z.read(e)
                    print(data[:2200],data[-1000:])
                    Path('cache',Path(e.filename).name).write_bytes(data)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(6) as pool:list(pool.map(get,sources))
