"""Correlate the runtime log with a non-fixed-time CSV capture. Use whole actions, not loading frames."""
from pathlib import Path
import math,sys,re,csv,json
w=Path(__file__).parent
def read(n):
    p=w/('run17_'+n)
    logs=p.with_suffix('.log').read_text('utf-8-sig',errors='ignore').splitlines()
    def event(tag):
        return next(int(m[1]) for s in logs if tag in s and (m:=re.search(r'\]\[\s*(\d+)\]',s)))
    f=next((p/'Saved/Profiling/CSV').glob('*.csv'))
    rows=list(csv.reader(f.open(encoding='utf-8-sig')))
    num=[i for i in rows[1:] if len(i)>=len(rows[0]) and i[rows[0].index('FrameTime')].replace('.','',1).isdigit()]
    assert len(num)>100
    def series(col):
        j=rows[0].index(col)
        return [float(r[j] or 0.) for r in num]
    dt=series('FrameTime')
    is_climb=any('17Q.Side.Start' in s for s in logs)
    if is_climb:
        start=event('17Q.Side.Start')
        stop=event('17Q.Street')
        pivot=event('Balcony133.Leave')
    else:
        start=event('Car.Open')
        pivot=event('Car.Drive')
        stop=pivot+30
    offset=event('Capture Starting')
    assert offset<=start<=pivot<=stop and stop-offset<len(dt),(offset,start,pivot,stop,len(dt))
    seg=slice(start-offset,stop-offset+1)
    t=dt[seg]
    order=sorted(t,reverse=True)
    pct=max(1,math.ceil(.01*len(order)))
    out=dict(first_frame=start,key_frame=pivot,last_frame=stop,frames=len(t),
             mean_fps=1000*len(t)/sum(t),one_percent_low=1000*pct/sum(order[:pct]),
             p99_ms=order[pct-1],longest_ms=order[0],slowest_frame=t.index(order[0])+start,
             above_33=sum(x>1000/30 for x in t),above_50=sum(x>50 for x in t),above_90=sum(x>90 for x in t),
             max_game_ms=max(series('GameThreadTime')[seg]),max_gpu_ms=max(series('GPUTime')[seg]),
             max_local_mb=max(series('GPUMem/LocalUsedMB')[seg]),initial_frame_ms=dt[0])
    return {k:round(v,3) if isinstance(v,float) else v for k,v in out.items()}
if __name__=='__main__':
    data={n:read(n) for n in sys.argv[1:]}
    print(json.dumps(data))
    (w/'metrics17q.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
