"""New hand-authored UE clips on Victor's real 342-bone MetaHuman mesh.
Preserve the shipped finger detail and layered shoulder motion. Solve the
legs and reaching arm analytically in the mesh's +Y forward basis.
"""
from rig import *
from math import sin,cos,pi,sqrt
T=2*pi
idle=read('keys_Idle')
walk=read('keys_Walk')
run=read('keys_Run')
sides=[('l',1),('r',-1)]
def copy(f):return {b:f[b][:] for b in bones}
def mix(f,g,t):
 return {b:lerp(f[b][:3],g[b][:3],t)+qmix(f[b][3:7],g[b][3:7],t) for b in bones}
def sample(fs,k):
 i=math.floor(k)
 return mix(fs[i%(len(fs)-1)],fs[(i+1)%(len(fs)-1)],k-i)
def smooth(t):
 t=min(1.,max(0.,t))
 return t*t*(3-2*t)
def gate(t,a,b):return smooth((t-a)/(b-a))
def hump(t,a,b,c,d):return gate(t,a,b)*(1-gate(t,c,d))
def ik(f,a,b,c,goal,pole,qgoal=None):
 start,qa=fk(f,a)
 mid,qb=fk(f,b)
 end,qc=fk(f,c)
 ray=sub(goal,start)
 d=length(ray)
 u=unit(ray)
 L,R=length(sub(mid,start)),length(sub(end,mid))
 d=max(abs(L-R)+.08,min(L+R-.08,d))
 proj=(L*L-R*R+d*d)/(2*d)
 pole=unit(sub(pole,mul(u,dot(u,pole))))
 bend=sqrt(max(0,L*L-proj*proj))
 v=add(mul(u,proj),mul(pole,bend))
 tip=sub(mul(u,d),v)
 q=rotlink(sub(mid,start),v)
 place(f,a,qmul(q,qa))
 place(f,b,qmul(rotlink(turn(q,sub(end,mid)),tip),qmul(q,qb)))
 if qgoal is not None:place(f,c,qgoal)
def foot(f,s,goal,yaw=0.,pitch=0.,pole=None):
 direction=1 if s=='l' else -1
 qz=axis(Z,yaw)
 q=qmul(qz,qmul(axis(X,pitch),fk(mesh,'foot_'+s)[1]))
 if pole is None:pole=turn(qz,[direction*.075,1,0])
 ik(f,'thigh_'+s,'calf_'+s,'foot_'+s,goal,pole,q)
 f['ball_'+s][3:7]=unit(mesh['ball_'+s][3:7])
def trunk(f,tilt=0,yaw=0,roll=0,gaze=0,nod=0):
 for i,weight in enumerate([.17,.23,.22,.21,.17],1):
  b='spine_%02i'%i
  if tilt:pivot(f,b,X,-weight*tilt)
  if yaw:pivot(f,b,Z,weight*yaw)
  if roll:pivot(f,b,Y,weight*roll)
 for b,w in zip(('neck_01','neck_02','head'),(.36,.3,.34)):
  if gaze:pivot(f,b,Z,gaze*w)
  if nod:pivot(f,b,X,-nod*w)
def gaitbase(p,energy=.55):
 # Average opposite phases for a centred arm rest when attenuating effort.
 a=sample(walk,30*p)
 b=sample(walk,30*p+15)
 f=mix(a,b,(1-energy)*.5)
 return f
def stairs(up):
 result=[]
 for i in range(30):
  p=i/30
  f=gaitbase(p,.46 if up else .37)
  f['pelvis'][:3]=[2.2*sin(T*p),-3.1 if up else -2., 84.9+1.6*sin(2*T*p-.95)]
  trunk(f,tilt=8 if up else 2,nod=-3 if up else 9)
  targets={}
  for s,d in sides:
   phase=(p+(0 if d>0 else .5))%1
   swing=max(0,(phase-.56)/.44)
   h=sin(pi*swing)**2
   stride=smooth(swing)
   # A loaded foot stays on its exact tread while the capsule travels 60 cm.
   # Clear the riser early upward and descend after passing its edge downward.
   zstep=smooth(swing*(1.55 if up else 1.16)-(0 if up else .16))
   y=16.5+60*(stride-phase)
   z=8.85+(1 if up else -1)*34.75*(.265+zstep-phase)+(7.8 if up else 7.)*h
   target=[d*(11.7+1.65*h),y,z]
   pitch=(-9.5 if up else -13.5)*h
   # Fitting the pelvis to the shorter supporting leg avoids stretched knees.
   pelvis=f['pelvis']
   hip=fk(f,'thigh_'+s)[0]
   dz=target[2]+sqrt(max(0,86.9**2-(hip[0]-target[0])**2-(hip[1]-target[1])**2))-hip[2]
   pelvis[2]+=min(0,dz)
   targets[s]=(target,0,pitch)
  for s in targets:foot(f,s,*targets[s])
  result.append(f)
 return result+[copy(result[0])]
def turnclip(sign):
 result=[]
 for i in range(24):
  p=i/24
  f=gaitbase(p,.22)
  f['pelvis'][:3]=[2.9*sin(T*p),-.8,92.2-1.15*cos(2*T*p)]
  pivot(f,'pelvis',Z,sign*4.5)
  trunk(f,tilt=-1,yaw=sign*(6.5-2.9*cos(T*p)),gaze=sign*9,roll=-sign*2)
  for s,d in sides:
   phase=(p+(0 if d>0 else .5))%1
   swing=max(0,(phase-.54)/.46)
   h=sin(pi*swing)**2
   ang=sign*90*(.27-phase+smooth(swing))
   target=turn(axis(Z,ang),[d*(13.9+1.25*h),(-1 if d>0 else 1)*2.6,8.85+7.5*h])
   foot(f,s,target,ang,-6*h)
  result.append(f)
 return result+[copy(result[0])]
def fromxy(x,y):
 q=rotlink(X,x)
 return qmul(rotlink(turn(q,Y),y),q)
def gestures(take):
 result=[]
 for i in range((60 if take else 66)+1):
  t=i/30
  f=sample(idle,t*30 if take else 24*sin(pi*t/2.2)**2)
  if take:
   a=gate(t,0,.37)
   handclose=gate(t,.34,.61)
   retract=gate(t,.57,1.58)
   weight=gate(t,0,.32)-.42*retract
   tilt=6.*weight
   nod=13.*hump(t,0,.42,1.38,1.91)
   twist=-19*weight
   target=lerp([-11,48,123],[-10,28,120],retract)
   # Apple centre is 8 cm from the wrist along the palm, 5.5 above it.
   q=fromxy(unit([-.15-.38*retract,-1,0]),Z)
   target=sub(target,turn(q,[-8,5.5,0]))
  else:
   a=hump(t,.07,.61,1.44,2.1)
   nod=11.2*hump(t,.34,.68,.71,1.04)-2.4*hump(t,.95,1.15,1.18,1.56)
   tilt=3.1*hump(t,.29,.68,.78,1.36)
   twist=-11*a
   wave=sin(T*(t-.62)*1.62)*hump(t,.55,.72,1.3,1.48)
   target=[-40+4*wave,17+1.4*wave,155+1.4*wave]
   q=qmul(axis(Y,12*wave-5),fromxy(mul(Z,-1),Y))
  trunk(f,tilt=tilt,yaw=twist,gaze=-.74*twist,nod=nod)
  pivot(f,'clavicle_r',Y,(6.5 if take else 9)*a)
  pivot(f,'clavicle_r',Z,-6*a)
  rest,rq=fk(f,'hand_r')
  goal=lerp(rest,target,a)
  pole=lerp([-.26,-1,-.15],[-.68,-.46,-1] if take else [-.67,.08,-1],a)
  if a>1e-6:
   # Blend in from the actual elbow plane, not from a fixed elbow direction.
   bend=sub(fk(f,'lowerarm_r')[0],fk(f,'upperarm_r')[0])
   arm=unit(sub(rest,fk(f,'upperarm_r')[0]))
   p0=unit(sub(bend,mul(arm,dot(arm,bend))))
   pole=unit(lerp(p0,pole,a))
   ik(f,'upperarm_r','lowerarm_r','hand_r',goal,pole,qmix(rq,q,a))
   for j,finger in enumerate(('index','middle','ring','pinky')):
    for k in (1,2,3):
     b=f'{finger}_0{k}_r'
     f[b][3:7]=qmix(f[b][3:7],mesh[b][3:7],.52*a)
     flex=([16,29,18][k-1]+j*1.65)*handclose if take else -5
     locally(f,b,Z,-flex*a)
   if take:
    locally(f,'thumb_01_r',Z,18*handclose)
    locally(f,'thumb_02_r',Y,-13*handclose)
  result.append(f)
 if not take:result[-1]=copy(result[0])
 return result
def produce(clips):
 for name,fs in clips.items():
  save('keys_'+name,fs)
  print(name,len(fs)-1,'first',look(fs[0]))
  for b in ('head','pelvis','hand_r','lowerarm_r','foot_r','foot_l'):
   positions=[fk(f,b)[0] for f in fs]
   speeds=[round(length(sub(a,b)),2) for a,b in zip(positions,positions[1:])]
   print(b,'max cm/frame',max(speeds),'at',speeds.index(max(speeds)),'z',round(min(v[2] for v in positions),1),round(max(v[2] for v in positions),1))
  if name in ('Take','Greet'):
   for i in ([0,4,8,11,16,30,60] if name=='Take' else [8,14,24,46,57]):
    f=fs[i];p,q=fk(f,'hand_r')
    print(i,'apple',[round(x,2) for x in add(p,turn(q,[-8,5.5,0]))],{b:v for b,v in look(f).items() if b in ('upperarm_r','lowerarm_r','hand_r','middle_01_r')})
 save('jobs17',list(clips))
def special():
 produce({'StairsUp':stairs(True),'StairsDown':stairs(False),'TurnL':turnclip(-1),'TurnR':turnclip(1),'Take':gestures(True),'Greet':gestures(False)})
if __name__=='__main__':special()
