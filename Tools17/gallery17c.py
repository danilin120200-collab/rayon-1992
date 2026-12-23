"""Build a local contact review from unmodified Win64 PNGs, with no network calls."""
from pathlib import Path
import base64, json
from html import escape
w=Path(__file__).parent
doc=w.parent/'outputs'/'Rayon1992_017_Preview2.html'
cfg=json.loads((w/'proof17c.json').read_text('utf8'))
data=[]
for item in cfg:
    files=[]
    for run,index in item['shots']:
        path=w/('run17_'+run)/'Saved/Screenshots/Windows'/f'ScreenShot{index:05d}.png'
        b=path.read_bytes()
        assert b[:8]==b'\x89PNG\r\n\x1a\n',path
        files.append({'src':'data:image/png;base64,'+base64.b64encode(b).decode(),'label':run+' / '+path.name,'w':int.from_bytes(b[16:20],'big'),'h':int.from_bytes(b[20:24],'big')})
    data.append({**item,'photos':files})
doc.write_text('''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Район 1992 • Проверка действий • 0.17 Preview 2</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;background:#111412;color:#f2eada;font-family:system-ui,sans-serif;max-width:1420px;padding:20px}header{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;border-bottom:1px solid #474a41;padding-bottom:16px}h1{font-size:clamp(20px,3vw,34px);letter-spacing:.015em;margin:0}b{color:#e6b072}header span,footer,small{font-size:13px;color:#b5baa8}nav{display:flex;flex-wrap:wrap;gap:5px;margin:17px 0}
button{color:#eee4d4;background:#282c26;font:inherit;border:1px solid #43483e;border-radius:4px;padding:7px 12px;cursor:pointer}button.active{background:#e8bc83;color:#221c16;border-color:#e8bc83}button:hover{border-color:#e8bc83}
#shot{display:block;width:100%;height:auto;max-height:70vh;object-fit:contain;cursor:zoom-in}#shot.big{width:auto;max-height:none;max-width:none;cursor:zoom-out}main{overflow:auto;background:#070a08}section{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-top:13px}input{flex:1;accent-color:#e6b072;min-width:45px}p{line-height:1.55;max-width:950px}footer{margin-top:24px;padding-top:12px;border-top:1px solid #394037}#num{font-variant-numeric:tabular-nums}small{overflow-wrap:anywhere;display:block;padding:9px 0}
</style><header><h1>РАЙОН <b>1992</b></h1><span>0.17 PREVIEW 2  /  ПРОВЕРКА В WIN64</span></header>
<nav></nav><main><img id="shot" alt="Кадр из игры"></main>
<section><button id="prev" aria-label="Назад">←</button><input id="seek" type="range" min="0" aria-label="Кадр"><button id="next" aria-label="Вперёд">→</button><span id="num"></span></section>
<p id="info"></p><small id="source"></small>
<footer>Кадры из автоматических игровых прогонов. Щёлкните по кадру для просмотра в исходном размере. Стрелки переключают кадры внутри сцены. Частота смены кадров в просмотрщике не отражает FPS игры.</footer>
<script>const rows='''+ json.dumps(data,ensure_ascii=False)+''';
let active=0,frame=0;const get=id=>document.getElementById(id);
function openShot(j){const group=rows[active],n=group.photos.length;frame=((j%n)+n)%n;const f=group.photos[frame];get('seek').max=n-1;get('seek').value=frame;get('shot').src=f.src;get('shot').alt=group.title;get('num').textContent=(frame+1)+' / '+n;get('info').textContent=group.text;get('source').textContent=f.label+'   '+f.w+' × '+f.h;get('shot').classList.remove('big')}
function choose(i){active=i;document.querySelectorAll('nav button').forEach((el,k)=>el.classList.toggle('active',i===k));openShot(0)}
rows.forEach((g,i)=>{const b=document.createElement('button');b.textContent=g.title;b.onclick=()=>choose(i);document.querySelector('nav').append(b)});get('prev').onclick=()=>openShot(frame-1);get('next').onclick=()=>openShot(frame+1);get('seek').oninput=e=>openShot(+e.target.value);get('shot').onclick=()=>get('shot').classList.toggle('big');window.onkeydown=e=>{if(e.key==='ArrowRight'||e.key==='ArrowLeft'){e.preventDefault();openShot(frame+(e.key==='ArrowRight'?1:-1))}};choose(0)
</script></html>''',encoding='utf8')
print(doc.name,doc.stat().st_size,sum(len(k['photos']) for k in data))
