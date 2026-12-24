"""Autonomous regression checks, run after motion.py --all and the Blender fit pass."""
from pathlib import Path
import json,sys
import patch
import motion as m
p=Path(__file__).parent
def read(name):return json.loads((p/(name+'.json')).read_text('utf8'))
def check():
 src=p.parents[1]/'lab17/Rayon1992/SourceArt'
 h,d=[(src/(name+'.dsl')).read_text('utf8')for name in ['Block16','YardDriver17']]
 if '17R.Horn.Cancel' not in d:h,d=patch.apply(h,d)
 assert all(v.count('(')==v.count(')') for v in [h,d])
 assert '/Game/Sound/Horn14.' not in h
 assert d.index('(bind shifting17P')<d.index('(bind hornBusy17R')<d.index('17R.Horn.Cancel')<d.index('/Game/Sound/Horn17N.')
 assert len(read('nails'))==10
 assert all('Nail17R_'+k in d for k in read('nails'))
 for name,n in [('HornR',50),('ShiftR',360),('BoardLeftR',61),('BoardRightR',61),('RadioR',18),('DriverR',61)]:
  assert d.count('A17_'+name)==3
  frames=read(name)
  assert len(frames)==n
  assert max(abs(m.length(f[b][3:7])-1.)for f in frames for b in f)<1e-5
  if name.startswith('Board'):
   driver=read('DriverR')[30]
   delta=max((m.length(m.sub(m.fk(frames[-1],b)[0],m.fk(driver,b)[0])),b) for b in driver)
   print(name,'seat transition max cm',delta)
   assert delta[0]<.2
   data=read(name+'Hits')
   invalid=[(i,k)for i,hits in data.items()for k in hits if not k.endswith('Seven0') or k.startswith('head_')]
   print(name,'collisions outside soft seat contact',invalid)
   assert not invalid
  if name=='HornR':
   delta=[]
   for n in range(5):
    hand,rot=m.fk(frames[n*10+9],'hand_r')
    point=m.add(hand,m.turn(rot,m.PALM))
    wheel=m.axis([0,-.929,.37],28*(.5*n-1))
    goal=m.add(m.centre,m.turn(wheel,[0.,-5.77,.6]))
    delta.append(m.length(m.sub(point,goal)))
   print('Maximum palm gap cm',max(delta))
   assert max(delta)<.01
if __name__=='__main__':check()
