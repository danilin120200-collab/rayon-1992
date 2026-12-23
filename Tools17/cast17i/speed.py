"""Offline timing check for the hand-off from Wash to Brush in Victor's skeleton."""
from pathlib import Path
import math,sys,json
here=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(here.parent/'motion17'))
import rig
def read(n,force=None):
 p=here.parent/(force or 'act17e')/('keys_'+n+'.json')
 if not p.exists():p=here.parent/'act17c'/p.name
 return json.loads(p.read_text('utf8'))
def velocities(frames,bone):
 a=[rig.fk(f,bone)[0] for f in frames]
 return [0]+[round(rig.length(rig.sub(b,a)),3) for a,b in zip(a,a[1:])]
def test():
 for path in sorted((here.parent/'act17c').glob('keys*.json')):
  name=path.stem.split('_')[1]
  frames=read(name)
  p=[velocities(frames,b) for b in ('spine_05','neck_01','head','hand_l')]
  print(name,len(frames)-1,[(v.index(max(v)),round(max(v),2)) for v in p])
  if name=='BrushC':
   old=read(name,'act17c')
   print('CHANGED',[b for b in frames[0] if any(f[b]!=o[b] for f,o in zip(frames,old))])
   for i in [*range(64,len(frames))]:print(i,*[v[i] for v in p],[tuple(round(u,1) for u in rig.fk(frames[i],b)[0]) for b in ('head','hand_l')])
if __name__=='__main__':test()
