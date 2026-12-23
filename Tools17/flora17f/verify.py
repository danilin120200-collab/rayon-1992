"""Independent preflight. Use the Python bundled with Blender, or Python + numpy."""
from pathlib import Path
import numpy as np
import collections,json,hashlib
folder=Path(__file__).resolve().parent
for py in [folder/'grow.py',folder.parent/'flora17f.py']:
    compile(py.read_text('utf8'),str(py),'exec')
district=json.loads((folder/'sites.json').read_text('utf8'))
state=json.loads((folder/'geometry.json').read_text('utf8'))
assert len(state['models'])==62
state['placements']={label:asset for label,asset in district['targets'].items() if asset.startswith(('Canopy16','Hedge16','Sward16'))}
counts=collections.Counter(state['placements'].values())
print(len(counts),len(state['placements']))
assert len(counts)==38
state['plans']={}
state['target']={}
tally=collections.Counter()
by_asset={}
for part,layers in state['models'].items():
    path=folder/(part+'.bin')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==state['files'][part],part
    points=[]
    with path.open('rb') as f:
        for slot,n,nt in layers:
            assert slot in district['materials'] and nt%3==0 and n>=3
            p=np.fromfile(f,'<f4',n*11).reshape(-1,11)
            t=np.fromfile(f,'<u4',nt).reshape(-1,3)
            assert len(p)==n and len(t)*3==nt and t.max()<n and np.isfinite(p).all()
            assert np.allclose(np.linalg.norm(p[:,3:6],axis=1),1.,rtol=.0002),part
            assert np.min(p[:,8:])>=0. and np.max(p[:,8:])<=1.,part
            if slot in ['Flora16Spray','Flora16Short','Flora16Hedge','Flora16Under']:
                assert p[:,6:8].min()>=0 and p[:,6:8].max()<=1
            q=p[t,:3]
            area=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)
            assert np.all(area>1e-10),part
            if slot=='Flora16Short' and 'Far' not in part:
                assert np.allclose(p[::2,2],.071) and np.all(p[1::2,2]>.077)
            points.append(p[:,:3])
        assert not f.read(1)
    pts=np.vstack(points)
    by_asset[part]=dict(min=pts.min(axis=0).tolist(),max=pts.max(axis=0).tolist(),tris=sum(t//3 for _,n,t in layers))
assert len(set(state['files'].values()))==len(state['models'])
used=set()
for old,n in counts.items():
    key=old.replace('16','17F')
    if key.startswith('Canopy'):
        if key.endswith(('Timber','Leaves')):
            high=[key]
        else:
            high=[key+'Timber',key+'Leaves']
        low=[s.replace('Leaves','FarLeaves').replace('Timber','FarTimber') for s in high]
        screen=.385
    else:
        high=[key]
        low=[key+'Far']
        screen=.206 if key.startswith('Hedge') else .435
    used.update(high+low)
    def slots(parts):
        return [s for part in parts for s,nv,nt in state['models'][part]]
    assert slots(high)==district['models'][old]['slots'] and slots(high)[:len(slots(low))]==slots(low),old
    ts=[sum(by_asset[p]['tris'] for p in parts) for parts in (high,low)]
    assert ts[0]>ts[1] and ts[0]<=30000
    for lod in range(2):
        tally['lod'+str(lod)]+=n*ts[lod]
        tally['old_lod'+str(lod)]+=n*district['models'][old]['tris'][lod]
    plan=dict(high=high,low=low,screen=screen,tris=ts)
    state['plans'][old]=plan
    signature=json.dumps([plan,[state['files'][s] for s in high+low]],sort_keys=True)
    state['target'][old]=key+'_'+hashlib.sha256(signature.encode()).hexdigest()[:10]
assert used==set(state['models'])
tally['trees']=sum(n for k,n in counts.items() if k.startswith('Canopy') and not k.endswith('Leaves'))
tally['shrubs']=sum(n for k,n in counts.items() if k.startswith('Hedge'))
tally['plots']=sum(n for k,n in counts.items() if k.startswith('Sward'))
tally['actors']=sum(counts.values())
tally['meshes']=len(counts)
for bed in state['verge'].values():tally.update(bed)
state['counts']=dict(tally)
state['bounds']=by_asset
print(tally)
(folder/'verified.json').write_text(json.dumps(state,indent=2),'utf8')
