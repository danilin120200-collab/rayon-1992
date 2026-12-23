"""Bake the interaction on the Victor body rig. No changes to the garage,
the vehicle damage states, six-second action or camera and input lock.
All spatial values are UE cm in the sprung shell's reference frame."""
from pathlib import Path
import sys
src=Path(__file__).resolve().parent
sys.path.insert(0,str(src.parent/'act17c'))
import actions as a
from actions import *
a.out=src

# Measured outside edge of Bonnet{0..4}v134 in each crush state, relative
# to its hinge. The hinge is (-121.8, 0, 98.7) in SprungShell131 coordinates.
lips=[(-78.45,54.67,-13.38),(-74.32,54.43,-14.41),(-69.82,54.17,-15.54),
      (-64.57,53.87,-16.85),(-59.69,53.58,-18.07)]
def workspace(v,d):
 return [-d*(v[0]+158.),106.-d*v[1],v[2]-.95]
def plate(t,d,n):
 lift=gate(t,.91,1.67)-gate(t,4.29,5.02)
 x,y,z=lips[n]
 ang=math.radians(-62*lift)
 lip=workspace([-121.8+x*cos(ang)-z*sin(ang),d*y,98.7+x*sin(ang)+z*cos(ang)],d)
 return lift,lip
def wrench(t,d):
 # Socket134 rotates about the M16 stud. 13.5 is the moulded grip
 # centre height. Pick 16.2 cm out along the 8.2..21.7 cm rubber sleeve.
 clear=1.-gate(t,1.86,2.025)+gate(t,4.055,4.15)
 place=gate(t,1.83,2.14)-gate(t,3.94,4.19)
 pivot=workspace([-153.-2.*clear,d*(42.5+4.*clear),87.7+11.*(1.-place)],d)
 rock=sum(gate(t,b,b+.3)-gate(t,b+.3,b+.58) for b in (2.19,2.77,3.35))
 yaw=math.radians(202.-14.*d-44.*rock+90.*(1.+d))
 shaft=[cos(yaw),sin(yaw),0.]
 goal=add(pivot,add(mul(shaft,16.2),[0.,0.,13.5]))
 q=handq(d,mul(cross(Z,shaft),d),[0.,0.,-1.])
 q=qmul(q,axis(Y,25.0))
 off=[d*(8.56 if d>0 else 8.27),-3.13*d,0.]
 return goal,q,off,rock,shaft
def relax_grip(f,s,d,amount):
 digits(f,s,'brush',amount)
 for bone,xyz in release[d].items():
  for a,v in zip([X,Y,Z],xyz):
   if v:locally(f,bone+'_'+s,a,v*amount)
release={1: {'index_01': [0, 2, 9], 'index_02': [0, 0, -8], 'index_03': [0, 0, 0], 'middle_01': [0, 1, -6], 'middle_02': [0, 0, -9], 'middle_03': [0, 0, -1], 'ring_01': [0, 2, -3], 'ring_02': [0, 0, -3], 'ring_03': [0, 0, -3], 'pinky_01': [0, 7, 17], 'pinky_02': [0, 0, 6], 'pinky_03': [0, 0, 4], 'thumb_01': [4, 3, -21], 'thumb_02': [10, 18, -1], 'thumb_03': [0, 4, -1]}, -1: {'index_01': [0, 1, 8], 'index_02': [0, 0, -3], 'index_03': [0, 0, -1], 'middle_01': [0, 5, -2], 'middle_02': [0, 0, -6], 'middle_03': [0, 0, -2], 'ring_01': [0, 2, -4], 'ring_02': [0, 0, -2], 'ring_03': [0, 0, -3], 'pinky_01': [0, 3, 17], 'pinky_02': [0, 0, 8], 'pinky_03': [0, 0, 9], 'thumb_01': [4, 3, -23], 'thumb_02': [6, 19, 8], 'thumb_03': [1, 8, 4]}}
def actor(t,d,n):
 lift,lip=plate(t,d,n)
 goal,q,off,rock,_=wrench(t,d)
 lean=gate(t,.48,.915)-gate(t,5.02,5.44)
 engine=gate(t,1.54,2.10)-gate(t,3.93,4.42)
 hold=gate(t,1.514,1.85)-gate(t,4.15,4.44)
 work=gate(t,1.68,1.86)-gate(t,4.15,4.34)
 reach=gate(t,.45,.895)-gate(t,5.03,5.42)
 bend=lean*(30.-20.*lift+33.5*engine+2.25*rock)
 faceDown=lean*(14.-19.*lift+24.*engine)
 # Turn the near shoulder into the work. Knees remain flexed and both
 # support feet stay on the ground through the three power strokes.
 f=stand(h=92.65-lean*(6.2-5.3*lift+3.75*engine)-1.12*rock,tilt=bend,
         yaw=d*lean*(4.+4.8*engine-5.5*rock),roll=d*lean*(1.9-3.6*engine),
         slide=d*lean*(2.85-8.8*engine),nod=faceDown)
 f['pelvis'][1]=-2.-lean*(3.45-2.2*lift-1.65*engine)
 for s,sign in sides:
  foot(f,s,[sign*15.3,d*sign*6.8,9.12],-sign*7.,0.,[sign*.22,1.,0.])
  if sign==d:
   # The open hand slides to the free edge and rolls as the bonnet lifts.
   palm=handq(d,[-.11*d,1.,-.43+.61*lift],[.07*d,.04,-1.])
   at=add(lip,[-1.2*d,-.35,2.35])
   dest=lerp(at,goal,hold)
   dest=add(dest,[d*3.1*sin(pi*hold),-1.6*sin(pi*hold),2.6*sin(pi*hold)])
   orient=qmix(palm,q,hold)
   offset=lerp([8.2*d,-1.4*d,0.],off,hold)
   digits(f,s,'cup',reach)
   relax_grip(f,s,sign,work)
   sweep=rock if d>0 else 1.-rock
   pole=lerp([.88*d,-.45,-1.1],[d*(.76-.45*sweep),-.97,-.49],hold)
   label='tool' if work>.999 else 'bonnet' if hold<.001 else 'transition'
  else:
   # The far palm stays on the fixed fender while the working hand moves.
   dest=workspace([-136.,d*66.,98.55],d)
   orient=handq(sign,[.14*sign,1,-.28],[-.2*sign,0.,-1.])
   offset=[8.25*sign,-1.7*sign,0.]
   pole=[sign*.95,-.72,-.3]
   digits(f,s,'open',reach)
   label='brace'
  arm(f,s,sign,dest,orient,pole,offset,reach,label)
 # Walk into position and return over the same steps. Finish and start in
 # locomotion's actual relaxed stance. The runtime keeps the approach yaw.
 walkin=gate(t,.0,.22)-gate(t,.68,.899)
 walkout=gate(t,5.08,5.35)-gate(t,5.77,6.)
 step=walkin+walkout
 walking=sample(walk,(t if t<3 else 6.-t)*31)
 movement=mix(idle[0],walking,.74*step)
 out=mix(movement,f,gate(t,.32,.88)-gate(t,5.05,5.63))
 return out

def report(fs,d):
 rows={}
 limits={}
 errors=[]
 body=[]
 for k in range(181):
  t=k/30.
  f=fs[k]
  if k:
   for b in bones:
    ang=math.degrees(2*math.acos(min(1.,abs(dot(fs[k-1][b][3:7],f[b][3:7])))))
    if ang>limits.get(b,[0])[0]:limits[b]=[round(ang,2),k]
  if not (1.86<=t<4.15):continue
  w,q=fk(f,'hand_'+('l' if d>0 else 'r'))
  goal,_,off,_,shaft=wrench(t,d)
  tip=add(w,turn(q,off))
  errors.append(length(sub(goal,tip)))
  e=fk(f,'lowerarm_'+('l' if d>0 else 'r'))[0]
  body.append(math.degrees(math.acos(min(1.,dot(unit(sub(w,e)),turn(q,[d,0.,0.]))))))
 rows['ratchetCM']=round(max(errors),3)
 rows['turnDeg']=sorted(limits.items(),key=lambda z:-z[1][0])[:5]
 rows['wristDeg']=[round(min(body),2),round(max(body),2)]
 return rows
def main():
 allscores={}
 for s,d in sides:
  fs=[]
  for n in range(5):
   frames=[actor(i/30.,d,n) for i in range(181)]
   key=s+str(n)
   allscores[key]=report(frames,d)
   print(key,allscores[key],flush=True)
   fs.extend(frames)
   if 'probe' in sys.argv:break
  if 'probe' not in sys.argv:export('Service'+s.upper()+'N',fs)
 if 'probe' not in sys.argv:(src/'contact_service.json').write_text(json.dumps(allscores,indent=2))
if __name__=='__main__':main()
