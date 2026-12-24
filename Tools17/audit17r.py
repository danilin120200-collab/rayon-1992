"""Collect verified branch events and world-space contacts from the actual archive."""
import json,re,sys
from pathlib import Path
w=Path(__file__).parent
def run(case):
    folder=w/('run17_'+case)
    log=folder.with_suffix('.log').read_text('utf-8-sig',errors='replace')
    package='CheckR2' if case.startswith('r2') else 'CheckR'
    assert all(mark in log for mark in ('LogExit: Exiting','Video.Preset3','/delivery17/'+package+'/')),case
    assert not re.search(r'LogScript: Warning|: Error: |Blueprint Runtime Error|Assertion failed|Fatal error|Nail.AttachFailed|Accessed None',log),case
    lines=[line.strip().split('] ')[-1] for line in log.splitlines() if 'LogBlueprintUserMessages:' in line]
    markers={}
    contacts={}
    for i,line in enumerate(lines):
        if line.startswith(('17R.','17Q.Locker.','17N.Horn.','17P.Shift.','Gate15.','Car.','Test.','17Q.Depot.Cashier','17Q.Deck','17Q.Street','Climb.Land','FM135.','17Q.Bundle.','17Q.Grip.PalmErrorCm','Balcony133.')) or re.search(r'A17_\w+R$',line):
            markers[line]=markers.get(line,0)+1
            if i+1<len(lines):
                pt=re.search(r'X=(-?[\d.]+) Y=(-?[\d.]+) Z=(-?[\d.]+)',lines[i+1])
                if pt:contacts.setdefault(line,[]).append(list(map(float,pt.groups())))
    assert markers,case
    return dict(package=package,exit='clean',shots=len(list(folder.rglob('ScreenShot*.png'))),events=markers,contacts=contacts)
if __name__=='__main__':
    data={name:run(name) for name in sys.argv[1:]}
    print({name:s['shots'] for name,s in data.items()})
    print('total',sum(s['shots'] for s in data.values()))
    dest=w.parent/'lab17/QA/0.17/17R'
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'runtime.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n','utf8')
