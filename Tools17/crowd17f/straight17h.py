"""Author on the actual Victor reference mesh. UE centimetres. Plant and gym clocks shared with gameplay."""
from pathlib import Path
import sys
wd=Path(__file__).resolve().parent.parent/'crowd17h'
wd.mkdir(exist_ok=True)
sys.path.insert(0,str(wd.parent/'act17c'))
import actions as a
from actions import *
a.out=wd
# Pivot, feed and relief from Block16. One shift of the main hand per cycle.
workers=[
 ('Sergey',[-3508.7,-14595.2,2.6],.971,1.035,291, [(-3530.9,-14662.5,128,-12,25,24),(-3486.5,-14660.6,124.3,1,10,163)]),
 ('Andrey',[-2450.5,-14593.4,2.6],.948,1.,333, [(-2472.7,-14664.5,127.8,7,13,91),(-2428.3,-14664.8,120.8,-8,22,309)]),
 ('Yura',[-3500.5,-15410.2,11.3],1.017,.986,528,[(-3522.7,-15482.4,153.3,-1,39,36),(-3478.3,-15481.7,144.8,-17,10,105)]),
 ('Grigory',[-2966.5,-15410.1,11.3],.997,1.07,251,[(-2988.7,-15477.8,147.5,-20,14,71),(-2944.3,-15475.5,149.9,7,32,214)])]
athletes=[
 ('Boris',[-1457.,12334.25,70.],0.,.985,1.024,180,[(36,229.8),(63.6,)]),
 ('Oleg',[-1457.,12465.75,70.],180.,1.014,.962,180,[(121.8,291.6),(154.8,)]),
 ('Sasha',[-1500.,13199.,0.],0.,1.002,1.044,72,[(120,),(300,)]),
 ('Misha',[-1720.,12670.,70.],180.,1.01,1.003,60,[(0,),(360,)]),
 ('Gleb',[-977.,12872.75,0.],0.,.958,.967,225,[(24,201),(48,)]),
 ('Igor',[-977.,13004.25,0.],180.,1.032,1.071,225,[(109,281),(139,)]),
 ('Petr',[-2419.,12552.,0.],0.,1.006,1.087,107,[])]
def handq(d,tangent,normal):
 # Roll about the long finger axis even at a half turn, avoiding antipodal ambiguity.
 x=mul(unit(tangent),d)
 q=rotlink(X,x)
 y=unit(sub(normal,mul(x,dot(x,normal))))
 y=mul(y,-d)
 a=turn(q,Y)
 return qmul(axis(x,math.degrees(math.atan2(dot(cross(a,y),x),dot(a,y)))),q)
def plant(i,p):
 name,o,h,w,n,ctrl=workers[i]
 phase=p*T
 mixL=min(1.,max(0.,.7+.92*sin(phase+math.radians(87*i))))
 if i%2:mixL=1-mixL
 gaze=2*mixL-1
 f=stand(h=91.3+.41*sin(2*phase),tilt=9+1.9*sin(2*phase)+1.2*gaze,nod=9+3*cos(phase),roll=2*gaze,yaw=2.2*gaze,slide=1.6*gaze)
 pivot(f,'head',Z,-9*gaze)
 for j,(s,d) in enumerate(sides):
  x,y,z,mid,stroke,offset=ctrl[j]
  cyc=(3 if i%2==j else 4)
  theta=math.radians(mid+stroke*(mixL if j==0 else 1-mixL)*sin(cyc*phase+math.radians(offset)))
  # Grip midpoint is 19 cm back from the pivot, on the handwheel grip axis.
  g=[(o[0]-x)/w,(o[1]-y-18.7*cos(theta)-3)/h,(z-o[2]-18.7*sin(theta))/h]
  q=handq(d,[-.09*d,.89,.16+.52*sin(theta)],[-d,-.04,-.53])
  arm(f,s,d,g,q,[d*.63,-.65,-1],label=name+s)
  digits(f,s,'brush')
 return f
def blow(p,beats,width):
 return max(smooth(1-abs((p*360-x+180)%360-180)/width) for x in beats)
def gym(i,p):
 name,o,yaw,h,w,n,beats=athletes[i]
 if i==6:
  f=stand(h=92+.27*cos(p*T),tilt=1.6+1.2*sin(p*T),roll=-1.1*cos(T*p),nod=3+3*cos(T*p))
  for s,d in sides:
   amt=.5-.5*d*cos(T*p)
   g=[d*28,8+27*cos(-1.12+2.35*amt),116+27*sin(-1.12+2.35*amt)]
   q=handq(d,[0,cos(-1.12+2.35*amt),sin(-1.12+2.35*amt)],[0,-sin(-1.12+2.35*amt),cos(-1.12+2.35*amt)])
   arm(f,s,d,g,q,[d*.95,-.5,-1],label=name+s)
   digits(f,s,'brush')
  return f
 if i==3:
  l,r=max(0.,1-2*p),max(0.,2*p-1)
  pressure=0.
  pulse=0.
 else:
  width=[15,15,34,0,11,11][i]
  l,r=[blow(p,k,width) for k in beats]
  pressure=0. if i==2 else max(blow(p,k,width+4) for k in athletes[i^1][-1])
  pulse=sin(p*T*(2 if i==2 else 4)+i)
 drive=max(l,r)
 f=stand(h=84.6+1.35*pulse-1.6*pressure-1.7*drive,tilt=6.7+4.8*drive-1.8*pressure,roll=-3*pulse+6*pressure,
         yaw=9+19*l-32*r,slide=2.6*pulse-5.3*pressure,nod=2+2.5*pressure)
 f['pelvis'][1]=2+8.8*drive-4.1*pressure
 for s,d in sides:
  foot(f,s,[d*13.8,d*21.6,9+(1-d)*2.1*r],-9 if d==1 else 28,-14*r if d==-1 else 0,[d*.28,1,0])
  ext=l if d==1 else r
  low=1 if (d<0 and i in (0,5)) else 0
  stop=(71 if i==2 else 75 if i==3 else 80.3)
  guard=[d*(16-4*pressure)+2.4*pulse,34.8+3.1*d-1.6*pressure,142.8+3*pulse-1.6*d-1.8*pressure]
  hit=[d*(6 if i==2 else 10)/w,stop/h,((146 if d==1 else 140) if i==2 else 149-19*low)/h]
  g=lerp(guard,hit,ext)
  g[0]+=d*4*sin(pi*ext)
  # Treat the closed glove as the end of the forearm. Solve the elbow
  # against the padded knuckle, not against an independently posed wrist.
  shoulder=fk(f,'upperarm_'+s)[0]
  a0=length(f['lowerarm_'+s][:3])
  b0=length(f['hand_'+s][:3])+9.2
  pole=[d*(.43+.65*ext),-.49,-1+.65*ext]
  ray=sub(g,shoulder)
  L=max(abs(a0-b0)+.16,min(length(ray),a0+b0-.24))
  U=unit(ray)
  V=unit(sub(pole,mul(U,dot(U,pole))))
  proj=(L*L+a0*a0-b0*b0)/(2*L)
  rise=sqrt(max(0.,a0*a0-proj*proj))
  tangent=unit(sub(mul(U,L-proj),mul(V,rise)))
  normal=lerp([-.9*d,-.28,0],[-.34*d,0,-1],ext)
  q=handq(d,tangent,normal)
  arm(f,s,d,add(shoulder,mul(U,L)),q,pole,[9.2*d,0,0],label=name+s)
  digits(f,s,'brush')
 return f
def scores(f):
 out=[]
 for side,d in sides:
  cache={}
  E,_=fk(f,'lowerarm_'+side,cache)
  W,Q=fk(f,'hand_'+side,cache)
  F=unit(sub(W,E))
  V=turn(Q,[d,0.,0.])
  tip=add(W,mul(V,9.2))
  out.append([round(math.degrees(math.acos(max(-1,min(1,dot(F,V))))),4),tip])
 return out
if __name__=='__main__':
 prev=wd.parent/'crowd17f'
 report=json.loads((prev/'ContactsF.json').read_text('utf8'))
 issues={}
 for i,(name,loc,yaw,h,w,n,_) in enumerate(athletes[:6]):
  key=name+'F'
  orig=json.loads((prev/('keys_'+key+'.json')).read_text('utf8'))
  authored=[gym(i,j/n) for j in range(n+1)]
  report[key]=export(key,authored)
  before=[scores({**mesh,**r}) for r in orig]
  now=[scores(f) for f in authored]
  delta=[length(sub(a[1],b[1])) for f0,f1 in zip(before,now) for a,b in zip(f0,f1)]
  metrics=dict(oldMaxWrist=max(o[0] for fr in before for o in fr),maxWrist=max(o[0] for fr in now for o in fr),maxDriftCm=round(max(delta),4))
  print('Alignment',name,metrics)
  issues[name]=metrics
 (wd/'ContactsF.json').write_text(json.dumps(report,indent=2))
 (wd/'Alignment.json').write_text(json.dumps(issues,indent=2))
