"""Contact solve using both locker banks' identical local door coordinate frames.
The actor faces +Y, local X points to the wearer's left, distances are cm.
"""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'act17c'))
from actions import *
def handle(t):
    swing=hump(t,.63,1.10,1.72,2.22)
    return add([-32.3,62.5,124.08],turn(axis(Z,-102*swing),[32.3,-4.3,0])),swing
def pose(t):
    handlePos,swing=handle(t)
    lean=hump(t,.08,.56,2.20,2.58)
    grip=hump(t,.04,.61,2.22,2.6)
    gather=hump(t,.82,1.28,1.52,2.14)
    close=hump(t,.385,.63,2.22,2.48)
    f=stand(tilt=9.6*lean-6.0*swing+4.0*gather, yaw=12*lean-24*swing,
            nod=13*lean+6*gather, slide=-1.85*lean+4.2*swing,h=93.0-2.7*lean-.7*swing,roll=2*lean)
    pivot(f,'clavicle_r',Y,4.0*lean)
    pivot(f,'clavicle_r',Z, -5.0*lean)
    # Feet take a staggered stance and settle before the fingers reach the handle.
    for s,d in sides:
        step=hump(t,.025,.44,2.31,2.59) if d==1 else 0
        foot(f,s,[d*13.7,d*5.2+6*step,8.85+1.6*4*step*(1-step)],d*4+step*4,0,[.18*d,1,0])
    digits(f,'r','open',grip)
    digits(f,'r','brush',close)
    # Wrist remains in front of the swinging door. Index to pinky wrap around its vertical pull.
    approach=lerp([.37,.94,.085],[-.96,.14,.075],swing)
    normal=lerp([.94,-.37,.02],[.14,.96,.01],swing)
    q=handq(-1,approach,normal)
    arm(f,'r',-1,handlePos,q,[-.62-.30*swing,-.28,-1],[-8.75,3.55,0],grip,'handle')
    # The free hand draws the kit towards the sternum, then moves clear before closure.
    digits(f,'l','cup',gather)
    tgt=lerp([17,14,100],[7,34,123],gather)
    arm(f,'l',1,tgt,handq(1,[-.45,.95,.18],[-.72,-.3,.77]),[.95,-.30,-.95],[8,-3.15,0],gather)
    return f
if __name__=='__main__':
    fs=[pose(i/30) for i in range(79)]
    export.__globals__['out']=ROOT
    err=errors["handle"][:]; info=export('LockerN',fs)
    info.update(maxErrorCm=max(err),samples=len(err))
    print(info)
    for i in [0,16,19,23,26,29,33,40,52,61,67,78]:
        f=fs[i]
        print(i,[(b,*[round(x,2) for x in fk(f,b)[0]]) for b in ('hand_r','lowerarm_r','index_02_r','hand_l')])
    (ROOT/'locker17n.json').write_text(json.dumps(info,indent=2),'utf8')
    assert info['maxErrorCm'] < .3
