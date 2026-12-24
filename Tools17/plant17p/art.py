"""Original 17P art. Blender 4.5 Python with NumPy. Keep placement, material indices and collision proxies."""
import sys,json,hashlib,random
import numpy as np
from pathlib import Path
from math import *
here=Path(__file__).resolve().parent
wk=here.parent
src=wk.parent/'Rayon1992'/'SourceArt'/'mesh.py'
# Reuse primitive conventions without initializing the legacy BuildArt output tree.
lib=src.read_text('utf-8-sig')
lib=lib[:lib.index('root=Path')]+lib[lib.index('world={'):]
exec(compile(lib,str(src),'exec'),globals())
out=here
actors={v[0]:v for v in (json.loads(row) for row in (wk/'scene17p.jsonl').read_text('utf8').splitlines())}
spec={}
def read(key,label,folder='plant15'):
 name=actors[label][2][3:]
 p=wk/folder
 if folder=='cast17c':layers=json.loads((p/'parts.json').read_text('utf8'))['Cast17C_Nina_Booth']['layers']
 elif folder=='crowd17f':layers=json.loads((p/'kit.json').read_text('utf8'))[label[7:]]['layers']
 else:layers=json.loads((p/(folder+'.json')).read_text('utf8'))['meshes'][name]
 m=Mesh(key+'17P')
 spec[m.name]=dict(label=label,base='SM_'+name)
 with (p/(name+'.bin')).open('rb') as f:
  for k,n,t in layers:
   v=np.fromfile(f,'<f4',n*11).reshape(-1,11)
   ix=np.fromfile(f,'<u4',t).reshape(-1,3)
   world['materials'][k]={}
   m.layers[k]
   if folder!='crowd17f': recut(m,k,v,ix)
  assert not f.read(1)
 return m
def finish(m):
 for k,(v,t) in m.layers.items():
  assert len(v) and len(t)
  v=np.asarray(v,dtype='f4')
  assert np.max(np.abs(v[:,:3]))<256
  q=np.asarray(t).reshape(-1,3)
  xyz=v[q,:3]
  norm=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)
  m.layers[k][1][:]=q[norm>1.e-10].ravel().tolist()
 m.save()
 spec[m.name].update(layers=world['meshes'][m.name],digest=hashlib.sha256((out/(m.name+'.bin')).read_bytes()).hexdigest())
def recut(m,k,v,ix):
 x,y,z=v[:,:3].T
 if m.name=='Meters17P' and k=='PorcelainSigns15':
  # Retain the canopy signs and the headings at the top of each drum.
  # The old grade and old drum digits are physically removed from all four faces.
  grades=(np.abs(z-.877)<.065)&(np.abs(np.abs(y+46)-.246)<.0001)
  assert grades[ix].all(1).sum()==8
  ix=ix[~grades[ix].all(1)]
  for centre in (1.562,1.353):
   bottom=(np.abs(z-(centre-.0865))<.0001)&(np.abs(np.abs(y+46)-.278)<.0001)
   assert int(bottom.sum())==8
   z[bottom]=centre+.044
   v[bottom,7]-=(.044+.0865)/.173*(250-6)/2048
 elif m.name=='VektorOffice17P':
  # Both desk props and every old floating piece of the handset are removed as complete triangles.
  phone=(x<-125.22)&(x>-125.7)&(y>-39.7)&(y<-39.04)&(z>1.025)&(z<1.32)
  papers=(x>-124.94)&(x<-124.31)&(y>-39.37)&(y<-39.04)&(z>1.025)&(z<1.13)
  files=(x<-123.91)&(x>-126.12)&(y<-41.18)&(y>-41.57)&(z>1.1)&(z<2.1)
  drop=((phone|papers|files)[ix]).all(1)
  if k in ['Iron','Wood','Porcelain','Nickel']:ix=ix[~drop]
  if k=='VectorWorks133':
   # Center the red plate in the clear strip below the metal sill.
   z[8:12]=.657+(z[8:12]-.715)*.92
 elif m.name=='Safety17P' and k=='VectorWorks133':
  assert abs(y[4:].mean()+36.95)<.001
  y[4:]-=.79
  z[4:]+=.13
 elif m.name=='Coats17P':
  # Deform breast, sleeve and lapels together. A drawn-in waist, dropped sleeves, soft cuff and uneven hems.
  # The collar and trouser rail stay registered to the rack.
  i=np.clip(np.rint((x+136.786-.99)/-.66),0,3)
  a=x+136.786-.99+.66*i
  w=np.exp(-((z-1.397)/.184)**2)
  cuff=np.exp(-((z-1.139)/.14)**2)
  arm=np.clip((np.abs(a)-.173)/.076,0,1)
  shoulder=np.exp(-((z-1.736)/.125)**2)
  use=((np.abs(a)<.329)&(z>.48)&(z<1.94)&(np.abs(y+37.916)<.21))
  if k not in ('VectorTwill15','Wood','Nickel','VectorPrint15','Iron'):use&=False
  u=np.clip((z-.68)/.41,0,1)*np.clip((1.94-z)/.1,0,1)*use
  dx=(-.163*a*w+.008*np.sin(21*z+2*i)*arm-.059*a*shoulder)*u
  dy=(.035*np.cos(5*a+2*i)*cuff+.036*arm*np.sin(2*i+6*a)*w+.015*np.sin(42*a+4*z+i)*(.52+w))*u
  dz=(-.055*(a/.266)**2*shoulder+.044*np.sin(7*a+4*i)*cuff-.047*cuff*arm)*u
  x+=dx;y+=dy;z+=dz
  # Restore normals on the contiguous textile patches using area-weighted incident triangles.
  if k=='VectorTwill15':
   pts=v[ix,:3]
   tri=np.cross(pts[:,1]-pts[:,0],pts[:,2]-pts[:,0])
   n=np.zeros_like(v[:,3:6])
   for j in range(3):np.add.at(n,ix[:,j],tri)
   n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-8)
   aligned=(n*v[:,3:6]).sum(axis=1)>.38
   q=.36*v[:,3:6]+.64*n
   v[aligned,3:6]=q[aligned]/np.linalg.norm(q[aligned],axis=1,keepdims=True)
 elif m.name=='Nina17P' and k=='RoomFit11':
  # Retain counter book, remove duplicate storage cartons, fill shelves individually.
  ix=ix[~(y[ix]<-55.4).all(1)]
 if len(ix):
  ids,tri=np.unique(ix,return_inverse=True)
  q=v[ids]
  m.add(k,q[:,:3],q[:,3:6],q[:,6:8],q[:,8:],tri.reshape(-1,3))
def clock(m,x,y,z,r):
 d=m.rod
 def p(a,v,dep):return (x-v*r*sin(a),y+dep,z+v*r*cos(a))
 d('Wood',(x,y,z),(x,y+.05,z),r,'674333',40)
 d('Iron',(x,y+.046,z),(x,y+.058,z),r*.95,'bda77b',40)
 d('Iron',(x,y+.057,z),(x,y+.062,z),r*.89,'e9dfbc',40)
 for i in range(12):d('Iron',p(i*tau/12,.71,.065),p(i*tau/12,.82,.065),.004,'312921',5)
 for j,(a,b) in enumerate([(2.17,.54),(1.04,.74)]):
  d('Iron',p(a,-.08,.068+j*.007),p(a,b,.068+j*.007),.006,'383530',6)
 d('Iron',(x,y+.064,z),(x,y+.089,z),.014,'733116',8)
def phone(m,x,y,z):
 # Rounded Soviet disc telephone, receiver cradles, raised dial and curly flex.
 b=m.box;d=m.rod
 c='56635d';edge='343e3b';enamel='cbbda3'
 b('Iron',x,y,z+.014,.202,.193,.026,edge)
 for i in range(4):
  b('Iron',x,y-.005*i,z+.032+i*.016,.219-.008*i,.211-.015*i,.017,c)
  for s in (-1,1):
   d('Iron',(x+.096*s,y+.086-.014*i,z+.023+i*.016),(x+.096*s,y+.086-.014*i,z+.04+i*.016),.016,c,12)
 for s in (-1,1):
  u=x+s*.079
  d('Iron',(u,y-.062,z+.053),(u,y-.062,z+.111),.023,c,16,.019)
  # Caps and ribbed earpiece faces.
  u=x+s*.119
  d('Iron',(u,y-.054,z+.085),(u,y-.077,z+.142),.038,edge,24,.03)
  d('Iron',(u,y-.054,z+.083),(u,y-.058,z+.092),.04,c,24)
  d('Nickel',(u,y-.062,z+.104),(u,y-.064,z+.107),.036,'a0916c',24)
  d('Iron',(x+.055*s,y-.083,z+.143),(u,y-.072,z+.127),.016,c,16,.024)
 d('Iron',(x-.06,y-.083,z+.143),(x+.06,y-.083,z+.143),.016,c,16)
 d('Nickel',(x,y+.018,z+.085),(x,y+.018,z+.093),.063,'b69c65',32)
 d('Iron',(x,y+.018,z+.093),(x,y+.018,z+.098),.058,enamel,36)
 for i in range(10):
  a=tau*i/12+.26
  u=x+.044*sin(a);v=y+.018+.044*cos(a)
  d('Iron',(u,v,z+.098),(u,v,z+.1),.008,edge,12)
 d('Iron',(x,y+.018,z+.098),(x,y+.018,z+.101),.025,'57574c',24)
 d('Iron',(x,y+.018,z+.101),(x,y+.018,z+.104),.021,'d6cba8',20)
 b('Nickel',x-.037,y+.057,z+.104,.008,.033,.01,'ad9068',.8,.66)
 last=(x-.141,y-.073,z+.124)
 for j in range(84):
  f=j/83
  pt=(x-.149-.043*sin(f*pi)+.008*cos(f*tau*12),y-.07-.105*f,z+.117*(1-f)**2+.013+.008*sin(f*tau*12))
  d('Iron',last,pt,.0031,'282b24',5,cap=False)
  last=pt
 m.curve('Iron',last,(x-.086,y-.096,z+.02),-.013,.0034,'35332a')
def office():
 m=read('VektorOffice','WorksGate133')
 b=m.box;d=m.rod
 x,y,z=-124.593,-39.206,1.05
 # Stitched hard cover. Lines and signatures stay within the page margins.
 b('Wood',x,y,z+.012,.451,.297,.023,'56332a',.277)
 ink='455368';rule='8b8064'
 rng=random.Random(384)
 for s in (-1,1):
  xx=x+s*.109
  b('Porcelain',xx,y,z+.03,.208,.278,.016,'d7ccaa')
  b('Iron',xx,y+.121,z+.039,.151,.005,.001,ink)
  for j in range(9):b('Iron',xx,y-.117+.026*j,z+.039,.187,.001,.001,rule)
  for r in (-.093,-.059,.024,.056,.093):b('Iron',xx+r,y-.013,z+.039,.001,.208,.001,rule)
  for j in range(7 if s<0 else 4):
   yy=y+.05-.026*j
   for a in (-.078,.04):b('Iron',xx+a,yy,z+.04,.017,.002,.001,ink)
   for a,w in [(-.054,.057),(.062,.025)]:
    pt=(xx+a,yy,z+.04)
    for k in range(1,8):
     p=(xx+a+k*w/7,yy+rng.uniform(-.004,.005),z+.04)
     d('Iron',pt,p,.00095,ink,4,cap=False);pt=p
 d('Wood',(x,y-.143,z+.031),(x,y+.143,z+.031),.005,'85603a',10)
 d('Iron',(x-.011,y-.051,z+.046),(x+.121,y-.084,z+.046),.0045,'1c3351',9)
 d('Nickel',(x+.121,y-.084,z+.046),(x+.135,y-.087,z+.046),.0046,'a89172',8,.001)
 phone(m,-125.405,-39.228,1.05)
 # Two-tone painted wall, keyed pigeonholes, clock, ledger shelves, cork and edged notes.
 b('Panel',-124.73,-41.60,1.855,3.951,.057,2.44,'b8ac8b',1.17)
 b('Panel',-124.73,-41.557,.691,3.95,.069,1.34,'456353',1.52)
 b('Wood',-124.73,-41.516,1.363,3.96,.053,.051,'654129')
 clock(m,-125.28,-41.554,1.84,.184)
 b('Wood',-123.965,-41.49,1.754,.84,.143,.778,'5f4930')
 for j in range(6):
  for k in range(5):
   u=-124.285+j*.128;v=1.493+.13*k
   b('Iron',u,-41.41,v,.111,.022,.111,'342e25')
   if (j*5+k)%7:
    b('Porcelain',u,-41.391,v-.017,.086,.029,.069,['aa9672','cab99e','e2d3b1'][j%3])
    b('Iron',u,-41.374,v-.011,.049,.008,.006,'6a5a42')
 b('Wood',-124.72,-41.49,1.787,.554,.136,.671,'774930')
 for i in range(3):
  b('Porcelain',-124.80+i*.087,-41.403+.017*i,1.876-.092*i,.186,.012,.27,['dbcca4','b5b59a','e9d7ab'][i])
  for j in range(7):
   b('Iron',-124.796+i*.087,-41.395+.017*i,1.931-.092*i-.021*j,.129-.021*(j%3),.002,.005,'6c6352')
 for i in (0,1):
  b('Wood',-125.86,-41.375,1.277+i*.42,.697,.396,.028,'846548')
  for j in range(7):
   u=-126.121+.087*j;v=1.306+.42*i;h=rng.uniform(.22,.343)
   b('Iron',u,-41.364,v+.5*h,.081,.271,h,['404c4d','694234','735e4e','755641'][j%4])
   b('Porcelain',u,-41.226,v+.62*h,.061,.009,.057,'d3c7a6')
 finish(m)

def booth():
 m=read('Nina','Cashier15','cast17c');b=m.box;d=m.rod
 rng=random.Random(9203)
 # Replace the repeated storage blocks behind Nina with indexed books, a transistor radio, oil cans and a thermos.
 for i in range(4):
  z=.726+i*.447
  for x in [239.98,241.64]:
   b('Wood',x,-55.638,z+.205,.03,.35,.427,'725036')
  for j in range(6-i%2):
   x=240.077+.095*j
   c=['715049','4e5e56','774236','525464','725d42'][int(rng.random()*5)]
   h=rng.uniform(.25,.36)
   b('Wood',x,-55.648,z+h/2,.087,.257,h,c,.41)
   b('Iron',x,-55.515,z+h*.66,.057,.009,.085,'d0bc93')
   b('Iron',x,-55.51,z+h*.73,.042,.004,.009,'665540')
   for dz in (.031,.044):b('Iron',x,-55.517,z+dz,.088,.007,.006,'bba877')
  if i==2:
   x=240.985
   b('Wood',x,-55.623,z+.118,.512,.201,.236,'825137',.376)
   b('Iron',x,-55.51,z+.115,.478,.032,.199,'332d27')
   for k in range(18):b('Iron',x-.21+k*.014,-55.487,z+.112,.008,.015,.151,'9d906e')
   b('Iron',x+.14,-55.491,z+.155,.154,.017,.05,'bfaa7a')
   for j in range(14):b('Iron',x+.074+j*.01,-55.48,z+.153,.004,.004,.024-.008*(j%3),'664738')
   for u in (-.039,.039):d('Iron',(x+.146+u,-55.49,z+.068),(x+.146+u,-55.459,z+.068),.027,'cab582',13)
   d('Iron',(x-.198,-55.646,z+.236),(x-.301,-55.633,z+.41),.004,'97988e',6)
  elif i==3:
   d('Iron',(240.956,-55.63,z),(240.956,-55.63,z+.263),.081,'55705c',20,.075)
   d('Iron',(240.956,-55.63,z+.263),(240.956,-55.63,z+.304),.075,'b3b0a9',20,.054)
   d('Iron',(240.956,-55.63,z+.304),(240.956,-55.63,z+.369),.056,'882f1e',20)
   for j in range(3):b('Iron',240.665,-55.622,z+.027+.054*j,.25,.23,.053,['9e7b5c','317274','b29464'][j])
  else:
   for j in range(5):
    u=240.673+.178*j
    d('Iron',(u,-55.641,z),(u,-55.641,z+.254),.08,['927344','974628','5d6e5d'][(i+j)%3],16)
    d('Iron',(u,-55.641,z+.252),(u,-55.641,z+.268),.082,'b9b097',16)
    d('Iron',(u,-55.641,z+.031),(u,-55.641,z+.073),.081,'d0bb8b',16)
    d('Iron',(u+.041,-55.641,z+.268),(u+.041,-55.641,z+.294),.027,'3e4641',10)
 clock(m,242.884,-56.184,2.035,.152)
 # Pencil tin and curled receipt tape on top of the back counter.
 x=240.802;y=-53.926
 d('Iron',(x,y,1.215),(x,y,1.326),.057,'826e4a',16)
 d('Iron',(x,y,1.324),(x,y,1.33),.054,'3b392e',16)
 for i in range(5):
  d('Wood',(x+.027*sin(i*1.3),y+.02*cos(i*1.3),1.319),(x+.052*sin(i*1.3),y+.036*cos(i*1.3),1.394+.013*(i%3)),.004,['544239','822718','cf9548'][i%3],6)
 b('Iron',242.085,-53.688,1.519,.223,.009,.061,'2a2a25')
 for i in range(7):
  b('Iron',242.017+.023*i,-53.682,1.519,.012,.007,.035,'b6bf83')
 finish(m)
def tariff(m,x,sig,grade,rate):
 # Painted stencils on the existing brass grade bracket. All dimensions in metres.
 # Use strokes in mesh space, including the comma and Cyrillic rouble/litre mark.
 def xy(u,v,depth):
  return x-sig*u,-46+sig*(.2455+depth),.877+v
 def plate(a,b,c,d,depth,col):
  m.quad('Iron',xy(a,b,depth),xy(c,b,depth),xy(c,d,depth),xy(a,d,depth),col,.19)
 cream='e9dcb6';ink='322f28';glass='28505b' if grade=='АИ-93' else '76412a'
 plate(-.224,-.063,.224,.063,0.,cream)
 plate(-.220,-.059,-.039,.059,.001,glass)
 plate(-.039,-.059,.220,.059,.001,ink)
 plate(-.034,-.054,.215,.054,.002,cream)
 # Local stroke definitions run from 0 to 4 across and 0 to 8 up.
 seg=dict(a=(0,8,4,8),b=(4,8,4,4),c=(4,4,4,0),d=(4,0,0,0),
          e=(0,0,0,4),f=(0,4,0,8),g=(0,4,4,4),i=(0,0,4,8),
          j=(0,0,1.4,8),k=(1.4,8,4,8),p=(0,0,2,8),q=(2,8,4,0),
          h=(1,3,3,3),t=(.8,-1,1.4,.7),s=(0,-1,4,9))
 glyph={'А':'pqh','И':'efibc','Р':'efabg','Л':'jkbc','/':'s',',':'t','-':'g',
        '0':'abcdef','3':'abgcd','4':'fgbc','5':'afgcd','6':'afgecd','7':'abc','9':'abcdfg',' ':''}
 def stencil(txt,origin,scale,depth,col):
  widths=[3 if ch in ', ' else 6 for ch in txt]
  left=origin-sum(widths)*scale*.5
  for ch,advance in zip(txt,widths):
   for letter in glyph[ch]:
    a,b,c,d=seg[letter]
    u=(c-a)/hypot(c-a,d-b);v=(d-b)/hypot(c-a,d-b)
    def end(t,s):
     i,j=(a,b) if t<0 else (c,d)
     return xy(left+(1+i+.47*(u*t-v*s))*scale,(j-4+.47*(v*t+u*s))*scale,depth)
    m.quad('Iron',end(-1,-1),end(1,-1),end(1,1),end(-1,1),col,.11)
   left+=advance*scale
 stencil(grade,-.1295,.0055,.003,cream)
 stencil(f'{rate//100},{rate%100:02d} Р/Л',.0905,.0052,.0035,ink)
def counters():
 m=read('Meters','Forecourt15','city15')
 drums=['abcdef','bc','abged','abgcd','fgbc','afgcd','afgecd','abc','abcdefg','abcdfg']
 tick=dict(a=(0,.031,.023,.006),b=(.012,.016,.006,.027),c=(.012,-.016,.006,.027),d=(0,-.031,.023,.006),e=(-.012,-.016,.006,.027),f=(-.012,.016,.006,.027),g=(0,0,.023,.006))
 # The previous sale displayed on each side is independent of gameplay refuelling.
 # Calculate with integer kopecks and centilitres. One physical dispenser, one grade.
 sales=[]
 for x,sig,cl in [(238,1,1600),(238,-1,2240),(244,1,3120),(244,-1,1000)]:
  grade,rate=('А-76',390) if x==238 else ('АИ-93',465)
  tariff(m,x,sig,grade,rate)
  cost=(cl*rate+50)//100
  sales.append(dict(x=x,face=sig,grade=grade,kopecks_per_litre=rate,centilitres=cl,kopecks=cost))
  for z,n in [(1.562,cost),(1.353,cl)]:
   # Keep the enamel legend on the existing atlas, replace only the duplicated mechanical readouts below the legend.
   y=-46+sig*.2792
   z-=.017
   # Face at Y(.278), cover glass at Y(.282). Leave more than a millimetre either side.
   def bar(dx,dz,w,h,depth,c):
    cy=y+sig*depth
    a=x-sig*(dx-w/2);b=x-sig*(dx+w/2)
    m.quad('Iron',(a,cy,z+dz-h/2),(b,cy,z+dz-h/2),(b,cy,z+dz+h/2),(a,cy,z+dz+h/2),c,.147)
   bar(0,-.004,.517,.131,0.,'c1b087')
   for j,num in enumerate('%07d'%n):
    u=(j-3)*.063
    bar(u,0,.058,.103,.0008,'282525' if j<5 else '793428')
    for ch in drums[int(num)]:
     a,h,w,t=tick[ch]
     bar(u+a,h,w,t,.0016,'f1dfba')
 finish(m)
 spec[m.name]['sales']=sales
def hats():
 for i,(who,col) in enumerate(zip(['Sergey','Andrey','Yura','Grigory','Nikolay'],['465460','4f6158','766045','3c464d','3d514d'])):
  m=read('Cap'+who,'Kit17F_'+who+'hat','crowd17f');d=m.rod
  k=list(m.layers)[0]
  # Author in Victor's neutral head axes about the actual head socket. Directions X left, Y forward, Z up.
  # Use a fitted band and a cut visor, avoiding the old heavy leather UV grain and protruding seam tubes.
  guard=i==4
  bottom=.094 if guard else .093+.002*(i%2)
  band_h=.025 if guard else .019
  # Elevate the front only so the visor clears the brow without exposing the nape.
  def rise(a):
   return .005*sin(a)+(.006 if guard else .003)*max(0.,sin(a))**2
  def profile(a,v):
   if guard:
    # A peaked service cap, flaring into a stiff outer rim and a nearly flat crown.
    u=min(v/.60,1.)
    w=max(0.,(v-.60)/.40)
    r=(1+.09*sin(pi*.5*u))*(1-w**1.25)
    h=bottom+band_h+.065*u+.018*w*(2-w)
    return (.097*r*cos(a),.012+.116*r*sin(a)+.008*u,h+rise(a)*(1-w))
   t=v*pi/2
   rad=cos(t)**.80
   p=.003*sin(6*a)*sin(2*t)
   x=(.097*rad+p)*cos(a)+.002*v*sin(i*2)
   y=.012+(.116*rad+p)*sin(a)+.009*sin(pi*v)
   z=bottom+band_h+(.094+.002*(i%2))*sin(t)+rise(a)*cos(t)
   return (x,y,z)
  def band(a,v):
   r=1-.028*(1-v)
   return (.097*r*cos(a),.012+.116*r*sin(a),bottom+band_h*v+rise(a))
  def crown(u,v):return profile(u*tau,v*.996)
  def edge(u,v):return band(u*tau,v)
  def bill(u,v):
   a=(u-.5)*2.46
   x,y,z=band(pi*.5-a,.19)
   l=(1-(a/1.23)**2)
   return (x+.007*sin(a)*l*v,y+(.054 if guard else .045)*l*v,z-.011*l*v-.006*sin(a)**2)
  def sheet(fn,shade,cols,rows,flip=False):
   start=len(m.layers[k][0])
   p=[];normals=[];uv=[];idx=[]
   for n in range(rows+1):
    for j in range(cols+1):
     u=j/cols;v=n/rows
     pt=fn(u,v);nrm=unit(cross(vec(fn(u+.0001,v),fn(u-.0001,v)),vec(fn(u,v+.0001),fn(u,v-.0001))))
     if flip:nrm=tuple(-a for a in nrm)
     p.append(pt);normals.append(nrm);uv.append((.09+u*.36,.08+v*.123))
     if j<cols and n<rows:
      q=n*(cols+1)+j
      tri=[q,q+1,q+cols+2,q,q+cols+2,q+cols+1]
      idx.extend(tri[::-1] if flip else tri)
   m.add(k,p,normals,uv,shade,idx)
  sheet(crown,col,48,15)
  # Cap the last small ring with a fan instead of leaving a hole under the button.
  axis=profile(0.,1.)
  peak=[axis]+[crown(j/48,1.) for j in range(49)]
  m.add(k,peak,(0.,0.,1.),[(.29+q[0],.17+q[1]) for q in peak],col,
        [t for j in range(48) for t in (0,j+1,j+2)])
  sheet(edge,'252d2f' if guard else col,48,3)
  def lining(u,v):
   x,y,z=band(u*tau,0.)
   return (x*(1-.18*v),.012+(y-.012)*(1-.18*v),z+.003*v)
  sheet(lining,'282725',48,1,True)
  sheet(bill,'2f322d' if guard else col,24,4)
  def under(u,v):
   x,y,z=bill(u,v);return (x,y,z-.003)
  sheet(under,'30332f',24,4,True)
  def rim(u,v):
   x,y,z=bill(u,1.)
   return (x,y,z-.003*v)
  sheet(rim,'292723',24,1)
  def tube(pts,r,c):
   for a,b in zip(pts,pts[1:]):d(k,a,b,r,c,5,cap=False)
  tube([bill(j/24,1) for j in range(25)],.00175,'302f2b')
  tube([band(j*tau/48,.89) for j in range(49)],.0015,'7e6a47' if guard else '5d5a48')
  if not guard:
   for j in range(6):tube([profile(j*tau/6,n/14) for n in range(15)],.00093,col)
   x,y,z=profile(0,1)
   d('Nickel',(x,y,z-.002),(x,y,z+.003),.006,col,12)
  else:
   tube([profile(j*tau/48,.6) for j in range(49)],.0016,'26342f')
   d('Nickel',(0,.124,.139),(0,.139,.139),.011,'b49953',16,.009)
   d('Nickel',(0,.139,.139),(0,.140,.139),.006,'793026',14)
  # Convert Victor-neutral to socket-local by inverse head quaternion (+90 about Y), then swap XY for mesh exchange.
  for mat,(vs,ts) in m.layers.items():
   for j,(x,y,z,nx,ny,nz,u,v,r,g,b) in enumerate(vs):
    vs[j]=(y,z,-x,ny,nz,-nx,u*.224,v*.224,r,g,b)
   # This exchange transform has determinant -1. Reverse the winding once
   # in author space so the usual XY swap in the UE importer sees front faces.
   ts[1::3],ts[2::3]=ts[2::3],ts[1::3]
  finish(m)
def main():
 office();booth();counters()
 finish(read('Safety','PlantShell133'))
 finish(read('Coats','Overalls'))
 hats()
 (here/'assets.json').write_text(json.dumps(spec,indent=2)+'\n','utf8')
if __name__=='__main__':
 if '--meters-only' in sys.argv or '--hats-only' in sys.argv:
  manifest=here/'assets.json'
  previous=json.loads(manifest.read_text('utf8'))
  if '--meters-only' in sys.argv:
   counters()
   assert list(spec)==['Meters17P']
  else:
   hats()
   assert len(spec)==5 and all(k.startswith('Cap') for k in spec)
  previous.update(spec)
  manifest.write_text(json.dumps(previous,indent=2)+'\n','utf8')
 else:main()
