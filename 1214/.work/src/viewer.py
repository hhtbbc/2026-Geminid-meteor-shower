"""Single self-contained offline HTML inspection gallery."""
from atlas import *
HTML=ROOT/'00_验收与对照.html'
def viewer():
    obj=json.loads((A/'table.json').read_text())
    obj['labels']=markers()
    rows=''
    for i in obj['ids']:
        r=obj['details'][i]
        vals=[i,r['date'],format(r['theta'],'.2f')+'°',str(r['pct'])+'%',str(r['px'])+' px' if r['px'] else '—',str(r['astar'])+' px' if r['astar'] else '—',r['status']]
        rows+='<tr>'+''.join('<td>'+v+'</td>' for v in vals)+'</tr>\n'
    p=Path('src/viewer.html').read_text(encoding='utf-8')
    if not (LOG/'07_影像核验册.pdf').exists():p=p.replace('<a href="06_配准与记录/07_影像核验册.pdf">核验册 PDF</a>','')
    full=p.replace('@@JSON@@',json.dumps(obj,separators=(',',':'),ensure_ascii=False)).replace('@@AFTER@@',b64(Path('inspect/final.jpg').read_bytes())).replace('@@BEFORE@@',b64(Path('inspect/before.jpg').read_bytes())).replace('@@ROWS@@',rows)
    assert all(x not in full for x in ['@@JSON@@','@@AFTER@@','@@BEFORE@@','@@ROWS@@'])
    HTML.write_text(full,encoding='utf-8')
    print(HTML,HTML.stat().st_size)
if __name__=='__main__':viewer()
