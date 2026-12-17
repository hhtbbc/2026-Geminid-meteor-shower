"""Native PSD v1, 3 x 16-bit ProPhoto, transparent Screen layers and separate user masks.
Reference: Adobe Photoshop File Formats Specification. UTF-16 names with ASCII fallbacks.
"""
from master import *
import zlib,concurrent.futures as futures
def pack(s,*a):return struct.pack('>'+s,*a)
def pad(t,m=4):return t+bytes(-len(t)%m)
def size(t):return pack('I',len(t))+t
def ustr(name):
    b=name.encode('utf-16-be')
    return pack('I',len(b)//2)+b
def res(i,data):return b'8BIM'+pack('H',i)+b'\0\0'+pack('I',len(data))+pad(data,2)
def tag(key,data):return b'8BIM'+key+size(pad(data,4))
def meta():
    thumb=io.BytesIO()
    tw=256; th=int(H*tw/W+.5)
    small=cv.resize(imarr('proofafter'),(tw,th),interpolation=cv.INTER_AREA)
    Image.fromarray(small).save(thumb,'JPEG',quality=95,subsampling=0)
    jpg=thumb.getvalue()
    src="Geminids 2026"
    a=res(1005,pack('IHHIHH',300<<16,1,1,300<<16,1,1))
    a+=res(1039,ROMM)
    a+=res(1036,pack('6I2H',1,tw,th,tw*3,tw*3*th,len(jpg),24,1)+jpg)
    a+=res(1057,pack('I?',1,True)+ustr(src)+ustr(src)+pack('I',1))
    return a
def curves():
    data=[pack('5H',2,black,0,white,255) for black,white in CURVES]
    return pack("BHI",0,1,15)+b''.join(data)+pack('4sHI',b'Crv ',4,len(data))+b''.join(pack('H',i)+v for i,v in enumerate(data))
def zchannel(a):
    if a is None:return pack('H',0)
    # ZIP with 16 bit horizontal prediction restarted per row
    predicted=np.empty(a.shape,'>u2')
    predicted[:,0]=a[:,0]
    np.subtract(a[:,1:],a[:,:-1],out=predicted[:,1:])
    return pack('H',3)+zlib.compress(predicted,5)
def make():
    rows=[]; pixels=[]
    def layer(fallback,name,rgb=None,x=0,y=0,trans=None,mask=None,blend=b'norm',show=True,kind=None,adjust=None,label=0):
        i=len(rows)+1
        if rgb is None:
            h=w=0
            data=[(-1,None),(0,None),(1,None),(2,None)]
        else:
            h,w=rgb.shape[:2]
            data=[(k,rgb[:,:,k]) for k in range(3)]
            if trans is not None:data.insert(0,(-1,trans))
            if mask is not None:data.append((-2,mask))
        box=pack('4i',y,x,y+h,x+w)
        mb=box+pack('2B2x',0,0) if mask is not None else b''
        if h*w>1e6:
            with futures.ThreadPoolExecutor(3) as pool:content=list(pool.map(zchannel,[t for j,t in data]))
        else:content=[zchannel(t) for j,t in data]
        hdr=box+pack('H',len(data))+b''.join(pack('hI',j,len(c)) for (j,_),c in zip(data,content))
        flags=8+2*int(not show)+16*int(rgb is None)
        hdr+=b'8BIM'+blend+pack('4B',255,0,flags,0)
        ascii_name=fallback.encode('ascii')
        extra=size(mb)+size(b'')+pad(pack('B',len(ascii_name))+ascii_name)
        if adjust:extra+=tag(b'curv',adjust)
        extra+=tag(b'luni',ustr(name))+tag(b'lyid',pack('I',i))
        if kind:extra+=tag(b'lsct',pack('I',kind)+(b'8BIMpass' if kind!=3 else b''))
        if label:extra+=tag(b'lclr',pack('H6x',label))
        rows.append(hdr+size(extra)); pixels.extend(content)
        print(i,name,round(sum(map(len,content))/1.e6,2),'MB')
    def endmark():layer('</Layer group>','</Layer group>',kind=3)
    def meteor(id):
        q=dict(np.load('cache/psd'+id+'.npz'))
        label='待复核' if id in WEAK else '群属未定' if id in ['8619','9131'] else '流星'
        edge=' · 右缘' if id in ['8575','9131'] else ''
        name=f'{id}  {label}{edge}'
        layer('Trail '+id,name,q['rgb'],int(q['x']),int(q['y']),q['trans'],q['mask'],b'scrn',True,label=(2 if id in WEAK else 5 if label=='流星' else 3))
    layer('DSC08796 - foreground','01  地景 · DSC08796',imarr('land16'))
    layer('DSC08796 - night sky','02  星空 · DSC08796',imarr('sky16'),trans=np.full((H,W),65535,'u2'),mask=imarr('matte16'))
    endmark()
    for id in INUSE:meteor(id)
    layer('13 registered trails','03  流星 · 13 条',kind=1)
    endmark()
    for id in WEAK:meteor(id)
    layer('3 low confidence candidates - OFF','备选 · 3 条弱候选（默认隐藏）',show=False,kind=2,label=2)
    layer('Global grade - curves','04  整体调色 · 曲线',adjust=curves(),label=6)
    header=b'8BPS'+pack('H6xHIIHH',1,3,H,W,16,3)
    head=pack('h',len(rows))+b''.join(rows)
    n=len(head)+sum(len(z) for z in pixels)
    length=n+(-n%4)
    temp=LAYERS.with_name('.writing_'+LAYERS.name)
    with open(temp,'wb') as f:
        f.write(header+size(b'')+size(meta()))
        f.write(pack('3I',length+20,0,0)+b'8BIMLr16'+pack('I',length))
        f.write(head)
        for z in pixels:f.write(z)
        f.write(bytes(length-n))
        f.write(pack('H',0))
        comp=imarr('comp16')
        for ch in range(3):
            for stripe in strips(): f.write(comp[stripe,:,ch].astype('>u2').tobytes())
    temp.replace(LAYERS)
    print(LAYERS,LAYERS.stat().st_size)
if __name__=='__main__':make()
