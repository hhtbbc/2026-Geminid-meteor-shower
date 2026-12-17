"""Label only the contact sheet. Never put annotations in the master frame."""
from loupe import *
LABELS={'8385':[1030,531],'8543':[1288,521],'8575':[1765,312],'8619':[473,521],'8953':[1153,408],'9067':[1244,451],'9131':[1817,169],'9153':[1495,364],'9192':[493,96],'9204':[1140,280],'9204b':[198,397],'9207':[628,749],'9222':[855,605]}
def marker(id,ds):
    r=ds[id]
    center=np.mean(r['visible_limit_xy'],axis=0)*.25
    x,y=LABELS[id]
    off=np.array((x,y))-center
    q=center+off*12/norm(off)
    return [x,y,round(float(q[0]),2),round(float(q[1]),2)]
def markers():
    ds=readjs('audit-records')
    return {id:marker(id,ds) for id in INUSE}
def font(size):
    p=Path('/tmp/fonts/fonts/Open_Sans/OpenSans-Bold.ttf')
    if p.exists():return ImageFont.truetype(str(p),size)
    return ImageFont.load_default(size=size)
def atlas():
    down=cv.resize(imarr('proofafter'),(3976,2652),interpolation=cv.INTER_AREA)
    im=Image.fromarray(down)
    draw=ImageDraw.Draw(im,'RGBA')
    f=font(39)
    for id,(a,b,c,d) in markers().items():
        x,y=a*2,b*2
        color=(255,210,144) if id in ['8619','9131'] else (167,232,231)
        draw.line((x,y,round(2*c),round(2*d)),fill=color+(190,),width=2)
        w=int(draw.textlength(id,f)/2)+20
        draw.rounded_rectangle((x-w,y-32,x+w,y+32),radius=19,fill=(7,16,28,226),outline=color+(210,),width=2)
        draw.text((x,y-1),id,font=f,anchor='mm',fill=color+(255,))
    jpeg(LOG/'06_流星落点索引.jpg',np.asarray(im),96)
    jpeg(A/'atlas.jpg',cv.resize(np.asarray(im),(1491,995),interpolation=cv.INTER_AREA),94)
if __name__=='__main__':atlas()
