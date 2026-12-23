"""Plant17P. Rebuild the four operators in Victor space, 30 Hz, with individual feed-lever radii."""
from pathlib import Path
import math,sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'crowd17f'))
from sessions import *
a.out=root
pin=json.loads((root/'pin.json').read_text('utf8'))
sizes=[[20.2,22.6],[21.8,24.6],[26.8,19.7],[19.9,23.6]]
def work(i,p):
 name,o,h,w,n,ctrl=workers[i]
 phase=p*T
 mixL=min(1.,max(0.,.7+.92*sin(phase+math.radians(87*i))))
 if i%2:mixL=1-mixL
 gaze=2*mixL-1
 # High-set mills need a near-upright worker with feet separated and a bent knee.
 f=stand(h=92.4+.27*sin(2*phase),tilt=(6.3 if i<2 else 3.2)+1.2*sin(2*phase)+1.1*gaze,nod=(8 if i<2 else 4)+3*cos(phase),roll=1.5*gaze,yaw=2.2*gaze,slide=1.6*gaze)
 pivot(f,'head',Z,-9*gaze)
 for j,(s,d) in enumerate(sides):
  x,y,z,mid,stroke,offset=ctrl[j]
  cyc=(3 if i%2==j else 4)
  theta=math.radians(mid+stroke*(mixL if j==0 else 1-mixL)*sin(cyc*phase+math.radians(offset)))
  L=sizes[i][j]
  g=[(o[0]-x)/w,(o[1]-y-L*cos(theta)-3)/h,(z-o[2]-L*sin(theta))/h]
  # Bridge of knuckles is parallel to the horizontal bar. Palm points down and inward.
  pitch=.10+.45*sin(theta)
  q=handq(d,[0.,cos(pitch),sin(pitch)],[0.,sin(pitch),-cos(pitch)])
  dx,dy,tilt,roll,*bend=pin[s]
  q=qmul(q,qmul(axis(Y,tilt),axis(X,roll)))
  arm(f,s,d,g,q,[d*.83,-.65,-1],[dx*d,dy*d,0],label=name+s)
  digits(f,s,'wheel')
  for k,finger in enumerate(('index','middle','ring','pinky','thumb')):
   for n in range(3):
    b=f'{finger}_0{n+1}_{s}'
    if finger=='thumb':locally(f,b,Y,bend[15+n])
    locally(f,b,Z,bend[3*k+n])
 return f
report={}
for i,(name,o,h,w,n,ctrl) in enumerate(workers):
 frames=[work(i,j/n) for j in range(n+1)]
 report[name]=export(name+'P',frames)
 assert report[name]['deltaDeg']<10 and max(report[name]['contactMaxCm'].values())<.2
(root/'motion.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
