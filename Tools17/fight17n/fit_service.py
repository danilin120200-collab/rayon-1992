"""Calibrate fingers around Socket134 1.18 cm rubber grip, in hand space."""
from bonnet import *
def bend_err(d,f,s,finger,vec):
 q=axis(Y,-25.)
 x=turn(q,mul(Z,d))
 p=[d*(8.56 if d>0 else 8.27),-3.13*d,0.]
 w=[0.,0.,0.]
 turn0=[0.,0.,0.,1.]
 nodes=[]
 j=0
 if finger!='thumb':
  meta=f[finger+'_metacarpal_'+s]
  w=meta[:3]
  turn0=meta[3:7]
 for n in range(1,4):
  b=finger+'_0'+str(n)+'_'+s
  bone=f[b]
  w=add(w,turn(turn0,bone[:3]))
  nodes.append(w)
  turn0=qmul(turn0,bone[3:7])
  for k in (X,Y,Z):
   if vec[j]:turn0=qmul(turn0,axis(k,vec[j]))
   j+=1
 nodes.append(add(w,turn(turn0,[d*1.88,0.,0.])))
 score=0.
 clear=[]
 for i,(l,r) in enumerate(zip(nodes,nodes[1:])):
  pts=[]
  for j in range(6):
   ray=sub(lerp(l,r,j*.2),p)
   pts.append(length(sub(ray,mul(x,dot(x,ray)))))
  clearance=min(pts)
  clear.append(round(clearance,2))
  target=(2.23,2.14,2.01)[i] if finger=='thumb' else (2.12,2.0,1.91)[i]
  score+=max(0.,target-clearance)**2*6.
  score+=max(0.,clearance-target)**2*.9
 score+=sum(v*v for v in vec)*.0004
 # Turn fingertips toward the handle, avoid splaying sideways into neighbors.
 if finger=='thumb':
  score+=(nodes[-1][1]*d+5.25)**2*.85
  score+=(nodes[-1][0]*d-8.2)**2*.3
  score+=(nodes[-1][2]*d+3.1)**2*.12
 else:
  score+=max(0.,nodes[-1][1]*d+4.9)**2*.5
  score+=max(0.,abs(nodes[-1][2]-nodes[0][2])-1.25)**2*.40
 return score,clear
if __name__=='__main__':
 results={1:{},-1:{}}
 for s,d in sides:
  f=stand();digits(f,s,'brush')
  for finger in ('index','middle','ring','pinky','thumb'):
   v=[0]*9
   score=lambda v:bend_err(d,f,s,finger,v)
   for step in (8,4,2,1):
    for iteration in range(4):
     for i in range(9):
      if finger!='thumb' and (i%3==0 or i in (4,7)):continue
      limit=26 if finger=='thumb' else 17 if i%3==2 else 7
      v=min((v[:i]+[t]+v[i+1:] for t in (v[i]-step,v[i],v[i]+step) if abs(t)<=limit),key=score)
   for j in range(3):results[d][finger+'_0'+str(j+1)]=v[j*3:j*3+3]
   print(d,finger,score([0]*9),score(v))
 print(repr(results))
