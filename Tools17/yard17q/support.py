"""Second check: constrain support through the last loaded frame, then ease out of contact."""
from pathlib import Path
import runpy
emit=runpy.run_path(str(Path(__file__).parent.parent/'yard17p/patch.py'))['emit']
def adjust(d):
    assert d.count('(/ 23.0 (`KismetMathLibrary.FMax` (`KismetMathLibrary.VSize` errP)')==1
    d=d.replace('(/ 23.0 (`KismetMathLibrary.FMax` (`KismetMathLibrary.VSize` errP)','(/ 31.0 (`KismetMathLibrary.FMax` (`KismetMathLibrary.VSize` errP)')
    x=d.splitlines()
    def ln(s):
        i,=[j for j,t in enumerate(x) if s in t]
        return i
    # In test only, remove the takeoff car from the landing zone once both feet are on deck.
    x[ln('(bind leavingQ ')]+='\n'+emit("""       (if (and leavingQ (< $VaultT 0.06) (K.ParseParam (K.GetCommandLine) "RayonClear17Q"))
          (A.K2_SetActorLocationAndRotation $Saloon (-130.0 626.0 -0.2) (M.MakeRotator 0.0 0.0 -90.0) false true)
          (K.PrintString "17Q.Check.ClearStreet" false true))""")
    # Keep measuring distances through the release too. Jump support ends when the fingers unfold.
    i=ln('"17Q.Grip.PalmErrorCm"')
    x[i]=emit("""          (if (and leavingQ (> $VaultT 0.402))
             (K.PrintString "17Q.Release.PalmErrorCm" false true)
             (else (K.PrintString "17Q.Grip.PalmErrorCm" false true)))""")
    return '\n'.join(x)+'\n'
