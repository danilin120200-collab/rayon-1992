from pathlib import Path
import numpy as np,sys,json
w=Path(__file__).parent
records=[]
for key in sys.argv[1:]:
    info=json.loads((w/(key+'17.json')).read_text('utf8'))
    h,g,r,p=np.array(info.pop('history'))
    assert np.isfinite(h).all() and len(h)==info['count']
    info['over33ms']=int((h>33.3333).sum())
    info['over50ms']=int((h>50).sum())
    info['worst']=[{'timeSec':round(float(h[:i].sum()/1000),3),'frameMs':float(h[i]),'gameThreadMs':float(g[i]),'renderThreadMs':float(r[i]),'gpuMs':float(p[i])} for i in np.argsort(h)[-5:][::-1]]
    print(key,{k:v for k,v in info.items() if not isinstance(v,list)},info['passes'][:5],info['worst'][:2])
    records.append(info)
(w/'Perf17E.json').write_text(json.dumps(records,indent=2)+'\n','utf8')
