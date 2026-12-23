"""Audit trunk parameterization."""
from pathlib import Path
import numpy as np
import json,sys,hashlib
out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent/'flora17f'
manifest=json.loads((src/'verified.json').read_text('utf8'))
for key,plan in manifest['plans'].items():
    if not key.endswith('Timber') or len(plan['high'])!=1:continue
    for low,model in enumerate([plan['high'][0],plan['low'][0]]):
        blob=src/(model+'.bin')
        assert hashlib.sha256(blob.read_bytes()).hexdigest()==manifest['files'][model]
        names=manifest['models'][model]
        slot,n,t=names[0]
        with blob.open('rb') as f:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
            idx=np.fromfile(f,'<u4',count=t).reshape(-1,3)
        w,h=(13,5) if low else (49,10)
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
        print(model,slot,'flip',int((dv>=0).sum()),'near flat',int((abs(ratio)<.12).sum()),'out of',ratio.size, 'ratio',np.percentile(ratio,[0,10,50,95]).round(2))
