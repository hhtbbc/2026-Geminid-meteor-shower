"""Coordinates, remeasurement of the exported image, and per-exposure audit trail."""
from editions import *
old=Path(os.environ.get('BASE1214','../../1214'))/'成片输出'
past=old/'06_配准与记录'
MODES=[PRIMARY,WIDE,NATIVE]
MD={k:json.load(open('inspect/'+k+'/params.json')) for k in MODES}
def reread():
    # Independently estimate the visible convergence from output RGB differences.
    with tf.TiffFile(MAIN) as t:
        final=t.asarray()
    before=tf.imread(PLUS/plus_files['plain16'])
    assert np.array_equal(before,imarr('plain16'))
    nonzero=np.any(final!=before,2)
    count=np.zeros(nonzero.shape,dtype='u1')
    areas=[]
    for id in INUSE:
        x,y,w1,h1=MD[PRIMARY]['optics'][id]['bounds_xywh']
        r=np.s_[y:y+h1,x:x+w1]
        delta=(final[r].astype('f')-before[r])@REC709
        m=dict(np.load('cache/psd'+id+'.npz'))
        count[r]+=(m['mask']>0)
        assert np.all(delta>=0.)
        areas.append((x,y,delta))
    idx=np.where(nonzero)
    assert count.max()==1 and np.all(count[nonzero]==1)
    assert (h[idx[1]]-idx[0]).min()>900
    circ=[]
    for level in [.002,.005,.01,.02,.05,.1,.15,.25,.50]:
        traces=[]
        for x,y,delta in areas:
            yy,xx=np.where(delta>delta.max()*level)
            traces.append(np.column_stack((xx+x,yy+y)))
        cen,dist=pixel_cross(traces)
        circ.append(dict(threshold=level,independent_xy=cen.tolist(),offset_from_requested_px=float(norm(cen-C)),line_distances_to_C_px=dist.tolist()))
    test=circ[2]
    info=dict(source='ProPhoto TIFF minus the TIFF without meteors, per trail using the matching bounding box. Fit the long axis by orthogonal least squares to every affected pixel above a relative threshold. Then minimize the sum of squared perpendicular distances to the axes. Each trail counts once. Thresholds measure sensitivity, not astrometric uncertainty.',
        main=MAIN.name,base=plus_files['plain16'],full_width=int(W),full_height=int(H),ids=INUSE,selected_threshold=test,tests=circ,
        center_reference=C.tolist(),center_pixel_reduction=((np.array(test['independent_xy'])+.5)*[1616/W,1080/H]-.5).tolist(),
        selected_median_line_residual=float(np.median(test['line_distances_to_C_px'])),selected_max_line_residual=float(max(test['line_distances_to_C_px'])),
        unmodified_pixels=int(nonzero.size-nonzero.sum()),changed_pixels=int(nonzero.sum()),height_above_skyline_min=float((h[idx[1]]-idx[0]).min()),edited_outside_mask=int(np.sum(nonzero&(count==0))),peak_mask_count=int(count.max()))
    dump(LOG/'成片交会复测.json',info)
    print('Reopened TIFF fit',test['independent_xy'],info['center_pixel_reduction'],'changed',info['changed_pixels'],'unmodified',info['unmodified_pixels'],'min clearance',info['height_above_skyline_min'])
    print([(i['threshold'],round(i['offset_from_requested_px'],2)) for i in circ])
    return info
def coordrows():
    lines={};xy={}
    xorder=[i for i in EVENTS]
    orig=readjs('audit-records')
    for label,m in MD.items():
        select(m);z,s=m['roll'],m['scale']
        for k in EVENTS:
            t=dict(np.load('cache/trace'+k+'.npz'))
            v=observed(t,np.linspace(t['lo'],t['hi'],4001))
            p=skyward(k[:4],v)
            q,edge,cl=landscape(z,s,p)
            yes=(q[...,0]>=-.5)&(q[...,0]<W-.5)&(q[...,1]>=-.5)&(cl>=0)&np.isfinite(q).all(1)
            if label==PRIMARY:
                xy[k+'_raw']=v
                xy[k+'_source_radec']=radec(p)
            xy[k+'_'+label+'_xy']=q
            xy[k+'_'+label+'_sky']=yes
            a=q[yes]
            length=float(np.sum(norm(np.diff(a,axis=0))))
            fac=float(yes.mean())
            if label==PRIMARY:
                ctr=np.full(2,np.nan) if not len(a) else a[len(a)//2]
                angle=float(np.degrees(np.arctan2(*(a[0]-a[-1])[::-1]))%180) if len(a) else None
                lines[k]=dict(id=k,source=orig[k]['src'],source_angle=orig[k]['angle_deg'],mid=None if not len(a) else ctr.tolist(),
                    axis_angle=angle,raw_limits_xy=v[[0,-1]].tolist(),visible_limits_xy=[] if not len(a) else a[[0,-1]].tolist(),
                    new_frame_length=length,raw_length=orig[k]['source_length'],source_direction_deg=orig[k]['icrs_deg'][1],measured_contrast=orig[k]['contrast'],
                    saturation_count=readjs('clip-samples')[k]['saturated_count'],in_v1=k in OLD_IDS)
                if not len(a):
                    if not np.isfinite(q).all():state='投影超出有效范围'
                    elif np.all(q[:,1]<0):state='上方越界'
                    elif np.all(q[:,0]<0):state='左方越界'
                    elif np.all(q[:,0]>=W):state='右方越界'
                    elif np.all(cl<0):state='山脊以下'
                    else:state='没有进入画内天空'
                elif k not in INUSE:state='上缘截断，与另一段靠近，保留原位提取'
                elif k=='0177':state='完整，亮段已做色度保护'
                elif k=='0048b':state='完整，取同一帧的副迹'
                else:state='完整'
                lines[k]['explain']=state
            lines[k][label]=dict(used=k in m['ids'],fraction=fac,sky_axis_px=length)
    assert [k for k,r in lines.items() if r[PRIMARY]['used']]==INUSE
    assert all(lines[k][PRIMARY]['fraction']==1 for k in INUSE)
    dump(COORD/'trajectories.json',lines)
    np.savez_compressed(COORD/'trajectories.npz',**xy)
    a=[];dist=[]
    for id in INUSE:
        p=xy[id+'_'+PRIMARY+'_xy']
        a.append(p)
        tree=cKDTree(p)
        for j in INUSE[:INUSE.index(id)]:
            d=tree.query(xy[j+'_'+PRIMARY+'_xy'])[0].min()
            dist.append((float(d),id,j))
    center,resid=pixel_cross(a)
    target=MD[PRIMARY]['reference_center_xy']
    assert norm(center-target)<.01
    recenter=dict(sample_per_trace=4001,center_xy=center.tolist(),reference_xy=target,median_px=float(np.median(resid)),maximum_px=float(resid.max()),distances_px=dict(zip(INUSE,resid.tolist())),closest_centerlines_px_and_ids=list(min(dist)))
    dump(COORD/'axis-fit.json',recenter)
    print('Dense result',np.round(center,2),np.round([np.median(resid),resid.max()],2),min(dist))
    print('Not selected',[(k,round(r[PRIMARY]['fraction'],3),r['explain']) for k,r in lines.items() if k not in INUSE])
    return lines
def prepare_records():
    for f in ('03_单帧解算与误差.csv','04_恒星配对明细.csv'):
        shutil.copyfile(past/f,LOG/f)
    for f in ('correction-grids.npz','terrain.json','raw-development.json','radial-ca.npz','projection-test.json','multichannel.json','mixedfit.json','end-contrast.json'):
        shutil.copyfile(past/'参数与坐标'/f,COORD/f)
    for f in ('plates.json','spans.json','seeds.json','exif.json','master.json','observed_psf.json','colour0177.json','colour0177.npz','angles.json','checked.json','skyline.npy'):
        shutil.copyfile(Path('cache',f),COORD/f)
    filt={i:{k:x for k,x in v.items() if 'components' not in k} for i,v in readjs('clip-samples').items()}
    dump(COORD/'clip-samples.json',filt)
    dump(COORD/'star-summary.json',crossing())
    for l,m in MD.items():dump(COORD/(l+'.json'),m)
    shutil.copyfile('../参考与定位/定位.json',COORD/'pointer.json')
    shutil.copyfile('../参考与定位/预览图恒星实测.csv',COORD/'preview-stars.csv')
    shutil.copyfile('seed/original-checksums.txt',COORD/'original-checksums.txt')
    shutil.copyfile('log/previous.sha256',COORD/'1214-previous.sha256')
    inputs=list(csv.reader(open(past/'01_全部素材与EXIF.csv',encoding='utf-8-sig')))
    header=inputs[0][:17]+['2.0 主版采用','原版采用']+inputs[0][19:]
    body=[]
    for r in inputs[1:]:
        used=[i for i in INUSE if ex[i[:4]]['FileName']==r[0]]
        body.append(r[:17]+[' + '.join(used) if r[0]!=ex[B]['FileName'] else '整幅底图',r[17] if r[0]!=ex[B]['FileName'] else '整幅底图']+r[19:])
    writecsv(LOG/'01_素材与EXIF.csv',header,body)
    table=coordrows()
    def safe(v):return round(float(v),3)
    def normxy(pts):
        a=np.asarray(pts).reshape(-1)
        return [safe(v) for v in a] if len(a) else ['']*4
    def yn(truth):return '是' if truth else '否'
    title=['轨迹','来源','相机时间','主版采用','取舍说明','画内天空占比 %','画内轴线长度 px','轴角顺时针 mod180 度','主版端点 A x','A y','端点 B x','B y','鱼眼端点 A x','A y','鱼眼端点 B x','B y','原始角长 度','原始像素长度','亮度系数','局部白电平样本数','12 条版','原角距版','上一版','鱼眼每帧星点姿态解算','鱼眼原位提取文件']
    allrows=[]
    for k,r in table.items():
        use=r[PRIMARY]['used']
        allrows.append([k,r['source'],date(k[:4]),yn(use),r['explain'],round(100*r[PRIMARY]['fraction'],3),safe(r['new_frame_length']) if r['new_frame_length'] else '',safe(r['axis_angle']) if r['axis_angle'] is not None else '',*normxy(r['visible_limits_xy']),*normxy(r['raw_limits_xy']),safe(r['source_angle']),safe(r['raw_length']),P['individual_exposure'].get(k,1) if use else '',r['saturation_count'],yn(r[WIDE]['used']),yn(r[NATIVE]['used']),yn(r['in_v1']),k[:4],'01_鱼眼原位/'+k+'.tif'])
    writecsv(LOG/'02_轨迹来源与取舍.csv',title,allrows)
    assert all(len(r)==len(title) for r in allrows)
    trial=list(csv.reader(open(past/'05_其他信号排查.csv',encoding='utf-8-sig')))
    trial[0][-1]='未采用依据，所称画外均指原始星点配准画幅'
    writecsv(LOG/'05_其他信号排查.csv',trial[0],trial[1:])
    print('Files',len(body),'events',len(allrows),'other',len(trial)-1)
    reread()
if __name__=='__main__':prepare_records()

