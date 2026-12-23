from pathlib import Path
import math,csv,sys,json,numpy as np
w=Path(__file__).parent
def run(key):
 p=w/('run17_'+key)
 rows=list(csv.reader(next(p.rglob('*.csv')).open('r',encoding='utf-8-sig')))
 if rows[-2][0]!='EVENTS':raise ValueError('incomplete')
 meta=','.join(rows[-1]).lower()
 assert all(s not in meta for s in ['-benchmark','-fps=','-usefixedtimestep'])
 log=p.with_suffix('.log').read_text('utf8',errors='ignore')
 assert 'GTX 1650' in log and 'Test.Complete' in log and '1920' in meta and '1080' in meta
 vals={s:np.array([float(i[j] or '0') for i in rows[1:-2]]) for j,s in enumerate(rows[0]) if j and ('/' not in s or s.startswith(('GPU/','GPUMem/','RHI/')))}
 t=vals['FrameTime'];assert t.min()>0
 a=lambda name:round(float(vals[name].mean()),3)
 data={'key':key,'count':len(t),'duration':round(float(t.sum()*.001),3),'fps':round(1000/float(t.mean()),2),'low1':round(1000/float(np.sort(t)[-int(math.ceil(len(t)*.01)):].mean()),2),'pct70':round(float((t<=(1000/70)).mean()*100),2),'p99':round(float(np.percentile(t,99)),3),'max':round(float(t.max()),3),'VRAMmax':round(float(max(vals['GPUMem/LocalUsedMB'])),2),'systemVramMax':int(max(int(i.split(',')[1]) for i in p.with_suffix('.smi').read_text('utf8').splitlines() if i.count(',')==3))}
 for k in ['FrameTime','GameThreadTime','RenderThreadTime','RHIThreadTime','GPUTime','GPUMem/LocalUsedMB','RHI/DrawCalls']:data[k]=a(k)
 data['passes']=sorted([(a(k),k[4:]) for k in vals if k.startswith('GPU/') and a(k)>.1],reverse=True)
 print(key,{k:v for k,v in data.items() if k!='passes'})
 data['history']=[[round(float(i),3) for i in vals[n]] for n in ('FrameTime','GameThreadTime','RenderThreadTime','GPUTime')]
 (w/(key+'17.json')).write_text(json.dumps(data,separators=(',',':')),'utf8')
 return data
for key in sys.argv[1:]:run(key)
