from pathlib import Path
import struct,json,math,hashlib
BASE=Path(__file__).resolve().parent
OLD=BASE.parents[1]/'Rayon1992'/'BuildArt'
BIN=BASE.parent/'car15'

def load(name):
    if name=='Carpet15':
        folder=BIN; source='car15'
    else:
        folder=OLD; source='crash134'
    with (folder/(name+'.bin')).open('rb') as f:
        for slot,n,t in json.loads((folder/(source+'.json')).read_text('utf8'))[name]:
            v=list(struct.iter_unpack('<11f',f.read(n*44)))
            tris=list(struct.iter_unpack('<3I',f.read(t*4)))
            yield slot,v,tris
        assert not f.read(1)

def islands(v,t):
    g={}; seen=set()
    for a,b,c in t:
        for i,j in [(a,b),(b,c),(c,a)]:
            g.setdefault(i,set()).add(j);g.setdefault(j,set()).add(i)
    for i in g:
        if i not in seen:
            pool=[i]; t=set([i]);seen.add(i)
            while pool:
                for j in g[pool.pop()]:
                    if j not in seen:
                        seen.add(j);t.add(j);pool.append(j)
            yield t

def box(v,inds):
    co=list(zip(*(v[i][:3] for i in inds)))
    return tuple(round(min(row),5) for row in co),tuple(round(max(row),5) for row in co)
def report(src):
    for k,v,t in load(src):
        for inds in islands(v,t):
            (x,y,z),(xx,yy,zz)=box(v,inds)
            if .18<xx and x<.61 and -.82<yy and y<-.368 and zz>.79 and z<1.074 and (.01<yy-y or y>-.52 or k=='Dials92'):
                print(k,len(inds),min(inds),max(inds), (x,y,z),(xx,yy,zz))

if __name__=='__main__':
    report('Press134Cabin132')
    report('Carpet15')
