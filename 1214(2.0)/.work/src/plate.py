"""Typography and reference registration overlay for inspection only."""
from deliverposition import *
import base64
from PIL import Image,ImageDraw,ImageFont
def jpgdata(im,q=96):
    o=io.BytesIO();im.save(o,format='JPEG',optimize=True,subsampling=0,quality=q,icc_profile=SRGB)
    return 'data:image/jpeg;base64,'+base64.b64encode(o.getvalue()).decode()
def filedata(x):
    return 'data:image/'+('png' if Path(x).suffix=='.png' else 'jpeg')+';base64,'+base64.b64encode(Path(x).read_bytes()).decode()
def toQ(q,w=1616,h=1080):
    return (np.asarray(q)+.5)*[w/W,h/H]-.5
NUDGE={'9457':(-25,-39),'9564':(-69,30),'9742':(-47,-19),'9771':(-47,-23),'9783':(53,-10),'9873':(67,-12),'9889':(-12,-34),'9955':(47,-33),'0048b':(44,-26),'0064':(-19,-37),'0116':(-59,-22),'0139':(22,-34),'0177':(24,-35),'0321':(51,-3),'0479':(47,20),'0551':(-28,-31)}
def pins():
    meta=MD[PRIMARY]
    paths=np.load(COORD/'trajectories.npz')
    obj={}
    for k in INUSE:
        q=paths[k+'_'+PRIMARY+'_xy']
        mid=q.mean(0)
        v=np.linalg.svd(q-mid,full_matrices=False)[2][0]
        center=mid+((C-mid)@v)*v
        closest=q[norm(q-C).argmin()]
        near=closest+unit(center-closest)*39
        end=center+unit(closest-center)*116
        pos=toQ(mid)+NUDGE[k]
        obj[k]=dict(label=pos.tolist(),mid=toQ(mid).tolist(),sky=toQ(q[::200]).round(3).tolist(),
               axis=[toQ(near).tolist(),toQ(end).tolist()],foot=toQ(center).tolist(),point=toQ(closest).tolist())
    return obj
def chart():
    scale=2
    add=2
    sx=scale*add
    wh=np.array([1616,1080])
    w,h=wh*sx
    # Keep the exact original aspect ratio. Pixel centres have top left origin.
    im=Image.fromarray(cv.resize(imarr('proofafter'),(int(w),int(round(w*H/W))),interpolation=cv.INTER_AREA)).convert('RGB')
    draw=ImageDraw.Draw(im,'RGBA')
    def p(x):
        return tuple(np.rint((np.array(x)+.5)*[im.width/1616,im.height/1080]-.5).astype(int))
    def rect(a,b):
        return (*p(a),*p(b))
    def font(size):return ImageFont.truetype('seed/OpenSans-Bold.ttf',int(size*sx))
    def line(q1,q2,color,weight):draw.line([p(q1),p(q2)],fill=color,width=max(1,round(weight*sx)))
    def dashed(a,b,rgba,width):
        start=np.array(a);vec=np.array(b)-a;L=norm(vec)
        for i in np.arange(0,L-1.,10.):
            r=min(i+4.4,L)
            line(start+i/L*vec,start+r/L*vec,rgba,width)
    def circle(x,r,cl,w=0,fill=None):
        draw.ellipse(rect(x-r,x+r),fill=fill,outline=cl,width=int(round(w*sx)))
    pt=toQ(C)
    objs=pins()
    col=(247,254,255,230)
    for k,t in objs.items():
        a,b=t['axis']
        dashed(a,b,(165,224,242,128),.83)
        mid=np.asarray(t['mid']);pos=np.array(t['label'])
        v=unit(pos-mid);width=25 if len(k)==4 else 29
        bounds=[width,13]
        limit=min(abs(width/v[0]),abs(13/v[1]))
        line(mid+6*v,pos-limit*v,(171,234,240,205),.8)
        draw.rounded_rectangle(rect(pos-bounds,pos+bounds),radius=5*sx,fill=(6,21,36,220),outline=(165,227,238,125),width=2)
        draw.text(p(pos+[0,-.7]),k,fill=(200,249,252),font=font(13.6),anchor='mm')
    pink=(255,89,178,255)
    circle(pt,16,pink,2.35)
    circle(pt,3,pink,1,pink)
    for v in np.array([[1.,0.],[0.,1.],[-1.,0.],[0.,-1.]]):
        line(pt+v*19,pt+v*26,pink,1)
    # Annotation beneath the horizon is separate from the photograph itself.
    draw.rectangle(rect([0,968],[1616,1080]),fill=(5,14,26,179))
    line([47,984],[1569,984],(129,173,197,122),.7)
    draw.text(p([47,1014]),'GEMINIDS    /    14 DEC 2026',font=font(13),fill=(157,216,235),anchor='lm')
    draw.text(p([47,1041]),'02    ·    REFERENCE PLACEMENT',font=font(19),fill=(236,248,253),anchor='lm')
    draw.text(p([808,1014]),'REFERENCE     1616 × 1080',font=font(13),fill=(236,183,212),anchor='mm')
    draw.text(p([808,1041]),'X    837       Y    270',font=font(19),fill=(255,244,252),anchor='mm')
    draw.text(p([1569,1014]),'MASTER     7952 × 5304',font=font(13),fill=(157,216,235),anchor='rm')
    draw.text(p([1569,1041]),'X    4121       Y    1328',font=font(19),fill=(236,248,253),anchor='rm')
    im=im.resize((3232,round(3232*H/W)),Image.Resampling.LANCZOS)
    im.save(LOG/'06_辐射中心与轨迹编号.jpg',quality=98,subsampling=0,optimize=True,icc_profile=SRGB)
    dump(COORD/'chart.json',objs)
    print('chart',im.size)
if __name__=='__main__':chart()

