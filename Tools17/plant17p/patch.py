"""Plant17P. Post-HUD machine bus and synchronized operator clocks."""
from pathlib import Path
workers=('Sergey','Andrey','Yura','Grigory')
"""Dev-only photographic route. Works without altering normal play, keybinds or save slots."""
def route(s):
    anchor='(set @self.FilmWorksF@'.replace('@',chr(96))
    assert s.count(anchor)==1
    s=s.replace(anchor,'(set @self.FilmVector17P@ (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonVector17P"))\n  '.replace('@',chr(96))+anchor)
    anchor='(set @self.GroundLast17@ (- zz half134))'.replace('@',chr(96))
    assert s.count(anchor)==1
    # seconds, eye, aim, hero parking (outside field of view, in streamed room)
    shots=[
       (2.1, (-3789,-12483,163), (-3987,-12469,147), (-3693,-12453,97)),
       (3.4, (-3833,-12488,141), (-3935,-12507,113), (-3693,-12453,97)),
       (4.7, (-3545,-13698,133), (-3790,-13685,116), (-3474,-13629,98)),
       (5.7, (-3552,-13748,153), (-3688,-14009,176), (-3474,-13629,98)),
       (7.0, (-3667,-14481,153), (-3510,-14686,127), (-3720,-14288,100)),
       (8.2, (-3696,-15350,168), (-3502,-15461,148), (-3650,-15066,96)),
       (9.5, (-2808,-15261,152), (-2956,-15475,136), (-2715,-15024,96)),
       (10.9,(-5143,24109,162), (-5410,24139,153), (-5012,24059,94)),
       (12.2,(-4490,23828,156), (-4572,23800,145), (-4353,23918,94)),
       (13.8,(-4707,24361,169), (-4628,24400,145), (-4828,24320,94))]
    def value(j):
        v=''
        for end,*coords in reversed(shots):
            p='('+' '.join(f'{a:.1f}' for a in coords[j])+')'
            v=p if not v else f'(@KismetMathLibrary.SelectVector@ {p} {v} (< pClock17P {end}))'
        return v
    add=f"""
 (if (@self.FilmVector17P@)
    (bind pClock17P (- now (@self.TimeFilmF@)))
    (set @/Game/Logic/BP_BlockHUD.AutoMode@ session 9)
    (set @/Game/Logic/BP_BlockHUD.Photo@ session true)
    (set @/Game/Logic/BP_BlockHUD.TestTimer@ session 55.0)
    (@Actor.K2_SetActorLocationAndRotation@ pawn {value(2)} (@KismetMathLibrary.MakeRotator@ 0.0 0.0 0.0) false true)
    (set @/Game/Logic/BP_BlockHUD.Goal@ session {value(0)})
    (set @/Game/Logic/BP_BlockHUD.LeavePoint@ session {value(1)})
    (if (and (> pClock17P 0.6) (> pClock17P (@self.ShotVector17P@)))
       (set @self.ShotVector17P@ (+ pClock17P 0.23))
       (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot"))
    (if (> pClock17P 13.8) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Quit")))
 """.replace('@',chr(96))
    assert add.count('(')==add.count(')')
    return s.replace(anchor,add+anchor)


def patch(s):
    if 'MillBed17P' in s:return s
    gate='(if visitPlantF\n'
    assert s.count(gate)==1,s.count(gate)
    # Room-level, listener-relative distance envelope. Release outside, even on teleport.
    add="""
 (if (or visitPlantF (@self.MillActive17P@))
   (bind millX17P (@KismetMathLibrary.FClamp@ xx -3510.0 -1890.0))
   (bind millY17P (@KismetMathLibrary.FClamp@ yy -15504.0 -14630.0))
   (bind millCenter17P (@KismetMathLibrary.MakeVector@ millX17P millY17P 127.0))
   (bind millDistance17P (@KismetMathLibrary.Vector_Distance@ pos millCenter17P))
   (bind millLevel17P (* (@/Game/Logic/BP_BlockHUD.Gain134@ session)
      (@KismetMathLibrary.FClamp@ (- 1.0 (/ millDistance17P 1010.0)) 0.0 1.0)))
   (if (and visitPlantF (> millLevel17P 0.002))
     (if (and (not (@KismetSystemLibrary.IsValid@ (@self.MillBed17P@))) (>= now (@self.MillNext17P@)))
        (bind millVoice17P (@GameplayStatics.SpawnSoundAtLocation@ "/Game/Sound/VectorMill17P.VectorMill17P" millCenter17P (struct :@Yaw@ 0.0) 0.46 1.0))
        (set @self.MillBed17P@ millVoice17P)
        (if (@KismetSystemLibrary.IsValid@ millVoice17P)
            (set @self.MillNext17P@ 0.0)
            (set @self.MillActive17P@ true)
            (@KismetSystemLibrary.PrintString@ "17P.Mill.Start" false true)
          (else
            (set @self.MillNext17P@ (+ now 1.0))
            (set @self.MillActive17P@ false))))
     (if (and (@KismetSystemLibrary.IsValid@ (@self.MillBed17P@)) (>= now (@self.MillNext17P@)))
        (@AudioComponent.AdjustVolume@ :@self@ (@self.MillBed17P@) :@AdjustVolumeDuration@ 0.16 :@AdjustVolumeLevel@ millLevel17P)
        (set @self.MillNext17P@ (+ now 0.12)))
    (else
     (if (@self.MillActive17P@)
        (if (@KismetSystemLibrary.IsValid@ (@self.MillBed17P@))
           (@AudioComponent.Stop@ :@self@ (@self.MillBed17P@)))
        (set @self.MillActive17P@ false)
        (set @self.MillNext17P@ 0.0)
        (@KismetSystemLibrary.PrintString@ "17P.Mill.Stop" false true)))))
""".replace('@',chr(96))
    assert add.count('(')==add.count(')')
    for who in workers:
        stem=f'A17_{who}'
        prev=stem+'F.'+stem+'F'
        assert s.count(prev)==1
        s=s.replace(prev,stem+'P.'+stem+'P')
    return route(s.replace(gate,add+gate))
def install_fields(driver):
    import unreal as u
    B=u.BlueprintEditorLibrary
    fields=set(map(str,B.list_member_variable_names(driver)))
    for k,t in [('MillBed17P','audio'),('MillActive17P','bool'),('MillNext17P','double'),('FilmVector17P','bool'),('ShotVector17P','double')]:
        if k not in fields:
            ty=B.get_object_reference_type(u.AudioComponent) if t=='audio' else B.get_basic_type_by_name(t)
            assert B.add_member_variable(driver,k,ty),k
if __name__=='__main__':
    s=patch((Path(__file__).resolve().parents[2]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf-8-sig'))
    assert s.count('(')==s.count(')')
    print('Plant bus OK',len(s))
