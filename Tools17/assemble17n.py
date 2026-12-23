"""Compose four visual changes on the verified 17M gameplay driver."""
from pathlib import Path
import runpy,re
root=Path(__file__).resolve().parent
def loader(path):
    return runpy.run_path(str(root/path),run_name='art17n')
def before(s,token,addition):
    assert s.count(token)==1,(token,s.count(token))
    assert addition.count('(')==addition.count(')'),addition
    return s.replace(token,addition+token)
def locker(s):
    # Both banks are shot from the aisle. Preserve the active lens; only reframe the locker action.
    s=before(s,'       (if (and ordinary17 (< speed17 8.0)', """
       (if (@/Game/Logic/BP_BlockHUD.Changing@ session)
          (set @self.Goal17@ 35) (set @self.HeroRate17@ 0.0)
          (bind lockerSpot17N (@/Game/Logic/BP_BlockHUD.KitPoint@ session))
          (bind row17N (@/Game/Logic/BP_BlockHUD.FarLockers@ session))
          (bind doorTime17N (@/Game/Logic/BP_BlockHUD.DressTime@ session))
          (bind truck17N (@KismetMathLibrary.DegSin@ (* doorTime17N 69.23077)))
          (bind camLocker17N (+ lockerSpot17N (@KismetMathLibrary.VLerp@
              (@KismetMathLibrary.SelectVector@ (154.0 -15.0 85.0) (15.0 154.0 85.0) row17N)
              (@KismetMathLibrary.SelectVector@ (143.0 1.0 81.0) (-1.0 143.0 81.0) row17N) truck17N)))
          (bind targetLocker17N (+ lockerSpot17N (@KismetMathLibrary.SelectVector@ (0.0 26.0 39.0) (-26.0 0.0 39.0) row17N)))
          (@Actor.K2_SetActorLocationAndRotation@ (@/Game/Logic/BP_BlockHUD.Follow@ session) camLocker17N (@KismetMathLibrary.FindLookAtRotation@ camLocker17N targetLocker17N) false true))
""".replace('@',chr(96)))
    s=before(s,'           (if (== (@self.HeroState17@) 11)'.replace('@',chr(96)), """
           (if (== (@self.HeroState17@) 35) (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroMesh17@) "/Game/Motion17/A17_LockerN.A17_LockerN" false) (@KismetSystemLibrary.PrintString@ "Hero17.Anim.A17_LockerN" false true))
""".replace('@',chr(96)))
    s=before(s,'       (if (== (@self.HeroState17@) 7) (@SkeletalMeshComponent.SetPosition@'.replace('@',chr(96)), """
       (if (== (@self.HeroState17@) 35)
          (@SkeletalMeshComponent.SetPosition@ (@self.HeroMesh17@) (@/Game/Logic/BP_BlockHUD.DressTime@ session) false)
          (if (@/Game/Logic/BP_BlockHUD.LockerReview133@ session)
            (bind actualGrip17N (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "middle_02_r"))
            (@KismetSystemLibrary.PrintString@ "17N.Pull.TimeCm" false true)
            (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (@KismetMathLibrary.MakeVector@ (@/Game/Logic/BP_BlockHUD.DressTime@ session) (@/Game/Logic/BP_BlockHUD.LockerSweep133@ session) (@KismetMathLibrary.Vector_Distance@ actualGrip17N (@/Game/Logic/BP_BlockHUD.LockerAim133@ session)))) false true)))
""".replace('@',chr(96)))
    return s
def assemble(initial):
    s=loader('lever17n.py')['patch'](locker(initial))
    for folder in ('kit17n','cab17n','fight17n'):
        s=loader(folder+'/patch.py')['patch'](s)
        assert s.count('(')==s.count(')'),folder
    loader('car17i/sync17i.py')['validate'](s)
    loader('kit17n/patch.py')['validate'](s)
    assert 'A17_LockerN' in s and 'GloveRopesN' in s
    for module in ('kit17n/lamp.py','cab17n/horn.py','fight17n/service.py'):
        if (root/module).is_file():
            s=loader(module)['patch'](s)
            assert s.count('(')==s.count(')'),module
    return s
if __name__=='__main__':
    initial=(root/'start17n/YardDriver17.dsl').read_text('utf-8-sig')
    s=assemble(initial)
    (root/'combined17n.dsl').write_text(s,encoding='utf8',newline='\n')
    print('Bound',len(s),'chars')
