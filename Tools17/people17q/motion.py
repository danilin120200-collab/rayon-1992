"""Capture the moving door handle with right hand and the laced bundle with left.
Use the same Victor skeleton and animation timing as the gameplay graph."""
import sys
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'act17c'))
from actions import *
here=Path(__file__).resolve().parent
def handle(t):
 swing=hump(t,.63,1.10,4.32,4.82)
 return add([-32.3,62.5,124.08],turn(axis(Z,-102*swing),[32.3,-4.3,0])),swing
def pose(t,taking):
 spot,swing=handle(t)
 lean=hump(t,.08,.56,4.80,5.18)
 grip=hump(t,.04,.61,4.82,5.2)
 close=hump(t,.385,.63,4.82,5.08)
 reach=hump(t,1.11,1.99,2.18,3.04)
 pull=hump(t,2.44,3.05,3.47,4.26)
 height=93.0-2.7*lean-.7*swing+1.23*reach
 torso=9.6*lean-6*swing+13.5*reach-2.45*pull
 f=stand(tilt=torso,yaw=12*lean-24*swing+11*reach,nod=13*lean+4*reach+7*pull,slide=-1.85*lean+4.2*swing-3*reach,h=height,roll=2*lean)
 pivot(f,'clavicle_r',Y,4.0*lean)
 pivot(f,'clavicle_r',Z,-5.0*lean)
 pivot(f,'clavicle_l',Z,10.0*reach)
 for s,d in sides:
  step=hump(t,.025,.44,4.91,5.19) if d==1 else 0
  foot(f,s,[d*13.7,d*5.2+6*step,8.85+1.6*4*step*(1-step)],d*4+step*4,0,[.18*d,1,0])
 digits(f,'r','open',grip)
 digits(f,'r','brush',close)
 q=handq(-1,lerp([.37,.94,.085],[-.96,.14,.075],swing),lerp([.94,-.37,.02],[.14,.96,.01],swing))
 arm(f,'r',-1,spot,q,[-.62-.30*swing,-.28,-1],[-8.75,3.55,0],grip,'handle')
 # Step a folded kit past the locker jamb before swinging left.
 gather=hump(t,.55,1.13,3.41,4.25) if taking else 1-gate(t,2.82,3.55)
 hold=hump(t,1.86,2.07,3.3,3.66) if taking else 1-gate(t,2.07,2.37)
 digits(f,'l','open',gather)
 digits(f,'l','brush',hold)
 standby=lerp([30,13,104],[18,33,119],gate(t,.54,1.22))
 chest=[14,31,130] if taking else [20,30,113]
 ready=lerp(standby,chest,gate(t,2.02,2.92))
 target=lerp(ready,[-7.4,67.6,136.0],reach)
 target[0]-=10.4*4*reach*(1-reach)
 target[2]+=3.45*4*reach*(1-reach)
 q=handq(1,lerp([-.66,.71,.12],[-.29,.95,.04],reach),[-.30,-.24,-.91])
 wrist,k=fk(f,'hand_l')
 palm=turn(inv(k),sub(fk(f,'middle_01_l')[0],wrist))
 arm(f,'l',1,target,q,[.87,-.57,-1],palm,gather,'cord')
 return f
if __name__=='__main__':
 report={}
 export.__globals__['out']=here
 for role in ['LockerTakeQ','LockerStoreQ']:
  fs=[pose(i/30,role=='LockerTakeQ') for i in range(157)]
  info=export(role,fs)
  for n in [0,30,40,52,60,64,78,87,97,118]:
   print(n,*(tuple(round(v,2) for v in fk(fs[n],b)[0]) for b in ('middle_01_l','middle_01_r')))
  report[role]=info
 (here/'timing.json').write_text(json.dumps(report,indent=2),'utf8')
