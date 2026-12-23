"""Offline collar check on the real FBX weights extracted in sampleJ.py.
Run paired.py in Unreal separately, then capture Wash134 in Win64.
"""
from pathlib import Path
import sys,time,json
sys.dont_write_bytecode=True
from paired import author,depth17j
from probeJ import measure,face,cloth
w=Path(__file__).resolve().parent
prior=json.loads((w.parent/'act17e/keys_BrushC.json').read_text('utf8'))
after,_=author(w)
x,y,z=face[0].T
report={'chest_vertices':int(((y>0)&(z<153)&(abs(x)<15)).sum()),
        'view':'chest front and rear nape ray-casts on linear-blend skinned FBX controls',
        'delta_keys':[-2,-1,0],'results':[]}
for i in [74,76,77,78,79,80,81,82,83,84,85]:
    row={'sample':i}
    for name,pose,func in [('prior',prior,1.),('after',after,depth17j)]:
        row[name]=measure(pose,i,[func],report['delta_keys'])[0]
        time.sleep(.16)
    report['results'].append(row)
interp=max((depth17j(i)+depth17j(i+1))*(1/depth17j(i)+1/depth17j(i+1))/4-1 for i in range(86))
assert interp<.003
report['maximum_midpoint_depth_scale_error']=round(interp,6)
(w/'pairedCheck.json').write_text(json.dumps(report,indent=2),'utf8')
print('Summary',report['chest_vertices'],'chest samples','max exposed after a 33 ms delay',max(row['after'][1][0] for row in report['results']))
