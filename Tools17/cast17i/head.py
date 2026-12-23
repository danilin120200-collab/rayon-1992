import sys
from pathlib import Path
sys.dont_write_bytecode=True
folder=Path(__file__).resolve().parent
sys.path.insert(0,str(folder))
from speed import *
import numpy as np
x=np.load(folder.parent/'fit17C/faceSurvey17.npy')
x=x[x[:,2]>169]*np.array([1,-1,1])
h,q=rig.fk(rig.mesh,'head')
print('reference',h,q)
for key in ['CrouchC','CrouchWalkC']:
 p=[]
 for f in read(key):
    a,b=rig.fk(f,'head')
    up=rig.turn(rig.qmul(q,rig.inv(b)),[0,0,1])
    top=(x-h)@up+a[2]
    p.append(top.max()+.9)
 print(key,min(p),max(p))
 assert max(p)+4.<154.6 and min(p)>131.2
