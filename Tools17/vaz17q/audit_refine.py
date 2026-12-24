"""Verify footwell surfaces by casting rays from the actual QA camera origin.
Every ray to a sample of the inner deck or lower firewall must hit opaque trim.
"""
from pathlib import Path
import runpy,json
base=Path(__file__).resolve().parent
kit=runpy.run_path(str(base/'fleet.py'))
refine=runpy.run_path(str(base/'refine.py'))
sub=kit['sub'];cross=kit['cross']
def dot(a,b):return sum(u*v for u,v in zip(a,b))
def intersects(cam,ray,face):
    a,e,f,N=face
    h=cross(ray,f); k=dot(e,h)
    if k<=1.e-10:return False
    s=sub(cam,a);u=dot(s,h)/k
    if u<-.00001 or u>1.00001:return False
    q=cross(s,e); v=dot(ray,q)/k
    if v<-.00001 or v+u>1.00001:return False
    return .00001<dot(f,q)/k<=1.00001

reports={}
for model in ('Seven','Penny'):
    old=model=='Penny'
    orig=kit['cabin'](old)
    layers=refine['make_cabin'](model)
    cam=(.38,-.16,1.14)
    mid=-.017 if old else 0.
    _,v,t=layers[1]
    faces=[]
    for i,j,k in t[len(orig[1][2]):]:
        a,b,c=v[i][:3],v[j][:3],v[k][:3]
        e,f=sub(b,a),sub(c,a)
        n=cross(e,f)
        assert dot(n,v[i][3:6])>0.
        faces.append((a,e,f,n))
    samples=[(mid+.025*i,-.80+.03*j,.32)for i in range(-24,25)for j in range(49)]
    samples.extend((mid+.025*i,-.90,.34+.02*j)for i in range(-24,25) for j in range(18))
    missing=[p for p in samples if not any(intersects(cam,sub(p,cam),face)for face in faces)]
    assert not missing,missing[:4]
    reports[model]=dict(rays=len(samples),missed=len(missing),camera=cam,deltaTriangles=sum(len(T)-len(U)for (_,_,T),(_,_,U)in zip(layers,orig)))
print(reports)
(base/'refine_audit.json').write_text(json.dumps(reports,indent=2),'utf8')
