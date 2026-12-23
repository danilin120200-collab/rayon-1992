"""Independent check of phalanx/rim clearance at the shaft ring.
Uses sparse finger centre lines and pad proxies, not a skin collision model.
"""
from actions import *
import random
rows={}
def prepare(s,d):
 f=steering(0,fit=False)
 w,q=fk(f,'hand_'+s)
 for i,finger in enumerate(('index','middle','ring','pinky','thumb')):
  b=[finger+'_0%d_'%k+s for k in (1,2,3)]
  p1,q1=fk(f,b[0])
  rows[s,i]=(turn(inv(q),sub(p1,w)),qmul(inv(q),q1),f[b[1]][:3],f[b[1]][3:7],f[b[2]][:3],f[b[2]][3:7])
def points(s,d,i,a):
 p1,q1,o2,q2,o3,q3=rows[s,i]
 def tune(q,j):
  if i==4:return qmul(qmul(q,axis(Y,a[3+j])),axis(Z,a[j]))
  return qmul(q,axis(Z,a[j]))
 q1=tune(q1,0)
 p2=add(p1,turn(q1,o2));q2=qmul(q1,tune(q2,1))
 p3=add(p2,turn(q2,o3));q3=qmul(q2,tune(q3,2))
 p4=add(p3,turn(q3,[2.15*d,0,0]))
 return [p1,lerp(p1,p2,.5),p2,lerp(p2,p3,.5),p3,lerp(p3,p4,.5),p4]
def solve(s,d,key,show=False,only=None):
 # In the grip basis X is axial, Y is radial, Z is circumferential.
 dx,dy,tilt,roll=key[:4]
 def score(r):
  ax,rad,tan=r
  return math.hypot(math.hypot(17.5+rad*d,tan)-17.5,ax)-1.4
 q=qmul(axis(Y,tilt),axis(X,roll))
 off=[dx*d,dy*d,0]
 if show: print('trajectory',s,key)
 cost=.008*(tilt-14)**2+.02*(roll+7)**2+.8*(dx-8.8)**2+.8*(dy+3.4)**2
 for i in ([only] if only is not None else range(5)):
  a=key[4+3*i:7+3*i+(3 if i==4 else 0)]
  base=points(s,d,i,a)
  rel=[turn(q,sub(p,off)) for p in base]
  gaps=[score(p) for p in rel]
  if show:print(i,[round(v,2) for v in gaps],[[round(x*d,1) for x in p]for p in rel[::2]])
  # Maintain useful knuckle room, pad contact all the way around.
  for j,g in enumerate(gaps):
   minr=[1.1,.93,.87,.82,.78,.74,.66][j]
   cost+=75*min(0,g-minr)**2
   if i!=4:cost+=max(0,g-minr-.44)**2*1.7
  cost+=18*max(0,min(gaps[-3:])-.84)**2
  cost+=.002*sum(x*x for x in a)
  if i<4:
   cost+=2.6*max(0,rel[-1][1]*d+1.6)**2
   cost+=2.4*max(0,rel[-1][0]*d-1.6)**2
   cost+=2.4*max(0,1.9-rel[2][0]*d)**2
  else:
   cost+=min(0,-rel[-1][0]*d-.5)**2+min(0,-rel[-1][1]*d-.2)**2
 return cost
if __name__=='__main__':
 random.seed(1207)
 for s,d in sides:
  prepare(s,d)
  x=[8.9,-3.35,20,-7]+[0]*18
  best=list(x)
  score=solve(s,d,x)
  for ep in range(34):
   step=max(.035,1-ep*.03)
   for i in random.sample(range(len(x)),len(x)):
    src=x[i]
    for sign in (-1,1):
     v=src+sign*step*(.29 if i<2 else 4 if i<4 else 7)
     if i>=4 and abs(v)>28:continue
     x[i]=round(v,3)
     cost=solve(s,d,x)
     if cost<score:score=cost;best=list(x)
     x=list(best)
  solve(s,d,x,True)
  print(score,flush=True)
