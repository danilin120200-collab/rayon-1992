"""17R. Resolve a side transfer before the ordinary high reach and drop paths.
UE coordinates in centimetres. The authored track uses +Y as the direction of travel.
"""
from pathlib import Path
import runpy
emit=runpy.run_path(str(Path(__file__).parent.parent/'yard17p/patch.py'))['emit']

def install_fields(hud,driver):
    import unreal as ue
    b=ue.BlueprintEditorLibrary
    for bp, groups in ((hud, [('bool','BalconyCrossR HoldRailR')]),
                       (driver,[('bool','WalkLimitR'),('double','TravelCycleR DescendUntilR ProbeAgainR WalkSpeedR LimitSpeedR DampenStepR'),('vector','LastStepPosR')])):
        existing=set(map(str,b.list_member_variable_names(bp)))
        for typ,fields in groups:
            pin=b.get_struct_type(ue.Vector.static_struct()) if typ=='vector' else b.get_basic_type_by_name(typ)
            for key in fields.split():
                if key not in existing:
                    assert b.add_member_variable(bp,key,pin),key
    b.compile_blueprint(hud)
    b.compile_blueprint(driver)

def check_ray(name,start,end):
    return f"""
        (bind ({name}Hit {name}Ok) (K.LineTraceSingle :@Start@ {start} :@End@ {end} :@TraceChannel@ "TraceTypeQuery1" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
        (bind ({name}Block {name}Inside {name}T {name}Dist {name}Pos {name}Point {name}Norm {name}Up {name}Mat {name}Actor) (G.BreakHitResult {name}Hit))"""

def plan():
    # Probe the deck under the actor BEFORE looking up. A rail on the next
    # floor has exactly the same projected shape as the one in front of us.
    # Tangential moves are only allowed if a second deck and the second rail fit.
    return emit(f"""
        (set :=BalconyCrossR false) (set :=HoldRailR false)
        {check_ray('baseR','(+ feet (0.0 0.0 18.0))','(- feet (0.0 0.0 17.0))')}
        (if (and baseROk (not baseRInside) (K.IsValid baseRActor) (not canSprintLeap))
          (if (A.ActorHasTag baseRActor "BalconyDeck133")
            (bind viewR (M.GetForwardVector (M.MakeRotator 0.0 0.0 headYaw)))
            (bind wishR (M.SelectVector (M.Normal travelAxis) viewR (> launchSpeed 31.0)))
            (bind tangentR (A.GetActorRightVector baseRActor))
            (bind sideR (M.Dot_VectorVector wishR tangentR))
            (if (> (M.Dot_VectorVector wishR (A.GetActorForwardVector baseRActor)) 0.72) (set :=HoldRailR true) (set :=CatchUntil132 0.0))
            (if (> (M.Abs sideR) 0.675)
              (set :=HoldRailR true)
              (set :=CatchUntil132 0.0)
              (bind towardR (* tangentR (M.SelectFloat -1.0 1.0 (< sideR 0.0))))
              (bind sourceR (A.GetTransform baseRActor))
              (bind (localXR localYR localZR) (M.BreakVector (M.InverseTransformLocation sourceR baseRPos)))
              (bind railStartR (M.TransformLocation sourceR (M.MakeVector -53.0 localYR (+ localZR 63.0))))
              {check_ray('sideBarR','railStartR','(+ railStartR (* towardR 154.0))')}
              (if (and sideBarROk (not sideBarRInside) (K.IsValid sideBarRActor) (> sideBarRDist 18.0) (< (M.Dot_VectorVector sideBarRUp towardR) -0.75))
                (if (A.ActorHasTag sideBarRActor "BalconyGuard133")
                  (bind firstR (+ (+ sideBarRPos (* towardR 3.0)) (0.0 0.0 37.9)))
                  (bind nextR (+ firstR (* towardR 56.0)))
                  (bind outR (+ (+ firstR (* towardR 114.0)) (0.0 0.0 -100.9)))
                  {check_ray('secondR','(- (- nextR (* towardR 35.0)) (0.0 0.0 37.9))','(- (+ nextR (* towardR 35.0)) (0.0 0.0 37.9))')}
                  {check_ray('dstR','(+ outR (0.0 0.0 14.0))','(- outR (0.0 0.0 9.0))')}
                  (if (and dstROk secondROk (< (M.Abs (- secondRDist 32.0)) 6.0) (K.IsValid dstRActor) (K.IsValid secondRActor) (not dstRInside) (not secondRInside) (> (M.Dot_VectorVector dstRUp (0.0 0.0 1.0)) 0.93))
                    (if (and (A.ActorHasTag dstRActor "BalconyDeck133") (A.ActorHasTag secondRActor "BalconyGuard133") (< (M.Abs (- dstRDist 14.0)) 4.0))
                      (bind landingR (+ dstRPos (0.0 0.0 92.4)))
                      (bind edgeWaitR (- (- firstR (* towardR 37.0)) (0.0 0.0 8.5)))
                      (bind crownR (+ firstR (0.0 0.0 81.0)))
                      (bind (arrivalR noStandR) (K.CapsuleTraceSingle :@Start@ landingR :@End@ (+ landingR (0.0 0.0 5.0)) :@Radius@ 34.6 :@HalfHeight@ 88.0 :@TraceChannel@ "TraceTypeQuery1" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
                      (bind (laneR noStepR) (K.CapsuleTraceSingle :@Start@ (+ baseRPos (0.0 0.0 92.4)) :@End@ edgeWaitR :@Radius@ 30.0 :@HalfHeight@ 86.0 :@TraceChannel@ "TraceTypeQuery1" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
                      (bind (headR noPassR) (K.CapsuleTraceSingle :@Start@ (- crownR (* towardR 35.0)) :@End@ (+ crownR (* towardR 103.0)) :@Radius@ 31.0 :@HalfHeight@ 73.0 :@TraceChannel@ "TraceTypeQuery1" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
                      (if (and (not noStandR) (not noStepR) (not noPassR))
                        (bind (rollR pitchR yawR) (M.BreakRotator (M.MakeRotFromX towardR)))
                        (set :=BalconyCrossR true) (set :=Balcony133 true) (set :=BalconyDrop133 false)
                        (set :=VaultEnd landingR) (set :=VaultEdge firstR) (set :=VaultFrom pos)
                        (set :=MoveYaw yawR) (set :=HeadingSet true)
                        (set :=VaultHeight 100.9) (set :=VaultT 0.0) (set :=VaultOver true) (set :=UseMode 6)
                        (@MovementComponent.StopMovementImmediately@ (@Character.CharacterMovement@ pawn))
                        (@CharacterMovementComponent.DisableMovement@ (@Character.CharacterMovement@ pawn))
                        (A.SetActorEnableCollision pawn false)
                        (K.PrintString "17R.Side.Transfer" false true)
                        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ landingR) false true))))))
              (if (not #BalconyCrossR) (K.PrintString "17R.Side.NoSafePath" false true)))))
""")

def ease(a,b):
    f=f'(M.FClamp (* (- vPhase {a:.5f}) {1/(b-a):.7f}) 0.0 1.0)'
    return f'(* {f} {f} (- 3.0 (* 2.0 {f})))'

def motion():
    # Explicit low arc. At the highest point capsule origin is 169 cm above
    # the slab and the actor's head is folded forward over the knees.
    return emit(f"""
    (if #BalconyCrossR
      (bind approachR (M.VLerp #VaultFrom (- (- #VaultEdge (* normal134 37.0)) (0.0 0.0 8.5)) {ease(0,.19)}))
      (bind passDistR (+ (+ (* 34.0 {ease(.19,.42)}) (* 65.0 {ease(.34,.675)})) (* 52.0 {ease(.645,.926)})))
      (bind raiseR (* 77.0 {ease(.19,.48)} (- 1.0 {ease(.629,.929)})))
      (bind stepAcrossR (+ (+ approachR (* normal134 passDistR)) (M.MakeVector 0.0 0.0 raiseR)))
      (A.K2_SetActorLocation pawn (M.VLerp stepAcrossR #VaultEnd {ease(.91,1.)}) false true))
""")

def stair_state():
    # Project two consecutive treads along actual travel. No XY regions or
    # unconditional nav slowdowns on level floors, kerbs, or inside a car.
    return emit(f"""
       (bind canStepR (and ordinary17 ground16 (not folded134) (> velocity17 12.0) (== $ReachKey 0) (not $Practice) (not $Threading)))
       (if (and canStepR (> now #ProbeAgainR))
         (set :=ProbeAgainR (+ now 0.045))
         (bind (stepVXR stepVYR stepVZR) (M.BreakVector (A.GetVelocity pawn)))
         (bind strideDirR (M.Normal (M.MakeVector stepVXR stepVYR 0.0)))
         (bind toeR (+ feet17 (* strideDirR 31.0)))
         (bind toeNextR (+ feet17 (* strideDirR 62.0)))
         {check_ray('heelR','(+ toeR (0.0 0.0 18.0))','(- toeR (0.0 0.0 50.0))')}
         {check_ray('heelNextR','(+ toeNextR (0.0 0.0 18.0))','(- toeNextR (0.0 0.0 72.0))')}
         (bind dropTreadR (- heelNextRDist heelRDist))
         (if (and heelROk heelNextROk (not heelRInside) (not heelNextRInside) (> heelRDist 15.0) (< heelRDist 64.0) (> dropTreadR 8.0) (< dropTreadR 25.0)
                (> (M.Dot_VectorVector heelRUp (0.0 0.0 1.0)) 0.70) (> (M.Dot_VectorVector heelNextRUp (0.0 0.0 1.0)) 0.70))
           (set :=DescendUntilR (+ now 0.465))))
       (if (and canStepR riser16 (< dz16 -3.0) #WalkLimitR)
           (set :=DescendUntilR (M.FMax #DescendUntilR (+ now 0.246))))
       (if (or (not canStepR) (and riser16 (> dz16 2.0))) (set :=DescendUntilR 0.0))
       (bind descendingR (and canStepR (> #DescendUntilR now)))
       (bind walkerR (@Character.CharacterMovement@ pawn))
       (bind configuredR (@CharacterMovementComponent.MaxWalkSpeed@ walkerR))
       (if descendingR
          (if (or (not #WalkLimitR) (> (M.Abs (- configuredR #LimitSpeedR)) 0.1))
            (set :=WalkSpeedR configuredR))
          (if (not #WalkLimitR)
            (set :=LastStepPosR pos)
            (set :=TravelCycleR 0.0)
            (set :=WalkLimitR true)
            (K.PrintString "17R.Descend.Begin" false true))
          (set :=LimitSpeedR (M.FMin #WalkSpeedR (M.SelectFloat 116.0 86.0 (> #WalkSpeedR 248.0))))
          (set @CharacterMovementComponent.MaxWalkSpeed@ walkerR #LimitSpeedR)
          (set :=TravelCycleR (+ #TravelCycleR (/ (M.FMin 24.0 (M.Vector_Distance2D pos #LastStepPosR)) 60.0)))
          (if (>= #TravelCycleR 1.0) (set :=TravelCycleR (- #TravelCycleR 1.0)))
          (set :=LastStepPosR pos)
          (set :=StairUntil17 (+ now 0.06))
          (set :=Stair17 3)
          (set :=DampenStepR (M.FClamp (- #DampenStepR dz16) -2.0 16.0))
          (else
            (if #WalkLimitR
              (if (< (M.Abs (- configuredR #LimitSpeedR)) 0.1)
                  (set @CharacterMovementComponent.MaxWalkSpeed@ walkerR #WalkSpeedR))
              (set :=WalkLimitR false)
              (K.PrintString "17R.Descend.End" false true))))
       (set :=DampenStepR (M.FInterpTo #DampenStepR 0.0 dt 13.0))
       (if (not ordinary17) (set :=DampenStepR 0.0))
""")

def route():
    def shot(seconds):
        return f'(K.Delay {seconds:.3f}) (K.ExecuteConsoleCommand "Shot")'
    def series(seq):
        return '\n        '.join(map(shot,seq))
    return emit(f"""
    (if (K.ParseParam (K.GetCommandLine) "RayonSide17R")
        (set :=AutoMode 9) (set :=Photo true) (K.Delay 1.14)
        (A.K2_SetActorLocationAndRotation actor (1347.0 703.0 454.0) (struct :@Yaw@ 90.0) false true)
        (@Controller.SetControlRotation@ pad (struct :@Yaw@ 90.0 :@Pitch@ 0.0))
        (set :=MoveYaw 90.0) (set :=HeadingSet true)
        (set :=Goal (1050.0 780.0 508.0)) (set :=LeavePoint (1347.0 780.0 466.0)) (set :=TestTimer 63.0)
        {shot(.67)} (set :=JumpCheck true)
        {series([.21,.23,.21,.21,.21,.21,.21,.21,.21,.21,.28,.22])}
        (K.PrintString "17R.Side.There" false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (A.K2_GetActorLocation actor)) false true)
        (@Controller.SetControlRotation@ pad (struct :@Yaw@ -90.0 :@Pitch@ 0.0))
        (set :=MoveYaw -90.0) (set :=HeadingSet true)
        (set :=Goal (1082.0 942.0 542.0)) (set :=LeavePoint (1347.0 790.0 472.0))
        (K.Delay 0.42) (set :=JumpCheck true)
        {series([.29,.34,.33,.31,.32,.28,.31,.45])}
        (K.PrintString "17R.Side.Back" false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (A.K2_GetActorLocation actor)) false true)
        (K.Delay 0.4) (K.ExecuteConsoleCommand "Quit"))
    (if (K.ParseParam (K.GetCommandLine) "RayonSteps17R")
        (set :=AutoMode 9) (set :=Photo true) (K.Delay 1.14)
        (set :=AutoMode 216)
        (A.K2_SetActorLocationAndRotation actor (2228.0 76.0 306.0) (struct :@Yaw@ 180.0) false true)
        (@Controller.SetControlRotation@ pad (struct :@Yaw@ 180.0 :@Pitch@ -10.0))
        (set :=MoveYaw 180.0) (set :=PelvisYaw 180.0) (set :=HeadingSet true)
        (set :=Goal (1768.0 76.0 165.0))
        (set @CharacterMovementComponent.MaxWalkSpeed@ (@Character.CharacterMovement@ actor) 145.0)
        {shot(.72)} (set :=Prove true)
        {series([.23]*20)}
        (set :=Prove false) (K.Delay 0.44)
        (K.PrintString "17R.Steps.End" false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (A.K2_GetActorLocation actor)) false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (M.MakeVector (@CharacterMovementComponent.MaxWalkSpeed@ (@Character.CharacterMovement@ actor)) 0.0 0.0)) false true)
        (K.Delay 0.4) (K.ExecuteConsoleCommand "Quit"))
""")

def apply(h,d):
    assert '17R.Side.Transfer' not in h and '17R.Descend.Begin' not in d
    def before(s,token,content):
        assert s.count(token)==1,(token,s.count(token))
        return s.replace(token,content+'\n'+token)
    def replace_one(s,token,new):
        assert s.count(token)==1,(token,s.count(token))
        return s.replace(token,new)
    def line(s,token):
        row,=[r for r in s.splitlines() if token in r]
        return row

    h=before(h,line(h,'"RayonBalcony134"'),route())
    # Reserve the regular logic for frontal drops/ascents. An unsafe attempt
    # must never fall back to a jump or get captured by the floor above.
    h=before(h,line(h,'(bind kneeStart '),plan()+'\n        (if (not (@self.HoldRailR@))'.replace('@',chr(96)))
    end=line(h,'"Climb.Jump"')
    h=replace_one(h,end,end+')')
    step=line(h,'(bind vTime ')
    old=step.strip()[len('(bind vTime '):-1]
    h=replace_one(h,step,'    (bind vTime (@KismetMathLibrary.SelectFloat@ 2.13 '.replace('@',chr(96))+old+' (@self.BalconyCrossR@)))'.replace('@',chr(96)))
    start=line(h,'(bind toBarQ ')
    first=h.split(start,1)[0].splitlines()[-1]
    end=line(h,'pawn (@KismetMathLibrary.MakeVector@ arcX arcY arcH)'.replace('@',chr(96)))
    assert 'self.BalconyDrop133' in first
    h=replace_one(h,first+'\n'+start,motion().rstrip()[:-1]+'\n      (else\n'+first+'\n'+start)
    h=replace_one(h,end,end+'))')
    finish=line(h,'"Climb.Land"')
    h=replace_one(h,finish,emit('     (set :=BalconyCrossR false) (set :=HoldRailR false)')+'\n'+finish)
    d=before(d,line(d,'(bind floor17 '),stair_state())
    floor=line(d,'(bind floor17 ')
    d=replace_one(d,floor,floor.replace(' feet17 ',emit(' (+ feet17 (M.MakeVector 0.0 0.0 #DampenStepR)) ')))
    d=before(d,line(d,'(if (and ordinary17 folded134) (set @self.Goal17@ 4)'.replace('@',chr(96))),emit('       (if descendingR (set :=Goal17 3) (set :=HeroRate17 0.0))'))
    d=before(d,line(d,'(bind leavingQ '),emit('       (if (and vault17 $BalconyCrossR) (set :=Goal17 67) (set :=HeroRate17 0.0) (set :=GripUntilP 0.0) (set :=GripAfterP (+ now 0.32)))'))
    play=line(d,'Hero17.Anim.A17_DismountQ"')
    d=replace_one(d,play,play+'\n'+play.replace(' 52)',' 67)').replace('DismountQ','CrossRailR'))
    d=before(d,line(d,'(or (== (@self.HeroState17@) 21) (== (@self.HeroState17@) 52))'.replace('@',chr(96))),emit("""
       (if (== #HeroState17 67) (@SkeletalMeshComponent.SetPosition@ #HeroMesh17 (* 2.0 $VaultT) false))
       (if (and descendingR (== #HeroState17 3)) (@SkeletalMeshComponent.SetPosition@ #HeroMesh17 #TravelCycleR false))
"""))
    for s in (h,d):
        assert s.count('(')==s.count(')')
    return h,d
