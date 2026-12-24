"""Wrap the fuel hatch into the actual right rear quarter, including all four collision shapes."""
from pathlib import Path
import struct,hashlib,math,json
q=Path(__file__).resolve().parent
assets=q.parents[1]/'Rayon1992'/'BuildArt'
def build():
 t=json.loads((assets/'motor131.json').read_text('utf8'))['meshes']
 models=[]
 for k in range(5):
  name=('CrushCrumpleB%dv'%k if k else 'CrumpleB')+'11v131'
  with open(assets/(name+'.bin'),'rb') as f:
   for layer,n,nt in t[name]:
    v=[(100*y,100*z,100*x)for x,y,z,*_ in struct.iter_unpack('<11f',f.read(44*n))]
    tris=list(struct.iter_unpack('<3I',f.read(4*nt)))
    if layer=='Seven5':break
   if not k:base=tris
   assert layer=='Seven5' and base==tris and len(v)==654
   models.append(v)
 candidates=[]
 for tri in base:
  p,r,s=[models[0][i]for i in tri]
  if max(p[0],r[0],s[0])<146 or min(p[0],r[0],s[0])>164 or min(p[2],r[2],s[2])>-57:continue
  det=(r[0]-p[0])*(s[1]-p[1])-(r[1]-p[1])*(s[0]-p[0])
  if abs(det)>1e-8:candidates.append((p,r,s,det,tri))
 def sample(x,z):
  hits=[]
  for p,r,s,d,ids in candidates:
   a=((x-p[0])*(s[1]-p[1])-(z-p[1])*(s[0]-p[0]))/d
   b=((r[0]-p[0])*(z-p[1])-(r[1]-p[1])*(x-p[0]))/d
   coeff=(1-a-b,a,b)
   if min(coeff)<-1e-5:continue
   hits.append((sum(c*models[0][i][2]for c,i in zip(coeff,ids)),coeff,ids))
  assert hits,(x,z)
  depth,co,ids=min(hits)
  return [tuple(sum(c*m[i][axis]for c,i in zip(co,ids))for axis in range(3))for m in models]
 def edge(i):
  radius=1.02-i
  for k,(xc,zc) in enumerate(((6.19,5.19),(-6.19,5.19),(-6.19,-5.19),(6.19,-5.19))):
   for j in range(7):
    a=math.pi*(k+j/6)/2
    yield 155.+xc+radius*math.cos(a),79.9+zc+radius*math.sin(a)
   for j in range(1,56):
    dx=xc*(1-2*j/56) if k%2==0 else xc
    dz=zc*(1-2*j/56) if k%2==1 else zc
    notch=0.86*(1+math.cos(math.pi*dz/1.76))*.5 if k==3 and abs(dz)<1.76 else 0
    yield 155.+dx+radius*math.cos(a)-notch*i/.65,79.9+dz+radius*math.sin(a)
 layers=[[]for _ in range(5)];tri=[];prev=None
 for inset,lift,col in ((0,.113,'612822'),(.08,.14,'321a17'),(.19,.125,'1c1211'),(.42,.123,'190f0f'),(.52,.19,'51241f'),(.6,.21,'91483e'),(.66,.121,'7b3831')):
  row=[]
  tint=[(int(col[o:o+2],16)/255.)**2.2 for o in (0,2,4)]
  for x,z in edge(inset):
   row.append(len(layers[0]))
   for v,(xx,zz,yy),(xx1,zz1,yy1),(xx2,zz2,yy2) in zip(layers,sample(x,z),sample(x+.02,z),sample(x,z+.02)):
    a=(yy1-yy,xx1-xx,zz1-zz);b=(yy2-yy,xx2-xx,zz2-zz)
    n=(a[2]*b[1]-a[1]*b[2],a[0]*b[2]-a[2]*b[0],a[1]*b[0]-a[0]*b[1])
    mag=math.hypot(*n)
    assert n[0]<0 and mag>1.e-6
    v.append(((yy-lift)*.01,xx*.01,zz*.01,*(t/mag for t in n),(x-147)/16,(z-72)/16,*tint))
  if prev:
   for i in range(len(row)):
    a,b,c,d=prev[i-1],row[i-1],row[i],prev[i]
    tri.extend(((a,b,c),(a,c,d)))
  prev=row
 data={}
 for k,v in enumerate(layers):
  for i,j,l in tri:
   a,b,c=v[i],v[j],v[l]
   assert ((b[1]-a[1])*(c[2]-a[2])-(b[2]-a[2])*(c[1]-a[1]))<0
  data['Hatch17Q%d'%k]=[('Iron',v,tri)]
 return data
if __name__=='__main__':
 for k,ls in build().items():print(k,len(ls[0][1]),len(ls[0][2]),ls[0][1][0][:3])
