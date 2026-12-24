"""Same-level double rail vault for the yard. All displacements are in cm."""
import sys,json
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base.parent/'act17c'))
import actions as c
from actions import *
c.out=base

def root_path(p):
    # Must match the motion() path in patch.py. Relative to the near rail.
    return (-37+34*gate(p,.19,.42)+65*gate(p,.34,.675)+52*gate(p,.645,.926),
            77*hump(p,.19,.48,.629,.929))

def transfer(p):
    y,z=root_path(p)
    bend=hump(p,.03,.20,.817,.988)
    tuck=hump(p,.22,.405,.689,.906)
    reach=hump(p,.058,.214,.733,.965)
    load=hump(p,.36,.484,.701,.832)
    f=stand(h=93-19*bend-20*tuck-14*load,tilt=4+22*bend+10*tuck+31*load,
            yaw=-18*reach+25*gate(p,.43,.65)*(1-gate(p,.72,.95)),
            nod=-12*bend,slide=4*hump(p,.09,.19,.35,.47)-4*hump(p,.50,.66,.82,.96),
            roll=-7*tuck*(1-load))
    f["pelvis"][1]-=11*load
    for s,d in sides:
        lead=d<0
        # The leading knee folds up before it crosses the first edge.
        # The rear shoe leaves late and remains tucked until the second edge.
        forward=hump(p,.245,.455,.66,.911) if lead else hump(p,.20,.355,.676,.957)
        lift=hump(p,.14,.322,.627,.864) if lead else hump(p,.246,.421,.766,.957)
        step=(27 if lead else -27)*forward
        toe=8.85+max(0.,109.*lift-z)
        foot(f,s,[d*(13.7+6*tuck),5.2*d*(1-forward)+step,toe],
             d*(4+14*tuck),-8*tuck,[(.43+1.56*tuck)*d,1-.75*tuck,.46*tuck])
        # Each palm travels from its own release to the other rail.
        # Drive one solve per arm, using the start of the middle finger as contact.
        first=hump(p,.018 if lead else .055,.19,.347 if lead else .406,.474 if lead else .53)
        last=hump(p,.392 if lead else .491,.516 if lead else .603,.685 if lead else .741,.815 if lead else .89)
        weight=max(first,last)
        grip=[d*23,(56 if last>first else 0)-y,103-z]
        rest=[d*(31+8*reach),17+9*reach,93-10*tuck]
        dest=lerp(rest,grip,weight)
        q0=handq(d,[.12*d,.61,-1],[-.29*d,-.95,-.28])
        q1=handq(d,[-.09*d,1,-.28],[-.17*d,.05,-.90])
        q2=handq(d,[-.94*d,-.08,-.42],[.25*d,.23,-.90])
        q1=qmix(q1,q2,gate(p,.34,.525))
        q=qmix(q0,q1,weight)
        digits(f,s,'open')
        digits(f,s,'hang',.61*weight)
        wrist,r=fk(f,'hand_'+s)
        offset=c.turn(inv(r),sub(fk(f,'middle_01_'+s)[0],wrist))
        arm(f,s,d,dest,q,[1.34*d,-1.,-.14],offset=offset,weight=max(reach*.89,weight))
    return f

frames=[transfer(i/60) for i in range(61)]
for _ in range(5):
    frames=[mix(f,mix(frames[i-1],frames[i+1],.5),.44) if 0<i<60 else f for i,f in enumerate(frames)]
def soften_keys(track):
    # A two-bone pole and the axial twist representation of the forearm
    # both have a branch cut. Remove a short pole flip along the local
    # quaternion shortest path, preserving the loaded poses at either end.
    def gap(a,b):
        return 2*math.degrees(math.acos(min(1.,abs(dot(a,b)))))
    for radius in (2,3,4,5):
        for i in range(radius,len(track)-radius):
            if gap(track[i],track[i-1])<25:continue
            a=i-radius;b=i+radius-1
            arc=gap(track[a],track[b])
            if arc>20*(b-a):continue
            cost=sum(gap(track[j],track[j+1])for j in range(a,b))
            if cost<arc+42:continue
            for j in range(a+1,b):
                track[j]=qmix(track[a],track[b],(j-a)/(b-a))
    # Pool residual high angular velocities into neighbouring samples.
    for _ in range(24):
        done=True
        for i in range(1,len(track)):
            a,b=track[i-1],track[i]
            angle=gap(a,b)
            if angle<=23.1:continue
            done=False
            move=.50*(1.-22.8/angle)
            if i>1:track[i-1]=qmix(a,b,move)
            if i+1<len(track):track[i]=qmix(b,a,move)
        if done:break
    return track

for bone in bones:
    if bone.startswith(('upperarm_','lowerarm_','hand_','thigh_','calf_','foot_')):
        track=soften_keys([unit(f[bone][3:7])for f in frames])
        for frame,rot in zip(frames,track):
            frame[bone][3:7]=rot
# Restore contact in world space after smoothing. The smoothed elbow
# determines the pole, so reaching a target never reverses the arm bend.
def pin_palm(f,p,s,d):
    y,z=root_path(p)
    lead=d<0
    a=hump(p,.05,.19,.347 if lead else .406,.474 if lead else .53)
    b=hump(p,.398 if lead else .473,.522 if lead else .591,.685 if lead else .741,.815 if lead else .89)
    alpha=max(a,b)**3
    if alpha<.01:return
    top='upperarm_'+s; fore='lowerarm_'+s; hand='hand_'+s
    contact=fk(f,'middle_01_'+s)[0]
    transition=gate(p,.351,.517) if lead else gate(p,.415,.584)
    target=[contact[0],56.*transition-y,103-z]
    shoulder=fk(f,top)[0]
    pole=unit(sub(fk(f,fore)[0],shoulder))
    wrist,rotation=fk(f,hand)
    goal=add(wrist,mul(sub(target,contact),alpha))
    ik(f,top,fore,hand,goal,pole,rotation)

for _ in range(8):
    # Limit the transition to the release window between the two rails.
    for side,first,last in (("r",22,31),("l",25,35)):
        for bone in ("upperarm_"+side,"lowerarm_"+side,"hand_"+side):
            rot=[f[bone][3:7] for f in frames]
            for i in range(first,last):
                frames[i][bone][3:7]=qmix(rot[i],qmix(rot[i-1],rot[i+1],.5),.64)
    for i,frame in enumerate(frames):
        for s,d in sides:pin_palm(frame,i/60,s,d)
    for bone in bones:
        if bone.startswith(('upperarm_','lowerarm_','hand_')):
            track=[unit(f[bone][3:7])for f in frames]
            # Alternate an angular-velocity constraint with the contact solve.
            # Equal weights on the incoming and outgoing samples preserve timing.
            for k in range(14):
                done=True
                pairs=range(1,len(track)) if k%2==0 else range(len(track)-1,0,-1)
                for j in pairs:
                    qa,qb=track[j-1],track[j]
                    arc=2*math.degrees(math.acos(min(1.,abs(dot(qa,qb)))))
                    if arc>23.86:
                        done=False
                        t=.5*(1.-23.6/arc)
                        track[j-1]=qmix(qa,qb,t)
                        track[j]=qmix(qb,qa,t)
                if done:break
            for frame,rot in zip(frames,track):
                frame[bone][3:7]=rot
stats={'CrossRailR':c.export('CrossRailR',frames)}
peak=0.;clearances=[];hands=[]
for i in range(12,61):
    y,z=root_path(i/60)
    f=frames[i]
    if 'head' in f: peak=max(peak,fk(f,'head')[0][2]+z+16.)
    for s,d in sides:
        p=fk(f,'foot_'+s)[0]
        for bar in (0.,56.):
            if abs(y+p[1]-bar)<5.:
                clearances.append(round(p[2]+z-8.85-100.9,2))
        if i in (12,17,20,36,39,41):
            if i==39:print(s,"support",[(b,[round(x,1),round(y+yy,1),round(z+zz,1)])for b in ("upperarm_"+s,"hand_"+s,"middle_01_"+s,"pelvis","head")for x,yy,zz in [fk(f,b)[0]]])
            point=fk(f,'middle_01_'+s)[0]
            hands.append(round(math.hypot(y+point[1]-(56. if i>30 else 0.),z+point[2]-103),2))
stats.update(headMaxCm=round(peak,2),ankleMarginsCm=clearances,palmErrorsCm=hands)
print(stats)
assert 0<peak<264 and clearances and min(clearances)>0.,stats
(base/'motion.json').write_text(json.dumps(stats,indent=2)+'\n','utf8')
