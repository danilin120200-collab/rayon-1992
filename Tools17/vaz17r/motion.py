"""Sample a right hand travelling to the actual HandWheelOctober07 horn pad.
Keep the opposite driver's grip, steering and pedals from the P2 driver data.
"""
import sys,json,math
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'vaz17p'))
from pose import *
here=Path(__file__).resolve().parent
centre=[HUB[1]-34,-HUB[0]-4,HUB[2]]
PALM=[-6.7,2.1,0.]
def tip(f,name):
 pos,q=fk(f,name+'_03_r')
 return add(pos,turn(q,[-2.15,0.,0.]))
def rimdist(p):
 x,y,z=sub(p,centre)
 return math.hypot(math.hypot(x,.37*y+.929*z)-17.5,.929*y-.37*z)-1.4
def solve(f,steer,i):
 p=gate(i,0.,9.)
 hand,raw=fk(f,'hand_r')
 wheel=axis([0,-.929,.37],28*steer)
 # Palm normal faces pad. The heel of the hand clears the wheel during transfer.
 goal=add(centre,turn(wheel,[0.,-5.77,.6]))
 if i:
  digits(f,'r','open',gate(i,0.,6.0))
  q=handq(-1,[.88,.18,.45],[0,.929,-.37])
  v=PALM
  arc=mul([-1.85,-11.7,4.2],4*p*(1-p))
  point=add(lerp(hand,sub(goal,turn(q,v)),p),arc)
  if i>1:arm(f,'r',-1,point,qmix(raw,q,p),lerp([-.68,-.22,-1],[-.54,-.84,-1],p),[0,0,0])
 return goal
def make():
 fs=legs('DriverC')
 clip=[]; dev=[]; stats=[]
 for n in range(0,61,15):
  for i in range(10):
   f=copy(fs[n])
   goal=solve(f,n/30.-1,i)
   for b in bones:
    q=unit(f[b][3:7])
    if clip and dot(q,clip[-1][b][3:7])<0:q=mul(q,-1)
    f[b][3:7]=q
    if i:dev.append((round(math.degrees(2*math.acos(min(1.,abs(dot(f[b][3:7],clip[-1][b][3:7]))))),1),b,i,n))
   clip.append(f)
   tips=[tip(f,b)for b in ('index','middle','ring','pinky','thumb')]
   wrist,q=fk(f,'hand_r')
   delta=length(sub(goal,add(wrist,turn(q,PALM))))
   points=tips+[fk(f,b+'_0%d_r'%j)[0]for b in ('index','middle','ring','pinky','thumb') for j in (1,2,3)]
   gap=min(map(rimdist,points))
   pad=min((centre[1]-u[1] for u in points if abs(u[0]-centre[0])<9 and abs(u[2]-centre[2])<5),default=100.)
   if i==9 or n==30:print(n,i,round(gap,2),round(delta,2),round(pad,2),[[round(k,2)for k in u]for u in tips[:3]])
   assert length(sub(fk(f,'hand_l')[0],fk(fs[n],'hand_l')[0]))<0.0001
   stats.append([n,i,delta,gap,pad])
 print('max step',max(dev),'min rim',min(r[3]for r in stats),'min pad',min(r[4]for r in stats))
 assert max(s[2]for s in stats if s[1]==9)<.05
 (here/'HornR.json').write_text(json.dumps(clip,separators=(',',':'),allow_nan=False),'utf8')
 (here/'fit.json').write_text(json.dumps(dict(columns=['steerFrame','pressFrame','palmToTargetCm','minimumSampleToRimCm','minBadgePlaneCm'],data=stats,peakRotationStep=max(dev)),indent=2),'utf8')
def frame(t,side):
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
 return at,axis(Z,90.+face),face

def local(f,at,rot,key,offset=(0.,0.,0.)):
 point,q=fk(f,key)
 return add(at,turn(rot,add(point,turn(q,offset))))

def safe_arm(f,original,s,offset,control):
 # Preserve the contact (wheel, radio, gear lever) under a spine adjustment.
 a,b,c=['%s_%s'%(k,s) for k in ('upperarm','lowerarm','hand')]
 goal,q=fk(original,c)
 source=fk(original,a)[0]
 ray=unit(sub(goal,source))
 elbow=sub(fk(original,b)[0],source)
 pole=unit(sub(elbow,mul(ray,dot(elbow,ray))))
 ik(f,a,b,c,add(goal,offset),unit(add(pole,control)),q)

def adjusted(f,weight=1.,cross=0.,side=1,face=0.,slide=0.):
 original=copy(f)
 forward=turn(axis(Z,-90-face),[-20.45*cross-3.*slide,0.,0.])
 f['pelvis'][:3]=add(f['pelvis'][:3],add(forward,[0.,0.,-2.65*weight-7.5*cross-2.8*slide]))
 trunk(f,tilt=4.*weight-19.*cross+2.*slide,roll=11.*cross*side,nod=5.*weight+24.*cross+7.*slide)
 for s,d in sides:
  near=d==side
  # The trailing hand follows the door, inside hand gets clear of the B pillar.
  delta=turn(axis(Z,-90-face),[-(13. if not near else 21.)*cross,side*(3. if near else -23.)*cross,(2. if near else -9.)*cross])
  control=turn(axis(Z,-90-face),[-(.19 if not near else .17)*cross,-.49*d*weight*(1.-cross),-.09*weight-(1.4*cross if not near else 0.)])
  if near and side<0:control[0]+=.23*slide
  safe_arm(f,original,s,delta,control)

def seated(f):
 adjusted(f)
 for s,d in sides:
  foot(f,s,[d*8.+5.7,60.+d,44.5],0.,12.,[d*.13,.25,1])
 return f

def path(i,keys):
 # Monotone cubic in each coordinate, zero velocity at planted feet.
 if i<=keys[0][0]:return list(keys[0][1:])
 if i>=keys[-1][0]:return list(keys[-1][1:])
 n=next(j for j in range(len(keys)-1) if keys[j][0]<=i<keys[j+1][0])
 a,b=keys[n:n+2]
 h=b[0]-a[0]
 t=(i-a[0])/h
 def slope(j,k):
  if j==0 or j+1==len(keys):return 0.
  x,y,z=keys[j-1:j+2]
  p=(y[k]-x[k])/(y[0]-x[0])
  q=(z[k]-y[k])/(z[0]-y[0])
  return 2*p*q/(p+q) if p*q>0. else 0.
 return [a[k]+(b[k]-a[k])*t*t*(3.-2*t)+h*t*(1.-t)*((1.-t)*slope(n,k)-t*slope(n+1,k))
         for k in range(1,len(a))]

# Extra height and toe-out keep the shoes above the central transmission tunnel.
# Degrees are measured about each ankle in the local yaw/pitch frame.
params=(14.,7.,39.5,-17.)

def board_route(f,i,side):
 if i<=17:return
 t=i/60.
 original=copy(f)
 at,rot,face=frame(t,side)
 cross=hump(i,24.,29.,34.,40.)
 slide=hump(i,40.,47.,54.,60.) if side<0 else 0.
 f["pelvis"][2]-=2.3*hump(i,27.,30.,31.,33.7)
 f["pelvis"][2]+=1.9*hump(i,30.,32.,32.,33.6)
 tuck=hump(i,32.,34.,35.,38.)
 trunk(f,nod=14.*tuck,tilt=2.5*tuck+3.5*hump(i,54.,56.,58.,60.))
 adjusted(f,gate(i,21.,34.),cross,side,face,slide)
 for s,d in sides:
  near=d==side
  phase=gate(i,30.,44.) if near else gate(i,18.,36.)
  if near:
   # Outside foot bears the weight while the first shoe clears the sill.
   x,y,z,pitch=path(i,[(18,-16,159,9,0),(21,-15,163,9,0),(26,-9,131,12,0),(29,-21,105,9,0),(31,-21,105,9,0),
         (34,-32,102,34,3),(37,-41,91,57,4),(40,-47,74,57,7),(43,-56,57,48,9),(47,-63,50,45,12)])
  else:
   x,y,z,pitch=path(i,[(18,17,142,9,0),(22,-1,125,23,1),(25,-26,101,49,6),(28,-40,79,56,6),
         (31,-53,57,47,4),(34,-60,39,45,8),(39,-63,32,45,12)])
  p=turn(inv(rot),sub([x,y*side,z],at))
  target=[d*8.+5.7,60.+d,44.5]
  p=lerp(p,target,gate(i,37. if not near else 44.,47. if not near else 50.))
  # Lift the legs independently for the passenger-to-driver transfer.
  if side<0:
   lead=d>0
   guide=gate(i,37.,43.) if lead else gate(i,43.,47.)
   lateral=path(i,[(42,-33 if lead else -49,), (46,-33 if lead else -49,), (51,3 if lead else -32,), (55,39 if lead else -17,), (59,47.7 if lead else 31.7,)])[0]
   lift=hump(i,45. if lead else 50.,49. if lead else 53.,53. if lead else 57.,60.)
   point=[-64.-d+20.*lift,lateral,44.5+29.*lift]
   az,ax,aa,ap=params
   peak=hump(i,47. if lead else 51.,50. if lead else 54.,53. if lead else 57.,56. if lead else 60.)
   transfer=(-1.,3.,0.) if lead else (-.34,3.0,.2)
   under=hump(i,49. if lead else 55.,50. if lead else 56.,51. if lead else 57.,52. if lead else 58.)
   point[0]+=ax*peak-transfer[0]*under
   point[2]+=az*peak+transfer[1]*under
   if not lead:point[1]+=3.2*hump(i,57.,59.,59.,60.)
   if not lead:point[2]+=5.*hump(i,57.,59.,59.,60.)
   p=lerp(p,turn(inv(rot),sub(point,at)),guide)
   pitch-=26.*lift-ap*peak-transfer[2]*under
   if not lead:pitch-=4.*hump(i,57.,58.,58.,59.)
  yaw=-face*gate(i,18.,27.)
  pole=turn(axis(Z,yaw),[d*.13,1-.75*phase,phase+.2*sin(pi*phase)])
  if not near:pole[0]+=side*(-1.43)*hump(i,26.,30.,35.,41.)
  if side<0:pole[0]+=d*.06*hump(i,39.,46.,53.,60.)
  if side<0:pole[0]+=(-.62 if d>0 else .5)*hump(i,47. if d>0 else 52.,50. if d>0 else 55.,52. if d>0 else 57.,56. if d>0 else 60.)
  if side<0:yaw-=d*aa*peak
  foot(f,s,p,yaw,pitch,pole)
  for b in ['thigh_','calf_','foot_','ball_']:
   bone=b+s
   f[bone][3:7]=qmix(original[bone][3:7],f[bone][3:7],gate(i,17.,23.))

def save(name,frames):
 dev=[]
 for i,f in enumerate(frames):
  for b in f:
   q=unit(f[b][3:7])
   if i:
    prev=frames[i-1][b][3:7]
    if dot(q,prev)<0:q=mul(q,-1)
    dev.append((round(math.degrees(2*math.acos(min(1.,dot(q,prev)))),1),b,i))
   f[b][3:7]=q
 print(name,len(frames),max(dev),max(v for v in dev if v[1].startswith(('calf','thigh','foot'))))
 (here/(name+'.json')).write_text(json.dumps(frames,allow_nan=False,separators=(',',':')),'utf8')

def routes():
 for side,key,new in [(1,'BoardC','BoardLeftR'),(-1,'BoardRC','BoardRightR')]:
  fs=legs(key)
  for i,f in enumerate(fs):
   board_route(f,i,side)
  save(new,fs)
def companions():
 for src,alias in [('DriverC','DriverR'),('RadioC','RadioR'),('ShiftP','ShiftR'),('HornR','HornR')]:
  if src=='ShiftP':frames=json.loads((here.parent/'vaz17p'/'shift.json').read_text('utf8'))
  elif src=='HornR':frames=json.loads((here/'HornR.json').read_text('utf8'))
  else:frames=legs(src)
  worst=0.
  for f in frames:
   ref=copy(f)
   seated(f)
   for s,_ in sides:
    worst=max(worst,length(sub(fk(f,'hand_'+s)[0],fk(ref,'hand_'+s)[0])))
  print(alias,'maximum wrist change cm',worst)
  save(alias,frames)
if __name__=='__main__':
 routes()
 if '--all' in sys.argv:
  make()
  companions()
