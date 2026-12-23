"""Record hitch samples separately from the whole-process Timing Insights export."""
from pathlib import Path
import hashlib,json,csv
w=Path(__file__).parent
def sha(f):
 with f.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()
info={}
for name in ('benchCheckH','benchCheckH2','InsightsH3'):
 key='run17_'+name
 rows=list(csv.reader(next((w/key).rglob('*.csv')).open('r',encoding='utf-8-sig')))
 assert rows[-2][0]=='EVENTS'
 values=rows[1:-2]
 fields=['FrameTime','GameThreadTime','RenderThreadTime','RHIThreadTime','GPUTime','RHI/DrawCalls','GPU/Lights','GPU/ShadowDepths']
 t=0
 spikes=[]
 for ix,row in enumerate(values):
  raw={k:float(row[rows[0].index(k)] or '0') for k in fields if k in rows[0]}
  t+=raw['FrameTime']/1000.
  if raw['FrameTime']>50:spikes.append(dict(frame=ix,at=round(t,5),**raw))
 info[name]=spikes
trace=w/'run17_InsightsH3.utrace'
stats=trace.with_suffix('.csv')
assert 'Exported timing statistics' in (w/'run17_InsightsH3.insights.stdout').read_text('utf8',errors='ignore')
timers=list(csv.DictReader(stats.open('r',encoding='utf-8-sig')))
include=('FEngineLoop::Tick','RHIThreadLock_Wait','RHI_SubmitToGPU','Lights','BatchedLights','UnbatchedLights','ShadowDepths','BasePass','SubsurfaceScattering','BS_Sample17')
out=[]
for m in timers:
 if m['Name'] in include:
  out.append({k:m[k] for k in ['Name','Count','I.Avg','I.Max','E.Avg','E.Max']})
assert all(any(r['Name']==s for r in out) for s in ('Lights','ShadowDepths','FEngineLoop::Tick'))
info['insights']=dict(traceSHA=sha(trace),size=trace.stat().st_size,exportSHA=sha(stats),timers=len(timers),sample=out)
(w/'timing17h.json').write_text(json.dumps(info,indent=2)+'\n','utf8')
print(info['insights'])
print(info['InsightsH3'])
