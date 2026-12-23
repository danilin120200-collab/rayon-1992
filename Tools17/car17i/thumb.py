"""Calibrate bilateral opposable thumbs around the 35 cm steering wheel.
Offline FK, not a skin deformation test. No UE or game writes."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
SOURCE=HERE.with_name('act17c')
sys.path.insert(0,str(SOURCE))
from actions import *
import grip
def solve(s,d,show=False):
 grip.prepare(s,d)
 key=GRIP[s]
 q=qmul(axis(Y,key[2]),axis(X,key[3]))
 off=[d*key[0],d*key[1],0]
 def rel(i,trial):
  return [mul(turn(q,sub(p,off)),d) for p in grip.points(s,d,i,trial)]
 def gap(p):
  x,y,z=p
  return math.hypot(math.hypot(17.5+y,z)-17.5,x)-1.4
 other=sum((rel(j,key[4+3*j:7+3*j]) for j in range(4)),[])
 ref=key[-6:]
 def loss(trial,verbose=False):
  line=rel(4,trial)
  gaps=[gap(x) for x in line]
  clearance=min(length(sub(p,x)) for x in line for p in other)
  if verbose:
   print(s,'thumb',trial)
   print('near finger',round(clearance,2),'rim clearance',[round(g,2) for g in gaps])
   print('base to tip',[[round(x,2) for x in p]for p in line[::2]])
  # Pad wraps over the visible driver side, tip inside the rim. Avoid
  # collision with the index knuckle and preserve proximal articulation.
  return (sum((x-r)**2 for x,r in zip(trial,ref))*.004
   +sum(max(0,r-g)**2 for r,g in zip((1.1,1.1,1.03,1.,.96,.89,.82),gaps))*170
   +max(0,1.85-clearance)**2*100
   +min(0,.1-line[3][1])**2*5
   +length(sub(line[-1],[-1.95,-2.16,-3.84]))**2*3
   +length(sub(line[4],[-3.4,-1.45,-3.9]))**2
   +max(0,gaps[-1]-.92)**2*80)
 if show:loss(ref,True)
 best=min((loss(t),t) for t in (ref,[0]*6,[-20,0,0,0,0,0],[20,0,0,0,0,0],[-10,0,0,-20,0,0],[20,0,0,-20,0,0],[0,0,0,20,0,0]))
 for step in (16,8,4,2,1,.5,.25):
  for _ in range(14):
   last=best
   for j in range(6):
    for sign in (-1,1):
     t=best[1][:]
     t[j]=round(t[j]+step*sign,3)
     if abs(t[j])<=(36,22,18,42,18,20)[j]:best=min(best,(loss(t),t))
   if last==best:break
 if show:loss(best[1],True)
 return best[1]
if __name__=='__main__':
 for s,d in sides:solve(s,d,True)
