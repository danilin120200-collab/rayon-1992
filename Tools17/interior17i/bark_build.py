"""Correct UV folds below first bark flakes without moving vertices."""
from pathlib import Path
import numpy as np
import json,sys,hashlib
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent/'flora17f'
manifest=json.loads((src/'verified.json').read_text('utf8'))
plans={}
for key,plan in manifest['plans'].items():
    if not key.endswith('Timber') or len(plan['high'])!=1:continue
    parts=[]
    for low,model in enumerate([plan['high'][0],plan['low'][0]]):
        blob=src/(model+'.bin')
        assert hashlib.sha256(blob.read_bytes()).hexdigest()==manifest['files'][model]
        names=manifest['models'][model]
        slot,n,t=names[0]
        with blob.open('rb') as f:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
            idx=np.fromfile(f,'<u4',count=t).reshape(-1,3)
        w,h=(13,4) if low else (49,8)
        g=v[:h*w].reshape(h,w,11)
        assert np.allclose(g[:,:,6],np.linspace(0,1,w))
        assert np.allclose(g[:,:,2],g[:,0:1,2])
        cap=(h-1)*(w-1)*2
        a=idx[:cap]
        assert a.max()<w*h
        old=g[:,:,7].copy()
        xyz=g[:,:,:3]
        dv=np.diff(old,axis=0)
        length=np.linalg.norm(np.diff(xyz,axis=0),axis=-1)
        ratio=-dv/length
        # Old mapping subtracted radius from V, counteracting the downward
        # texture flow precisely on the steepest parts of the exposed roots.
        # Integrate physical distance from a fixed row down the meridian, then
        # smooth adjacent increments across the UV seam. A lower bound keeps
        # steep creases from flattening out again. Keep U and all normals.
        density=1./(.99 if slot=='Flora16Silver' else 1.24)
        assert np.allclose(old[:,0],old[:,-1],atol=2e-6)
        d=length[:,:-1].copy()
        smooth=.57*d+.155*(np.roll(d,-1,1)+np.roll(d,1,1))+.06*(np.roll(d,-2,1)+np.roll(d,2,1))
        inc=density*np.clip(smooth,.68*d,1.22*d)
        inc=np.concatenate((inc,inc[:,0:1]),axis=1)
        g[:-1,:,7]=old[-1]+np.cumsum(inc[::-1],axis=0)[::-1]
        new=g[:,:,7]
        assert np.array_equal(old[-1],new[-1])
        assert np.allclose(new[:,0],new[:,-1],atol=2e-6)
        assert (-np.diff(new,axis=0)/length>.535).all()
        def bad(uv):
            p=uv[a]
            J=p[:,1]-p[:,0];K=p[:,2]-p[:,0]
            det=J[:,0]*K[:,1]-J[:,1]*K[:,0]
            return int((det>=0).sum())
        original=blob.read_bytes()
        ref=np.frombuffer(original[:n*44],'<f4').reshape(n,11)
        was=bad(ref[:,6:8])
        assert bad(v[:,6:8])==0
        assert np.array_equal(ref[:,:7],v[:,:7]) and np.array_equal(ref[:,8:],v[:,8:])
        assert np.array_equal(ref[w*(h-1):],v[w*(h-1):])
        data=v.tobytes()+original[n*44:]
        assert len(data)==len(original)
        (out/(model+'.bin')).write_bytes(data)
        parts.append([model,hashlib.sha256(data).hexdigest(),names])
        print(model,'inverted triangles',was,'-> 0','min V density',round(float((-np.diff(new,axis=0)/length).min()),3))
    target=key.replace('Canopy16','Canopy17I')+'_'+hashlib.sha256((parts[0][1]+parts[1][1]).encode()).hexdigest()[:9]
    labels=[label for label,old in manifest['placements'].items() if old==key]
    plans[key]=dict(previous=manifest['target'][key],key=target,parts=parts,screen=plan['screen'],labels=labels)
assert len(plans)==8 and sum(len(r['labels']) for r in plans.values())==28
(out/'bark.json').write_text(json.dumps(plans,indent=2)+'\n','utf8')
