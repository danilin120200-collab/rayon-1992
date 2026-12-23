"""Victory, rest and traversal clips for the same capsule-driven MetaHuman."""
from special17 import *
def hold(f,s,d,goal,forward,palm,pole,grip=.0,center=True):
 x=mul(unit(forward),d)
 y=unit(sub(palm,mul(x,dot(x,palm))))
 q=fromxy(x,mul(y,-d))
 if center:goal=sub(goal,turn(q,[7.8*d,-2.8*d,0]))
 ik(f,'upperarm_'+s,'lowerarm_'+s,'hand_'+s,goal,pole,q)
 for j,finger in enumerate(('index','middle','ring','pinky')):
  for k in (1,2,3):
   b=f'{finger}_0{k}_{s}'
   f[b][3:7]=unit(mesh[b][3:7])
   locally(f,b,Z,-([40,47,37][k-1]+j)*grip)
 locally(f,'thumb_01_'+s,Z,18*grip)
 locally(f,'thumb_02_'+s,Y,-14*grip)
def sit(driver):
 result=[]
 for i in range(90):
  p=i/90
  f=gaitbase(.23,.05)
  f['pelvis'][:3]=[0,0,55]
  f['pelvis'][3:7]=unit(mesh['pelvis'][3:7])
  pivot(f,'pelvis',X,8.5 if driver else 5.5)
  trunk(f,tilt=(3.5 if driver else 14)+.74*sin(T*p),nod=(4 if driver else .7)+1.2*sin(T*p+.7),gaze=2.5*sin(T*p-.4))
  for s,d in sides:
   if driver:
    foot(f,s,[d*14,69.5+d,28],0,17,[.18*d,.25,1])
    # Hub (-43.2,34.5,93.2); pelvis (-4,34,55); Block16 rimPoint[LR].
    grip=[.5+19.1602*d,43.3668,98.3957]
    hold(f,s,d,grip,[0,1,-.28],[-d,0,-.12],[d*.63,-.18,-1],.81)
   else:
    foot(f,s,[d*20,42+d*4,8.85],d*3,0,[.23*d,.88,1])
    hold(f,s,d,[d*16.5,31,67],[d*-.23,1,-.16],[0,0,-1],[d*.73,-.84,-1],.08)
  result.append(f)
 return result+[copy(result[0])]
def crouch(moving):
 result=[]
 n=30 if moving else 90
 for i in range(n):
  p=i/n
  f=gaitbase(p if moving else .22,.31 if moving else .05)
  f['pelvis'][:3]=[(2.5 if moving else .45)*sin(T*p),-7,62+(1.6*cos(T*2*p) if moving else .4*cos(T*p))]
  trunk(f,tilt=28+.82*sin(T*p),nod=-17,gaze=1.65*sin(T*p+.4))
  for s,d in sides:
   phase=(p+(0 if d>0 else .5))%1
   swing=max(0,(phase-.58)/.42)
   h=sin(pi*swing)**2 if moving else 0
   depth=19.5+72*(smooth(swing)-phase) if moving else d*7
   foot(f,s,[d*(14+1.4*h),depth,8.85+h*8.2],0,-6*h,[.34*d,1,0])
   hold(f,s,d,[d*(26.5+2*h),23+(-depth*.59 if moving else -6*d),77+2*sin(T*p)*d],[.12*d,.78,-1],[-d,0,0],[d,-1,-1],.16,False)
  result.append(f)
 return result+[copy(result[0])]
def box():
 result=[]
 for i in range(60):
  p=i/60
  f=gaitbase(.2,.04)
  f['pelvis'][:3]=[1.45*sin(T*p),-.8,85+1.8*cos(2*T*p)]
  pivot(f,'pelvis',Z,13)
  trunk(f,tilt=8,yaw=4+2*sin(T*p),nod=4,gaze=-16)
  for s,d in sides:
   foot(f,s,[17*d,18*d,8.85],8 if d>0 else 21,0,[.2*d,1,0])
   hold(f,s,d,[14*d,30+d*7,146+1.8*sin(T*p*d)],[0,.35,1],[-d,-.14,.11],[d*.46,-.1,-1],.97,False)
  result.append(f)
 return result+[copy(result[0])]
def air(jump):
 result=[]
 n=24 if jump else 30
 for i in range(n):
  p=i/n
  lift=sin(pi*p)**2 if jump else .43+.08*sin(T*p)
  f=gaitbase(.2,.2)
  f['pelvis'][:3]=[0,-2,92+1.45*lift]
  trunk(f,tilt=4*lift,nod=-3*lift if jump else 6)
  for s,d in sides:
   foot(f,s,[d*13,d*(8+10*lift)-11*lift,9+(22+7*d)*lift],0,-18*lift)
   hold(f,s,d,[d*(32+(22 if jump else 31)*lift),17-d*17*lift,101+31*lift],[d*.5,.53,-1],[-d,-.5,-.4],[d*.52,-1,-.52],.13,False)
  result.append(f)
 return result+[copy(result[0])]
def make():
 clips={'Driver':sit(True),'Bench':sit(False),'Crouch':crouch(False),'CrouchWalk':crouch(True),'Box':box(),'Jump':air(True),'Fall':air(False)}
 produce(clips)
if __name__=='__main__':make()
