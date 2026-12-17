from catalogue import *
from pathlib import Path
import os
dl.clear()
dl.update({'hip.full.tsv':'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=I/239/hip_main&-out=HIP,_RA.icrs,_DE.icrs,Vmag,pmRA,pmDE,B-V&Vmag=%3C8.5&-out.max=unlimited',
'stars8.json':'https://cdn.jsdelivr.net/gh/ofrohn/d3-celestial@master/data/stars.8.json',
'ProPhoto-v2.icc':'https://cdn.jsdelivr.net/gh/saucecontrol/Compact-ICC-Profiles@master/profiles/ProPhoto-v2.icc',
'CompatibleWithAdobeRGB1998.icc':'https://cdn.jsdelivr.net/gh/saucecontrol/Compact-ICC-Profiles@master/profiles/CompatibleWithAdobeRGB1998-v2.icc',
'hipcat.tsv':'https://vizier.cds.unistra.fr/viz-bin/asu-tsv?-source=I/239/hip_main&-out=HIP,_RA.icrs,_DE.icrs,Vmag,pmRA,pmDE,B-V&Vmag=%3C8.5&-out.max=unlimited'})
import catalogue
catalogue.get.__globals__['dl']=dl
def install(pkg):
    t=Path('newlib')/pkg.split('=')[0]
    if not t.exists():
        with open('log/'+pkg.split('=')[0]+'.txt','w') as f:
            subprocess.run(['python3','-m','pip','install','--no-deps','--disable-pip-version-check','--timeout','360','-t',str(t),pkg],stdout=f,stderr=f)
with cf.ThreadPoolExecutor(6) as pool:
    fut=[pool.submit(get,k) for k in dl]
    fut+=[pool.submit(install,pkg) for pkg in ['rawpy','psd-tools'] if not Path('rawlib',pkg).is_dir() and not Path('lib',pkg).is_dir()]
    for t in cf.as_completed(fut):t.result()
