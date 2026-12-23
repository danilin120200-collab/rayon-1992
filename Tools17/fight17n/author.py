"""Direct animation authoring for the Victor mesh in the production rig.
Axes are +Y forward, +X left, +Z up in cm. All contacts are on the
0.20 s gameplay event in BP_BlockHUD, before the damped bag swing.
Run from the work tree. The outputs are re-baked by the game build.
"""
import sys
from pathlib import Path
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent/'act17c'))
import actions as a
from actions import *
a.out=src

def glove(f,s,d,goal,extension=0.,wide=0.,under=0.,bracing=False):
 # Two-segment IK to the padding at +9.2 cm (same socket as Kit17G).
 # Include hand in radius to keep wrist collinear with lower arm.
 start=fk(f,'upperarm_'+s)[0]
 ray=sub(goal,start)
 A=length(f['lowerarm_'+s][:3])
 B=length(f['hand_'+s][:3])+9.2
 U=unit(ray)
 L=max(abs(A-B)+.2,min(length(ray),A+B-.55))
 pole=[d*(.43+.58*extension+.88*wide),-.49,-1+.48*extension+.53*wide-.38*under]
 if bracing:pole=[d*.11,-.86,-1.]
 V=unit(sub(pole,mul(U,dot(U,pole))))
 along=(L*L+A*A-B*B)/(2*L)
 perp=sqrt(max(0.,A*A-along*along))
 tangent=unit(sub(mul(U,L-along),mul(V,perp)))
 normal=lerp([-.9*d,-.28,0.],[-.35*d,-.04,-.96+1.06*under],extension)
 if bracing:normal=[-d,-.34,.1]
 q=handq(d,tangent,normal)
 arm(f,s,d,add(start,mul(U,L)),q,pole,[9.2*d,0.,0.],label='mitt')
 digits(f,s,'brush')
 return add(start,mul(U,L))

def legs(f,targets):
 # Drop pelvis only if the longest leg approaches full extension.
 for s,(goal,yaw,pitch,pole) in targets.items():
  hip=fk(f,'thigh_'+s)[0]
  reach=length(f['calf_'+s][:3])+length(f['foot_'+s][:3])-.37
  z=goal[2]+sqrt(max(0.,reach**2-(hip[0]-goal[0])**2-(hip[1]-goal[1])**2))
  f['pelvis'][2]+=min(0.,z-hip[2])
 for s,args in targets.items():foot(f,s,*args)

def fighter(hand=1,style=0,t=0.,sway=0.,duck=0.,block=0.,ready=1.,partner=False):
 hook=style in (1,4)
 body=style in (2,4)
 upper=style==3
 # Distinct loading, elbow speed, short compression and controlled recoil.
 e=hump(t,.044 if hook else .022,.2,.216,.463 if upper else .428)
 wind=hump(t,0,.064,.064,.158)
 rotate=hump(t,.008,.179,.22,.49)
 arc=sin(pi*e)
 left=rotate if hand>0 else 0.
 right=rotate-left
 press=abs(duck)
 absorb=abs(block)
 swivel=8+19*left-32*right+hand*hook*9*rotate-5*hand*wind-5.8*duck+5*block
 f=stand(h=84.7+.91*sway-1.6*rotate-4.1*rotate*body-2.7*wind*upper-5.4*press-1.3*absorb,
         tilt=6.4+4.5*rotate+5*rotate*body-2.3*absorb+6*press,roll=-2.3*sway+8*duck+4.8*block-1.4*rotate*hand,
         yaw=swivel,slide=2*sway+4.5*duck+1.2*rotate*hand+2*block,nod=2+2.6*press+3*absorb)
 f['pelvis'][1]=2+9.6*rotate-2.85*press-2.4*absorb-1.48*wind
 # Keep the lead foot planted. On rear shots the heel rises around
 # the ball joint instead of dragging the whole shoe across the mat.
 feet={}
 for s,d in sides:
  angle=-8.0 if d>0 else 29.
  heel=right if d<0 else .30*left*hook
  yaw=angle-13*heel if d<0 else angle+14*heel
  pitch=-14*heel
  base=[d*14.1,d*21.55,9.12]
  arm0=turn(fk(mesh,'foot_'+s)[1],mesh['ball_'+s][:3])
  target=add(base,sub(turn(axis(Z,angle),arm0),turn(qmul(axis(Z,yaw),axis(X,pitch)),arm0)))
  feet[s]=(target,yaw,pitch,[d*.29,1,0])
 legs(f,feet)
 for s,d in sides:
  ex=e if d==hand else 0.
  aim=1. if d==hand else 0.
  blockHand=max(0.,-block*d)
  guard=[d*(15.1-2.2*press-2*absorb)+2.4*sway+7*duck,34.8+2.55*d-2.6*absorb-1.5*press,
         144.1+2*sway-1.4*d+5.7*blockHand-2.4*press+3.1*e*(1-aim)]
  guard[1]-=2.1*wind*aim
  guard[2]-=5.1*wind*aim*(1+upper)
  # Bag axis is 104 cm from stance mark. At a 20.8 cm radius its near
  # surface is at 83.2 cm. Outer end cap projects 13.8 cm beyond grip.
  goal=[d*(14.2 if hook else 6.7),74.5 if hook else 72.62 if body else 74.2 if upper else 73.16,117.7 if body else 147.1 if not upper else 144.8]
  if partner:goal=[d*9.,73.4,147.2]
  target=lerp(guard,goal,ex)
  target[0]+=d*aim*arc*(18.1 if hook else 3.7)
  target[2]+=aim*arc*(-17.5 if upper else 1.65 if hook else .78)
  if upper:target[1]+=aim*arc*3.1
  glove(f,s,d,target,ex,ex*hook,ex*upper)
 return f

def ropes(t):
 # The canvas is at z=70. Flexed rope centre heights at the crossing are
 # 29,44,143,151.5 relative to the deck (2.3 cm rope radius).
 # Enter at -45 cm, move head first, clear one leg at a time, exit +45.
 push=hump(t,.025,.345,1.53,2.1)
 duck=hump(t,.24,.535,1.45,2.12)
 lower=hump(t,.158,.477,1.58,2.2)
 load=hump(t,.18,.58,.77,1.19)
 unload=hump(t,.94,1.39,1.66,2.18)
 lead=gate(t,.54,1.11)
 follow=gate(t,1.29,1.90)
 l=hump(t,.37,.65,.82,1.12)
 r=hump(t,1.16,1.42,1.66,1.96)
 y=-45.-6.*hump(t,.11,.39,.39,.8)+10.*gate(t,.45,.71)+61.*gate(t,.75,1.67)+19.*gate(t,1.65,2.34)
 f=stand(h=92.5-19.8*lower-5.3*duck,tilt=2.+50*duck,roll=2.5*(unload-load),yaw=8*load-8*unload,slide=-7.6*load+7.6*unload,nod=3.-16*duck)
 f['pelvis'][1]=y
 feet={'l':([13.5+5*l,-33.+69.*lead+16*gate(t,1.98,2.36),9.2+56*l],-5-17*l,3*l,[.14+1.24*l,.97,.86*l]),
       'r':([-13.5-5*r,-54.+13*gate(t,.78,1.14)+79.*follow,9.2+56*r],10+22*r,-2*r,[-.12-1.42*r,.94,.62*r])}
 legs(f,feet)
 for s,d in sides:
  grasp=hump(t,.015+(.03 if d<0 else 0),.32,1.14+.09*d,1.75+.09*d)
  held=[d*39, -3+6*gate(t,.78,1.21),106+28.6*gate(t,.1,.45)]
  rest=[d*(30+6*duck),y+17+27*duck,91+6*duck]
  # Release on the crossing side. The glove passes below the raised rope.
  target=lerp(rest,held,grasp)
  target[2]+=5*sin(pi*grasp)
  target[0]+=d*18*sin(pi*grasp)*gate(t,1.05,1.42)
  glove(f,s,d,target,gate(t,1.23,1.85),bracing=True)
 return f

def stabilize(fs):
 # Transport orientation from the preceding frame. Keep elbow, wrist and
 # mitt tangent fixed while retaining a stable palm roll at the rope.
 for s,d in sides:
  target=[unit(sub(fk(f,'hand_'+s)[0],fk(f,'lowerarm_'+s)[0])) for f in fs]
  for bone,end in [('upperarm_'+s,'lowerarm_'+s),('lowerarm_'+s,'hand_'+s)]:
   previous=None
   for i,f in enumerate(fs):
    p,q=fk(f,bone)
    v=unit(sub(fk(f,end)[0],p))
    if end.startswith('hand'):v=target[i]
    if previous:
     q=qmul(rotlink(previous,v),prior)
     place(f,bone,q)
    previous,prior=v,q
  for f in fs:f['hand_'+s][3:7]=mesh['hand_'+s][3:7]
def compact(fs,rounds=.2):
 # Damp isolated arm rotation spikes without moving the chosen goals.
 for i in range(1,len(fs)-1):
  for b in ('lowerarm_l','lowerarm_r'):
   if abs(dot(fs[i][b][3:7],fs[i-1][b][3:7]))<.82 and abs(dot(fs[i-1][b][3:7],fs[i+1][b][3:7]))>.95:
    s=b[-1]; q=fk(fs[i],'hand_'+s)[1]
    fs[i][b][3:7]=qmix(fs[i-1][b][3:7],fs[i+1][b][3:7],.5)
    place(fs[i],'hand_'+s,q)

def approach(t):
 # Partner uses three short shuffles. PairStep changes at .87/s in and .65/s out.
 origin=222*t
 sway=sin(6*pi*t)
 f=fighter(sway=.42*sway)
 f['pelvis'][2]-=1.12*abs(sway)
 feet={}
 for s,d in sides:
  a=.0 if d>0 else .085
  x=(t-a)*3.
  swing=sin(pi*min(1.,max(0.,(x%1)/.745)))**2 if t>=a else 0.
  # Overlap the two weight transfers so the legs never overextend.
  pos=74.*sum(gate(t,a+i/3.,a+i/3.+.2483333333) for i in range(3))
  feet[s]=([d*13.8, d*21.55+pos-origin,9.12+5.6*swing],-8 if d>0 else 29,-4*swing,[d*.24,1,0])
 legs(f,feet)
 return f

def main():
 report={}
 # Time tables share frame-exact edges. There is no automatic playback
 # across action boundaries. HUD time selects each sample in the driver.
 fs=[fighter(sway=sin(T*i/60)) for i in range(61)]
 fs.extend(mix(idle[0],fighter(),gate(i,0,11)) for i in range(12))
 fs += [copy(fs[-1]) for _ in range(17)]
 fs.extend(fighter(duck=i/30.-1.) for i in range(61))
 fs.extend(copy(fs[-1]) for _ in range(29))
 for style in range(5):
  for d in (1,-1):
   fs.extend(fighter(d,style,k/30.) for k in range(18))
 assert len(fs)==360
 report['GloveRoundN']=export('GloveRoundN',fs)
 fs=[ropes(k/30) for k in range(75)]
 stabilize(fs)
 report['GloveRopesN']=export('GloveRopesN',fs)
 fs=[approach(i/60) for i in range(61)]
 fs.extend(fighter(hand=-1 if i<30 else 1,t=.20*abs(i-30)/30.,partner=True) for i in range(61))
 fs.extend(fighter(block=i/30.-1.) for i in range(61))
 fs.extend(fighter(sway=.64*sin(T*i/60)) for i in range(61))
 report['GlovePartnerN']=export('GlovePartnerN',fs)
 (src/'analysis.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()
