"""Author interaction poses on Victor's real hierarchy, in UE centimetres.
The mesh faces +Y, own left +X. Locomotion remains driven by the capsule.
Use the engine Python from work with -B and existing motion17 calibration files.
"""
import sys
from pathlib import Path
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'motion17'))
from special17 import *
from extras17 import crouch
import argparse
HUB=[-36.8,39.4,94]
CAP=[71.24,-5.,79.7]
APPLE=[-8,5.5,0]
BRUSH=[8.4,-3,0]
errors={}
def note(k,x):
 errors.setdefault(k,[]).append(x)
def handq(d,tangent,normal):
 x=mul(unit(tangent),d)
 y=unit(sub(normal,mul(x,dot(x,normal))))
 return fromxy(x,mul(y,-d))
def digits(f,s,style,amount=1.):
 # Flexion is relative to each relaxed phalanx. Distinct prescriptions for
 # wrap of palm around fruit, cylinders, a pointed index, resting fingers.
 cfg={'wheel':(12,53,39),'fruit':(-1,17,18),'brush':(19,61,44),
      'press':(24,43,32),'open':(-14,-10,-4),'rest':(2,7,5),'cup':(-8,3,7),
      'fuel':(17,41,33),'hang':(11,37,26)}
 for i,finger in enumerate(('index','middle','ring','pinky')):
  for j,deg in enumerate(cfg[style],1):
   if style=='press' and i==0:deg=(-18,-18,-4)[j-1]
   if style=='fuel' and i==0:deg=(2,22,19)[j-1]
   b=f'{finger}_0{j}_{s}'
   q0=f[b][3:7]
   f[b][3:7]=unit(mesh[b][3:7])
   locally(f,b,Z,-deg-(i-1)*1.3)
   if j==1:locally(f,b,Y,(1.5-i)*(-3.2 if style in ('open','fruit') else -.6))
   f[b][3:7]=qmix(q0,f[b][3:7],amount)
 thumb={'fruit':(2,8,7),'open':(-7,1,1),'cup':(0,7,7),'rest':(0,0,0)}.get(style,(4,23,19))
 for j,deg in enumerate(thumb,1):
  b='thumb_0%d_%s'%(j,s)
  q0=f[b][3:7]
  f[b][3:7]=unit(mesh[b][3:7])
  locally(f,b,Y,-deg)
  locally(f,b,Z,-deg*.88)
  f[b][3:7]=qmix(q0,f[b][3:7],amount)
def arm(f,s,d,target,q,pole,offset=None,weight=1.,label=None):
 a,b,c=['%s_%s'%(k,s) for k in ('upperarm','lowerarm','hand')]
 offset=offset or [d*8,-3.15*d,0]
 goal=sub(target,turn(q,offset))
 if weight<1:
  w,q0=fk(f,c)
  start=fk(f,a)[0]
  ray=unit(sub(w,start))
  vec=sub(fk(f,b)[0],start)
  pole=lerp(unit(sub(vec,mul(ray,dot(ray,vec)))),pole,weight)
  goal=lerp(w,goal,weight)
  q=qmix(q0,q,weight)
 ik(f,a,b,c,goal,pole,q)
 # Distribute axial wrist rotation up the forearm. Preserve the solved
 # elbow and wrist while doing this so fingers stay on the prop.
 foreq=fk(f,b)[1]
 relative=qmul(qmul(inv(foreq),q),inv(mesh[c][3:7]))
 foreaxis=unit(f[c][:3])
 deg=2*math.degrees(math.atan2(dot(relative[:3],foreaxis),relative[3]))
 deg=(deg+180.)%360.-180.
 if abs(deg)>155:deg=math.copysign((180-abs(deg))*6.2,deg)
 locally(f,b,foreaxis,.70*deg)
 place(f,c,q)
 if label and weight>0.999:
  w,q1=fk(f,c)
  note(label,length(sub(target,add(w,turn(q1,offset)))))
def stand(c=0,tilt=1,yaw=0,nod=0,h=93,slide=0,roll=0):
 f=gaitbase(.22,.05)
 f['pelvis'][:3]=[slide,-2,h]
 f['pelvis'][3:7]=unit(mesh['pelvis'][3:7])
 trunk(f,tilt=tilt,yaw=yaw,roll=roll,nod=nod,gaze=-yaw*.74)
 for s,d in sides:
  foot(f,s,[d*13.7,d*5.2,8.85],d*4,0,[.18*d,1,0])
 return f
# Per-hand phalanx fit to the measured 17.5 cm radius / 1.4 cm
# tube. Calibrated by grip.py against centre line and pad clearance.
GRIP={'l':[8.371,-3.31,23.34,-6.9,.7,-11.445,-4.41,-14.91,-10.08,-2.24,-12.845,-2.17,-1.26,4.725,9.31,4.725,8.26,.105,-3.675,-6.755,-6.965,7.28],
      'r':[8.351,-3.07,24.4,-4.26,5.32,-7.035,-3.64,-7.595,-10.71,-5.985,-6.51,-6.545,-1.47,12.39,7.77,5.145,7.245,7,3.325,.245,-7,-8.715]}
def steering(k,press=0,fit=True):
 f=gaitbase(.23,.05)
 f['pelvis'][:3]=[0,0,55]
 f['pelvis'][3:7]=unit(mesh['pelvis'][3:7])
 pivot(f,'pelvis',X,8.5)
 trunk(f,tilt=3.5+3.1*press,nod=3.8+6*press,roll=.55*k-3*press,yaw=4*press,gaze=-2.6*k+4*press)
 for s,d in sides:
  foot(f,s,[d*14,69.5+d,28],0,17,[.18*d,.25,1])
  # Shell-space to MH basis. Resolve each knuckle around a 2 cm rim.
  theta=math.radians(22)
  radial=unit([d*cos(theta),.37*sin(theta),.929*sin(theta)])
  qs=axis([0,-.929,.37],28*k)
  target=add([HUB[1]-34,-HUB[0]-4,HUB[2]],turn(qs,mul(radial,17.5)))
  tangent=turn(qs,[0,.929,-.37])
  normal=turn(qs,mul(radial,-1))
  q=handq(d,tangent,normal)
  digits(f,s,'wheel')
  offset=[7.6*d,-4.0*d,0]
  if fit:
   dx,dy,tilt,roll,*bend=GRIP[s]
   offset=[dx*d,dy*d,0]
   q=qmul(q,qmul(axis(Y,tilt),axis(X,roll)))
   for i,finger in enumerate(('index','middle','ring','pinky','thumb')):
    for j in range(3):
     b=f'{finger}_0{j+1}_{s}'
     if finger=='thumb':locally(f,b,Y,bend[15+j])
     locally(f,b,Z,bend[3*i+j])
  pole=[d*.68,-.22,-1]
  label='rim'
  if d<0 and press>0:
   # The final phalanx and pad, not the wrist, interact with the button.
   digits(f,s,'press',press)
   w,q0=fk(f,'hand_r')
   pos,q3=fk(f,'index_03_r')
   finger=turn(inv(q0),sub(add(pos,turn(q3,[-2.15,0,0])),w))
   dest=[8.1-34,51.5-4,81.9]
   qp=handq(d,[-.09,1,-.28],[.72,-.1,-.76])
   # Clear the wheel on the outside then approach from below the thumb.
   ws=sub(target,turn(q,offset))
   wp=sub(dest,turn(qp,finger))
   tip=add(lerp(ws,wp,press),mul([-7,-5,1.3],4*press*(1-press)))
   q=qmix(q,qp,press)
   offset=finger
   target=add(tip,turn(q,offset))
   pole=lerp(pole,[-.62,-.52,-1],press)
   label='fmPad' if press>.999 else 'radioPath'
  arm(f,s,d,target,q,pole,offset,label=label)
 return f
def fruit(t,job):
 # Matched around the 0.37 s inventory handoff in BP_BlockHUD.
 take=job=='Take'
 give=job=='Give'
 ret=job=='Return'
 a=gate(t,0,.318)
 b=gate(t,.409,1.35 if take else .856)
 lift=a-b
 tilt=4*lift if take else (5.5 if give else 12)*lift
 twist=-12*lift
 f=stand(tilt=tilt,yaw=twist,nod=(7 if not take else 9)*a-5*b,slide=-1.85*lift)
 pivot(f,'clavicle_r',Y,6.5*lift)
 pivot(f,'clavicle_r',Z,-9*lift)
 hold0=give or ret
 hold1=not hold0
 weight=1-b if hold0 else a
 close=(1-gate(t,.345,.51)) if hold0 else gate(t,.269,.405)
 digits(f,'r','open',weight)
 digits(f,'r','fruit',close)
 if take:dest=[0,50,124.]
 elif give:dest=[0,50,128]
 else:dest=[-9,58,131.]
 target=lerp([-12,30,119 if take else 105],dest,lift)
 # The donor cradles the top/side of the apple, the neighbour supports it.
 if give:
  q=qmix(handq(-1,[.54,1,.04],[0,0,1]),handq(-1,[.39,1,.07],[.95,-.2,-.55]),lift)
 elif take:
  q=handq(-1,[.41,1,.04],[0,0,1])
 else:
  q=qmix(handq(-1,[.54,1,.04],[0,0,1]),handq(-1,[.2,1,.15],[1,-.1,-.22]),lift)
 arm(f,'r',-1,target,q,[-.72,-.34,-1],APPLE,weight,job)
 return f
def wash(t):
 lean=hump(t,0,.31,1.39,1.87)
 tap=hump(t,.025,.305,.348,.587)+hump(t,3.763,4.049,4.17,4.592)
 splash=hump(t,.568,.906,1.3,1.584)
 cup=hump(t,1.346,1.835,4.238,4.625)
 lift=hump(t,1.863,2.273,3.77,4.169)
 scrub=hump(t,2.265,2.40,3.61,3.76)
 press=sin(math.radians(t*1531))*scrub
 pick=cup-lift
 bend=44*lean+pick*33+5.5*lift+tap*16-7*lean*tap
 facing=-(10*tap)+10*pick
 f=stand(tilt=bend,yaw=facing,nod=6*lean+7*pick-1*lift,h=93-5.7*lean-2.4*pick,slide=3*pick)
 # Move the hips a few cm towards the basin without dragging either sole.
 head,hq=fk(f,'head')
 def facial(v):return add(head,turn(qmul(hq,inv(fk(mesh,'head')[1])),v))
 for s,d in sides:
  approach=gate(t,.012,.339)
  reach=approach*(1-gate(t,4.234,4.622)) if d>0 else max(lean,tap)
  g=lerp([d*4,60.7,87],facial([d*6.8,13.3,-4.6+.81*sin(15*t+d)]),splash)
  q=qmix(handq(d,[-d*.23,1,.14],[0,0,1]),handq(d,[-d*.8,.08,.28],[-d,-1,-.24]),splash)
  pole=[d*.7,-.22,-1]
  off=[8.4*d,-3.*d,0]
  digits(f,s,'cup',reach)
  label='cheek' if splash>.99 else 'basin'
  if d>0:
   # Local brush tuft centroid at (11.065,1.4,0). Invert the HUD's
   # shaft transform so the bristle tip, not the grip, reaches the lips.
   angle=math.radians(8+2.5*press)
   shaft=turn(axis(Z,-155),[11.065*cos(angle),1.4,11.065*sin(angle)])
   brush=sub(facial([.1+1.6*press+1.14*sin(4*t),10.7,-1.55+.36*press]),shaft)
   brush=add(lerp([22.4,78.1,129.6],brush,lift),[0,0,9.5*sin(pi*lift)])
   g=lerp(g,brush,cup)
   qcup=handq(d,[-.08,1,.05],[-1,-.1,.01])
   qin=handq(d,[-.46,.3,.85],[-1,-.13,-.32])
   q=qmix(q,qmix(qcup,qin,lift),cup)
   if cup>.9:label='brush' if lift>.99 else 'cup'
   digits(f,s,'brush',hump(t,1.74,1.866,4.202,4.32))
   pivot(f,'clavicle_l',Z,12*pick)
  else:
   g=lerp(g,[-9.1,84.1,94.4],tap)
   q=qmix(q,handq(d,[.12,1,0],[.12,.1,-1]),tap)
   if tap>.9:label='tap'
   digits(f,s,'rest',tap)
   pivot(f,'clavicle_r',Z,-16*tap)
  arm(f,s,d,g,q,pole,off,reach,label)
 return f
def vehicle_point(delta,angle):
 a=math.radians(angle)
 x,y,z=delta
 return [sin(a)*x-cos(a)*y,cos(a)*x+sin(a)*y,z]
def pump(t):
 margin=min(t,6.4-t)
 lift=smooth((margin-.58)*1.21)
 openlid=smooth((margin-.35)*1.78)
 f=stand(tilt=48+1.5*lift+sin(t*3)*.65,yaw=-4.5-2*openlid,nod=-13+3*sin(t*2),h=78.6+1.4*cos(t*2.35),slide=-1.55)
 nozzle=add(CAP,lerp([-39,9,10],[-18.8,0,-1.7],lift))
 nozzle[2]+=13*lift*(1-lift)
 offset=turn(qmul(axis(Z,-24*(1-lift)),axis(Y,11*(1-lift))),[-10.5,2,-5.2])
 grip=vehicle_point(add(nozzle,offset),-23)
 left=vehicle_point(add(CAP,lerp([0,-12.7,2],[4.6,-29,11.6],openlid)),-23)
 for s,d in sides:
  if d<0:
   tangent=[-.08,1,-1.13]
   q=handq(d,tangent,[1,.03,-.05])
   digits(f,s,'fuel')
   arm(f,s,d,grip,q,[-.5,-1,-.38],label='nozzle')
  else:
   pivot(f,'clavicle_l',Z,18)
   digits(f,s,'open')
   arm(f,s,d,left,handq(d,[-.11,1,-.42],[-.17,-.41,-1]),[.58,-.8,-1],label='fender')
 return f
def bench(p,sofa=False):
 # Horizontal motion belongs to BP_BlockHUD. As the pelvis moves backwards,
 # each foot advances by the same amount in local space, with an eased heel.
 effort=sin(pi*p)
 f=stand(tilt=3+18*effort+(-6 if sofa else 6.5)*p,nod=-13*effort+2.6*p,h=93-(42 if sofa else 39.5)*p,slide=-1.52*effort)
 pivot(f,'pelvis',X,3.8*p)
 for s,d in sides:
  y=5+4*d+36*p-3.4*effort
  foot(f,s,[d*(13.6+3*p),y,8.85],d*4,0,[.28*d,.92,1])
  rest=[d*(22 if sofa else 18),25+4*d,65.2 if sofa else 66.8]
  midway=[d*27,28+3*d,82]
  target=lerp(midway,rest,gate(p,.4,1))
  digits(f,s,'rest',p)
  arm(f,s,d,target,handq(d,[-.18*d,1,-.29],[-.21*d,0,-1]),[d*.72,-.8,-1],weight=gate(p,.0,.53),label='thigh')
 return f
def board(t,side):
 driver=side>0
 walking=gate(t,0,.146)
 pull=gate(t,.155,.344)
 pivotin=gate(t,.325,.524)
 boardseat=gate(t,.409,.669)
 shift=0 if driver else gate(t,.818,1)
 sit=gate(t,.36,.65)
 duck=hump(t,.294,.512,.58,.792)
 opening=gate(t,.144,.372)
 closing=gate(t,.728,.933) if driver else gate(t,.654,.818)
 doorq=axis(Z,side*63*(opening-closing))
 crest=sin(pi*shift)
 step=lerp([2+2*pull,side*(119.5+39.5*pull),95.35],[3.5,side*108,91],pivotin)
 at=lerp(step,[-4,side*35+(34-side*35)*(boardseat if driver else shift),55],boardseat)
 move=hump(t,.545,.688,.799,.968) if driver else hump(t,.545,.636,.697,.815)
 at[0]-=3.3*move+3.2*crest
 at[1]+=5.7*side*move
 at[2]=5.7*crest-4.1*sin(pi*pivotin)-1.85*sin(pi*boardseat)*boardseat
 face=-12*crest+side*((55-9*pull)*(1-pivotin)-22.7*sin(pi*boardseat))
 def objectspace(p):return vehicle_point(sub(p,at),180+face)
 def handle(inside):
  q=[27.4,-16.3*side,7.5] if inside else [80.4,9.6*side,21.4]
  return objectspace(add([-91.6,side*78.7,66.7],turn(doorq,q)))
 f=stand(tilt=4+25*duck+17*move+7*hump(t,.04,.13,.245,.35),nod=-6*duck+4.4*move,h=93-38*sit,slide=2*side*pull*(1-pivotin),roll=-7*duck*side+8.8*move*side-7*side*hump(t,.04,.13,.225,.35))
 pivot(f,'pelvis',X,8.5*sit)
 dest=steering(0)
 for s,d in sides:
  near=d==side
  phase=gate(t,.525,.768) if near else gate(t,.291,.633)
  knee=sin(pi*phase)
  leg=[d*(14+12*knee+4.5*pull*(1-pivotin)),d*(5+7*sin(pi*walking))+5*pull*(1-pivotin),8.85+4.5*max(0,sin(T*walking)*d)]
  ankle=add(lerp(leg,[d*14,69.5+d,28],phase),[group*crest for group in (d*7,-17,8)])
  ankle[2]+=25*knee
  foot(f,s,ankle,side*16*knee,17*phase-14*knee,[d*.24,1-.75*phase,phase+.25*knee])
  rest=[d*25,22,101-20*sit+11*duck]
  q=handq(d,[0,.82,-1],[-d,.05,-.12])
  outer=hump(t,.008,.142,.279,.406) if near else 0
  inner=(hump(t,.52,.687,.908,1) if driver else hump(t,.502,.650,.786,.88)) if near else 0
  wheel=(gate(t,.908,1) if driver and near else gate(t,.814,.993) if not driver else gate(t,.50,.749))
  weight=max(outer,inner,gate(t,.177,.368))
  goal=lerp(lerp(rest,handle(False),outer),handle(True),inner)
  q=qmix(q,handq(d,[.25*d,1,-.26],[-d*.23,.04,-1]),outer)
  q=qmix(q,handq(d,[.51*d,1,-.12],[-.76*d,-.02,-.58]),inner)
  digits(f,s,'rest',weight)
  digits(f,s,'wheel',max(outer,inner))
  arm(f,s,d,goal,q,[d*.56,-.68,-1],weight=weight,label='door' if near and max(outer,inner)>.99 else None)
  for b in bones:
   if b.endswith('_'+s) and not b.startswith(('thigh','calf','foot','ball')):
    f[b][3:7]=qmix(f[b][3:7],dest[b][3:7],wheel)
 return mix(f,dest,gate(t,.939,1))
def vault(p,high):
 # Reconstruct the reachable portion of the ledge path during the catch,
 # pull-up and transfer. Feet have separate leading and trailing phases.
 load=hump(p,0,.094,.1,.19)
 pull=gate(p,.265,.618)
 support=hump(p,.0,.196,.566,.792) if high else hump(p,0,.196,.391,.654)
 tuck=hump(p,.307,.565,.658,.947)
 landing=hump(p,.746,.916,.929,1.)
 f=stand(tilt=4+12*load+30*tuck+12*landing,yaw=-11*tuck,nod=-23*tuck+3*landing,h=93-7*load-19*tuck-9*landing,slide=3*tuck)
 for s,d in sides:
  phase=hump(p,.268,.564,.628,.927) if d>0 else hump(p,.352,.642,.721,.966)
  foot(f,s,[d*(13+5*phase),d*(5+29*phase)-5*tuck,8.85+(41+7*d)*phase],d*11*phase,-28*phase,[d*.4,1,0])
  if high:
   y=34-65*gate(p,.531,.752)
   height=180.4-124*pull-16*gate(p,.571,.808)
   goal=[d*22.2,y,height]
   pivot(f,'clavicle_'+s,Y,-d*15*support*(1-pull))
  else:
   goal=[d*23,50-37*gate(p,.189,.615),110-31*gate(p,.127,.464)]
  target=lerp([d*36,33+d*8*tuck,119-32*tuck],goal,support)
  q=handq(d,[-.12*d,1,(.61 if high else -.4)-.68*pull],[-.21*d,.42-pull*.39,-.9])
  digits(f,s,'open')
  if high:digits(f,s,'hang',support*(1-pull))
  arm(f,s,d,target,q,[1.15*d,-1,-.38],weight=hump(p,0,.123,.65,.95),label='ledge' if support>.999 else None)
 return f
def jump(p):
 # One authoring curve shared by ascent, falling and rebound clips.
 lift=gate(p,0,.43)
 reach=hump(p,.0,.412,.544,.997)
 knees=hump(p,.08,.512,.575,.976)
 settle=hump(p,.84,1.093,1.107,1.375)
 f=stand(tilt=3+8*knees+15*settle,nod=-6*reach-5*settle,yaw=7*reach,h=93+1.4*knees-14*settle,slide=1.6*reach)
 for s,d in sides:
  foot(f,s,[d*(14+2.6*knees),d*(5+21*knees)-7*knees,8.85+(20+9*d)*knees],0,-18*knees,[d*.18,1,0])
  target=[d*(32+9*reach+6*settle),21-24*reach*d-16*settle,99+reach*(21-15*d)-13*settle]
  digits(f,s,'open',reach*.73)
  arm(f,s,d,target,handq(d,[.27*d,.58,-1],[-d,-.34,-.34]),[d*.63,-1,-.64],weight=max(reach,settle))
 return f
def low(moving):
 data=crouch(moving)
 for k,f in enumerate(data):
  t=k/(len(data)-1)
  for s,d in sides:
   swing=d*sin(T*t+.46) if moving else .09*sin(T*t)
   target=[d*(28.+1.2*swing),14+10*swing,68+2*swing]
   digits(f,s,'rest')
   arm(f,s,d,target,handq(d,[-.08*d,.41+.2*swing,-1],[-d,0,.05]),[d*.65,-1,-.7],label='crouch')
 data[-1]=copy(data[0])
 return data
def export(name,fs):
 # Sparse IK samples near full extension can flick to a different bend plane.
 # Low-pass only free upper-body arcs. The control-locked frames are retained.
 if name in ('VaultC','ClimbC','BoardC','BoardRC'):
  for _ in range(2):
   src=list(fs)
   for i in range(1,len(fs)-1):
    phase=i/(len(fs)-1)
    if name.startswith('Board'):
     if (.131<phase<.265 or .68<phase<.825): continue
     t=.36
    else:
     if (.195<phase<(.55 if name=='ClimbC' else .39)):continue
     t=.65
    fs[i]=mix(src[i],mix(src[i-1],src[i+1],.5),t)
 assert len(fs)>1
 motion={}
 for b in bones:
  prev=None
  for i,f in enumerate(fs):
   q=unit(f[b][3:7])
   assert abs(length(q)-1)<1e-4
   if prev is not None:
    if dot(prev,q)<0:q=mul(q,-1)
    angle=math.degrees(2*math.acos(min(1.,dot(prev,q))))
    if angle>motion.get('deltaDeg',-1):motion.update(deltaDeg=round(angle,3),track=b,frame=i)
   f[b][3:7]=q
   prev=q
 for b in ['hand_r','hand_l','foot_r','foot_l']:
  pts=[fk(f,b)[0] for f in fs]
  speed=[length(sub(x,y)) for x,y in zip(pts,pts[1:])]
  motion[b]=[round(max(speed),2),speed.index(max(speed))+1]
 motion['n']=len(fs)-1
 motion['contactMaxCm']={k:round(max(v),3) for k,v in errors.items()}
 errors.clear()
 print(name,motion,flush=True)
 with (out/('keys_'+name+'.json')).open('w',encoding='utf-8') as fp:
  json.dump(fs,fp,separators=(',',':'),allow_nan=False)
 return motion
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--hub',type=float,nargs=3)
 parser.add_argument('--cap',type=float,nargs=3)
 parser.add_argument('--only',nargs='*')
 args=parser.parse_args()
 if args.hub:HUB[:]=args.hub
 if args.cap:CAP[:]=args.cap
 clips={'Driver':(60,lambda p:steering(2*p-1)),
        'Radio':(17,lambda p:steering(0,hump(p,0,.423,.563,.972))),
        'Wash':(54,lambda p:wash(1.8*p)),
        'Brush':(86,lambda p:wash(1.8+p*(86/30))),
        'Refuel':(192,lambda p:pump(6.4*p)),
        'Vault':(30,lambda p:vault(p,False)),
        'Climb':(30,lambda p:vault(p,True)),
        'Jump':(12,lambda p:jump(.5*p)),
        'Fall':(12,lambda p:jump(.5+.5*p)),
        'Land':(9,lambda p:jump(1+.375*p)),
        'Bench':(30,lambda p:bench(p,False)),
        'Sofa':(30,lambda p:bench(p,True)),
        'Board':(60,lambda p:board(p,1)),
        'BoardR':(60,lambda p:board(p,-1)),
        'Crouch':(0,lambda:low(False)),'CrouchWalk':(0,lambda:low(True))}
 for k in ('Give','Take','Buy','Return'):
  n=60 if k=='Take' else 26
  clips[k]=(n,lambda p,k=k,n=n:fruit(n*p/30,k))
 metapath=out/'ContactsC.json'
 result=json.loads(metapath.read_text('utf-8')) if args.only and metapath.exists() else {}
 for k,(n,fn) in clips.items():
  if args.only and k not in args.only:continue
  result[k+'C']=export(k+'C',[fn(i/n) for i in range(n+1)] if n else fn())
 assert len(result)==len(clips)
 metapath.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
if __name__=='__main__':main()
