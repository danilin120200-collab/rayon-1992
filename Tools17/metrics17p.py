"""Export measurements from the two older controls and the unpacked 17P2 game."""
from pathlib import Path
import json,csv,hashlib,re
w=Path(__file__).parent
to=w.parent/'lab17/QA/0.17'
fields='key count duration fps low1 pct70 p99 max FrameTime GameThreadTime RenderThreadTime RHIThreadTime GPUTime VRAMmax systemVramMax'.split()
rows=[]
refs={}
for tag in ('N','N2','P2a','P2b'):
 key='benchCheck'+tag
 s=json.loads((w/f'{key}17.json').read_text('utf8'))
 assert 27.5<s['duration']<30
 rows.append({k:s[k] for k in fields})
 if not tag.startswith('P'):continue
 src=w/('run17_'+key)
 path=src.with_suffix('.log')
 log=path.read_text('utf-8-sig',errors='replace')
 csvpath,=src.rglob('*.csv')
 assert not re.search(r'(?im)^(?:LogScript: Warning|Log\w+: Error:|Fatal error|Assertion failed)',log)
 cmd=next(line.lower() for line in log.splitlines() if 'command line:' in line.lower() and '-rayonpreset2' in line.lower())
 assert all(v in cmd for v in ['-resx=1920','-resy=1080','-dx11','-renderoffscreen','-nosound'])
 assert not any(v in cmd for v in ['-benchmark','-fps=','-usefixedtimestep'])
 assert all(x in log for x in ['GTX 1650','Test.Complete','LogExit: Exiting','r.ScreenPercentage = "100"'])
 files=[path,csvpath,src.with_suffix('.smi')]
 refs[key]={'sha256':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in files},'topGpuMs':s['passes'][:5]}
 frames=s['history'][0]
 assert len(frames)==s['count']
 with (to/'17P'/f'{key}.csv').open('w',encoding='utf8',newline='') as f:
  writer=csv.writer(f,lineterminator='\n')
  writer.writerow(['FrameTimeMs','GameThreadMs','RenderThreadMs','GpuMs'])
  writer.writerows(zip(*s['history']))
with (to/'Win64-17P.csv').open('w',encoding='utf8',newline='') as f:
 out=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
 out.writeheader()
 out.writerows(rows)
(to/'17P'/'measurements.json').write_text(json.dumps(refs,indent=2)+'\n','utf8')
print('Summary and per-frame timings exported.')
