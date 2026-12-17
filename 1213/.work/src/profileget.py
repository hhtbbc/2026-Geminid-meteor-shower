from catalogue import *
dl.clear()
for k in ['ProPhoto-v2-magic.icc','ProPhoto-v4.icc','AdobeCompat-v2.icc']:
    dl[k]='https://cdn.jsdelivr.net/gh/saucecontrol/Compact-ICC-Profiles@master/profiles/'+k
dl['icc-license.txt']='https://cdn.jsdelivr.net/gh/saucecontrol/Compact-ICC-Profiles@master/LICENSE'
with cf.ThreadPoolExecutor(4) as pool:list(pool.map(get,dl))
