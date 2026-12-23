"""Read real -RayonProof17 / Motion / Stair16 telemetry. Keep this separate from FPS."""
from pathlib import Path
from statistics import median
import json, sys, math
from footQA17 import MESSAGE, VECTOR

def extract(path):
    events=[]
    phase=None
    observations=[]
    data=[]
    for row in path.read_text('utf-8-sig',errors='replace').splitlines():
        m=MESSAGE.search(row)
        if not m or 'BP_YardDriver17' not in (m[1] or ''):continue
        txt=m[2].strip()
        if txt.startswith('Hero17.Anim.'):
            phase=txt.removeprefix('Hero17.Anim.')
        if txt.startswith(('Hero17.Anim.','Proof17.','NPC17.Viktor.')):
            events.append(txt)
        if txt=='Motion17.Feet':
            assert not data,('Missing data',path,data)
            data=[phase]
        elif len(data)==3 and txt=='Motion17.Sample':
            data.append(txt)
        elif data:
            match=VECTOR.fullmatch(txt)
            if not match:raise ValueError((row,data))
            v=tuple(map(float,match.groups()))
            assert all(map(math.isfinite,v))
            data.append(v)
            if len(data)==6:
                state,l,r,_,(t,z,pace),pos=data
                assert not observations or t>observations[-1]['t']
                observations.append(dict(state=state,t=t,pos=pos,z=z,pace=pace,l=l,r=r))
                data=[]
    assert not data,'Incomplete pose telemetry'
    def group(part):
        planar=[]
        stairs=[]
        for a,b in zip(part,part[1:]):
            dt=b['t']-a['t']
            if 0.02<=dt<=0.05:
                if abs(a['z']-b['z'])>1.43:stairs.append(round(b['z']-a['z'],2))
                planar.append(math.dist(a['pos'][:2],b['pos'][:2])/dt)
        return {'observations':len(part),'time_first_last':[part[0]['t'],part[-1]['t']],
                'observed_median_xy_cm_s':round(median(planar),1) if planar else None,
                'peak_smoothed_input_cm_s':round(max(a['pace'] for a in part),1),
                'delta_capsule_base_z_cm':round(part[-1]['z']-part[0]['z'],1),
                'capsule_base_steps_over_1_43_cm':stairs}
    result=dict(source=path.name,events=events,observations=len(observations))
    if observations:
        result.update(group(observations))
        runs=[]
        last=None
        for obs in observations:
            if last!=obs['state']:
                runs.append([])
                last=obs['state']
            runs[-1].append(obs)
        result['poses']=[dict(state=r[0]['state'],**group(r)) for r in runs]
    return result
if __name__=='__main__':
    print(json.dumps([extract(Path(p)) for p in sys.argv[1:]],ensure_ascii=False,indent=2))
