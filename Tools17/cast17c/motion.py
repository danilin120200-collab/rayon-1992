"""Post-HUD contact-preserving motion pass for gym, plant and service station.
Use extend(body, npc17._dsl, hud17, B, u) before the HUD field redirection.
The activity envelopes derive from the current elbow angle and machine feed,
so the original state machine stays authoritative during sparring and cuts.
"""

def gym():
    s='''(if (and (> yy 11000.0) (< yy 14380.0) (< xx -50.0) (> xx -3230.0))
'''
    # Base X and Y frames match the original two-link elbow solver. Reconstruct
    # zero twist first, even on frames that the background solve skips.
    for index,(actor,side,turn) in enumerate([
            ('Boris09',-1,39.),('Oleg09',1,32.),('Sasha09',-1,46.),('Misha11',1,36.),
            ('FloorGleb',-1,35.),('FloorIgor',1,40.),('FloorPetr',0,16.)]):
        for arm,sign in [('L',-1),('R',1)]:
            k='c17Box'+str(index)+arm
            upper='@'+actor+'Upper'+arm
            glove='@'+actor+'Guard'+arm
            s+=f'''
 (if (and (K.IsValid {upper}) (K.IsValid {glove}))
   (bind {k}Dir (M.GetForwardVector (A.K2_GetActorRotation {glove})))
'''
            if side:
                s+=f'''   (bind {k}Axis (M.GetForwardVector (A.K2_GetActorRotation {upper})))
   (bind {k}Load (M.FClamp (* 1.14 (+ 0.19 (M.Dot_VectorVector {k}Axis {k}Dir))) 0.0 1.0))
   (bind {k}Roll (* {turn*sign:.1f} {k}Load {k}Load (- 3.0 (* 2.0 {k}Load))))
   (A.K2_SetActorRotation {glove} (M.ComposeRotators (M.MakeRotator {k}Roll 0.0 0.0)
         (M.MakeRotFromXY {k}Dir ({float(side):.1f} 0.0 0.0))) true))
'''
            else:
                # Palm supination follows the actual curl. Keep the elbow and
                # dumbbell centre on the line solved by the underlying actor.
                s+=f'''   (bind ({k}R {k}P {k}Y) (M.BreakRotator (A.K2_GetActorRotation {glove})))
   (A.K2_SetActorRotation {glove} (M.MakeRotator
      (* {turn*sign:.1f} (M.FClamp (+ 0.50 (* 0.61 (M.Dot_VectorVector {k}Dir (0.0 0.0 1.0)))) 0.0 1.0)) {k}P {k}Y) true))
'''
    return s+')\n'

def workshop():
    s='''(if (and (< yy -12300.0) (> yy -16680.0) (> xx -5400.0) (< xx -200.0))
'''
    for i,(rate,neutralL,strokeL,neutralR,strokeR) in enumerate([
            (37.169,-12.,25.,1.,10.),(32.396,7.,13.,-8.,22.),
            (20.482,-1.,39.,-17.,10.),(43.056,-20.,14.,7.,32.)]):
        k=f'c17Lathe{i}'
        s+=f'''
  (if (and (K.IsValid @Gaze14_{i}) (K.IsValid @Crank15{i}L) (K.IsValid @Crank15{i}R))
     (bind {k}Duty (M.FClamp (+ 0.7 (* 0.92 (M.DegSin (+ (* (+ now 0.13) {rate:.3f}) {87.*i:.1f})))) 0.0 1.0))
'''
        # Up to 3 degrees' wrist roll about the local forearm axis.
        # At a 16 mm contact radius this displaces a finger by <=0.84 mm.
        for hand,mid,stroke,sgn in [('L',neutralL,strokeL,-1),('R',neutralR,strokeR,1)]:
            glove=f'@Elbow15{i}L' if hand=='L' else f'@Hand14_{i}'
            t=k+hand
            s+=f'''
     (bind ({t}Roll {t}Pitch {t}Yaw) (M.BreakRotator (A.K2_GetActorRotation @Crank15{i}{hand})))
     (bind {t}Feed (M.FClamp (/ (- {t}Pitch {mid:.1f}) {stroke:.1f}) -1.0 1.0))
     (if (K.IsValid {glove})
         (bind ({t}A {t}B {t}C) (M.BreakRotator (A.K2_GetActorRotation {glove})))
         (A.K2_SetActorRotation {glove} (M.MakeRotator (* {float(sgn*3):.1f} {t}Feed) {t}B {t}C) true))
'''
        # During the feed the operator follows the active hand. On inspection
        # his gaze returns to the centreline. Nodding follows actual travel.
        left=f'{k}Duty' if i%2==0 else f'(- 1.0 {k}Duty)'
        s+=f'''
     (bind {k}Shift (M.Lerp 1.0 -1.0 {left}))
     (bind {k}Pressure (+ {k}LFeed {k}RFeed))
     (A.K2_SetActorRotation @Gaze14_{i} (M.MakeRotator (* -1.65 {k}Shift)
        (+ {-16.+i*1.8:.2f} (* -4.5 {k}Pressure) (* 1.75 (M.DegSin (* now {61.+7.*i:.1f}))))
        (+ -90.0 (* 12.5 {k}Shift))) true))
'''
    return s+')\n'

def extend(body,d,hud17=None,B=None,u=None):
    if 'c17Lathe0Duty' in body:raise ValueError('cast17c motion already installed')
    extra=gym()+workshop()
    if hud17 is not None:
        key='CashierHead17C'
        if key not in set(map(str,B.list_member_variable_names(hud17))):
            assert B.add_member_variable(hud17,key,B.get_object_reference_type(u.Actor)),key
            B.compile_blueprint(hud17)
        mark=d('(set !Standby17 true)')
        assert body.count(mark)==1
        body=body.replace(mark,mark+d('''
       (bind c17Post (G.GetAllActorsWithTag "CashierNina17C"))
       (if (== (KismetArrayLibrary.Array_Length c17Post) 1)
          (set !CashierHead17C (KismetArrayLibrary.Array_Get c17Post 0))
          (K.PrintString "NPC17C.Nina.Ready" false true))
'''))
        extra+='''
 (if (and (> yy 22900.0) (< yy 25200.0) (< xx -3640.0) (K.IsValid @CashierHead17C))
    (bind c17Counter (A.K2_GetActorLocation @CashierHead17C))
    (bind c17Visitor (and (> xx -5380.0) (< (M.Vector_Distance c17Counter pos) 385.0)))
    (bind (c17NR c17NP c17NY) (M.BreakRotator (M.FindLookAtRotation c17Counter (+ pos (0.0 0.0 65.0)))))
    (bind c17TargetY (M.SelectFloat (M.FClamp c17NY -28.0 28.0) (+ 7.6 (* 5.3 (M.DegSin (* 37.0 now)))) c17Visitor))
    (bind c17TargetP (M.SelectFloat (M.FClamp c17NP -14.0 6.0) (+ -8.0 (* 4.7 (M.DegSin (* 52.0 now)))) c17Visitor))
    (bind (c17AR c17AP c17AY) (M.BreakRotator (A.K2_GetActorRotation @CashierHead17C)))
    (A.K2_SetActorRotation @CashierHead17C (M.MakeRotator (* 1.1 (M.DegSin (* 70.0 now))) (M.FInterpTo c17AP c17TargetP dt 4.2) (M.FInterpTo c17AY c17TargetY dt 5.4)) true))
'''
    mark=d('(set !GroundLast17 (- zz half134))')
    assert body.count(mark)==1,(mark,body.count(mark))
    result=body.replace(mark,d(extra)+mark)
    assert result.count('(')==result.count(')')
    return result
