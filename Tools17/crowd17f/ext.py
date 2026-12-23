import numpy as np,json
from pathlib import Path
w=Path(__file__).parent.parent
def parts(tag,k):
 folder=w/('cast17'+tag.lower())
 key='Cast17'+tag+'_'+k
 spec=json.load(open(folder/'parts.json'))[key]
 with open(folder/(key+'.bin'),'rb') as f:
  for i,(name,n,t) in enumerate(spec['layers']):
   p=np.fromfile(f,'<f4',n*11).reshape(n,11)
   triangles=np.fromfile(f,'<i4',t).reshape(-1,3)
   yield i,name,p,triangles
if __name__=='__main__':
 for tag,k in [('E','Boris_GuardL'),('E','Boris_GuardR'),('E','Petr_GuardL'),('C','Boris_Head'),('C','Sergey_Head')]:
  print(k)
  for i,name,p,t in parts(tag,k):print(name,(100*p[:,:3].min(0)).round(1),(100*p[:,:3].max(0)).round(1))
