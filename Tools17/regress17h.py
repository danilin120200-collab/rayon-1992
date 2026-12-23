"""Validate packaged game traces. Time-locked runs are never treated as FPS measurements."""
from pathlib import Path
import json,re,hashlib
here=Path(__file__).parent
def check(name, minimum):
 d=here/('run17_'+name)
 log=d.with_suffix('.log').read_text('utf8',errors='replace')
 def values(rx):return sorted(set(re.findall(rx,log)))
 shots=sorted((d/'Saved/Screenshots/Windows').glob('*.png'))
 ids=values(r'17F\.(\w+)\.Bound')
 gear=values(r'17F\.Kit17F_(\w+)\.Equipped')
 faults=values(r'(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed|.*Failed to compile Material|.*Failed to load /Game/|.*Can.t find file for asset|.*Ensure condition failed).*')
 info=dict(route=name,spawn=ids,attachments=gear,shots=len(shots),errors=faults,hero=values(r'Hero17\.Anim\.(\w+)'),traceSHA256=hashlib.sha256(d.with_suffix('.log').read_bytes()).hexdigest())
 print(name,len(shots),len(ids),len(gear),len(faults))
 expected={'Hero17.Bound.Victor','NPC17.Viktor.Bound','NPC17C.Nina.Ready','17C.Fuel.Seam','17E.Neighbor.Optical','LogExit: Exiting','GTX 1650','Video.Preset3'}
 assert all(item in log for item in expected),[item for item in expected if item not in log]
 assert not faults and len(ids)==12 and len(gear)==24 and len(shots)>=minimum,info
 assert all(int(p.stem[10:])==i for i,p in enumerate(shots))
 return info
cases={'Gym132':8,'Works14':9,'Balcony134':9,'City15':5,'ClubF':225,'ForgeF':225,'Street':12,'Trees16':11,'Climb135':48}
checks=[check('h1'+k,n) for k,n in cases.items()]
(here/'regress17h.json').write_text(json.dumps(checks,indent=2)+'\n','utf8')
