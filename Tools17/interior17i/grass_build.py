"""Repair lawn sprays along the concrete curb. Blender Python, NumPy; no editor writes."""
from pathlib import Path
import numpy as np
import json,sys,hashlib,ast
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent/'flora17f'
manifest=json.loads((src/'verified.json').read_text('utf8'))
plots=ast.literal_eval(next(row for row in (src/'spriglib.py').read_text('utf8').splitlines() if row.startswith('plots=')).split('=',1)[1])
plans={}
def load(name):
    blob=src/(name+'.bin')
    assert hashlib.sha256(blob.read_bytes()).hexdigest()==manifest['files'][name]
    layers={}
    with blob.open('rb') as f:
        for slot,n,t in manifest['models'][name]:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
            idx=np.fromfile(f,'<u4',count=t).reshape(-1,3)
            layers[slot]=(v,idx)
        assert not f.read(1)
    return layers
def at_ground(groups):
    # Evaluate all edges intersecting a slab 14 mm above the highest curb.
    # Convex hull is conservative for V-shaped cards. Never flatten a tuft.
    a=groups[:,:,:3].astype('f8')
    z=a[:,:,2]
    base=z<=.124
    assert base.any(1).all()
    xy=a[:,:,:2]
    lo=np.where(base[:,:,None],xy,np.inf).min(1)
    hi=np.where(base[:,:,None],xy,-np.inf).max(1)
    for i in range(len(a[0])):
        for j in range(i+1,len(a[0])):
            mask=base[:,i]^base[:,j]
            t=(.124-z[mask,i])/(z[mask,j]-z[mask,i])
            points=xy[mask,i]+t[:,None]*(xy[mask,j]-xy[mask,i])
            lo[mask]=np.minimum(lo[mask],points)
            hi[mask]=np.maximum(hi[mask],points)
    return np.column_stack((lo-lower,upper-hi))
def correction(clearance):
    narrow=clearance.min(1)
    # Reserve 12 mm for movement near a 71 mm half-width curb. Add smooth
    # falloff and irregular offsets, avoiding a ruler-straight hedge border.
    jitter=.008*np.sin(78*clearance[:,0]+57*clearance[:,1])**2
    delta=.083+jitter[:,None]-clearance
    extra=np.where(delta>-.075,np.logaddexp(delta/.024,0)*.024,0.)
    return extra[:,:2]-extra[:,2:],int((narrow<.071).sum())
for num in range(1,10):
    key='Sward16'+str(num)
    plot=plots[[0,0,0,1,2,3,3,4,4,5][num]]
    lower=np.array([plot[0],plot[2]])
    upper=np.array([plot[1],plot[3]])
    plan=manifest['plans'][key]
    near=plan['high'][0];far=plan['low'][0]
    A=load(near);B=load(far)
    assert list(B)==['Flora16Short']
    hi=A['Flora16Short'][0].reshape(-1,6,11)
    lo=B['Flora16Short'][0].reshape(-1,4,11)
    center=hi[:,[0,4],:2].mean(1)
    distant=lo[:,[0,1],:2].mean(1)
    ids=[]
    for p in np.array_split(distant,12):
        ids.extend(np.argmin(((p[:,None,:]-center[None,:,:])**2).sum(2),axis=1))
    ids=np.array(ids)
    assert len(set(ids))==len(ids) and abs(center[ids]-distant).max()<.00001
    clearance=at_ground(hi)
    farclear=at_ground(lo)
    nearcount=int((clearance.min(1)<.071).sum())
    farcount=int((farclear.min(1)<.071).sum())
    clearance[ids]=np.minimum(clearance[ids],farclear)
    shift,n=correction(clearance)
    hi[:,:,:2]+=shift[:,None,:]
    lo[:,:,:2]+=shift[ids,None,:]
    assert at_ground(hi).min()>.082 and at_ground(lo).min()>.082
    assert abs(hi[:,[0,4],:2].mean(1)[ids]-lo[:,[0,1],:2].mean(1)).max()<.00001
    # Standalone five-point blades only. Do not separate stems, seed clusters
    # or dandelion heads from one another. Keep loose stones and litter.
    v,t=A['Flora16Whisk']
    candidates=np.flatnonzero((v[:,6]==0)&(v[:,7]==1)&(v[:,2]<.075))
    ids=candidates[:,None]+np.arange(5)
    assert (ids<len(v)).all()
    groups=v[ids]
    assert np.allclose(groups[:,:,6:8],[[0,1],[1,1],[1,.48],[0,.48],[.48,0]])
    delta,blades=correction(at_ground(groups))
    v[ids,:2]+=delta[:,None,:]
    assert at_ground(v[ids]).min()>.082
    print(key,'intersections (near,far,blades)',nearcount,farcount,blades,'max shift',round(float(abs(shift).max()),3))
    parts=[]
    for name,layers in [(near,A),(far,B)]:
        blob=b''.join(v.tobytes()+idx.tobytes() for v,idx in layers.values())
        original=load(name)
        for k,(v,idx) in layers.items():
            ref,tri=original[k]
            assert np.array_equal(v[:,2:],ref[:,2:]) and np.array_equal(idx,tri)
            offset=v[:,:2]-ref[:,:2]
            assert abs(offset[idx]-offset[idx][:,:1]).max()<.000009,k
        digest=hashlib.sha256(blob).hexdigest()
        file=out/(name+'.bin')
        file.write_bytes(blob)
        parts.append([name,digest,manifest['models'][name]])
    target='Sward17I'+str(num)+'_'+hashlib.sha256((parts[0][1]+parts[1][1]).encode()).hexdigest()[:9]
    plans['Split136_Gardens_8_'+str(num)]=dict(previous=manifest['target'][key],key=target,parts=parts,screen=plan['screen'],intersections=[nearcount,farcount,blades])
(out/'grass.json').write_text(json.dumps(plans,indent=2)+'\n','utf8')
