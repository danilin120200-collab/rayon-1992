"""High and low movement on the Victor body. FK and positions in mesh-space cm.
Requires work/act17c, act17e, motion17 and cast17i authoring sources. Run with -B.
"""
import sys,json,math,runpy
from pathlib import Path
outP=Path(__file__).resolve().parent
work=outP.parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(work/'act17c'))
import actions as c
from actions import *
c.out=outP
stats={}
def roundvec(v):return [round(float(x),2) for x in v]
def exportP(name,frames):
 stats[name]=export(name,frames)
 return frames
def socket(f,b,v):
 x,q=fk(f,b)
 return add(x,turn(q,v))
def relax(f,rest=False):
 # Preserve elbow bend and counter-swing. Redirect each upper arm away from
 # the thorax in chest space, then allow the forearm to hang close to vertical.
 g=copy(f)
 p,q=fk(f,'spine_03')
 for s,d in sides:
  a,b,w=['%s_%s'%(k,s) for k in ('upperarm','lowerarm','hand')]
  start,qa=fk(f,a)
  elbow,qb=fk(f,b)
  wrist,qw=fk(f,w)
  local=mul(unit(turn(qmul(q,inv(fk(mesh,'spine_03')[1])),X)),d)
  u=sub(elbow,start)
  x=dot(local,sub(elbow,p))
  clearance=24.2 if rest else 23.8
  # Soft limit to avoid jerks where the mocap already has clearance.
  bend=(clearance-x+math.sqrt((clearance-x)**2+1.35**2))*.5
  bend=min(bend,8.7)
  off=mul(local,bend)
  axisA=unit(sub(u,mul(local,dot(local,u))))
  radial=dot(local,u)+bend
  v=add(mul(local,radial),mul(axisA,sqrt(max(.01,dot(u,u)-radial**2))))
  place(g,a,qmul(rotlink(u,v),qa))
  handDist=dot(local,sub(wrist,p))
  lateral=23.95-handDist if rest else min(bend*.88,max(-1.4,22.9-handDist))
  desired=add(wrist,mul(local,lateral))
  newElbow=fk(g,b)[0]
  qshift=rotlink(sub(wrist,elbow),sub(desired,newElbow))
  place(g,b,qmul(qshift,qb))
  place(g,w,qmul(qmix([0,0,0,1.],qshift,.78),qw))
 return g
def crouchP(moving):
 count=30 if moving else 90
 result=[]
 for i in range(count):
  p=i/count
  f=gaitbase(p if moving else .22,.25 if moving else .05)
  lift=(1.1*cos(T*2*p) if moving else .31*cos(T*p))
  f['pelvis'][:3]=[(2.15 if moving else .35)*sin(T*p),-9.85, (50.2 if moving else 46.6)+lift]
  trunk(f,tilt=(34.2 if moving else 32.2)+.55*sin(T*p),nod=-21.,gaze=1.65*sin(T*p+.4))
  for s,d in sides:
   phase=(p+(0 if d>0 else .5))%1
   swing=max(0,(phase-.58)/.42)
   h=sin(pi*swing)**2 if moving else 0
   depth=19.5+72*(smooth(swing)-phase) if moving else d*5.7-.85
   foot(f,s,[d*(14.6+1.35*h),depth,8.85+h*7.7],-d*5,-6*h,[.258*d,1,0])
   armSwing=-d*sin(T*p+1.08) if moving else -.15*d+.06*sin(T*p)
   target=[d*(30.1+.65*armSwing),29.5+9.1*armSwing,54.1+3.1*armSwing+lift]
   digits(f,s,'rest',.35)
   arm(f,s,d,target,handq(d,[-.11*d,.78+.22*armSwing,-1],[-d,.05,-.21]),[d*.34,-1.,-.78],label='sleeve')
  result.append(f)
 result.append(copy(result[0]))
 return result
def transit(start,end,moving):
 # Transition is reversible. Reconstruct the lower body on planted ankles
 # instead of interpolating knee angles, which lifts the soles off the floor.
 frames=[]
 for i in range(16):
  t=i/15
  f=mix(start,end,smooth(t))
  a=sin(pi*t)**2
  f['pelvis'][1]-=1.67*a
  trunk(f,tilt=6.9*a,nod=-3.0*a)
  for s,d in sides:
   for b in ('upperarm_'+s,'lowerarm_'+s,'hand_'+s):
    if b.startswith('upperarm'):pivot(f,b,X,4.7*a)
   foot0=fk(start,'foot_'+s)[0]
   foot1=fk(end,'foot_'+s)[0]
   target=lerp(foot0,foot1,smooth(t))
   if moving:
    target[1]+=d*4.8*sin(2*pi*t)*a
    target[2]+=max(0,d)*6.8*a
   leg=['%s_%s'%(k,s) for k in ('thigh','calf','foot')]
   def pole(g):
    u,v,w=[fk(g,b)[0] for b in leg]
    ray=unit(sub(w,u))
    return unit(sub(sub(v,u),mul(ray,dot(ray,sub(v,u)))))
   pole0,pole1=map(pole,(start,end))
   footQ=qmix(fk(start,leg[-1])[1],fk(end,leg[-1])[1],smooth(t))
   ik(f,*leg,target,lerp(pole0,pole1,smooth(t)),footQ)
  frames.append(f)
 frames[0]=copy(start)
 frames[-1]=copy(end)
 return frames
def facebasis(f):
 return fk(f,'head')[0],qmul(fk(f,'head')[1],inv(fk(mesh,'head')[1]))
def cheek(f,i):
 t=i/30
 w=hump(t,.54,.91,1.265,1.55)
 if w<=0:return f
 p,q=facebasis(f)
 rub=gate(t,.81,1.05)-gate(t,1.085,1.37)
 for s,d in sides:
  target=add(p,turn(q,[d*(8.4+.84*gate(t,1.07,1.36)),10.4-1.6*rub,-5.7+4.4*rub+.23*d]))
  wrist=qmul(q,handq(d,[-d*.16,.10,.98],[-d*.68,-1,.18]))
  digits(f,s,'open',.87*w)
  h=copy(f)
  arm(h,s,d,target,wrist,[.92*d,-.52,-1],[8.4*d,-3.*d,0],label='cheek')
  for stem in ('upperarm','lowerarm','hand'):
   b=stem+'_'+s
   f[b][3:7]=qmix(f[b][3:7],h[b][3:7],w)
 return f
def brush(f,i):
 t=i/30+1.8
 contact=hump(t,2.24,2.42,3.54,3.77)
 if contact<=0:return f
 # Hold along the established shaft axis and describe a sweeping ellipse
 # across both sides of the front teeth with the same frequency as the HUD.
 scrub=math.radians(t*1531)
 v=socket(f,'hand_l',BRUSH)
 v=add(v,mul([-.47*sin(scrub)+.57*sin(5.1*t),-.14+.18*cos(scrub),.42*cos(scrub)+.36*sin(7.*t)],contact))
 q=fk(f,'hand_l')[1]
 # Keep the wrist roll, extension and phalanx curls from 17E.
 shoulder=fk(f,'upperarm_l')[0]
 elbow=fk(f,'lowerarm_l')[0]
 wrist=fk(f,'hand_l')[0]
 ray=unit(sub(wrist,shoulder))
 pole=unit(sub(sub(elbow,shoulder),mul(ray,dot(ray,sub(elbow,shoulder)))))
 ik(f,'upperarm_l','lowerarm_l','hand_l',sub(v,turn(q,BRUSH)),pole,q)
 return f
def reanchor(f,t):
 # Rebase prop contact from the old mannequin origin (2074.3,776,71)
 # to the new bath mark. Lip and cheek movements stay in head coordinates.
 cup=hump(t,1.346,1.835,4.238,4.625)-hump(t,1.863,2.273,3.77,4.169)
 tap=hump(t,.025,.305,.348,.587)+hump(t,3.763,4.049,4.17,4.592)
 dip=hump(t,.012,.339,1.39,1.87)*(1.-hump(t,.535,.90,1.308,1.595))
 for s,d in sides:
  factor=max(dip,cup) if d>0 else max(dip,tap)
  if factor<=0:continue
  links=['%s_%s'%(k,s) for k in ('upperarm','lowerarm','hand')]
  start,elbow,wrist=[fk(f,k)[0] for k in links]
  unitW=unit(sub(wrist,start))
  pole=unit(sub(sub(elbow,start),mul(unitW,dot(unitW,sub(elbow,start)))))
  correction=[0,-6.4*factor,-3.7*factor]
  if .34<t<.87:
   intake=hump(t,.35,.52,.57,.835)*(1. if d>0 else (1-tap))
   correction[1]+=4.55*intake
   correction[2]-=1.6*intake
  ik(f,*links,add(wrist,correction),pole,fk(f,links[-1])[1])
 return f

def finishThanks(f,t):
 # A relaxed looping idle after the exchange, holding the apple at waist level.
 # No permanent attention toward the player. The first key matches the take.
 a=sin(T*t)
 b=sin(T*2*t)
 h=sin(pi*t)**2
 g=copy(f)
 g['pelvis'][0]+=1.05*a
 g['pelvis'][2]-=.55*h
 trunk(g,tilt=.72*b,roll=-1.05*a,nod=6.1*h+1.7*b,gaze=-18*h+3*a)
 pivot(g,'upperarm_l',X,3.6*a)
 pivot(g,'upperarm_r',X,-21*h+.9*a)
 pivot(g,'lowerarm_r',X,8.9*h)
 for s,d in sides:
  goal=fk(f,'foot_'+s)[0]
  leg=['%s_%s'%(k,s) for k in ('thigh','calf','foot')]
  u,v,w=[fk(f,k)[0] for k in leg]
  ray=unit(sub(w,u))
  ik(g,*leg,goal,unit(sub(sub(v,u),mul(ray,dot(ray,sub(v,u)))),),fk(f,leg[-1])[1])
 return g
def build():
 import contextlib,io
 gs={}
 for n in ('Gasp_Rest','Gasp_Walk','Gasp_Relaxed'):
  a=read('keys_'+n)
  gs[n]=exportP(n,[relax(f,n=='Gasp_Rest') for f in a])
 for m,label in [(False,''),(True,'Walk')]:
  data=exportP('Crouch'+label+'P',crouchP(m))
  start=gs['Gasp_Relaxed'][23] if m else gs['Gasp_Rest'][0]
  exportP('Lower'+label+'P',transit(start,data[0],m))
 wash=json.loads((work/'act17c/keys_WashC.json').read_text('utf8'))
 exportP('WashCP',[reanchor(cheek(f,i),i/30) for i,f in enumerate(wash)])
 with contextlib.redirect_stdout(io.StringIO()):
  br,_=runpy.run_path(str(work/'cast17i/body17l.py'),run_name='anatomy17p')['author'](work/'cast17i')
 exportP('BrushCP',[reanchor(brush(f,i),1.8+i/30) for i,f in enumerate(br)])
 take=json.loads((work/'act17c/keys_TakeC.json').read_text('utf8'))[-1]
 thanks=[finishThanks(take,i/138) for i in range(139)]
 thanks[0]=thanks[-1]=copy(take)
 exportP('ThanksP',thanks)
 (outP/'Fit17P.json').write_text(json.dumps(stats,indent=2),'utf8')
if __name__=='__main__':build()
