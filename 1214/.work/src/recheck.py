
from metrics import *
ck=Path('reproduce-single/work/cache')
def compare(name,folder=ck):
    one=imarr(name)
    two=np.load(folder/(name+'.npy'),mmap_mode='r')
    assert one.shape==two.shape and one.dtype==two.dtype
    mx=0.;pos=(0,);n=0;N=0;e0=0;ngt1=0
    for top in range(0,len(one),256):
        q=one[top:top+256].astype('f')-two[top:top+256]
        er=np.abs(q)
        if float(er.max())>mx:
            mx=float(er.max());pos=np.unravel_index(er.argmax(),er.shape);pos=(pos[0]+top,*pos[1:])
        n+=np.count_nonzero(er);N+=q.size;e0+=np.sum(er,dtype='d');ngt1+=np.count_nonzero(er>1)
    print(name,n,'>',ngt1,'of',N,'mean',round(e0/N,12),'max',round(mx,7),'at',pos)
    return dict(max_error=mx,at=list(map(int,pos)),nonidentical=int(n),count=int(N),mean_absolute_error=float(e0/N),above_one=int(ngt1))
if __name__=='__main__':
    rec={}
    for i in ['comp16','adb16','bg16','land16','sky16','matte16','terrain','restored','diffuse','stars','winter','aligned','linearDCB','linearDHT','proofafter']:
        rec[i]=compare(i)
    dump('cache/regenerated.json',rec)

