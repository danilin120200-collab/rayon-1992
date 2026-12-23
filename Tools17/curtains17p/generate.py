"""Bake from original artist buffers. Coordinates in metres, artwork X/Y -> UE Y/X."""
from pathlib import Path
import numpy as np,json,math,sys,re,hashlib
from collections import defaultdict
out=Path(__file__).resolve().parent
w=out.parent
city=json.loads((w/'city15/city15.json').read_text('utf8'))
rows=[json.loads(l)for l in (w/'scene17p.jsonl').open(encoding='utf8')]
def read(key,label):
 f=w/'city15';spec=city['meshes'].get(key)
 with (f/(key+'.bin')).open("rb") as b:
  for i,(k,n,t) in enumerate(spec):
   vs=np.fromfile(b,'<f4',count=11*n).reshape(n,11)
   ix=np.fromfile(b,'<u4',count=t).reshape(-1,3)
   if k==label or label==i:return vs,ix
def houses():
 for n,t,sm,p,ct,box,rot,col,m,*_ in rows:
  key=sm[3:]
  if not (re.match(r'City15_Split136_(Block|NoSeven).*_0_',key) or re.fullmatch('Zavodskaya15_[1-7]',key)):continue
  sy=box[1]/2368 if n=='WestHomes134_0' else 1.
  yaw=math.radians(rot[1])
  co,si=math.cos(yaw),math.sin(yaw)
  transform=np.array([[-si*sy,co,0],[co*sy,si,0],[0,0,1]])
  v,_=read(key,'PantryPane')
  for quad in v.reshape(-1,4,11):
   if quad[:,2].max()>3.54: continue
   world=quad[:,:3]@transform.T+np.array(p)/100
   yield n,key,quad,world,transform

assets={}
def write(key,parts,**spec):
    path=out/(key+'.bin')
    layers=[]
    with path.open('wb') as b:
        for slot,v,i in parts:
            v=np.asarray(v,dtype='<f4');i=np.asarray(i,dtype='<u4')
            assert v.shape[1]==11 and i.shape[1]==3 and i.max()<len(v)
            assert np.isfinite(v).all()
            v.tofile(b);i.tofile(b)
            layers.append([slot,len(v),i.size])
    spec.update(layers=layers,digest=hashlib.sha256(path.read_bytes()).hexdigest())
    assets[key]=spec

def rebuild():
    original='SplitWall15'
    sections=[]
    ntrim=0
    for slot,_,_ in city['meshes'][original]:
        v,i=read(original,slot)
        if slot in ('Panel','Oxide'):
            tri=v[i,:3]
            l,h=tri.min(1),tri.max(1)
            aligned=(l[:,0]>23.09)&(h[:,0]<23.405)&(h[:,2]<2.36)
            pier=aligned&(l[:,1]>-51.09)&(h[:,1]<-50.91)&(h[:,1]>-50.99)
            # Strip three spans including anchors and the edge post of the covered end.
            remove=aligned&(l[:,1]>-51.0)&(h[:,1]<-41.88)&~pier
            # Refit the last complete span. Preserve the end post thickness.
            post=aligned&(l[:,1]>-51.09)&(h[:,1]<-50.91)&~remove
            scale=aligned&(l[:,1]>-54.)&(h[:,1]<-51.)&~post
            v[np.unique(i[scale]),1]=-54.+(v[np.unique(i[scale]),1]+54.)*((3.-.894)/3.)
            v[np.unique(i[post]),1]-=.894
            ntrim+=int(remove.sum())
            indices,inv=np.unique(i[~remove],return_inverse=True)
            v,i=v[indices],inv.reshape(-1,3)
            tri=v[i,:3]
            l,h=tri.min(1),tri.max(1)
            for x in (-50.035,-44.125):
                hits=(l[:,0]<23.41)&(h[:,0]>22.85)&(l[:,1]<x+.80)&(h[:,1]>x-.80)&(h[:,2]>1.44)
                assert not hits.any(),(slot,x,np.sum(hits))
        sections.append((slot,v,i))
    assert ntrim>=170,ntrim
    write('SplitWall17P',sections,label='EastWest09_164',base='SM_'+original,trimmed=ntrim)

def drape(q,rng,vs,ids):
    # Pleat pitch, fabric tint, edge shadow and hem vary from room to room.
    fn=q[0,3:6]
    u=np.array([-fn[1],fn[0],0.])
    c=q[:,:3].mean(0)
    width=np.ptp(q[:,:3]@u)+.18
    height=np.ptp(q[:,2])+.19
    folds=int(rng.integers(8,12))
    count=folds*4
    rgb=np.array(rng.choice([[.30,.234,.166],[.231,.238,.179],[.53,.39,.256],[.295,.28,.234],[.269,.207,.185],[.15,.188,.186]]))*rng.uniform(.43,.88)
    phase=rng.random()*6.
    base=len(vs)
    for j,(z,g) in enumerate(((0.,.66),(.146,.89),(.894,1.),(1.,.72))):
        for i in range(count+1):
            t=i/count
            a=math.tau*folds*t+.26*math.sin(phase+t*10+z*.65)
            wave=math.sin(a)
            d=.084+.029*wave+.004*math.sin(2*a+.35)+.003*math.sin(math.pi*z)
            x=(t-.5)*width*(1.025-.025*z)
            p=c+x*u-fn*d+np.array([0.,0.,(z-.5)*height])
            normal=fn+u*(math.cos(a)*math.tau*folds*.029/width)
            normal=normal/np.linalg.norm(normal)
            col=rgb*(.84-.23*wave)*g*(.95+.05*math.cos(3.14*t))
            vs.append([*p,*normal,t,1.-z,*col])
            if j and i:
                d=len(vs)-1
                ids.extend(((d-count-2,d-count-1,d),(d-count-2,d,d-1)))
    data=np.array(vs[base:])
    depths=-(data[:,:3]-c)@fn
    assert min(depths)>.048 and max(depths)<.125
    tri=data[np.array(ids[-6*count:])-base,:3]
    assert (np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])@fn>0).all()

def curtains():
    groups=defaultdict(list)
    for label,key,q,world,T in houses():
        # End volumes at the two sides, corner apartments whose straight wall
        # gives way to the adjacent end room and the compressed western facade.
        end=abs(q[0,3])>.99
        narrow=label=='WestHomes134_0' and np.ptp(q[:,:3]@np.array([1.,0.,0.]))*np.linalg.norm(T[:,0])<1.24
        corner=abs(q[:,0].mean())>21.7
        if not (end or narrow or corner):continue
        groups[(key,narrow or label=='WestHomes134_0')].append((label,q,world))
    total=0
    for num,((key,_),items) in enumerate(sorted(groups.items())):
        labels=sorted(set(t[0] for t in items))
        vs=[];idx=[];rooms={}
        rng=np.random.default_rng(19317+num)
        for label,q,world in items:
            rooms.setdefault(label,[]).append(world.mean(0).round(3).tolist())
            if label==labels[0]:drape(q,rng,vs,idx)
        assert len(set(map(len,rooms.values())))==1
        total+=len(items)
        write('Curtains17P_%02d'%num,[('RoomFold11',vs,idx)],parents=labels,positions=rooms,source='SM_'+key)
    assert sum(len(s.get('parents',[])) for s in assets.values())==20
    print('17P curtains:',total,'windows;',sum(t['layers'][0][2]//3*len(t.get('parents',[])) for t in assets.values()),'triangles')
rebuild()
curtains()
(out/'assets.json').write_text(json.dumps(assets,indent=2),'utf8')
print('17P fence removed triangles',assets['SplitWall17P']['trimmed'])
