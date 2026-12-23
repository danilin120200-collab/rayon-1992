"""A single, continuous pair of electric horns. Run install_fields before compiling YardDriver.
The capture-only -RayonHorn17N switch drives one long and one short press inside -RayonCockpit.
"""
from pathlib import Path
import math, struct, wave, hashlib
RATE=48000
DURATION=2
ASSET='Horn17N'

def synthesize(dest):
    # Preserve the measured fundamentals and principal partials of our old Horn14.
    # Integer cycles at both carrier and modulator frequencies. No repeated attacks.
    def sample(i):
        t=i/RATE
        s=math.sin
        a=math.tau*412*t+.076*s(math.tau*2.5*t)+.028*s(math.tau*11*t)
        b=math.tau*518*t+.091*s(math.tau*3*t)+.019*s(math.tau*9.5*t)
        low=.75*s(a)+1.0*s(2*a)+.62*s(3*a)+.33*s(4*a)+.18*s(5*a)+.08*s(6*a)
        high=.62*s(b)+.84*s(2*b)+.52*s(3*b)+.29*s(4*b)+.17*s(5*b)+.07*s(6*b)
        edge=.085*s(a+b)+.05*s(a+2*b)
        return round(25800*math.tanh(.37*(low+high+edge)))
    n=RATE*DURATION
    samples=[sample(i) for i in range(n)]
    assert samples[0]==sample(n)==0 and samples[-1]==sample(-1)
    assert max(map(abs,samples))<26000
    rms=[math.sqrt(sum(x*x for x in samples[i:i+4800])/4800) for i in range(0,n,4800)]
    assert max(rms)/min(rms)<1.07
    with wave.open(str(dest),'wb') as w:
        w.setparams((1,2,RATE,n,'NONE','not compressed'))
        w.writeframes(struct.pack('<%dh'%n,*samples))
    print('HORN17N PCM',min(rms),max(rms),hashlib.sha256(dest.read_bytes()).hexdigest())

def install_fields(driver):
    import unreal as u
    B=u.BlueprintEditorLibrary
    E=u.EditorAssetLibrary
    folder=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.parent/'work'/'cab17n'
    path='/Game/Sound/'+ASSET
    if not E.does_asset_exist(path):
        wav=folder/(ASSET+'.wav')
        synthesize(wav)
        task=u.AssetImportTask()
        for k,v in dict(filename=str(wav),destination_path='/Game/Sound',destination_name=ASSET,
                        automated=True,save=False,replace_existing=False,factory=u.SoundFactory()).items():
            task.set_editor_property(k,v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.imported_object_paths
    sound=E.load_asset(path)
    assert sound and isinstance(sound,u.SoundWave)
    sound.modify()
    if hasattr(u,'SoundAssetCompressionType') and hasattr(u.SoundAssetCompressionType,'PCM') and hasattr(sound,'set_sound_asset_compression_type'):
        sound.set_sound_asset_compression_type(u.SoundAssetCompressionType.PCM)
    sound.set_editor_property('looping',True)
    assert sound.get_editor_property('looping') and E.save_loaded_asset(sound,False)
    fields=set(map(str,B.list_member_variable_names(driver)))
    for k,t in [('Tone17N','audio'),('ToneOpen17N','bool'),('ToneUntil17N','double'),('ToneTest17N','double')]:
        if k not in fields:
            ty=B.get_object_reference_type(u.AudioComponent) if t=='audio' else B.get_basic_type_by_name(t)
            assert B.add_member_variable(driver,k,ty),k
    print('HORN17N READY',sound.get_path_name())

def patch(s):
    if 'ToneOpen17N' in s:
        assert 'Horn17N.Horn17N' in s
        return s
    gate='(bind now (@GameplayStatics.GetTimeSeconds@))'.replace('@',chr(96))
    assert s.count(gate)==1
    # Reserve the older pulse timer continuously before entering the car.
    # Gate input with the same checks as BP_BlockHUD, retaining user remaps.
    # Spawn a non-UI component, so pause suspends it with the world.
    insert="""
     (set @/Game/Logic/BP_BlockHUD.ToneAt14@ session (+ now 10.0))
     (bind canHorn17N (and (== (@/Game/Logic/BP_BlockHUD.UseMode@ session) 3)
                          (not (@/Game/Logic/BP_BlockHUD.NavOpen@ session))
                          (<= (@/Game/Logic/BP_BlockHUD.PumpTime14@ session) 0.0)
                          (> (@/Game/Logic/BP_BlockHUD.Gain134@ session) 0.0)))
     (if (and canHorn17N (@/Game/Logic/BP_BlockHUD.Cabin@ session) (== (@self.ToneTest17N@) 0.0))
        (set @self.ToneTest17N@ (@KismetMathLibrary.SelectFloat@ now -1.0 (or (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonHorn17N") (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonCabSweep17N")))))
     (bind testPhase17N (- now (@self.ToneTest17N@)))
     (if (and (> (@self.ToneTest17N@) 0.0) (@/Game/Logic/BP_BlockHUD.Cabin@ session)
              (>= testPhase17N 3.2) (< testPhase17N 4.68)
              (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonCabSweep17N"))
         (bind panSide17N (@KismetMathLibrary.SelectFloat@ -43.0 51.0 (< testPhase17N 4.0)))
         (bind turnSide17N (and (>= testPhase17N 3.63) (< testPhase17N 4.40)))
         (set @/Game/Logic/BP_BlockHUD.FreeLookEnd@ session (+ now 0.15))
         (set @/Game/Logic/BP_BlockHUD.LookSide@ session (@KismetMathLibrary.SelectFloat@ panSide17N 0.0 turnSide17N))
         (set @/Game/Logic/BP_BlockHUD.LookUp@ session (@KismetMathLibrary.SelectFloat@ (@KismetMathLibrary.SelectFloat@ -15.0 -36.0 turnSide17N) 0.0 (< testPhase17N 4.40))))
     (bind testPress17N (and (> (@self.ToneTest17N@) 0.0) (@KismetSystemLibrary.ParseParam@ (@KismetSystemLibrary.GetCommandLine@) "RayonHorn17N") (or (< testPhase17N 2.45) (and (> testPhase17N 3.0) (< testPhase17N 3.12)))))
     (if (and canHorn17N (or testPress17N (@/Game/Logic/BP_BlockHUD.FakeHorn14@ session)
              (@PlayerController.IsInputKeyDown@ pc17 (@/Game/Logic/BP_BlockHUD.BindG134@ session))
              (@PlayerController.WasInputKeyJustPressed@ pc17 (@/Game/Logic/BP_BlockHUD.BindG134@ session))))
        (set @/Game/Logic/BP_BlockHUD.FakeHorn14@ session false)
        (set @self.ToneUntil17N@ (@KismetMathLibrary.FMax@ (@self.ToneUntil17N@) (+ now (@KismetMathLibrary.SelectFloat@ 0.037 0.34 (@self.ToneOpen17N@))))))
     (if (and canHorn17N (< now (@self.ToneUntil17N@)))
        (if (not (@self.ToneOpen17N@))
            (if (not (@KismetSystemLibrary.IsValid@ (@self.Tone17N@)))
                (bind hornVoice17N (@GameplayStatics.SpawnSoundAtLocation@ "/Game/Sound/Horn17N.Horn17N" pos (struct :@Yaw@ 0.0) (* (@/Game/Logic/BP_BlockHUD.Gain134@ session) 0.52) 1.0))
                (set @self.Tone17N@ hornVoice17N))
            (if (@KismetSystemLibrary.IsValid@ (@self.Tone17N@))
                (@AudioComponent.AdjustVolume@ :@self@ (@self.Tone17N@) :@AdjustVolumeDuration@ 0.015 :@AdjustVolumeLevel@ 1.0)
                (@KismetSystemLibrary.PrintString@ "17N.Horn.On" false true))
            (set @self.ToneOpen17N@ true))
        (else
            (if (@self.ToneOpen17N@)
                (set @self.ToneOpen17N@ false)
                (set @self.ToneUntil17N@ now)
                (if (@KismetSystemLibrary.IsValid@ (@self.Tone17N@))
                    (@AudioComponent.AdjustVolume@ :@self@ (@self.Tone17N@) :@AdjustVolumeDuration@ 0.067 :@AdjustVolumeLevel@ 0.0)
                    (@KismetSystemLibrary.PrintString@ "17N.Horn.Release" false true)))
            (if (and (> now (+ (@self.ToneUntil17N@) 0.085)) (@KismetSystemLibrary.IsValid@ (@self.Tone17N@)))
                (@AudioComponent.Stop@ :@self@ (@self.Tone17N@)))))
""".replace('@',chr(96))
    assert insert.count('(')==insert.count(')')
    return s.replace(gate,gate+insert)
if __name__=='__main__':
    here=Path(__file__).parent
    synthesize(here/(ASSET+'.wav'))
    s=patch((here.parents[1]/'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf-8-sig'))
    assert s==patch(s)
