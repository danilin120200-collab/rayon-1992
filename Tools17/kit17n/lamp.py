"""Maintain independent car lamp failures through the existing engine service.
Sync actor-layer state only, no edits to HUD, car materials, or save-game layout.
"""
from pathlib import Path
CORNERS=('FL','FR','BL','BR')
FLAGS=['SavedLens'+p+'17N' for p in CORNERS]+['HoodArmed17N','LeftArrow17N','RightArrow17N',
 'ProbeHood17N','ProbeSignals17N','SignalStep17N','SignalEnd17N','SignalSent17N','CheckLensFrame17N']

def install_fields(driver):
    import unreal as u
    bp=u.BlueprintEditorLibrary
    existing=set(map(str,bp.list_member_variable_names(driver)))
    for key in FLAGS:
        if key not in existing: assert bp.add_member_variable(driver,key,bp.get_basic_type_by_name('bool')),key

def changes():
    # Car and panel gameplay is in BlockHUD, whose former workshop code
    # clears all four flags at the very end of engine servicing. Snapshot on
    # the rising edge, then merge (never heal) on the first frame after exit.
    save='\n        '.join(f'(set @self.SavedLens{k}17N@ (@/Game/Logic/BP_BlockHUD.Broken{k}15@ session))' for k in CORNERS)
    put='\n        '.join(f'(if (@self.SavedLens{k}17N@) (set @/Game/Logic/BP_BlockHUD.Broken{k}15@ session true))' for k in CORNERS)
    return ('''     (bind hood17n (== (@/Game/Logic/BP_BlockHUD.UseMode@ session) 10))
     (if (and (@self.ProbeHood17N@) (> (@/Game/Logic/BP_BlockHUD.WearCrumpleF@ session) 0.90) (>= (@/Game/Logic/BP_BlockHUD.Damage@ session) 1.0))
        (set @self.ProbeHood17N@ false)
        (set @/Game/Logic/BP_BlockHUD.BrokenFL15@ session true)
        (set @/Game/Logic/BP_BlockHUD.BrokenBR15@ session true)
        (@KismetSystemLibrary.PrintString@ "17N.Repair.TestFLBR" false true))
     (if (and (@self.CheckLensFrame17N@) (>= (@/Game/Logic/BP_BlockHUD.OpticF15@ session) 16.0) (< (@/Game/Logic/BP_BlockHUD.OpticF15@ session) 32.0) (>= (@/Game/Logic/BP_BlockHUD.OpticB15@ session) 32.0) (< (@/Game/Logic/BP_BlockHUD.OpticB15@ session) 48.0))
        (set @self.CheckLensFrame17N@ false)
        (@KismetSystemLibrary.PrintString@ "17N.Repair.PanelsFLBR" false true))
     (if (and hood17n (not (@self.HoodArmed17N@)))
        (set @self.HoodArmed17N@ true)
        '''+save+'''
        (set @/Game/Logic/BP_BlockHUD.OpticF15@ session -1.0)
        (@KismetSystemLibrary.PrintString@ "17N.Repair.KeepLenses" false true))
     (if (and (not hood17n) (@self.HoodArmed17N@))
        (set @self.HoodArmed17N@ false)
        '''+put+'''
        (set @/Game/Logic/BP_BlockHUD.OpticF15@ session -1.0)
        (set @/Game/Logic/BP_BlockHUD.OpticB15@ session -1.0)
        (@KismetSystemLibrary.PrintString@ "17N.Repair.LensesRestored" false true)
        (if (and (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonRepair") (@/Game/Logic/BP_BlockHUD.BrokenFL15@ session) (@/Game/Logic/BP_BlockHUD.BrokenBR15@ session) (not (@/Game/Logic/BP_BlockHUD.BrokenFR15@ session)) (not (@/Game/Logic/BP_BlockHUD.BrokenBL15@ session)))
           (set @self.CheckLensFrame17N@ true)
           (@KismetSystemLibrary.PrintString@ "17N.Repair.PreservedFLBR" false true)))
     (bind road17n (and (== (@/Game/Logic/BP_BlockHUD.UseMode@ session) 3) (not (@/Game/Logic/BP_BlockHUD.NavOpen@ session)) (<= (@/Game/Logic/BP_BlockHUD.PumpTime14@ session) 0.0)))
     (bind steerProof17n (and (@self.ProbeSignals17N@) road17n))
     (bind trialRight17n (and steerProof17n (not (@self.SignalStep17N@)) (== (@/Game/Logic/BP_BlockHUD.Blink14@ session) -1) (> (- now (@/Game/Logic/BP_BlockHUD.BlinkAt14@ session)) 1.18)))
     (bind trialOff17n (and steerProof17n (@self.SignalStep17N@) (not (@self.SignalEnd17N@)) (== (@/Game/Logic/BP_BlockHUD.Blink14@ session) 1) (> (- now (@/Game/Logic/BP_BlockHUD.BlinkAt14@ session)) 1.46)))
     (bind arrowLeft17n (or (@PlayerController.IsInputKeyDown@ pc17 (struct :@KeyName@ "Left")) (@PlayerController.WasInputKeyJustPressed@ pc17 (struct :@KeyName@ "Left"))))
     (bind arrowRight17n (or (@PlayerController.IsInputKeyDown@ pc17 (struct :@KeyName@ "Right")) (@PlayerController.WasInputKeyJustPressed@ pc17 (struct :@KeyName@ "Right")) trialRight17n trialOff17n))
     (if (and road17n arrowLeft17n (not arrowRight17n) (not (@self.LeftArrow17N@)))
        (set @/Game/Logic/BP_BlockHUD.FakeLeft14@ session true)
        (@KismetSystemLibrary.PrintString@ "17N.Input.Left" false true))
     (if (and road17n arrowRight17n (not arrowLeft17n) (not (@self.RightArrow17N@)))
        (set @/Game/Logic/BP_BlockHUD.FakeRight15@ session true)
        (if trialRight17n (set @self.SignalStep17N@ true))
        (if trialOff17n (set @self.SignalEnd17N@ true))
        (@KismetSystemLibrary.PrintString@ "17N.Input.Right" false true))
     (set @self.LeftArrow17N@ arrowLeft17n)
     (set @self.RightArrow17N@ arrowRight17n)
     (if (and steerProof17n (@self.SignalStep17N@) (not (@self.SignalSent17N@)) (== (@/Game/Logic/BP_BlockHUD.Blink14@ session) 1) (>= (@/Game/Logic/BP_BlockHUD.OpticF15@ session) 8.0) (>= (@/Game/Logic/BP_BlockHUD.OpticB15@ session) 8.0))
        (set @self.SignalSent17N@ true)
        (@KismetSystemLibrary.PrintString@ "17N.Indicator.LtoR.BothPanels" false true))
     (if (and steerProof17n (@self.SignalEnd17N@) (== (@/Game/Logic/BP_BlockHUD.Blink14@ session) 0) (< (@/Game/Logic/BP_BlockHUD.OpticF15@ session) 4.0))
        (set @self.ProbeSignals17N@ false)
        (@KismetSystemLibrary.PrintString@ "17N.Indicator.Cancelled" false true))
''').replace('@',chr(96))

def patch(s):
    if '17N.Repair.KeepLenses' in s:
        validate(s)
        return s
    def before(s,marker,content):
        marker=marker.replace('@',chr(96))
        assert s.count(marker)==1,marker
        assert content.count('(')==content.count(')'),content
        return s.replace(marker,content.replace('@',chr(96))+marker)
    s=before(s,'       (set @self.Standby17@ true)', '''       (set @self.ProbeHood17N@ (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonRepair"))
       (set @self.ProbeSignals17N@ (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonPilot14"))
''')
    s=before(s,'    (if (@self.HeroValid17@)\n       (@Actor.SetActorHiddenInGame@ (@/Game/Logic/BP_BlockHUD.Denis@ session) true)', changes())
    validate(s)
    return s

def validate(s):
    for k in ('17N.Repair.KeepLenses','17N.Repair.PreservedFLBR','17N.Repair.PanelsFLBR','17N.Indicator.LtoR.BothPanels','17N.Indicator.Cancelled'):
        assert s.count(k)==1,k
    for p in CORNERS:
        assert s.count('self.SavedLens'+p+'17N')==2,p
        assert 'BP_BlockHUD.Broken'+p+'15' in s,p
    assert s.count('(')==s.count(')')

if __name__=='__main__':
    root=Path(__file__).resolve().parent.parent
    s=(root/'start17n/YardDriver17.dsl').read_text('utf-8-sig')
    a=patch(s)
    assert a==patch(a)
    print('Driver lamp delta',len(a)-len(s))
