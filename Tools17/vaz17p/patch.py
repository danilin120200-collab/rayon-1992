"""Layer calibrated gear gestures, gate clearance and low-deck response onto YardDriver17."""
from pathlib import Path
TYRES={'FrontR':(-146.4,-71.9),'FrontL':(-146.4,71.9),'RearR':(96.1,-71.9),'RearL':(96.1,71.9)}
def install_fields(driver):
    import unreal as u
    bp=u.BlueprintEditorLibrary
    fields=set(map(str,bp.list_member_variable_names(driver)))
    groups={'actor':['Lever17P'],'int':['Slot17P','NextSlot17P'],'bool':['BeamOpen17P','DemoShift17P','Raised17P','DemoDeck17P','DemoGate17P'],
        'double':['Sample17P','ShiftEnd17P','Boom17P','DemoStart17P']+[prefix+'17P'+t for t in TYRES for prefix in ('Lift','Plane')]}
    for kind,names in groups.items():
        pin=bp.get_object_reference_type(u.Actor) if kind=='actor' else bp.get_basic_type_by_name(kind)
        for k in names:
            if k not in fields:assert bp.add_member_variable(driver,k,pin),k
def init():
 return """       (bind leverLookup17P (@GameplayStatics.GetAllActorsWithTag@ "Gear17P"))
       (if (== (KismetArrayLibrary.Array_Length leverLookup17P) 1)
          (set @self.Lever17P@ (KismetArrayLibrary.Array_Get leverLookup17P 0))
          (@KismetSystemLibrary.PrintString@ "17P.Lever.Bound" false true))
       (set @self.DemoShift17P@ (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonGears17P"))
       (set @self.DemoDeck17P@ (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonDeck17P"))
       (set @self.DemoGate17P@ (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonGate17P"))
"""
def gears():
 return """       (bind radio17P (> (@/Game/Logic/BP_BlockHUD.PressFM14@ session) now))
       (if (and driving17 (or (@self.DemoShift17P@) (@self.DemoDeck17P@) (@self.DemoGate17P@)) (<= (@self.DemoStart17P@) 0.0))
           (set @self.DemoStart17P@ now))
       (bind demoTime17P (- now (@self.DemoStart17P@)))
       (bind testSlot17P (@KismetMathLibrary.SelectInt@ 1 (@KismetMathLibrary.SelectInt@ 2 (@KismetMathLibrary.SelectInt@ 3 (@KismetMathLibrary.SelectInt@ 4 (@KismetMathLibrary.SelectInt@ 0 -1 (< demoTime17P 4.65)) (< demoTime17P 3.8)) (< demoTime17P 2.95)) (< demoTime17P 2.1)) (< demoTime17P 1.25)))
       (bind actualSlot17P (@KismetMathLibrary.SelectInt@ testSlot17P (@/Game/Logic/BP_BlockHUD.DrivenGear132@ session) (and (@self.DemoShift17P@) (> demoTime17P 0.4))))
       (if (and driving17 (not radio17P))
           (if (and (> (@self.ShiftEnd17P@) 0.0) (>= now (@self.ShiftEnd17P@)))
               (set @self.Slot17P@ (@self.NextSlot17P@))
               (set @self.ShiftEnd17P@ 0.0)
               (@KismetSystemLibrary.PrintString@ "17P.Shift.Done" false true))
           (if (and (<= (@self.ShiftEnd17P@) 0.0) (!= (@self.Slot17P@) actualSlot17P))
               (set @self.NextSlot17P@ actualSlot17P)
               (bind steer17P (@/Game/Logic/BP_BlockHUD.Steer@ session))
               (set @self.Sample17P@ (@KismetMathLibrary.SelectFloat@ 0.0 (@KismetMathLibrary.SelectFloat@ 72.0 (@KismetMathLibrary.SelectFloat@ 144.0 (@KismetMathLibrary.SelectFloat@ 216.0 288.0 (< steer17P 0.75)) (< steer17P 0.25)) (< steer17P -0.25)) (< steer17P -0.75)))
               (set @self.ShiftEnd17P@ (+ now 0.52))
               (@KismetSystemLibrary.PrintString@ "17P.Shift.FromTo" false true)
               (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_IntToString@ (@self.Slot17P@)) false true)
               (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_IntToString@ (@self.NextSlot17P@)) false true))
           (else
             (if (and radio17P (> (@self.ShiftEnd17P@) 0.0)) (set @self.Slot17P@ (@self.NextSlot17P@)))
             (set @self.ShiftEnd17P@ 0.0)
             (if (not driving17) (set @self.Slot17P@ 0))))
       (bind shifting17P (> (@self.ShiftEnd17P@) now))
       (bind remain17P (- (@self.ShiftEnd17P@) now))
       (bind slot17P (@KismetMathLibrary.SelectInt@ (@self.NextSlot17P@) (@self.Slot17P@) (and shifting17P (< remain17P 0.26))))
       (bind travel17P (@KismetMathLibrary.FClamp@ (* 42.307692 (@KismetMathLibrary.FMin@ remain17P (- 0.52 remain17P))) 0.0 11.0))
       (bind tilt17P (@KismetMathLibrary.FClamp@ (* (- 9.0 travel17P) 0.33333333) 0.0 1.0))
       (bind lat17P (@KismetMathLibrary.FClamp@ (* (- 11.0 travel17P) 0.5) 0.0 1.0))
       (bind across17P (@KismetMathLibrary.SelectFloat@ -14.0 (@KismetMathLibrary.SelectFloat@ 14.0 0.0 (and (> slot17P 0) (< slot17P 3))) (== slot17P -1)))
       (bind along17P (@KismetMathLibrary.SelectFloat@ 0.0 (@KismetMathLibrary.SelectFloat@ 16.0 -16.0 (or (== slot17P 1) (== slot17P 3))) (== slot17P 0)))
       (if (@KismetSystemLibrary.IsValid@ (@self.Lever17P@))
           (@Actor.K2_SetActorRelativeRotation@ (@self.Lever17P@) (@KismetMathLibrary.MakeRotator@ (* across17P lat17P lat17P (- 3.0 (* 2.0 lat17P))) (* along17P tilt17P tilt17P (- 3.0 (* 2.0 tilt17P))) 0.0) false true))
       (bind slotOffset17P (@KismetMathLibrary.SelectFloat@ 0.0 (@KismetMathLibrary.SelectFloat@ 12.0 (@KismetMathLibrary.SelectFloat@ 24.0 (@KismetMathLibrary.SelectFloat@ 36.0 (@KismetMathLibrary.SelectFloat@ 48.0 60.0 (== slot17P 3)) (== slot17P 2)) (== slot17P 1)) (== slot17P 0)) (== slot17P -1)))
       (bind gearSeek17P (* 0.033333333333 (+ (@self.Sample17P@) slotOffset17P travel17P)))
       (if (and (@self.DemoShift17P@) driving17)
           (set @/Game/Logic/BP_BlockHUD.FreeLookEnd@ session (+ now 0.15))
           (set @/Game/Logic/BP_BlockHUD.LookSide@ session 29.0)
           (set @/Game/Logic/BP_BlockHUD.LookUp@ session -22.0))
"""
def gate():
 # Footprint support in the cross-lane and along-lane axes. Use actual damage
 # shortening. The stock HUD retains the final brake if the arm is not clear.
 return """       (bind car17P (@/Game/Logic/BP_BlockHUD.Saloon@ session))
       (if (and (@KismetSystemLibrary.IsValid@ car17P) (@KismetSystemLibrary.IsValid@ (@/Game/Logic/BP_BlockHUD.GateBeam14@ session)) (or driving17 (> (@self.Boom17P@) 0.0)))
           (bind (beamX17P beamY17P beamZ17P) (@KismetMathLibrary.BreakVector@ (@Actor.K2_GetActorLocation@ car17P)))
           (bind (roll17P pitch17P theta17P) (@KismetMathLibrary.BreakRotator@ (@Actor.K2_GetActorRotation@ car17P)))
           (bind c17P (@KismetMathLibrary.DegCos@ theta17P))
           (bind s17P (@KismetMathLibrary.DegSin@ theta17P))
           (bind center17P (* 0.5 (+ -1.0 (- (@/Game/Logic/BP_BlockHUD.FrontLoss133@ session) (@/Game/Logic/BP_BlockHUD.RearLoss133@ session)))))
           (bind half17P (- 209.5 (* 0.5 (+ (@/Game/Logic/BP_BlockHUD.FrontLoss133@ session) (@/Game/Logic/BP_BlockHUD.RearLoss133@ session)))))
           (bind gap17P (- (@KismetMathLibrary.Abs@ (+ beamY17P 12540.8 (* center17P s17P))) (+ 4.45 (* 82.1 (@KismetMathLibrary.Abs@ c17P)) (* half17P (@KismetMathLibrary.Abs@ s17P)))))
           (bind inside17P (< (@KismetMathLibrary.Abs@ (+ beamX17P 3609.0 (* center17P c17P))) (+ 208.0 (* 82.1 (@KismetMathLibrary.Abs@ s17P)) (* half17P (@KismetMathLibrary.Abs@ c17P)))))
           (bind keepOpen17P (and inside17P (or (and driving17 (<= gap17P (@KismetMathLibrary.SelectFloat@ 157.0 150.0 (@self.BeamOpen17P@))) (> (@KismetMathLibrary.Abs@ s17P) 0.41)) (and (<= gap17P 8.0) (or driving17 (> (@self.Boom17P@) 0.0))))))
           (if (!= keepOpen17P (@self.BeamOpen17P@))
              (@KismetSystemLibrary.PrintString@ "17P.Beam.ThresholdCm" false true)
              (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (@KismetMathLibrary.MakeVector@ gap17P beamX17P beamY17P)) false true)
              (set @self.BeamOpen17P@ keepOpen17P))
           (if (or (@self.BeamOpen17P@) (> (@self.Boom17P@) 0.0))
             (set @self.Boom17P@ (@KismetMathLibrary.FClamp@ (+ (@self.Boom17P@) (* dt (@KismetMathLibrary.SelectFloat@ 1.14 -1.12 (@self.BeamOpen17P@)))) 0.0 1.0))
             (set @/Game/Logic/BP_BlockHUD.GateRise14@ session (@self.Boom17P@))
             (@Actor.K2_SetActorRotation@ (@/Game/Logic/BP_BlockHUD.GateBeam14@ session) (@KismetMathLibrary.MakeRotator@ 0.0 (* -82.0 (@self.Boom17P@) (@self.Boom17P@) (- 3.0 (* 2.0 (@self.Boom17P@)))) 0.0) true)))
"""


def wheels():
 # Only the reviewed low decks use the extra contact layer. Stock base road and
 # dynamic roll/dive remain active and are never fed back into their own sources.
 s="""       (if (and driving17 (@KismetSystemLibrary.IsValid@ car17P))
           (bind deckMask17P (@GameplayStatics.GetAllActorsWithTag@ "Saloon"))
"""
 for tyre,(x,y) in TYRES.items():
    s+=f"""           (bind (cast{tyre}17P hit{tyre}17P)
              (@KismetSystemLibrary.BoxTraceSingle@ :@Start@ (@KismetMathLibrary.TransformLocation@ (@Actor.GetTransform@ car17P) ({x} {y} 24.0)) :@End@ (@KismetMathLibrary.TransformLocation@ (@Actor.GetTransform@ car17P) ({x} {y} 10.0))
              :@HalfSize@ (10.0 5.0 1.0) :@Orientation@ (@Actor.K2_GetActorRotation@ car17P) :@ActorsToIgnore@ deckMask17P :@TraceChannel@ "TraceTypeQuery2" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
           (bind (block{tyre}17P overlap{tyre}17P time{tyre}17P dist{tyre}17P loc{tyre}17P point{tyre}17P normal{tyre}17P face{tyre}17P mat{tyre}17P act{tyre}17P) (@GameplayStatics.BreakHitResult@ cast{tyre}17P))
           (bind has{tyre}17P (and hit{tyre}17P (not overlap{tyre}17P) (@KismetSystemLibrary.IsValid@ act{tyre}17P)))
           (set @self.Plane17P{tyre}@ 0.0)
           (if has{tyre}17P
             (if (@Actor.ActorHasTag@ act{tyre}17P "TyreDeck17P")
                (set @self.Plane17P{tyre}@ (@KismetMathLibrary.FClamp@ (- (- 22.8 dist{tyre}17P) (@/Game/Logic/BP_BlockHUD.Road132{tyre}@ session)) 0.0 20.0))))
           (bind target{tyre}17P (@self.Plane17P{tyre}@))
           (set @self.Lift17P{tyre}@ (@KismetMathLibrary.FInterpTo@ (@self.Lift17P{tyre}@) target{tyre}17P dt 15.0))
           (if (> (@self.Lift17P{tyre}@) 0.015)
              (@Actor.K2_SetActorRelativeLocation@ (@/Game/Logic/BP_BlockHUD.{tyre}@ session) (@KismetMathLibrary.MakeVector@ {x} {y} (+ 31.2 (@/Game/Logic/BP_BlockHUD.Road132{tyre}@ session) (@self.Lift17P{tyre}@))) false false))
"""
 s+="""           (bind sumF17P (+ (@self.Lift17PFrontR@) (@self.Lift17PFrontL@)))
           (bind sumB17P (+ (@self.Lift17PRearR@) (@self.Lift17PRearL@)))
           (bind cross17P (- (+ (@self.Lift17PFrontR@) (@self.Lift17PRearR@)) (+ (@self.Lift17PFrontL@) (@self.Lift17PRearL@))))
           (if (> (+ sumF17P sumB17P) 0.03)
              (bind lean17P (@KismetMathLibrary.MakeRotator@ (+ (@/Game/Logic/BP_BlockHUD.Bank131@ session) (* 0.1992 cross17P)) (+ (@/Game/Logic/BP_BlockHUD.Dive131@ session) (* 0.1181 (- sumB17P sumF17P))) 0.0))
              (bind pivot17P (- (@KismetMathLibrary.MakeVector@ 0.0 0.0 (+ 50.0 (@/Game/Logic/BP_BlockHUD.Heave131@ session) (* 0.198 sumF17P) (* 0.302 sumB17P))) (* (@KismetMathLibrary.GetUpVector@ lean17P) 50.0)))
              (@Actor.K2_SetActorRelativeLocation@ (@self.Shell17C@) pivot17P false false)
              (@Actor.K2_SetActorRelativeRotation@ (@self.Shell17C@) lean17P false false))
           (if (and (not (@self.Raised17P@)) (> (+ sumF17P sumB17P) 8.0))
               (set @self.Raised17P@ true)
               (@KismetSystemLibrary.PrintString@ "17P.Deck.Mounted" false true)
               (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (@Actor.K2_GetActorLocation@ car17P)) false true))
           (if (and (@self.Raised17P@) (< (+ sumF17P sumB17P) 1.0))
               (set @self.Raised17P@ false)
               (@KismetSystemLibrary.PrintString@ "17P.Deck.Off" false true)
               (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (@Actor.K2_GetActorLocation@ car17P)) false true)))
"""
 return s

def demos():
 return """       (if (and driving17 (or (@self.DemoGate17P@) (@self.DemoDeck17P@)))
           (set @/Game/Logic/BP_BlockHUD.Cabin@ session false)
           (set @/Game/Logic/BP_BlockHUD.TestBack@ session false)
           (set @/Game/Logic/BP_BlockHUD.TestSteer@ session false)
           (set @/Game/Logic/BP_BlockHUD.Steer@ session 0.0)
           (if (@self.DemoGate17P@)
              (bind testY17P (@KismetMathLibrary.SelectFloat@ -12153.0 (@KismetMathLibrary.SelectFloat@ -12198.0 (@KismetMathLibrary.SelectFloat@ -12543.0 (@KismetMathLibrary.SelectFloat@ -12883.0 -12934.0 (< demoTime17P 3.5)) (< demoTime17P 2.8)) (< demoTime17P 2.1)) (< demoTime17P 0.68)))
              (@Actor.K2_SetActorLocationAndRotation@ (@/Game/Logic/BP_BlockHUD.Saloon@ session) (@KismetMathLibrary.MakeVector@ -3609.0 testY17P -0.2) (@KismetMathLibrary.MakeRotator@ 0.0 0.0 90.0) false true)
              (set @/Game/Logic/BP_BlockHUD.EngineSpeed@ session 0.0))
           (if (@self.DemoDeck17P@)
              (if (< demoTime17P 0.12)
                   (@Actor.K2_SetActorLocationAndRotation@ (@/Game/Logic/BP_BlockHUD.Saloon@ session) (-4220.0 23568.0 -0.2) (@KismetMathLibrary.MakeRotator@ 0.0 0.0 0.0) false true))
              (set @/Game/Logic/BP_BlockHUD.EngineSpeed@ session (@KismetMathLibrary.SelectFloat@ 200.0 0.0 (< demoTime17P 3.86)))))
"""
def patch(s):
 if '17P.Lever.Bound' in s:return s
 def before(token,fragment):
    nonlocal s
    token=token.replace('@',chr(96))
    assert s.count(token)==1,token
    assert fragment.count('(')==fragment.count(')'),(token,fragment.count('('),fragment.count(')'))
    s=s.replace(token,fragment.replace('@',chr(96))+token)
 before('       (bind dropsList0 ',init())
 before('       (bind board17 ',gears()+demos()+gate()+wheels())
 before('       (if (and driving17 (> (@/Game/Logic/BP_BlockHUD.PressFM14@ session) now))','''       (if (and driving17 shifting17P) (set @self.Goal17@ 47) (set @self.HeroRate17@ 0.0))
''')
 before('           (if (== (@self.HeroState17@) 8) (@SkeletalMeshComponent.PlayAnimation@','''           (if (== (@self.HeroState17@) 47) (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroMesh17@) "/Game/Motion17/A17_ShiftP.A17_ShiftP" false) (@KismetSystemLibrary.PrintString@ "Hero17.Anim.A17_ShiftP" false true))
''')
 before('       (if (== (@self.HeroState17@) 8) (@SkeletalMeshComponent.SetPosition@','''       (if (== (@self.HeroState17@) 47)
          (@SkeletalMeshComponent.SetPosition@ (@self.HeroMesh17@) gearSeek17P false)
          (if (and (@self.DemoShift17P@) (>= travel17P 6.0))
             (@KismetSystemLibrary.PrintString@ "17P.Shift.KnuckleDelta" false true)
             (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (- (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "middle_01_r") (@KismetMathLibrary.TransformLocation@ (@Actor.GetTransform@ (@self.Lever17P@)) (3.95 0.0 16.9)))) false true)))
''')
 return s
if __name__=='__main__':
 p=Path(__file__).parents[2]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl'
 orig=p.read_text('utf-8-sig')
 for fn in (init,gears,demos,gate,wheels):
  part=fn();print(fn.__name__,len(part),part.count('(')-part.count(')'))
 patched=patch(orig)
 assert patch(patched)==patched and patched.count('(')==patched.count(')')
 print('17P',len(patched)-len(orig))
