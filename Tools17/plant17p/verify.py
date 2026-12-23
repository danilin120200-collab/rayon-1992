"""Plant17P. Verify source geometry, grip fit and PCM loop separately from the packaged gameplay checks."""
import math,json,sys,wave,struct
from pathlib import Path
w=Path(__file__).resolve().parent
sys.path.insert(0,str(w.parent/'act17c'))
from actions import *
from editor import readmesh
def load(path):return json.loads(path.read_text('utf-8-sig'))
actors={v[0]:v for v in (json.loads(row) for row in (w.parent/'scene17p.jsonl').read_text('utf8').splitlines())}
pin=load(w/'pin.json')
roster=load(w.parent/'crowd17f'/'roster.json')
report={}
def lever_length(id):
    key=actors[id][2][3:]
    src=w.parent/'plant15'
    with (src/(key+'.bin')).open('rb') as f:
        for slot,n,m in load(src/'plant15.json')['meshes'][key]:
            v=list(struct.iter_unpack('<11f',f.read(44*n)))
            f.read(4*m)
            if slot=='FighterLeather09':
                axis=list(zip(*v))[1]
                return -50*(min(axis)+max(axis))
    raise RuntimeError(id)
for i,name in enumerate(('Sergey','Andrey','Yura','Grigory')):
    pos,yaw,width,h,hh,n,ctrl=roster[name]
    assert yaw==180 and h==hh
    for series,path in [('F',w.parent/'crowd17f'),('P',w)]:
        fs=load(path/('keys_'+name+series+'.json'))
        assert len(fs)==n+1
        for j,(s,d) in enumerate(sides):
            label='Crank15'+str(i)+s.upper()
            pivot=actors[label][3]
            assert length(sub(pivot,ctrl[j][:3]))<.01
            radius=lever_length(label)
            _,_,_,mid,stroke,offset=ctrl[j]
            dx,dy=(8.,-3.15) if series=='F' else pin[s][:2]
            err=[]
            for key,pose in enumerate(fs):
                phase=math.tau*key/n
                mix=min(1.,max(0.,.7+.92*math.sin(phase+math.radians(87*i))))
                if (i%2)!=j:mix=1.-mix
                angle=math.radians(mid+stroke*mix*math.sin((3 if i%2==j else 4)*phase+math.radians(offset)))
                desired=add(pivot,[0.,radius*math.cos(angle),-radius*math.sin(angle)])
                wrist,rot=fk(pose,'hand_'+s)
                x,y,z=add(wrist,turn(rot,[d*dx,d*dy,0.]))
                actual=add(pos,[-x*width,-y*h,z*h])
                err.append(length(sub(actual,desired)))
            report.setdefault(label,dict(radius_cm=round(radius,3),frames=n+1))[series+'_max_cm']=round(max(err),5)
            if series=='P':assert max(err)<.05,(name,s,max(err))
for row in report.values():assert row['P_max_cm']<row['F_max_cm']
for name,info in load(w/'assets.json').items():
    assert actors[info['label']][2]==info['base']
    for (verts,tri),(_,n,t) in zip(readmesh(name,info),info['layers']):
        assert len(verts)==n and len(tri)*3==t
        assert all(math.isfinite(x) for vertex in verts for x in vertex)
with wave.open(str(w/'VectorMill17P.wav'),'rb') as wav:
    assert wav.getnchannels()==1 and wav.getframerate()==32000 and wav.getnframes()==384000
    pcm=list(struct.iter_unpack('<h',wav.readframes(wav.getnframes())))
    assert abs(pcm[0][0]-pcm[-1][0])<1000 and max(abs(i[0]) for i in pcm)<26000
(w/'check.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print(report)
