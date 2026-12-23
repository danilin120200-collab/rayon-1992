"""Only output changed local quaternion tracks for four Victor interaction assets.
Run offline with Python -B. Requires the original act17c and motion17 inputs.
"""
from release import *
import json

def minimum(rows):
 return [min(item)for item in zip(*rows)]
def compare(frames,name):
 result={}
 for s,d in sides:
  if name=='DriverC':
   poses=frames
  else:
   poses=[mix(a,b,j/4) for a,b in zip(frames,frames[1:]) for j in range(4)] +[frames[-1]]
  result[s]=minimum([metric(f,s,d)for f in poses])
 return result

def main():
 data={}; stats={}
 neutral=steering(0)
 for name in ('DriverC','RadioC','BoardC','BoardRC'):
  original=json.loads((SOURCE/('keys_'+name+'.json')).read_text('utf8'))
  if name=='DriverC':
   frames=[steering(i/30-1)for i in range(61)]
  elif name=='RadioC':
   frames=[release(i)for i in range(18)]
   # Preserve all body, clothing and camera motion outside the right arm.
   # The compensating shoulder IK below keeps wrist targets consistent.
   for i,(f,src) in enumerate(zip(frames,original)):
    w,q=fk(f,'hand_r')
    out=copy(src)
    initial=gaitbase(.23,.05)
    for k in ('upperarm_r','lowerarm_r','hand_r'):out[k]=initial[k]
    for k in out:
     if k.startswith('thumb_') or k.endswith('_r') and k.startswith(('index_','middle_','pinky_','ring_')):
      out[k]=f[k][:]
    amount=gate(i,.5,7)*(1-gate(i,9,16.0))
    arm(out,'r',-1,w,q,lerp([-.68,-.22,-1],[-.62,-.52,-1],amount),[0,0,0])
    frames[i]=out
   for i in (7,8,9):
    p,q=fk(frames[i],'index_03_r')
    assert length(sub(add(p,turn(q,[-2.15,0,0])),[8.1-34,51.5-4,81.9]))<.01
  else:
   frames=[copy(f) for f in original]
   for i,f in enumerate(frames):
    for s,d in sides:
     start,finish=((54,60) if d==1 else (35,45)) if name=='BoardC' else (50,60)
     for j in (1,2,3):
      k='thumb_0%d_%s'%(j,s)
      f[k][3:7]=qmix(f[k][3:7],neutral[k][3:7],gate(i,start,finish))
  assert len(frames)==len(original)
  if name in ('RadioC','DriverC'):
   stats[name]={'original':compare(original,name),'adjusted':compare(frames,name)}
   print(name,stats[name],flush=True)
   for s in ('l','r'):
    thumb,other,adjacent=stats[name]['adjusted'][s]
    assert thumb>.65 and other>.65 and adjacent>2.1
  changed={}
  for k in bones:
   if not any(abs(dot(f[k][3:],src[k][3:]))<.99999999999 for f,src in zip(frames,original)):continue
   assert k.startswith('thumb_') or (name=='RadioC' and k.endswith('_r') and k.startswith(('upperarm','lowerarm','hand','index','middle','pinky','ring'))),k
   track=[]
   for f in frames:
    q=unit(f[k][3:7])
    if track and dot(q,track[-1])<0:q=mul(q,-1)
    assert not track or dot(track[-1],q)>.88, (k,q,track[-1])
    track.append(q)
   changed[k]=track
  assert len(changed)>=6
  if name!='DriverC':
   for k in bones:
    assert abs(dot(neutral[k][3:],frames[-1][k][3:]))>.99999999,k
  data[name]=changed
  print(name,len(changed),'curves')
 (HERE/'car_tracks.json').write_text(json.dumps(data,separators=(',',':'),allow_nan=False),encoding='utf8')
 (HERE/'clearance.json').write_text(json.dumps(dict(metrics='cm: thumb axis to rim surface; other finger axes to rim surface; thumb to four finger axes; not a skin test.',**stats),indent=2),encoding='utf8')
if __name__=='__main__':main()
