"""Read-only, offline check of shirt neckline using source FBX and cropped face pose data.
No engine execution, image generation, Blender process, or game project writes.
"""
from pathlib import Path
import types,sys,json,math,collections
from itertools import chain
here=Path(__file__).resolve().parent
src=here.parent
pkg=types.ModuleType('offline_fbx')
pkg.__path__=[str(src/'blender-4.5.18-windows-x64'/'4.5/scripts/addons_core/io_scene_fbx')]
sys.modules[pkg.__name__]=pkg
from offline_fbx import fbx_utils_threading,parse_fbx
fbx_utils_threading._MULTITHREADING_ENABLED=False
sys.path.insert(0,str(src/'motion17'))
import rig
def child(a,k):return next(r for r in a.elems if r.id==k)
def garment():
    tree,_=parse_fbx.parse(src/'shirt17g'/'Courtyard17H.fbx')
    objs={r.props[0]:r for r in child(tree,b'Objects').elems}
    mesh=next(v for v in objs.values() if v.id==b'Geometry' and v.props[2]==b'Mesh')
    verts=child(mesh,b'Vertices').props[0]
    points=list(zip(verts[::3],verts[1::3],verts[2::3]))
    faces=[]
    acc=[]
    for i in child(mesh,b'PolygonVertexIndex').props[0]:
        acc.append(i if i>=0 else ~i)
        if i<0:
            if all(points[n][2] > 137. and abs(points[n][0])<24 for n in acc):
                for k in range(1,len(acc)-1):faces.append((acc[0],acc[k],acc[k+1]))
            acc=[]
    subset=sorted(set(chain(*faces)))
    ix={t:i for i,t in enumerate(subset)}
    weights={}
    for c in child(tree,b'Connections').elems:
        if c.id!=b'C' or c.props[0]!=b'OO':continue
        model,cluster=map(objs.get,c.props[1:3])
        if not cluster or not model or model.id!=b'Model' or cluster.id!=b'Deformer' or cluster.props[2]!=b'Cluster': continue
        bone=model.props[1].split(b'\x00')[0].decode()
        if not any(j.id==b'Weights' for j in cluster.elems):continue
        wt={ix[v]:float(s) for v,s in zip(child(cluster,b'Indexes').props[0],child(cluster,b'Weights').props[0]) if v in ix}
        if wt:weights[bone]=wt
    return dict(p=[points[i] for i in subset],faces=[[ix[v] for v in tri] for tri in faces],weights=weights)
if __name__=='__main__':
    shirt=garment()
    print(len(shirt['p']),len(shirt['faces']),[(min(a),max(a)) for a in zip(*shirt['p'])],list(shirt['weights']))
def skin(obj, frame):
    out=[[0.,0.,0.] for v in obj['p']]
    cache0={};cache={}
    denom=[0.]*len(out)
    for name,wts in obj['weights'].items():
        while name not in rig.bones:name=rig.parents[name]
        ref,qr=rig.fk(rig.mesh,name,cache0)
        target,qt=rig.fk(frame,name,cache)
        rot=rig.qmul(qt,rig.inv(qr))
        ax=rig.turn(rot,rig.X);ay=rig.turn(rot,rig.Y);az=rig.turn(rot,rig.Z)
        for i,w in wts.items():
            n=int(i)
            x,y,z=obj['p'][n]
            x-=ref[0];y=-y-ref[1];z-=ref[2]
            denom[n]+=w
            for j in range(3):out[n][j]+=w*(ax[j]*x+ay[j]*y+az[j]*z+target[j])
    assert min(denom)>.99
    return [(x/t,y/t,z/t) for (x,y,z),t in zip(out,denom)]

def visible(lookup,pts):
    result=[]
    for i,(x,y,z) in enumerate(pts):
        found=set()
        for (u,v,w),(r,s,t),(a,b,c) in lookup[int(z//3)]:
            dx=x-u;dz=z-w
            m=r-u;n=t-w;p=a-u;q=c-w
            d=m*q-p*n
            if abs(d)<1e-8:continue
            i1=(dx*q-dz*p)/d
            if not 0<=i1<=1:continue
            i2=(dz*m-dx*n)/d
            if not 0<=i2<=1-i1:continue
            found.add(v+i1*(s-v)+i2*(b-v)>y)
            if len(found)==2:break
        if len(found)<2:result.append(i)
    return result

def survey(shirt):
    head=json.loads((src/'cast17i/headFitJ.json').read_text('utf8'))
    tests=[('rest',rig.mesh)]
    for fn in (src/'keys_LockerN.json',*sorted((src/'fight17n').glob('keys_Glove*.json'))):
        keys=json.loads(fn.read_text('utf8'))
        tests.extend((fn.stem+'-'+str(i),{**rig.mesh,**keys[i]}) for i in sorted(set([0,len(keys)//3,len(keys)//2,2*len(keys)//3,len(keys)-1])))
    summary={}
    for name,frame in tests:
        v=skin(shirt,frame)
        h=skin(head,frame)
        # Cast towards the anterior/posterior cloth walls in the rotated
        # ribcage frame, so deep bends do not look out through the collar.
        q=rig.inv(rig.fk(frame,'spine_04')[1])
        q=rig.qmul(rig.fk(rig.mesh,'spine_04')[1],q)
        v=[rig.turn(q,x) for x in v]
        h=[rig.turn(q,x) for x in h]
        search=collections.defaultdict(list)
        for inds in shirt['faces']:
            f=[v[j] for j in inds]
            lo,hi=min(x[2] for x in f),max(x[2] for x in f)
            for k in range(int(lo//3),int(hi//3)+1):search[k].append(f)
        lower=[t for t,q in zip(h,head['p']) if q[2]<152.]
        miss=visible(search,lower)
        summary[name]=[len(lower),len(miss)]
        print(name,len(lower),len(miss))
    return summary
if __name__=='__main__':
    output=survey(shirt)
    (here/'fit_check.json').write_text(json.dumps(output,indent=2)+'\n','utf8')
