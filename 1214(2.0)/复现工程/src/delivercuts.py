"""Export unrotated measured signal in native and target coordinates."""
from master import *
import csv,zipfile
def writecsv(fn,headers,body):
    with open(fn,'w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f)
        wr.writerow(headers)
        wr.writerows(body)
def prepare(id,mapped):
    if mapped:
        a=dict(np.load('cache/psd'+id+'.npz'))
        opacity=u16(a['trans'].astype('d')*a['mask']/(65535.**2))
        rgb=a['rgb'].copy();rgb[opacity==0]=0
        src=B
    else:
        a=win(id,False)
        sig=emission(a['rgb'],id,deep())
        v=raw2pro(sig).astype('f')/65535.
        peak=np.max(v,axis=2)
        alpha=np.maximum(peak,np.minimum(np.sqrt(peak),np.maximum(a['mask'],peak)))
        opacity=u16(alpha)
        rgb=u16(v/np.maximum(alpha[:,:,None],1.e-8))
        src=id[:4]
    rgba=np.dstack([rgb,opacity])
    return int(a['x']),int(a['y']),rgba,src
def export():
    native=CUTS/'01_鱼眼原位'
    remap=CUTS/'02_底图坐标'
    for d in (native,remap):d.mkdir(exist_ok=True)
    out=[];digest=[]
    for mapped in (False,True):
        for id in ((INUSE+WEAK) if mapped else (EVENTS+WEAK)):
            x,y,rgba,src=prepare(id,mapped)
            h,w=rgba.shape[:2]
            status='采用' if id in INUSE else '弱候选' if id in WEAK else '未采用'
            name=id+('_candidate' if id in WEAK else '')+'.tif'
            file=(remap if mapped else native)/name
            flags=('2.0 creative placement, use Screen below curves' if mapped else 'fisheye crop, unrotated')
            desc=f"{id} from {ex[id[:4]]['FileName']}. {flags}. Origin x={x}, y={y} in {ex[src]['FileName']}. Straight alpha, ProPhoto RGB. 0-based, top-left."
            tif(file,rgba,ROMM,desc,extra=['unassalpha'])
            with tf.TiffFile(file) as f:
                p=f.pages[0]
                assert p.tags[34675].value==ROMM and p.extrasamples[0]==2 and p.dtype==np.uint16
                assert np.array_equal(p.asarray(),rgba)
            assert x>=0 and y>=0 and w+x<=size(src)[0] and h+y<=size(src)[1]
            out.append([id,ex[id[:4]]['FileName'],status,ex[src]['FileName'],x,y,w,h,*size(src),file.relative_to(CUTS).as_posix()])
            digest.append({'file':file.relative_to(ROOT).as_posix(),'sha256':sha(file),'pixels':w*h,'nonempty_alpha':int(np.sum(rgba[:,:,3]>0))})
    writecsv(CUTS/'裁片坐标.csv',['轨迹','来源','状态','坐标系','左上 x','左上 y','宽','高','画布宽','画布高','透明 TIFF 文件'],out)
    zpath=CUTS/'03_浮点提取与蒙版.zip'
    written=0
    with zipfile.ZipFile(zpath,'w',compression=zipfile.ZIP_STORED) as z:
        for id in EVENTS+WEAK:
            which=['cut','trace','photos']+(['mapped','psd'] if id in INUSE+WEAK else [])
            for key in which:
                p=Path('cache',key+id+'.npz')
                z.write(p,p.name)
                written+=1
    with zipfile.ZipFile(zpath) as z:
        assert len(z.infolist())==written and z.testzip() is None
        for p in z.namelist():
            with np.load(io.BytesIO(z.read(p)),allow_pickle=False) as a:
                for k,v in a.items():
                    if v.dtype.kind=='f':assert np.isfinite(v).all()
    (LOG/'裁片验收.json').write_text(json.dumps({'RGBA_16bit_ProPhoto_verified':digest,'arrays':written,'zip_sha256':sha(zpath)},ensure_ascii=False,indent=1),encoding='utf-8')
    print('Verified RGBA',len(out),'archive entries',written,zpath.stat().st_size)
    (CUTS/'使用说明.txt').write_text("""流星提取  |  2026.12.14 — 15

01  鱼眼原位
36 条保留轨迹的 16 位透明 TIFF。保留在鱼眼原有的方向和长度，仅裁去全透明区域。曲线、色彩和尾迹来自这一次曝光里实测的信号。裁片按相同显示曲线转换，不能用来比较绝对星等。

02  底图坐标
16 条采用轨迹，按参考图粉圈作整体创意定位。放在 7952 × 5304 的 ProPhoto RGB 画布内，按《裁片坐标.csv》里的 x、y 放置，混合模式用滤色，叠在整体曲线下方。裁片透明度已经合并图层透明度和用户蒙版，勿再乘一次。直接编辑 PSD 可保留两者的独立控制。所有采用的轨迹均完整入画。0177 亮部色度用同条轨迹未饱和段做保护处理，01 和 trace 保留原测量。

坐标从有效图像左上角的像素中心 (0, 0) 起算，x 向右，y 向下。后缀 b 区分同一曝光的第二条轨迹。坐标表中的宽和高仅表示包围矩形。所有透明 TIFF 为非预乘 Alpha，ProPhoto RGB，Deflate 无损压缩。

03  浮点提取与蒙版
ZIP 内为 NumPy NPZ，可用 np.load(path, allow_pickle=False) 读取。
cut  原始鱼眼小图。x、y 是左上角，rgb 是已抑制背景并带软权重的线性信号，mask 是对应的测量支持区。
mapped  目标画布小图。字段同上，已按实测星像宽度进行光学补偿。rgb 在此已经包含边缘衰减，勿再乘 mask。
trace  轨迹局部条带。p、a、L 对应定位点、采样角和半长，axis 为沿轨实测中心，soft 为补偿前的观测信号，actual_rgb 是沿线色彩，lo、hi 是有效范围。
photos  测光窗口。obj 为本帧读取的 CFA 通道采样，reference 为邻帧配准后估计的高频背景，source 为去背景后的有符号残差，visits 是对照帧编号。
psd  用于重建图层。x、y、rgb、trans、mask 分别为位置、ProPhoto RGB 颜色、像素透明度和用户蒙版，后 3 项为 16 位编码值。

原始测量和显示转换分开存放。各裁片与层仅含流星局部，位置和取舍可查阅 06_构图与记录。
""",encoding='utf-8-sig')
if __name__=='__main__':export()
