"""Independent forward-kinematics checks in calibrated actor space.
Does not replace in-game validation of final deformation, tick order or attachments.
"""
from actions import *
def seq(k):
 return json.loads((out/('keys_'+k+'C.json')).read_text('utf8'))
def pos(f,b,off,cache=None):
 p,q=fk(f,b,cache)
 return add(p,turn(q,off))
def coord(x):return [round(i,3) for i in x]
def record(k,v):
 print(k,v);results[k]=v
def headspace(f,p):
 w,q=fk(f,'head')
 return turn(qmul(fk(mesh,'head')[1],inv(q)),sub(p,w))
results={'scope':'Offline bone centreline checks only. Results in centimetres. No skin collision, cooked runtime or input validation.'}
baked=out/'BakedC.json'
if baked.exists():
 b=json.loads(baked.read_text())
 record('sequencesBaked',len(b))
 record('maxAngleErrorDegAtSixSampledBones',max(max(x['rotationDeltaMaxDeg']) for x in b.values()))
def rimGap(p):
 x,y,z=sub(p,[HUB[1]-34,-HUB[0]-4,HUB[2]])
 return math.hypot(math.hypot(x,.37*y+.929*z)-17.5,.929*y-.37*z)-1.4
for s,d in sides:
 gaps=[[]for i in range(5)]
 centers=[]
 for i,f in enumerate(seq('Driver')):
  cache={}
  dx,dy=GRIP[s][:2]
  c=pos(f,'hand_'+s,[dx*d,dy*d,0],cache)
  centers.append(abs(rimGap(c)+1.4))
  for j,key in enumerate(('index','middle','ring','pinky','thumb')):
   line=[fk(f,key+'_0%d_'%k+s,cache)[0]for k in (1,2,3)]+[pos(f,key+'_03_'+s,[2.15*d,0,0],cache)]
   gaps[j].append(min(rimGap(lerp(x,y,n/16)) for x,y in zip(line,line[1:]) for n in range(17)))
 record('steering_'+s,{'fingerToTorusMin':coord([min(g)for g in gaps]),'maxCenterError':round(max(centers),4)})
 assert min(map(min,gaps))>.5
 assert max(centers)<.02
f=seq('Radio')[8]
tip=pos(f,'index_03_r',[-2.15,0,0])
record('radioTipShellLocal',coord([-tip[1]-4,tip[0]+34,tip[2]]))
assert length(sub(tip,[8.1-34,51.5-4,81.9]))<.01
for name in ('Buy','Return','Give','Take'):
 f=seq(name)[11]
 center=pos(f,'hand_r',APPLE)
 record(name+'At11of30',coord(center))
 expected=[-9,58,131] if name in ('Buy','Return') else [0,50,128 if name=='Give' else 124]
 assert length(sub(center,expected))<.01
for a,b in [('Wash','Brush'),('Jump','Fall'),('Fall','Land')]:
 x,y=seq(a)[-1],seq(b)[0]
 worst=max(math.degrees(2*math.acos(min(1.,abs(dot(x[k][3:],y[k][3:]))))) for k in bones)
 record(a+'To'+b+'DeltaDeg',round(worst,4))
 assert worst<.02
gaps=[]
for i,f in enumerate(seq('Wash')):
 if i<17 or i>43:continue
 for s,d in sides:
  for finger in ('index','middle','ring','pinky','thumb'):
   for n in (1,2,3,4):
    p=pos(f,finger+'_0%d_'%min(n,3)+s,[2.15*d if n==4 else .0,0.,0.])
    head=headspace(f,p)
    for sinv in (-1,1):
     # Eye neighbourhood is an estimate based on measured lips, not a landmark.
     gaps.append((length(sub(head,[sinv*3.2,10.05,5.9])),i,s,finger,n,coord(head)))
record('washFingerToEstimatedEyeMin',min(gaps))
tips=[]
for i,f in enumerate(seq('Brush')):
 t=1.8+i/30
 if not 2.32<=t<=3.69:continue
 scrub=sin(math.radians(1531*t))
 angle=math.radians(8+2.5*scrub)
 shaft=turn(axis(Z,-155),[11.065*cos(angle),1.4,11.065*sin(angle)])
 tip=headspace(f,add(pos(f,'hand_l',BRUSH),shaft))
 tips.append(tip)
record('bristlesInHeadSpaceMin',coord(list(map(min,zip(*tips)))))
record('bristlesInHeadSpaceMax',coord(list(map(max,zip(*tips)))))
for t in [1.8666667,4.2]:
 f=seq('Brush')[round(30*(t-1.8))]
 p=pos(f,'hand_l',BRUSH)
 record('gripAtCup'+str(t),coord(p))
 assert length(sub(p,[22.4,78.1,129.6]))<.5
(out/'FK17C.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n',encoding='utf-8')
