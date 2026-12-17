from geometry import *
from difference import *
from transient import rotate_patch
RAD=uv(np.array([[112.45,32.94]]))[0]
def off(k,xx,yy,a,l=13):
    u=np.radians(a)
    ds=np.column_stack((np.cos(u),np.sin(u)))
    q=tofull(np.stack([xx,yy],axis=-1)[:,None,:]+ds[:,None,:]*np.array([-l,0,l])[None,:,None])
    s=skyward(k,q)
    d=unit(np.cross(s[:,0],s[:,2]))
    b=np.rad2deg(np.arcsin(d@RAD))
    r=np.rad2deg(np.arccos(s[:,1]@RAD))
    base=sensor(B,s[:,1])
    radec0=radec(s[:,1])
    return b,r,base,radec0
def seek(k,form='canda',thresh=6.,expand=0.,targ=False):
    c=np.load('cache/'+form+k+'.npy')
    X,Y,A,L,S=c.T
    b,r,base,rd=off(k,X,Y,A)
    v=[]
    for i in range(len(X)):
        good=np.all(base[i]>=-expand)&np.all(base[i]<(size(B)+expand))
        if S[i]<thresh or (not good and targ):continue
        new=True
        for rec in v:
            j=rec[0]
            a=np.radians((A[i]+A[j])*.5)
            if np.hypot(X[i]-X[j],Y[i]-Y[j])<165 and abs(A[i]-A[j])<13 and abs((X[i]-X[j])*np.sin(a)-(Y[i]-Y[j])*np.cos(a))<8:
                new=False;break
        if not new:continue
        v.append((i,int(X[i]),int(Y[i]),int(A[i]),round(S[i],1),round(float(b[i]),1),round(float(r[i]),1),base[i],rd[i]))
    return v
def sheet2(rows,name,w=310,h=80,cols=4,tag='second',show=None):
    import math
    img=np.zeros((math.ceil(len(rows)/cols)*h,w*cols,3),np.uint8)
    ds={}
    for i,(k,j,x,y,a,score,ofs,rad,base,rd) in enumerate(rows):
        if k not in ds:ds[k]=np.load('cache/'+tag+k+'.npy').astype('f')
        c=rotate_patch(ds[k],x,y,a,w-2,h-2,.60)
        b=np.repeat(np.uint8(np.clip(60+c*26,0,255))[...,None],3,2)
        info=f'{k} #{j} {x} {y} {a} s{score:.1f} d{ofs:.1f}'
        cv.putText(b,info,(1,13),0,.38,(90,228,242),1,cv.LINE_AA)
        if show:cv.putText(b,show[i],(2,h-7),0,.41,(200,255,253),1,cv.LINE_AA)
        yy=i//cols*h;xx=i%cols*w
        img[yy:yy+h-2,xx:xx+w-2]=b
    cv.imwrite('inspect/'+name+'.jpg',img,[1,97])
def go():
    allsky=[];targs=[]
    for k in K:
        rs=seek(k,thresh=6.65)
        def fmt(r):return f'{r[0]}~{r[4]:.1f}/{r[5]:.1f}'
        print(k,' '.join(map(fmt,rs[:9])))
        allsky.extend([(k,*item) for item in rs])
        s2=seek(k,thresh=5.25,targ=True,expand=400)
        targs.extend([(k,*item) for item in s2])
    for i in range(0,len(allsky),56):sheet2(allsky[i:i+56],'allsky'+str(i//56))
    for i in range(0,len(targs),56):sheet2(targs[i:i+56],'targs'+str(i//56))
    print('survey',len(allsky),len(targs))
if __name__=='__main__':go()
