"""Record provenance, complete geometric parameters and end-to-end checks."""
from metrics import *
from photometry import XTRA,pick
from icc16 import *
from geometry import norm,grid
from pathlib import Path
import re,sys
def reason(i):
    notes={'9742':'左上角短段，最亮的部分在画外','0479':'仅上缘少量截断，保留其余实测亮迹','0139':'穿过上缘，只保留入画的部分','9783':'完整入画，与 9955 相邻，来自另一次曝光','9955':'完整入画，剔除与主迹断开的微弱端点','9873':'完整入画，右上方最长的一条。保留沿线亮度起伏','0048b':'同帧第二条，位置在画外','0316b':'画外的同帧第二条，蓝色通道弱，可信度低于主迹','0177':'最近仍距画面边界约 3.84°，较亮但未移入画面'}
    return notes.get(i,'整条轨迹在底图视场外')
def status(i):
    return {'9742':'左上角','0139':'上缘截入','0479':'上缘截入'}.get(i,'完整入画' if i in INUSE else '视场外')
def reject():
    reasons={}
    for k,v in readjs('angles')['cross_frame_groups'].items():
        for i in k.split():reasons[i]=f"同组 {k} 沿近似相同大圆依次移动，大圆法向最大差 {v['max_normal_separation_deg']:.2f}°。疑持续移动光源"
    for i in ['0479b','0497b','0551b']:
        reasons[i]='三帧中重复的近地物边缘残差，分通道测量对比度低，无法确认瞬时事件'
    reasons.update({'9457p':'周期性橙白交替的点列，形态接近空中闪灯','9564p':'短而间断的强信号，形态和方向均无充分证据，画外','9742p':'画外短迹，端部与周围背景不易分离，证据不足','9844p':'画外短段，沿线亮度形态不支持明确归属','9873q':'画外断续亮线，颜色交替，疑持续运动光源','9873r':'与 9880s 及 9889 同区域短亮段在时间和方向上连续','0274q':'画外小段，颜色偏红且不连续，疑持续运动光源','9844b':'只有约 26 个源像素的弱短迹，起止和形状难以确认，画外','0064b':'约 42 个源像素，低对比度的短段，无法确认，画外'})
    assert set(reasons)==set(XTRA)-set(EVENTS)
    return reasons
def reviewmore():
    return {'9457s':'可见宽弥散信号。横向半高宽约 9 至 12 个源像素，显著宽于星像，无法确定性质','9457t':'靠近竖杆，跨帧重复的负边缘残差','9771s':'同一竖杆在邻帧重现，差分有正负边缘','9880s':'短亮段在 9873r 和 9889 相邻区域继续移动，不作为流星','0048s':'接近上缘，横向低对比度明纹，端点不明确','0116s':'星点旁宽而弥散的光带，没有可靠的细长轮廓','0401s':'强天光梯度和建筑边缘附近，无法分离出稳定亮脊','0497s':'画幅上缘附近的低对比度弱横纹，形态与端点证据不足'}
def output():
    rec=readjs('audit-records');rep=readjs('audit-report')
    sense=readjs('multichannel')
    cal=readjs('plates')
    check=readjs('checked')
    psf=readjs('stellarpsf');match=readjs('psfmatch')
    filelog=json.loads((LOG/'文件验收.json').read_text(encoding='utf-8'))
    orig={row['filename']:row for row in filelog['inputs']['raw']}
    sel=[i for k in K for i in (k,k+'b',k+'c') if i in rec]
    assert len(sel)==36 and len(set([i[:4] for i in sel if i in INUSE]))==6
    rows=[];angles=[];pairs=[]
    for k in K+[B]:
        e=ex[k];file=e['FileName']
        row=[file,e['Model'],date(k),e['OffsetTimeOriginal'],num(e['ExposureTime']),e['ISOSpeedRatings'],num(e['FNumber']) or '未记录',num(e['FocalLength']) or '未记录',e['LensModel'] if k==B else '未记录',e['PixelXDimension'],e['PixelYDimension'],e['sensor'][1],e['sensor'][0],e['Orientation'],'有' if e['GPS'] else '无',e['bps'],' + '.join(i for i in sel if k==i[:4] and i in EVENTS) if k!=B else '唯一底图',' + '.join(i for i in sel if k==i[:4] and i in INUSE),' + '.join(i for i in WEAK if k==i[:4]),orig[file]['bytes'],orig[file]['crc32'],orig[file]['sha256']]
        rows.append(row)
        a=np.load('cache/mix'+k+'.npy')
        fr=cal[k][0]
        orient=rep['optical_axis_deg'][k]
        test=check.get(k,{})
        angles.append([file,*np.round(orient,7),round(times(k),3),len(pts(k)),len(a),int(np.sum((a[:,7]==1)&(a[:,8]==1))),int((a[:,7]==0).sum()),test.get('matched',''),test.get('test',''),*test.get('test_err',['']*5),*fr])
        if k!=B:
            t=np.load('cache/checked'+k+'.npy')
            for ln in t:pairs.append([k,int(ln[0]),*np.round(ln[1:8],5),int(ln[8]),int(ln[9])])
    writecsv(LOG/'01_全部素材与EXIF.csv',['原片文件','Sony 机型','机身显示时间','EXIF 时区偏移','曝光秒','ISO','记录光圈 F','记录焦距 mm','镜头字段','有效宽','有效高','传感器宽','传感器高','方向码','GPS','RAW 位深','主迹及同帧附加迹','实际采用','待复核','原片字节','CRC32','SHA256'],rows)
    writecsv(LOG/'03_单帧解算与误差.csv',['文件','光轴赤经 deg','光轴赤纬 deg','自本机 12 月 14 日 0 时起的曝光中点秒','初检点数','星表匹配数','拟合用星数','留出总数','与底图同名星','共同留出数','P50 px','P68 px','P90 px','P95 px','P99 px','F','cx','cy','k1','k2','k3','k4','tx','ty','df','shear'],angles)
    writecsv(LOG/'04_恒星配对明细.csv',['帧号','HIP','鱼眼 x','鱼眼 y','底图投影 x','底图投影 y','底图实测 x','底图实测 y','距离 px','共同留出 1 是','双侧较亮 1 是'],pairs)
    rows=[]
    for i in sel:
        r=rec[i];k=i[:4];s=sense[i]
        q1=np.round(r['sensor_xy'],3).ravel()
        q2=np.round(r['icrs_deg'],5).ravel()
        q3=list(np.round(r['visible_limit_xy'],3).ravel()) if 'visible_limit_xy' in r else ['']*4
        def rnd(key,n=3):return round(r[key],n) if key in r else ''
        rows.append([i,r['src'],date(k),'是' if i in INUSE else '否',status(i),reason(i),round(r.get('visible_fraction_denser',0)*100,2),rnd('angle_deg'),rnd('source_length'),rnd('visible_length_denser_px'),rnd('min_gap_to_image_deg'),rnd('offset_deg'),rnd('contrast',2),round(s['cross_contrast'],2),rnd('position_angle_xy_deg_mod180',2),*q1,*q2,*q3,*r.get('local_star_test_px',['']*5),rnd('test_radius',1),rnd('timing_half_exposure_max_px'),rnd('clearance_over_ridge_min_px',1),psf.get(i,{}).get('sample',''),match.get(i,{}).get('iter',''),match.get(i,{}).get('ratio',''),' '.join(r['ref_ids'])])
    headers=['轨迹','来源','机身显示时间','采用','归类','说明','画内采样比例 %','总角长 deg','鱼眼长度 px','可见段长度 px','场外距边界最近 deg','大圆与参考点有符号偏差 deg','主流程对比值','分通道复核对比值','画内轴角从 +x 顺时针 mod180 deg']
    headers+=[a+' '+b for a in ['源端 A','源中点','源端 B'] for b in ['x','y']]
    headers+=[a+' '+b for a in ['端 A','中点','端 B'] for b in ['赤经 deg','赤纬 deg']]
    headers+=['可见 A x','可见 A y','可见 B x','可见 B y','相邻 15 颗留出星 P50 px','P68 px','P90 px','P95 px','P99 px','最近 15 颗留出星的最远距离 px','半曝光时差最大影响 px','至山脊轮廓最小纵距 px','光学样本星','横向补偿迭代','补偿后与补偿前亮度积分比','对照帧号']
    assert all(len(row)==len(headers) for row in rows)
    writecsv(LOG/'02_流星来源与映射.csv',headers,rows)
    rows=[]
    for i,why in reject().items():
        p,a,_=pick(i);s=sense[i]
        rows.append([i,ex[i[:4]]['FileName'],date(i[:4]),*p,float(a),round(s['cross_contrast'],2),why])
    extra=readjs('rechecks')
    from difference import tofull
    for i,why in reviewmore().items():
        x,y,angle,_=extra[i]
        rows.append([i,ex[i[:4]]['FileName'],date(i[:4]),*tofull(np.array([x,y])),float(angle),'二次搜索',why])
    writecsv(LOG/'05_其他信号排查.csv',['窗口','原片','机身显示时间','局部 x','局部 y','采样带角度 deg','分通道复核对比值','未采用依据'],rows)
    out=LOG/'参数与坐标'
    out.mkdir(exist_ok=True)
    for k in ['master','exif','projection-test','plates','mixedfit','checked','stellarpsf','psfmatch','terrain','audit-records','audit-report','multichannel','angles','width-eval','clip-samples','end-contrast','nearfield','rechecks','seeds','spans']:
        shutil.copyfile('cache/'+k+'.json',out/(k+'.json'))
    shutil.copyfile('cache/curves-xy.npz',out/'curves-xy.npz')
    np.savez_compressed(out/'correction-grids.npz',**{'grid'+k:grid(k) for k in K+[B]})
    np.savez_compressed(out/'radial-ca.npz',**dict(np.load('cache/ca.npz')))
    dump(out/'raw-development.json',dict(black_level=512,white_level=16383,source_active_origin=[12,8],target_active_origin=[8,8],bayer='RGGB',LibRaw={'OpenMP_threads':1,'DCB':.58,'DHT':.42,'gamma':[1,1],'user_wb':[1.,1.,1.,1.],'no_auto_bright':True},base_wb=BASEWB.tolist(),meteor_wb=WB.tolist(),base_ccm=M.tolist(),meteor_ccm=cfa_ccm().tolist(),motion={'shape':'7 samples of local Earth rotation','exposure':3.2,'scale':.83,'iterations':3},photometry={'traces':SUPPORT,'neighbors':12,'trim_low':1,'trim_high':2,'radiant_reference_only_deg':[112.45,32.94]},white_balance_note='Creative development multipliers in raw camera channels. Not a measured color temperature.'))
    out=LOG/'处理日志'
    out.mkdir(exist_ok=True)
    for k in ['unpack','exif','circle2','blind','firstfit','refine','geom','timecheck','photo','ridge','spans','relook','extract','psf','width','psf3','colors','bayer','develop','motion','signals','metrics','angles','land2','cont2','endtests','nearfield','master','layers16','verify16','delivercuts','variants']:
        p=Path('log',k+'.txt')
        if p.exists():shutil.copyfile(p,out/p.name)
    proof=LOG/'调色小样'
    proof.mkdir(exist_ok=True)
    for k in ['v1','v2','v3','v4','before','final']:
        if Path('inspect',k+'.jpg').is_file():shutil.copyfile('inspect/'+k+'.jpg',proof/(k+'.jpg'))
        if Path('cache',k+'.json').is_file():shutil.copyfile('cache/'+k+'.json',proof/(k+'.json'))
    print('tables ok',len(pairs),len(sel))
if __name__=='__main__':output()
