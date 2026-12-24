"""Offline: check the shipped UE pose keys, contact envelopes, clips and DSL."""
from motion import ROOT,axis,Z,turn,lerp,fk,hump,length,dot,sub
from patch import apply
import math,json,hashlib
from pathlib import Path
import sys

def frames(name,n):
 fs=json.loads((ROOT/('keys_'+name+'.json')).read_text('utf8'))
 assert len(fs)==n
 for f in fs:
  assert all(all(math.isfinite(v) for v in x) and abs(length(x[3:7])-1)<.0001 for x in f.values())
 return fs

def arc(fs):
 return max(math.degrees(2*math.acos(min(1.,abs(dot(a[b][3:7],c[b][3:7]))))) for a,c in zip(fs,fs[1:]) for b in a)

def locker(name):
 fs=frames(name,157)
 assert arc(fs)<28.
 armclear,handclear=1e6,1e6
 for i,f in enumerate(fs):
  rot=axis(Z,102*hump(i/30,.63,1.10,4.32,4.82))
  def local(p):return turn(rot,sub(p,[-32.3,62.5,124.08]))
  def clearance(p):
   x,y,z=local(p)
   # Nominal 39.8 x 4.2 cm door, +0.2 cm front face.
   return math.hypot(max(0,x-39.8,-x),max(0,-y+.2,y-4.4))
  chain=[fk(f,k+'_r')[0] for k in ('upperarm','lowerarm','hand')]
  armclear=min(armclear,min(clearance(lerp(a,b,j/16)) for a,b in zip(chain,chain[1:]) for j in range(17)))
  handclear=min(handclear,min(clearance(fk(f,k)[0]) for k in f if k.endswith('_r') and k.startswith(('middle','ring','index','pinky','thumb'))))
  if i in (18,19,20,143,144):
   assert length(sub(local(fk(f,'middle_02_r')[0]),[32.3,-4.3,0]))<1.,i
  if 59<=i<=63:
   p=lerp(fk(f,'middle_02_l')[0],fk(f,'thumb_03_l')[0],.5)
   assert length(sub(p,[-11.8,70.7,136.]))<.2,(i,p)
 assert armclear>9 and handclear>2.3,(armclear,handclear)
 return dict(arm_cm=round(armclear,3),finger_cm=round(handclear,3),angle_per_frame=round(arc(fs),2))

def thread():
 fs=frames('GloveRopesR',75)
 # Recreate the nine baked ring09.py curve shapes, in deck coordinates.
 def distance(p,i):
  x,y,z=p
  q=max(0.,abs(x)*.01-.21)
  strain=1.-.84*min(1.,(q*q/(q+.13))/(1.17**2/1.30))
  gap=int(.48+8*hump(i/30,.11,.43,2.,2.35))*strain/8
  return min(math.hypot(y,z+.89-h) for h in (38.-9.*gap,68.-24.*gap,98.+45.*gap,128.+23.5*gap))
 legs,head,feet=1e6,1e6,1e6
 for i,f in enumerate(fs):
  head=min(head,distance(fk(f,'head')[0],i))
  for s in ('l','r'):
   chain=[fk(f,k+'_'+s)[0] for k in ('thigh','calf','foot','ball')]
   legs=min(legs,min(distance(lerp(a,b,j/20),i) for a,b in zip(chain[:2],chain[1:3]) for j in range(21)))
   feet=min(feet,min(distance(lerp(chain[2],chain[3],j/12),i) for j in range(13)))
 events=[next(i for i,f in enumerate(fs) if fk(f,k)[0][1]>=0.) for k in ('foot_l','head','pelvis','foot_r')]
 assert events[0]+7<events[1]<=events[2]<events[3]-8,events
 assert legs>11. and feet>9. and head>17.,(legs,feet,head)
 assert arc(fs)<24.
 return dict(lead_head_hips_trail=events,min_leg_cm=round(legs,2),min_foot_cm=round(feet,2),min_head_cm=round(head,2),angle_per_frame=round(arc(fs),2))

def partner():
 fs=frames('GlovePartnerR',365)
 # Keys 61, 122, 183, 244 start separate, independently sampled takes.
 assert arc(fs[:61])<27 and arc(fs[244:])<1.0
 assert fs[244]==fs[0] or all(length(sub(fk(fs[244],k)[0],fk(fs[0],k)[0]))<.0001 for k in ('head','hand_r','hand_l'))
 distances=[]
 for s in ('l','r'):
  for f in fs[244:]:
   x,y,z=fk(f,'lowerarm_'+s)[0]
   distances.append(math.hypot(y+30,z+.89-128.))
   assert fk(f,'hand_'+s)[0][2]<124
 assert min(distances)>6 and max(distances)<10.5
 return dict(elbow_rope_cm=[round(min(distances),2),round(max(distances),2)],idle_frames=len(fs)-244)

def check():
 src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT.parent.parent/'lab17/Rayon1992/SourceArt'
 h,d=[(src/(name+'.dsl')).read_text('utf8')for name in ('Block16','YardDriver17')]
 if 'A17_LockerTakeR' not in d:h,d=apply(h,d)
 assert d.count('(')==d.count(')') and h.count('(')==h.count(')')
 assert all(('A17_'+k+'.A17_'+k) in d for k in ('LockerTakeR','LockerStoreR','GloveRopesR','GlovePartnerR'))
 assert '17R.PartnerCollider17R.Bound' in d and '17R.Hook17R.Bound' in d
 for key,(n,k,checksum) in json.loads((ROOT/'gear.json').read_text('utf8')).items():
  data=(ROOT/(key+'.bin')).read_bytes()
  assert len(data)==44*n+12*k and hashlib.sha256(data).hexdigest()==checksum
 print(json.dumps(dict(take=locker('LockerTakeR'),store=locker('LockerStoreR'),ring=thread(),wait=partner()),indent=2))
if __name__=='__main__':check()
