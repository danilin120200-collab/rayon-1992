"""Front door, apartment, club, bathroom and WC handle approaches.
Pose samples are indexed by the measured reach distance, with release before clearance."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'act17c'))
from actions import *
def pose(t,dist):
    touch=hump(t,0,.266,.32,.82)
    squeeze=hump(t,.115,.239,.29,.45)
    push=gate(t,.24,.46)
    f=stand(tilt=touch*(5+.39*(dist-34)), yaw=touch*11,nod=touch*16,slide=-1.24*touch,h=93.0-1.6*touch)
    pivot(f,'clavicle_r',Y,6.0*touch)
    pivot(f,'clavicle_r',Z,-6.0*touch)
    digits(f,'r','open',touch)
    digits(f,'r','brush',squeeze)
    target=[-4.8,dist+1.6*push,105.5-2.7*push]
    arm(f,'r',-1,target,handq(-1,[.42,1,-.17],[.4,0,-.8]),[-.96,-.24,-.58],[-8.37,3.54,0],touch,'door')
    return f
def patch(s):
    def edit(key,repl,keep=True):
        nonlocal s
        key=key.replace('@',chr(96))
        assert s.count(key)==1,key
        s=s.replace(key,repl.replace('@',chr(96))+(key if keep else ''))
    edit('(bind shoulder17 ','''(bind door17n (and ordinary17 (>= (@/Game/Logic/BP_BlockHUD.ReachKey@ session) 1) (<= (@/Game/Logic/BP_BlockHUD.ReachKey@ session) 4) (< speed17 106.0) (not folded134)))
       (bind doorAngle17n (@KismetMathLibrary.NormalizeAxis@ (- (- ay17 5.2) (@/Game/Logic/BP_BlockHUD.MoveYaw@ session))))
       (bind faceDoor17n (+ (@/Game/Logic/BP_BlockHUD.MoveYaw@ session) (* (@/Game/Logic/BP_BlockHUD.ReachT@ session) (@KismetMathLibrary.FClamp@ doorAngle17n -86.0 86.0))))
       ''')
    edit('(bind heading17 (@KismetMathLibrary.SelectFloat@ shoulder17 ', '(bind heading17 (@KismetMathLibrary.SelectFloat@ (@KismetMathLibrary.SelectFloat@ faceDoor17n shoulder17 door17n) ',False)
    edit('       (if (and ordinary17 (< speed17 8.0)', '''       (if door17n (set @self.Goal17@ 39) (set @self.HeroRate17@ 0.0))
''')
    edit('           (if (== (@self.HeroState17@) 35)', '''           (if (== (@self.HeroState17@) 39)
              (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroMesh17@) "/Game/Motion17/A17_LeverN.A17_LeverN" false)
              (@KismetSystemLibrary.PrintString@ "Hero17.Anim.A17_LeverN" false true))
''')
    edit('       (if (== (@self.HeroState17@) 7) (@SkeletalMeshComponent.SetPosition@', '''       (if (== (@self.HeroState17@) 39)
          (bind leverRange17n (@KismetMathLibrary.Vector_Distance2D@ pos (@/Game/Logic/BP_BlockHUD.HandAim@ session)))
          (bind leverSection17n (@KismetMathLibrary.SelectFloat@ 3.0 (@KismetMathLibrary.SelectFloat@ 2.0 (@KismetMathLibrary.SelectFloat@ 1.0 0.0 (> leverRange17n 38.5)) (> leverRange17n 49.5)) (> leverRange17n 60.5)))
          (@SkeletalMeshComponent.SetPosition@ (@self.HeroMesh17@) (+ leverSection17n (@/Game/Logic/BP_BlockHUD.ReachClock@ session)) false))
''')
    return s
if __name__=='__main__':
    fs=[pose(i/30,d) for d in (33,44,55,63) for i in range(30)]
    export.__globals__['out']=ROOT
    info=export('LeverN',fs)
    (ROOT/'lever17n.json').write_text(json.dumps(info,indent=2),'utf8')
