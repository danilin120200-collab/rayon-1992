"""17Q. Measured hand tracks & two directions of balcony travel. No new input actions."""
import runpy
from pathlib import Path
emit=runpy.run_path(str(Path(__file__).parent.parent/'yard17p/patch.py'))['emit']
def test_route(meter):
    mode='Meter17Q' if meter else 'Reach17Q'
    def shot(seconds):
        s='(K.Delay %.3f)'%seconds
        if not meter:s+=' (K.ExecuteConsoleCommand "Shot")'
        return s
    def series(*values):
        return '\n'.join(shot(v) for v in values)
    return emit(f"""(if (K.ParseParam (K.GetCommandLine) "Rayon{mode}")
        (set :=AutoMode 9) (set :=Photo true)
        (K.Delay 1.14)
        (A.K2_SetActorLocationAndRotation #Saloon (1307.0 423.0 -0.2) (struct :@Yaw@ 90.0) false true)
        (A.K2_SetActorLocationAndRotation actor (1309.0 423.0 248.0) (struct :@Yaw@ 47.0) false true)
        (@Controller.SetControlRotation@ pad (struct :@Yaw@ 47.0 :@Pitch@ 0.0))
        (set :=MoveYaw 47.0) (set :=HeadingSet true)
        (set :=Goal (964.0 300.0 401.0)) (set :=LeavePoint (1326.0 491.0 396.0)) (set :=TestTimer 61.0)
        {'(K.ExecuteConsoleCommand "csvprofile start")' if meter else ''}
        {shot(.82)}
        (K.PrintString "17Q.Side.Start" false true)
        (set :=JumpCheck true)
        {series(.41,.34,.33,.31,.43,.42)}
        (K.PrintString "17Q.Deck" false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (A.K2_GetActorLocation actor)) false true)
        (@Controller.SetControlRotation@ pad (struct :@Yaw@ 180.0 :@Pitch@ 0.0))
        (set :=MoveYaw 180.0) (set :=HeadingSet true)
        (set :=Goal (1015.0 318.0 496.0)) (set :=LeavePoint (1284.0 565.0 417.0))
        {shot(.31)}
        (set :=JumpCheck true)
        {series(.30,.23,.22,.21,.23,.25)}
        (set :=Goal (811.0 276.0 314.0)) (set :=LeavePoint (1195.0 569.0 242.0))
        {series(.26,.26,.54)}
        (K.PrintString "17Q.Street" false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (A.K2_GetActorLocation actor)) false true)
        {'' if meter else '(A.K2_SetActorLocationAndRotation actor (1347.0 -936.0 453.4) (struct :@Yaw@ 0.0) false true) (set :=Goal (1000.0 -1032.0 539.0)) (set :=LeavePoint (1368.0 -936.0 487.0))'+shot(.99)+' (set :=Goal (1178.0 -1166.0 535.0))'+shot(.54)}
        (K.PrintString "17Q.{mode}.End" false true)
         {'(K.Delay 0.15) (K.ExecuteConsoleCommand "csvprofile stop")' if meter else ''}
        (K.Delay 0.72) (K.ExecuteConsoleCommand "Quit"))""")
def ease(a,b):
    f=f'(M.FClamp (* (- vPhase {a:.5f}) {1/(b-a):.7f}) 0.0 1.0)'
    return f'(* {f} {f} (- 3.0 (* 2.0 {f})))'
def apply(h,d):
    assert '17Q.Side.Start' not in h
    x=h.splitlines()
    y=d.splitlines()
    assert 'RayonBalcony134' in x[1544] and 'bind vTime' in x[4150] and 'arcH' in x[4179]
    x[1544]=test_route(False)+'\n'+test_route(True)+'\n'+x[1544]
    x[4150]=emit('    (bind vTime (M.SelectFloat 1.31 (M.SelectFloat (M.SelectFloat 2.17 (M.SelectFloat 1.77 1.12 vHigh) tallGuard133) vaultSeconds133 #Balcony133) #BalconyDrop133))')
    x[4162]=emit(f'    (bind fold134 (M.VLerp grab134 clear134 {ease(.572,.782)}))')
    x[4163]=emit(f'    (bind land134 (M.VLerp fold134 #VaultEnd {ease(.704,.966)}))')
    x[4173]=emit(f'    (bind vLead (M.Lerp vPull (+ rimZ 89.0) {ease(.565,.735)}))')
    x[4175]=emit('    (bind fall135 (M.FClamp (* (- vPhase 0.722) 3.597122) 0.0 1.0))')
    x[4179]=emit(f"""
    (if #BalconyDrop133
        (bind toBarQ (M.VLerp #VaultFrom (- (- #VaultEdge (* normal134 32.0)) (0.0 0.0 12.0)) {ease(0,.195)}))
        (bind braceQ (M.VLerp toBarQ (+ (- #VaultEdge (* normal134 6.0)) (0.0 0.0 46.0)) {ease(.205,.501)}))
        (bind passQ (M.VLerp braceQ (+ (+ #VaultEdge (* normal134 32.0)) (0.0 0.0 72.0)) {ease(.501,.68)}))
        (bind gravQ (M.FClamp (* (- vPhase 0.68) 3.125) 0.0 1.0))
        (bind (goXQ goYQ goZQ) (M.BreakVector (M.VLerp passQ #VaultEnd {ease(.607,1.)})))
        (bind (_, __ baseZQ) (M.BreakVector passQ))
        (A.K2_SetActorLocation pawn (M.MakeVector goXQ goYQ (M.Lerp baseZQ dropZ (* gravQ gravQ))) false true)
        (else (A.K2_SetActorLocation pawn (M.MakeVector arcX arcY arcH) false true)))""".replace('(_ __ baseZQ)','(baseXQ baseYQ baseZQ)'))
    assert 'bind now' in y[10] and 'A17_ClimbC' in y[1123]
    y[10]+='\n'+emit("""     (if (and (> DeltaSeconds 0.05) (> now 0.6))
        (K.PrintString "17Q.SlowFrame.Ms.Mode.State" false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ (M.MakeVector (* DeltaSeconds 1000.0) $UseMode #HeroState17)) false true)
        (K.PrintString (@KismetStringLibrary.Conv_VectorToString@ pos) false true))""")
    y[1050]+='\n'+emit("""       (if (and vault17 $BalconyDrop133)
          (set :=Goal17 52) (set :=GripUntilP 0.0) (set :=GripAfterP (+ now 0.45)))""")
    y[1089]=emit("""       (bind leavingQ (and vault17 $BalconyDrop133))
       (bind clingP (and vault17 (or leavingQ (> $VaultHeight 165.0)) (> $VaultT 0.109) (< $VaultT (M.SelectFloat 0.51 0.652 leavingQ))))""")
    y[1090]=emit("""       (bind weightP (M.FClamp (M.FMin (* (- $VaultT 0.109) 9.0) (* (- (M.SelectFloat 0.51 0.652 leavingQ) $VaultT) 9.3)) 0.0 1.0))""")
    y[1095]=y[1095].replace('/ 19.0','/ 23.0')
    y[1101]=y[1101].replace('17P.Grip','17Q.Grip')
    y[1123]=y[1123].replace('A17_ClimbC','A17_ClimbQ')+'\n'+y[1123].replace('A17_ClimbC','A17_DismountQ').replace(' 21)',' 52)')
    y[1190]=emit('       (if (or (== #HeroState17 21) (== #HeroState17 52)) (@SkeletalMeshComponent.SetPosition@ #HeroMesh17 (* 2.0 $VaultT) false))')
    return '\n'.join(x)+'\n','\n'.join(y)+'\n'
