"""Transfer laundry, its clips and the entire clothesline into the wall-side recess.
Keep source coordinates in metres until GeometryScript imports our buffers."""
import numpy as np,json,hashlib,math
from pathlib import Path
out=Path(__file__).parent
w=out.parent
meshes=json.loads((w/'city15/city15.json').read_text('utf8'))['meshes']
rows=[json.loads(l)for l in (w/'scene17p.jsonl').open(encoding='utf8')]
spec={}
def read(k):
    parts={}
    with (w/'city15'/(k+'.bin')).open('rb') as f:
        for slot,n,t in meshes[k]:
            v=np.fromfile(f,'<f4',count=11*n).reshape(n,11)
            i=np.fromfile(f,'<u4',count=t).reshape(-1,3)
            parts[slot]=(v,i)
        assert f.read()==b''
    return parts
def process(k,labels):
    source=read(k)
    v,i=source['Cloth']
    selected=(v[:,1]<-.53)&(v[:,1]>-.77)
    if not selected.any():return
    # In the original artist buffers each line was made up of 3 x 7 x 3 samples.
    groups=v[selected].reshape(-1,3,3,7,11)
    assert (selected[i].all(1)==selected[i].any(1)).all()
    ids=np.cumsum(~selected)-1
    vs=[v[~selected]];ix=[ids[i[~selected[i].any(1)]]];n=len(vs[0])
    line=source['Iron'][0]
    clips=source['Oxide'][0]
    count=0
    bounds=[]
    for a,g in enumerate(groups):
        x=g[1,0,3,0]
        z=g[1,0,3,2]
        assert abs(g[0,0,3,0]+.66-x)<.02
        for geo,isline in [(line,True),(clips,False)]:
            p=geo[:,:3]
            mask=(abs(p[:,0]-x)<1.296)&(abs(p[:,2]-z)<.155)&(abs(p[:,1]+(.77 if k.startswith('Zavod') and isline else .7))<.037)
            if isline: assert mask.sum()>=60,(k,x,z,mask.sum())
            p[mask,1]+=(.77 if k.startswith('Zavod') and isline else .7)-.139
            p[mask,2]+=.266
        for b,t in enumerate(g):
            shade=t[0,:,8:].mean(0)
            width=t[0,-1,0]-t[0,0,0]
            length=.397+.016*((3*a+b*5)%7)
            phase=1.73*(a*3+b)
            points=[];tri=[]
            ts=[0.,.04,.15,.28,.44,.60,.77,.805,.85,.882,.91,.978,1.]
            for j,u in enumerate(ts):
                for f in range(19):
                    s=f/18
                    xx=t[0,0,0]+s*width
                    zz=z-.012+.36*((xx-x)/2.52)**2+.266+.009
                    wave=math.pi*5*s+phase+.7*u
                    amp=.003+.015*u
                    yy=-.139+amp*math.sin(wave)+.011*u**2
                    zz-=u*(length+.011*math.cos(wave)+.008*s)
                    nx=math.pi*5/width*amp*math.cos(wave)
                    norm=math.hypot(nx,1.)
                    color=shade*(.92+.08*math.cos(wave))
                    if j in (7,9,11):color=.65*color+.35*np.array([.78,.74,.66])
                    if f in (0,18):color=color*.77
                    points.append([xx,yy,zz,nx/norm,-1/norm,-.016*u,s*.82,u,*color])
                    q=n+j*19+f
                    if j and f:tri.extend(((q-20,q-1,q),(q-20,q,q-19)))
            vs.append(np.array(points,dtype='<f4'));ix.append(np.array(tri,dtype='<u4'))
            n+=len(points);count+=1
            floor=z-2.002
            clearance=vs[-1][:,2].min()-floor
            assert clearance>1.735
            bounds.append((round(float(x),3),round(float(floor),3),round(float(clearance),3)))
    source['Cloth']=(np.vstack(vs),np.vstack(ix))
    name='Linen17Q_'+str(len(spec))
    path=out/(name+'.bin');layers=[]
    with path.open('wb') as f:
        for slot,(v,i) in source.items():
            assert np.isfinite(v).all() and i.max()<len(v)
            v.astype('<f4').tofile(f);i.astype('<u4').tofile(f)
            layers.append([slot,len(v),i.size])
    spec[name]=dict(layers=layers,digest=hashlib.sha256(path.read_bytes()).hexdigest(),actors=labels,base='SM_'+k,towels=count,bounds=bounds)
    print(name,len(labels),count,len(layers),path.stat().st_size)
for k,slots in meshes.items():
    labels=[i[0] for i in rows if i[2]=='SM_'+k]
    if labels and any(p[0]=='Cloth' for p in slots):process(k,labels)
print('totals',sum(len(m['actors'])*m['towels'] for m in spec.values()),sum(len(m['actors']) for m in spec.values()))
(out/'linen.json').write_text(json.dumps(spec,indent=2)+'\n','utf8')
