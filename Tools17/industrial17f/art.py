"""Blender 4.5.18 background job. Export UE mesh buffers in project coordinates (metres)."""
from pathlib import Path
import sys, os, math, zlib, hashlib, random, json, struct, bpy, bmesh, numpy as np
from math import sin, cos, pi, tau, sqrt
from collections import defaultdict
from functools import lru_cache
out=Path(__file__).resolve().parent
src=out.parents[1]/'lab17'/'Rayon1992'/'SourceArt'
# Reuse exact project buffer conventions, redirecting all generated files to this workspace.
helpers=(src/'mesh.py').read_text('utf-8-sig')
world={'materials':{},'meshes':{},'instances':[]}
exec(helpers[helpers.index('def mat('):helpers.index('def save_world(')])
rot=(src/'ring09.py').read_text('utf-8-sig')
STEEL='878b82'
exec(rot[rot.index('def ring('):rot.index('def turn(')])
r=random.Random(92017)
X=(1,0,0);Y=(0,1,0);Z=(0,0,1)
DARK='272420';BRASS='b3945c';ZINC='998e79';RED='963922'
P='Powder17F';A='Fan17F';R='RingVinyl17F'
def write_png(path,ar):
    import zlib
    def block(k,buf):return struct.pack('>I',len(buf))+k+buf+struct.pack('>I',zlib.crc32(k+buf))
    pix=np.clip(ar,0,255).astype('uint8')
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+block(b'IHDR',struct.pack('>IIBBBBB',pix.shape[1],pix.shape[0],8,2,0,0,0))+block(b'IDAT',zlib.compress(b''.join(b'\0'+v.tobytes() for v in pix),3))+block(b'IEND',b''))
def coated(k,textile=False):
    """Tileable pitted enamel and twill-backed vinyl. Metal exposed only in actual chips."""
    maps=out/'maps'; maps.mkdir(exist_ok=True)
    N=1024
    rng=np.random.default_rng(411)
    y,x=np.mgrid[0:N,0:N].astype('f')
    def fbm(nx,ny=None):
        ny=ny or nx
        t=rng.standard_normal((ny,nx),dtype='f')
        def blend(t,dim,n):
            u=np.arange(N)*n/N
            a=np.floor(u).astype('i')
            w=(u-a).astype('f')
            w=w*w*(3-2*w)
            if dim==0:w=w[:,None]
            return t.take(a,axis=dim)*(1-w)+t.take((a+1)%n,axis=dim)*w
        return blend(blend(t,1,nx),0,ny)
    grain=rng.standard_normal((N,N),dtype='f')
    nm=fbm(6)+.76*fbm(20)+.58*fbm(70)+.34*fbm(250)
    if textile:
        weave=.6*np.sin((x+y)*tau*210/N)+.27*np.cos(y*tau*270/N)+.17*grain
        f=223+7*nm+7*weave
        diff=[f,f-2,f-4]
        height=.31*weave+nm*.8
        mask=[236+11*weave,163+13*nm+10*grain,0*nm]
    else:
        stain=np.clip((nm+.31*fbm(143,8)+.22*grain-1.68)*1.6,0,1)
        pock=np.clip((nm+.29*fbm(200)+.22*grain-2.37)*3.,0,1)
        f=230-10*nm+6*grain
        diff=[f-stain*47,f-stain*111,f-stain*154]
        height=nm*.42+.11*grain+stain*.84-pock*2.7
        mask=[248-75*pock-15*stain,132+19*nm+41*stain-72*pock,12+182*pock]
    n=np.stack([np.roll(height,1,axis=i)-np.roll(height,-1,axis=i) for i in [1,0]]+[np.ones_like(nm)*2.5],axis=2)
    n[:,:,1]*=-1 # project importer inverts OpenGL Y
    n/=np.linalg.norm(n,axis=2,keepdims=True)
    for suffix,data in [('_D',np.stack(diff,2)),('_N',127.5+127.5*n),('_ORM',np.stack(mask,2))]:
        write_png(maps/(k+suffix+'.png'),data)
    mat(k,tex=k+'_D.png',norm=k+'_N.png',orm=k+'_ORM.png',rough=1,metal=1)
@lru_cache(maxsize=256)
def rounded(w,d,h,b):
    # Apply actual bevels in Blender, split corner normals and transfer metric face UVs.
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1.)
    for v in bm.verts:v.co.x*=w;v.co.y*=d;v.co.z*=h
    bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(min(w,d,h)*.42,b),segments=2,affect='EDGES',profile=.5)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.normal_update()
    pts=[]; ns=[]; uv=[]; idx=[]
    for f in bm.faces:
        n=f.normal
        axis=max(range(3),key=lambda j:abs(n[j]))
        for v in f.verts:
            pts.append(tuple(v.co));ns.append(tuple(n if abs(n[axis])>.99 else v.normal))
            uv.append((v.co[0 if axis else 1],-v.co[1 if axis==2 else 2]))
            idx.append(len(idx))
    bm.free()
    return pts,ns,uv,idx
def soft(m,k,x,y,z,w,d,h,c,b=.01):
    pts,ns,uv,idx=rounded(w,d,h,b)
    m.add(k,[(x+i,y+j,z+l) for i,j,l in pts],ns,[(x+u+y,-z+v) for u,v in uv],c,idx)
def pipe(m,k,pts,rad,tint,n=8):
    for p,q in zip(pts,pts[1:]):m.rod(k,p,q,rad,tint,n,cap=False)
def point(m,label,x=0,y=0,z=0,limit=2500,yaw=0):
    world['instances'].append([label,m.name,x,y,z,limit,yaw])
def finish(m,label=None,x=0,y=0,z=0,limit=2500,yaw=0):
    known=world['materials'].copy()
    for key in m.layers:world['materials'].setdefault(key,{})
    # Eliminate UV aliasing between disjoint components and reject malformed mesh data.
    for key,(v,t) in m.layers.items():
        vs=np.asarray(v,dtype='<f4')
        tri=vs[np.asarray(t).reshape(-1,3),:3]
        length=np.linalg.norm(vs[:,3:6],axis=1)
        assert np.min(length)>.97,(key,min(length))
        n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        assert (np.linalg.norm(n,axis=1)>1.e-10).all(),key
    m.save()
    world['materials']=known
    point(m,label or m.name,x,y,z,limit,yaw)
if __name__=="__main__":
    coated(P)
    coated(R,True)
    mat(A,rough=.41,metal=.65)
    for script in ('bays','works','hall'):
        p=out/(script+'.py')
        if p.exists():exec(compile(p.read_text('utf8'),str(p),'exec'))
    (out/'parts.json').write_text(json.dumps(world,indent=2),'utf8')
