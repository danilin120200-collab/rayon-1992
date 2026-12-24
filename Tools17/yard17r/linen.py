"""17R wall anchors, cord, towels and clips. Metres, source Y normal to the facade.
Some building variants keep the six wooden clips in TWO other facade meshes.
Only touch complete triangles and check all fixtures against the actual cord.
"""
from pathlib import Path
import numpy as np
import hashlib,json,math

out=Path(__file__).resolve().parent
w=out.parent
q=w/'yard17q'
meshes=json.loads((w/'city15/city15.json').read_text('utf8'))['meshes']
rows=[json.loads(l)for l in (w/'scene17p.jsonl').open(encoding='utf8')]
spec=json.loads((q/'linen.json').read_text('utf8'))
result={}
cord=-.052

def read(path,layers):
    parts={}
    with path.open('rb') as f:
        for slot,n,t in layers:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
            i=np.fromfile(f,'<u4',count=t).reshape(-1,3)
            assert slot not in parts,slot
            parts[slot]=(v,i)
        assert f.read()==b''
    return parts

def save(parts,base,labels,**info):
    assert labels,base
    name='Linen17R_'+str(len(result))
    path=out/(name+'.bin')
    layers=[]
    with path.open('wb') as f:
        for slot,(v,i) in parts.items():
            assert np.isfinite(v).all() and i.min()>=0 and i.max()<len(v)
            v.astype('<f4').tofile(f);i.astype('<u4').tofile(f)
            layers.append([slot,len(v),i.size])
    result[name]=dict(layers=layers,digest=hashlib.sha256(path.read_bytes()).hexdigest(),
                      actors=labels,base=base,**info)
    print(name,base,len(labels),info)

def anchor(parts,center,width):
    # Sealed socket. The rear face extends into the masonry by 25 mm.
    v,i=parts['Iron']
    vs=[];ts=[]
    for axis in range(3):
        for sign in (-1,1):
            start=len(v)+len(vs)
            for a,b in ((0,0),(1,0),(1,1),(0,1)):
                n=np.zeros(3);n[axis]=sign
                off=n.copy()
                off[(axis+1)%3]=2*a-1;off[(axis+2)%3]=(2*b-1)*sign
                vs.append([*(center+off*.5*width),*n,a,b,.143,.126,.102])
            ts.extend(((start,start+1,start+2),(start,start+2,start+3)))
    parts['Iron']=(np.vstack((v,vs)),np.vstack((i,ts)))

def move_clips(parts,x,f,old):
    v,i=parts['Oxide']
    y,z=(-.703,f+2.002) if old else (-.142,f+2.268)
    mask=(abs(v[:,0]-x)<1.296)&(abs(v[:,1]-y)<.024)&(abs(v[:,2]-z)<.155)
    if not mask.any():return 0
    assert (mask[i].any(1)==mask[i].all(1)).all()
    assert mask.sum()%16==0,(x,f,mask.sum())
    clips=v[mask].reshape(-1,16,11)
    for peg in clips:
        xx=peg[:,0].mean()
        assert abs(xx-x)<1.14
        # The clamp straddles the crest of the towel, not its old origin.
        peg[:,1]+=cord-.003-peg[:,1].mean()
        crest=f+2.265+.36*((xx-x)/2.52)**2
        peg[:,2]+=crest-.006-peg[:,2].mean()
        assert peg[:,2].min()<crest<peg[:,2].max()
    v[mask]=clips.reshape(-1,11)
    return len(clips)

def process(name,m):
    src=read(q/(name+'.bin'),m['layers'])
    rows3=m['bounds'][::3]
    assert len(rows3)*3==m['towels']
    count=np.zeros(len(rows3),dtype=int)
    cloth=src['Cloth'][0][-247*m['towels']:]
    assert np.max(abs(cloth[:,1]+.139))<.035
    cloth[:,1]=cord+.56*(cloth[:,1]+.139)
    cloth[:,3]*=.56
    cloth[:,3:6]/=np.linalg.norm(cloth[:,3:6],axis=1)[:,None]
    assert cloth[:,1].min()>-.067 and cloth[:,1].max()<-.025
    for j,(x,f,_) in enumerate(rows3):
        v,i=src['Iron']
        # A six-sided, eleven-section swept line. Do not select the
        # window fittings behind it or unrelated ironwork on the balcony.
        mask=(abs(v[:,0]-x)<1.28)&(abs(v[:,1]+.139)<.011)&(abs(v[:,2]-(f+2.268))<.105)
        # NoSeven uses six spans, Zavodskaya seven. Each span
        # has two hexagonal rings with duplicates at each join.
        assert mask.sum() in (72,84),(name,x,f,mask.sum())
        assert np.ptp(v[mask,0])>2.50
        assert (mask[i].any(1)==mask[i].all(1)).all()
        v[mask,1]+=cord+.139
        for sign in (-1,1):
            anchor(src,np.array([x+sign*1.26,-.023,f+2.346]),np.array([.037,.096,.038]))
        count[j]+=move_clips(src,x,f,False)
    save(src,'SM_'+name,m['actors'],towels=m['towels'],pegs=int(count.sum()))
    if 'Split136_' in m['base']:
        prefix=m['base'][3:].rsplit('_',2)[0]+'_'
        for k,layers in meshes.items():
            if not k.startswith(prefix) or 'SM_'+k==m['base']:continue
            if 'Oxide' not in {slot for slot,_,_ in layers}:continue
            parts=read(w/'city15'/(k+'.bin'),layers)
            moved=[move_clips(parts,x,f,True) for x,f,_ in rows3]
            if not sum(moved):continue
            labels=[r[0]for r in rows if r[2]=='SM_'+k]
            assert len(labels)==len(m['actors'])
            save(parts,'SM_'+k,labels,towels=0,pegs=sum(moved))
            count+=moved
    assert np.all(count==6),(name,count)
for name,m in spec.items():
    process(name,m)
totals={key:sum(len(m['actors'])*m[key]for m in result.values())for key in ('towels','pegs')}
assert totals['pegs']==totals['towels']*2
print('17R fabric totals',totals)
(out/'linen.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
