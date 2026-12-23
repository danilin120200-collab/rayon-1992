"""Visual repair on the actual MetaHuman. Apply after the gym patch.
One clip per side of the car. Each contains five 181-frame sections in
the same damage order as SM_Bonnet{0,1,2,3,4}v134. No HUD writes.
"""
from pathlib import Path
import re
def script(src):
    src=re.sub(r'@([A-Za-z0-9_]+)',r'(`/Game/Logic/BP_BlockHUD.\1` session)',src)
    return re.sub(r'\bM\.([A-Za-z0-9_]+)',r'`KismetMathLibrary.\1`',src)
def patch(s):
    def unique(old,new):
        nonlocal s
        assert s.count(old)==1,(old,s.count(old))
        s=s.replace(old,new)
    def before(old,new):
        unique(old,script(new)+old)
    unique('(bind home17 ', '(bind homeWalkOrFight17N ')
    # Cancel lean already encoded in BodyPos. Follow the visible sprung
    # shell over the contact interval instead of the root vehicle proxy.
    before('(bind interior17 ', """(bind fixing17N (== @UseMode 10))
       (bind serviceT17N @ServiceT132)
       (bind serviceHand17N (> @ServiceSide132 0.0))
       (bind svcAlignN (M.FClamp (M.FMin (* (- serviceT17N 0.69) 5.55555556) (* (- 5.33 serviceT17N) 5.55555556)) 0.0 1.0))
       (bind svcRampN (M.SelectFloat (* svcAlignN svcAlignN (- 3.0 (* 2.0 svcAlignN))) 0.0 fixing17N))
       (bind svcStandN (- @BodyPos (M.MakeVector 0.0 0.0 (- 94.4 (* 0.115 @ServiceLean132)))))
       (bind svcMarkN (M.TransformLocation (`Actor.GetTransform` (`self.Shell17C`)) (M.MakeVector -158.0 (* 106.0 @ServiceSide132) 0.95)))
       (bind home17 (M.SelectVector (M.VLerp svcStandN svcMarkN svcRampN) homeWalkOrFight17N fixing17N))
       """)
    walk=script('(M.MakeRotator 0.0 0.0 (- heading17 90.0))')
    unique(walk+' driving17)',script("""(M.RLerp """+walk+""" (M.ComposeRotators (M.MakeRotator 0.0 0.0 (M.SelectFloat -180.0 0.0 serviceHand17N)) (`Actor.K2_GetActorRotation` (`self.Shell17C`))) svcRampN true) driving17)"""))
    before('       (if (and ordinary17 (< speed17 8.0)',"""       (if fixing17N
          (set `self.Goal17` (M.SelectInt 37 38 serviceHand17N))
          (set `self.HeroRate17` 0.0))
""")
    before('           (if (== (`self.HeroState17`) 36)',"""           (if (== (`self.HeroState17`) 37) (`SkeletalMeshComponent.PlayAnimation` (`self.HeroMesh17`) "/Game/Motion17/A17_ServiceLN.A17_ServiceLN" false) (`KismetSystemLibrary.PrintString` "Hero17.Anim.A17_ServiceLN" false true))
           (if (== (`self.HeroState17`) 38) (`SkeletalMeshComponent.PlayAnimation` (`self.HeroMesh17`) "/Game/Motion17/A17_ServiceRN.A17_ServiceRN" false) (`KismetSystemLibrary.PrintString` "Hero17.Anim.A17_ServiceRN" false true))
""")
    before('       (`SkeletalMeshComponent.SetPlayRate` (`self.HeroMesh17`) (`self.HeroRate17`))',"""       (if fixing17N
          (bind svcIndexN (M.SelectFloat 0.0 (M.SelectFloat 1.0 (M.SelectFloat 2.0 (M.SelectFloat 3.0 4.0 (< @WearCrumpleF 0.885)) (< @WearCrumpleF 0.595)) (< @WearCrumpleF 0.315)) (< @WearCrumpleF 0.0001)))
          (bind svcClockN (+ (* svcIndexN 6.03333333333) (M.FClamp serviceT17N 0.0 6.0)))
          (`SkeletalMeshComponent.SetPosition` (`self.HeroMesh17`) svcClockN false)
          (if (and (>= serviceT17N 1.86) (< serviceT17N 4.15) (`KismetSystemLibrary.ParseParam` (`KismetSystemLibrary.GetCommandLine`) "RayonRepair"))
             (bind socket17N (M.TransformLocation (`Actor.GetTransform` @ServiceTool133) (16.2 0.0 13.5)))
             (bind ratchetLeft17N (M.TransformLocation (`SceneComponent.GetSocketTransform` (`self.HeroMesh17`) "hand_l" "RTS_World") (8.56 -3.13 0.0)))
             (bind ratchetRight17N (M.TransformLocation (`SceneComponent.GetSocketTransform` (`self.HeroMesh17`) "hand_r" "RTS_World") (-8.27 3.13 0.0)))
             (bind ratchetGap17N (M.Vector_Distance socket17N (M.SelectVector ratchetLeft17N ratchetRight17N serviceHand17N)))
             (`KismetSystemLibrary.PrintString` "17N.Repair.SocketTimeSideGapCm" false true)
             (`KismetSystemLibrary.PrintString` (`KismetStringLibrary.Conv_VectorToString` (M.MakeVector serviceT17N @ServiceSide132 ratchetGap17N)) false true)))
""")
    assert s.count('(')==s.count(')') and '(M.' not in s
    return s
if __name__=='__main__':
    import runpy
    w=Path(__file__).resolve().parents[1]
    drive=runpy.run_path(str(w/'assemble17n.py'))['assemble']
    s=drive((w/'start17n/YardDriver17.dsl').read_text('utf-8-sig'))
    assert s.count('/Game/Motion17/A17_Service')==2
    print(len(s),'driver chars after assembly, including 2 service clips')
