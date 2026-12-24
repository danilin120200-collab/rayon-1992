"""17R adapter. All changes are for the isolated cook, never for a live graph."""
import re
import hashlib
import nav
import startup

BASE = "71d0e7c426ab57f4d827e6ec20b96952809f5c01763f1e91707cfc4cb1b2b0d6"
FIELDS = {'int': ('NativeSave17S',), 'bool': ('NativeHideMini17S',),
          'double': ('NativeDrive17S', 'NativeY17S')}
TICK = chr(96)

def one(text, key, new):
    key, new = key.replace('@',TICK), new.replace('@',TICK)
    if text.count(key) != 1:
        raise ValueError(f'Unexpected UI boundary {key!r}')
    return text.replace(key,new)

def clean_aa(text):
    return re.sub(r'\(\x60KismetSystemLibrary.ExecuteConsoleCommand\x60 "r\.PostProcessAAQuality [345]"\)', '',text)

def make(source, profile='player'):
    if hashlib.sha256(source.encode()).hexdigest()!=BASE:
        raise ValueError("This adapter targets the 17R authoring graph. Another revision must be merged, not overwritten.")
    hud = clean_aa(nav.patch(startup.transform(source,profile=profile)))
    # User settings are owned by the shared runtime. Old scripted checks keep
    # their original three presets and separate RayonGraphics slot.
    legacy='(or (@self.NavTest@) (@self.WayTest@) (@self.NavReload@) (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonSaves14"))'
    old='(@GameplayStatics.DoesSaveGameExist@ "RayonGraphics" 0)'
    hud=one(hud,old,'(and '+legacy+' '+old+')')
    hud=one(hud,'(if (> (@self.QualityRequest@) 0)', '(if (and '+legacy+' (> (@self.QualityRequest@) 0))')
    # Reuse the game's manual save body byte-for-byte, including updates to
    # SlotNotice14/SlotName14*. Never regenerate or guess BP_YardOptions fields.
    prefix='(if (and (@self.SlotWrite14@) (> (@self.SlotRow14@) 0)'.replace('@',TICK)
    i=hud.index(prefix)
    level=0
    for tok in startup._TOKEN.finditer(hud,i):
        level+=int(tok.group()=='(')-int(tok.group()==')')
        if not level:break
    body=hud[i:tok.end()]
    if body.count('GameplayStatics.SaveGameToSlot')!=1 or 'StoryVersion' not in body:
        raise ValueError("Unknown manual save flow")
    # Route a native request on the next DrawHUD, also while paused.
    inject="""(if hudOK
    (if (and (> (@self.NativeSave17S@) 0) (<= (@self.NativeSave17S@) 5))
      (set @self.SlotRow14@ (@self.NativeSave17S@))
      (set @self.NativeSave17S@ 0)
      (set @self.SlotWrite14@ true)
      """+body.replace('Manual14','ViaMenu17S')+"""
    )
"""
    hud=one(hud,'(if hudOK\n',inject)
    hud=one(hud,'(bind miniOn (and ', '(bind miniOn (and (not (@self.NativeHideMini17S@)) ')
    hud=one(hud,'(event @self.ReceiveBeginPlay@','''(event @self.ReceiveBeginPlay@
(set @self.NativeY17S@ 1.0)
(set @self.NativeDrive17S@ 1.0)''')
    hud=one(hud,'(* 0.5085 mouseDX)','(* 0.5085 mouseDX (@self.NativeDrive17S@))')
    hud=one(hud,'(* 0.47475 mouseDY)','(* 0.47475 mouseDY (@self.NativeDrive17S@) (@self.NativeY17S@))')
    # Only the native session owns the pause keys and quality presets. The
    # original scripted test cases still drive the Blueprint menu independently.
    for name in ['heldMenu','pressLow','pressMid','pressMax']:
        pos=hud.index('(bind '+name+' ')+len('(bind '+name+' ')
        depth=0
        for t in startup._TOKEN.finditer(hud,pos):
            depth+=int(t.group()=='(')-int(t.group()==')')
            if not depth:break
        prefix='(and (or (@self.NavTest@) (@self.WayTest@) (@self.SlotTest14@) (@self.NavReload@)) '.replace('@',TICK)
        hud=hud[:pos]+prefix+hud[pos:t.end()]+')'+hud[t.end():]
    startup.begin_play(hud)
    for name in ['ReceiveBeginPlay','ReceiveTick','ReceiveDrawHUD','17S.Boot.Begin','Nav.Resume','World15.Visible']:
        if hud.count(name)!=1:raise ValueError(name)
    if 'r.PostProcessAAQuality' in hud or hud.count('GameplayStatics.SaveGameToSlot')!=source.count('GameplayStatics.SaveGameToSlot')+1:
        raise ValueError("Command count mismatch")
    return hud
