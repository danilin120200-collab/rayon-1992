"""Surgical Block16 / YardDriver17 edits. Called by the 17R build."""
FIELDS=('Hook17R','PartnerCollider17R')
def install_fields(hud,driver):
 import unreal as u
 B=u.BlueprintEditorLibrary
 names=set(map(str,B.list_member_variable_names(driver)))
 for name in FIELDS:
  if name not in names:
   assert B.add_member_variable(driver,name,B.get_object_reference_type(u.Actor)),name

def once(source,old,new):
 old,new=(s.replace('@',chr(96)) for s in (old,new))
 assert source.count(old)==1,(old,source.count(old))
 return source.replace(old,new,1)

def apply(h,d):
 # The mannequin outfit preview was still being exposed for one game
 # tick on entry and changeover. Only the socket-driven prop is visible.
 for state in ('false','(not (@self.Kit@))'):
  h=once(h,'(@Actor.SetActorHiddenInGame@ (@self.LockerPair133@) '+state+')',
          '(@Actor.SetActorHiddenInGame@ (@self.LockerPair133@) true)')
 for old,new in (('LockerTakeQ','LockerTakeR'),('LockerStoreQ','LockerStoreR'),('GlovePartnerN','GlovePartnerR'),('GloveRopesN','GloveRopesR')):
  assert 'A17_'+old+'.A17_'+old in d
  d=d.replace('A17_'+old,'A17_'+new)
 for key,tag in zip(FIELDS,('17Q.Bundle.Bound','17F.Misha.Bound')):
  name='found'+key
  old='(@KismetSystemLibrary.PrintString@ "'+tag+'" false true)'
  d=once(d,old,old+'''
           (bind '''+name+''' (@GameplayStatics.GetAllActorsWithTag@ "'''+key+'''"))
           (if (== (KismetArrayLibrary.Array_Length '''+name+''') 1)
              (set @self.'''+key+'''@ (KismetArrayLibrary.Array_Get '''+name+''' 0))
              (@KismetSystemLibrary.PrintString@ "17R.'''+key+'''.Bound" false true))''')
 d=once(d,'(@Actor.SetActorHiddenInGame@ (@self.Bundle17Q@) true))',
 '''(@Actor.SetActorHiddenInGame@ (@self.Bundle17Q@) true)
      (if (@KismetSystemLibrary.IsValid@ (@self.Hook17R@))
         (@Actor.SetActorHiddenInGame@ (@self.Hook17R@) true)))''')
 d=once(d,'(-7.4 67.6 45.27) (-67.6 -7.4 45.27)','(-11.8 70.7 45.27) (-70.7 -11.8 45.27)')
 d=once(d,'(bind palmQ (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "middle_01_l"))',
 '''(bind palmQ (@KismetMathLibrary.VLerp@ (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "middle_02_l") (@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "thumb_03_l") 0.5))''')
 d=once(d,'(bind placeQ (@KismetMathLibrary.SelectVector@ palmQ shelfQ heldQ))',
 '''(bind transferR (@KismetMathLibrary.FClamp@ (* (- bundleTimeQ 1.95) 6.25) 0.0 1.0))
            (bind smoothR (* transferR transferR (- 3.0 (* 2.0 transferR))))
            (bind weightR (@KismetMathLibrary.SelectFloat@ smoothR (- 1.0 smoothR) takingQ))
            (bind placeQ (@KismetMathLibrary.VLerp@ shelfQ palmQ weightR))''')
 d=once(d,'(@KismetMathLibrary.SelectFloat@ 4.2 0.0 heldQ)','(* 3.7 weightR)')
 d=once(d,'(@Actor.SetActorHiddenInGame@ (@self.Bundle17Q@) (not showBundleQ))',
 '''(@Actor.SetActorHiddenInGame@ (@self.Bundle17Q@) (not showBundleQ))
            (if (@KismetSystemLibrary.IsValid@ (@self.Hook17R@))
               (@Actor.K2_SetActorLocationAndRotation@ (@self.Hook17R@) shelfQ (@KismetMathLibrary.MakeRotator@ 0.0 0.0 facingQ) false true)
               (@Actor.SetActorHiddenInGame@ (@self.Hook17R@) false))''')
 # Match first and final frames of the shuffle. Give him 0.28 s to
 # straighten off the rope before the first step moves the contact body.
 h=once(h,'0.87 -0.65 (@self.Sparring@)','0.70 -0.54 (@self.Sparring@)')
 d=once(d,'(bind markPartnerN (@KismetMathLibrary.Lerp@ 12670.0 12448.0 entryPartnerN))',
 '''(bind progressR (@KismetMathLibrary.FClamp@ (* (- entryPartnerN 0.20) 1.25) 0.0 1.0))
    (bind markPartnerN (@KismetMathLibrary.Lerp@ 12670.0 12448.0 progressR))
    (if (and (@KismetSystemLibrary.IsValid@ (@self.PartnerCollider17R@)) (> entryPartnerN 0.0) (< entryPartnerN 1.0))
       (@Actor.K2_SetActorLocation@ (@self.PartnerCollider17R@) (@KismetMathLibrary.MakeVector@ -1720.0 markPartnerN 158.39) false true))''')
 # Endpoint ticks are required after a long frame or an interrupted round.
 d=once(d,'(and (@KismetSystemLibrary.IsValid@ (@self.PartnerCollider17R@)) (> entryPartnerN 0.0) (< entryPartnerN 1.0))',
 '''(and (@KismetSystemLibrary.IsValid@ (@self.PartnerCollider17R@))
        (> (@KismetMathLibrary.Vector_Distance2D@ (@Actor.K2_GetActorLocation@ (@self.PartnerCollider17R@)) (@KismetMathLibrary.MakeVector@ -1720.0 markPartnerN 158.39)) 0.02))''')
 d=once(d,'(@SkeletalMeshComponent.SetPosition@ (@self.BonesFMisha@) (@KismetMathLibrary.SelectFloat@ (* 2.0 entryPartnerN) hitPartnerN (and (> entryPartnerN 0.001) (< entryPartnerN 0.999))) false)',
 '''(bind restPartnerR (+ 8.13333333 (* 4.0 (@KismetMathLibrary.Fraction@ (* now 0.25)))))
    (bind samplePartnerR (@KismetMathLibrary.SelectFloat@ restPartnerR (* 2.0 entryPartnerN) (<= entryPartnerN 0.001)))
    (@SkeletalMeshComponent.SetPosition@ (@self.BonesFMisha@) (@KismetMathLibrary.SelectFloat@ samplePartnerR hitPartnerN (< entryPartnerN 0.999)) false)''')
 return h,d
