"""Record repeatable checks with real CSV counters and the cooked asset inventory."""
from pathlib import Path
import json,csv,hashlib,subprocess,re,sys
w=Path(__file__).parent
repo=w.parent/'lab17'
out=w.parent/'outputs'
def read(filename):return json.loads((w/filename).read_text('utf8'))
def hashfile(path):
 with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def dec(x,n=2):return f'{x:.{n}f}'.replace('.',',')
def path(name):return out/('Rayon1992_017c_'+name)
d=read('deployed17h.json')
changes=read('cooked17h.json')
sessions=read('regress17h.json')
video=read('Film17H.json')
shots=read('Images17H.json')
assert [q['pair'][0]['id'].startswith('g1ClubF/') for q in shots]==[False]*18+[True]*2
assert len(shots)==20 and len(sessions)==9
assert read('decode17h.json')['sha256']==hashfile(path('Workers_Boxers.mp4'))
assert sum(q['frames'] for q in video.values())==452
a=out/'Rayon1992_0.17_Preview3c_Win64.zip'
signature=a.with_suffix('.zip.sha256').read_text('ascii').split()[0]
assert re.fullmatch('[a-f0-9]{64}',signature)
results=[]
for build,name in [('E','2'),('G','3b'),('H','3c')]:
 for index in (1,2):
  r=read('benchCheck'+build+('' if index==1 else '2')+'17.json')
  results.append((name,index,r))
for k,kk in [('GameThreadTime',1),('RenderThreadTime',2),('GPUTime',3),('FrameTime',0)]:
 for _,_,q in results:
  assert abs(sum(q['history'][kk])/len(q['history'][kk])-q[k])<.0015
assert all(not q['errors'] for q in sessions)
with path('FrameTimes.csv').open('w',encoding='utf-8-sig',newline='') as f:
 wr=csv.writer(f,delimiter=',')
 wr.writerow(['Preview','Run','Frame','ElapsedSeconds','FrameTimeMS','GameThreadMS','RenderThreadMS','GPUMS'])
 for build,num,row in results:
  t=0
  for i,sample in enumerate(zip(*row['history'])):
   t+=sample[0]/1000.
   wr.writerow([build,num,i,round(t,5),*sample])
totals=[]
for b,i,r in results:
 totals.append('| '+' | '.join([b,str(i),str(r['count']),dec(r['duration'],3),dec(r['fps']),dec(r['low1']),dec(r['pct70'])+'%',dec(r['FrameTime'],3),dec(r['GameThreadTime'],3),dec(r['RenderThreadTime'],3),dec(r['GPUTime'],3),dec(r['max'],2),dec(r['VRAMmax']),str(r['systemVramMax'])])+' |')
def gpu(r,name):
 return next(a for a,n in r['passes'] if n==name)
def pairmean(arr,k):
 return sum(r[k] for _,__,r in arr)*.5
breakdown=[]
for build,i,r in results:
 xs=r['history'][0]
 peak=xs.index(max(xs))
 breakdown.append('| '+' | '.join([build,str(i),str(sum(x>33.333 for x in xs)),str(sum(x>50 for x in xs)),dec(sum(xs[:peak+1])/1000,3),dec(r['RHI/DrawCalls'],0)]+[dec(gpu(r,n),3) for n in ('Lights','ShadowDepths','Basepass')])+' |')
for _,_,r in results[-2:]:
 trace=(w/('run17_'+r['key']+'.log')).read_text('utf8',errors='ignore')
 for cvar,val in [('r.ScreenPercentage',100),('r.AntiAliasingMethod',1),('r.MotionBlurQuality',0),('r.Streaming.PoolSize',1350),('r.SSR.Quality',2)]:
  assert (cvar+' = "'+str(val)+'"') in trace,(cvar,val)
qa=[]
for case in sessions:
 qa.append('| '+case['route']+' | '+str(case['shots'])+' | '+str(len(case['spawn']))+' | '+str(len(case['attachments']))+' | '+', '.join(case['hero'])+' |')
cook=(w/'cook17h.log').read_text('utf8',errors='ignore')
warnings=re.search(r'Success - 0 error\(s\), (\d+) warning',cook)[1]
delivery='https://github.com/danilin120200-collab/rayon-1992/releases'
if len(sys.argv)>1:
 assert sys.argv[1].startswith(delivery+'/tag/untagged-')
 delivery=sys.argv[1]
v=read('shirt17g/completeGloves.json')
assert sum(t['samples'] for t in v.values())==1056 and not sum(t['peak'][1] for t in v.values())
notes=(w/'Notes17h.md').read_text('utf8')
tags={'PERF':'\n'.join(totals),'RUNS':'\n'.join(qa),'ZIP':a.name,'SHA':signature,'BYTES':str(a.stat().st_size),'URL':delivery,'WARN':str(warnings),'PAK':str(d['pak']),'ADDED':str(d['A']),'MODIFIED':str(d['M']),'RETIRED':str(len(d['left_out'])),'SHOTCOUNT':str(sum(t['shots'] for t in sessions)),'DISTINCT':str(len(changes['changed']))}
insights=read('timing17h.json')['insights']
tags['TRACE']=str(insights['size'])
tags['TIMERS']=str(insights['timers'])
tags['HITCH']='\n'.join(breakdown)
tags['DROP']=dec(100*(1-pairmean(results[-2:],'fps')/pairmean(results[:2],'fps')),1)
tags['DRAWCHANGE']=dec(pairmean(results[-2:],'RHI/DrawCalls')-pairmean(results[:2],'RHI/DrawCalls'),0)
for key,val in tags.items():notes=notes.replace('@@'+key+'@@',val)
assert '@@' not in notes
path('Report.md').write_text(notes,encoding='utf8')
(repo/'PREVIEW3.md').write_text(notes,encoding='utf8')
print(tags['SHOTCOUNT'],tags['PAK'],len(notes))
print(*totals[-2:],sep='\n')
