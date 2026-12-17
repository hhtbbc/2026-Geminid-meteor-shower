"""Full-resolution optical composite, shared source for the TIFF pair, layered PSD and proofs."""
from grade import *
from icc16 import *
import time
P=json.load(open('cache/chosen.json'))['tone'] if Path('cache/chosen.json').is_file() else deep()
CURVES=[(0,255),(0,253),(0,254),(0,255)]
COOL=np.column_stack([np.rint((a*257+(b-a)/255.*np.arange(65536))).astype(np.uint16) for a,b in CURVES[1:]])
SHAPE=(H,W,3)
def cc(a):
    return np.stack([COOL[a[:,:,k],k] for k in range(3)],axis=-1)
def mem(name,shape=SHAPE,dtype=np.uint16):
    return np.lib.format.open_memmap('cache/'+name+'.npy',mode='w+',dtype=dtype,shape=shape)
def strips(h=160):
    for i in range(0,H,h):yield slice(i,min(H,i+h))
def layer_mix(left,right,alpha):
    return np.rint(merge_min(left.astype('f'),right.astype('f'),alpha.astype('f')/65535.)).astype(np.uint16)
def backdrop():
    clock=time.time()
    l=mem('land16'); r=mem('sky16'); mask=mem('matte16',(H,W)); base=mem('bg16')
    for s in strips():
        a=source(s.start,s.stop,0,W,1,'restored',P['context'])
        left,right,alpha=tones(a,zone(0,s.start,W,s.stop-s.start,1),P)
        assert np.isfinite(left).all() and np.isfinite(right).all() and alpha.min()>=-.0001 and alpha.max()<=1.0001
        l[s]=raw2pro(left)
        r[s]=raw2pro(right)
        mask[s]=u16(alpha)
        base[s]=layer_mix(l[s],r[s],mask[s])
        if s.start%960==0:print(s.start,'of',H,'time',round(time.time()-clock,2))
    for a in [l,r,mask,base]:a.flush()
    print('Finished layers',time.time()-clock)
def skyobject(code,b,id):
    md=mdata(id)
    x,y=map(int,[md['x'],md['y']])
    h,w=md['mask'].shape
    where=np.s_[y:y+h,x:x+w,:]
    before=b[where]
    rgb=emission(md['rgb'],id,P)
    after=raw2pro(screen(pro2raw(before),rgb))
    # keep unchanged pixels mathematically unchanged
    after=np.maximum(after,before)
    after[np.max(rgb,axis=2)==0]=before[np.max(rgb,axis=2)==0]
    ratio=(after.astype('f')-before.astype('f'))/np.maximum(1.,65535.-before.astype('f'))
    peak=ratio.max(axis=2)
    am=np.sqrt(peak)
    # A separate editable layer mask follows observed photon support. No black matte.
    trans=np.where(peak>0,np.maximum(am,np.cbrt(md['mask'].clip(0,1))),0)
    color=ratio/np.maximum(1.e-8,(am*trans)[...,None])
    assert np.isfinite(color).all() and np.max(color)<1.0001
    np.savez_compressed('cache/psd'+id,x=x,y=y,mask=u16(am),trans=u16(trans),rgb=u16(color))
    if id in INUSE:before[:]=after
    yy,xx=np.where(peak>0)
    box=[int(xx.min()+x),int(yy.min()+y),int(xx.max()+x),int(yy.max()+y)]
    print(code,id,box,len(yy),float(peak.max()))
    return dict(id=id,visible=id in INUSE,nonzero_box_xyxy_inclusive=box,changed=int(len(xx)),max_alpha=float(am.max()))
def render16():
    bg=imarr('bg16')
    b=mem('comp16'); b[:]=bg
    info=[skyobject(n+1,b,id) for n,id in enumerate(INUSE+WEAK)]
    ensure=sum(z['changed'] for z in info if z['visible'])
    # Hold before/after in identical color management and JPEG quality for review.
    before=mem('proofbefore',SHAPE,np.uint8)
    jpg8=mem('proofafter',SHAPE,np.uint8)
    adb=mem('adb16')
    n=0; total=0
    for s in strips():
        base=cc(bg[s])
        b[s]=cc(b[s])
        changed=np.any(base!=b[s],axis=2)
        n+=int(changed.sum())
        total+=int((b[s].astype(np.int32)-base).sum(dtype=np.int64))
        adb[s]=pro2adb(b[s])
        sr=srgb8(pro2raw(b[s]))
        jpg8[s]=sr
        sr[changed]=srgb8(pro2raw(base))[changed]
        before[s]=sr
    print('Nonzero composited pixels:',n,'sum separate:',ensure,'16b total delta',total)
    for a in [b,before,jpg8,adb]:a.flush()
    print('Merged 16-bit ready')
    cfg={'preset':P,'curves_color_R_G_B_0_to_255':CURVES,'mix':'16b ProPhoto RGB normal with 16b sky mask. Measured light in linear sRGB screen. Separate 16b PSD channels in ROMM screen space.','source_to_ROMM':S2P.tolist(),'ROMM_to_A98':P2A.tolist(),'order':INUSE,'hidden':WEAK,'layers':info,'nonzero_pixels':n,'sum_individual':ensure,'size':[int(W),int(H)]}
    json.dump(cfg,open('cache/master.json','w'),indent=2)
    for name,img in [('final',jpg8),('before',before)]:
        jpeg('inspect/'+name+'.jpg',cv.resize(img,(1988,1326),interpolation=cv.INTER_AREA),97)
    return cfg
def files():
    text='Geminids 2026 / 2.0 | Creative composite. Group of '+str(len(INUSE))+' observed trails reprojected about reference pixel (4121,1328) with angular scale 0.425. Original field and landscape from DSC08845.ARW. '
    for path,a,profile in ((MAIN,'comp16',ROMM),(ADOBE,'adb16',A98)):
        tif(path,imarr(a),profile,text+iccname(profile))
        print('Finished',path,path.stat().st_size)
    jpeg(JPG,imarr('proofafter'),98)
    print('Finished',JPG,JPG.stat().st_size)
if __name__=='__main__':
    import sys
    if '--files' not in sys.argv:
        if '--develop' in sys.argv:backdrop()
        render16()
    files()
