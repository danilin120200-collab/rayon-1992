"""Sample a right hand travelling to the actual HandWheelOctober07 centre badge.
Keep the opposite driver's grip, steering and pedals from the P2 driver data.
"""
import sys,json,math
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'vaz17p'))
from pose import *
here=Path(__file__).resolve().parent
centre=[HUB[1]-34,-HUB[0]-4,HUB[2]]
def tip(f,name):
 pos,q=fk(f,name+'_03_r')
 return add(pos,turn(q,[-2.15,0.,0.]))
def rimdist(p):
 x,y,z=sub(p,centre)
 return math.hypot(math.hypot(x,.37*y+.929*z)-17.5,.929*y-.37*z)-1.4
def solve(f,steer,i):
 p=gate(i,0.,9.)
 hand,raw=fk(f,'hand_r')
 wheel=axis([0,-.929,.37],28*steer)
 # Tip of the index touches the horn logo on the pad, fingers naturally curled.
 goal=add(centre,turn(wheel,[0.,-5.77,.6]))
 if i:
  digits(f,'r','press',gate(i,0.,6.0))
  q=handq(-1,[.65,.73,.02],[-.04,.02,-1.])
  q=qmul(q,axis(X,9))
  fp,q0=fk(f,'hand_r')
  v=turn(inv(q0),sub(tip(f,'index'),fp))
  arc=mul([-.8,-9.6,4.2],4*p*(1-p))
  point=add(lerp(hand,sub(goal,turn(q,v)),p),arc)
  if i>1:arm(f,'r',-1,point,qmix(raw,q,p),lerp([-.68,-.22,-1],[-.54,-.84,-1],p),[0,0,0])
 return goal
def make():
 fs=legs('DriverC')
 clip=[]; dev=[]; stats=[]
 for n in range(0,61,15):
  for i in range(10):
   f=copy(fs[n])
   goal=solve(f,n/30.-1,i)
   for b in bones:
    q=unit(f[b][3:7])
    if clip and dot(q,clip[-1][b][3:7])<0:q=mul(q,-1)
    f[b][3:7]=q
    if i:dev.append((round(math.degrees(2*math.acos(min(1.,abs(dot(f[b][3:7],clip[-1][b][3:7]))))),1),b,i,n))
   clip.append(f)
   tips=[tip(f,b)for b in ('index','middle','ring','pinky','thumb')]
   delta=length(sub(goal,tips[0]))
   points=tips+[fk(f,b+'_0%d_r'%j)[0]for b in ('index','middle','ring','pinky','thumb') for j in (1,2,3)]
   gap=min(map(rimdist,points))
   pad=min((centre[1]-u[1] for u in points if abs(u[0]-centre[0])<9 and abs(u[2]-centre[2])<5),default=100.)
   if i==9 or n==30:print(n,i,round(gap,2),round(delta,2),round(pad,2),[[round(k,2)for k in u]for u in tips[:3]])
   assert length(sub(fk(f,'hand_l')[0],fk(fs[n],'hand_l')[0]))<0.0001
   stats.append([n,i,delta,gap,pad])
 print('max step',max(dev),'min rim',min(r[3]for r in stats),'min pad',min(r[4]for r in stats))
 assert max(s[2]for s in stats if s[1]==9)<.05
 (here/'hornpose.json').write_text(json.dumps(clip,separators=(',',':'),allow_nan=False),'utf8')
 (here/'fit.json').write_text(json.dumps(dict(columns=['steerFrame','pressFrame','indexToTargetCm','minimumSampleToRimCm','minBadgePlaneCm'],data=stats,peakRotationStep=max(dev)),indent=2),'utf8')
if __name__=='__main__':make()
