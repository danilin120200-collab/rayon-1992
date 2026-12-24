"""Driver and HUD deltas for 17R. Input is latched unconditionally for the full busy phase."""
def install_fields(hud,driver):
    import unreal as u
    bp=u.BlueprintEditorLibrary
    name='HornBlocked17R'
    if name not in set(map(str,bp.list_member_variable_names(driver))):
        assert bp.add_member_variable(driver,name,bp.get_basic_type_by_name('bool')),name

def put(src,anchor,replacement):
    anchor=anchor.replace('@',chr(96))
    if src.count(anchor)!=1:
        raise ValueError(f'17R expected one match for {anchor!r}, found {src.count(anchor)}')
    return src.replace(anchor,replacement.replace('@',chr(96)))

def nails():
    blocks=[]
    for side in 'lr':
        for which in ('thumb','index','middle','ring','pinky'):
            key=which+'_03_'+side
            suffix=which.title()+side.upper()+'17R'
            blocks.append(f"""     (bind listNail{suffix} (@GameplayStatics.GetAllActorsWithTag@ "Nail17R_{key}"))
     (if (== (KismetArrayLibrary.Array_Length listNail{suffix}) 1)
         (bind objNail{suffix} (KismetArrayLibrary.Array_Get listNail{suffix} 0))
         (if (not (@Actor.K2_AttachToComponent@ objNail{suffix} (@self.HeroMesh17@) "{key}" "SnapToTarget" "SnapToTarget" "SnapToTarget" false))
             (@KismetSystemLibrary.PrintString@ "17R.Nail.AttachFailed.{key}" false true)))""")
    return '\n'.join(blocks)+'\n'

def apply(h,d):
    # The old HUD one-shot cannot be stopped. Leave one owner of both key and audio.
    off=h.index('    (if (and (or (`self.FakeHorn14`) (`PlayerController.IsInputKeyDown`')
    end=h.index('\n',h.index('"/Game/Sound/Horn14.Horn14"',off))
    h=put(h,h[off:end],'')
    d=put(d,'     (set @/Game/Logic/BP_BlockHUD.ToneAt14@ session (+ now 10.0))','')
    off=d.index('     (bind hornKey17Q ')
    first=d.index('     (if (and canHorn17N hornKey17Q)',off)
    end=d.index('     (bind (r17 p17 headYaw)',first)
    audio=d[first:end].rstrip()
    d=put(d,d[off:end],'')
    audio=put(audio,'        (set @/Game/Logic/BP_BlockHUD.FakeHorn14@ session false)','')
    # Use raw input (no menu filter) for the release latch. A key held through a
    # shift or a queued radio press cannot fire again until physically released.
    block="""       (bind rawHorn17R (or testPress17N (@/Game/Logic/BP_BlockHUD.FakeHorn14@ session)
              (@PlayerController.IsInputKeyDown@ pc17 (@/Game/Logic/BP_BlockHUD.BindG134@ session))
              (@PlayerController.WasInputKeyJustPressed@ pc17 (@/Game/Logic/BP_BlockHUD.BindG134@ session))))
       (bind hornBusy17R (or (not driving17) radio17P shifting17P (@self.QueueFM17P@) (@/Game/Logic/BP_BlockHUD.NavOpen@ session)))
       (if (not rawHorn17R) (set @self.HornBlocked17R@ false))
       (if hornBusy17R
           (if rawHorn17R (set @self.HornBlocked17R@ true))
           (if (or (@self.ToneOpen17N@) (> (@self.ToneUntil17N@) 0.0) (> (@self.HornPose17Q@) 0.0))
               (if (@KismetSystemLibrary.IsValid@ (@self.Tone17N@))
                   (@AudioComponent.Stop@ :@self@ (@self.Tone17N@)))
               (if (@self.ToneOpen17N@) (@KismetSystemLibrary.PrintString@ "17R.Horn.Cancel" false true))
               (set @self.ToneOpen17N@ false)
               (set @self.ToneUntil17N@ 0.0)
               (set @self.HornPose17Q@ 0.0)
               (set @self.HornUntil17Q@ 0.0)))
       (bind hornKey17Q (and rawHorn17R (not hornBusy17R) (not (@self.HornBlocked17R@))))
       (if (not hornBusy17R)
"""+audio+""")
"""
    anchor='       (bind shifting17P (> (@self.ShiftEnd17P@) now))\n'
    d=put(d,anchor,anchor+block)
    d=put(d,'           (if (or shifting17P radio17P)\n               (if (> (@self.HornUntil17Q@) now) (set @self.HornUntil17Q@ (+ now 0.255)))',
          '           (if hornBusy17R\n               (set @self.HornUntil17Q@ 0.0)')
    anchor='       (bind remain17P (- (@self.ShiftEnd17P@) now))'
    d=put(d,anchor,'       (if (@/Game/Logic/BP_BlockHUD.FakeHorn14@ session) (set @/Game/Logic/BP_BlockHUD.FakeHorn14@ session false))\n'+anchor)
    d=put(d,'17Q.Horn.IndexDelta','17R.Horn.PalmDelta')
    d=put(d,'(@SceneComponent.GetSocketLocation@ (@self.HeroMesh17@) "index_03_r") (@KismetMathLibrary.TransformLocation@ (@Actor.GetTransform@ (@self.Shell17C@)) (-31.8 39.4 94.6))',
       '(@KismetMathLibrary.TransformLocation@ (@SceneComponent.GetSocketTransform@ (@self.HeroMesh17@) "hand_r" "RTS_World") (-6.7 2.1 0.0)) (@KismetMathLibrary.TransformLocation@ (@Actor.GetTransform@ (@self.Shell17C@)) (-31.03 39.4 94.6))')
    for before,after in [('DriverC','DriverR'),('RadioC','RadioR'),('ShiftP','ShiftR'),('HornQ','HornR'),('BoardC','BoardLeftR'),('BoardRC','BoardRightR')]:
        assert d.count('A17_'+before)==3,before
        d=d.replace('A17_'+before,'A17_'+after)
    anchor='     (set @self.HeroFace17@ (@/Game/Logic/BP_MH17.Face17@ hero17cast))'
    d=put(d,anchor,nails()+anchor)
    h=put(h,'(@KismetMathLibrary.SelectFloat@ 2.36 2.18 acrossConsole)','(@KismetMathLibrary.SelectFloat@ 2.39 2.26 acrossConsole)')
    return h,d
