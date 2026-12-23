"""Confirm wire-only changes and measure the gap above every top floor window."""
from pathlib import Path
import numpy as np,json
p=Path(__file__).parent
def read(f):return json.loads(f.read_text('utf8'))
def layer(root,rec):
    with (root/(rec['key']+'.bin')).open('rb') as f:
        for name,n,t in rec['slots']:
            yield name,np.fromfile(f,'<f4',n*11).reshape(-1,11),np.fromfile(f,'<i4',t)
        assert not f.read(1)
old=p.parent/'homes17f'
rosters=read(old/'installed.json')['actors']
new=read(p/'manifest.json')['elements']
before=read(old/'manifest.json')['elements']
house=read(p.parent/'city15/city15.json')['residences']
report={}
for index,(a,b) in enumerate(zip(before,new)):
    assert a['slots']==b['slots'] and a['source']==b['source']
    original=[];moved=[]
    for (name,oldv,oldi),(k,newv,newi) in zip(layer(old,a),layer(p,b)):
        assert np.array_equal(oldi,newi)
        assert np.allclose(oldv[:,:2],newv[:,:2],atol=.00005)
        mask=abs(oldv[:,2]-newv[:,2])>.01
        if mask.any():
            original.extend(oldv[mask,2].tolist())
            moved.extend(newv[mask,2].tolist())
    assert min(original)>2.98 and max(original)<3.385
    height=(.59+2.84*house[index-4][6]) if index>=4 else 14.62
    top=height-(.57 if index>=4 else .495)
    assert min(moved)>top+.12 and max(moved)<height
    key='SM_'+a['key']
    matches=[r['name'] for r in rosters if r['mesh'].endswith(key)]
    report[b['key']]=dict(oldZ=[min(original),max(original)],newZ=[min(moved),max(moved)],clearance=min(moved)-top,actors=matches)
assert sum(len(row['actors']) for row in report.values())==20
print('20 houses, minimum ordinate',min(row['newZ'][0] for row in report.values()),'m, minimum sash gap',min(row['clearance'] for row in report.values()),'m.')
(p/'clearance.json').write_text(json.dumps(report,indent=2),encoding='utf8')
