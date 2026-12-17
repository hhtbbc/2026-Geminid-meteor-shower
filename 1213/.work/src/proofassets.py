"""Local support for typesetting the inspection sheets and previewing the offline report."""
from pathlib import Path
import concurrent.futures as cf,sys,os,subprocess
P=Path('review-tools');P.mkdir(exist_ok=True)
def browser():
    env=os.environ.copy()
    env['PLAYWRIGHT_BROWSERS_PATH']=str(P.resolve()/'browser')
    env['PYTHONPATH']=str(P.resolve())+':'+env['PYTHONPATH']
    f=open('log/proofbrowser.txt','w')
    for args in [['pip','install','--disable-pip-version-check','--no-input','-q','--target',str(P),'playwright'],['playwright','install','--only-shell','chromium']]:
        if subprocess.run([sys.executable,'-m',*args],env=env,stdout=f,stderr=subprocess.STDOUT,timeout=480).returncode:break
    f.close()
files={
 'NotoSansSC.ttf':['https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf','https://cdn.jsdelivr.net/gh/google/fonts@main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf'],
 'OFL.txt':['https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/OFL.txt'],
 'stars-license.txt':['https://raw.githubusercontent.com/ofrohn/d3-celestial/master/LICENSE','https://cdn.jsdelivr.net/gh/ofrohn/d3-celestial@master/LICENSE'],
 'profiles-license.txt':['https://raw.githubusercontent.com/saucecontrol/Compact-ICC-Profiles/master/LICENSE','https://raw.githubusercontent.com/saucecontrol/Compact-ICC-Profiles/master/LICENSE.md','https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt']}
def get(it):
    k,urls=it
    q=Path('cache',k)
    if q.exists(): return
    for url in urls:
        try:
            r=subprocess.run(['curl','-fLsS','--max-time','150','--connect-timeout','20','-o',str(q)+'.part',url])
            if r.returncode:continue
            b=Path(str(q)+'.part').read_bytes()
            assert b'<html' not in b[:500].lower()
            if k.endswith('.ttf'):
                assert b[:4]==b'\x00\x01\x00\x00'
                from PIL import ImageFont
                ImageFont.truetype(str(q)+'.part',24)
            print(k,len(b),url,b[:64])
            Path(str(q)+'.part').rename(q)
            return
        except Exception as e: print(e)
if __name__=='__main__':
    with cf.ThreadPoolExecutor(4) as pool:
        fut=pool.submit(browser)
        list(pool.map(get,files.items()))
        fut.result()
