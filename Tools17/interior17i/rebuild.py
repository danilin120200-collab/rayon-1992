"""Generate washroom correction with Blender's Python. No UE project writes."""
from pathlib import Path
import numpy as np
from math import sin,cos,pi
import json, hashlib, sys,types,math

out=Path(__file__).resolve().parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else out.parent/'geom136'
art=Path(sys.argv[2]) if len(sys.argv)>2 else out.parents[1]/'lab17/Rayon1992/SourceArt'
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
spec=json.loads((src/'parts.json').read_text('utf8'))['Apartment11']['parts'][4]
source=src/(spec['key']+'.bin')
assert digest(source)==spec['hash']=='2749956b981855761790127b8f7b16d60e4978183d18a7daf64c2096794e3180'
# The source mesh helpers direct generated data to the parent of their source
# directory. Isolate that root under the build folder, even on a read-only checkout.
tools=types.ModuleType('mesh')
tools.__file__=str(out/'src/mesh.py')
exec(compile((art/'mesh.py').read_text('utf8'),tools.__file__,'exec'),vars(tools))
tools.out=out
tools.copysign=math.copysign
# Take only the surface samplers; importing home.py would initialize the whole city.
for filename,start,end in [('upholstery','def patch(','def pad('),('plumbing11','def vessel(','def tin(')]:
    s=(art/(filename+'.py')).read_text('utf8')
    exec(compile(s[s.index(start):s.index(end)],filename,'exec'),vars(tools))
m=tools.Mesh('SinkShelf17I')
removed=0
with source.open('rb') as f:
    for k,n,nt in spec['layers']:
        v=np.fromfile(f,'<f4',count=n*11).reshape(-1,11)
        t=np.fromfile(f,'<u4',count=nt).reshape(-1,3)
        idx=np.arange(n)
        cut=np.zeros(n,bool)
        if k=='Porcelain':
            # The shelf ends at 1.8805. Original dish bottom floated +1.5mm,
            # its rear pierced the mirror frame by 26mm. Soap sank 5mm into it.
            tray=v[1088:1352,:3]
            bar=v[1352:1616,:3]
            assert abs(tray[:,0].max()-8.5975)<1e-5 and abs(bar[:,2].min()-1.901)<1e-5
            tray[:]-=(.038,0,.00155)
            bar[:]-=(.038,.003,-.0034)
            assert tray[:,0].min()>8.456 and tray[:,0].max()<8.570
            assert abs(tray[:,2].max()-bar[:,2].min())<.00012
            # Retire the sealed cup and toothbrushes that intersected each other.
            cut=(idx>=1616)&(idx<1846)
        if k=='Iron': cut=(idx>=2084)&(idx<2182)
        assert np.all(cut[t].all(axis=1)==cut[t].any(axis=1))
        if cut.any():
            p=v[cut,:3]
            assert np.all(p.min(0)>[8.495,20.915,1.88]) and np.all(p.max(0)<[8.585,21.02,2.08])
        mask=~cut[t[:,0]]
        removed+=int((~mask).sum())
        tri=(np.cumsum(~cut)-1)[t[mask]]
        m.layers[k]=[v[~cut].tolist(),tri.ravel().tolist()]
        tools.world['materials'][k]={}
    assert not f.read(1)
P='Porcelain'; N='Nickel'
x,y,z=8.518,20.967,1.88048
# An open enamel tumbler with a rolled rim, shadowed inner glaze and two bands.
def cup(profile,color):
    tools.vessel(m,x,y,z,[(r*.001,r*.001,h*.001,c) for r,h,c in profile],color,P,n=32)
cup([(.25,0,.42),(32,0,.66),(35,1,.75),(36,4,.86),(39,75,1),(39.2,79,1)],'88aaa9')
cup([(39.2,79,1),(39.5,84,1)],'45686b')
cup([(39.5,84,1),(40,96,1)],'aec3b9')
cup([(40,96,1),(40.6,98,1),(40.7,101,1),(39.7,103,1),(37.7,103,.91),(36.3,101,.85)],'3e5659')
cup([(36.3,101,.85),(36,97,.75),(35,78,.53),(32,11,.16),(28,7,.14),(.25,7,.12)],'93b5ac')
# Keep a clear channel behind the two handles for the interactive green
# toothbrush. Its existing rest pivot (8.541,20.967,2.006) stays untouched.
for sign,col in [(-1,'9d4c38'),(1,'638595')]:
    Y=y+sign*.043
    m.rod(P,(x-.003,y+sign*.007,z+.007),(x-.010,Y,2.073),.0053,col,10,.0045)
    m.rod(P,(x-.010,Y,2.044),(x-.010,Y,2.080),.0059,col,10)
    for i in range(6):
        h=2.050+.005*i
        m.rod(P,(x-.014,Y,h),(x-.023,Y,h),.00215,'e6dfc3',6,.00245)
# Enamelled U-shaped hot-water towel warmer and wall fasteners. Return legs
# meet the back tile plane y=23.506, away from the floor mat and the bath.
def fixture(a,b,r,color='d3d3be',sides=14,mat=P):
    m.rod(mat,a,b,r,color,sides)
for height in (1.492,1.922):
    fixture((8.47,23.511,height),(8.47,23.491,height),.052,'958b74',20,N)
    fixture((8.47,23.498,height),(8.47,23.453,height),.027,'b8ad96',16,N)
    fixture((8.47,23.47,height),(8.47,23.446,height),.020)
    tools.tube(m,lambda f:(8.405+.065*cos(f*pi/2),23.446-.065*sin(f*pi/2),height),
               .0185,'d3d3be',P,8,14,(0,0,1))
    fixture((8.406,23.381,height),(7.973,23.381,height),.0185)
    fixture((8.379,23.381,height),(8.35,23.381,height),.024,'baa884',10,N)
    fixture((8.351,23.381,height),(8.345,23.381,height),.021,'807058',12,N)
tools.tube(m,lambda f:(7.974-.215*sin(pi*f),23.381,1.707+.215*cos(pi*f)),
           .0185,'d3d3be',P,24,14,(0,1,0))
fixture((7.759,23.509,1.707),(7.759,23.488,1.707),.043,'9d9380',18,N)
fixture((7.759,23.489,1.707),(7.759,23.393,1.707),.011,'b5a68e',12,N)
fixture((7.759,23.381,1.685),(7.759,23.381,1.729),.023,'ae9d80',16,N)
# Fold over the bar as a continuous curved fabric sheet. Front and back
# lengths differ. Painted woven stripes follow the hem, not world height.
def cloth(u,v):
    a=2*pi*u
    fold=.006*sin(3*a+.3)+.0032*cos(5*a+.5)
    front=v>.5
    k=max(0,(abs(v-.5)-.14)/.36)
    angle=max(-1,min(1,(v-.5)/.14))*pi/2
    radius=.020+.003*k
    return (7.99+.326*u+.007*k*sin(1.7*a),
            23.381-radius*sin(angle)+fold*k,
            1.922+radius*cos(angle)-k*((.365 if front else .223)+.012*u+.006*sin(a+.7)))
def fabric(u,v):
    color='b5b59f' if v<.5 else 'dfd5ba'
    if .91<v<.949 or .966<v<.983:color='577970'
    if .934<v<.949: color='3d6059'
    light=(.93+.055*cos(6*pi*u)+.014*cos(13*pi*u))*(.79 if u in (0,1) else 1)
    return tools.dim(color,light)
tools.patch(m,'Tracksuit',22,42,cloth,fabric,flip=True)
# Narrow turned binding closes the edge in close-up.
for edge in (0,1):
    tools.seam(m,lambda u:cloth(u,edge),.0014,'b0a387','Tracksuit',22)
for key,(v,t) in m.layers.items():
    vertices=np.array(v)
    idx=np.array(t).reshape(-1,3)
    assert np.isfinite(vertices).all(),key
    used,new=np.unique(idx.ravel(),return_inverse=True)
    m.layers[key]=[vertices[used].tolist(),new.ravel().tolist()]
    assert np.array_equal(vertices[used][new],vertices[idx.ravel()]),key
    assert (idx>=0).all() and idx.max()<len(vertices)
    assert (vertices[:,:3].min(0)>=np.array(spec['lo'])-1e-5).all()
    assert (vertices[:,:3].max(0)<=np.array(spec['hi'])+1e-5).all()
m.save()
layers=tools.world['meshes'][m.name]
assert [k for k,n,t in layers]==[r[0] for r in spec['layers']]
info=dict(previous=spec['key'],key=m.name,layers=layers,hash=digest(out/(m.name+'.bin')))
(out/'sink.json').write_text(json.dumps(info,indent=2)+'\n','utf8')
print('Source',spec['faces'],'triangles, retired',removed,'slots',len(layers),info['hash'])
