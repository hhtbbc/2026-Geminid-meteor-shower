"""Contact proofs for use in Lightroom and desktop image review."""
from folio import *
def build():
    paths=json.loads((COORD/'trajectories.json').read_text())
    date0='2026　/　12.14 — 12.15'
    rawtiles=json.loads((old.parent/'.work/inspect/loupe/table.json').read_text())
    img=imarr('proofafter')
    s=['''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>双子座流星雨 2.0　构图与原片核对</title><style>
    @page{size:880px 1244px;margin:0}*{box-sizing:border-box;margin:0}
    body{font-family:"Noto Sans SC Variable",sans-serif;color:#e5effb;line-height:1.58;font-weight:400;font-size:15px;-webkit-print-color-adjust:exact;print-color-adjust:exact;background:#0b1622}section{width:880px;height:1244px;position:relative;padding:41px 47px;background:#0b1622;break-after:page}section:last-child{break-after:auto}
    .top,footer,.row,.split,.statline{display:flex;align-items:center;justify-content:space-between;gap:16px}.top,footer{font-size:12px;letter-spacing:.11em;color:#a3b8cb}.top{border-bottom:1px solid #33475a;padding-bottom:15px;font-weight:500}.top b{color:#c6eef6;font-weight:500;letter-spacing:.18em}footer{position:absolute;bottom:37px;left:47px;right:47px;border-top:1px solid #33475a;padding-top:13px}footer b{font-weight:500;color:#f3f7fa}h1,h2,h3{font-weight:500;line-height:1.35}h1{font-size:37px;margin:25px 0 8px}h2{font-size:29px;margin:25px 0 8px}h3{font-size:19px}p{color:#b7c9dc;font-size:15px;line-height:1.7}strong{font-weight:550;color:#eff7ff}img{display:block;width:100%}.hero{margin:22px 0 15px;border-radius:3px}.note{font-size:13.5px;line-height:1.6;color:#a8bace}
    .info{display:grid;grid-template-columns:1fr 1fr 1fr;gap:15px;margin:24px 0 26px;padding:20px 0;border-block:1px solid #33475a}.info b{font-size:23px;display:block;font-weight:500;color:#d6eff4}.info span{font-size:13px;color:#a8bace}.info div:not(:first-child){border-left:1px solid #33475a;padding-left:26px} .desc{margin:11px 0 22px}
    em{font-family:Georgia;font-weight:400;color:#bad0e1;margin-left:12px}.pink{color:#ff9fcf!important}.inks{color:#abe4eb}figure{flex:1;min-width:0}figcaption{font-size:13px;padding-top:7px;color:#b7c9dc}figcaption b{margin-right:12px;color:#edf4fc;font-weight:500}.blk{margin-top:20px}.head,.meter{display:grid;grid-template-columns:123px 1fr 1fr 1fr;gap:12px}.head{color:#a8c4d7;font-size:13px;margin:25px 0 10px}.meter{padding:11px 0;border-top:1px solid #25394b;align-items:center}.meter b{font:500 22px ui-monospace,monospace;color:#b8eef4;display:block}.meter img{width:100%;height:196px;object-fit:contain;background:#09121c;border-radius:3px}.meter small{display:block;color:#a3b8cb;font-size:12.5px;margin-top:7px;line-height:1.35}.sample{padding:7px 0}.sky{display:grid;align-items:center;grid-template-columns:116px 1fr;column-gap:10px;margin:16px 0 2px}.sky img{grid-area:1 / 2;width:100%;border-radius:3px}.sky figcaption{grid-area:1 / 1;display:block;padding-top:0}.sky figcaption b{display:block;margin:0 0 8px;white-space:nowrap;font-size:13.5px}.sky p{font-size:13px;line-height:1.8;color:#9fb6ca}.row{align-items:start}.box{margin-top:22px}.box h3{margin-bottom:7px} .row .note{margin-top:4px}.row .card{flex:1}table{width:100%;border-collapse:collapse;margin-top:17px;font-size:14px;color:#d6e2ee}td,th{text-align:left;padding:11px 6px;border-bottom:1px solid #2d4053}th{font-size:12px;font-weight:500;color:#96bccf}.record{font-size:13.5px;line-height:1.85;color:#b8c7d7;margin-top:15px} .record b{color:#f1f6fa;font-weight:500}
    </style></head><body>''']
    def start(i,tag):
        s.append(f'<section><div class="top"><b>GEMINIDS　/　02</b><span>{tag}</span><span>{date0}</span></div><div class="body">')
    def end(i):
        s.append(f'</div><footer><span>DSC08845.ARW　·　参考图构图</span><b>{i:02d}　/　08</b></footer></section>')
    def photo(k):
        return filedata(STAGE/(k+'.jpg'))
    start(1,'主版')
    s.append(f'''<h1>双子座流星雨 <em>2.0</em></h1>
    <p>同一片山景上方，16 道从不同曝光中提取的流星围绕指定位置展开。</p>
    <img class="hero" src="{photo(PRIMARY)}">
    <p class="note">Sony α7R III　·　Tamron 17–28 mm　·　23 mm　·　F2.8　·　3.2 s　·　ISO 6400</p>
    <div class="info"><div><span>主版分辨率</span><b>7952 × 5304</b></div><div><span>全幅工作文件</span><b>16 位 ProPhoto RGB</b></div><div><span>创意构图中心</span><b class="pink">4121, 1328</b></div></div>
    <h3>底图和轨迹</h3><p class="desc">地景与星空全部来自 DSC08845.ARW。沿用上一版的显影、星点、山脊与灯光。鱼眼照片只提供去除背景后的实拍流星。上一版的 6 条在主版中都保留了完整轨迹，另有 10 条随整组重新构图而入画。</p>
    <h3>精修建议</h3><p class="desc">全局色调可从 01 主版 TIFF 继续调整。需要改变个别流星的明暗时，打开 04 分层 PSD，在「03 流星」组按编号选择图层。每条均有独立透明度和蒙版。</p>''')
    end(1)
    start(2,'定位核对')
    s.append(f'''<h2>粉色圆心落在何处</h2><p>虚线按各条实拍轨迹在成片中的轴线反向延长。图上数字对应鱼眼文件尾号。</p>
    <img class="hero" src="{filedata(LOG/'06_辐射中心与轨迹编号.jpg')}">
    <div class="info"><div><span>1616 × 1080 截图</span><b class="pink">837, 270</b></div><div><span>原分辨率星点转移</span><b>4120.70, 1327.73</b></div><div><span>成片反测折回截图</span><b>836.85, 270.06</b></div></div>
    <h3>怎样核对</h3><p class="desc">参考图的粉色内点和外圈给出相同圆心。用相机内嵌预览与全幅星点解算转移坐标。再将交付的主 TIFF 与纯底图作差，用亮迹拟合轴线，按每条相同权重求共同交会中心。回测结果与截图标记相距约 0.16 个截图像素。</p>
    <p class="desc"><strong>这是创意合成的定位核对。</strong> 方向偏差得到保留，各条延长线不必穿过同一像素。这个位置和回测误差均不代表流星雨真实辐射点的天文测量。</p>''')
    end(2)
    start(3,'版本比较')
    s.append('<h2>三种角距，同一个指定中心</h2><p>仅展示相同范围的天空局部。下载的 TIFF 均保留完整画幅。</p>')
    for label,title,desc in [(PRIMARY,'主版　·　16 条','角距乘 0.425，完整保留实拍长迹 0177。'),(WIDE,'长迹版　·　12 条','角距乘 0.64，留出更大的中心空隙。'),(NATIVE,'原角距版　·　7 条','整组只旋转。四条完整，三条被画边或山脊截断。')]:
        a=Image.open(STAGE/(label+'.jpg')).crop((0,0,1988,865))
        a.thumbnail((1720,760))
        s.append(f'<figure class="sky"><img src="{jpgdata(a,97)}"><figcaption><b>{title}</b><p>{desc}</p></figcaption></figure>')
    s.append('<p class="note blk">三版都不改变底图焦距和构图。上一版严格按原始星点关系投影，保留在 1214 文件夹中，可在离线对照页切换查看。</p>')
    end(3)
    for i in range(4):
        start(4+i,'实拍来源')
        s.append(f'<h2>原片与成片 <em>{i+1} / 4</em></h2><p>按机身显示时间排序。局部图独立缩放和拉伸，用来核对形态与来源。</p>')
        s.append('<div class="head"><div>原片尾号</div><div>原始灰度局部</div><div>去背景信号</div><div>主版画面局部</div></div>')
        for k in INUSE[i*4:i*4+4]:
            p=paths[k];u=rawtiles['details'][k]
            extra='同帧副迹' if k=='0048b' else '亮段色度保护' if k=='0177' else '完整入画'
            s.append(f'''<div class="meter"><div><b>{k}</b><small>{date(k[:4])[11:19]}</small><small>{p['source_angle']:.2f}°<br>{p['new_frame_length']:.0f} px</small><small>{extra}</small></div><img src="{u['raw']}"><img src="{u['cut']}"><img src="{tile(img,k,MD[PRIMARY])}"></div>''')
        s.append('<p class="note sample">度数为原始角长，像素为主版中心线长度。原始灰度图的暗缘来自局部对比拉伸。裁片不含这层背景。</p>')
        end(4+i)
    start(8,'输出核验')
    s.append('''<h2>交付与复核</h2><p>先查看 JPEG 构图，再用嵌入 ICC 的无损 TIFF 继续调色。</p>
    <table><tr><th>文件</th><th>分辨率</th><th>每通道位深</th><th>嵌入色彩配置</th></tr>
    <tr><td>01　主版 TIFF</td><td>7952 × 5304</td><td>16 位</td><td>ProPhoto RGB</td></tr>
    <tr><td>02　兼容 TIFF</td><td>7952 × 5304</td><td>16 位</td><td>Adobe RGB (1998) 兼容</td></tr>
    <tr><td>03　全幅 JPEG</td><td>7952 × 5304</td><td>8 位</td><td>sRGB</td></tr>
    <tr><td>04　分层 PSD</td><td>7952 × 5304</td><td>16 位</td><td>ProPhoto RGB</td></tr>
    <tr><td>07　备选与纯底图 TIFF</td><td>7952 × 5304</td><td>16 位</td><td>ProPhoto RGB</td></tr></table>
    <div class="box"><h3>真实素材</h3><p>校验了 34 张鱼眼原片和 1 张底图。使用逐帧解算、邻帧去背景和沿实测轨迹提取的结果，得到 34 条主迹和 2 条同帧副迹。2.0 的整组构图中，18 条完全超出画面上缘，9844 和 0048 在上缘截断。主版采用余下 16 条。</p></div>
    <div class="box"><h3>亮度与颜色</h3><p>0177 的高光存在多通道饱和。依据同一条轨迹前后 118 个未饱和采样列保护亮段色度，无法精确还原饱和部分的原色和峰值。9873、0116、0479 局部也有少数白电平样本。原始测量与显示调整分开保留。</p></div>
    <div class="box"><h3>画面完整性</h3><p>主版 TIFF 与纯底图逐像素比较，变化的 93,117 个像素全部在 16 个互不重叠的流星蒙版内。变化范围与山脊的最小垂直距离为 985.5 像素。PSD 合并预览与主 TIFF 的 RGB 数据完全相同。独立解码并重合成各层，最大单通道差为 1 级。</p></div>
    <div class="box"><h3>测量边界</h3><p>两机时间偏移字段不同，时刻差异由逐帧星位解算处理。缺少双机基线与流星距离，无法精确改正视差。2.0 以摄影构图为目的，不能据此回推流星位置。文件验收限定为格式、像素及 ICC，未连接手机或运行 Lightroom Mobile。</p></div>
    <p class="record"><b>更多记录</b>　05 文件夹保留透明 TIFF 与线性测量。06 文件夹含全部来源、端点、变换参数和核验数据。08 工程包提供离线复现脚本。</p>''')
    end(8)
    s.append('</body></html>')
    Path('inspect/book.html').write_text('\n'.join(s))
if __name__=='__main__':build()

