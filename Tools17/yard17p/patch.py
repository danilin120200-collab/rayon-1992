"""17P. Post movement coordination for the existing HUD, UE centimetres."""
import re
def emit(s):
    s=re.sub(r'\$([A-Za-z0-9_]+)',r'(@/Game/Logic/BP_BlockHUD.\1@ session)',s)
    s=re.sub(r'!([A-Za-z0-9_]+)',r'@/Game/Logic/BP_BlockHUD.\1@ session',s)
    s=re.sub(r'#([A-Za-z0-9_]+)',r'(@self.\1@)',s)
    s=re.sub(r':=([A-Za-z0-9_]+)',r'@self.\1@',s)
    s=re.sub(r'\(([MAKG])\.(\w+)',lambda m:'(@'+dict(M='KismetMathLibrary',A='Actor',K='KismetSystemLibrary',G='GameplayStatics')[m[1]]+'.'+m[2]+'@',s)
    assert s.count('(')==s.count(')'),(s.count('(')-s.count(')'),s[-180:])
    return s.replace('@',chr(96))
def install_fields(driver):
    import unreal as u
    B=u.BlueprintEditorLibrary
    fields=set(map(str,B.list_member_variable_names(driver)))
    for t,keys in [('bool','SeatPlanP SeatWalkP SawAirP LookP'),('int','DebrisP StepP'),('double','PathP TravelP WalkYawP GripUntilP LastGripP GripAfterP StartP'),('vector','RouteAP RouteBP RouteCP SeatOriginP WalkP GripDirP')]:
        for key in keys.split():
            pin=B.get_struct_type(u.Vector.static_struct()) if t=='vector' else B.get_basic_type_by_name(t)
            if key not in fields:assert B.add_member_variable(driver,key,pin),key
def bench():
    # Waypoints route around the bins and the back rail. Keep the final point
    # free of the bench's blocking box even for interrupted sit/rise actions.
    return emit("""
       (bind seatLiveP (and bench17 (> $BenchId 0)))
       (if (not seatLiveP) (set :=SeatPlanP false) (set :=SeatWalkP false))
       (if (and seatLiveP (not #SeatPlanP))
          (set :=SeatPlanP true)
          (set :=SeatOriginP $StartPoint)
          (set :=PathP 0.0)
          (bind forwardP (M.RotateAngleAxis (1.0 0.0 0.0) $SeatYaw (0.0 0.0 1.0)))
          (bind sideAxisP (M.Cross_VectorVector (0.0 0.0 1.0) forwardP))
          (bind localP (- #SeatOriginP $SeatPoint))
          (bind sxP (M.Dot_VectorVector localP forwardP))
          (bind syP (M.Dot_VectorVector localP sideAxisP))
          (bind endP (+ $SeatPoint (* forwardP 76.0)))
          (bind edgeP (* sideAxisP (M.SelectFloat -172.0 172.0 (< syP 0.0))))
          (bind backP (< sxP 53.0))
          (set :=RouteAP (M.SelectVector (+ $SeatPoint edgeP (* forwardP (M.FMin -62.0 sxP))) #SeatOriginP (and backP (< sxP -25.0))))
          (set :=RouteBP (M.SelectVector (+ endP edgeP) #RouteAP backP))
          (set :=RouteCP endP)
          (set :=TravelP (+ (M.Vector_Distance #SeatOriginP #RouteAP) (M.Vector_Distance #RouteAP #RouteBP) (M.Vector_Distance #RouteBP #RouteCP)))
          (set :=SeatWalkP (> #TravelP 8.0))
          (set !StartPoint endP)
          (if backP (K.PrintString "17P.Bench.Around" false true) (else (K.PrintString "17P.Bench.Front" false true))))
       (if (and seatLiveP #SeatWalkP)
          (bind abP (M.Vector_Distance #SeatOriginP #RouteAP))
          (bind bcP (M.Vector_Distance #RouteAP #RouteBP))
          (bind cdP (M.Vector_Distance #RouteBP #RouteCP))
          (set :=PathP (M.FMin #TravelP (+ #PathP (* dt 305.0))))
          (bind segP (M.VLerp #SeatOriginP #RouteAP (M.FClamp (/ #PathP (M.FMax 0.01 abP)) 0.0 1.0)))
          (bind midP (M.VLerp segP #RouteBP (M.FClamp (/ (- #PathP abP) (M.FMax 0.01 bcP)) 0.0 1.0)))
          (set :=WalkP (M.VLerp midP #RouteCP (M.FClamp (/ (- #PathP (+ abP bcP)) (M.FMax 0.01 cdP)) 0.0 1.0)))
          (bind nearP (M.SelectVector #RouteAP (M.SelectVector #RouteBP #RouteCP (< #PathP (+ abP bcP))) (< #PathP abP)))
          (bind (wrP wpP wyP) (M.BreakRotator (M.FindLookAtRotation #WalkP nearP)))
          (set :=WalkYawP (+ wyP (* (M.NormalizeAxis (- $SeatYaw wyP)) (M.FClamp (/ (- 54.0 (- #TravelP #PathP)) 54.0) 0.0 1.0))))
          (set !MountYaw #WalkYawP)
          (set !SeatBlend 0.0) (set !SitRatio 0.0)
          (set !BodyPos (+ #WalkP (0.0 0.0 5.2)))
          (if (or (>= #PathP #TravelP) (== $UseMode 5))
            (set :=SeatWalkP false) (set !MountYaw $SeatYaw) (K.PrintString "17P.Bench.Ready" false true)))
""")

def fractures(driver):
    import unreal as u
    B=u.BlueprintEditorLibrary
    fields=set(map(str,B.list_member_variable_names(driver)))
    for i in range(1,11):
        key='PartsP'+str(i)
        if key not in fields:assert B.add_member_variable(driver,key,B.get_basic_type_by_name('bool')),key
def splinters():
    out='     (set :=DebrisP 0)\n'
    for i in range(1,11):
        out+=f"""
     (if (and (== #DebrisP 0) $SeatLost14{i} (not #PartsP{i}))
       (set :=PartsP{i} true) (set :=DebrisP {i}))"""
    out+="""
     (if (> #DebrisP 0)
        (bind suffixP (@KismetStringLibrary.Conv_IntToString@ #DebrisP))
        (bind groupP (G.GetAllActorsWithTag (@KismetStringLibrary.Conv_StringToName@ (@KismetStringLibrary.Concat_StrStr@ "FractureP" suffixP))))
        (if (== (@KismetArrayLibrary.Array_Length@ groupP) 10)
          (bind baseP (G.GetAllActorsWithTag (@KismetStringLibrary.Conv_StringToName@ (@KismetStringLibrary.Concat_StrStr@ "Seat14_" suffixP))))
          (bind boardP (G.GetAllActorsWithTag (@KismetStringLibrary.Conv_StringToName@ (@KismetStringLibrary.Concat_StrStr@ "Loose14_" suffixP))))
          (bind carDirP (A.GetActorForwardVector $Saloon))
          (bind axleP (A.GetActorRightVector $Saloon))
          (bind impulseP (M.FClamp (+ 237.0 (* (M.Abs $EngineSpeed) 0.62)) 238.0 932.0))
          (bind awayP (M.SelectFloat -1.0 1.0 (< $EngineSpeed -0.5)))
"""
    for root in ('baseP','boardP'):
        out+=f"""
          (bind old{root} (@KismetArrayLibrary.Array_Get@ {root} 0))
          (A.SetActorEnableCollision old{root} false)
          (@SceneComponent.SetHiddenInGame@ (A.GetComponentByClass :self old{root} :ComponentClass "/Script/Engine.StaticMeshComponent") true true)
"""
    for i in range(10):
        out+=f"""
          (bind partActorP{i} (@KismetArrayLibrary.Array_Get@ groupP {i}))
          (bind partP{i} (A.GetComponentByClass :self partActorP{i} :ComponentClass "/Script/Engine.StaticMeshComponent"))
          (A.SetActorHiddenInGame partActorP{i} false)
          (@PrimitiveComponent.SetCollisionProfileName@ partP{i} "PhysicsActor" false)
          (@PrimitiveComponent.SetCollisionResponseToAllChannels@ partP{i} "ECR_Ignore")
          (@PrimitiveComponent.SetCollisionResponseToChannel@ partP{i} "ECC_WorldStatic" "ECR_Block")
          (@PrimitiveComponent.SetSimulatePhysics@ partP{i} true)
          (bind awaySide{i} (M.SelectFloat -1.0 1.0 (< (M.Dot_VectorVector axleP (- (A.K2_GetActorLocation partActorP{i}) (A.K2_GetActorLocation $Saloon))) 0.0)))
          (@PrimitiveComponent.SetPhysicsLinearVelocity@ :self partP{i} :NewVel (+ (* carDirP (* awayP impulseP {0.72+0.07*(i%4):.2f})) (* axleP (* awaySide{i} {220.0+27*(i%4)})) (0.0 0.0 {110.0+24*(i%5)})) :bAddToCurrent false)
          (@PrimitiveComponent.SetPhysicsAngularVelocityInDegrees@ :self partP{i} :NewAngVel ({(-1)**i*(147.+31*i)} {193.-49*i} {65.+17*i}) :bAddToCurrent false)
"""
    return emit(out+'          (K.PrintString "17P.Bench.Fracture" false true)))\n')



def contact():
    # Keep a time window after takeoff. Probe only while moving into a ledge,
    # use a face-normal landing probe, and confirm standing & travel clearance.
    return emit("""
       (bind fallingP (@NavMovementComponent.IsFalling@ (@Character.CharacterMovement@ pawn)))
       (if (and fallingP (not #SawAirP) (== $UseMode 0))
          (set :=GripUntilP (+ now 1.03))
          (set :=GripDirP (A.GetActorForwardVector pawn)))
       (set :=SawAirP fallingP)
       (if (and fallingP (== $UseMode 0) (not $StandBlock14) (< now #GripUntilP) (> now #GripAfterP) (== $ReachKey 0))
          (set :=GripAfterP (+ now 0.032))
          (bind (vxP vyP vzP) (M.BreakVector (A.GetVelocity pawn)))
          (bind airSpeedVecP (M.MakeVector vxP vyP 0.0))
          (bind strideP (M.VSizeXY airSpeedVecP))
          (if (> strideP 55.0) (set :=GripDirP (M.Normal airSpeedVecP)))
          (bind dirP (M.Normal (M.MakeVector (M.Dot_VectorVector #GripDirP (1.0 0.0 0.0)) (M.Dot_VectorVector #GripDirP (0.0 1.0 0.0)) 0.0)))
          (bind reachP (M.FClamp (+ 45.0 (* strideP 0.094)) 53.0 92.0))
          (bind lowP (+ pos (0.0 0.0 24.0)))
          (bind highP (+ pos (0.0 0.0 131.0)))
          (bind (lipHitP lipHitOKP) (K.LineTraceSingle :Start (+ highP (* dirP reachP)) :End (+ lowP (* dirP reachP)) :TraceChannel "TraceTypeQuery1" :bTraceComplex false :DrawDebugType "None" :bIgnoreSelf true))
          (bind (lhP liP ltP ldP lpP lfP lnP luP lmP loP) (G.BreakHitResult lipHitP))
          (if (and lipHitOKP (not liP) (K.IsValid loP) (> (M.Dot_VectorVector luP (0.0 0.0 1.0)) 0.92) (> vzP -620.0))
            (if (or (A.ActorHasTag loP "Porch") (A.ActorHasTag loP "Climb") (A.ActorHasTag loP "BalconyGuard133") (A.ActorHasTag loP "Wall14"))
             (bind topBackP (- lpP (0.0 0.0 8.0)))
             (bind (edgeHitP edgeOKP) (K.LineTraceSingle :Start (- topBackP (* dirP (+ reachP 8.0))) :End topBackP :TraceChannel "TraceTypeQuery1" :bTraceComplex false :DrawDebugType "None" :bIgnoreSelf true))
             (bind (ehP eiP etP edP epP efP enP euP emP eoP) (G.BreakHitResult edgeHitP))
             (if (and edgeOKP (not eiP) (< (M.Dot_VectorVector dirP euP) -0.41) (> edP 27.0) (< edP 86.0))
                (bind rimP (+ epP (0.0 0.0 8.0)))
                (bind insideP (- rimP (* euP 56.0)))
                (bind (deckHitP deckOKP) (K.LineTraceSingle :Start (+ insideP (0.0 0.0 12.0)) :End (- insideP (0.0 0.0 116.0)) :TraceChannel "TraceTypeQuery1" :bTraceComplex false :DrawDebugType "None" :bIgnoreSelf true))
                (bind (dhP diP dtP ddP dpP dfP dnP duP dmP doP) (G.BreakHitResult deckHitP))
                (bind landingP (+ dpP (0.0 0.0 92.4)))
                (bind crestP (+ insideP (0.0 0.0 97.0)))
                (bind (capsuleP blockedP) (K.CapsuleTraceSingle :Start landingP :End crestP :Radius 34.0 :HalfHeight 88.0 :TraceChannel "TraceTypeQuery1" :bTraceComplex false :DrawDebugType "None" :bIgnoreSelf true))
                (bind (pathTestP coverP) (K.CapsuleTraceSingle :Start (+ rimP (* euP 40.0) (0.0 0.0 97.0)) :End crestP :Radius 33.0 :HalfHeight 86.0 :TraceChannel "TraceTypeQuery1" :bTraceComplex false :DrawDebugType "None" :bIgnoreSelf true))
                (if (and deckOKP (not diP) (not blockedP) (not coverP) (> (M.Dot_VectorVector duP (0.0 0.0 1.0)) 0.91) (or (< ddP 31.0) (A.ActorHasTag loP "BalconyGuard133")))
                   (bind (grP gpP gyP) (M.BreakRotator (M.MakeRotFromX (* euP -1.0))))
                   (set !VaultOver (> ddP 72.0)) (set !Balcony133 (> ddP 72.0)) (set !BalconyDrop133 false)
                   (set !VaultT 0.0) (set !VaultHeight (M.FMax 169.0 (- 220.0 ldP)))
                   (set !VaultEnd landingP) (set !VaultEdge rimP) (set !VaultFrom pos)
                   (set !MoveYaw gyP) (set !HeadingSet true) (set !UseMode 6)
                   (set !CatchUntil132 0.0) (set :=GripUntilP 0.0)
                   (@MovementComponent.StopMovementImmediately@ (@Character.CharacterMovement@ pawn))
                   (@CharacterMovementComponent.DisableMovement@ (@Character.CharacterMovement@ pawn))
                   (A.SetActorEnableCollision pawn false)
                   (K.PrintString "17P.Grip.Air" false true))))))
""")
def handlock():
    return emit("""
       (bind clingP (and vault17 (> $VaultHeight 165.0) (not $BalconyDrop133) (> $VaultT 0.122) (< $VaultT 0.657)))
       (bind weightP (M.FClamp (M.FMin (* (- $VaultT 0.122) 10.1) (* (- 0.657 $VaultT) 8.7)) 0.0 1.0))
       (bind palmP (* (+ (@SceneComponent.GetSocketLocation@ #HeroMesh17 "middle_01_l") (@SceneComponent.GetSocketLocation@ #HeroMesh17 "middle_01_r")) 0.5))
       (bind relP (- palmP (A.K2_GetActorLocation #HeroActor17)))
       (bind goalGripP (- $VaultEdge (M.MakeVector 0.0 0.0 (M.SelectFloat (* 100.9 (M.FClamp (* (- 0.465 $VaultT) 5.29) 0.0 1.0)) 0.0 (and $Balcony133 (> $VaultHeight 278.0))))))
       (bind errP (- (+ goalGripP (0.0 0.0 1.4)) (+ mark17P relP)))
       (bind corrP (* errP (* weightP (M.FMin 1.0 (/ 19.0 (M.FMax (M.VSize errP) 1.0))))))
       (bind originP (M.SelectVector (- #WalkP (0.0 0.0 90.0)) (M.SelectVector (+ mark17P corrP) mark17P clingP) #SeatWalkP))
       (bind yawP (M.SelectFloat #WalkYawP basinYaw17P #SeatWalkP))
       (if #SeatWalkP (set :=Goal17 1) (set :=HeroRate17 1.19))
       (if (and clingP (< #LastGripP now) (> $VaultT 0.228) (< $VaultT 0.555))
          (set :=LastGripP (+ now 0.084))
          (K.PrintString "17P.Grip.PalmErrorCm" false true)
          (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (- goalGripP (+ originP relP))) false true))
""")


def shots():
    # Programmatic input follows the exact same HUD actions as a key press.
    s="""
 (if #LookP
   (bind yardClockP (- now #TimeFilmF))
   (set !AutoMode 9)
   (set !Photo true)
   (set !TestTimer 64.0)
"""
    def mark(t,cmd):
        nonlocal s
        mark.i+=1
        s+=f'\n   (if (and (>= yardClockP {t}) (== #StepP {mark.i-1})) (set :=StepP {mark.i}) {cmd})'
    mark.i=0
    def frame(t,p,yaw,eye,target):
        mark(t,f"""
          (set !Goal ({eye})) (set !LeavePoint ({target}))
          (A.K2_SetActorLocationAndRotation pawn ({p}) (M.MakeRotator 0.0 0.0 {yaw}) false true)
          (@Controller.SetControlRotation@ pc17 (M.MakeRotator 0.0 0.0 {yaw}))
          (set !MoveYaw {yaw}) (set !HeadingSet true)""")
    frame(.68,'1280.0 -433.0 95.0',180.,'860.0 -863.0 233.0','1178.0 -458.0 87.0')
    mark(1.11,'(set !TriggerUse true)')
    mark(4.34,'(set !TriggerUse true)')
    mark(5.33,'(K.PrintString "17P.Bench.Exit" false true) (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ pos) false true)')
    frame(5.75,'730.0 -1605.0 98.0',0.,'503.0 -1668.0 251.0','728.0 -1605.0 65.0')
    frame(7.10,'843.0 -1605.0 98.0',0.,'503.0 -1668.0 251.0','728.0 -1605.0 65.0')
    frame(8.20,'-4230.0 2743.0 97.0',-90.,'-4440.0 2675.0 176.0','-4512.0 2329.0 215.0')
    mark(9.4,'(set !Goal (-4950.0 2678.0 174.0)) (set !LeavePoint (-5004.0 2329.0 221.0))')
    frame(10.43,'1896.0 395.0 169.0',-90.,'1841.0 375.0 197.0','1783.0 171.7 179.0')
    frame(11.9,'1509.0 -43.0 444.0',180.,'1686.0 -74.0 546.0','1434.0 -35.0 456.0')
    frame(13.15,'-2598.0 17300.0 94.0',0.,'-2701.0 16985.0 229.0','-2477.0 17300.0 180.0')
    mark(13.78,'(set !JumpCheck true)')
    mark(16.37,'(K.PrintString "17P.Yard.End" false true) (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ pos) false true) (K.ExecuteConsoleCommand "Quit")')
    s+="""
   (if (and (> yardClockP 0.93) (> yardClockP #StartP))
      (set :=StartP (+ yardClockP 0.21)) (K.ExecuteConsoleCommand "Shot")))
"""
    return emit(s)

def patch(s):
    if '17P.Bench.Fracture' in s:return s
    def change(a,b):
        nonlocal s
        a=a.replace('@',chr(96))
        assert s.count(a)==1,(a,s.count(a))
        s=s.replace(a,b.replace('@',chr(96)))
    def before(a,b):change(a,b+a)
    before('(set @self.FilmWorksF@',emit('(set :=LookP (K.ParseParam (K.GetCommandLine) "RayonWalkP"))\n  '))
    before('     (bind velocity17 ',contact()+splinters())
    before('       (bind vault17 ',bench())
    before('       (@Actor.K2_SetActorLocationAndRotation@ (@self.HeroActor17@) mark17P',handlock())
    change('(@self.HeroActor17@) mark17P (@KismetMathLibrary.SelectRotator@','(@self.HeroActor17@) originP (@KismetMathLibrary.SelectRotator@')
    change('(- basinYaw17P 90.0)','(- yawP 90.0)')
    change('(@KismetMathLibrary.MakeVector@ forward17 strafe17 0.0)',emit('(M.MakeVector (M.SelectFloat 1.0 forward17 #SeatWalkP) (M.SelectFloat 0.0 strafe17 #SeatWalkP) 0.0)'))
    before('(set @self.GroundLast17@ (- zz half134))',shots())
    return s
