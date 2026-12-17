from transient import *
def candidate(k,num=0,alt=True):
    return np.load('cache/cand'+('a' if alt else '')+k+'.npy')[num]
def endpoints(k,num=0,alt=True):
    x,y,a,l,score=candidate(k,num,alt)
    e=np.array([np.cos(np.deg2rad(a)),np.sin(np.deg2rad(a))])
    return tofull(np.array([x,y])+np.array([[-l],[0],[l]])*e)
def sample(k,p):
    return radec(inverse(p,cal[k][0])@cal[k][1].as_matrix())
def relative(k,p,cal):
    return inverse(p,cal[k][0])@cal[k][1].as_matrix()
def skyrel(k,p,cal):
    s=relative(k,p,cal)
    rad=uv(np.array([[111.5,32.8]]))[0]
    val=unit(np.cross(s[0],s[-1]))
    dist=np.rad2deg(np.arccos(s[len(s)//2]@rad))
    off=np.rad2deg(np.arcsin(val@rad))
    return dist,off
def rawcrop(k,a,i=0,alt=True,W=440,H=96,scale=.45):
    x,y,angle,l,score=candidate(k,i,alt)
    b=rotate_patch(a,x,y,angle,W,H,scale)
    u,med,v=np.percentile(b,[20,50,80])
    return np.uint8(np.clip(69+40*np.arcsinh((b-med)*1.7/(v-u)),0,255))
def panels(cases,idx):
    imgs=[]
    for k,i,alt in cases:
        a=patch(mono(k));d=np.load('cache/diff'+k+'.npy')
        b=hp(a,.63,6)
        f=[rawcrop(k,t,i,alt,W=464,H=80,scale=.39) for t in (gb(a,.55),b,d)]
        out=cv.cvtColor(np.hstack(f),cv.COLOR_GRAY2BGR)
        cv.putText(out,f'{k}/{i}',(4,16),0,.48,(40,222,247),1,cv.LINE_AA)
        out[:1]=0;imgs.append(out)
    cv.imwrite('inspect/mono'+str(idx)+'.png',np.vstack(imgs))
if __name__=='__main__':
    cal=loadcal()
    cases=[(k,0,k!='8235') for k in K]+[(a,b,True) for a,b in [('8248',3),('8543',1),('8636',3),('8953',1),('9192',1),('9204',1),('8246',3),('9173',1)]]
    for k,i,alt in cases:
        p=endpoints(k,i,alt)
        print(k,i,'pix',p[1],'icrs',sample(k,p)[1].round(2),'rho,off',np.round(skyrel(k,p,cal),2))
    panels(cases[:15],1);panels(cases[15:],2)

