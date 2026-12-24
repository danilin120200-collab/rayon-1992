"""BVH pair checks against the exported body, arches, roof and live door in shell space."""
from pathlib import Path
w=Path(__file__).parent
exec((w.parent/'cast17i'/'outer.py').read_text('utf8').split('skin=Skin(')[0])
sys.path.insert(0,str(w))
sys.path.insert(0,str(w.parent))
import motion as mo
import car15_mesh as car
head=Skin(source(w.parent/'fit17C'/'Face17.fbx'))
suit=Skin(source(w.parent/'cast17i'/'Training17I.fbx'))
def geometry(name):
    verts=[];faces=[];slots=[]
    for mat,v,t in car.rows(name):
        if mat=='AmbientTyre':continue
        faces.extend((t+len(verts)).tolist())
        slots.extend([mat]*len(t))
        verts.extend((v[:,[1,0,2]]*100.).tolist())
    return np.array(verts),faces,slots
def rot(angle):
    a=math.radians(angle)
    s,c=math.sin(a),math.cos(a)
    return np.array([[c,s,0],[-s,c,0],[0.,0.,1.]])
def bvh(v,f):return BVHTree.FromPolygons(v.tolist(),f)
v,t,m=geometry('Press134Cabin132')
cab=bvh(v,t)
def run(side,name,fs):
    door_v,door_t,door_m=geometry('Press134Door'+('L'if side==1 else 'R')+'11')
    results={}
    for sample in range(34,len(fs)*2-1):
        i=sample/2.
        f=fs[int(i)] if int(i)==i else mo.mix(fs[int(i)],fs[int(i)+1],.5)
        if i<17:continue
        t0=i/60.
        at,_,face=mo.frame(t0,side)
        a=63*side*(mo.gate(t0,.144,.372)-mo.gate(t0,.728 if side>0 else .654,.933 if side>0 else .818))
        v2=door_v@rot(a)+[-91.6,side*78.7,66.7]
        door=bvh(v2,door_t)
        data={}
        for mesh,tag in [(head,'head'),(suit,'suit')]:
            z=mesh.pose(transforms(f))*np.array([1.,-1.,1.])@rot(90+face)+at
            obj=bvh(z,mesh.faces)
            for carbody,id,slots in [(cab,'Cab',m),(door,'Door',door_m)]:
                hits=obj.overlap(carbody)
                points={}
                for j,k in hits:
                    vertex=mesh.faces[j][0]
                    alt=mesh.v[vertex,2]
                    body=tag if tag=='head' else ('shoes' if alt<=14 else 'shins' if alt<45 else 'knee' if alt<=63 else 'lap' if alt<86 else 'chest')
                    key=body+'_'+id+'_'+slots[k]
                    points.setdefault(key,[]).append(z[vertex])
                for key,p in points.items():
                    data[key]=[len(p), *np.round(np.mean(p,axis=0)).astype(int).tolist()]
        results[str(int(i)) if i==int(i) else str(i)]=data
        if data:print(name,i,data)
    (w/(name+'Hits.json')).write_text(json.dumps(results),'utf8')
for side,key,new in [(1,'BoardC','BoardLeftR'),(-1,'BoardRC','BoardRightR')]:
    orig='--initial' in sys.argv
    run(side,key if orig else new,mo.legs(key) if orig else json.loads((w/(new+'.json')).read_text('utf8')))
