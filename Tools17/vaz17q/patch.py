"""17Q attach fuel door damage to the rear panel and route G through the seated graph."""
import re
def install_fields(driver,hud):
    import unreal as u
    bp=u.BlueprintEditorLibrary
    for target,pin,keys in ((hud,bp.get_object_reference_type(u.Actor),['Hatch17Q']),
                            (driver,bp.get_basic_type_by_name('double'),['HornPose17Q','HornUntil17Q','HornSteer17Q','HornShot17Q'])):
        fields=set(map(str,bp.list_member_variable_names(target)))
        for key in keys:
            if key not in fields:assert bp.add_member_variable(target,key,pin),key

def fleet_test():
    s="""(if (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonFleet17Q")
  (set @self.AutoMode@ 13) (set @self.Photo@ true)
  (@KismetSystemLibrary.Delay@ 1.05) (@Actor.K2_SetActorLocationAndRotation@ actor (-367.0 24.0 97.0) (struct :@Yaw@ 0.0) false true)
  (@Controller.SetControlRotation@ pad (struct :@Yaw@ 0.0 :@Pitch@ 0.0)) (@KismetSystemLibrary.Delay@ 0.78)
  (set @self.TriggerUse@ true) (@KismetSystemLibrary.Delay@ 2.69)
  (set @self.AutoMode@ 9)
  (@Actor.K2_SetActorLocationAndRotation@ (@self.Saloon@) (-3740.0 5080.0 -0.2) (struct :@Yaw@ 0.0) false true)
  (set @self.Goal@ (-3521.0 4879.0 109.0)) (set @self.LeavePoint@ (-3585.0 5003.0 80.0)) (set @self.TestTimer@ 44.0)
  (@KismetSystemLibrary.Delay@ 0.89) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (set @self.WearCrumpleB@ 1.0)
"""
    for actor,mesh in [('CrumpleB','CrushCrumpleB4v11v131'),('Hatch17Q','Hatch17Q4')]:
        s+=f'  (@StaticMeshComponent.SetStaticMesh@ (@Actor.GetComponentByClass@ :@self@ (@self.{actor}@) :@ComponentClass@ "/Script/Engine.StaticMeshComponent") "/Game/Courtyard/SM_{mesh}.SM_{mesh}")\n'
    s+='  (@KismetSystemLibrary.Delay@ 0.68) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")\n'
    for i,y in [(112,5670),(110,6270)]:
        s+=f"""  (@Actor.K2_SetActorLocationAndRotation@ (@self.Vehicle133N{i}@) (-3740.0 {y}.0 -0.2) (struct :@Yaw@ 0.0) false true)
  (set @self.Goal@ (-3756.0 {y+163}.0 122.0)) (set @self.LeavePoint@ (-3782.0 {y+10}.0 88.0)) (set @self.TestTimer@ 58.0)
  (@KismetSystemLibrary.Delay@ 0.88) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
  (set @self.Goal@ (-3756.0 {y+38}.0 114.0)) (set @self.LeavePoint@ (-3804.0 {y+12}.0 86.0)) (set @self.TestTimer@ 89.0)
  (@KismetSystemLibrary.Delay@ 0.75) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")
"""
    return s+"""  (@KismetSystemLibrary.Delay@ 0.42) (@KismetSystemLibrary.PrintString@ "Test.Fleet17Q" false true)
  (@KismetSystemLibrary.ExecuteConsoleCommand@ "Quit"))
"""
def horn():
    return """       (if driving17
           (if hornKey17Q
               (set @self.HornUntil17Q@ (@KismetMathLibrary.FMax@ (@self.HornUntil17Q@) (+ now (@KismetMathLibrary.SelectFloat@ 0.255 0.045 (<= (@self.HornPose17Q@) 0.0))))))
           (if (or shifting17P radio17P)
               (if (> (@self.HornUntil17Q@) now) (set @self.HornUntil17Q@ (+ now 0.255)))
               (set @self.HornPose17Q@ 0.0)
               (else
                  (if (or (> (@self.HornPose17Q@) 0.0) (> (@self.HornUntil17Q@) now))
                      (if (<= (@self.HornPose17Q@) 0.0)
                          (bind hornAngle17Q (@/Game/Logic/BP_BlockHUD.Steer@ session))
                          (set @self.HornSteer17Q@ (@KismetMathLibrary.SelectFloat@ 0.0 (@KismetMathLibrary.SelectFloat@ 10.0 (@KismetMathLibrary.SelectFloat@ 20.0 (@KismetMathLibrary.SelectFloat@ 30.0 40.0 (< hornAngle17Q 0.75)) (< hornAngle17Q 0.25)) (< hornAngle17Q -0.25)) (< hornAngle17Q -0.75))))
                      (set @self.HornPose17Q@ (@KismetMathLibrary.FClamp@ (+ (@self.HornPose17Q@) (* dt (@KismetMathLibrary.SelectFloat@ 5.85 -5.0 (> (@self.HornUntil17Q@) now)))) 0.0 1.0)))))
           (else (if (> (@self.HornUntil17Q@) 0.0) (set @self.HornPose17Q@ 0.0) (set @self.HornUntil17Q@ 0.0))))
"""
def seek():
    return """       (if (== (@self.HeroState17@) 48)
          (@SkeletalMeshComponent.SetPosition@ (@self.HeroMesh17@) (* 0.0333333333333 (+ (@self.HornSteer17Q@) (* 9.0 (@self.HornPose17Q@)))) false)
          (if (and (> (@self.ToneTest17N@) 0.0) (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonHorn17N"))
             (set @/Game/Logic/BP_BlockHUD.FreeLookEnd@ session (+ now 0.15))
             (set @/Game/Logic/BP_BlockHUD.LookSide@ session 0.0)
             (set @/Game/Logic/BP_BlockHUD.LookUp@ session -27.0)
             (if (and (>= (@self.HornPose17Q@) 0.998) (>= testPhase17N 0.38) (or (<= (@self.HornShot17Q@) 0.0) (and (< (@self.HornShot17Q@) 2.0) (> testPhase17N 3.0))))
                (set @self.HornShot17Q@ (+ 1.0 (@self.HornShot17Q@)))
                (@KismetSystemLibrary.PrintString@ "17Q.Horn.IndexDelta" false true)
                (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (- (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "index_03_r") (@KismetMathLibrary.TransformLocation@ (@Actor.GetTransform@ (@self.Shell17C@)) (-31.8 39.4 94.6)))) false true)
                (@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot"))))
"""
def apply(h,d):
    quote=chr(96)
    def line(s,pattern):
        xs=[v for v in s.splitlines() if pattern.replace('@',quote) in v]
        assert len(xs)==1,(pattern,len(xs))
        return xs[0]
    def splice(s,k,txt,before=False):
        anchor=line(s,k)
        insert=txt.rstrip().replace('@',quote)
        assert insert.count('(')==insert.count(')'),(k,insert.count('(')-insert.count(')'))
        return s.replace(anchor,insert+'\n'+anchor if before else anchor+'\n'+insert)
    if 'lookupHatch17Q' not in h:
        key='(bind lookupCrumpleB '
        h=splice(h,key,line(h,key).replace('CrumpleB','Hatch17Q').replace('"Hatch17Q"','"Cap17C"'))
        key='(else (@PrimitiveComponent.SetCustomPrimitiveDataVector4@ (@Actor.GetComponentByClass@ :@self@ (@self.CrumpleB@)'
        h=splice(h,key,line(h,key).replace('(else (','      (').replace('self.CrumpleB','self.Hatch17Q'))
        key='"/Game/Courtyard/SM_CrushCrumpleB1v11v131.'
        h=splice(h,key,re.sub(r'SM_CrushCrumpleB([1-4])v11v131',r'SM_Hatch17Q\1',line(h,key)).replace('self.CrumpleB','self.Hatch17Q'))
        h=splice(h,'"RayonFleet15"',fleet_test(),True)
    if 'hornKey17Q' not in d:
        d=d.replace(line(d,'(bind capClip17 '),'       (bind capClip17 (and openFuel17 true))')
        # Separate visual input from sound gain. Evaluate FakeHorn before the audio branch consumes it.
        k='(if (and canHorn17N (or testPress17N'
        start=d.index(line(d,k))
        end=d.index(line(d,'(set @/Game/Logic/BP_BlockHUD.FakeHorn14@ session false)'),start)
        key=d[start:end].replace('(if (and canHorn17N (or testPress17N','(bind hornKey17Q (and (not (@/Game/Logic/BP_BlockHUD.NavOpen@ session)) (or testPress17N').rstrip()+')'
        d=d[:start]+key.replace('@',quote)+'\n     (if (and canHorn17N hornKey17Q)\n'+d[end:]
        d=splice(d,'(bind shifting17P ',horn())
        d=splice(d,'(if (and driving17 shifting17P) (set @self.Goal17@','       (if (and driving17 (> (@self.HornPose17Q@) 0.0)) (set @self.Goal17@ 48) (set @self.HeroRate17@ 0.0))',True)
        key='(if (== (@self.HeroState17@) 47) (@SkeletalMeshComponent.PlayAnimation@'
        d=splice(d,key,line(d,key).replace('47)','48)').replace('A17_ShiftP','A17_HornQ'))
        d=splice(d,'(if (== (@self.HeroState17@) 8) (@SkeletalMeshComponent.SetPosition@',seek())
    return h,d
if __name__=='__main__':
    from pathlib import Path
    p=Path(__file__).parents[2]/'lab17/Rayon1992/SourceArt'
    orig=tuple((p/f).read_text('utf-8-sig') for f in ('Block16.dsl','YardDriver17.dsl'))
    t=apply(*orig)
    assert apply(*t)==t
    for n,s in enumerate(t):
        print(len(s)-len(orig[n]),s.count('(')-s.count(')'))
        assert s.count('(')==s.count(')')
