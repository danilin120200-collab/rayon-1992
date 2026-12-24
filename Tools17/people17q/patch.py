"""17Q clothing/locker and hair tests. No UE mutation in this module."""
from pathlib import Path
import re
def q(s):return s.replace('@',chr(96))
def once(s,old,new):
 old,new=q(old),q(new)
 assert s.count(old)==1,old
 return s.replace(old,new,1)
def line(s,needle):
 answers=[v for v in s.splitlines() if q(needle) in v]
 assert len(answers)==1,needle
 return answers[0]
def transform(s,key,a,b):
 old=line(s,key)
 assert q(a) in old,a
 return once(s,old,old.replace(q(a),q(b)))
def replace_range(s,a,b,new):
 first=line(s,a);last=line(s,b)
 i=s.index(first);end=s.index(last)+len(last)
 assert end>i
 return s[:i]+q(new)+s[end:]
def shots(times):
 return ''.join('(@KismetSystemLibrary.Delay@ '+str(t)+')(@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")' for t in times)
def view(camera,target,fov,dt=.53):
 return ('      (set @self.Goal@ ('+camera+')) (set @self.LeavePoint@ ('+target+')) (set @self.TestTimer@ '+str(fov)+')\n      '+shots([dt])+'\n')
def cameras(h):
 old=line(h,'"RayonLocker133"')
 views="""    (if (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonHair17Q")
      (set @self.AutoMode@ 9) (set @self.Photo@ true)
      (@KismetSystemLibrary.Delay@ 0.9)
      (@Actor.K2_SetActorLocationAndRotation@ actor (1280.0 -433.0 95.0) (struct :@Yaw@ 180.0) false true)
      (@Controller.SetControlRotation@ pad (struct :@Yaw@ 180.0 :@Pitch@ 0.0))
      (set @self.MoveYaw@ 180.0) (set @self.HeadingSet@ true)
"""
 for c,t,f in [
     ('1243.0 -466.0 253.0','1280.0 -433.0 174.5',36.0),
     ('1340.0 -437.0 212.0','1280.0 -433.0 175.0',41.0),
     ('1243.0 -488.0 190.0','1280.0 -433.0 172.0',42.0),
     ('1289.0 -435.0 246.0','1280.0 -433.0 174.0',42.0)]:
  views+=view(c,t,f,.88)
 views+="""
      (@Actor.K2_SetActorLocationAndRotation@ actor (-2539.0 14427.0 95.0) (struct :@Yaw@ 90.0) false true)
      (@Controller.SetControlRotation@ pad (struct :@Yaw@ 90.0 :@Pitch@ 0.0))
"""
 views+=view('-2539.0 14498.0 156.0','-2539.0 14606.0 148.0',57.0,.95)
 views+="""
      (@Actor.K2_SetActorLocationAndRotation@ actor (-1734.0 12626.0 94.0) (struct :@Yaw@ 0.0) false true)
      (@Controller.SetControlRotation@ pad (struct :@Yaw@ 0.0 :@Pitch@ 0.0))
"""
 for c,t,f in [
     ('-1590.0 12400.0 246.0','-1457.0 12399.0 221.0',69.0),
     ('-1536.0 12389.0 254.0','-1457.0 12340.0 236.0',47.0),
     ('-1564.0 12385.0 259.0','-1457.0 12455.0 233.0',43.0),
     ('-1104.0 12932.0 181.0','-977.0 12942.0 155.0',72.0),
     ('-1800.0 12551.0 198.0','-1720.0 12663.0 232.0',44.0)]:
  views+=view(c,t,f,.70)
 views+='      (@KismetSystemLibrary.Delay@ 0.27) (@KismetSystemLibrary.PrintString@ "Test.Hair17Q" false true) (@KismetSystemLibrary.ExecuteConsoleCommand@ "Quit"))\n'
 h=once(h,old,views+old)
 # The two automated kit swaps are both lengthened; both open an actual player locker.
 head=h.index(old);end=h.index('(set @self.LockerReview133@ false)'.replace('@',chr(96)),head)
 seg=h[head:end].replace('(-2570.0 14527.0 94.0)','(-2532.0 14527.0 94.0)')
 n=0;rows=[]
 for row in seg.split('\n'):
  if q('(@KismetSystemLibrary.Delay@ 0.53)(@KismetSystemLibrary.ExecuteConsoleCommand@ "Shot")') in row:
   row='      '+shots([.52,.23,.27,.39,.33,.23,.23,.27,.29,.21,.23,.29,.29,.28,.31,.29,.27,.41])+' (@KismetSystemLibrary.Delay@ 0.31)'
   n+=1
  rows.append(row)
 assert n==2
 h=h[:head]+q('\n'.join(rows))+h[end:]
 # Keep the older full workout exercise from teleporting the player out mid-change.
 i=h.index(q('"RayonWorkout"'))
 j=h.index(q('"Test.Workout"'),i)
 rows=h[i:j].splitlines(keepends=True)
 for idx,v in enumerate(rows):
  if '(-2743.0 13990.0 94.0)' in v or '(-2570.0 14527.0 93.0)' in v:
   idx+=1 if '13990.0' in v else 0
   rows[idx]=rows[idx].rstrip()+' (@KismetSystemLibrary.Delay@ 2.64)\n'
 return h[:i]+q(''.join(rows))+h[j:]
def apply(h,d):
 if '17Q.Bundle.Bound' in d:
  assert 'Test.Hair17Q' in h
  return h,d
 # Keep both existing locker banks usable and give priority to Denis's
 # marked #28 when standing in front of it or its immediate neighbours.
 h=once(h,'(@KismetMathLibrary.MakeVector@ (@KismetMathLibrary.FClamp@ xx -2650.0 -2160.0) 14548.0 90.15)',
  '(@KismetMathLibrary.MakeVector@ (@KismetMathLibrary.SelectFloat@ -2527.0 (@KismetMathLibrary.FClamp@ xx -2650.0 -2160.0) (< (@KismetMathLibrary.Abs@ (+ xx 2539.4)) 57.0)) 14548.0 90.15)')
 h=transform(h,'(set @self.LockerSweep133@','1.72','4.32')
 h=once(h,'(>= (@self.DressTime@) 1.25)','(>= (@self.DressTime@) 3.30)')
 h=once(h,'(>= (@self.DressTime@) 2.6)','(>= (@self.DressTime@) 5.2)')
 h=once(h,'(- (@self.DressTime@) 1.25)','(- (@self.DressTime@) 3.30)')
 h=once(h,'(- 0.235 (@KismetMathLibrary.Abs@ (- (@self.DressTime@) 3.30)))','(- 0.164 (@KismetMathLibrary.Abs@ (- (@self.DressTime@) 3.30)))')
 h=once(h,'(- (@self.DressTime@) 3.30))) 6.4)','(- (@self.DressTime@) 3.30))) 9.8)')
 h=transform(h,'(set @self.CameraPos@ (+ (@self.KitPoint@)','0.3846154','0.1923077')
 h=cameras(h)
 d=replace_range(d,'(bind crownList17P','"17P.Roots.Bound"', '''        (bind bundlesQ (@GameplayStatics.GetAllActorsWithTag@ "Bundle17Q"))
        (if (== (@KismetArrayLibrary.Array_Length@ bundlesQ) 1)
           (set @self.Bundle17Q@ (KismetArrayLibrary.Array_Get bundlesQ 0))
           (@KismetSystemLibrary.PrintString@ "17Q.Bundle.Bound" false true))''')
 d=replace_range(d,'(if (@KismetSystemLibrary.IsValid@ (@self.Roots17P@))','(@Actor.SetActorHiddenInGame@ (@self.Roots17P@)','')
 d=once(d,'(or (not locker17n) (>= (@/Game/Logic/BP_BlockHUD.DressTime@ session) 2.45))','(not locker17n)')
 d=once(d,'(* doorTime17N 69.23077)','(* doorTime17N 34.615385)')
 d=once(d,'(154.0 -15.0 85.0) (15.0 154.0 85.0)','(157.0 -20.0 82.0) (20.0 157.0 82.0)')
 d=once(d,'(143.0 1.0 81.0) (-1.0 143.0 81.0)','(137.0 16.0 67.0) (-16.0 137.0 67.0)')
 d=once(d,'(0.0 26.0 39.0) (-26.0 0.0 39.0)','(-5.0 29.0 34.0) (-29.0 -5.0 34.0)')
 old=line(d,'"/Game/Motion17/A17_LockerN.')
 d=once(d,old,'''           (if (== (@self.HeroState17@) 35)
              (if kit17n
                 (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroMesh17@) "/Game/Motion17/A17_LockerStoreQ.A17_LockerStoreQ" false)
                 (@KismetSystemLibrary.PrintString@ "Hero17.Anim.A17_LockerStoreQ" false true)
                 (else
                   (@SkeletalMeshComponent.PlayAnimation@ (@self.HeroMesh17@) "/Game/Motion17/A17_LockerTakeQ.A17_LockerTakeQ" false)
                   (@KismetSystemLibrary.PrintString@ "Hero17.Anim.A17_LockerTakeQ" false true))))''')
 old=line(d,'(@SkeletalMeshComponent.SetPosition@ (@self.HeroMesh17@) (@/Game/Logic/BP_BlockHUD.DressTime@')
 d=once(d,old,old+'''
          (if (@KismetSystemLibrary.IsValid@ (@self.Bundle17Q@))
            (bind bundleTimeQ (@/Game/Logic/BP_BlockHUD.DressTime@ session))
            (bind rowQ (@/Game/Logic/BP_BlockHUD.FarLockers@ session))
            (bind takingQ (or (and kit17n (@/Game/Logic/BP_BlockHUD.Switched@ session)) (and (not kit17n) (not (@/Game/Logic/BP_BlockHUD.Switched@ session)))))
            (bind heldQ (or (and takingQ (>= bundleTimeQ 2.05)) (and (not takingQ) (< bundleTimeQ 2.05))))
            (bind shelfQ (+ (@/Game/Logic/BP_BlockHUD.KitPoint@ session) (@KismetMathLibrary.SelectVector@ (-7.4 67.6 45.27) (-67.6 -7.4 45.27) rowQ)))
            (bind palmQ (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "middle_01_l"))
            (bind placeQ (@KismetMathLibrary.SelectVector@ palmQ shelfQ heldQ))
            (bind facingQ (@KismetMathLibrary.SelectFloat@ 0.0 90.0 rowQ))
            (bind swingQ (* (@KismetMathLibrary.DegSin@ (* bundleTimeQ 337.0)) (@KismetMathLibrary.SelectFloat@ 4.2 0.0 heldQ)))
            (@Actor.K2_SetActorLocationAndRotation@ (@self.Bundle17Q@) placeQ (@KismetMathLibrary.MakeRotator@ swingQ 0.0 facingQ) false true)
            (bind showBundleQ (or (and takingQ (> bundleTimeQ 0.68) (< bundleTimeQ 3.30)) (and (not takingQ) (< bundleTimeQ 4.80))))
            (@Actor.SetActorHiddenInGame@ (@self.Bundle17Q@) (not showBundleQ))
            (if (and (@/Game/Logic/BP_BlockHUD.LockerReview133@ session) heldQ showBundleQ)
               (@KismetSystemLibrary.PrintString@ "17Q.Locker.Grip" false true)
               (@KismetSystemLibrary.PrintString@ (@KismetStringLibrary.Conv_VectorToString@ (- palmQ (@Actor.K2_GetActorLocation@ (@self.Bundle17Q@)))) false true)))''')
 # In the event of an interrupted animation, do not leave a prop floating in the room.
 old=line(d,'(if (and locker17n (@KismetSystemLibrary.IsValid@ (@/Game/Logic/BP_BlockHUD.LockerPair133@')
 d=once(d,old,'''       (if (and (not locker17n) (== (@self.HeroState17@) 35) (@KismetSystemLibrary.IsValid@ (@self.Bundle17Q@)))
          (@Actor.SetActorHiddenInGame@ (@self.Bundle17Q@) true))
'''+old)
 for s in h,d:assert s.count('(')==s.count(')')
 assert 'Roots17P' not in d and 'LockerN.' not in d
 return h,d
if __name__=='__main__':
 root=Path(__file__).resolve().parents[2]/'lab17/Rayon1992/SourceArt'
 h,d=apply(*((root/k).read_text('utf-8-sig') for k in ('Block16.dsl','YardDriver17.dsl')))
 assert apply(h,d)==(h,d)
 print(len(h),len(d))
