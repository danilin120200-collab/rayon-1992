"""Read the E patch without re-export. Check consistency and the modified arm/jacket surfaces."""
from pathlib import Path
import numpy as np
import hashlib,json
here=Path(__file__).resolve().parent
r=json.loads((here/'parts.json').read_text('utf8'))
assert len(r)==62
assert len(set(v['label'] for v in r.values()))==62
for key,obj in r.items():
    p=here/(key+'.bin')
    assert p.stat().st_size==sum(n*44+t*4 for _,n,t in obj['layers']),key
    assert hashlib.sha256(p.read_bytes()).hexdigest()==obj['sha256'],key
    with p.open('rb') as f:
        for k,n,t in obj['layers']:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11).astype(float)
            t=np.fromfile(f,'<u4',count=t).reshape(-1,3)
            assert np.isfinite(v).all() and t.max()<n
            if ('Upper' in key or 'Guard' in key) and k=='FighterSkin09' or k=='VectorTwill15':
                a,b,c=v[t,:3].transpose(1,0,2)
                normals=np.cross(b-a,c-a)
                assert np.min(np.linalg.norm(normals,axis=1))>1.e-10,key
                assert not np.any((normals*v[t,3:6].sum(1)).sum(1)<-1.e-10),key
            if k=='KioskCard10':
                badge=v[:,1]<-1.50
                assert badge.sum()==25 and np.linalg.norm(v[badge,:3].mean(0)-[-.035814,-1.545549,1.432204])<.0001
print(len(r),'checked')
