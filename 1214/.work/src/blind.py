"""Match bright star pairs and verify rotations with independent stars."""
from optics import *
import itertools
def frame(a,b):
    w=unit(np.cross(a,b))
    return np.stack([a,np.cross(w,a),w],axis=1)
def initial(k):
    fish=k!=B
    f=np.array([1308,3536,2295,-.03288,-.00222,-.00054,.000023,.00023,-.0001,-.1,-.268]) if fish else np.r_[5115.,3976.,2652.,-.027,.019,np.zeros(6)]
    lens='fish' if fish else 'rect'
    pix=pts(k)[:75,:2]
    covers=inverse(pix,f,lens)
    c=cat[:165 if fish else 300]
    u=uv(c[:,1:3])
    n=100 if fish else 180
    ii,jj=np.where(~np.eye(n,dtype=bool))
    t=(u[ii]*u[jj]).sum(1)
    starframe=frame(u[ii],u[jj])
    tree=cKDTree(u)
    results=[]
    for a,b in itertools.combinations(range(12),2):
        ref=covers[a]@covers[b]
        if abs(ref)>.965:continue
        choices=np.flatnonzero(abs(t-ref)<(.008 if fish else .022))
        if len(choices)==0:continue
        s=frame(covers[a],covers[b])@starframe[choices]
        test=covers[:42]@s
        dist,j=tree.query(test,distance_upper_bound=(.007 if fish else .014))
        count=(dist<(.007 if fish else .014)).sum(1)
        k0=count.argmax()
        results.append((int(count[k0]),s[k0]))
    best=max(results,key=lambda z:z[0])
    mat=best[1]
    print(k,best[0],radec(mat[2]))
    e=tree.query(covers@mat)
    ids={int(z):int(c[e[1][z],0]) for z in np.where(e[0]<(.009 if fish else .015))[0]}
    print(k,ids)
    return ids
if __name__=='__main__':
    ids={k:initial(k) for k in ['9457','0551',B]}
    json.dump(ids,open('cache/seed.json','w'),indent=1)
