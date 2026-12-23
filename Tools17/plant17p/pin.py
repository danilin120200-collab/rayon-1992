"""Calibrate digit curls to 17 mm steel-handled controls, in the local palm frame."""
import sys
from pathlib import Path
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'act17c'))
from grip import *
def scorepin(s,d,key,show=False):
 dx,dy,tilt,roll=key[:4]
 def score(r):
  ax,rad,tan=r
  return math.hypot(ax,rad)-1.7
 q=qmul(axis(Y,tilt),axis(X,roll))
 off=[dx*d,dy*d,0]
 cost=.008*(tilt-12)**2+.02*(roll+4)**2+.8*(dx-8.8)**2+.8*(dy+3.4)**2
 for i in range(5):
  a=key[4+3*i:7+3*i+(3 if i==4 else 0)]
  base=points(s,d,i,a)
  rel=[turn(q,sub(p,off)) for p in base]
  gaps=[score(p) for p in rel]
  if show:print(i,[round(v,2) for v in gaps])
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
random.seed(1712)
pin={}
for s,d in sides:
 prepare(s,d)
 x=[8.9,-3.35,20,-7]+[0]*18
 best=list(x)
 score=scorepin(s,d,x)
 for ep in range(38):
  step=max(.035,1-ep*.028)
  for i in random.sample(range(len(x)),len(x)):
   src=x[i]
   for sign in (-1,1):
    v=src+sign*step*(.29 if i<2 else 4 if i<4 else 7)
    if i>=4 and abs(v)>28:continue
    x[i]=round(v,3)
    cost=scorepin(s,d,x)
    if cost<score:score=cost;best=list(x)
    x=list(best)
 scorepin(s,d,x,True)
 print(s,x)
 pin[s]=x
(w/'pin.json').write_text(json.dumps(pin,indent=2)+'\n','utf8')
