"""17R gym. Units centimetres, +Y forward, +X left, 30 Hz."""
from pathlib import Path
import runpy,sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'act17c'))
from actions import *
fight=runpy.run_path(str(ROOT.parent/'fight17n'/'author.py'))
export.__globals__['out']=ROOT
legs,glove,stabilize,fighter,approach=(fight[k] for k in ('legs','glove','stabilize','fighter','approach'))

def locker(t,taking):
 # Take fingers off the pull and slip around the FREE edge. Trying to hold
 # the handle through a 102-degree sweep puts the forearm through steel.
 swing=hump(t,.63,1.10,4.32,4.82)
 lean=hump(t,.08,.56,4.80,5.18)
 leanQ=hump(t,1.11,1.99,2.18,3.04)
 pull=hump(t,2.44,3.05,3.47,4.26)
 height=93.0-2.7*lean-.7*swing+1.23*leanQ
 torso=9.6*lean-6*swing+13.5*leanQ-2.45*pull
 f=stand(tilt=torso,yaw=12*lean-24*swing+11*leanQ,nod=13*lean+4*leanQ+7*pull,slide=-1.85*lean+4.2*swing-3*leanQ,h=height,roll=2*lean)
 pivot(f,'clavicle_r',Y,4.0*lean)
 pivot(f,'clavicle_r',Z,-5.0*lean)
 pivot(f,'clavicle_l',Z,10.0*leanQ)
 for s,d in sides:
  step=hump(t,.025,.44,4.91,5.19) if d==1 else 0
  foot(f,s,[d*13.7,d*5.2+6*step,8.85+1.6*4*step*(1-step)],d*4+step*4,0,[.18*d,1,0])
 reach=hump(t,.035,.60,4.81,5.20)
 release=hump(t,.715,.922,4.51,4.735)
 clear=hump(t,.71,.815,.9,1.022)+hump(t,4.4,4.54,4.63,4.75)
 free=hump(t,.96,1.58,3.83,4.42)
 hinge=[-32.3,62.5,124.08]
 place=add(hinge,turn(axis(Z,-102*swing),[32.3+15.*release,-5.7+6.6*release-6.*clear-1.6*(1.-release),0]))
 place=lerp(place,[-27,10,89],free)
 # Neutral digit pose before grip and release. Follow a non-crossing
 # wrist path around the edge with fingers pointing forward when open.
 for bone in bones:
  if bone.endswith('_r') and bone.startswith(('index','middle','thumb','ring','pinky')):
   f[bone]=list(mesh[bone])
 digits(f,'r','open',reach)
 digits(f,'r','brush',(1.-release)*hump(t,.375,.63,4.8,5.06))
 q=handq(-1,lerp([.37,.94,.085],[-.56,.84,-.04],release),lerp([.94,-.37,.02],[.84,.56,.11],release))
 q=qmix(q,handq(-1,[.16,.46,-.89],[.97,.1,.22]),free)
 arm(f,'r',-1,place,q,[-.54,-.57,-.62],[-8.75,3.55,0],reach,'right_edge')
 # Lift the lace off the hook, reverse this arc when returning the gloves.
 gather=hump(t,.55,1.13,3.41,4.25) if taking else 1-gate(t,2.82,3.55)
 hold=hump(t,1.75,1.96,3.3,3.66) if taking else 1-gate(t,2.10,2.33)
 for bone in bones:
  if bone.endswith('_l') and bone.startswith(('index','middle','thumb','ring','pinky')):
   f[bone]=list(mesh[bone])
 digits(f,'l','open',gather)
 digits(f,'l','brush',hold)
 standby=lerp([30,13,104],[18,33,119],gate(t,.54,1.22))
 chest=[14,31,130] if taking else [20,30,113]
 ready=lerp(standby,chest,gate(t,2.02,2.92))
 stretch=hump(t,1.11,1.93,2.21,3.04)
 aim=lerp(ready,[-11.8,70.7,136.],stretch)
 aim[0]-=7.1*4*stretch*(1-stretch)
 aim[2]+=3.45*4*stretch*(1-stretch)
 aim[2]+=3.4*(hump(t,2.085,2.23,2.37,2.57) if taking else hump(t,1.59,1.78,1.84,1.965))
 q=handq(1,lerp([-.66,.71,.12],[-.29,.95,.04],stretch),[-.30,-.24,-.91])
 wrist,k=fk(f,'hand_l')
 gripPoint=lerp(fk(f,'middle_02_l')[0],fk(f,'thumb_03_l')[0],.5)
 palm=turn(inv(k),sub(gripPoint,wrist))
 arm(f,'l',1,aim,q,[.87,-.57,-1],palm,gather,'glove_cord')
 return f

def thread(t):
 # A split step along the apron, lead foot over the second rope, then
 # shoulders and hips, trailing knee/foot last. All targets relative to
 # the rope plane. Tension is controlled by the original HUD curve.
 side=hump(t,.015,.51,1.81,2.4)
 duck=hump(t,.39,.79,1.52,2.03)
 load=hump(t,.03,.35,.76,1.17)
 unload=hump(t,1.00,1.4,1.9,2.31)
 lead=gate(t,.38,.91)
 trail=gate(t,1.5,2.06)
 l=hump(t,.28,.53,.74,1.)
 r=hump(t,1.42,1.66,1.849,2.15)
 y=-45.+13.*gate(t,.04,.4)+10.*gate(t,.59,.9)+43.*gate(t,.87,1.48)+12.*gate(t,1.55,1.9)+12.*gate(t,1.98,2.4)
 angle=74*side
 f=stand(h=92.5-9.*side-11.*duck,tilt=2+53*duck,roll=5*(load-unload),yaw=3*side,nod=2+14*duck,slide=4*side)
 f['pelvis'][1]=y
 f['pelvis'][3:7]=qmul(axis(Z,angle),f['pelvis'][3:7])
 feet={'l':([13.5-18*l,-33+62*lead+23*gate(t,2.,2.34),9.2+56*l],-5+angle,2*l,[-.7*side,.94-.88*hump(t,.11,.29,.45,.81),1.*l]),
       'r':([-13.5-2*r,-54+21*gate(t,.05,.4)+71*trail,9.2+56*r+4*hump(t,.02,.15,.23,.41)],10+angle,-2*r,[-.12-1.42*side,.83-1.3*hump(t,.42,1.04,1.6,1.94),.62*r])}
 legs(f,feet)
 for s,d in sides:
  grasp=hump(t,.03,.35,1.18+.1*d,1.76+.08*d)
  hold=[d*(35-13*side)-21*side, -4+8*gate(t,.78,1.21),106+28.6*gate(t,.1,.45)]
  low=add([4*side,y,0],turn(axis(Z,angle),[d*32,19,96+11*duck]))
  target=lerp(low,hold,grasp)
  target[2]+=4*sin(pi*grasp)
  # Use a side-relative bend plane to avoid an elbow flip.
  tangent=lerp(turn(axis(Z,angle),[0,.62,-.80]),[-.18,.4,.86],grasp)
  q=handq(d,tangent,turn(axis(Z,angle),[-d,0.,0.]))
  pole=[.16,-.75,-.64] if d==1 else [-.65,-.73,-.24]
  arm(f,s,d,target,q,pole,[9.2*d,0.,0.],label='mitt')
  digits(f,s,'brush')
 return f

def wait(p):
 # The back rope runs along local X at y=-30. Avoid a boxing guard until
 # agreed to spar. Feet wide, weight on the rear leg, arms over the rope.
 breath=sin(T*p)
 f=stand(h=89.8+.46*breath,tilt=-11.2+.65*breath,yaw=2,roll=-1.8,nod=16+.8*breath,slide=2.3)
 f['pelvis'][1]=-10.8
 legs(f,{'l':([16.,16.,9.1],-12,0,[.48,1,0]),'r':([-17.,-3.,9.1],28,0,[-.52,1,0])})
 for s,d in sides:
  # Upper arms lie along the top rope. Relax the wrists inward and down.
  target=[d*47.,.95+d*2,111+1.25*d+.22*breath]
  q=handq(d,[-d*.23,.49,-.85],[-d,-.44,-.11])
  arm(f,s,d,target,q,[.63*d,-1,.19],[9.2*d,0.,0.],label='rest')
  digits(f,s,'brush')
 return f

def partner():
 fs=[mix(wait(0),approach(max(0,(i-12)/48)),gate(i,0,12)) for i in range(61)]
 fs.extend(fighter(hand=-1 if i<30 else 1,t=.20*abs(i-30)/30.,partner=True) for i in range(61))
 fs.extend(fighter(block=i/30.-1.) for i in range(61))
 fs.extend(fighter(sway=.64*sin(T*i/60)) for i in range(61))
 fs.extend(wait(i/120.) for i in range(121))
 return fs

if __name__=='__main__':
 report={}
 for role in ['LockerTakeR','LockerStoreR']:
  report[role]=export(role,[locker(i/30,role=='LockerTakeR') for i in range(157)])
 fs=[thread(k/30) for k in range(75)]
 stabilize(fs)
 report['GloveRopesR']=export('GloveRopesR',fs)
 report['GlovePartnerR']=export('GlovePartnerR',partner())
 (ROOT/'timing.json').write_text(json.dumps(report,indent=2),'utf8')
