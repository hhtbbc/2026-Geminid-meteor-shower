from inspect_candidates import *
# Seed windows from independent temporal line searches; no synthetic extrapolation
PICKS={'9457':2,'9564':0,'9632':1,'9880':1,'9889':1,'0116':1,'0274':1,'0321':1,'0401':1,'0551':5}
EXTRA={'9457p':3,'9564p':4,'9742p':2,'9844p':3,'9844b':7,'9873p':3,'9873q':5,'9873r':8,'9880p':0,'9889p':0,'0025p':1,'0034p':1,'0048p':2,'0048b':4,'0096p':4,'0116p':0,'0126p':4,'0253p':6,'0274p':0,'0274q':7,'0316b':4,'0479p':2,'0479b':5,'0497p':5,'0497b':14,'0551p':12,'0551b':26,'0064b':4}
WINDOWS={'0177':570,'0139':305,'0013':385,'9873':355,'9812':360,'0497':320,'0253':350,'0034':230,'9564':245,'0126':270,'9880':265,'9457':240,'0316':245,'0551':190}
def make():
    seeds={}
    for i in K+list(EXTRA):
        k=i[:4]
        arr=np.load('cache/canda'+k+'.npy')
        j=EXTRA[i] if i in EXTRA else PICKS.get(k,0)
        x,y,a,r,score=arr[j]
        seeds[i]=[float(x),float(y),float(a),WINDOWS.get(i,194 if i==k else 116)]
    # center longer trails to allow an even margin
    json.dump(seeds,open('cache/seeds.json','w'),indent=1)
if __name__=='__main__':make()
