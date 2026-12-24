"""Verify run provenance and report observable events. This does not certify visual quality."""
from pathlib import Path
import re, json, hashlib, sys, runpy
w=Path(__file__).resolve().parent
proof=w.parent/'lab17/QA/0.17/17P'
requirements={
'Vector17P':['17P.Mill.Start','17P.Mill.Stop'],
'WalkP':['Climb.Land','17P.Bench.Around','17P.Bench.Ready','Hero17.Anim.A17_BenchC','17P.Bench.Exit','17P.Grip.PalmErrorCm','17P.Yard.End'],
'Shift':['Hero17.Anim.A17_ShiftP','17P.FM.Queued','17P.FM.Resume','Hero17.Anim.A17_RadioC'],
'Road17P':['17P.Road.End','17P.Deck.Mounted','17P.Deck.Off','17P.Shift.Done'],
'Wash134':['Test.Wash134','17P.Sink.Center','Hero17.Anim.A17_WashCP','Hero17.Anim.A17_BrushCP','17C.Face.Restored'],
'Move134':['Motion134.Squat','Motion134.Pass','Motion134.Upright','Hero17.Anim.A17_LowerP','Hero17.Anim.A17_CrouchP','Hero17.Anim.A17_CrouchWalkP','Test.Move134'],
'Apple17C':['NPC17.Viktor.Take','Fruit.Given','Test17C.Transfer','17P.Neighbor.Rest'],
'Given':['Slot14.Restored.1','17P.Neighbor.Rest'],
'Props14':['17P.Bench.Fracture','Props14.NoSeat'],
'Parkour132':['Climb.Land','Test.Parkour132','Hero17.Anim.A17_ClimbC','17P.Grip.PalmErrorCm'],
'Balcony134':['Hero17.Anim.A17_ClimbC','Climb.Land','Test.Balcony134'],
'Air15':['Balcony133.Catch','Hero17.Anim.A17_ClimbC','Climb.Land','Test.Air15'], 'Trees16':['Test16.Trees16'], 'Pace':['17P.Shift.FromTo'], 'Gate':['17P.Beam.ThresholdCm'], 'Deck':['17P.Deck.Mounted','17P.Deck.Off'],
}
def check(name,runid='p2'):
    log=w/('run17_'+runid+name+'.log')
    if not log.exists():return
    s=log.read_text('utf-8-sig',errors='replace')
    events=[i.split('] ',1)[-1].strip() for i in s.splitlines() if i.startswith('LogBlueprintUserMessages:')]
    obs={x:events.count(x) for x in requirements[name]+['17P.Roots.Bound','17P.Lever.Bound']}
    warn=re.findall(r'(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed|.*?Failed to compile Material|.*?Failed to load /Game/|.*?Can.t find file for asset).*$',s)
    issues=[x for x,v in obs.items() if not v]
    if name=='Parkour132' and obs['Climb.Land']!=2:issues.append('expected both garage and porch')
    if name=='Shift' and not issues and not (events.index('17P.FM.Queued') < events.index('17P.FM.Resume')):issues.append('FM queue order')
    if 'LogExit: Exiting' not in s:issues.append('incomplete')
    if 'CheckP2' not in s and 'checkp2' not in s.lower():issues.append('missing unpack path in log')
    if name=='Given' and 'NPC17.Viktor.Take' in events:issues.append('replayed receive on save load')
    if warn:issues.append('script or asset error')
    if name=='Vector17P' and 'all audio being disabled' in s:issues.append('no audio')
    n=len(list((log.with_suffix('')/'Saved/Screenshots/Windows').glob('*.png')))
    data=dict(captureCount=n,logSHA256=hashlib.sha256(log.read_bytes()).hexdigest(),events=obs,issues=issues)
    if not n and name!='Pace':issues.append('no captures')
    if name=='Vector17P':
        audio=[line for line in s.splitlines() if line.startswith('LogAudio:') and 'VectorMill17P' in line]
        data['millAudio']={k:sum(k in line for line in audio) for k in ('Playing AudioComponent','Stopping AudioComponent')}
        if not all(data['millAudio'].values()):issues.append('missing mill mixer events')
    if name in ('Shift','Gate','Deck','Pace'):
        data['vehicle']=runpy.run_path(str(w/'vaz17p/qa.py'))['inspect'](name,s)
        issues.extend(data['vehicle']['errors'])
    if name=='Road17P':
        try:runpy.run_path(str(w/'vaz17p/roadtest.py'))['inspect'](s)
        except AssertionError:issues.append('check wheel and reverse samples')
    for key in ('17P.Yard.End','17P.Bench.Exit','17P.Sink.Center','17P.Grip.PalmErrorCm'):
        pts=[events[i+1] for i,x in enumerate(events[:-1]) if x==key]
        if pts:data[key]=pts[:12]
    if name in ('WalkP','Parkour132','Balcony134','Air15'):data['additionalAirGrab']=events.count('17P.Grip.Air')
    print(name,n,issues or 'ok')
    return data
results={key:q for key in requirements if (q:=check(key))}
if '--write' in sys.argv:
    proof.mkdir(exist_ok=True,parents=True)
    (proof/'runtime.json').write_text(json.dumps(results,indent=2,ensure_ascii=True)+'\n','utf-8')
