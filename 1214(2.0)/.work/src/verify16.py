"""Reopen exported files independently. Integrity tests never require a USB device."""
from master import *
from psd_tools import PSDImage
from psd_tools.constants import Tag,Resource,BlendMode
import ctypes,ctypes.util,zipfile
from PIL import _imagingcms
def cmsConvert(a,pa,pb):
    names=[_imagingcms.__file__,ctypes.util.find_library('lcms2')]
    for so in names:
        if so is None:continue
        try:c=ctypes.CDLL(so);c.cmsOpenProfileFromMem
        except (OSError,AttributeError):continue
        break
    u=ctypes.c_uint32
    p=ctypes.c_void_p
    def wrap(name,rest,*args):
        op=getattr(c,name);op.argtypes=list(args);op.restype=rest
        return op
    profile=wrap('cmsOpenProfileFromMem',p,p,u)
    make=wrap('cmsCreateTransform',p,p,u,p,u,u,u)
    convert=wrap('cmsDoTransform',None,p,p,p,u)
    src=profile(pa,len(pa));dst=profile(pb,len(pb))
    assert src and dst
    rgb16=(4<<16)|(3<<3)|2
    trans=make(src,rgb16,dst,rgb16,1,0x0100)
    assert trans
    a=np.ascontiguousarray(a,dtype='u2')
    out=np.zeros_like(a)
    convert(trans,a.ctypes.data,out.ctypes.data,a.size//3)
    wrap('cmsDeleteTransform',None,p)(trans)
    for arg in (src,dst):wrap('cmsCloseProfile',ctypes.c_int,p)(arg)
    return out
def getfile(path):
    return dict(filename=path.name,bytes=path.stat().st_size,sha256=sha(path))
def inputs():
    z=Path(os.environ.get('BASE1214','../../1214'))/'1214.zip'
    lines=Path('seed/original-checksums.txt').read_text().strip().splitlines()
    result=getfile(z)
    assert len(lines)==36 and lines[0].split()[-1]==result['sha256']
    items=[]
    with zipfile.ZipFile(z) as arc:
        assert len(arc.infolist())==35
        for line in lines[1:]:
            file,b,crc,sha0=line.split()
            a=getfile(Path('raw',file))
            assert a['sha256']==sha0 and a['bytes']==int(b)==arc.getinfo(file).file_size and arc.getinfo(file).CRC==int(crc,16)
            a.update(crc32=crc);items.append(a)
    print('Intact:',len(items),'ARWs and archive match extraction digests')
    return dict(archive=result,raw=items)
def checktiff(path,profile,cache):
    with tf.TiffFile(path) as f:
        assert len(f.pages)==1 and not f.is_bigtiff
        g=f.pages[0]
        descr=dict(format='TIFF',width=g.imagewidth,height=g.imagelength,
          bits_per_sample=list(g.tags[258].value),channels=g.samplesperpixel,compression=g.compression.name,predictor=g.predictor.name,
          orientation=int(g.tags[274].value),photometric=g.photometric.name,data_type=str(g.dtype),strip_count=len(g.dataoffsets))
        assert g.shape==SHAPE and g.samplesperpixel==3 and g.bitspersample==16
        assert g.dtype==np.dtype('uint16') and g.compression==8 and g.photometric==2 and g.predictor==2
        assert not g.extrasamples and g.tags[274].value==1 and g.tags[34675].value==profile
        desc=iccname(g.tags[34675].value)
        assert g.tags[34675].value[36:40]==b'acsp'
        a=g.asarray(maxworkers=3)
    assert np.array_equal(a,imarr(cache))
    second=cv.imread(str(path),cv.IMREAD_UNCHANGED)
    assert np.array_equal(second[:,:,::-1],a)
    assert Image.open(path).info['icc_profile']==profile
    descr.update(getfile(path))
    descr.update(icc=desc,icc_sha256=hashlib.sha256(profile).hexdigest(),full_decodes=['tifffile == master buffer','OpenCV == tifffile'],minmax=[[int(c.min()),int(c.max())] for c in a.transpose(2,0,1)],distinct_sample_values=[int(np.count_nonzero(np.bincount(c.ravel(),minlength=65536))) for c in a.transpose(2,0,1)])
    print('Decoded',path.name,descr['icc'],descr['bits_per_sample'],descr['minmax'])
    return descr,a
def checkjpeg():
    with Image.open(JPG) as j:
        j.load()
        assert j.size==(W,H) and j.mode=='RGB' and j.info['icc_profile']==SRGB
        z=np.asarray(j)
        assert cv.imread(str(JPG)).shape==SHAPE
        err=np.abs(z.astype(np.int16)-imarr('proofafter'))
        jinfo=getfile(JPG)
        jinfo.update(width=int(W),height=int(H),channels=3,icc=iccname(j.info['icc_profile']),bits=8,format=j.format,mean_error=float(err.mean()),max_error=int(err.max()))
    print('JPEG OK',jinfo['mean_error'])
    return jinfo
def checkcolor(master,adobe):
    # Stratify samples over the whole frame plus all affected pixels in each trail's box.
    s=[master[::13,::11].reshape(-1,3)]
    u=[adobe[::13,::11].reshape(-1,3)]
    for id in INUSE:
        h=mdata(id);x,y=int(h['x']),int(h['y'])
        i,j=np.where(h['mask']>.0001)
        s.append(master[y+i,x+j]);u.append(adobe[y+i,x+j])
    s=np.vstack(s);u=np.vstack(u)
    a=cmsConvert(s,ROMM,SRGB).astype('i')
    b=cmsConvert(u,A98,SRGB).astype('i')
    c=cmsConvert(s,ROMM,A98).astype('i')
    err=np.abs(a-b)
    err2=np.abs(c-u)
    log={'tool':'LittleCMS, RGB16, relative colorimetric, no optimisation','pixel_count':len(s),'sRGB_difference_16bit_percentile_50_95_99_100':np.percentile(err,[50,95,99,100]).tolist(),'ProPhoto_to_Adobe_code_error_50_95_99_100':np.percentile(err2,[50,95,99,100]).tolist()}
    print('Cross-profile',log)
    assert np.percentile(err,99)<15 and np.percentile(err2,99)<15
    return log
def readLayer(layer,chan=None):
    a=layer.numpy(chan)
    return np.rint(a*65535.).astype(np.uint16)
def checkPSD(tifdecoded):
    doc=PSDImage.open(str(LAYERS))
    assert doc.depth==16 and doc.width==W and doc.height==H and doc.has_preview()
    assert doc.image_resources.get_data(Resource.ICC_PROFILE)==ROMM
    assert len(doc)==4 and doc[1].has_mask() and doc[2].is_visible() and doc[-1].kind=='curves'
    assert len(doc[2])==len(INUSE)==16
    assert all(l.is_visible() for l in doc[2])
    dec=doc._record.image_data.get_data(doc._record.header)
    for i,channel in enumerate(dec):
        assert np.array_equal(np.frombuffer(channel,'>u2').reshape(H,W),tifdecoded[:,:,i])
    del dec
    curves=doc[-1]._record.tagged_blocks.get_data(Tag.CURVES)
    assert len(curves.extra)==4 and curves.data==[[(a,0),(b,255)] for a,b in CURVES]
    print('PSD flat composite, curves, layer order checked')
    base=readLayer(doc[0],'color')
    sky=readLayer(doc[1],'color')
    assert np.array_equal(base,imarr('land16')) and np.array_equal(sky,imarr('sky16'))
    alpha=readLayer(doc[1],'mask')[:,:,0]
    assert np.array_equal(alpha,imarr('matte16')) and np.min(doc[1].numpy('shape'))==1
    # Reblend from layer bytes. No pre-rendered preview is used.
    for s in strips():
        d=alpha[s,:].astype('d')[:,:,None]/65535
        base[s]=np.rint(base[s]*(1-d)+sky[s]*d).astype('u2')
    del sky,alpha
    print('Decoded actual sky, land, sky mask')
    count=np.zeros((H,W),'u1')
    info=[]
    for group,ids in [(doc[2],INUSE)]:
        for layer,id in zip(group,ids):
            assert layer.blend_mode==BlendMode.SCREEN and layer.has_mask()
            assert layer.name.startswith(id+' ')
            x,y,x1,y1=layer.bbox
            rgb=readLayer(layer)
            ma=readLayer(layer,'mask')[:,:,0]
            q=dict(np.load('cache/psd'+id+'.npz'))
            assert np.array_equal(rgb[:,:,:3],q['rgb']) and np.array_equal(rgb[:,:,3],q['trans']) and np.array_equal(ma,q['mask'])
            assert (x,y)==(q['x'],q['y'])
            info.append(dict(name=layer.name,enabled=layer.is_visible(),blend='Screen',box_xyxy=list(layer.bbox),has_user_mask=True,has_transparency=True))
            if not layer.is_visible():continue
            a=base[y:y1,x:x1]
            value=rgb[:,:,:3].astype('d')/65535.
            w=(ma.astype('d')*rgb[:,:,3]/(65535.**2))[:,:,None]
            a[:]=np.rint(a+(65535.-a)*value*w).astype('u2')
            count[y:y1,x:x1]+=ma>0
    assert count.max()==1
    yy,xx=np.nonzero(count)
    clearance=np.load('cache/skyline.npy')[xx]-yy
    assert clearance.min()>900 and np.min(imarr('matte16')[yy,xx])==65535
    ix=np.where(count)
    spread=[];z=0
    for s in strips():
        a=base[s].astype('d')
        for i,pts in enumerate(curves.data[1:]):
            (out0,in0),(out1,in1)=pts
            a[:,:,i]=(a[:,:,i]-in0*257)*(out1-out0)/(in1-in0)+out0*257
        er=abs(np.rint(a)-tifdecoded[s])
        spread.append(int(er.max()))
        z+=int(np.count_nonzero(er))
    assert max(spread)<=3
    # Compare with the exported no-meteor proof at the original integer precision.
    bg=imarr('bg16')
    off=0;active=0
    for s in strips():
        changed=np.any(cc(bg[s])!=tifdecoded[s],axis=2)
        active+=int(changed.sum())
        off+=int(np.count_nonzero(changed & (count[s]==0)))
    assert off==0
    print('PSD reblend code error',max(spread),'changed pixels',active,'outside masks',off)
    p=getfile(LAYERS)
    p.update(format='PSD',depth=16,icc=iccname(ROMM),width=doc.width,height=doc.height,has_merged=True,merged_equals_ProPhoto_TIFF=True,independent_layer_reblend_max_error_16bit=max(spread),reblend_nonidentical_samples=z,top_layers=[l.name for l in doc],meteors=info,nonzero_y_min_max=[int(ix[0].min()),int(ix[0].max())],changed_pixels=active,off_mask_pixels=off,min_vertical_skyline_clearance=float(clearance.min()),max_mask_overlap=int(count.max()))
    return p
def run():
    check={'inputs':inputs()}
    check['primary'],a=checktiff(MAIN,ROMM,'comp16')
    check['secondary'],b=checktiff(ADOBE,A98,'adb16')
    check['cross_profile']=checkcolor(a,b)
    del b
    check['jpeg']=checkjpeg()
    check['layers']=checkPSD(a)
    (LOG/'文件验收.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Verified')
if __name__=='__main__':run()
