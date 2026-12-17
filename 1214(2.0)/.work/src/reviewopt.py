from relocate import *
def cuts(label='ray',image=None,p=None,dst=None,small=False):
    md=json.loads(Path('inspect',label,'params.json').read_text())
    if image is None:image=compose(Path('inspect',label),md['ids'],p=dict(P,meteor=.69,mpow=1.05,mcolor=.75) if p is None else p)
    tile=484 if not small else 385
    lst=[]
    for id in md['ids']:
        q=np.load(Path('inspect',label,'mapped'+id+'.npz'))
        m=q['rgb']@REC709
        r=np.unravel_index(np.argmax(m),m.shape)
        x=int(q['x'])+r[1];y=int(q['y'])+r[0]
        x=max(0,min(x-tile//2,W-tile));y=max(0,min(y-85,H-170))
        box=image[y:y+170,x:x+tile].copy()
        cv.putText(box,id,(8,19),cv.FONT_HERSHEY_SIMPLEX,.54,(220,200,138),1,cv.LINE_AA)
        lst.append(box)
    cols=3
    while len(lst)%cols:lst.append(0*lst[-1])
    cut=np.vstack([np.hstack(lst[i:i+cols]) for i in range(0,len(lst),cols)])
    cv.imwrite('inspect/'+(dst or label)+'_detail.png',cut[...,::-1])
    if '0177' in md['ids']:
        q=np.load(Path('inspect',label,'mapped0177.npz'))
        x,y=int(q['x']),int(q['y'])
        cv.imwrite('inspect/'+(dst or label)+'_long.png',image[max(y-22,0):y+q['mask'].shape[0]+22,max(x-20,0):x+q['mask'].shape[1]+20,::-1])
if __name__=='__main__':cuts()

