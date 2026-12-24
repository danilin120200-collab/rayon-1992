"""Collect real runtime evidence without mixing fixed-time tests with render measurements."""
from pathlib import Path
import math,json,sys,re
w=Path(__file__).parent
def read(n):
    p=w/('run17_'+n)
    ts=p.with_suffix('.log').read_text('utf-8-sig',errors='ignore').splitlines()
    assert any('LogExit: Exiting' in t for t in ts),n
    issues=[t for t in ts if re.search(r'LogScript: Warning|: Error: |Fatal error|Assertion failed|Blueprint Runtime Error',t)]
    assert not issues,(n,issues[:2])
    def events(t):
        return [k for k,s in enumerate(ts) if t in s and 'LogBlueprintUserMessages:' in s]
    def points(t):
        match=[re.search(r'X=(-?[\d.]+) Y=(-?[\d.]+) Z=(-?[\d.]+)',ts[k+1]) for k in events(t)]
        return [[float(v)for v in m.groups()]for m in match if m]
    res={'screenshots':len(list(p.rglob('ScreenShot*.png'))),'exit':'clean'}
    res['markers']={k:len(events(k)) for k in ['Video.Preset3','17Q.Bundle.Bound','A17_LockerTakeQ','A17_LockerStoreQ','17Q.Locker.Grip','Kit.Gloves','17N.Horn.On','17N.Horn.Release','17Q.Horn.IndexDelta','17Q.Check.ClearStreet','A17_ClimbQ','A17_DismountQ','Climb.Land','Balcony133.Leave','17Q.Depot.Cashier','Car.Open','Car.Drive','Nav.Open','Video.Saved']if events(k)}
    for t in ('17Q.Deck','17Q.Street','17Q.Depot.Cashier','17Q.Horn.IndexDelta','17Q.Grip.PalmErrorCm','17Q.Release.PalmErrorCm'):
        pts=points(t)
        if pts:res[t]=pts
    if points('17Q.Grip.PalmErrorCm'):
        res['peak_grip_cm']=round(max(math.dist(p,[0,0,0]) for p in points('17Q.Grip.PalmErrorCm')),3)
    print(n,res['screenshots'],res.get('peak_grip_cm'),res.get('17Q.Street'),res.get('17Q.Depot.Cashier'))
    return res
if __name__=='__main__':
    data={n:read(n) for n in sys.argv[1:]}
    (w/'runtime17q.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
