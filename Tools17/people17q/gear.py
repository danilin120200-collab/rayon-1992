"""Training kit. Engine space, centimetres, +Y forward. Output deliberately encoded
as left-handed front faces; colours are linear for the existing hide shader."""
from pathlib import Path
import math, struct, json, hashlib, random
import numpy as np
from math import sin,cos,pi
here=Path(__file__).resolve().parent
def unit(v):
 n=np.linalg.norm(v,axis=-1,keepdims=True)
 assert np.min(n)>1e-10
 return v/n
def start():
 global buf,faces,n
 buf=[];faces=[];n=0
def layer(v,t,rgb,reverse=False,uv=None):
 global n
 v=np.array(v,float)
 t=np.array(t,int)
 if reverse:t=t[:,[0,2,1]]
 a,b,c=v[t].transpose(1,0,2)
 cr=np.cross(b-a,c-a)
 if min(np.linalg.norm(cr,axis=1))<1e-7: raise ValueError('degenerate')
 nn=np.zeros_like(v)
 for k in range(3):np.add.at(nn,t[:,k],cr)
 nn=unit(nn)
 if uv is None:uv=v[:,[0,2]]*.038
 cols=np.zeros_like(v)+np.array(rgb)
 buf.append(np.hstack([v,nn,uv,cols]))
 faces.append(n+t[:,[0,2,1]])
 n+=len(v)
def save(name,head=False):
 a=np.concatenate(buf)
 if head:
  x,y,z=a[:,:3].T.copy()
  a[:,:3]=np.column_stack([z-169.75021,y-1.09240,.106-x])
  x,y,z=a[:,3:6].T.copy()
  a[:,3:6]=np.column_stack([z,y,-x])
 f=np.concatenate(faces)
 assert np.isfinite(a).all() and np.max(f)<len(a)
 x,y,z=a[f,:3].transpose(1,0,2)
 normals=np.cross(y-x,z-x)
 check=(normals*a[f,3:6].mean(1)).sum(1)
 assert max(check)<0,(name,(check>=0).sum(),max(check))
 data=a.astype('<f4').tobytes()+f.astype('<u4').tobytes()
 (here/(name+'.bin')).write_bytes(data)
 report[name]=[len(a),len(f),hashlib.sha256(data).hexdigest()]
 print(name,len(a),len(f))
def bridge(idx,t,p,m,closed=False):
 for j in range(m):
  a,b=p+j,p+(j+1)%m
  t.extend(([a,b,b+m],[a,b+m,a+m]))
def pipe(path,w,c,aspect=1.,axis=(0,0,1),m=10,caps=True,closed=False):
 p=np.array(path,float)
 outer=np.roll(p,-1,0)-np.roll(p,1,0)
 if not closed:outer[0]=p[1]-p[0];outer[-1]=p[-1]-p[-2]
 forward=unit(outer)
 side=unit(np.cross(forward,axis)); up=unit(np.cross(forward,side))
 verts=[];tris=[];uv=[]
 for i,pt in enumerate(p):
  for j in range(m):
   theta=2*pi*j/m
   verts.append(pt+(w if np.isscalar(w) else w[i])*(cos(theta)*side[i]+aspect*sin(theta)*up[i]))
   uv.append([i/(len(p)-1),j/m])
  if i:bridge(i,tris,(i-1)*m,m)
 if closed:
  for j in range(m):
   b=(j+1)%m; k=(len(p)-1)*m
   tris.extend(([k+j,k+b,b],[k+j,b,j]))
 if not closed and caps:
  verts.extend([p[0],p[-1]]);uv.extend([[.5,.5],[.5,.5]])
  for j in range(m):
   b=(j+1)%m; k=(len(p)-1)*m
   tris.extend(([len(verts)-2,b,j],[len(verts)-1,j+k,b+k]))
 layer(verts,tris,c,uv=uv)
def egg(o,r,c,m=18,k=10,expo=1.,tilt=0):
 pts=[];t=[];uv=[]
 def pw(x):return math.copysign(abs(x)**expo,x)
 for i in range(1,k):
  phi=(i/k-.5)*pi
  for j in range(m):
   a=2*pi*j/m
   u=pw(cos(a)*cos(phi))*r[0]
   v=pw(sin(a)*cos(phi))*r[1]
   z=pw(sin(phi))*r[2]
   pts.append([o[0]+u*cos(tilt)-z*sin(tilt),o[1]+v,o[2]+u*sin(tilt)+z*cos(tilt)])
   uv.append([j/m,i/k])
  if i>1:bridge(i,t,(i-2)*m,m)
 for i in [-1,1]:
  pts.append([o[0]-i*r[2]*sin(tilt),o[1],o[2]+i*r[2]*cos(tilt)]);uv.append([.5,.5])
 for j in range(m):
  b=(j+1)%m;q=(k-2)*m
  t.extend(([len(pts)-2,b,j],[len(pts)-1,j+q,b+q]))
 layer(pts,t,c,uv=uv)
def block(o,r,c):
 for a in range(3):
  b=(a+1)%3;d=(a+2)%3
  for s in [-1,1]:
   pts=[]
   for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]:
    w=list(o);w[a]+=r[a]*s;w[b]+=r[b]*i;w[d]+=r[d]*j;pts.append(w)
   layer(pts,[[0,1,2],[0,2,3]],c,s<0,np.array([[0,0],[1,0],[1,1],[0,1]]))
ivory=(.65,.53,.35)
ink=(.012,.011,.009)
coffee=(.063,.030,.018)
metal=(.38,.26,.115)
def mask(name,color):
 start()
 dark=np.array(color)*.28
 # Elliptical rolled brow band with a padded back and piped edges.
 def band(a,p=0,dr=0):
  return [(9.02+dr)*sin(a),(2.02+(11.52+dr)*cos(a)),181.95+p-1.52*(1-cos(a))]
 path=lambda p,r,N:[band(i*2*pi/N,p,r) for i in range(N)]
 pipe(path(0,0,68),1.62,color,1.56,m=14,closed=True)
 for k in [-1,1]:pipe(path(k*2.08,.96,68),.159,dark,closed=True,m=7)
 for i in range(28):
  phi=(i-14)*pi/30
  pipe([band(phi,1.60,1.29),band(phi+.047,1.60,1.29)],.052,ivory,m=5)
 for s in [-1,1]:
  # Rounded ear cup centred on the fitted ear, open in the middle.
  def ear(ry,rz,x):return [(s*x,.52+ry*cos(a),174.46+rz*sin(a)) for a in np.arange(30)*2*pi/30]
  pipe(ear(3.43,4.52,9.68),1.70,color,1.,axis=(1,0,0),m=12,closed=True)
  pipe(ear(2.40,3.54,10.96),.19,dark,axis=(1,0,0),m=6,closed=True)
  pipe(ear(4.44,5.51,10.91),.175,dark,axis=(1,0,0),m=6,closed=True)
  # Temple reinforcement and tapered cheek pads stop below the eye socket.
  cheek=[(s*8.15,6.17,181.36),(s*8.04,6.55,177.86),(s*7.84,7.04,175.5),
         (s*7.53,7.49,172.5),(s*6.92,7.7,169.75),(s*6.13,8.12,167.48),(s*5.79,8.4,166.04)]
  pipe(cheek,[1.52,1.65,1.89,2.38,2.43,2.16,1.4],color,1.08,(1,0,0),m=16)
  pipe([(x+s*1.41,y+1.04,z) for x,y,z in cheek[1:-1]],.125,dark,axis=(1,0,0),m=7)
  pipe([(s*9,2,170),(s*8.38,4,167.7),(s*7.5,6.8,166.2),(s*6.5,8,165)],.88,dark,1.12,(1,0,0))
  egg((s*7.36,8.45,166.98),(.4,.4,.4),metal,10,6)
  # Closed, padded head protection with separate curved panels.
  strap=[(s*3.1,13.13,183),(s*3.1,11.76,185.48),(s*3.1,9.2,187.43),
         (s*3.1,5.02,188.91),(s*3.1,1.2,189.14),(s*3.1,-3.52,188.02),
         (s*3.1,-6.69,185.65),(s*3.1,-8.6,182.5),(s*3.1,-9.13,179.1)]
  pipe(strap,1.15,color,2.04,(1,0,0),m=14)
  pipe([(x+s*2.11,y,z+.43) for x,y,z in strap],.115,dark,axis=(1,0,0),m=6)
 pipe([(-8,1,181),(-7,1,184.3),(-4.3,1,187.4),(0,1,188.2),(4.3,1,187.4),(7,1,184.3),(8,1,181)],1.27,dark,1.54,(0,1,0),m=14)
 pipe([(-5.94,8,166.64),(-4.65,8.47,164.31),(-2.41,8.14,162.64),(0,8.08,162.19),(2.41,8.14,162.64),(4.65,8.47,164.31),(5.94,8,166.64)],.47,dark,2.5,(0,1,0),m=12)
 # Maker patch on the forehead.
 egg((0,15.10,181.98),(2.55,.29,1.04),ink,16,8,.55)
 for x in [-1.4,-.7,0.,.7,1.4]:block((x,15.39,182),(.16,.046,.52-abs(x)*.20),ivory)
 save('Headgear'+name+'17Q',True)
def satchel():
 start()
 # The origin sits in the knuckle grip. Offset knots follow a cord to the cuffs.
 red=(.29,.017,.009)
 for s in [-1,1]:
  x=s*5.91
  z=-15.3+s*.67
  pipe([(0,0,0),(s*2,.15,-1.7),(x,.77,z+8)],.23,ivory,m=7,axis=(0,1,0))
  egg((x,.4,z+5.73),(5.14,4.25,4.07),red,22,10,.64,-s*.06)
  egg((x,.45,z+5.96),(5.28,4.38,1.31),ivory,22,8,.70,-s*.06)
  egg((x,0,z-2),(5.73,5.86,7.17),red,26,14,.77,s*.12)
  egg((x+3.46*s,-3.53,z-.68),(2.78,2.68,4.4),(.205,.012,.007),16,10,.93,s*.18)
  pipe([(x+5.54*cos(a),5.41*sin(a),z-4.01) for a in np.arange(24)*2*pi/24],.147,coffee,m=6,closed=True)
  egg((x,-5.75,z-1.63),(2.28,.19,1.29),ink,14,8,.72)
  for j in range(3):block((x+(j-1)*.86,-5.93,z-1.63),(.255,.09,.65),ivory)
 # Folded singlet, bound blue edge and cream piping behind gloves.
 for j in range(3):
  egg((-.3*j,5.2,-19.8+3.32*j),(12.71-.5*j,3.9,1.95),(.014,.034,.081),24,12,.40)
  pipe([(-11,2.27,-19.93+j*3.32),(0,1.31,-19.62+j*3.32),(11,2.42,-20.3+j*3.32)],.14,ivory,m=6)
 pipe([(0,0,0),(0,5,-6),(0,7,-12)],.42,coffee,m=7,axis=(1,0,0))
 save('Bundle17Q')
def badge():
 start()
 # Local origin = hinge of locker 28. Name plate below the ventilation slits.
 x=19.9;y=-.76;z=145.76
 block((x,y,z),(14.6,.41,4.19),coffee)
 block((x,y-.45,z),(14.00,.10,3.77),ivory)
 block((x,y-.61,z),(13.48,.10,3.28),(.14,.02,.009))
 for xx in [7.09,32.71]:egg((xx,y-.76,z),(.32,.18,.32),metal,8,5)
 # Cyrillic engraved face ДЕНИС, screen right is -X when viewed along +Y.
 for idx,row in enumerate(('0111011111100011000111111','0101010000100011001110000','0101010000100011010110000','0101011110111111010110000','0101010000100011100110000','1111111111100011000111111','1000100000000000000000000')):
  for j,b in enumerate(row):
   if b=='1':block((x-(j-12)*.765-(j//5-2)*.75,y-.74,z+(3-idx)*.728),(.391,.075,.366),ivory)
 save('Plate17Q')
report={}
if __name__=='__main__':
 for k,c in {'Boris':(.35,.023,.013),'Oleg':(.021,.048,.193),'Misha':(.014,.046,.156),'Gleb':(.264,.028,.019),'Igor':(.023,.037,.089)}.items():mask(k,c)
 satchel();badge()
 (here/'gear.json').write_text(json.dumps(report,indent=2),'utf8')
