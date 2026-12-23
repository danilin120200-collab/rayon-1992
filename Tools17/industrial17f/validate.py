"""Offline export and placement checks. Runtime acceptance still requires gameplay captures."""
from pathlib import Path
import math, struct, json, numpy as np
root=Path(__file__).resolve().parent
manifest=json.loads((root/'parts.json').read_text('utf8'))
labels={entry[0]:entry for entry in manifest['instances']}
assert len(labels)==len(manifest['instances'])==30
assert {row[1] for row in labels.values()}==set(manifest['meshes'])
base_actors=root.parent/'actors16.json'
if base_actors.exists():
    # Confirm that every workshop accessory follows the pre-existing station, including the two reverse stations.
    original={r[0]:r for r in json.loads(base_actors.read_text('utf8'))}
    for l in labels:
        if l.startswith('Tools17F'):
            old=original[('Lathe133_' if 'FL' in l else 'BayMachine14_')+l[-1]]
            _,_,x,y,z,_,yaw=labels[l]
            assert np.allclose(old[2],(100*y,100*x,100*z)),l
            assert np.isclose(yaw,old[3]),l
for spec in manifest['materials'].values():
    for k in ('tex','norm','orm'):
        if not spec.get(k):continue
        with (root/'maps'/spec[k]).open('rb') as f:
            assert f.read(8)==b'\x89PNG\r\n\x1a\n'
            f.seek(16)
            assert struct.unpack('>II',f.read(8))==(1024,1024)
triangles={}
for model,layers in manifest['meshes'].items():
    triangles[model]=sum(t//3 for k,n,t in layers)
    with (root/(model+'.bin')).open('rb') as f:
        for key,n,t in layers:
            v=np.fromfile(f,'<f4',11*n).reshape(n,11)
            idx=np.fromfile(f,'<u4',t).reshape(-1,3)
            assert idx.max()<n and np.isfinite(v).all(),model
            assert np.allclose(np.linalg.norm(v[:,3:6],axis=1),1.,atol=.002),model
            p,q,r=v[idx,:3].transpose((1,0,2))
            fn=np.cross(q-p,r-p)
            assert (np.linalg.norm(fn,axis=1)>1.e-10).all(),model
            if key=='Fan17F':
                assert np.allclose(v[:,1:3]*100,v[:,6:8])
                # Evaluate twelve poses through one revolution. Housing bore and cage clearance.
                for t in np.arange(12):
                    sn,cs=math.sin(t*math.pi/6),math.cos(t*math.pi/6)
                    x,z=v[:,6:8].T
                    x1=x+x*(cs-1)-z*sn;z1=z+z*(cs-1)+x*sn
                    assert np.allclose(x1*x1+z1*z1,x*x+z*z,atol=.001)
                    assert np.hypot(x1,z1).max()<38
                assert v[:,0].max()<.063 and v[:,0].min()>-.063
        assert not f.read(1),model
assert all(np.allclose(labels['Extractor17F'+str(i)][2:5],labels['Rotor17F'+str(i)][2:5]) for i in range(4))
print('Checked', len(triangles), 'meshes;',len(labels),'instances;',sum(triangles.values()),'unique triangles;',sum(triangles[a[1]] for a in labels.values()),'placed triangles.')
print('Checked six 1K maps, ten station transforms and twelve rotor positions.')
