"""Layer 17P crouch blending, fixed sink staging, splash motion, and post-handoff idle.
Run directly with Python -B to validate anchors against the checked 17M gameplay graph.
"""
from pathlib import Path
import math
def install_fields(driver):
    import unreal as ue
    lib=ue.BlueprintEditorLibrary
    fields=set(map(str,lib.list_member_variable_names(driver)))
    for n,t in [('Bend17P','double'),('StepBend17P','bool'),('Thanks17P','bool')]:
        if n not in fields:assert lib.add_member_variable(driver,n,lib.get_basic_type_by_name(t)),n

def splash():
    # Three staggered ballistic sprays. The cheek origin is in world basis because
    # the sink actor always faces +Y. Age is seconds, velocity in cm/sec.
    rows=['''        (bind wet17 (@SceneComponent.GetSocketLocation@ (@self.HeroFace17@) "FACIAL_C_LipLower"))
        (bind sprayClock17P (@/Game/Logic/BP_BlockHUD.WashTime134@ session))''']
    for i,(x,y,z,dx,dy,dz) in enumerate([(5.2,2.1,2.2,31.,49.,46.),(-7.1,2.7,3.8,-28.,48.,29.),(-3.2,2.9,1.3,-17.,70.,27.),(7.5,2.1,3.7,28.,58.,37.),(3.1,2.7,1.5,14.,64.,25.),(-5.4,2.7,2.7,-38.,55.,43.)]):
        start=round(.828+i*.029,3)
        rows.append(f"""        (if (@KismetSystemLibrary.IsValid@ (@self.DripC{i}@))
           (bind sprayAgeP{i} (- sprayClock17P {start}))
           (bind dropT{i} (* 0.294 (@KismetMathLibrary.Fraction@ (/ sprayAgeP{i} 0.294))))
           (bind flies{i} (and (@/Game/Logic/BP_BlockHUD.Washing134@ session) (>= sprayAgeP{i} 0.0) (< sprayAgeP{i} 0.882) (< dropT{i} 0.286)))
           (@Actor.SetActorHiddenInGame@ (@self.DripC{i}@) (not flies{i}))
           (if flies{i}
              (bind sprayFade{i} (@KismetMathLibrary.FClamp@ (* 12.0 (- 0.286 dropT{i})) 0.0 1.0))
              (@Actor.SetActorScale3D@ (@self.DripC{i}@) (* ({.0065-i*.0005:.4f} {.0065-i*.0005:.4f} {.011-i*.00062:.5f}) sprayFade{i}))
              (@Actor.K2_SetActorLocation@ (@self.DripC{i}@) (+ wet17 (@KismetMathLibrary.MakeVector@ (+ {x} (* {dx} dropT{i})) (+ {y} (* {dy} dropT{i})) (- (+ {z} (* {dz} dropT{i})) (* 490.0 dropT{i} dropT{i})))) false true)))""")
    return '\n'.join(rows)+'\n'

def patch(s):
    if '17P.Sink.Center' in s:
        validate(s)
        return s
    def raw(t):return t.replace('@',chr(96))
    def edit(key,part,before=False):
        nonlocal s
        key=raw(key)
        assert s.count(key)==1,(key,s.count(key))
        s=s.replace(key,raw(part)+(key if before else ''),1)
    # Lock the visible character to the sink even if BlockHUD's regular swept
    # approach to the basin was shortened by collision. Ease back to the capsule
    # after releasing the brush. Keep the physical actor clear of the bowl.
    edit('       (bind interior17 ','''       (bind washHere17P (@/Game/Logic/BP_BlockHUD.Washing134@ session))
       (bind washSec17P (@/Game/Logic/BP_BlockHUD.WashTime134@ session))
       (bind washExit17P (@KismetMathLibrary.FClamp@ (* 2.85714286 (- washSec17P 4.3)) 0.0 1.0))
       (bind mark17P (@KismetMathLibrary.SelectVector@ (@KismetMathLibrary.VLerp@ (2074.3 782.4 74.7) home17 (* washExit17P washExit17P (- 3.0 (* 2.0 washExit17P)))) home17 washHere17P))
       (bind basinYaw17P (@KismetMathLibrary.SelectFloat@ 90.0 heading17 washHere17P))
       (if washHere17P
          (if (and (> washSec17P 0.34) (< washSec17P 0.48) (> (@KismetMathLibrary.Vector_Distance2D@ pos (2074.3 776.0 0.0)) 1.0))
             (@Actor.K2_SetActorLocation@ pawn (@KismetMathLibrary.MakeVector@ 2074.3 776.0 zz) false true)))
''',True)
    edit('(@self.HeroActor17@) home17 (@KismetMathLibrary.SelectRotator@','(@self.HeroActor17@) mark17P (@KismetMathLibrary.SelectRotator@')
    edit('(- heading17 90.0)','(- basinYaw17P 90.0)')
    # Progress remains reversible if C is tapped again. It follows actual
    # capsule height, so failed attempts to stand under a ceiling stay crouched.
    edit('       (if (@self.InAir17@) (set @self.Goal17@ 6)', '''       (if (or (<= (@self.Bend17P@) 0.0) (>= (@self.Bend17P@) 1.0))
          (set @self.StepBend17P@ (> speed17 28.0)))
       (set @self.Bend17P@ (@KismetMathLibrary.FClamp@ (+ (@self.Bend17P@) (* dt (@KismetMathLibrary.SelectFloat@ 2.0 -2.173913 folded134))) 0.0 1.0))
       (if (and ordinary17 (> (@self.Bend17P@) 0.0) (< (@self.Bend17P@) 1.0))
          (set @self.Goal17@ (@KismetMathLibrary.SelectInt@ 44 43 (@self.StepBend17P@)))
          (set @self.HeroRate17@ 0.0))
''',True)
    states=''
    for sid,name in [(43,'LowerP'),(44,'LowerWalkP')]:
        states+=f'''           (if (== (@self.HeroState17@) {sid})
              (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroMesh17@) "/Game/Motion17/A17_{name}.A17_{name}" false)
              (@KismetSystemLibrary.PrintString@ "Hero17.Anim.A17_{name}" false true))
'''
    edit('           (if (== (@self.HeroState17@) 35)',states,True)
    edit('       (if (== (@self.HeroState17@) 35)\n          (@SkeletalMeshComponent.SetPosition@','''       (if (or (== (@self.HeroState17@) 43) (== (@self.HeroState17@) 44))
          (@SkeletalMeshComponent.SetPosition@ (@self.HeroMesh17@) (* 0.5 (@self.Bend17P@)) false))
''',True)
    for name,new in [('CrouchC','CrouchP'),('CrouchWalkC','CrouchWalkP'),('WashC','WashCP'),('BrushC','BrushCP')]:
        edit('/Game/Motion17/A17_'+name+'.A17_'+name,'/Game/Motion17/A17_'+new+'.A17_'+new)
        edit('Hero17.Anim.A17_'+name+'"','Hero17.Anim.A17_'+new+'"')
    edit('           (if (== (@self.HeroState17@) 22) (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroFace17@)', '''           (if (== (@self.HeroState17@) 22)
              (@KismetSystemLibrary.PrintString@ "17P.Sink.Center" false true)
              (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ mark17P) false true))
''',True)
    start=s.index('        (bind wet17 ')
    end=s.index('\n     )\n     (if (',start)
    s=s[:start]+raw(splash()).rstrip()+s[end:]
    # Once the actual game has awarded the apple and thanks have elapsed,
    # discard the sight target. Let his feet and body return to the kiosk.
    edit('   (bind neighborClose17 (< neighborRange17 390.0))','''   (bind finishedTrade17P (and (@/Game/Logic/BP_BlockHUD.Given@ session) (== (@/Game/Logic/BP_BlockHUD.ReachKey@ session) 0) (>= now (@/Game/Logic/BP_BlockHUD.ThanksUntil@ session))))
   (bind neighborClose17 (and (< neighborRange17 390.0) (not finishedTrade17P)))
   (if (and finishedTrade17P (@self.NeighborTaking17@) (not (@self.Thanks17P@)) (not (@SkeletalMeshComponent.IsPlaying@ (@self.NeighborBody17@))))
      (set @self.Thanks17P@ true)
      (@SkeletalMeshComponent.PlayAnimation@ (@self.NeighborBody17@) "/Game/Motion17/A17_ThanksP.A17_ThanksP" true)
      (@KismetSystemLibrary.PrintString@ "17P.Neighbor.Rest" false true))
   (if (and (@self.Thanks17P@) (not (@/Game/Logic/BP_BlockHUD.Given@ session)))
      (set @self.Thanks17P@ false)
      (set @self.NeighborTaking17@ false)
      (@SkeletalMeshComponent.PlayAnimation@ (@self.NeighborBody17@) "/Game/Motion17/A17_Idle.A17_Idle" true))''')
    validate(s)
    return s

def validate(s):
    assert s.count('(')==s.count(')'),(s.count('('),s.count(')'))
    for n in ('CrouchP','CrouchWalkP','LowerP','LowerWalkP','BrushCP','WashCP','ThanksP'):
        assert s.count('A17_'+n+'.A17_'+n)==1,n
    assert s.count('17P.Sink.Center')==s.count('17P.Neighbor.Rest')==1
    assert all(f'sprayAgeP{i}' in s for i in range(6))
if __name__=='__main__':
    origin=(Path(__file__).resolve().parents[2]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf-8-sig')
    s=patch(origin)
    assert patch(s)==s
    print(len(s),s.count('('))
