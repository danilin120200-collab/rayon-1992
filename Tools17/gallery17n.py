"""One local, offline comparison slider. Embed the original PNG payloads byte for byte."""
import base64, json, hashlib, re
from pathlib import Path
w=Path(__file__).parent
doc=w.parent/'outputs'/'Rayon1992_17M_Compare.html'
doc.parent.mkdir(exist_ok=True,parents=True)
cfg=json.loads((w/'proof17n.json').read_text('utf-8-sig'))
data=[]
for title,run,index,description in cfg:
 pair=[]
 for prefix in ('mn0','n1'):
  code=prefix+run
  root=w/('run17_'+code)
  path=root/'Saved/Screenshots/Windows'/f'ScreenShot{index:05d}.png'
  b=path.read_bytes()
  trace=root.with_suffix('.log').read_text('utf8',errors='ignore')
  assert 'Video.Preset3' in trace and 'LogExit: Exiting' in trace,code
  assert b[:8]==b'\x89PNG\r\n\x1a\n'
  assert (int.from_bytes(b[16:20],'big'),int.from_bytes(b[20:24],'big'))==(1280,720)
  pair.append(dict(id=code+'/'+path.name,hash=hashlib.sha256(b).hexdigest(),pic='data:image/png;base64,'+base64.b64encode(b).decode()))
 if pair[0]['hash']==pair[1]['hash']:
  description='Кадры до и после побайтово совпадают. '+description
  print('Identical frames',run,index)
 data.append(dict(title=title,description=description,pair=pair))
(w/'Images17N.json').write_text(json.dumps([{**v,'pair':[{'id':i['id'],'hash':i['hash']} for i in v['pair']]} for v in data],ensure_ascii=False,indent=2)+'\n','utf8')
doc.write_text("""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Район 1992 • Сравнение игровых кадров 0.17</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;padding:24px clamp(14px,4vw,60px);max-width:1510px;background:#121715;color:#eee8d8;font:16px/1.48 system-ui,sans-serif}
header,footer,.row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
h1{font-size:clamp(20px,4vw,32px);font-weight:600;letter-spacing:-.03em;margin:0}b,em{color:#e0b574;font-style:normal}small,footer,aside{color:#afbaae;font-size:13px}
nav{display:flex;flex-wrap:wrap;gap:6px;overflow-x:auto;padding:17px 0;scrollbar-color:#786749 transparent}
button,a{color:inherit;background:#28302b;border-radius:4px;padding:7px 10px;border:0;white-space:nowrap;cursor:pointer;text-decoration:none;font:inherit;font-size:14px}
button[aria-pressed=true],button:hover,a:hover{background:#e5bc7b;color:#1b201d}
main{position:relative;overflow:hidden;aspect-ratio:16/9;background:#080b09;--x:50%;isolation:isolate}
img{position:absolute;width:100%;height:100%;inset:0;object-fit:contain;user-select:none}#front{clip-path:inset(0 calc(100% - var(--x)) 0 0)}
input{opacity:0;width:100%;height:100%;position:absolute;inset:0;margin:0;cursor:ew-resize}
main:focus-within{outline:2px solid #e5bc7b}main span{position:absolute;top:3%;left:2%;padding:5px 9px;background:#111b17d9;font-size:13px;border-radius:3px}
main span+span{left:auto;right:2%}i{position:absolute;left:var(--x);height:100%;width:2px;background:#fff9df;box-shadow:0 0 6px #000b}
i:after{content:"‹  ›";position:absolute;top:50%;left:1px;transform:translate(-50%,-50%);background:#fff9df;color:#111;line-height:36px;text-align:center;border-radius:50%;width:36px;font-style:normal;font-weight:800}
h2{font-size:21px;margin:12px 0 4px}p{margin:5px 0 14px;max-width:84ch}footer{margin-top:15px;border-top:1px solid #333e35;padding-top:14px}
</style><header><h1>РАЙОН <b>1992</b>　<small>0.17　·　<span id="vA">17M до правок</span> → 17M · исправления</small></h1><small>WIN64　·　DX11　·　1280 × 720　·　ПРОФИЛЬ 3</small></header>
<nav aria-label="Ракурсы" id="nav"></nav>
<main id="box"><img id="back" alt="После правки"><img id="front" alt="17M до правок"><i></i><span id="vB">До　/　17M</span><span id="vAfter">После</span><input aria-label="Сравнить сборки" type="range" min="0" max="100" value="50" id="drag"></main>
<div class="row"><h2 id="ttl"></h2><div><button onclick="pos(100)">До</button> <button onclick="pos(50)">Сравнить</button> <button onclick="pos(0)">После</button></div></div>
<p id="txt"></p><aside>Двигайте разделитель мышью или стрелками. Клавиши A и D переключают ракурсы. Для просмотра в исходном размере откройте PNG. Слева исходная версия 17M до правок. Справа обновлённая 17M. Контрольные ракурсы помогают заметить побочные изменения. Фаза шага, удара и движения листвы может отличаться.</aside>
<footer><span id="ref"></span><div><a id="saveA" download>PNG до</a> <a id="saveB" download>PNG после</a></div></footer>
<script>
const data="""+json.dumps(data,ensure_ascii=False,separators=(',',':'))+""";
const $=id=>document.getElementById(id);
function pos(x){$('drag').value=x;$('box').style.setProperty('--x',x+'%')}
$('drag').oninput=e=>pos(e.target.value);
function show(k){const d=data[k];$('ttl').textContent=String(k+1).padStart(2,'0')+'　'+d.title;$('txt').textContent=d.description;
$('vAfter').textContent='После　/　'+'17M · исправления';
$('ref').textContent=d.pair.map(q=>q.id).join('　/　');
$('front').src=$('saveA').href=d.pair[0].pic;$('back').src=$('saveB').href=d.pair[1].pic;
$('saveA').download=d.pair[0].id.replace('/','_');$('saveB').download=d.pair[1].id.replace('/','_');
Array.from($('nav').children).forEach((el,i)=>el.setAttribute('aria-pressed',i===k));pos(50)}
data.forEach((v,i)=>{const b=document.createElement('button');b.textContent=v.title;b.onclick=()=>show(i);$('nav').append(b)});document.addEventListener('keydown',e=>{if(e.code==='KeyA'||e.code==='KeyD'){const i=Array.from($('nav').children).findIndex(el=>el.getAttribute('aria-pressed')==='true');show((i+(e.code==='KeyD'?1:-1)+data.length)%data.length)}});show(0)
</script></html>""",'utf8')
print(doc.name,doc.stat().st_size,len(data))
