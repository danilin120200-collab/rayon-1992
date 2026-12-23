"""Victor 0.17 motion authoring. Local transforms in UE centimetres. Quaternions XYZW."""
from pathlib import Path
import math,json,statistics,re
here=Path(__file__).resolve().parent
def read(n):return json.loads((here/(n+'.json')).read_text(encoding='utf8'))
def save(n,obj): (here/(n+'.json')).write_text(json.dumps(obj,separators=(',',':'),allow_nan=False),encoding='utf8')
r=read('rig17')
parents,mesh,skeleton=r['parents'],r['mesh'],r['skeleton']
anatomy=re.compile(r'root|pelvis|head|neck_0[12]|spine_0[1-5]|(?:thigh|calf|foot|ball|clavicle|upperarm|lowerarm|hand|(?:index|middle|ring|pinky|thumb)_(?:0[123]|metacarpal))_[lr]')
bones=[b for b in r['bones'] if anatomy.fullmatch(b)]
X,Y,Z=[1,0,0],[0,1,0],[0,0,1]
def add(a,b):return [x+y for x,y in zip(a,b)]
def sub(a,b):return [x-y for x,y in zip(a,b)]
def mul(a,x):return [v*x for v in a]
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return [a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
def length(a):return math.sqrt(dot(a,a))
def unit(a):return mul(a,1/max(1e-10,length(a)))
def lerp(a,b,t):return [x+t*(y-x) for x,y in zip(a,b)]
def qmix(a,b,t):return unit(lerp(a,mul(b,-1) if dot(a,b)<0 else b,t))
def qmul(a,b):
 x,y,z,w=a
 i,j,k,l=b
 return [w*i+x*l+y*k-z*j,w*j+y*l+z*i-x*k,w*k+z*l+x*j-y*i,w*l-x*i-y*j-z*k]
def inv(a):return [-a[0],-a[1],-a[2],a[3]]
def turn(a,v):
 t=mul(cross(a,v),2.)
 return add(v,add(mul(t,a[3]),cross(a,t)))
def axis(v,deg):
 t=math.radians(deg*.5)
 return mul(unit(v),math.sin(t))+[math.cos(t)]
def rotlink(a,b):
 a,b=unit(a),unit(b)
 if dot(a,b)<-.99999:return axis(cross(a,Z if abs(a[2])<.9 else Y),180)
 return unit(cross(a,b)+[1+dot(a,b)])
def fk(f,b,cache=None):
 if cache is None:cache={}
 if b in cache:return cache[b]
 p,q=f[b][:3],f[b][3:7]
 if parents[b] != 'None':
  a,r=fk(f,parents[b],cache)
  p,q=add(a,turn(r,p)),qmul(r,q)
 cache[b]=(p,q)
 return p,q
def place(f,b,rot):
 q=fk(f,parents[b])[1]
 f[b][3:7]=unit(qmul(inv(q),rot))
def pivot(f,b,v,a):place(f,b,qmul(axis(v,a),fk(f,b)[1]))
def locally(f,b,v,a): f[b][3:7]=unit(qmul(f[b][3:7],axis(v,a)))
def look(f):
 return {b:[round(k,2) for k in fk(f,b)[0]] for b in 'pelvis foot_l ball_l thigh_r calf_r foot_r ball_r upperarm_r lowerarm_r hand_r middle_01_r head'.split()}
def check(name,frames):
 vel=[];bottom=[]
 for b in ['foot_l','foot_r']:
  tracks=[fk(f,b)[0] for f in frames]
  low=min(t[2] for t in tracks)
  bottom.append(round(low,2))
  for i,t in enumerate(tracks[1:-1],1):
   if t[2]<low+3:vel.append(mul(sub(tracks[i-1],tracks[i+1]),15))
 print(name,len(frames)-1,bottom,[round(statistics.median(v),1) for v in zip(*vel)],'Zpelvis',round(statistics.mean(f['pelvis'][2] for f in frames),2))
def convert(f):
 p={b:mesh[b][:3]+f[b][3:7] for b in bones}
 p['pelvis'][:3]=mul(f['pelvis'][:3],length(mesh['pelvis'][:3])/length(skeleton['pelvis'][:3]))
 return p
if __name__=='__main__':
 print('bones',len(bones))
 print('mesh',look(mesh))
 for file in sorted(here.glob('*Loop*.json')):
  src=read(file.stem)
  fs=[convert(f) for f in src['keys']]
  check(file.stem,fs)
  if file.stem in ('Walk_Loop_F','Stand_Idle_Loop'):print(look(fs[0]))
