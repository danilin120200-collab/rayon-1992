from gas import *
v=json.loads((HERE/'nozzle0.json').read_text('utf8'))
r0=qmul(qmul(axis(X,v[3]),axis(Y,v[4])),axis(Z,v[5]))
car=axis(Z,113)
start,ori=fk(f,'hand_r')
p0=moved(v,local(start))
q0=qmul(qmul(r0,inv(car)),ori)
def fit(src,i):
 t=i/30
 lift=smooth((min(t,6.4-t)-.58)*1.21)
 nozzle=add(CAP,lerp([-39,9,10],[-18.8,0,-1.7],lift))
 nozzle[2]+=13*lift*(1-lift)
 nq=qmul(car,qmul(axis(Z,-24*(1-lift)),axis(Y,11*(1-lift))))
 root=turn(car,nozzle)
 target=add(root,turn(nq,p0))
 g=copy(src)
 initial=gaitbase(.22,.05)
 for k in ('upperarm_r','lowerarm_r','hand_r'):g[k]=initial[k]
 arm(g,'r',-1,target,qmul(nq,q0),[-.5,-1,-.38],[0,0,0])
 for j in range(5):bend(g,j,v[6+j*4:10+j*4+(2 if j==4 else 0)])
 err=length(sub(fk(g,'hand_r')[0],target))
 return g,err,root,nq
def gaps(g,root,nq):
 points=[[turn(inv(nq),sub(p,root)) for p in finger(g,'r',-1,k)] for k in keys]
 return [min(seg(p,*rod) for p in row for rod in rods) for row in points]
frames=json.loads((HERE.with_name('act17e')/'keys_RefuelC.json').read_text('utf8'))
result=[fit(src,i) for i,src in enumerate(frames)]
print('max IK cm',max(t[1] for t in result))
allstats={}
for label,seq in (('original',frames),('updated',[t[0]for t in result])):
 rows=[gaps(f,r,n) for f,(_,_,r,n) in zip(seq,result)]
 allstats[label]={k:round(min(r[i] for r in rows),4)for i,k in enumerate(keys)}
print('nozzle clearance',allstats)
assert min(allstats['updated'].values())>.7
(HERE/'nozzle_clearance.json').write_text(json.dumps(dict(metrics='Minimum finger axis to nozzle cylinder surface in cm; 193 poses, 19 samples per finger. Not a skin test.',maxIKErrorCm=max(t[1] for t in result),**allstats),indent=2),encoding='utf8')

for i in [0,32,90,160,192]:
 g,err,root,nq=result[i]
 print(i,'prior',gaps(frames[i],root,nq),'new',gaps(g,root,nq))
changed={}
for b in bones:
 arr=[]
 for g,_,_,_ in result:
  q=unit(g[b][3:7])
  if arr and dot(arr[-1],q)<0:q=mul(q,-1)
  arr.append(q)
 if not any(abs(dot(x[b][3:7],q))<.99999999999 for x,q in zip(frames,arr)):continue
 assert b.endswith('_r')
 delta=max(math.degrees(2*math.acos(min(1,dot(a,c)))) for a,c in zip(arr,arr[1:]))
 print(b,round(delta,3))
 changed[b]=arr
assert len(changed)==18 and max(t[1] for t in result)<.1
(HERE/'refuel_tracks.json').write_text(json.dumps({'RefuelC':changed},separators=(',',':'),allow_nan=False),encoding='utf8')
