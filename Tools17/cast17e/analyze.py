from pathlib import Path
import numpy as np,json
here=Path(__file__).resolve().parent
src=here.parent/'cast17c'
reg=json.loads((src/'parts.json').read_text('utf8'))
def read(key):
    out=[]
    with (src/(key+'.bin')).open('rb') as f:
        for k,n,t in reg[key]['layers']:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11).astype(float)
            t=np.fromfile(f,'<u4',count=t).reshape(-1,3)
            out.append((k,v,t))
    return out
def islands(v,t):
    # Return contiguous index spans not crossed by a triangle.
    x=np.arange(len(v))
    np.maximum.at(x,t.min(1),t.max(1))
    i=0
    for j in np.flatnonzero(np.maximum.accumulate(x)==np.arange(len(v)))+1:
        yield i,j,v[i:j]
        i=j
if __name__=='__main__':
    import sys
    for name in sys.argv[1:]:
        for m,v,t in read('Cast17C_'+name):
            if m not in ('FighterSkin09','FighterCotton09','VectorTwill15'):continue
            print(name,m,len(v))
            for i,j,w in islands(v,t):
                if len(w)<38:continue
                print(i,j,len(w),np.round(100*w[:,:3].min(0),1),np.round(100*w[:,:3].max(0),1),np.round(255*w[:,8:].mean(0)).astype(int))
