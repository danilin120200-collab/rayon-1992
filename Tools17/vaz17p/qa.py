"""Read Win64 logs, never launch the engine. Usage: python -B qa.py p1 [Shift Deck Gate Pace].
Only verifies the logged events. The gate route teleports to fixed points, Deck sets
speed and Gears supplies a test sequence. Pace alone checks the HUD gear source.
"""
import json, math, re, statistics, sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1]
CASES={'Shift':'RayonGears17P','Deck':'RayonDeck17P','Gate':'RayonGate17P','Pace':'RayonPace'}
VEC=re.compile(r'X=\s*([-+\d.eE]+)\s+Y=\s*([-+\d.eE]+)\s+Z=\s*([-+\d.eE]+)')
PAIR='17P.Shift.FromTo'
DONE='17P.Shift.Done'
GRIP='17P.Shift.KnuckleDelta'
CLIP='Hero17.Anim.A17_ShiftP'
BAR='17P.Beam.ThresholdCm'
ON,OFF='17P.Deck.Mounted','17P.Deck.Off'
BAD=re.compile(r'LogScript: (?:Warning|Error)|(?:^|\s)Log\w+: Error:|Fatal error:|Failed to compile Material|Failed to load /Game/|Can.t find file for asset|Assertion failed|Accessed None',re.M)
def inspect(name,text):
    err=[]; notes=[]
    def check(ok,msg):
        if not ok:err.append(msg)
    cmd=' '.join(s for s in text.splitlines() if 'command line:' in s.lower() or 'commandline:' in s.lower())
    if cmd:
        check('-'+CASES[name] in cmd,'wrong command')
        check(not any('-'+sw in cmd for k,sw in CASES.items() if k!=name),'conflicting route options')
    else:notes.append('command line not recorded')
    check('LogExit: Exiting' in text,'no normal exit')
    errors=BAD.findall(text)
    check(not errors,'runtime errors '+str(errors[:3]))
    # Exact PrintString payloads only, not command line tokens or asset names.
    lines=[line.rsplit(']',1)[-1].strip() for line in text.splitlines() if 'LogBlueprintUserMessages:' in line]
    lines=[line.removeprefix('LogBlueprintUserMessages:').strip() for line in lines]
    check(lines.count('17P.Lever.Bound')==1,'lever not bound exactly once')
    data=dict(case=name,completed=text.count('LogExit: Exiting'),errors=err,limits=notes)
    pairs=[]; blocks=[]; deck=[]; gate=[]; active=False
    for i,line in enumerate(lines):
        if line==PAIR:
            check(not active,'overlapping gear requests')
            try:pair=[int(v) for v in lines[i+1:i+3]]
            except ValueError:pair=[]
            check(len(pair)==2 and len(set(pair))==2 and all(-1<=v<=4 for v in pair),'bad gear pair')
            if pairs and pair and pairs[-1]:check(pairs[-1][-1]==pair[0],'broken gear chain')
            pairs.append(pair);blocks.append([]);active=True
        elif line==DONE:
            check(active,'completion without start');active=False
        elif line in (GRIP,ON,OFF,BAR):
            m=VEC.search(lines[i+1]) if i+1<len(lines) else None
            if not m:err.append('missing vector after '+line);continue
            co=[float(x) for x in m.groups()]
            check(all(math.isfinite(x) for x in co),'nonfinite vector')
            if line==GRIP:
                if active:blocks[-1].append(math.hypot(*co))
                else:err.append('orphan knuckle sample')
            elif line==BAR:gate.append(co)
            else:deck.append([line.split('.')[-1],*co])
    data.update(gears=pairs,shiftClipStarts=lines.count(CLIP),shiftCompletions=lines.count(DONE))
    if name in ('Shift','Pace'):
        check(lines.count(CLIP)>0,'shift animation not started')
        check(not active and len(pairs)==lines.count(DONE),'not all requested shifts finished')
    if name=='Shift':
        check(pairs==[[0,1],[1,2],[2,3],[3,4],[4,0],[0,-1]],'missing or wrong synthetic gear transition')
        check(lines.count(CLIP)==len(pairs),'expected separated clip starts')
        data['rightKnuckleCm']=[[len(b),round(min(b),2),round(statistics.median(b),2),round(max(b),2)] if b else [] for b in blocks]
        check(all(len(b)>=2 for b in blocks),'insufficient knuckle samples')
        check(all(2<statistics.median(b)<8 for b in blocks if b),'median knuckle distance outside expected envelope')
        if any(max(b)>10 for b in blocks if b):notes.append('inspect reach timing, peak exceeds 10 cm')
        notes.append('synthetic gears, knuckle-to-knob count/min/median/max in cm, expected ~4.8, no fingertip contact proof')
    elif name=='Gate':
        data['gapCm_carX_carY']=gate
        check(len(gate)==2,'expected one opening and one closing')
        for (gap,x,y),(expected,station) in zip(gate,[(128.35,-12198),(179.75,-12934)]):
            check(abs(x+3609)<1 and abs(y-station)<1 and abs(gap-expected)<1,'unexpected gate transition coordinates')
        notes.append('two trigger samples only, not exact 150/157 cm crossings or arm angle')
    elif name=='Deck':
        data['events']=deck
        check([d[0] for d in deck]==['Mounted','Off','Mounted','Off'],'expected two axle crossings')
        for (_,x,y,z),(lo,hi) in zip(deck,[(-4400,-4350),(-4610,-4525),(-4650,-4600),(-4860,-4770)]):
            check(lo<x<hi and abs(y-23568)<12,'unexpected axle crossing position')
        check(all(a[1]>b[1] for a,b in zip(deck,deck[1:])),'movement not monotone across island')
        notes.append('speed forced on fuel island, root coordinates only, cannot rule out damage or test stairs')
    else:
        data['paceMarkers']=[s for s in lines if s.startswith('Pace.')]
        check('Pace.Start' in lines and 'Pace.Fast' in lines,'missing normal acceleration route')
        check([0,1] in pairs and [1,2] in pairs,'no measured first and second gear')
        notes.append('automatic gear request and animation start only, inspect hands separately')
    return data
def main(argv):
    tag=argv[0] if argv else 'p1'
    ok=True
    for name in argv[1:] or CASES:
        path=BASE/('run17_'+tag+name+'.log')
        if not path.is_file():
            print(name,'MISSING',path.name);ok=False;continue
        row=inspect(name,path.read_text('utf-8-sig',errors='replace'))
        print('REVIEW' if row['errors'] else 'EVENTS_OK',json.dumps(row,ensure_ascii=True))
        ok=ok and not row['errors']
    return 0 if ok else 1
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
