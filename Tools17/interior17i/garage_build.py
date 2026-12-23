"""Fit all six original number faces to the raised central door ribs.
Run with Blender's Python, passing the existing city14 source directory if needed.
"""
from pathlib import Path
import numpy as np
import json,sys,hashlib,types
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent/'city14'
art=Path(sys.argv[2]) if len(sys.argv)>2 else out.parents[1]/'lab17/Rayon1992/SourceArt'
helpers=types.ModuleType('mesh')
helpers.__file__=str(out/'src/mesh.py')
exec(compile((art/'mesh.py').read_text('utf8'),helpers.__file__,'exec'),vars(helpers))
helpers.out=out
key='Workshops134Av14'
orig=json.loads((src/'city14.json').read_text('utf8'))['meshes'][key]
m=helpers.Mesh('Workshops17I')
with (src/(key+'.bin')).open('rb') as f:
    for name,n,t in orig:
        helpers.world['materials'][name]={}
        v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
        idx=np.fromfile(f,'<u4',count=t)
        if name=='Oxide':rib=v[:,:3].copy()
        if name=='FlatIDs':
            assert n==24 and t==36 and np.allclose(v[:,1],-30.107)
            for i,face in enumerate(v.reshape(6,4,11)):
                x=-9.52+i*3.745+1.166
                assert abs(face[:,0].mean()-x-.035)<.00001
                rail=rib[(abs(rib[:,0]-x)<.012)&(abs(rib[:,1]+30.099)<.00002)]
                assert len(rail)>=4 and rail[:,2].max()>2.4 and rail[:,2].min()<.1
                face[:,0]-=.035
                face[:,1]=-30.088
        m.layers[name]=[v.tolist(),idx.tolist()]
    assert not f.read(1)
for i in range(6):
    x=-9.52+i*3.745+1.166
    # Folded metal base flush on the rib with the original atlas quad in front.
    m.box('Iron',x,-30.0942,1.884,.216,.0098,.216,'6d604b')
    for z in (1.794,1.974):
        m.rod('Iron',(x,-30.091,z),(x,-30.084,z),.004,'918065',8)
m.save()
layers=helpers.world['meshes'][m.name]
with (src/(key+'.bin')).open('rb') as f,(out/(m.name+'.bin')).open('rb') as new:
    for (name,n,t),(newname,nn,nt) in zip(orig,layers):
        assert name==newname
        v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
        dst=np.fromfile(new,'<f4',count=11*nn).reshape(nn,11)
        if name=='FlatIDs':
            assert np.array_equal(v[:,2:],dst[:,2:])
            assert np.allclose(dst[:,1]-v[:,1],.019,atol=.00001)
        else:assert np.array_equal(v,dst[:n])
        assert f.read(t*4)==new.read(nt*4)[:t*4]
result=dict(key=m.name,previous=key,layers=layers,hash=hashlib.sha256((out/(m.name+'.bin')).read_bytes()).hexdigest())
(out/'garage.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
print('Existing indices and atlas preserved; six 11mm face offsets from rib.')
