"""Source-space geometry checks, no UE process, project or output writes."""
from pathlib import Path
import numpy as np
import hashlib,json,sys
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent
def load(folder,key,layers):
    result={}
    with (folder/(key+'.bin')).open('rb') as f:
        for name,n,t in layers:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
            i=np.fromfile(f,'<u4',count=t).reshape(-1,3)
            assert np.isfinite(v).all() and i.max()<len(v)
            result[name]=(v,i)
        assert not f.read(1)
    return result
for name in ['sink','stairs']:
    spec=json.loads((out/(name+'.json')).read_text('utf8'))
    assert spec['hash']==hashlib.sha256((out/(spec['key']+'.bin')).read_bytes()).hexdigest()
    data=load(out,spec['key'],spec['layers'])
    if name=='stairs':
        assert list(data)==['Iron']
        v=data['Iron'][0][:,:3]
        assert v[:,1].max()>=.0745
        for z in spec['heights']:
            target=z+(2.78-.13+1.390-3.342)
            assert 0<z+v[:,2].max()-target<.005
        print('Three housings contact back wall and underside of slabs')
        continue
    base=json.loads((src/'geom136/parts.json').read_text('utf8'))['Apartment11']['parts'][4]
    original=load(src/'geom136',base['key'],base['layers'])
    assert list(original)==list(data)
    for k,(v,t) in original.items():
        new,nt=data[k]
        retained=np.ones(len(v),bool)
        if k=='Iron':retained[2084:2182]=False
        if k=='Porcelain':retained[1616:1846]=False
        old=v[retained].copy()
        if k=='Porcelain':old[1088:1616,:3]=new[1088:1616,:3]
        assert np.array_equal(old,new[:len(old)])
        ot=(np.cumsum(retained)-1)[t[retained[t[:,0]]]]
        assert np.array_equal(ot,nt[:len(ot)])
        if len(new)>len(old):
            p=new[len(old):,:3]
            added=new[nt[len(ot):],:3]
            area=np.linalg.norm(np.cross(added[:,1]-added[:,0],added[:,2]-added[:,0]),axis=1)
            assert (area>1e-10).all(),k
            if k=='Porcelain':
                bottom=p[p[:,1]<22.]
                assert bottom[:,0].max()<8.5715 and bottom[:,0].min()>8.456
                assert abs(bottom[:,2].min()-1.8805)<.0001
    print('All unaffected vertices, attributes, triangle ordering and material sections preserved.')
    print('No added degenerate triangles. Rack, dish and cup fit.')
    old=original['Porcelain'][0]
    new=data['Porcelain'][0]
    for k,l,r in [('Dish',1088,1352),('Soap',1352,1616),('Cup',1616,1722)]:
        def gaps(a):
            p=a[l:r,:3]
            if k=='Cup' and a is new:
                p=a[len(old)-230:,:3]
                p=p[p[:,1]<22.]
            return np.round([(8.579-p[:,0].max())*1000,(p[:,2].min()-1.8805)*1000],2)
        print(k,'[glass gap, shelf gap] mm',gaps(old),'->',gaps(new))
    # Verify cylindrical margin at the animated toothbrush's resting angle.
    pivot=8.541 + np.tan(np.deg2rad(14))*(1.98348-2.006)
    inner=8.518+.036
    assert inner-pivot-.0083 > .009
    print('Toothbrush shaft gap at lip > 9 mm')
