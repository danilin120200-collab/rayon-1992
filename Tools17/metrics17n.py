from pathlib import Path
import json,csv
w=Path(__file__).parent
to=w.parent/'lab17/QA/0.17'
fields='key count duration fps low1 pct70 p99 max FrameTime GameThreadTime RenderThreadTime RHIThreadTime GPUTime VRAMmax systemVramMax'.split()
rows=[]
for tag in ('M','M2','N','N2'):
 s=json.loads((w/f'benchCheck{tag}17.json').read_text('utf8'))
 assert 27.5<s['duration']<30
 rows.append({k:s[k] for k in fields})
with (to/'Win64-17M-fixes.csv').open('w',encoding='utf8',newline='') as f:
 out=csv.DictWriter(f,fieldnames=fields,lineterminator='\n')
 out.writeheader()
 out.writerows(rows)
print('Two pairs of comparable runs exported.')
