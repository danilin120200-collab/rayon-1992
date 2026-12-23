"""Validate authored 17P buffers in artist coordinates; not an in-game screenshot check."""
import json,math
from editor import here,unpack

spec=json.loads((here/'assets.json').read_text('utf8'))
installed=(here/'installed.json')
actual=json.loads(installed.read_text('utf8')) if installed.exists() else {}
hits=[]
windows=[]
for key,entry in spec.items():
    buffers=list(unpack(key,entry))
    if key=='SplitWall17P':
        for k,slot in ((0,'Panel'),(4,'Oxide')):
            points,triangles=buffers[k]
            assert entry['layers'][k][0]==slot
            for tri in triangles:
                y,x,z=zip(*(points[t][:3] for t in tri))
                if min(y)>23.41 or max(y)<22.85 or max(z)<1.44 or min(z)>3.10:continue
                for cx in (-50.035,-44.125):
                    if min(x)<cx+.80 and max(x)>cx-.80:
                        hits.append([cx,slot,tri])
        if actual:assert actual[entry['label']]['mesh'].endswith('SM_'+key)
        continue
    for parent in entry['parents']:
        q=entry['positions'][parent]
        if actual:
            status=actual['Drape17P_'+parent]
            assert status['windows']==len(q) and status['mesh'].endswith('SM_'+key)
        windows+=q
    for verts,tris in buffers:
        for i,j,k in tris:
            a,b,c=(verts[p] for p in (i,j,k))
            u=[q-p for p,q in zip(a,b)]
            v=[q-p for p,q in zip(a,c)]
            cross=[u[(i+1)%3]*v[(i+2)%3]-v[(i+1)%3]*u[(i+2)%3]for i in range(3)]
            assert sum(p*q for p,q in zip(cross,a[3:6]))>0
assert not hits and len(windows)==133
assert all(any(abs(x-cx)<.001 and abs(y-23.287)<.001 for x,y,z in windows)for cx in (-50.035,-44.125))
print('17P window buffer checks passed;',len(windows),'locations;',len(hits),'intersections at both garage-side windows;',len(actual),'editor installation records')
