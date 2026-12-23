"""Dry checks outside the editor. No map changes or package assumptions about order of compilation."""
from pathlib import Path
import math,sys,re,json,runpy
here=Path(__file__).parent.resolve()
proj=here.parents[1]/'lab17'/'Rayon1992'
src=(proj/'SourceArt'/'YardDriver17.dsl').read_text('utf-8-sig')
p=runpy.run_path(str(here/'patch.py'))
s=p['patch'](src)
assert s==p['patch'](s)
hud=(proj/'Content/Logic/BP_BlockHUD.uasset').read_bytes()
attrs=set(re.findall(r'BP_BlockHUD\.([\w]+)',s))
assert not [i for i in attrs if i.encode()+b'\0' not in hud], [i for i in attrs if i.encode()+b'\0' not in hud]
print('HUD variables',len(attrs))
rows={x[0]:x for x in map(json.loads,(here.parent/'scene17p.jsonl').read_text('utf8').splitlines())}
source=(here/'editor.py').read_text('utf8')
exec(source[source.index('    names=['):source.index('    cc=')].replace('    names','names'))
for name in names:
 row=rows[name]
 assert 12.5<=row[4][2]+row[5][2]<=19.6 and row[2]=='Cube',name
print('Low deck colliders',len(names))
for part in ['editor.py','patch.py','geometry17p.py','pose.py']:
 f=here/part
 compile(f.read_text('utf8'),str(f),'exec')
clip=json.loads((here/'shift.json').read_text('utf8'))
assert len(clip)==360
for index,f in enumerate(clip):
 assert all(abs(sum(x*x for x in q[3:7])-1)<1e-4 for q in f.values())
for steer in range(5):
 for gear in (-1,0,1,2,3,4):
  for nextgear in (-1,0,1,2,3,4):
   for sample in range(53):
    remain=.52-sample*.01
    slot=nextgear if remain<.26 else gear
    seek=steer*72+(slot+1)*12+min(remain, .52-remain)*42.307692
    assert 0<=seek<=359 and int(seek//12)==steer*6+slot+1
print('30 shift branches, 180 directional changes, 9540 seeks validated')
