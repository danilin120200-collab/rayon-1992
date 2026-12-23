"""Re-solve four upper-body contacts on the existing Victor animation tracks.
Run offline with Python -B. The *.json from 17c stays immutable.
"""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCE=HERE.with_name('act17c')
sys.dont_write_bytecode=True
sys.path.insert(0,str(SOURCE))
import actions as c
from actions import *
c.out=HERE

def pos(f,b,off):
 p,q=fk(f,b)
 return add(p,turn(q,off))

def solve(f,s,d,target,q,pole,blend=1,off=None):
 # Blend in joint space after solving the entire chain. The start and end
 # poses are preserved and the unedited side is independent of this fit.
 if blend<=0:return
 g=copy(f)
 arm(g,s,d,target,q,pole,off)
 for stem in ('upperarm','lowerarm','hand'):
  b=stem+'_'+s
  f[b][3:7]=qmix(f[b][3:7],g[b][3:7],blend)

def ledge(f,i):
 # BP_BlockHUD's high obstacle arc, normal garage grab. Capsule half-height
 # is 92 cm, shell foot offset 0.9 cm. Compute the plane in local space.
 p=i/30
 contact=hump(p,.098,.224,.479,.695)
 pull=gate(p,.265,.618)
 lip=(84-128*pull)*(1-gate(p,.571,.808))-72*gate(p,.571,.808)+91.1
 y=34.-55.*gate(p,.531,.752)
 for s,d in sides:
  if contact<=0:continue
  goal=[d*22.2,y+3.4,lip+1.68]
  # Opening the fingers enables weight bearing on top of the roof. A
  # curled thumb stays at the front edge rather than under the slab.
  q=handq(d,[-.11*d,1,-.04],[.12*d,-.04,-1])
  digits(f,s,'open',contact)
  for j,stem in enumerate(('index','middle','ring','pinky')):
   locally(f,stem+'_01_'+s,Z,[-1.,3.7,8.,17.][j]*contact)
  solve(f,s,d,goal,q,[1.15*d,-1,-.38],contact,[8.0*d,-.18*d,0])
  if contact>=.999:
   r=[pos(f,k+'_03_'+s,[d*2.15,0,0])[2]-lip for k in ('index','middle','ring','pinky')]
   samples['ledge'].append([i,s,*r])

def fuel(f,i):
 # Only the support hand. Return it to the outside of the quarter panel
 # while the flap opens, then flatten the hand against the trunk lid.
 t=i/30
 openlid=smooth((min(t,6.4-t)-.35)*1.78)
 rest=vehicle_point(add(CAP,lerp([-7.6,-12.7,2.4],[4.3,-29,9.9],openlid)),-23)
 q=handq(1,[-.11,1,-.42+.205*openlid],[-.17+.24*openlid,-.41,-1])
 solve(f,'l',1,rest,q,[.58,-.8,-1])
 samples['fender'].append([i,*[pos(f,k+'_03_l',[2.15,0,0])[2] for k in ('index','middle','ring','pinky')]])

def seated(f,i):
 # Open the fingers a little so the heel of each palm descends, rather
 # than balancing on two fingertips. Account for the staggered knees.
 w=gate(i/30,.44,1)
 for s,d in sides:
  v=pos(f,'hand_'+s,[8*d,-3.15*d,0])
  v=add(v,[-1.4*d,.6, -1.15 if d>0 else -2.37])
  q=handq(d,[-.18*d,1,-.17],[-.24*d,.12,-1])
  digits(f,s,'open',.385*w)
  solve(f,s,d,v,q,[d*.72,-.8,-1],w)
  if i==30:samples['seated'].append([s,*[pos(f,k+'_03_'+s,[d*2.15,0,0])[2] for k in ('index','middle','ring','pinky')]])

def brush(f,i):
 t=1.8+i/30
 w=hump(t,1.8,1.937,4.118,4.23)
 if not w:return
 u=hump(t,1.866,2.271,3.77,4.177)
 a=8+2.5*sin(math.radians(t*1531))*hump(t,2.265,2.40,3.61,3.76)
 # Keep the socket-to-lips target. Rotate wrist about the grip so the
 # handle occupies the channel formed by the fingers, across the palm.
 z=mul(turn(qmul(axis(Z,90+115*u),axis(Y,-(76+(a-76)*u))),X),-1)
 x=lerp([-.08,1,.05],[-.2,.37,1],u)
 x=unit(sub(x,mul(z,dot(x,z))))
 q=fromxy(x,cross(z,x))
 q=qmul(q,axis(Y,9.7))
 v=pos(f,'hand_l',BRUSH)
 # Reduce the over-high arc when going from the cup to the mouth.
 v[2]-=6.9*sin(pi*u)
 solve(f,'l',1,v,q,[.70,-.22,-1],w,BRUSH)
 for j,k in enumerate(('index','middle','ring','pinky','thumb')):
  for h,delta in enumerate(((-7,-8,-7),(-10,-8,-8),(-7,-5,-6),(10,4,0),(0,0,0))[j]):
   locally(f,k+'_0'+str(h+1)+'_l',Z,w*delta)
 # Bring the thumb pad and little finger into opposition, leaving the
 # shaft clear of the thumb's intermediate and proximal bones.
 locally(f,'thumb_01_l',Y,-11.0*w)
 locally(f,'pinky_01_l',Y,6.0*w)
 locally(f,'pinky_01_l',Z,13.5*w)
 if w>=.999:
  gaps=[]
  for finger in ('index','middle','ring','pinky','thumb'):
   line=[fk(f,finger+'_0'+str(n)+'_l')[0] for n in (1,2,3)]+[pos(f,finger+'_03_l',[2.15,0,0])]
   gaps.append(min(length(cross(sub(lerp(x,y,n/16),v),z)) for x,y in zip(line,line[1:]) for n in range(17)))
  samples['brush'].append([i,*gaps,length(sub(v,pos(f,'hand_l',BRUSH)))])

samples={x:[] for x in ('brush','ledge','fender','seated')}
def build():
 report={}
 for name,fn in [('ClimbC',ledge),('RefuelC',fuel),('SofaC',seated),('BrushC',brush)]:
  src=json.loads((SOURCE/('keys_'+name+'.json')).read_text('utf8'))
  fs=[]
  for i,base in enumerate(src):
   f=copy(base)
   fn(f,i)
   for bone in bones:
    allowed=('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')
    if not bone.startswith(allowed) or name in ('RefuelC','BrushC') and bone.endswith('_r'):
     assert f[bone]==base[bone],(name,i,bone)
   fs.append(f)
  if name=='ClimbC':
   # Relax arm extension smoothly after releasing the planted hands.
   # The measured weight-bearing keys 7..14 remain exact.
   for _ in range(3):
    previous=fs[:]
    for i in range(15,21):
     v=mix(previous[i-1],previous[i+1],.5)
     fs[i]=copy(previous[i])
     for b in bones:
      if b.startswith(('upperarm','lowerarm','hand')):
       fs[i][b][3:7]=qmix(previous[i][b][3:7],v[b][3:7],.53)
  if name=='BrushC':
   assert src[0]==fs[0] and src[-1]==fs[-1]
  # 17c tracks were already smoothed. Preserve unaffected keys exactly.
  temp='Fit_'+name
  report[name]=export(temp,fs)
  (HERE/('keys_'+temp+'.json')).replace(HERE/('keys_'+name+'.json'))
 assert max(v[-1] for v in samples['brush'])<.01
 assert min(min(v[2:]) for v in samples['ledge'])>.55
 assert max(max(v[2:]) for v in samples['ledge'])<1.10
 assert report['ClimbC']['deltaDeg']<=39
 (HERE/'ContactsE.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 (HERE/'FitE.json').write_text(json.dumps(samples,allow_nan=False),encoding='utf8')
 print('palm proxy clearance in cm',[[round(x,2)for x in r[2:]] for r in samples['ledge'][::2]])
 print('fender',samples['fender'][0],samples['fender'][73])
 print('seated',samples['seated'])
 print('shaft-to-digit min',list(map(min,zip(*[r[1:-1] for r in samples['brush']]))))
 print('grip maximum deviation (cm)',max(v[-1] for v in samples['brush']))
if __name__=='__main__':build()
