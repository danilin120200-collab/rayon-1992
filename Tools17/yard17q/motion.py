"""Bake the two phases of a ledge transfer for Victor. All distances in cm."""
import sys,json
from pathlib import Path
base=Path(__file__).parent
sys.path.insert(0,str(base.parent/'act17c'))
import actions as c
from actions import *
c.out=base
def brace(f,s,d,forward,z,weight,roll):
    # Centre of middle proximal phalanx, resolved from the actual local mesh.
    off=mesh['middle_01_'+s][:3]
    q=handq(d,[-.09*d,1,.50-roll*.78],[-.17*d,.42-.37*roll,-.90])
    digits(f,s,'open')
    digits(f,s,'hang',weight*(1.-.53*roll))
    arm(f,s,d,[d*22.,forward,z],q,[1.12*d,-1.,-.39],offset=off,weight=weight)
def climb(p):
    # Centre stays outside the slab until both knees have cleared the lip.
    f=vault(p,True)
    move=gate(p,.264,.626)
    for s,d in sides:
        fold=hump(p,.30 if d>0 else .36,.595 if d>0 else .671,.71 if d>0 else .76,.925 if d>0 else .98)
        step=hump(p,.55 if d>0 else .64,.676 if d>0 else .783,.77,.97)
        flex=gate(p,.39,.56)*(1-gate(p,.56,.67))
        foot(f,s,[d*(13+5*fold),d*5+(26 if d>0 else -15)*step-(5 if d>0 else 8)*flex,8.85+(52 if d>0 else 47)*fold],d*10*fold,-11*fold,[.44*d,1,0])
        lock=hump(p,.08 if d>0 else .11,.202 if d>0 else .222,.57 if d>0 else .605,.73 if d>0 else .79)
        brace(f,s,d,34.-19*gate(p,.565,.695),181.5-130.*move,lock,move)
    return f
def descend(p):
    # Facing out: first plant the near hand, pass one leg, free the trailing foot,
    # then accelerate down and release so the normal falling state takes over.
    push=hump(p,0,.24,.68,1.)
    bend=hump(p,.02,.22,.28,.46)
    turn=hump(p,.08,.36,.63,.94)
    f=stand(tilt=5+32*push,yaw=-24*turn,nod=-13*push,h=93-15*bend-24*turn,slide=5*turn,roll=-6*turn)
    for s,d in sides:
        lead=d>0
        up=hump(p,.158 if lead else .31,.41 if lead else .50,.59 if lead else .67,.93 if lead else .988)
        ahead=hump(p,.21 if lead else .29,.435 if lead else .46,.56 if lead else .60,.892 if lead else .78)
        foot(f,s,[d*(13+10*up),d*(4+24*ahead),8.9+(57 if lead else 54)*up],d*21*up,-13*up,[.58*d,1,0])
        # Body rises while the hands stay on the bar.
        # Interpolate palm targets before a single IK solve. Solving twice,
        # once against the already bent arm, flips the pole at release.
        contact=hump(p,.032 if lead else .062,.19,.38 if lead else .402,.53 if lead else .59)
        travel=gate(p,.205,.501)
        target=[d*(35+6*turn),18-8*d*turn,91+10*push]
        openq=handq(d,[.12*d,.61,-1],[-.29*d,-.95,-.28])
        gripq=handq(d,[-.09*d,1,-.28],[-.17*d,.05,-.90])
        q=qmix(openq,gripq,contact)
        dest=lerp(target,[d*22.,32-26*travel,101.-59*travel],contact)
        digits(f,s,'open')
        digits(f,s,'hang',.47*contact)
        wrist,r=fk(f,'hand_'+s)
        off=sub(fk(f,'middle_01_'+s)[0],wrist)
        offset=c.turn(inv(r),off)
        arm(f,s,d,dest,q,[1.34*d,-1.,-.14],offset=offset,weight=max(push*.8,contact),label='ledge')
    return f
stats={}
for name,fn in [('ClimbQ',climb),('DismountQ',descend)]:
    frames=[fn(i/60) for i in range(61)]
    for _ in range(2):
        frames=[mix(f,mix(frames[i-1],frames[i+1],.5),.43) if 0<i<60 else f for i,f in enumerate(frames)]
    stats[name]=c.export(name,frames)
    for i in (12,18,24,30,36,39,42):
        print(i,[[round(v,1) for v in fk(frames[i],b)[0]] for b in ('middle_01_l','middle_01_r','foot_l','foot_r')])
(base/'motion.json').write_text(json.dumps(stats,indent=2)+'\n','utf8')
