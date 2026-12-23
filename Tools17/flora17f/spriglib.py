"""Author and export the courtyard's living meshes inside Blender 4.5.
Metres, +Z up. UE exporter swaps XY and reverses the coordinate basis.
Wind and AO are separate. A height field fixes the girdle at the roots.
"""
from pathlib import Path
import math, json, random, collections, sys
import bpy, numpy as np
from mathutils import Vector as V
from math import pi,cos,sin,atan2,sqrt,exp
base=Path(__file__).parent
tmp=base.parent
R=random.Random(9201619)
U=R.uniform
C=R.choice
T=2*pi
Z=V((0.,0.,1.))
VX=V((1.,0.,0.))
VY=V((0.,1.,0.))
D=lambda a,z=0.:V((cos(a),sin(a),z))
def vunit(v):
 return v.normalized() if v.length_squared>1e-10 else Z.copy()
def lin(a,b,t):return a+(b-a)*t
def sat(a):return min(1.,max(0.,a))
def step(x):return sat(x)*sat(x)*(3.-2.*sat(x))
def rgb(c,q):return tuple(max(.001,min(1.,v*q)) for v in c)
def rng():return U(0,1)
def emit(msg):
 print(msg,flush=True)
 with open(base/'generation.log','a') as f:f.write(msg+'\n')
bpy.ops.wm.read_factory_settings(use_empty=True)
state={'models':{},'aliases':{},'species':{},'verge':{},'budget':{}}
class Part:
 def __init__(self):self.coord=[];self.normal=[];self.uv=[];self.clr=[];self.faces=[]
 def v(self,p,n,uv,c):
  self.coord.append(tuple(p));self.normal.append(tuple(vunit(n)));self.uv.append(uv);self.clr.append(tuple(c))
  return len(self.coord)-1
 def tri(self,a,b,c):self.faces.append((a,b,c))
 def quad(self,a,b,c,d):
  self.tri(a,b,d);self.tri(b,c,d)
 def dump(self,file,key,slot,position):
  # Build a real Blender mesh and validate its topology before export.
  mesh=bpy.data.meshes.new(key+'_'+slot)
  mesh.from_pydata(self.coord,[],self.faces);mesh.update()
  if mesh.validate(verbose=False):raise ValueError((key,slot,'invalid mesh'))
  nv=len(mesh.vertices);nt=len(mesh.polygons)
  assert nv==len(self.coord) and nt==len(self.faces)
  obj=bpy.data.objects.new(key+'_'+slot,mesh)
  bpy.context.scene.collection.objects.link(obj)
  obj.location=position
  idx=np.empty(nt*3,'i')
  mesh.loops.foreach_get('vertex_index',idx);idx=idx.reshape(-1,3)
  # Export split UVs, normal cones and painted ambient occlusion.
  xyz=np.empty(nv*3,'f');mesh.vertices.foreach_get('co',xyz)
  xyz=xyz.reshape(-1,3)
  uv=np.asarray(self.uv,np.float32)
  mesh.uv_layers.new(name='Texcoord').data.foreach_set('uv',uv[idx.ravel()].ravel())
  raw=np.column_stack([xyz,self.normal,uv,self.clr]).astype('<f4')
  assert raw.shape==(nv,11) and np.isfinite(raw).all()
  delta=xyz[idx[:,1]]-xyz[idx[:,0]];sigma=xyz[idx[:,2]]-xyz[idx[:,0]]
  area=np.linalg.norm(np.cross(delta,sigma),axis=1)
  assert (area>1e-10).all(),(key,slot,float(area.min()))
  if slot.startswith('Flora16') and slot not in ('Flora16Bole','Flora16Silver','Flora16Loam','Flora16Stick','Flora16Whisk'):
   assert (uv>=0).all() and (uv<=1).all(),(slot,uv.min(),uv.max())
  mesh.color_attributes.new(name='Occlusion',type='FLOAT_COLOR',domain='POINT').data.foreach_set('color',np.column_stack([raw[:,8:],np.ones(nv,'f')]).astype('f').ravel())
  mesh.polygons.foreach_set('use_smooth',np.ones(nt,'?'))
  mesh.normals_split_custom_set_from_vertices(self.normal)
  bpy.context.view_layer.update()
  raw.tofile(file)
  idx.astype('<u4').tofile(file)
  return [slot,nv,nt*3]
def write(key,parts,offset=(0,0,0)):
 assert key not in state['models'],key
 with open(base/(key+'.bin'),'wb') as f:
  layers=[p.dump(f,key,m,offset) for m,p in parts if len(p.faces)>0]
 assert layers,key
 state['models'][key]=layers
 n=sum(l[2] for l in layers)//3
 emit('%s: %d tris'%(key,n))
def tube(p,points,radii,sides,color,axis=False,lump=.045,lum=1.,uvsize=1.27):
 rings=[];a0=U(-pi,pi);d=0.;last=None;ph=U(0,T);tex=U(0,1)
 for j,(center,radius) in enumerate(zip(points,radii)):
  if j:d+=(center-points[j-1]).length
  axisz=vunit(points[min(j+1,len(points)-1)]-points[max(0,j-1)])
  if last is None:
   side=vunit(axisz.cross(VX if abs(axisz.x)<.72 else VY))
  else:
   side=vunit(last-axisz*last.dot(axisz))
  last=side;up=vunit(axisz.cross(side))
  ring=[]
  for i in range(sides+1):
   a=a0+T*i/sides
   rad=side*cos(a)+up*sin(a)
   corrugation=cos(a*5+ph+.3*d)*.53+sin(a*3+1.6*ph-.55*d)*.54+.34*sin(9*a+ph)
   flare=(1.1-step((center.z-.10)/1.12)) if axis else .0
   rr=radius*(1.+(lump+.137*flare)*corrugation)
   ground=.78+.22*step((center.z-.17)/.71)
   if axis and center.z<.45:ground*=.71
   n=vunit(rad+axisz*(.031+.24*flare))
   ring.append(p.v(center+rad*rr,n,(i/sides*max(.035,min(1.,T*radii[min(3,len(radii)-1)]/uvsize)),tex-d/uvsize),rgb(color,lum*ground*(1+.11*corrugation))))
  if j:
   for i in range(sides):p.quad(rings[-1][i],rings[-1][i+1],ring[i+1],ring[i])
  rings.append(ring)
endpoints={}
def card(part,zone,at,dir,width,twist,normal,color,fold=.0,light=.86,tip=1.,taper=.0):
 # Separate cards carry one whole branch or a single hero leaf.
 if zone<12:x0=(zone%4)*512;y0=(zone//4)*512;size=512
 else:
  i=zone-12
  x0=(i//4)*512+(i%2)*256;y0=1536+((i%4)//2)*256;size=256
 lo=3.0/size
 def uv(u,v):return ((x0+size*(lo+u*(1-2*lo)))/2048.,(y0+size*(lo+(1.-v)*(1-2*lo)))/2048.)
 axis=vunit(dir)
 side=vunit(axis.cross(Z if abs(axis.z)<.993 else VX));side=side*cos(twist)+axis.cross(side)*sin(twist)
 outward=vunit(side.cross(axis))
 if outward.dot(normal)<0:side=-side;outward=-outward
 norm=vunit(normal*.5+outward*.5)
 layers=[0.,.51,1.] if fold!=0 else [0.,1.]
 ids=[]
 for t in layers:
  q=at+dir*t+outward*(sin(pi*t)*fold*dir.length)
  row=[]
  for h in (-1,1):
   n=vunit(norm+side*h*.19+axis*((t-.5)*.43))
   row.append(part.v(q+side*(width*.5*h*(1-taper*(.5-t))),n,uv((h+1)*.5,t),rgb(color,lin(light,tip,t))))
  if ids:part.quad(ids[-1][0],ids[-1][1],row[1],row[0])
  ids.append(row)
def origin(ps,f):
 a=sat(f)*(len(ps)-1)
 i=min(len(ps)-2,int(a));return lin(ps[i],ps[i+1],a-i)
specs=[
 ('Betula',0,10.64,2.81,2.04,.195,False,False),
 ('Rime',0,11.02,2.42,2.44,.184,False,True),
 ('Linden',2,10.79,3.54,2.05,.223,False,False),
 ('LindenFork',2,9.96,3.16,2.34,.213,False,True),
 ('Norway',3,10.38,2.79,1.99,.191,True,False),
 ('NorwayGreen',3,10.72,2.87,2.34,.196,False,True),
 ('Pyramid',1,16.3,1.82,1.98,.214,False,False),
 ('Aspen',1,15.92,1.91,2.42,.204,False,True),
 ('Rowan',4,6.34,1.68,1.73,.124,False,False)]

# Existing courtyard plant positions, authored paths and herb atlas.
tree_positions=json.loads((base/'sites.json').read_text('utf8'))['tree_positions']
plots=[[-18,-1.9,2.46,9.12],[1.85,5.6,2.3,9.13],[11.94,18.62,1.81,9.18],[-17.72,-8,-22,-3.3],[-2.56,14.9,-22.3,-7.92],[11.30,17.74,-6.8,-1.05]]
def shrubs(x,y):
 return sqrt(min((x-i)**2+(y-j)**2 for i,j in tree_positions))
def wear(x,y,b):
 # Match the existing yard's side doors, shortcuts and play surfaces.
 path=0.
 if b==0:
  ix=x+8.94;iy=y-5.93
  u=ix*.992+iy*.12;v=iy*.992-ix*.12
  path=max(path,step((min(2.94-abs(u),2.65-abs(v))+.42)*1.62))
  path=max(path,step(1.43-abs(y-4.92+.19*(x+6))*1.76)*step((x+7.82)*1.15))
 if b==1:
  path=max(path,step(.95-abs(x-(y-1.10)*.58)*2.65)*step(6.32-y))
 if b==2:
  path=max(path,step(1.20-abs(y-5.55+.096*(x-13))*1.8)*step(15.53-x))
 if b==3:
  path=max(path,step(1.42-abs(y+9.34+.42*(x+11))*2.13)*step(x+16.68))
 if b==4:
  path=max(path,step(1.26-abs(x+2.55+.44*(y+8.22))*1.73)*step(y+15.0))
 if b==5:
  path=max(path,step(1.11-abs(y+3.99-.24*(x-13.0))*1.68)*step(15.35-x))
 return sat(path)
def plot(x,y):
 for i,(l,r,b,t) in enumerate(plots):
  if l-.004<x<r+.004 and b-.004<y<t+.004:return i
 return -1
def field(x,y,idx):
 l,r,b,t=plots[idx]
 edge=min(x-l,r-x,y-b,t-y)
 packed=wear(x,y,idx)
 tree=shrubs(x,y)
 v=.37*cos(1.96*x+.9*sin(y*.63))*sin(1.36*y)+.21*cos(3.13*x-4.04*y)+.12*sin(6.65*x+3.89*y)+.065*cos(11.62*y+9.71*x)
 bramble=.39*exp(-((tree-.78)/.71)**2)+.18*exp(-((edge-.43)/.28)**2)
 life=step((.58+v+bramble)*1.04)*(1.-packed*.956)*step((tree-.16)*2.72)
 if edge<.128:life*=.42
 return life,edge,packed,tree,v
def stem(loc,h,point,geo,dry=False):
 # Three vertices across a curved blade, with broad heel and tapered tip.
 a=U(0,T);side=D(a+pi*.5);n=vunit(D(a,.93));thick=U(.003,.009)
 e=loc+point*h*.43+Z*h*.58
 p=loc+point*h+Z*h
 c=C(((.17,.23,.044),(.20,.24,.082),(.10,.162,.037),(.23,.24,.065))) if not dry else (.31,.239,.102)
 i=geo.v(loc-side*thick,n,(0,1),rgb(c,.32))
 geo.v(loc+side*thick,n,(1,1),rgb(c,.43))
 geo.v(e+side*thick*.56,n,(1,.48),rgb(c,.95))
 geo.v(e-side*thick*.56,n,(0,.48),rgb(c,.81))
 geo.v(p,vunit(n+Z*.46),(.48,0),rgb(c,1.22))
 geo.quad(i,i+1,i+2,i+3);geo.tri(i+3,i+2,i+4)
def gravel(point,geo):
 a=U(0,T);dx=U(.014,.059);dy=dx*U(.48,.98);dz=dx*U(.34,.81)
 tint=rgb(C(((.238,.189,.136),(.28,.281,.26),(.18,.147,.117))),U(.45,.94))
 ring=[]
 for i in range(5):
  ang=a+T*i/5;axis=V((dx*cos(ang),dy*sin(ang),0.))
  n=vunit(D(ang,.6));ring.append(geo.v(point+axis+Z*U(-.008,.002),n,(.5+.47*cos(ang),.5+.47*sin(ang)),rgb(tint,U(.42,.83))))
 top=geo.v(point+D(a)*dx*.22+Z*dz,Z,(.5,.5),tint)
 for j in range(5):geo.tri(ring[j],ring[(j+1)%5],top)
def rosette(point,folia,hard,sp):
 scale=U(.65,1.22);n=R.randint(5,10);ph=U(0,T)
 if sp==8:
  h=U(.166,.39);slant=D(U(0,T))*U(.031,.086)
  tube(hard,[point,point+Z*h*.4+slant*.19,point+Z*h+slant],[.0042,.0038,.0016],3,(.12,.154,.034))
  for j in range(5):
   for s in [-1,1]:
    a=ph+j*1.72+s*pi*.5;dire=vunit(D(a,U(-.24,.42)));ell=U(.069,.127)*(1-j*.105)
    at=point+(slant+Z*h)*(.31+j*.163)
    card(folia,20,at,dire*ell,ell*.76,U(-.51,.51),vunit(Z+dire*.26),(.49,.74,.43),.19,.67,.91)
 else:
  z=U(.009,.028)
  for j in range(n):
   a=ph+2.4*j
   dr=vunit(D(a,U(.03,.61)))
   L=U(.077,.198)*scale
   at=point+Z*z
   card(folia,21 if sp==9 else 18,at,dr*L,L*U(.49,.76),U(-.45,.32),Z,(.68,.78,.45),.109,.69,1.)
  if sp==10:
   h=U(.132,.231);slant=D(ph)*U(.009,.081)
   dest=point+slant+Z*h
   tube(hard,[point,point+Z*h*.5+slant*.16,dest],[.0024,.0022,.0019],3,(.19,.229,.043))
   seed=rng()<.28
   L=U(.052,.073)*(1.13 if seed else 1.)
   dr=vunit(D(ph,.53))
   for j in range(3):
    axis=dr if not j else (Z if j==1 else D(ph+pi*.54))
    card(folia,23 if seed else 22,dest-axis*.5*L,axis*L,L,.12 if j==0 else .44*j,vunit(Z+D(ph,.13)),(.90,.92,.78),.08,.96,1.)
def corners(pr,idx):
 l,r,b,t=plots[idx]
 if pr==1:r=-10.01
 if pr==2:l=-10.01
 if pr==5:t=-12.
 if pr==6:b=-12.
 if pr==7:r=5.8
 if pr==8:l=5.8
 return l,r,b,t
