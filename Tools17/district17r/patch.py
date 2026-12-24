"""Changes against the exact supported 17Q2 sources. In-memory edits before import."""
import re
def install_fields(hud,driver):
    import unreal as u
    b=u.BlueprintEditorLibrary
    if 'Ivan' not in set(map(str,b.list_member_variable_names(hud))):
        assert b.add_member_variable(hud,'Ivan',b.get_object_reference_type(u.Actor))
    b.compile_blueprint(hud)
def apply(h,d):
    H,D=h.splitlines(),d.splitlines()
    def cut(rows,a,b,contains,replacement=''):
        orig='\n'.join(rows[a:b+1])
        assert contains in orig,(a,b,contains,orig[:130])
        replacement=replacement.replace('@',chr(96))
        assert (orig.count('(')-orig.count(')'))==(replacement.count('(')-replacement.count(')')),(a,b,orig[:90])
        rows[a:b+1]=[replacement]+['']*(b-a)
    # Retire the orchard exchange completely, including its legacy proxy and the
    # binding precondition that would prevent the driver from starting without it.
    for a,b,key,rep in [
      (318,319,'Antonovka',''),(431,431,'LocalRig',''),
      (560,561,'StoryGiven',''),(2451,2452,'StoryGiven',''),(7621,7622,'StoryGiven',''),
      (2596,2612,'fruitSpan',''),(2764,2770,'self.Bought',''),
      (4590,4599,'self.PedDown',''),(5059,5063,'Pedestrian',')'),
      (5689,5697,'ExchangeView',')'),(5863,5870,'peerAnchor',''),
      (6107,6108,'CarryPose','    (bind holdItem (@self.CarryPose@))'),
      (6442,6442,'givePoint','    (bind itemTarget (- (@self.HandAim@) (0.0 0.0 3.3)))'),
      (6704,6704,'highCarry','    (bind highCarry (@self.CarryPose@))'),
      (7096,7200,'self.LocalRig',''),(7210,7229,'self.Antonovka',''),(8553,8560,'ThanksUntil',')')]:
        cut(H,a,b,key,rep)
    for a,b,key,rep in [
      (6,6,'Viktor','(if (and (@/Game/Logic/BP_BlockHUD.Ready@ session) (@KismetSystemLibrary.IsValid@ (@/Game/Logic/BP_BlockHUD.Denis@ session)))'),
      (383,398,'MH17.NPC',''),(1074,1076,'ReachKey',''),(1155,1157,'BuyC',''),(1256,1258,'ReachClock',''),
      (1282,1369,'NeighborActive17',''),(1438,1450,'Antonovka',''),(1453,1474,'RayonApple17C',''),
      (1493,1498,'NeighborTalk17',''),(1514,1515,'NeighborGreeted17',')')]:
        cut(D,a,b,key,rep)
    cut(D,1491,1491,'Antonovka')
    # FlatDoor: centre between finished faces; back away from the swing before opening.
    H[2571]=H[2571].replace('1776.0','1817.4')
    for i in (2708,2709): H[i]=H[i].replace('1826.6','1863.629')
    H[1301]=H[1301].replace('1776.0','1817.4').replace('1825.0','1817.4')
    cut(H,2712,2712,'DoorTo134','            (set @self.DoorTo134@ (@KismetMathLibrary.MakeVector@ (@KismetMathLibrary.FClamp@ xx 1768.0 1817.4) (@KismetMathLibrary.FMax@ yy 302.0) zz))')
    # Gate: single owner. Project the deformed body onto world Y and use
    # bumper clearance. Open early even at rest, retain clearance on departure.
    cut(D,832,849,'Boom17P')
    D[824]=D[824].replace('-12153.0','-11700.0').replace('-12198.0','-11913.0').replace('-12883.0','-13150.0').replace('-12934.0','-13380.0')
    H[3044]=H[3044].replace('700.0','1450.0')
    cut(H,3046,3048,'beamTrip15',"""    (bind beamLeadR (@KismetMathLibrary.FClamp@ (* 0.62 (@KismetMathLibrary.Abs@ (* (@self.EngineSpeed@) beamFy15))) 0.0 500.0))
    (bind beamLimitR (+ beamLeadR (@KismetMathLibrary.SelectFloat@ 535.0 450.0 (> (@self.GateRise14@) 0.0))))
    (bind beamTrip15 (or (and beamLane15 (<= beamGap15 beamLimitR) (> (@KismetMathLibrary.Abs@ beamFy15) 0.41))
        (and (> (@self.GateRise14@) 0.0) (< (@KismetMathLibrary.Abs@ beamDX15) (+ 208.0 beamWidth15)) (<= beamGap15 18.0))))
    (if (and beamTrip15 (<= (@self.GateRise14@) 0.0))
        (@KismetSystemLibrary.PrintString@ "17R.Gate.BumperCm" false true)
        (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (@KismetMathLibrary.MakeVector@ beamGap15 beamDX15 beamDY15)) false true))""")
    H[3049]=H[3049].replace('1.94 -1.12','1.24 -1.03')
    for i,old,new in [(1910,'12296.35','11700.0'),(1912,'30cm','Far'),(1914,'12313.35','11913.0'),(1915,'0.77','1.05'),(1916,'13cm','Approach'),(1921,'12772.25','13150.0'),(1923,'18cm','Rear'),(1924,'12780.25','13380.0'),(1926,'26cm','Clear')]:H[i]=H[i].replace(old,new)
    # A shorter camera arm used to toggle the actor invisible, including in
    # scene captures. Sweep upwards from the safe endpoint in tight spaces.
    cut(H,5852,5860,'hideBody',""" (if (or (@self.TightCam@) (not (@self.VisibleBody@)))
    (set @self.TightCam@ false)
    (set @self.VisibleBody@ true)
    (@Actor.SetActorHiddenInGame@ (@self.Denis@) false))""")
    cut(D,488,488,'TightCam','       (@Actor.SetActorHiddenInGame@ (@self.HeroActor17@) false)')
    cut(D,522,522,'TightCam','       (bind needGloves17n (and kit17n (not locker17n)))')
    H[5706]+="""
        (if (and behind (!= (@self.AutoMode@) 9) (< (@KismetMathLibrary.VSizeXY@ (- shortArm pos)) 98.0))
           (bind squeezeR (@KismetMathLibrary.FClamp@ (/ (- 98.0 (@KismetMathLibrary.VSizeXY@ (- shortArm pos))) 59.0) 0.0 1.0))
           (bind easedR (* squeezeR (* squeezeR (- 3.0 (* 2.0 squeezeR)))))
           (bind highR (+ shortArm (@KismetMathLibrary.MakeVector@ 0.0 0.0 (* 139.0 easedR))))
           (bind (liftHitR liftBlockedR) (@KismetSystemLibrary.SphereTraceSingle@ :@Start@ shortArm :@End@ highR :@Radius@ 9.0 :@TraceChannel@ "TraceTypeQuery1" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
           (bind (liftOkR liftInR liftTR) (@GameplayStatics.BreakHitResult@ liftHitR))
           (bind liftedR (@KismetMathLibrary.VLerp@ shortArm highR (@KismetMathLibrary.SelectFloat@ (@KismetMathLibrary.FMax@ 0.0 (- liftTR 0.019)) 1.0 liftBlockedR)))
           (set @self.CameraPos@ liftedR)
           (if (< (@KismetMathLibrary.Vector_Distance@ liftedR neck) 57.0)
               (bind wingR (+ liftedR (* lateral 72.0)))
               (bind (sideHitR sideBlockedR) (@KismetSystemLibrary.SphereTraceSingle@ :@Start@ liftedR :@End@ wingR :@Radius@ 9.0 :@TraceChannel@ "TraceTypeQuery1" :@bTraceComplex@ false :@DrawDebugType@ "None" :@bIgnoreSelf@ true))
               (bind (sideOkR sideInR sideTR) (@GameplayStatics.BreakHitResult@ sideHitR))
               (set @self.CameraPos@ (@KismetMathLibrary.VLerp@ liftedR wingR (@KismetMathLibrary.SelectFloat@ (@KismetMathLibrary.FMax@ 0.0 (- sideTR 0.024)) 1.0 sideBlockedR))))
           (bind aimHighR (+ (- neck (0.0 0.0 32.0)) (* (@KismetMathLibrary.GetForwardVector@ (@KismetMathLibrary.MakeRotator@ 0.0 0.0 headYaw)) 29.0)))
           (set @self.CameraAim@ (@KismetMathLibrary.VLerp@ (@self.CameraAim@) aimHighR easedR)))""".replace('@',chr(96))
    for i in (257,7685):
        for preset,boost in [(1,'1.0'),(2,'1.22'),(3,'1.36')]:
            anchor='(@KismetSystemLibrary.PrintString@ "Video.Preset'+str(preset)+'"'
            anchor=anchor.replace('@',chr(96))
            assert H[i].count(anchor)==1
            H[i]=H[i].replace(anchor,('(@KismetSystemLibrary.ExecuteConsoleCommand@ "r.Streaming.Boost '+boost+'")').replace('@',chr(96))+anchor)
    # Only for offscreen, deterministic game-layer regression runs, using real gameplay actors.
    H[785]=r"""(if (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonDistrict17R")
  (set @self.AutoMode@ 9) (set @self.Photo@ true)
  (@KismetSystemLibrary.Delay@ 1.03)
  (@Actor.K2_SetActorLocationAndRotation@ actor (1817.4 289.0 166.0) (struct :@Yaw@ -90.0) false true)
  (@Controller.SetControlRotation@ pad (struct :@Yaw@ -90.0 :@Pitch@ 0.0))
  (set @self.Goal@ (1817.4 374.0 187.0)) (set @self.LeavePoint@ (1817.4 168.0 184.0)) (set @self.TestTimer@ 77.0)
  (@KismetSystemLibrary.Delay@ 0.75) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (set @self.TriggerUse@ true) (@KismetSystemLibrary.Delay@ 1.42)
  (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (@Actor.K2_SetActorLocationAndRotation@ actor (353.0 550.0 96.0) (struct :@Yaw@ 53.0) false true)
  (set @self.Goal@ (159.0 503.0 181.0)) (set @self.LeavePoint@ (519.0 826.0 128.0)) (set @self.TestTimer@ 69.0)
  (@KismetSystemLibrary.Delay@ 0.97) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (@Actor.K2_SetActorLocationAndRotation@ actor (-1740.0 -15247.0 98.0) (struct :@Yaw@ 0.0) false true)
  (set @self.Goal@ (-1707.0 -15461.0 164.0)) (set @self.LeavePoint@ (-1423.0 -15454.0 125.0)) (set @self.TestTimer@ 72.0)
  (@KismetSystemLibrary.Delay@ 1.08) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (@Actor.K2_SetActorLocationAndRotation@ actor (-2565.0 13155.0 96.0) (struct :@Yaw@ 180.0) false true)
  (@Actor.K2_SetActorLocationAndRotation@ (@self.Saloon@) (-3380.0 12770.0 -0.2) (struct :@Yaw@ 180.0) false true)
  (set @self.Goal@ (-2330.0 12960.0 163.0)) (set @self.LeavePoint@ (-2877.0 12770.0 94.0)) (set @self.TestTimer@ 76.0)
  (set @self.Lamps14@ 0) (@KismetSystemLibrary.Delay@ 1.05) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (set @self.Lamps14@ 1) (@KismetSystemLibrary.Delay@ 0.62) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (set @self.Lamps14@ 2) (@KismetSystemLibrary.Delay@ 0.62) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (set @self.Goal@ (-3267.0 13045.0 179.0)) (set @self.LeavePoint@ (-2884.0 12770.0 99.0))
  (@KismetSystemLibrary.Delay@ 0.58) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (@KismetSystemLibrary.PrintString@ "17R.District.End" false true)
  (@KismetSystemLibrary.Delay@ 0.5) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Quit"))
""".replace('@',chr(96))+H[785]
    h,d=['\n'.join(lines)+'\n' for lines in (H,D)]
    return h,d
def names(h,d):
    def ivan(s):
        s=s.replace('MI_Denis17N','MI_Ivan17R').replace('Denis','Ivan').replace('Денис','Иван').replace('ДЕНИС','ИВАН')
        assert not re.search('denis|денис|Viktor|Antonovka|яблок|MH17.NPC',s,re.I),[l[:96] for l in s.splitlines() if re.search('denis|денис|Viktor|Antonovka|яблок|MH17.NPC',l,re.I)]
        return s
    return ivan(h),ivan(d)
