from viewer import *
a=json.loads((A/'table.json').read_text())
ids=a['ids'];traces=a['details'];plates=readjs('audit-records')
def frame(i,title,text):
    return f'<section><div class="top"><span>GEMINIDS　/　2026.12.13</span><span>星空摄影　　双机位合成</span></div><h1>{title}</h1><div class="body">{text}</div><div class="foot"><span>SONY　ILCE-7CM2　×　ILCE-7RM3</span><span>0{i}　/　06</span></div></section>'
def pic(p,cl='large'):
    return '<img class="'+cl+'" src="'+b64(Path(p).read_bytes())+'">'
def cover():
    return frame(1,'双子座流星雨',pic('inspect/final.jpg')+'''
    <div class="numbers"><div><b>23</b>鱼眼原片</div><div><b>25</b>可信轨迹</div><div><b>13</b>成片轨迹</div><div><b>1.265 <small>px</small></b>留出星中位误差</div></div>
    <h2>同一片星空，不同的瞬间</h2>
    <p>这幅作品把 12 张鱼眼原片中的流星配准到 DSC08796.ARW 拍下的星空。山脊、树枝、灯光和星点均来自这张 17 mm 底图，画幅和地平线保持原样。右边缘的两道长迹只保留了落在画内的部分。</p>
    <div class="brief"><h3>建议从主版开始精修</h3>
    <p>01 主版为 7952 × 5304、每通道 16 位的 ProPhoto RGB TIFF，已嵌入 ICC。需要调整单条流星时，可打开 04 分层工程。另有方向相符的 11 条版和未叠加流星的同调色底图。</p></div>''')
def map_page():
    rows='<div class="set"><div>轨迹号</div><div>机身时间</div><div>总角长</div><div>画内比例</div><div>画内长度</div><div>附近星点误差</div></div>'
    for i in INUSE:
        r=traces[i]
        col='warm' if i in ('8619','9131') else 'cool'
        rows+=f'''<div class="set"><div class="{col}">{i}</div><div>{r['date']}</div><div>{r['theta']:.2f}°</div><div>{r['pct']:.1f}%</div><div>{r['px']} px</div><div>{r['astar']:.2f} px</div></div>'''
    return frame(2,'落点与来源',pic(LOG/'06_流星落点索引.jpg')+'<div class="list">'+rows+'</div><p class="fine">金色编号表示群属未定。画内比例按中心线采样点计算。末列取映射段附近 15 颗留出星的误差中位数。后缀 b 区分同帧第二道轨迹。</p>')
def gallery(i,events):
    s='<p class="intro">从左到右为鱼眼原片的灰度拉伸、同方向的提取信号和底图中的落点。各局部按需要放大。</p>'
    for k in events:
        r=traces[k]
        s+='<div class="row">'
        for name in ['raw','cut','targ']:s+=f'<img src="{r[name]}">'
        x,y=r['center']
        s+=f'''<div class="ex"><h3>{k}　<span>{r['name']}</span></h3>
        <p>中点 ({x:.1f}, {y:.1f})　·　{r['px']} px</p><p>{r['desc']}。</p></div></div>'''
    if i==4:
        s+='<div class="brief sm">中点为画内两端的平均坐标。部分局部内还能看到相邻流星。8953 与 9204 的中心线最近约 27 px，两帧的拍摄时间和落点均不同。</div>'
    return frame(i,'逐条核对　<em>' + ('01 — 07' if i==3 else '08 — 13')+'</em>',s)
def outpage():
    body='<p class="intro">每对小图左侧是原片，右侧是提取信号。数值为整条轨迹到画面边界的最近球面角距。</p><div class="blocks">'
    for k in ids[13:25]:
        r=traces[k]
        body+=f'''<figure><div class="pair"><img src="{r['raw']}"><img src="{r['cut']}"></div><div class="cap"><b>{k}</b><span>距边界 {r['gap']:.2f}°</span></div></figure>'''
    body+='</div><h2>为什么这些流星没有出现在成片里</h2><p>17 mm 底图的水平视场约 94.36°、垂直视场约 70.75°。即使是距离边界最近的 9173，轨迹也整体落在画幅上方。全部 12 条均保留在鱼眼原坐标的透明裁片中，没有平移、旋转或移入画面。</p><p class="fine">8235 与 8235b 是同一张 20 秒曝光中的两条轨迹。树枝遮挡的信号没有补绘。</p>'
    return frame(5,'画外的十二道轨迹',body)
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
    body='''<div class="blocks">'''
    for k in ids[25:]:
        r=traces[k]
        body+=f'''<figure><div class="pair"><img src="{r['raw']}"><img src="{r['cut']}"></div><div class="cap"><b>{k}</b><span>待复核</span></div><p class="fine">{r['desc']}。</p></figure>'''
    body+='''</div><p>以上 3 个信号可映入底图，均已保存在 PSD 的隐藏组，未计入 25 条可信轨迹或 13 条成片轨迹。</p>
    <h2>配准能确定什么</h2>
    <p>岩石星 6 mm F2.8 官方 RAW 配置作为镜头资料核对。鱼眼用入射角多项式拟合，广角用带畸变的中心投影。两机时区标签相差一小时，因此逐帧用 Hipparcos 恒星求解天区和方向。</p>
    <p>288 个留出星号共形成 3,338 次比较，误差中位数为 1.265 px，95 分位为 4.126 px。两机没有记录 GPS，基线和流星距离未知，无法单凭恒星确定近物视差。秒内流星出现时刻也无法由单帧还原。</p>
    <p>11 条轨迹的大圆延长线经过参考辐射点 0.8° 范围。8619 与 9131 分别偏离约 3.44° 和 34.55°，保留其实际颜色和方向，未指定群属。单帧方向吻合也不能独立证明群属。</p>
    <div class="brief"><h3>文件回读与复核</h3>
    <p>两种 TIFF 均通过双解码器全幅回读。PSD 合成图与主 TIFF 逐像素一致。按分层数据重算，最大误差为 1 个 16 位色阶。流星蒙版外变化为 0。按约定未进行手机导入测试。</p></div>
    <p class="fine">详细参数、来源链接和逐帧记录见《成片说明》及“06_配准与记录”。本册的小图仅供核对。</p>'''
    sub=''.join(example(i,72 if i=='8953b' else 46) for i in ['8953b','9192b','9204c','9207b'])
    body=body.replace('<h2>配准能确定什么',f'''<h2>另外排除的信号</h2><div class="strip">{sub}</div>
    <p class="fine">以上测光窗口均沿检测方向旋正。8953b 有周期性红白闪烁。后三段短迹的位置、颜色和速度随拍摄时间连续，帧间速度约 4.40 和 4.47 px/s，符合持续运动光源的特征。</p>
    <h2>配准能确定什么''')
    return frame(6,'弱候选与精度边界',body)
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
.list{margin-top:14px}.set{display:grid;grid-template-columns:1fr 1.55fr 1fr 1fr 1fr 1.35fr;line-height:26px;border-bottom:1px solid #1c2d3d;font-size:14px}.set>div:nth-child(n+3){text-align:right}.set:first-child{color:#acc0d4;font-size:13px}
.row{display:flex;align-items:center;gap:9px;border-top:1px solid #253749;padding:9px 0}.row img{width:112px;height:112px}.row .ex{padding-left:12px;flex:1}.row h3{color:#a7e5df}.row p{font-size:14px;margin:4px 0;line-height:1.52}
.blocks{display:grid;grid-template-columns:repeat(3,1fr);gap:18px 22px}.pair{display:flex;justify-content:space-between}.pair img{width:49%;aspect-ratio:1}.cap{margin:6px 0 2px;color:#a9bdd1;font-size:14px}.cap b{font-size:16px;font-weight:580}
'''
if __name__=='__main__':
    pages=[cover(),map_page(),gallery(3,INUSE[:7]),gallery(4,INUSE[7:]),outpage(),technical()]
    Path('inspect/report.html').write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>双子座流星雨 · 影像核验册</title><style>'+css+'</style><body>'+''.join(pages)+'</body></html>')
