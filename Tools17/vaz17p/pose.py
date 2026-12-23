"""Calibrated in the visible Victor body basis. cm. 5 steering samples x 6 shift forks.
The midpoint is neutral for every transition. Only lower-body tracks of the
other four clips are overridden, preserving radio pad and existing thumb fits.
"""
from pathlib import Path
import sys,json,math
folder=Path(__file__).resolve().parent
base=folder.parent
sys.path.insert(0,str(base/'act17c'))
from actions import *
curve=json.loads((base/'car17i'/'car_tracks.json').read_text('utf8'))
def readC(name):
 fs=json.loads((base/'act17c'/('keys_'+name+'.json')).read_text('utf8'))
 for b,keys in curve[name].items():
  for f,q in zip(fs,keys):
   f[b][3:7]=q
 return fs
def feet(f):
 for s,d in sides:
  foot(f,s,[d*13.9,74.9+d,43.8],0,18,[d*(.43 if d>0 else .30),.25,1])
def legs(name):
 fs=readC(name)
 for i,f in enumerate(fs):
  seated=copy(f); feet(seated)
  for s,d in sides:
   alpha=gate(i,30 if name=='BoardC' and d<0 else 34,43 if name=='BoardC' and d<0 else 52) if name.startswith('Board') else 1.
   for bone in ('thigh_','calf_','foot_','ball_'):
    b=bone+s
    f[b][3:7]=qmix(f[b][3:7],seated[b][3:7],alpha)
 return fs
# World local (-forward, left, up) in SprungShell131. Roll sends Z toward +Y.
# H-Gate R, N, 1, 2, 3, 4. All forks share centre frame. Player shifts in 520ms.
SLOTS=[(-14.,-16.),(0.,0.),(14.,16.),(14.,-16.),(0.,16.),(0.,-16.)]
def knob(slot,i):
 roll,pitch=SLOTS[slot]
 q=qmul(axis(Y,-pitch*(1-gate(i,6,9))),axis(X,-roll*(1-gate(i,9,11))))
 x,y,z=add([-34.75,0,60.5],turn(q,[3.95,0,16.9]))
 return [y-34,-4-x,z]
def arm_to_knob(f,slot,i):
 t=gate(i,0,6)
 if not i:return 0
 dest=knob(slot,i)
 q=handq(-1,[-.48,1.,-.24],[.24,-.12,-.97])
 q=qmul(q,axis(Y,9.0))
 offset=[-7.9,4.35,0.]
 rest,restq=fk(f,'hand_r')
 goal=add(lerp(rest,sub(dest,turn(q,offset)),t),mul([-7.,-4.1,2.1],4*t*(1-t)))
 digits(f,'r','open',hump(i,0,1.7,3.8,6))
 grip=gate(i,3.6,6)
 digits(f,'r','fuel',grip)
 for digit in ('index','middle','ring','pinky'):
  locally(f,digit+'_02_r',Z,-12*grip)
  locally(f,digit+'_03_r',Z,-11*grip)
 q1=qmix(restq,q,t)
 arm(f,'r',-1,goal,q1,lerp([-.68,-.22,-1.],[-.65,-.95,-.8],t),[0,0,0])
 pos,quat=fk(f,'hand_r')
 return round(length(sub(dest,add(pos,turn(quat,offset)))),4) if i>=6 else 0
def generate():
 lower={};clip=[];errors=[]
 for name in ('DriverC','RadioC','BoardC','BoardRC'):
  fs=legs(name)
  lower[name]={b:[f[b][3:7] for f in fs] for b in bones if b.startswith(('thigh_','calf_','foot_','ball_'))}
  if name=='DriverC':driver=fs
 jumps=[]
 for center in (0,15,30,45,60):
  for slot in range(6):
   for i in range(12):
    f=copy(driver[center])
    errors.append(arm_to_knob(f,slot,i))
    if i:
     jumps.append(max((round(math.degrees(2*math.acos(min(1.,abs(dot(f[b][3:7],clip[-1][b][3:7]))))),1),b,i,slot,center) for b in bones))
    for b in bones:
     q=unit(f[b][3:7])
     if clip and dot(q,clip[-1][b][3:7])<0:q=mul(q,-1)
     f[b][3:7]=q
    clip.append(f)
   assert max(length(sub(fk(f,b)[0],fk(clip[-12*(slot+1)+11],b)[0])) for b in ('hand_r','index_03_r','middle_01_r'))<.01
 print(look(driver[30]),look(clip[11+144]))
 print('Worst grasp delta from requested palm anchor (cm)',max(errors),'max step',max(jumps))
 assert max(errors)<.15 and max(jumps)[0]<70.
 for name,data in [('shift',clip),('legs',lower)]:
  (folder/(name+'.json')).write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
if __name__=='__main__':generate()
