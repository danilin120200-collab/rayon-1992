"""QA only. Runtime geometry and physical collision are serialized by editor.run()."""
def apply(h,d):
    # Use an otherwise unused step of the existing 17P QA state only in this test case.
    # No dependencies on game timers outside the command-line camera route.
    at='(set @self.FilmVector17P@'.replace('@',chr(96))
    head='(if (@self.FilmVector17P@)'.replace('@',chr(96))
    assert d.count(at)==1 and d.count(head)==1
    assert 'RayonDepot17Q' not in d
    arg='(if (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonDepot17Q") (set @self.StepP@ 29))\n '.replace('@',chr(96))
    d=d.replace(at,arg+at)
    # Pose and focus in UE centimetres. Walk towards the tray with actual world input
    # after the final camera cut; no teleportation once the collision test starts.
    gate=(-3677,-12475,96)
    shop=(-1722,-15084,98)
    pump=(-5110,24142,96)
    shots=[
        (1.93,(-3808,-12468,165),(-3936,-12493,132),gate),
        (3.17,(-3886,-12547,141),(-3920,-12542,114),gate),
        (4.39,(-3881,-12487,148),(-3922,-12479,110),gate),
        (5.47,(-4013,-12557,171),(-4129,-12569,167),gate),
        (6.59,(-1608,-15424,164),(-1370,-15454,133),shop),
        (7.77,(-1521,-15506,154),(-1410,-15542,119),shop),
        (8.96,(-1529,-15001,148),(-1355,-14969,150),shop),
        (10.13,(-1562,-14345,163),(-1384,-14414,128),shop),
        (11.32,(-5189,24172,166),(-5415,24127,155),pump),
        (12.52,(-5419,24059,157),(-5553,24041,159),pump),
        (13.58,(-5400,24297,178),(-5624,24254,170),pump),
        (15.64,(-5167,23935,154),(-5265,24138,118),pump)]
    def val(n):
        expr=''
        for end,*coords in reversed(shots):
            p='('+' '.join(f'{a:.1f}' for a in coords[n])+')'
            expr=p if not expr else f'(@KismetMathLibrary.SelectVector@ {p} {expr} (< clockDepot17Q {end}))'
        return expr
    q=f"""
 (if (== (@self.StepP@) 29)
    (bind clockDepot17Q (- now (@self.TimeFilmF@)))
    (set @/Game/Logic/BP_BlockHUD.AutoMode@ session 9)
    (set @/Game/Logic/BP_BlockHUD.Photo@ session true)
    (set @/Game/Logic/BP_BlockHUD.TestTimer@ session 54.0)
    (if (< clockDepot17Q 13.58)
       (@Actor.K2_SetActorLocationAndRotation@ pawn {val(2)} (@KismetMathLibrary.MakeRotator@ 0.0 0.0 180.0) false true))
    (if (> clockDepot17Q 13.60)
       (@Pawn.AddMovementInput@ :@self@ pawn :@WorldDirection@ (-1.0 0.0 0.0) :@ScaleValue@ 1.0))
    (set @/Game/Logic/BP_BlockHUD.Goal@ session {val(0)})
    (set @/Game/Logic/BP_BlockHUD.LeavePoint@ session {val(1)})
    (if (and (> clockDepot17Q 0.64) (> clockDepot17Q (@self.ShotVector17P@)))
       (set @self.ShotVector17P@ (+ clockDepot17Q 0.24))
       (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot"))
    (if (> clockDepot17Q 15.64)
       (@KismetSystemLibrary.PrintString@ "17Q.Depot.Cashier" false true)
       (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (@Actor.K2_GetActorLocation@ pawn)) false true)
       (@KismetSystemLibrary.ExecuteConsoleCommand@ "Quit")))
 """.replace('@',chr(96))
    assert q.count('(')==q.count(')')
    return h,d.replace(head,q+head)
