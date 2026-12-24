"""Offline checks for regenerated 17Q parts. Read-only outside this folder."""
import runpy,math,json,ast
from pathlib import Path
q=Path(__file__).resolve().parent
def check():
    for path in q.glob('*.py'):
        ast.parse(path.read_text('utf-8-sig'))
    assets={}
    for script in ('fleet.py','caps.py'):
        parts=runpy.run_path(str(q/script))['build']()
        for key,layers in parts.items():
            ntri=0
            bounds=[]
            for slot,v,t in layers:
                assert v and t
                assert all(len(p)==11 and all(map(math.isfinite,p)) for p in v)
                assert all(abs(math.hypot(*p[3:6])-1.)<.003 for p in v)
                assert all(len(set(ids))==3 and min(ids)>=0 and max(ids)<len(v) for ids in t)
                ntri+=len(t)
                bounds.extend(row[:3]for row in v)
            assets[key]=dict(triangles=ntri,low=[min(a) for a in zip(*bounds)],high=[max(a) for a in zip(*bounds)])
    assert len(assets)==7
    poses=json.loads((q/'hornpose.json').read_text('utf8'))
    distances=json.loads((q/'fit.json').read_text('utf8'))
    assert len(poses)==50 and len(distances['data'])==50
    for p in poses:
        assert set(p)==set(poses[0])
        assert all(abs(math.hypot(*x[3:7])-1)<1e-6 for x in p.values())
    samples=distances['data']
    assert max(r[2]for r in samples if r[1]==9)<.05
    assert min(r[3]for r in samples)>.55
    data=dict(assets=assets,poses=len(poses),tracks=len(poses[0]),worstHornDeltaCm=max(r[2]for r in samples if r[1]==9),closestDigitSampleToRimCm=min(r[3]for r in samples))
    (q/'audit.json').write_text(json.dumps(data,indent=2,allow_nan=False),'utf8')
    print('17Q geometry and FK',[(k,v['triangles'])for k,v in assets.items()],data['poses'],data['tracks'])
if __name__=='__main__':check()
