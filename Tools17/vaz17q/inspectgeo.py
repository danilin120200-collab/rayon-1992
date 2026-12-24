from pathlib import Path
import math,sys,runpy
q=Path(__file__).parent
w=q.parent
sys.path.insert(0,str(w))
from car15_mesh import *
from cab17n.geometry import islands,box
for name in ['Fleet133SevenBase','Fleet133PennyBase','Press134Cabin132','Fleet133PennyLLite','Fleet133PennyFLite','Fleet133PennyBLite','Fleet133SevenLLite']:
 print(name)
 for key,v,t in rows(name):
  vv=v.tolist();g=list(islands(v,t.tolist()))
  tr=[]
  for e in g:
   (x,y,z),(X,Y,Z)=box(vv,e)
   if (z<1.17 and (Z>.55) and (y<.85 and Y>-.92) and X>-0.6 and x<0.7 and len(e)>6):
    tr.append((len(e),*[int(i*100) for i in (x,X,y,Y,z,Z)]))
  if tr:print(key, sorted(tr,reverse=True)[:11])
name='CrumpleB11v131'
hits=[]
for i in range(5):
 key=name if i==0 else 'CrushCrumpleB%dv11v131'%i
 v,t={k:(v,t)for k,v,t in rows(key)}['Seven5']
 if not i:
  idx=np.where((v[:,0]<-.66)&(v[:,1]>1.30)&(v[:,1]<1.80)&(v[:,2]>.635)&(v[:,2]<.999))[0]
  orig=v.copy()
 print(key,len(idx),np.percentile((v[idx,:3]-orig[idx,:3])*100,[0,50,100],axis=0).round(2))
