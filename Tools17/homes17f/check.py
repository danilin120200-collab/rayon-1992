"""Validate 17F source meshes against the 0.16 actor inventory and cooked geometry contract."""
from pathlib import Path
import numpy as np
import json, hashlib, collections
p=Path(__file__).resolve().parent
def read(k):return json.loads(k.read_text(encoding="utf-8-sig"))
def layers(fn,slots):
    with fn.open("rb") as f:
        for name,n,t in slots:
            v=np.fromfile(f,'<f4',n*11).reshape(-1,11)
            ix=np.fromfile(f,'<u4',t).reshape(-1,3)
            assert len(v)==n and len(ix)*3==t and ix.max()<n and np.isfinite(v).all()
            yield name,v,ix
        assert not f.read(1)
man=read(p/'manifest.json')
old=read(p.parent/'actors16.json')
room=read(p.parent/'city15/city15.json')
assert len(man['prefabs'])==5
counts=collections.Counter()
result={}
for item in man['elements']:
    src=item['source']
    path=p/(item['key']+'.bin')
    assert item['key'].endswith(hashlib.sha256(path.read_bytes()).hexdigest()[:9])
    actors=[a for a in old if len(a)>8 and a[5] and (a[5].startswith('SM_City15_Split136_'+src+'_0_') or (a[5]=='SM_'+src and src.startswith('Zavodskaya15_')))]
    assert actors
    counts['houses']+=len(actors)
    n=0
    for name,v,ix in layers(path,item['slots']):
        assert np.allclose((v[:,3:6]**2).sum(axis=1),1.,atol=.0002),name
        tri=v[ix,:3]
        area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)
        assert area.min()>1e-8,(src,name,area.min())
        n+=len(ix)
    counts['unique_triangles']+=n
    counts['placed_triangles']+=n*len(actors)
    f=actors[0][5][3:]
    windows=0
    for name,v,ix in layers(p.parent/'city15'/(f+'.bin'),room['meshes'][f]):
        if name in ('Glass','Warm'):
            # Every original opaque triangle must be UV-contained within a 4x4 atlas tile.
            uv=v[ix,6:8]
            assert ((np.floor(uv*4).max(1)-np.floor(uv*4).min(1))==0).all(),src
            assert np.allclose(v[:,5],0)
            windows+=len(ix)//2
        if name=='PantryPane':counts['untouched_pane_quads']+=len(ix)*len(actors)//2
    if not src.startswith('Zavodskaya15_'):
        assert windows
        for a in actors:assert sum(k in ('M_Warm','M_Glass') for k in a[8])==2
        counts['room_houses']+=len(actors)
        counts['room_panes']+=len(actors)*windows
    result[src]=dict(triangles=n,interior_panes=windows,parents=[a[0] for a in actors])
assert counts['houses']==20 and counts['room_houses']==13
(p/'geometry-check.json').write_text(json.dumps({'inventory':'actors16.json','planned':dict(counts),'matches':result},indent=2),encoding='utf8')
print(dict(counts))
