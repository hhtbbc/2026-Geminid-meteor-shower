from viewer import *
a=json.loads((A/'table.json').read_text())
ids=a['ids'];traces=a['details'];plates=readjs('audit-records')
def frame(i,title,text):
    return f'<section><div class="top"><span>GEMINIDS　/　2026.12.14 — 15</span><span>星空摄影　　双机位合成</span></div><h1>{title}</h1><div class="body">{text}</div><div class="foot"><span>SONY　ILCE-7CM2　×　ILCE-7RM3</span><span>0{i}　/　07</span></div></section>'
def pic(p,cl='large'):
    return '<img class="'+cl+'" src="'+b64(Path(p).read_bytes())+'">'
def cover():
    return frame(1,'双子座流星雨',pic('inspect/final.jpg')+'''
    <div class="numbers"><div><b>34</b>鱼眼原片</div><div><b>36</b>提取轨迹</div><div><b>6</b>成片轨迹</div><div><b>2.016 <small>px</small></b>留出星中位误差</div></div>
    <h2>山脊上方的六次曝光</h2>
    <p>六道流星分布在画面上部。最长的 9873 从右上方延伸约 1,628 像素，左上角的 9742 仅露出一小段。星点、天光、山脊、铁塔和山谷里的灯火全部来自 DSC08845.ARW，沿用 23 mm 原图的构图。</p>
    <div class="brief"><h3>继续精修</h3>
    <p>主版为 7952 × 5304、每通道 16 位的 ProPhoto RGB TIFF。分层 PSD 中可按编号单独调整流星。另存一版只包含完整入画的 3 条轨迹，以及一张同调色的纯底图。</p></div>''')
def map_page():
    rows='<div class="set"><div>轨迹号</div><div>机身时间</div><div>总角长</div><div>画内比例</div><div>画内长度</div><div>附近星点误差</div></div>'
    for i in INUSE:
        r=traces[i]
        col='warm' if i in ('9742','0139','0479') else 'cool'
        rows+=f'''<div class="set"><div class="{col}">{i}</div><div>{r['date']}</div><div>{r['theta']:.2f}°</div><div>{r['pct']:.1f}%</div><div>{r['px']} px</div><div>{r['astar']:.2f} px</div></div>'''
    return frame(2,'落点与来源',pic(LOG/'06_流星落点索引.jpg')+'<div class="list">'+rows+'</div><p class="fine">金色编号的轨迹和画幅边缘相交。画内比例按中心线采样点计算。末列取离画内中点最近的 15 颗留出星的误差中位数。时间采用鱼眼机身的本地显示值，6 张照片均摄于 12 月 14 日。</p><div class="brief sm">9742 靠近左上角，参考星稀疏。附近 15 颗留出星最远约 5,198 像素。另用未参与拟合的暗星像检验，此处的偏移估计约 5 像素，局部定位比其他几条更不确定。</div>')
def gallery(i,events):
    s='<div class="colnames"><b>鱼眼原片　<span>灰度拉伸</span></b><b>分离信号　<span>局部提亮</span></b><b>成片局部　<span>按底图朝向</span></b></div>'
    for k in events:
        r=traces[k]
        s+='<div class="triple">'
        for name in ['raw','cut','targ']:s+=f'<img src="{r[name]}">'
        s+=f'''</div><div class="leg"><b>{k}</b><span>{r['desc']}。</span><em>{r['pct']:.1f}%　/　{r['px']} px</em></div>'''
    tail='前两列的朝向和裁切范围一致。显示时分别拉伸亮度，不能据此比较星等。' if i==3 else '右列保留实际截边。局部可能含有相邻流星，落点请参照第 2 页的编号。'
    return frame(i,'完整入画' if i==3 else '画幅边缘',s+f'<p class="fine">{tail}</p>')
def outpage(i,events):
    body='<p class="intro">左图为鱼眼原片局部，右图为同方向的提取结果。角距指实测轨迹到画幅边界的最小球面距离。</p><div class="blocks">'
    for k in events:
        r=traces[k]
        body+=f'''<figure><div class="pair"><img src="{r['raw']}"><img src="{r['cut']}"></div><div class="cap"><b>{k}</b><span>距边界 {r['gap']:.2f}°</span></div></figure>'''
    body+='</div>'
    if i==5:body+='<div class="brief sm">23 mm 底图的水平视场约 77.09°，垂直视场约 56.33°。这 30 条轨迹全部保留在鱼眼原位裁片中，未挪入底图。</div>'
    else:body+='<div class="brief sm">0177 是离边界最近的一条。0048b、0316b 分别是同帧第二条，其中 0316b 的蓝通道较弱。0497、0551 拍于次日凌晨。</div>'
    return frame(i,'画外轨迹　<em>'+('01 — 15' if i==5 else '16 — 30')+'</em>',body)
def example(i,half=46):
    from photometry import data
    dat=data(i)
    x=int(dat['L']);h=int(np.rint(half*0.36))
    m=dat['obj'][48-h:48+h,x-half:x+half].astype('f')
    b=m-np.median(m,axis=(0,1))
    im=(gb(b,1.03)*WB)@cfa_ccm().T
    im=.012+im/np.max(gb(im,1))
    s=imgstr(cv.resize(srgb8(im),(344,124),interpolation=cv.INTER_CUBIC),96)
    return f'<figure><img src="{s}"><div class="label">{i}</div></figure>'
def technical():
    body='''<h3>连续出现的亮迹</h3>
    <p>同一张照片里可以同时出现流星和持续移动的光源。下方第一列是 9457 的周期性橙白闪点，右侧三列在约 92 秒内沿接近同一大圆移动，颜色和形态支持连续光源的解释。</p>'''
    sub=''.join(example(i,w) for i,w in zip(['9457p','9873p','9880p','9889p'],[112,78,108,58]))
    body+=f'<div class="strip">{sub}</div>'
    body+='''<p class="fine">示例沿各自测光方向旋正。字母 p 标记另一段亮迹。9873 的主迹与 9873p 分开测量，成片只使用主迹。其余排除窗口可查阅《其他信号排查》。</p>
    <h2>从鱼眼到广角</h2>
    <p>核对岩石星 6 mm F2.8 官方 RAW 配置后，另以恒星标定实际投影。9457 中留出的 300 个匹配点，等距和等立体角模型的中位残差分别为 13.321 和 1.390 像素。加入高阶和偏心项后为 0.336 像素。</p>
    <p>两机的时区标签相差一小时。每帧都单独匹配 Hipparcos 星表，按星点恢复姿态。跨镜头复核共用 79 颗留出恒星，得到 1,092 次比较。目标画面上的中位残差为 2.016 像素，95 分位为 5.911 像素。</p>
    <h2>精度和方向</h2>
    <p>34 条主迹的大圆拟合交会方向约为赤经 113.15°、赤纬 +32.46°。6 条入画轨迹的大圆与其相距均小于 0.27°。方向仅供复核，不能据此单独确定群属。</p>
    <p>两机没有 GPS 记录，基线和流星距离未知，近物视差无法定量。5 秒曝光内流星的具体时刻也未知。星点残差只衡量星空配准。</p>
    <h2>原始信号限制</h2>
    <p>9955 的端部有一处弱亮斑，中间一段在多帧复核中没有连续信号。成片未计入这处亮斑。9873 与 0479 的轨迹附近各有 6 个感光点达到白电平，局部峰值和颜色存在不确定性。</p>
    <div class="brief"><h3>文件复核</h3>
    <p>两种色彩空间的 TIFF 均通过全幅双解码器回读。PSD 合成图与主版一致，独立重算图层时最大差异为 1 个 16 位色阶。主版中 143,398 个像素因流星发生变化，蒙版外变化为零。按约定未测试手机导入。</p></div>'''
    return frame(7,'筛选与配准依据',body)
css='''
@page{size:860px 1216px;margin:0}
*{box-sizing:border-box;-webkit-print-color-adjust:exact}
body{background:#08111d;color:#e9f0f7;margin:0;font:16px/1.72 "Noto Sans SC Variable",sans-serif;letter-spacing:.01em;font-variant-numeric:tabular-nums}
section{width:860px;height:1216px;padding:42px 48px 56px;position:relative;page-break-after:always}section:last-child{page-break-after:auto}
.top,.foot,.numbers,.cap{display:flex;align-items:center;justify-content:space-between}
.top,.foot{font-size:12px;color:#9fdad8;letter-spacing:.11em}
.top{border-bottom:1px solid #2b3a4b;padding-bottom:12px}.foot{position:absolute;left:48px;right:48px;bottom:30px;padding-top:10px;border-top:1px solid #2b3a4b;color:#9eb2c7}
h1,h2,h3,p,figure{margin:0}h1{font-size:34px;letter-spacing:.05em;line-height:1.32;margin:18px 0 21px;font-weight:580}
.strip{display:flex;gap:12px}.strip figure{flex:1;min-width:0}.strip img{width:100%}.strip .label{font-size:14px;color:#a7e5df;margin-top:3px}h2{font-weight:560;font-size:22px;margin:23px 0 10px}h3{font-size:18px;font-weight:540}h3 span,em{font-weight:430;color:#a4b8ca;font-style:normal;font-size:.78em}
p{font-size:16px;margin:9px 0;color:#c3d2e0}em{font-size:20px}.muted,.intro,.fine{color:#a4b8ca}.intro{font-size:15px;padding-bottom:9px}.fine{font-size:14px;margin-top:10px}
img{display:block}.large{width:100%;border-radius:4px}.numbers{padding:20px 0 22px;border-bottom:1px solid #2b3a4b;font-size:14px;color:#a4b8ca}
.numbers b{display:block;font-size:35px;font-weight:460;color:white;line-height:1.5}small{font-size:18px}
.brief{margin-top:20px;padding:18px 22px;background:#122234;border-left:3px solid #93d4cf;color:#cad9e5;font-size:15px}.brief p{margin-bottom:0;font-size:15px}.brief h3,.cool,b{color:#a7e5df}.warm{color:#ffd190}.sm{padding:15px 18px}
.list{margin-top:14px}.set{display:grid;grid-template-columns:1fr 1.55fr 1fr 1fr 1fr 1.35fr;line-height:34px;border-bottom:1px solid #1c2d3d;font-size:14px}.set>div:nth-child(n+3){text-align:right}.set:first-child{color:#acc0d4;font-size:13px}
.row{display:flex;align-items:center;gap:9px;border-top:1px solid #253749;padding:9px 0}.row img{width:112px;height:112px}.row .ex{padding-left:12px;flex:1}.row h3{color:#a7e5df}.row p{font-size:14px;margin:4px 0;line-height:1.52}
.blocks{display:grid;grid-template-columns:repeat(3,1fr);gap:11px 23px}.pair{display:flex;justify-content:space-between}.pair img{width:49%;aspect-ratio:1}.cap{margin:6px 0 2px;color:#a9bdd1;font-size:14px}.cap b{font-size:16px;font-weight:580}
.triple,.colnames{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}.colnames{font-size:16px;margin:0 0 11px}.colnames span,.leg span{color:#afc4db;font-weight:400;font-size:14px}.triple img{width:100%;aspect-ratio:1}
.leg{display:flex;align-items:center;gap:17px;margin:8px 0 18px}.leg b{font-weight:560;font-size:19px}.leg em{margin-left:auto;font-size:14px}
'''
if __name__=='__main__':
    pages=[cover(),map_page(),gallery(3,['9783','9873','9955']),gallery(4,['9742','0139','0479']),outpage(5,ids[6:21]),outpage(6,ids[21:]),technical()]
    Path('inspect/report.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>双子座流星雨 · 影像核验册</title><style>'+css+'</style><body>'+''.join(pages)+'</body></html>')
