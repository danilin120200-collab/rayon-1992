"""17P standalone test -RayonRoad17P, 1280x720, 30 Hz, 23 seconds.
Driver boards normally. Place at rest once, then use gas, brake and reverse
inputs only. No injected speed or gear, no post-start position changes.
TestBack would also turn the car; ProofReverse feeds just the S branch.
The driver-side wheels cross the 19.3 cm CityHull15_98 stoop in both directions.
"""
import re,sys
from pathlib import Path

def emit(s):
    s=re.sub(r'\$([A-Za-z0-9_]+)',r'(@/Game/Logic/BP_BlockHUD.\1@ session)',s)
    s=re.sub(r'!([A-Za-z0-9_]+)',r'@/Game/Logic/BP_BlockHUD.\1@ session',s)
    s=re.sub(r'#([A-Za-z0-9_]+)',r'(@self.\1@)',s)
    s=re.sub(r':=([A-Za-z0-9_]+)',r'@self.\1@',s)
    s=re.sub(r'\(([MAKS])\.(\w+)',lambda m:'(@'+dict(M='KismetMathLibrary',A='Actor',K='KismetSystemLibrary',S='KismetStringLibrary')[m[1]]+'.'+m[2]+'@',s)
    s=s.strip('\n')+'\n'
    assert s.count('(')==s.count(')'),s.count('(')-s.count(')')
    return s.replace('@',chr(96))

def patch(s):
    if '"17P.Road.Sample"' in s:return s
    def before(anchor,block):
        nonlocal s
        anchor=anchor.replace('@',chr(96))
        assert s.count(anchor)==1,anchor
        s=s.replace(anchor,emit(block)+anchor)
    # StepP 0..13 belongs to WalkP. Negative and normal values are untouched.
    before('(set @self.TimeFilmF@ now)',"""
  (if (and (K.ParseParam (K.GetCommandLine) "RayonRoad17P") (not #LookP) (not #FilmVector17P))
    (set :=StepP 41))
""")
    before('(set @self.GroundLast17@ (- zz half134))',"""
 (if (>= #StepP 41)
   (bind roadT17P (- now #TimeFilmF))
   (set !Photo true)
   (set !AutoMode 9)
   (set !TestTimer 70.0)
   (if (and (== #StepP 41) (> roadT17P 1.13))
     (set :=StepP 42)
     (A.K2_SetActorLocationAndRotation pawn (-367.0 24.0 97.0) (M.MakeRotator 0.0 0.0 0.0) false true)
     (@Controller.SetControlRotation@ pc17 (M.MakeRotator 0.0 0.0 0.0))
     (set !MoveYaw 0.0) (set !HeadingSet true)
     (set !Goal (-635.0 45.0 145.0)) (set !LeavePoint (-224.0 -16.0 89.0)))
   (if (and (== #StepP 42) (> roadT17P 1.91))
     (set !TriggerUse true) (set :=StepP 43))
   (if (and (== #StepP 43) driving17)
     (set :=StepP 44)
     (A.K2_SetActorLocationAndRotation $Saloon (-2535.0 16785.0 -0.2) (M.MakeRotator 0.0 0.0 -90.0) false true)
     (set :=DemoStart17P now)
     (K.PrintString "17P.Road.Begin" false true))
   (if (and driving17 (>= #StepP 44))
     (bind roadDelta17P (- now #DemoStart17P))
     (bind roadFrame17P (A.GetTransform $Saloon))
     (bind roadPos17P (A.K2_GetActorLocation $Saloon))
     (bind (roadX17P roadY17P roadZ17P) (M.BreakVector roadPos17P))
     (if (and (== #StepP 44) (> roadDelta17P 0.42)) (set :=StepP 45))
     (if (and (== #StepP 45) (> roadY17P 17665.0)) (set :=StepP 46))
     (if (and (== #StepP 46) (< (M.Abs $EngineSpeed) 1.0))
       (set :=StepP 47) (set :=ShotVector17P (+ now 0.67))
       (K.PrintString "17P.Road.Stop" false true))
     (if (and (== #StepP 47) (> now #ShotVector17P)) (set :=StepP 48))
     (if (and (== #StepP 48) (< roadY17P 16960.0)) (set :=StepP 49))
     (set !TestGas (and (== #StepP 45) (< $EngineSpeed 267.0)))
     (set !TestBrake (or (== #StepP 46) (== #StepP 49)))
     (set !ProofReverse (and (== #StepP 48) (> $EngineSpeed -256.0)))
     (bind roadNear17P (< (M.Abs (- roadY17P 17300.0)) 320.0))
     (bind roadWheel17P (and roadNear17P (== #StepP 45)))
     (bind roadLong17P (and roadNear17P (== #StepP 48)))
     (bind roadEye17P (M.SelectVector (-127.0 162.0 51.0) (M.SelectVector (-18.0 -484.0 83.0) (14.0 151.0 81.0) roadLong17P) roadWheel17P))
     (bind roadAim17P (M.SelectVector (-139.0 70.0 31.0) (M.SelectVector (0.0 0.0 74.0) (0.0 75.0 85.0) roadLong17P) roadWheel17P))
     (set !Goal (M.TransformLocation roadFrame17P roadEye17P))
     (set !LeavePoint (M.TransformLocation roadFrame17P roadAim17P))
     (if (> now #StartP)
       (set :=StartP (+ now 0.12))
       (K.PrintString "17P.Road.Sample" false true)
       (K.PrintString (S.Conv_VectorToString roadPos17P) false true)
       (K.PrintString (S.Conv_VectorToString (M.MakeVector $EngineSpeed (M.Conv_IntToDouble $DrivenGear132) $Damage)) false true)
       (K.PrintString (S.Conv_VectorToString (M.MakeVector #Lift17PFrontL #Lift17PRearL roadDelta17P)) false true)
       (K.ExecuteConsoleCommand "Shot"))
     (if (and (== #StepP 49) (< (M.Abs $EngineSpeed) 1.0))
       (set :=StepP 50) (set :=ShotVector17P (+ now 0.72)))
     (if (and (== #StepP 50) (> now #ShotVector17P))
       (K.PrintString "17P.Road.End" false true)
       (K.ExecuteConsoleCommand "Quit")))
   (if (> roadT17P 18.0)
     (K.PrintString "17P.Road.Timeout" false true)
     (K.ExecuteConsoleCommand "Quit")))
""")
    return s

def inspect(log):
    lines=[x.rsplit(']',1)[-1].strip() for x in log.splitlines() if 'LogBlueprintUserMessages:' in x]
    samples=[]
    for i,l in enumerate(lines):
        if l=='17P.Road.Sample':
            vs=[[float(v) for v in re.findall(r'[XYZ]=\s*([-+\d.eE]+)',line)] for line in lines[i+1:i+4]]
            assert len(vs)==3 and all(len(v)==3 for v in vs),vs
            samples.append(sum(vs,[]))
    assert samples,'Road17P samples missing'
    print('sample count',len(samples),'range Y',min(s[1] for s in samples),max(s[1] for s in samples),'damage',min(s[5] for s in samples),max(s[5] for s in samples))
    for sign in [1,-1]:
        phase=[s for s in samples if s[3]*sign>10 and s[4]*sign>0]
        assert phase,'no motion in expected gear '+str(sign)
        peaks=[max(s[j] for s in phase) for j in (6,7)]
        print('sign',sign,'peak lift on front and rear left',peaks,'Y',[min(s[1] for s in phase),max(s[1] for s in phase)])
        assert min(peaks)>6 and min(s[1] for s in phase)<17070 and max(s[1] for s in phase)>17530
    assert max(s[5] for s in samples)-min(s[5] for s in samples)<0.001
    assert '17P.Road.End' in lines and '17P.Road.Timeout' not in lines and 'LogExit: Exiting' in log
    print('17P road events complete. Inspect the door and tyre PNGs separately.')

if __name__=='__main__':
    base=Path(__file__).resolve().parents[1]
    if len(sys.argv)>1:
        inspect((base/('run17_'+sys.argv[1]+'.log')).read_text('utf-8-sig',errors='replace'))
    else:
        original=(base.parent/'lab17/Rayon1992/SourceArt/YardDriver17.dsl').read_text('utf-8-sig')
        after=patch(original)
        assert patch(after)==after and after.count('(')==after.count(')')
        assert after.count('BP_BlockHUD.EngineSpeed` session ')==original.count('BP_BlockHUD.EngineSpeed` session ')
        print('17P optional road scenario:',len(after)-len(original),'characters')
