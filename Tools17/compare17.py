"""Pair original 0.16 and 0.17 PNG captures in a single offline viewer.

python -B work/compare17.py -o outputs/Rayon_017_Compare.html \
    --pair "work/run16_newLook16#0" "work/run17_newLook16#0" "У киоска" \
    --pair "old.png" "new.png" "Крупный план" "Сравните контур волос."

The author selects matching camera views. The tool checks frame geometry
and encodes the original bytes without decoding, cropping or resampling.
"""
import argparse
import base64
from html import escape
import json
from pathlib import Path
import re
import struct
import sys


WORK = Path(__file__).resolve().parent
ROOT = WORK.parent
PNG = b"\x89PNG\r\n\x1a\n"


def screenshot(spec):
    """Resolve either a direct filename or a capture directory/tag plus #index."""
    hit = re.fullmatch(r"(.+)#([0-9]+)", spec)
    if hit:
        folder, number = hit.groups()
        filename = f"ScreenShot{int(number):05d}.png"
        candidates = [Path(folder), ROOT / folder, WORK / folder]
        paths = [base / suffix / filename for base in candidates
                 for suffix in ("Saved/Screenshots/Windows", "Screenshots/Windows", "")]
    else:
        paths = [Path(spec), ROOT / spec, WORK / spec]
    matches = {path.resolve() for path in paths if path.is_file()}
    if len(matches) != 1:
        raise ValueError(f"Уточните путь к PNG «{spec}». Найдено файлов — {len(matches)}.")
    path = matches.pop()
    with path.open("rb") as src:
        header = src.read(24)
        if len(header) != 24 or not header.startswith(PNG + b"\x00\x00\x00\rIHDR"):
            raise ValueError(f"Файл «{path}» не имеет заголовка PNG.")
        width, height = struct.unpack(">II", header[16:24])
        src.seek(-12, 2)
        if not width or not height or src.read(12) != b"\0\0\0\0IEND\xaeB\x60\x82":
            raise ValueError(f"Кадр «{path}» записан не полностью.")
    return path, width, height


def parse_pair(args):
    if len(args) not in (3, 4):
        raise ValueError("После --pair укажите PNG 0.16, PNG 0.17, заголовок и при желании подпись.")
    left, right = (screenshot(name) for name in args[:2])
    title = args[2].strip()
    if not title:
        raise ValueError("У каждой пары должен быть заголовок.")
    if left[0].samefile(right[0]):
        raise ValueError(f"Для плана «{title}» выбран один и тот же файл.")
    if left[1] * right[2] != right[1] * left[2]:
        raise ValueError(f"Пропорции кадров «{title}» различаются. Выберите кадры одного формата.")
    caption = args[3].strip() if len(args) > 3 else ""
    dims = [f"{w} × {h}" for _, w, h in (left, right)]
    label = dims[0] if dims[0] == dims[1] else "0.16 · " + dims[0] + "   /   0.17 · " + dims[1]
    return (left[0], right[0]), dict(title=title, caption=caption, dimensions=label,
                                   width=left[1], height=left[2])


HEAD = """<!doctype html>
<html lang="ru"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:;">
<title>Район 1992 · Сравнение 0.16 и 0.17</title>
<style>
:root{color-scheme:dark;--base:#101512;--text:#f4efe4;--dim:#b3beb6;--rule:#3b4940;--accent:#f2bc7c;
 --font:"Segoe UI",Arial,sans-serif;--mono:Consolas,"Courier New",monospace;--ratio:1.7778}
*{box-sizing:border-box}
body{margin:0;background:var(--base);color:var(--text);font:16px/1.45 var(--font);-webkit-font-smoothing:antialiased}
main{width:min(94%,1560px,calc(max(380px,100svh - 246px) * var(--ratio)));margin:auto;padding:clamp(12px,2.1vh,28px) 0 19px}
header,.top,.toolbar,.switch,.controls,.right{display:flex;align-items:center}
header,.top,.toolbar,.controls{justify-content:space-between}
header{border-bottom:1px solid var(--rule);padding:0 0 13px;gap:14px}
.brand{border-left:4px solid var(--accent);padding-left:12px;font-weight:750;line-height:1.05;font-size:clamp(19px,2vw,24px);letter-spacing:.045em}
.brand span{color:var(--accent);font-weight:500;letter-spacing:.02em}
header small{font-size:12px;letter-spacing:.12em;text-transform:uppercase;color:var(--dim);text-align:right}
.top{padding:16px 0;gap:16px}
h1,p{margin:0}
h1{font-size:clamp(23px,2.3vw,37px);font-weight:600;letter-spacing:-.03em;line-height:1.15;overflow-wrap:anywhere}
.counter,.pixels{font:13px/1.3 var(--mono);letter-spacing:.035em;font-variant-numeric:tabular-nums}
.counter{color:var(--accent);margin-bottom:5px;font-weight:bold}
.right{gap:7px;flex-shrink:0}
button,select{font:600 14px/1.2 var(--font);background:transparent;color:var(--text);height:40px;border:1px solid var(--rule);
 border-radius:5px;cursor:pointer;transition:background .12s,border-color .12s}
button{display:inline-flex;align-items:center;justify-content:center;gap:9px;padding:0 15px}
button.icon{padding:0;width:40px}
button:hover,select:hover{background:#26332c;border-color:#849487}
button:focus-visible,select:focus-visible,.frame:focus-visible{outline:2px solid #fff;outline-offset:3px}
svg{fill:none;stroke:currentColor;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;width:18px;height:18px}
.frame{--at:50%;position:relative;overflow:hidden;isolation:isolate;width:100%;aspect-ratio:var(--ratio);
 background:#080d0a;cursor:ew-resize;touch-action:pan-y pinch-zoom;user-select:none;outline:1px solid #56605970}
.frame img{display:block;position:absolute;inset:0;width:100%;height:100%;object-fit:contain;pointer-events:none;-webkit-user-drag:none}
.frame img:first-child{z-index:1;clip-path:inset(0 calc(100% - var(--at)) 0 0)}
.tag,.blade{position:absolute;pointer-events:none;z-index:2}
.tag{top:14px;padding:6px 11px;background:#0b100de6;border:1px solid #ebe8d44d;font:700 14px/1.2 var(--mono);
 border-radius:3px;color:var(--text);letter-spacing:.04em}
.old{left:14px}.new{right:14px;color:#ffd299}
.blade{left:var(--at);width:2px;inset-block:0;transform:translateX(-1px);background:#fff0d6;box-shadow:0 0 4px #000b}
.knob{height:40px;width:40px;background:#f8e9cf;box-shadow:0 1px 8px #0006;display:grid;place-items:center;
 position:absolute;top:50%;left:1px;transform:translate(-50%,-50%);border-radius:50%;color:#18211b}
.knob svg{width:26px;height:26px}
.frame.solo{cursor:default}
.solo .blade,.solo .tag,[hidden]{display:none!important}
.toolbar{gap:14px;margin:14px 0 12px}
.switch{gap:0;flex-shrink:0}
.switch button{border-radius:0;margin-left:-1px;min-width:69px}
.switch button:first-child{border-radius:5px 0 0 5px;margin-left:0}
.switch button:last-child{border-radius:0 5px 5px 0}
.switch button[aria-pressed=true]{background:var(--accent);color:#182019;border-color:var(--accent);position:relative}
.switch button:focus-visible{z-index:1}
.guide{font-size:14px;flex:1;color:var(--dim)}
.pixels{color:var(--dim);white-space:nowrap}
#caption{font-size:16px;color:#e5e8df;margin:0 0 13px;line-height:1.45}
.controls{padding-top:12px;border-top:1px solid var(--rule);gap:14px}
.controls p{font-size:13px;color:var(--dim)}
select{max-width:48%;min-width:150px;padding:0 28px 0 12px;flex-shrink:0;white-space:nowrap;text-overflow:ellipsis}
option{background:var(--base);color:var(--text)}
.sr{position:absolute;clip-path:inset(50%);width:1px;height:1px;overflow:hidden}
body.wide{overflow:hidden}
body.wide main{width:100%;position:fixed;inset:0;margin:0;background:#080b09;display:flex;flex-direction:column;justify-content:center;
 align-items:center;padding:0 8px;z-index:10}
body.wide header,body.wide .controls,body.wide #caption,body.wide .guide{display:none}
body.wide .top,body.wide .toolbar,body.wide .frame{width:min(100%,calc((100dvh - 132px) * var(--ratio)))}
body.wide h1{font-size:19px}
body.wide .counter{display:none}
body.wide .top{padding:8px 0}
body.wide .toolbar{margin:8px 0}
@media(max-width:850px){.pixels{display:none}.guide{text-align:right}.toolbar{gap:10px}.top{padding:13px 0}}
@media(max-width:635px){
 main{width:94%;padding-top:16px}
 header small{font-size:10px;letter-spacing:.07em;max-width:43%}
 .top{gap:8px}.counter{font-size:11px}.right{gap:4px}
 button{padding:0 10px}.right button{width:40px;padding:0}.nextText{display:none}
 .tag{font-size:11px;top:7px;padding:4px 7px}.old{left:7px}.new{right:7px}
 .knob{width:32px;height:32px}.knob svg{width:22px;height:22px}
 .toolbar{flex-wrap:wrap;justify-content:space-between}
 .switch{flex:auto}.switch button{flex:1;min-width:55px}
 .guide{text-align:left;flex-basis:100%;order:3}
 .controls{align-items:flex-start;flex-direction:column;gap:10px}
 select{width:100%;max-width:100%}#caption{font-size:15px}
 body.wide .top,body.wide .toolbar,body.wide .frame{width:min(100%,calc((100dvh - 130px) * var(--ratio)))}
}
@media(max-height:500px) and (orientation:landscape){
 body.wide .top{display:none}
 body.wide .toolbar,body.wide .frame{width:min(100%,calc((100dvh - 58px) * var(--ratio)))}
 body.wide .toolbar{flex-wrap:nowrap}
}
</style></head>
<body>
<main>
<header><div class="brand">РАЙОН <span>1992</span></div><small>Сравнение версий &nbsp; / &nbsp; 0.16 и 0.17</small></header>
<div class="top">
  <div aria-live="polite"><div class="counter" id="counter"></div><h1 id="title"></h1></div>
  <div class="right" id="pager">
    <button class="icon" id="back" aria-label="Предыдущий план" title="Предыдущий план"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 5l-7 7 7 7"/></svg></button>
    <button id="next" aria-label="Сменить план" title="Сменить план"><span class="nextText">Сменить план</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M9 5l7 7-7 7"/></svg></button>
  </div>
</div>
<div class="frame" id="frame" role="slider" tabindex="0" aria-label="Доля кадра версии 0.16" aria-valuemin="0" aria-valuemax="100" aria-valuenow="50">
  <div id="layers"></div>
  <span class="tag old" id="old" aria-hidden="true">0.16</span>
  <span class="tag new" id="new" aria-hidden="true">0.17</span>
  <div class="blade" aria-hidden="true"><span class="knob"><svg viewBox="0 0 26 26"><path d="M9 8l-5 5 5 5m8-10 5 5-5 5"/></svg></span></div>
</div>
<div class="toolbar">
  <div class="switch" role="group" aria-label="Что показывать">
    <button data-mode="before" aria-pressed="false" title="Весь кадр 0.16">0.16</button>
    <button data-mode="both" aria-pressed="true">Сравнить</button>
    <button data-mode="after" aria-pressed="false" title="Весь кадр 0.17">0.17</button>
  </div>
  <p class="guide" id="guide">Тяните разделитель или используйте стрелки на клавиатуре.</p>
  <span class="pixels" id="pixels"></span>
  <button class="icon" id="expand" title="Увеличить кадр" aria-label="Увеличить кадр" aria-pressed="false">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path id="zoomMark" d="M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6"/></svg>
  </button>
</div>
<p id="caption" hidden></p>
<div class="controls">
  <select id="plans" aria-label="Выберите план"></select>
  <p>Исходные кадры игры. Фазы движения в двух запусках могут отличаться.</p>
</div>
<noscript>Для сравнения кадров откройте файл в браузере с включённым JavaScript.</noscript>
</main>
"""

SCRIPT = """
const el=id=>document.getElementById(id);
const frame=el('frame'), layers=el('layers'), plans=el('plans');
const modes=[...document.querySelectorAll('[data-mode]')];
let current=-1, position=50, mode='both', moving=null;
function draw(){
  const at=mode==='before'?100:mode==='after'?0:position;
  frame.style.setProperty('--at',at+'%');
  frame.setAttribute('aria-valuenow',Math.round(at));
  frame.setAttribute('aria-valuetext','0.16 — '+Math.round(at)+' %, 0.17 — '+(100-Math.round(at))+' %');
  const edge=at*frame.clientWidth/100;
  el('old').hidden=edge<96;
  el('new').hidden=frame.clientWidth-edge<96;
}
function setMode(m){
  mode=m;
  frame.classList.toggle('solo',m!=='both');
  modes.forEach(b=>b.setAttribute('aria-pressed',String(m===b.dataset.mode)));
  el('guide').textContent=m==='both'?'Тяните разделитель или используйте стрелки на клавиатуре.':
      'Весь кадр версии '+(m==='before'?'0.16':'0.17')+'. Для возврата нажмите «Сравнить».';
  frame.tabIndex=m==='both'?0:-1;
  frame.setAttribute('aria-disabled',String(m!=='both'));
  draw();
}
function show(index){
  const next=(index+shots.length)%shots.length;
  if(current===next)return;
  if(current>=0)el('pair'+current).content.append(...Array.from(layers.children));
  current=next;
  const s=shots[current];
  document.documentElement.style.setProperty('--ratio',s.width/s.height);
  layers.append(el('pair'+current).content);
  plans.value=String(current);
  const num=n=>String(n).padStart(2,'0');
  el('counter').textContent='ПЛАН '+num(current+1)+' / '+num(shots.length);
  el('title').textContent=s.title;
  el('caption').textContent=s.caption;
  el('caption').hidden=!s.caption;
  el('pixels').textContent=s.dimensions;
  draw();
}
function slide(x){
  position=Math.min(100,Math.max(0,x));
  draw();
}
function move(e){
  if(moving!==e.pointerId||mode!=='both')return;
  const r=frame.getBoundingClientRect();
  slide(100*(e.clientX-r.left)/r.width);
}
frame.addEventListener('pointerdown',e=>{
  if(!e.isPrimary||e.button!==0||mode!=='both')return;
  moving=e.pointerId;
  frame.setPointerCapture(moving);
  frame.focus({preventScroll:true});
  move(e);
});
frame.addEventListener('pointermove',move);
for(const name of ['pointerup','pointercancel','lostpointercapture']){
  frame.addEventListener(name,e=>{if(e.pointerId===moving)moving=null;});
}
frame.addEventListener('keydown',e=>{
  if(mode!=='both')return;
  const step=e.shiftKey?10:1;
  const keys={ArrowLeft:position-step,ArrowRight:position+step,ArrowDown:position-step,
             ArrowUp:position+step,PageUp:position+10,PageDown:position-10,Home:0,End:100};
  if(Object.prototype.hasOwnProperty.call(keys,e.key)){e.preventDefault();slide(keys[e.key]);}
});
function enlarge(on){
  document.body.classList.toggle('wide',on);
  const label=on?'Вернуться к странице (Esc)':'Увеличить кадр';
  el('expand').title=label;
  el('expand').setAttribute('aria-label',label);
  el('expand').setAttribute('aria-pressed',String(on));
  el('zoomMark').setAttribute('d',on?'M3 9h6V3m6 0v6h6m0 6h-6v6m-6 0v-6H3':'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6');
  draw();
}
el('expand').onclick=()=>enlarge(!document.body.classList.contains('wide'));
window.addEventListener('keydown',e=>{
  if(e.key==='Escape')enlarge(false);
  if(e.target===plans||e.ctrlKey||e.altKey||e.metaKey)return;
  if(e.key==='[')show(current-1);
  if(e.key===']')show(current+1);
});
window.addEventListener('resize',draw);
modes.forEach(button=>button.onclick=()=>{
  if(button.dataset.mode==='both'&&(mode==='both'||position===0||position===100))position=50;
  setMode(button.dataset.mode);
});
el('next').onclick=()=>show(current+1);
el('back').onclick=()=>show(current-1);
plans.onchange=()=>show(Number(plans.value));
el('pager').hidden=plans.hidden=shots.length===1;
shots.forEach((s,i)=>plans.add(new Option(String(i+1).padStart(2,'0')+'   '+s.title,String(i))));
show(0);
"""


def write_page(dest, pairs):
    """Encode blocks divisible by three so base64 padding only occurs at EOF."""
    dest.write(HEAD.encode("utf-8"))
    for i, (paths, meta) in enumerate(pairs):
        dest.write(f'<template id="pair{i}">'.encode("ascii"))
        for path, version in zip(paths, ("0.16", "0.17")):
            alt = escape(meta["title"] + " · " + version, quote=True)
            dest.write(f'<img draggable="false" alt="{alt}" src="data:image/png;base64,'.encode("utf-8"))
            with path.open("rb") as src:
                for block in iter(lambda: src.read(3 * 65536), b""):
                    dest.write(base64.b64encode(block))
            dest.write(b'">')
        dest.write(b"</template>\n")
    meta = json.dumps([p[1] for p in pairs], ensure_ascii=True).replace("<", "\\u003c")
    dest.write(("<script>\nconst shots=" + meta + ";\n" + SCRIPT + "</script></body></html>\n").encode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Сравнение двух версий «Район 1992» по парам кадров PNG.")
    parser.add_argument("-o", "--out", type=Path, help="Новый HTML-файл")
    parser.add_argument("--pair", action="append", required=True, nargs="+", metavar="КАДР",
                        help="PNG_0.16 PNG_0.17 ЗАГОЛОВОК [ПОДПИСЬ]. Путь можно задать как папка#номер.")
    parser.add_argument("--check", action="store_true", help="Проверить формат и пропорции без записи HTML.")
    args = parser.parse_args(argv)
    if not args.check and (not args.out or args.out.suffix.lower() != ".html"):
        parser.error("Нужен параметр -o с путём к новому файлу .html")
    try:
        pairs = [parse_pair(p) for p in args.pair]
        for i, (paths, meta) in enumerate(pairs, 1):
            print(f"{i:02} · {meta['title']} · {meta['dimensions']} · {paths[0].name} / {paths[1].name}")
        if args.check:
            return
        with args.out.open("xb") as target:
            write_page(target, pairs)
        print(args.out.resolve(), args.out.stat().st_size)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main(sys.argv[1:])
