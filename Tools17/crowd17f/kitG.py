"""Refit the existing boxing and plant protective gear to UE Victor bone spaces.
Blender importer exchanges XY. Keep the existing UVs, per-actor palettes and worn edges.
"""
from ext import *
from sessions import *
kit={}
def accessory(name,tag,key,bone,d=0):
 if bone=='head' or key.startswith('Petr'):return
 path=wd/('Kit17G'+name+'.bin')
 src=json.loads((w/('cast17'+tag.lower())/'parts.json').read_text('utf8'))['Cast17'+tag+'_'+key]['label']
 slots=[]; layers=[]
 with path.open('wb') as fp:
  for i,s,p,t in parts(tag,key):
   if bone=='head':
    if s not in ('FighterLeather09','VectorTwill15','FighterCotton09','Nickel'): continue
    m=np.array([[0,-1.,0],[1.,0,0],[0,0,1.]])
    r=inv(fk(mesh,'head')[1])
    rot=np.stack([turn(r,x) for x in m.T]).T
    # Calibrated to 169.75 cm joint, ears at 175 cm. Allow 2 mm above hair cards.
    off=np.array(turn(r,[0.,.6,-14.35]))
    sc=np.array([1.019,1.04,1.045])
   else:
    if not i: continue
    isbell=key.startswith('Petr')
    sign=-1 if isbell else 1
    rot=np.array([[d,0,0],[0,0,d*sign],[0,-sign,0]])
    off=np.array([-d*(24.2 if isbell else 23.9),-1.6*d if isbell else -1.4*d,0])
    sc=np.array([1.025,1.026,1.026]) if not isbell else np.ones(3)
   assert abs(np.linalg.det(rot)-1)<.0001
   pos=p[:,[1,0,2]].astype(float)
   nor=p[:,[4,3,5]].astype(float)
   p[:,:3]=((pos*sc)@rot.T+off*.01)[:,[1,0,2]]
   x=d*p[:,1].astype(float)*100.
   r=1.05+.22*np.exp(-((x-5)/4.3)**2)
   slope=-.44*(x-5)/4.3**2*np.exp(-((x-5)/4.3)**2)*d*100.
   p[:,0]=(p[:,0]+.014*d)*r-.014*d
   p[:,2]*=r
   p[:,1]+=d*.012*np.clip((x+1.)/10.,0.,1.)
   nn=(nor/sc)@rot.T
   nn[:,1:]/=r[:,None]
   nn[:,0]-=(nn[:,1]*(p[:,0]+.014*d)+nn[:,2]*p[:,2])*slope/r
   nn[:,0]/=1+.12*((x>-1)&(x<9))
   p[:,3:6]=(nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-8))[:,[1,0,2]]
   assert np.isfinite(p).all() and t.min()>=0 and t.max()<len(p)
   fp.write(p.tobytes());fp.write(t.tobytes())
   slots.append(i);layers.append((s,len(p),t.size))
 if layers:kit[name]=dict(src=src,bone=bone,slots=slots,layers=layers)
roster={}
for i,(name,o,h,width,n,ctrl) in enumerate(workers):
 roster[name]=[o[:1]+[o[1]-3,o[2]],180,width,h,h,n,ctrl]
for i,(name,o,yaw,h,width,n,beats) in enumerate(athletes):
 roster[name]=[o,yaw,width,h,h,n,[]]
 for s,d in sides:accessory(name+s,'E',name+'_Guard'+s.upper(),'hand_'+s,d)
roster['Nikolay']=[[-3990.,-12460.,0.],-90.,1.073,.966,.947,0,[]]
for name in roster:accessory(name+'hat','C',name+'_Head','head')
(wd/'kitG.json').write_text(json.dumps(kit,indent=2))
(wd/'rosterG.json').write_text(json.dumps(roster,indent=2))
print(len(kit),len(roster))
