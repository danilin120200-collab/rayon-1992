"""Version 0.17: typed MH bridge, calibrated Epic cycles and a live neighbour."""
def apply17():
 import importlib, re,sys
 import npc17
 importlib.reload(npc17)
 logic=E.load_asset("/Game/Logic/BP_BlockHUD")
 hud17=new_bp('BP_YardDriver17',u.Actor)
 source=(src/'Block16.dsl').read_text('utf-8-sig')
 path='/Game/Motion17/'
 u.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous(['/Game/Motion17'],force_rescan=True)
 def available(n):return E.does_asset_exist(path+'A17_'+n)
 def field(key,cls):
    if key not in map(str,B.list_member_variable_names(hud17)):
        assert B.add_member_variable(hud17,key,B.get_object_reference_type(cls)),key
 field('HeroActor17',u.Actor)
 field('HeroMesh17',u.SkeletalMeshComponent)
 field('HeroFace17',u.SkeletalMeshComponent)
 for k in ('HeroRate17','StairUntil17','TurnUntil17','StartYaw17','TargetYaw17','Aim17'):var(hud17,k,'double')
 for k in ('HeroState17','Goal17','Stair17','Turn17'):var(hud17,k,'int')
 var(hud17,'HeroValid17','bool')
 npc17.install_fields(hud17,var)
 var(hud17,'GroundLast17','double')
 var(hud17,'Standby17','bool')
 var(hud17,'Reel17','bool')
 var(hud17,'ReelStart17','double')
 var(hud17,'ReelPhase17','int')
 B.compile_blueprint(hud17)
 doc=npc17.inject(source,greet_asset=npc17.GREET if available('Greet') else None,take_asset=npc17.TAKE if available('Take') else None)
 def edit(needle,before):
    nonlocal doc
    mark=npc17._dsl(needle)
    assert doc.count(mark)==1,(needle,doc.count(mark))
    doc=doc.replace(mark,npc17._dsl(before)+'\n'+mark)
 edit('(if (K.ParseParam (K.GetCommandLine) "RayonTrack16")','''
 (if (K.ParseParam (K.GetCommandLine) "RayonTurn17")
     (set !Photo true) (set !AutoMode 9)
     (K.Delay 1.25)
     (A.K2_SetActorLocationAndRotation actor (-2480.0 -486.0 95.0) (struct :~Yaw~ 90.0) false true)
     (~Controller.SetControlRotation~ pad (struct :~Yaw~ 90.0 :~Pitch~ -5.0))
     (set !HeadingSet true) (set !MoveYaw 90.0) (set !PelvisYaw 90.0)
     (set !AutoMode 317) (K.Delay 0.67) (set !Recording true)
     (K.Delay 0.48) (~Controller.SetControlRotation~ pad (struct :~Yaw~ 180.0 :~Pitch~ -5.0))
     (K.Delay 1.74) (~Controller.SetControlRotation~ pad (struct :~Yaw~ 90.0 :~Pitch~ -5.0))
     (K.Delay 1.62) (set !Recording false)
     (K.PrintString "Test17.Pivot" false true) (K.ExecuteConsoleCommand "quit"))
 ''')
 edit('(set !Ready true)','''
 (bind hero17list (G.GetAllActorsWithTag "MH17.Hero"))
 (if (== (KismetArrayLibrary.Array_Length hero17list) 1)
   (set !HeroActor17 (KismetArrayLibrary.Array_Get hero17list 0))
   (bind (hero17cast hero17ok) (cast ~/Game/Logic/BP_MH17~ @HeroActor17 :!pure true))
   (if hero17ok
     (set !HeroMesh17 (~/Game/Logic/BP_MH17.Body17~ hero17cast))
     (set !HeroFace17 (~/Game/Logic/BP_MH17.Face17~ hero17cast))
     (set !HeroValid17 (and (K.IsValid @HeroMesh17) (K.IsValid @HeroFace17)))
     (if @HeroValid17
        (A.SetActorHiddenInGame @Denis true)
        (K.PrintString "Hero17.Bound.Victor" false true))))
 ''')
 # Input blend space uses stride speed units, avoiding blending a slowly
 # advancing actor towards standing. Incline correction is held over each riser.
 motion='''
    (if @HeroValid17
       (A.SetActorHiddenInGame @Denis true)
       (A.SetActorHiddenInGame @HeroActor17 (and (not @Cabin) @TightCam (not @Reel17)))
       (bind velocity17 (M.VSizeXY (A.GetVelocity pawn)))
       (bind speed17 (M.SelectFloat @Pace16 0.0 (== @UseMode 0)))
       (bind directionSum17 (M.FMax 0.02 (+ (M.Abs @Forward16) (M.Abs @Strafe16))))
       (bind lateral17 (/ (M.Abs @Strafe16) directionSum17))
       (bind walkRate17 (M.Lerp (M.SelectFloat 165.0 156.5 (>= @Forward16 0.0)) 180.0 lateral17))
       (bind runRate17 (M.Lerp (M.SelectFloat 500.0 316.0 (>= @Forward16 0.0)) (M.SelectFloat 358.0 324.0 (< @Strafe16 0.0)) lateral17))
       (bind sprint17 (M.FClamp (/ (- speed17 walkRate17) (M.FMax 90.0 (- runRate17 walkRate17))) 0.0 1.0))
       (bind space17 (/ (+ (M.FClamp (/ speed17 86.0) 0.0 1.0) sprint17) directionSum17))
       (bind forward17 (* @Forward16 space17))
       (bind strafe17 (* @Strafe16 space17))
       (bind feet17 (- pos (M.MakeVector 0.0 0.0 (- half134 0.9))))
       (bind ordinary17 (== @UseMode 0))
       (bind seated17 (> @SitRatio 0.58))
       (bind driving17 (or (== @UseMode 3) (and seated17 (or (== @UseMode 2) (== @UseMode 4)))))
       (bind home17 (M.SelectVector feet17 (- @BodyPos (M.MakeVector 0.0 0.0 (M.SelectFloat 55.0 96.08 seated17))) ordinary17))
       (bind heading17 (M.SelectFloat @MoveYaw @PelvisYaw ordinary17))
       (if (and riser16 ground16)
           (set !StairUntil17 (+ now 0.29))
           (set !Stair17 (M.SelectInt 2 3 (> dz16 0.0))))
       (set !Goal17 1)
       (set !HeroRate17 (M.SelectFloat (M.FClamp (/ speed17 (M.Lerp walkRate17 runRate17 sprint17)) 0.56 1.38) 1.0 (> speed17 40.0)))
 '''
 states=[(1,'BS_Sample17',True)]
 def rule(index,clip,cond,rate='1.0',loop=True):
    nonlocal motion
    if not available(clip):return
    states.append((index,'A17_'+clip,loop))
    motion+=f'       (if {cond} (set !Goal17 {index}) (set !HeroRate17 {rate}))\n'
 for i,n in [(2,'StairsUp'),(3,'StairsDown')]:
    rule(i,n,f'(and ordinary17 (< now @StairUntil17) (== @Stair17 {i}) (> speed17 20.0))','(M.FClamp (/ speed17 60.0) 0.8 2.45)')
 rule(4,'Crouch','(and ordinary17 folded134)')
 rule(5,'CrouchWalk','(and ordinary17 folded134 (> speed17 18.0))','(M.FClamp (/ speed17 72.0) 0.7 1.48)')
 rule(6,'Jump','(and ordinary17 (> @JumpT 0.35))',loop=False)
 rule(13,'Fall','(and ordinary17 (> @JumpT 0.35) (< dz16 -1.5))',loop=False)
 rule(7,'Bench','(and seated17 (not driving17))')
 rule(8,'Driver','driving17')
 rule(9,'Box','@Practice')
 rule(10,'Take','(and (== @ReachKey 7) (> @ReachT 0.05))',loop=False)
 if available('Gasp_TurnL') and available('Gasp_TurnR'):
    motion+='''
       (if (and ordinary17 (< speed17 8.0) (or (== @AutoMode 0) @Reel17) (not folded134) (>= now @TurnUntil17) (< @ReachT 0.01))
         (bind pivotDelta17 (M.NormalizeAxis (- headYaw @MoveYaw)))
         (if (> (M.Abs pivotDelta17) 67.0)
            (set !StartYaw17 @MoveYaw)
            (set !TurnUntil17 (+ now 1.18))
            (set !Turn17 (M.SelectInt 11 12 (< pivotDelta17 0.0)))
            (set !TargetYaw17 (+ @MoveYaw (M.SelectFloat -90.0 90.0 (< pivotDelta17 0.0))))))
       (if (or (> speed17 20.0) (not ordinary17)) (set !TurnUntil17 0.0))
       (if (< now @TurnUntil17)
          (bind turnT17 (M.FClamp (- 1.0 (/ (- @TurnUntil17 now) 1.18)) 0.0 1.0))
          (set !MoveYaw (M.Lerp @StartYaw17 @TargetYaw17 (* turnT17 turnT17 (- 3.0 (* 2.0 turnT17)))))
          (set !Goal17 @Turn17) (set !HeroRate17 1.694915))
 '''
    states += [(11,'A17_Gasp_TurnL',False),(12,'A17_Gasp_TurnR',False)]
 motion+='''
       (A.K2_SetActorLocationAndRotation @HeroActor17 home17 (M.MakeRotator 0.0 0.0 (- heading17 90.0)) false true)
       (if (!= @Goal17 @HeroState17)
           (set !HeroState17 @Goal17)
 '''
 for code,a,loop in states:
    motion+=f'           (if (== @HeroState17 {code}) (S.PlayAnimation @HeroMesh17 "{path}{a}.{a}" {str(loop).lower()}) (K.PrintString "Hero17.Anim.{a}" false true))\n'
 motion+='''
       )
       (if (== @HeroState17 1)
          (bind (driver17 driverOk17) (cast ~AnimSingleNodeInstance~ (S.GetAnimInstance @HeroMesh17) :!pure true))
          (if driverOk17
              (~AnimSingleNodeInstance.SetBlendSpacePosition~ driver17 (M.MakeVector forward17 strafe17 0.0))))
       (S.SetPlayRate @HeroMesh17 @HeroRate17))
 '''

 # Small post-update actor consumes the live gameplay state, preserving the original
 # level's input, collision, saves and gameplay systems without editing the HUD.
 d=npc17._dsl
 initial=doc[doc.index('(bind neighborList17'):doc.index(d('(set !Ready true)'))]
 surround=doc[doc.index(d('(bind peerOrigin (A.K2_GetActorLocation @Viktor))')):doc.index('(bind nearBuyer')]
 body=d("""
 (event ~self.ReceiveTick~ (params (DeltaSeconds :type "Float (single-precision)"))
   (bind pc17 (G.GetPlayerController 0))
   (bind pawn (G.GetPlayerCharacter 0))
   (bind (session works) (cast ~/Game/Logic/BP_BlockHUD~ (~PlayerController.GetHUD~ pc17) :!pure true))
   (if (and works (K.IsValid pawn))
    (if (and @Ready (K.IsValid @Denis) (K.IsValid @Viktor))
     (bind pos (A.K2_GetActorLocation pawn))
     (bind (xx yy zz) (M.BreakVector pos))
     (bind dt (M.FMin DeltaSeconds 0.065))
     (bind now (G.GetTimeSeconds))
     (bind (r17 p17 headYaw) (M.BreakRotator (~Controller.GetControlRotation~ pc17)))
     (bind half134 (~CapsuleComponent.GetScaledCapsuleHalfHeight~ (~Character.CapsuleComponent~ pawn)))
     (bind folded134 (< half134 75.0))
     (bind dz16 (- (- zz half134) @GroundLast17))
     (bind ground16 (~NavMovementComponent.IsMovingOnGround~ (~Character.CharacterMovement~ pawn)))
     (bind riser16 (and (> @Pace16 14.0) (> (M.Abs dz16) 1.43) (< (M.Abs dz16) 24.7)))
     (if (not @Standby17)
       (set !Standby17 true)
 """)+initial+d("""
       (set !Reel17 (K.ParseParam (K.GetCommandLine) "RayonProof17"))
       (set !ReelStart17 now)
       (K.PrintString "Motion17.Initialized" false true))
 """)+d(motion)+surround+d("""
     (if (and @NeighborActive17 (< neighborRange17 118.0) (== @UseMode 0)
          (~PlayerController.WasInputKeyJustPressed~ pc17 @BindE134))
       (set !NeighborTalk17 (+ now 2.5))
       (S.PlayAnimation @NeighborBody17 "/Game/Motion17/A17_Greet.A17_Greet" false)
       (set !NeighborWaving17 true)
       (K.PrintString "NPC17.Viktor.Talk" false true))
     (if @Reel17
        (bind footage17 (- now @ReelStart17))
        (bind cam17 (A.GetComponentByClass :~self~ @Follow :~ComponentClass~ "/Script/Engine.CameraComponent"))
        (if (and (== @ReelPhase17 0) (> footage17 0.6))
           (set !Photo true) (set !AutoMode 9)
           (set !MoveYaw -34.0) (set !PelvisYaw -34.0) (set !HeadingSet true)
           (A.K2_SetActorLocationAndRotation pawn (197.0 742.0 96.0) (struct :~Yaw~ -34.0) false true)
           (~Controller.SetControlRotation~ pc17 (struct :~Yaw~ -34.0))
           (set !ReelPhase17 1))
        (if (and (> footage17 5.7) (== @ReelPhase17 1))
           (~Controller.SetControlRotation~ pc17 (struct :~Yaw~ 56.0))
           (set !ReelPhase17 2))
        (if (and (> footage17 7.4) (== @ReelPhase17 2))
           (~Controller.SetControlRotation~ pc17 (struct :~Yaw~ -34.0))
           (set !ReelPhase17 3)
           (set !NeighborGreeted17 false)
           (set !NeighborCool17 0.0))
        (if (and (> footage17 9.0) (== @ReelPhase17 3))
           (set !ReelPhase17 4))
        (if (and (== @ReelPhase17 4) (< footage17 9.91) (< xx 270.0))
           (~Pawn.AddMovementInput~ :~self~ pawn :~WorldDirection~ (0.829 -0.559 0.0) :~ScaleValue~ 1.0))
        (if (and (== @ReelPhase17 4) (or (> footage17 9.91) (>= xx 270.0)))
           (set !ReelPhase17 5)
           (K.PrintString "Proof17.Brake" false true))
        (if (> footage17 1.15)
           (bind reelCamera17 (M.SelectVector (272.0 710.0 176.0) (M.SelectVector (455.0 785.0 116.0) (M.SelectVector (121.0 467.0 141.0) (172.0 538.0 153.0) (< footage17 9.0)) (< footage17 5.3)) (< footage17 3.4)))
           (bind reelAim17 (M.SelectVector (197.0 742.0 175.5) (M.SelectVector (197.0 742.0 98.0) (M.SelectVector (231.0 699.0 114.0) (330.0 655.0 148.0) (< footage17 9.0)) (< footage17 5.3)) (< footage17 3.4)))
           (set !TestTimer (M.SelectFloat 48.0 (M.SelectFloat 77.0 57.0 (< footage17 9.0)) (< footage17 3.4)))
           (set !Goal reelCamera17) (set !LeavePoint reelAim17)
           (~CameraComponent.SetFieldOfView~ cam17 @TestTimer)
           (A.K2_SetActorLocationAndRotation @Follow reelCamera17 (M.FindLookAtRotation reelCamera17 reelAim17) false true)
           (K.ExecuteConsoleCommand "Shot"))
        (if (> footage17 11.25) (K.PrintString "Proof17.End" false true) (K.ExecuteConsoleCommand "quit")))
     (set !GroundLast17 (- zz half134))
     (if (and @HeroValid17 (> @Pace16 14.0) (< now 14.0) @Photo)
        (K.PrintString "Motion17.Feet" false true)
        (K.PrintString (~KismetStringLibrary.Conv_VectorToString~ (C.GetSocketLocation @HeroMesh17 "foot_l")) false true)
        (K.PrintString (~KismetStringLibrary.Conv_VectorToString~ (C.GetSocketLocation @HeroMesh17 "foot_r")) false true)
        (K.PrintString "Motion17.Sample" false true)
        (K.PrintString (~KismetStringLibrary.Conv_VectorToString~ (M.MakeVector now (- zz half134) @Pace16)) false true)
        (K.PrintString (~KismetStringLibrary.Conv_VectorToString~ pos) false true))
     )))
 """)
 local=set(map(str,B.list_member_variable_names(hud17)))|{'ReceiveTick','ReceiveBeginPlay'}
 props=set(map(str,B.list_member_variable_names(logic)))
 def rw(m):
    key=m[1]
    if key in local:return m[0]
    assert key in props,key
    return chr(96)+'/Game/Logic/BP_BlockHUD.'+key+chr(96)+' session'
 body=re.sub(chr(96)+r'self\.(\w+)'+chr(96),rw,body)
 print('Driver refs',len(body),body.count('(')-body.count(')'),re.findall('self\\.(\\w+)',body)[:6])
 assert body.count('(')==body.count(')')
 (scratch/'actor17.dsl').write_text(body,'utf8')
 response=str(D.call_method('Write',(hud17.get_path_name(),body,'EventGraph')))
 (scratch/'answerActor17.txt').write_text(response,'utf8')
 print('DSL',len(response),response[:205],response[-630:])
 if 'error' in response.lower() and 'diagnostic' in response.lower():raise ValueError('Check answerActor17')
 B.compile_blueprint(hud17)
 canon=D.call_method('Read',(hud17.get_path_name(),'EventGraph',False)).dsl
 (scratch/'canonicalActor17.dsl').write_text(canon,'utf8')
 for tok in ('SetBlendSpacePosition','Hero17.Bound.Victor','NPC17.Viktor.Bound','NeighborActor17','BP_MH17','A17_Idle','/Game/Motion17/BS_Sample17','A17_Gasp_TurnL','A17_Driver','A17_StairsUp'):
    assert tok in canon,tok
 print('Ready to check for errors before saving Driver',len(canon))
apply17()
