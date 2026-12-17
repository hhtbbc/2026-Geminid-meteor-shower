"""Matrix+TRC color management. Floating point (linear-light sRGB) to 16 bit RGB.
The two D50 matrix profiles come from Compact ICC Profiles, CC0.
Only their text fields and tag alignment are rewritten. No 8 bit color conversions.
"""
from pathlib import Path
import os,struct,io,hashlib
import numpy as np
import cv2 as cv
from PIL import Image,ImageCms
import tifffile as tf
ROOT=Path(os.environ.get('OUT','../成片输出'))
ROOT.mkdir(exist_ok=True,parents=True)
MAIN=ROOT/'01_Geminids_2.0_ProPhoto_16bit.tif'
ADOBE=ROOT/'02_Geminids_2.0_AdobeRGB_16bit.tif'
JPG=ROOT/'03_Geminids_2.0_sRGB.jpg'
LAYERS=ROOT/'04_Geminids_2.0_16bit.psd'
CUTS=ROOT/'05_流星提取'
LOG=ROOT/'06_构图与记录'
for target in (CUTS,LOG):target.mkdir(exist_ok=True)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def tags(blob):
    n=struct.unpack_from('>I',blob,128)[0]
    return {k:blob[o:o+l] for k,o,l in struct.iter_unpack('>4sII',blob[132:132+n*12])}
def repack(file,label):
    b=Path('cache',file).read_bytes()
    d=tags(b)
    txt=label.encode('ascii')+b'\0'
    d[b'desc']=b'desc'+bytes(4)+struct.pack('>I',len(txt))+txt+bytes(78)
    d[b'cprt']=b'text'+bytes(4)+b'CC0, Compact ICC Profiles (saucecontrol). Description expanded.\0'
    base=bytearray(b[:128])+struct.pack('>I',len(d))+bytes(len(d)*12)
    idx={}
    for i,(k,v) in enumerate(d.items()):
        if v not in idx:
            idx[v]=len(base)
            base+=v+bytes(-len(v)%4)
        struct.pack_into('>4sII',base,132+12*i,k,idx[v],len(v))
    struct.pack_into('>I',base,0,len(base))
    base[84:100]=bytes(16)
    assert all(tags(base)[k]==v for k,v in tags(b).items() if k not in (b'desc',b'cprt'))
    return bytes(base)
ROMM=repack('ProPhoto-v2-magic.icc','ProPhoto RGB')
A98=repack('AdobeCompat-v2.icc','Adobe RGB (1998) compatible')
# LittleCMS sRGB profile with deterministic date in header for rendering proofs
s=bytearray(ImageCms.ImageCmsProfile(ImageCms.createProfile('sRGB')).tobytes())
struct.pack_into('>6H',s,24,2026,12,16,0,0,0)
s[84:100]=bytes(16)
SRGB=bytes(s)
def iccname(blob):
    return ImageCms.getProfileName(ImageCms.getOpenProfile(io.BytesIO(blob))).strip()
def primaries(blob):
    c=ImageCms.getOpenProfile(io.BytesIO(blob)).profile
    return np.column_stack([a[0] for a in (c.red_colorant,c.green_colorant,c.blue_colorant)])
def matrix(a,b):
    return np.linalg.solve(primaries(b),primaries(a)).astype('f')
S2P=matrix(SRGB,ROMM)
P2S=matrix(ROMM,SRGB)
P2A=matrix(ROMM,A98)
A2S=matrix(A98,SRGB)
N=2**21
def lut(b):
    tb=tags(b)
    assert tb[b'rTRC']==tb[b'gTRC']==tb[b'bTRC']
    v=tb[b'rTRC']
    assert v[:4]==b'curv'
    count=struct.unpack_from('>I',v,8)[0]
    a=np.frombuffer(v,dtype='>u2',count=count,offset=12).astype('d')
    ii=np.arange(65536)/65535.
    t=np.arange(N+1)/N
    if len(a)==1:
        dec=ii**(a[0]/256.)
        enc=t**(256./a[0])
    else:
        assert np.all(np.diff(a)>0)
        x=np.linspace(0,1,len(a))
        enc=np.interp(t,a/65535.,x)
        dec=np.interp(ii,x,a/65535.)
    return dec.astype('f'),np.rint(enc*65535).astype(np.uint16)
DPRO,EPRO=lut(ROMM)
DADB,EADB=lut(A98)
def enc(lin,table=EPRO):
    return table[np.rint(lin.clip(0.,1.)*N).astype('i')]
def u16(x):
    return np.rint(np.clip(x,0.,1.)*65535.).astype(np.uint16)
def raw2pro(a):
    return enc(cv.transform(a,S2P))
def pro2raw(a):
    return cv.transform(DPRO[a],P2S)
def pro2adb(a):
    return enc(cv.transform(DPRO[a],P2A),EADB)
def tif(path,a,profile,desc,extra=None):
    assert a.dtype==np.uint16 and a.ndim==3 and a.shape[2]==(4 if extra else 3)
    fn=Path(path)
    tmp=fn.with_name('.partial_'+fn.name)
    tf.imwrite(tmp,a,compression='adobe_deflate',compressionargs={'level':6},predictor=2,
        maxworkers=3,byteorder='<',photometric='rgb',planarconfig='contig',metadata=None,
        iccprofile=profile,rowsperstrip=64,resolution=(300,300),resolutionunit='INCH',extratags=[(274,'H',1,1,False)],
        software='Geminids | LibRaw, NumPy, OpenCV, SciPy, tifffile',description=desc,extrasamples=extra)
    tmp.replace(fn)
def jpeg(path,rgb,q=98):
    fn=Path(path)
    tmp=fn.with_name('.partial_'+fn.name)
    Image.fromarray(rgb).save(tmp,quality=q,subsampling=0,optimize=True,icc_profile=SRGB,dpi=(300,300))
    tmp.replace(fn)
if __name__=='__main__':
    print([(iccname(blob),len(blob)) for blob in [ROMM,A98,SRGB]])
    print(S2P)
    a=np.random.default_rng(314159).random((161,500,3),dtype=np.float32)
    for blob,ar in [(ROMM,raw2pro(a)),(A98,pro2adb(raw2pro(a)))]:
        test=Path('inspect',iccname(blob)+'.tif')
        tif(test,ar,blob,'Color test')
        assert np.array_equal(tf.imread(test),ar) and np.array_equal(cv.imread(str(test),-1)[:,:,::-1],ar)
        assert Image.open(test).info['icc_profile']==blob
        print(test,'16 bit OK',np.percentile(abs(a-(pro2raw(ar) if blob==ROMM else cv.transform(DADB[ar],A2S))),[50,95,100]))
