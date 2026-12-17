"""Build a self-contained Chinese proof viewer, using the camera photographs and measured paths."""
from plate import *
def tile(img,id,meta,side=436):
    x,y,w,h=meta['optics'][id]['bounds_xywh']
    sz=max(315,int(max(w,h)*1.26+20))
    i=max(0,min(int(x+(w-sz)/2),W-sz));j=max(0,min(int(y+(h-sz)/2),H-sz))
    roi=img[j:j+sz,i:i+sz].copy()
    return jpgdata(Image.fromarray(roi).resize((side,side),Image.Resampling.LANCZOS),96)
def data_folio():
    src=json.loads((old.parent/'.work/inspect/loupe/table.json').read_text())
    mj=json.loads((COORD/'trajectories.json').read_text())
    center=json.loads((LOG/'成片交会复测.json').read_text())
    coords=json.loads((COORD/'chart.json').read_text())
    full=imarr('proofafter')
    tab={}
    pairs={}
    for id in INUSE+[k for k in EVENTS if k not in INUSE]:
        u=src['details'][id]
        row=mj[id]
        d={k:u[k] for k in ['raw','cut','pos','name','date','theta','frame','length','xy0']}
        d.update(id=id,main=id in INUSE,why=row['explain'],saturated=row['saturation_count'],old=id in OLD_IDS,
                used12=id in MD[WIDE]['ids'],used7=id in MD[NATIVE]['ids'],datefull=date(id[:4])[:19],deg=round(row['source_angle'],2))
        if d['main']:
            d.update(dest=tile(full,id,MD[PRIMARY]),xy=list(map(round,row['mid'])),length2=round(row['new_frame_length']),gain=P['individual_exposure'].get(id,1.),pin=coords[id])
        tab[id]=d
        pairs[id[:4]]=src['shots'][id[:4]]['im']
    # Accurate mobile-size plus 2x detail, no on-line imagery.
    arr={k:filedata(STAGE/(k+'.jpg')) for k in (PRIMARY,'1214','DSC08845',NATIVE,WIDE)}
    img=Image.open('../参考与定位/辐射点位置.png')
    arr['guide']=jpgdata(img,97)
    arr['index']=filedata(LOG/'06_辐射中心与轨迹编号.jpg')
    return dict(images=arr,shots=pairs,items=tab,ids=list(tab),center=center['center_pixel_reduction'],active=INUSE)
def build():
    d=data_folio()
    t=Path('src/folio.html').read_text()
    out=ROOT/'00_版本与定位对照.html'
    out.write_text(t.replace('__PHOTO_DATA__',json.dumps(d,ensure_ascii=False,separators=(',',':'))),encoding='utf-8')
    print(out.name,out.stat().st_size)
if __name__=='__main__':build()

