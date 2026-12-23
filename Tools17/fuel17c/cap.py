"""Fender projection. Right handed model X is UE Y. Distances below in centimetres."""
import struct,math,json
from pathlib import Path
w=Path(__file__).parent
base=w.parents[1]/'Rayon1992'/'BuildArt'
d=json.loads((base/'crash134.json').read_text('utf8'))
spec=d.get('meshes',d)
panels=[]
for key in ['Press134CrumpleB11v131','Press134FlankR11','Press134FlankL11','Press134Cabin132']:
    with (base/(key+'.bin')).open('rb') as f:
        for slot,n,idx in spec[key]:
            v=[(100*y,100*z,100*x) for x,y,z,*_ in struct.iter_unpack('<11f',f.read(44*n))]
            for i,j,k in struct.iter_unpack('<3I',f.read(idx*4)):
                p,q,r=v[i],v[j],v[k]
                if max(p[0],q[0],r[0])<143 or min(p[0],q[0],r[0])>167:continue
                if max(p[1],q[1],r[1])<70 or min(p[1],q[1],r[1])>90:continue
                if min(p[2],q[2],r[2])>-52:continue
                panels.append((p,q,r,key,slot))
        assert not f.read(1)
print('fender candidates',len(panels),sorted(set((a,b) for *_,a,b in panels)))
def surface(x,z):
    hits=[]
    for p,q,r,key,slot in panels:
        d=(q[0]-p[0])*(r[1]-p[1])-(r[0]-p[0])*(q[1]-p[1])
        if abs(d)<1e-8:continue
        u=((x-p[0])*(r[1]-p[1])-(r[0]-p[0])*(z-p[1]))/d
        v=((q[0]-p[0])*(z-p[1])-(x-p[0])*(q[1]-p[1]))/d
        if min(u,v,1-u-v)<-1e-6:continue
        hits.append((p[2]*(1-u-v)+q[2]*u+r[2]*v,key,slot))
    return sorted(hits)
# A stretched rectangular pressing with 8.6 mm rounded corners. The original
# quarter panel remains visible inside the contour, including its paint shader.
verts=[]
indices=[]
x0,z0=155.,79.9
def pos(x,z):
    y,key,mat=surface(x,z)[0]
    assert key=='Press134CrumpleB11v131' and mat=='Seven5'
    return y
def point(x,z,lift):
    return pos(x,z)-lift
def normal(x,z):
    nx=(pos(x+.04,z)-pos(x-.04,z))/.08
    nz=(pos(x,z+.04)-pos(x,z-.04))/.08
    size=math.sqrt(nx*nx+nz*nz+1.)
    return (nx/size,-1./size,nz/size)
def append(x,z,lift,tone):
    y=point(x,z,lift)
    nx,ny,nz=normal(x,z)
    # mesh builder consumes (UE Y,UE X,UE Z) in metres.
    color=[(int(tone[t:t+2],16)/255.)**2.2 for t in (0,2,4)]
    i=len(verts)
    verts.append((y*.01,x*.01,z*.01,ny,nx,nz,(x-x0)/32+.5,(z-z0)/32+.5,*color))
    return i
def edge(u):
    r=.86-u
    dx=7.21-.86
    dz=6.21-.86
    for i,(cx,cz) in enumerate(((dx,dz),(-dx,dz),(-dx,-dz),(dx,-dz))):
        for j in range(7):
            t=math.pi*(i+j/6)/2
            yield x0+cx+r*math.cos(t),z0+cz+r*math.sin(t)
        count=7 if i%2==0 else 110
        for j in range(1,count):
            x=cx*(1-2*j/count) if i%2==0 else cx
            z=cz if i%2==0 else cz*(1-2*j/count)
            if i%2:
                if z<-1.85:
                    if z<-4.85 and j%2:continue
                elif i==3 and z<1.85:
                    if j%4:continue
                elif j%16:continue
            # Quiet finger recess pressed into the lid on its trailing edge.
            notch=.38*(.5+.5*math.cos(math.pi*z/1.53)) if i==3 and abs(z)<1.53 else 0.
            yield x0+x+r*math.cos(t)-notch*u/.42,z0+z+r*math.sin(t)
prev=None
for inset,height,col in ((0.,.069,'542320'),(.083,.074,'271717'),(.249,.072,'1d1514'),(.327,.079,'361817'),(.394,.072,'762e29')):
    row=[append(x,z,height,col) for x,z in edge(inset)]
    if prev:
        for i in range(len(row)):
            a,b,c,d=prev[i-1],row[i-1],row[i],prev[i]
            indices.extend((a,b,c,a,c,d))
    prev=row
clearance=[]
def ue(v):
    return (v[1]*100,v[0]*100,v[2]*100)
for j in range(0,len(indices),3):
    a,b,c=[ue(verts[k]) for k in indices[j:j+3]]
    signed=(b[0]-a[0])*(c[2]-a[2])-(c[0]-a[0])*(b[2]-a[2])
    assert signed<0,signed
    for s,t in ((0,0),(.5,0),(.5,.5),(0,.5),(1/3,1/3)):
        x,y,z=[a[k]*(1-s-t)+b[k]*s+c[k]*t for k in range(3)]
        clearance.append(pos(x,z)-y)
print('fitted',len(verts),len(indices)//3,'centre y',pos(x0,z0),'min/max clearance (mm)',min(clearance)*10,max(clearance)*10)
assert min(clearance)>.008 and max(clearance)<.116
key='Cap17C'
with (w/(key+'.bin')).open('wb') as f:
    for v in verts:f.write(struct.pack('<11f',*v))
    f.write(struct.pack('<%dI'%len(indices),*indices))
(w/'parts.json').write_text(json.dumps({key:[['Iron',len(verts),len(indices)]]})+'\n','utf8')
(w/'clearance.json').write_text(json.dumps(dict(samples=len(clearance),centre_cm=[x0,pos(x0,z0),z0],min_gap_mm=min(clearance)*10,max_gap_mm=max(clearance)*10,panel='Press134CrumpleB11v131',triangles=len(indices)//3),indent=2)+'\n','utf8')
