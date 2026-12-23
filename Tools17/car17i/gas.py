from measure import *
N=[-18.8,0,-1.7]
O=add(CAP,N)
def local(v,origin=O):
 x,y,z=v
 a=math.radians(-23)
 return sub([sin(a)*x+cos(a)*y,-cos(a)*x+sin(a)*y,z],origin)
f=json.loads((HERE.with_name('act17e')/'keys_RefuelC.json').read_text('utf8'))[90]

# Measured local endpoints and radii from fuel15_art.py Gun15.
rods=[
 ((-8.6,0,-.87),(1.6,0,.3),3.45),
 ((-7,0,-.8),(-15,1,-11),2.29),
 ((-15,1,-11),(-18,2,-15),2.16),
 ((-1.7,0,-2.5),(-2.9,0,-10.48),.82),
 ((-2.9,0,-10.48),(-14.6,1,-11.6),.77),
 ((-4.56,0,-2.5),(-8.57,.14,-8.59),.74),
 ((-8.57,.14,-8.59),(-11,.4,-8.72),.69)]
def seg(p,a,b,r):
 x,y,z=p[0]-a[0],p[1]-a[1],p[2]-a[2]
 u,v,w=b[0]-a[0],b[1]-a[1],b[2]-a[2]
 l=max(0,min(1,(x*u+y*v+z*w)/(u*u+v*v+w*w)))
 return math.sqrt((x-l*u)**2+(y-l*v)**2+(z-l*w)**2)-r
def moved(v,p):
 return add(turn(qmul(qmul(axis(X,v[3]),axis(Y,v[4])),axis(Z,v[5])),sub(p,[-10.5,2,-5.2])),add([-10.5,2,-5.2],v[:3]))
keys=('index','middle','ring','pinky','thumb')
def bend(g,i,v):
 k=keys[i]
 for j in range(3):
  b=k+'_0%d_r'%(j+1)
  if i==4 or j==0:locally(g,b,Y,v[j-3] if i==4 else v[3])
  locally(g,b,Z,v[j])
def loss(v,only=None,show=False):
 g=copy(f)
 loss0=.9*dot(v[:3],v[:3])+.006*dot(v[3:6],v[3:6])+.0017*dot(v[6:],v[6:])
 rot=qmul(qmul(axis(X,v[3]),axis(Y,v[4])),axis(Z,v[5]))
 off=add([-10.5,2,-5.2],v[:3])
 for i,k in enumerate(keys):
  if only!=None and i!=only:continue
  bend(g,i,v[6+i*4:10+i*4+(2 if i==4 else 0)])
  line=[add(turn(rot,sub(local(x),[-10.5,2,-5.2])),off)for x in finger(g,'r',-1,k)[::3]]
  gaps=[min(seg(p,*rod) for rod in rods)for p in line]
  ideal=[[-6,-1.7,-6.5],[-8,-1.7,-9],[-11,-1.7,-13.6],[-14,-1.8,-13.8],[-11,-2,-1]][i]
  loss0+=length(sub(line[-1],ideal))**2*8
  if i==4:loss0+=max(0,line[2][0]+11)**2*20
  if i>=2 and i<4:loss0+=max(0,line[3][2]+12)**2*30
  if show:print(k,[round(g,2)for g in gaps],[[round(x,1)for x in p]for p in line[::2]])
  for j,c in enumerate(gaps):
   target=[1.11,1.02,.96,.93,.87,.82,.79][j]-(.11 if i==3 else 0)
   loss0+=max(0,target-c)**2*80
   loss0+=max(0,c-target-.64)**2*1.1
  loss0+=max(0,min(gaps[-3:])-.84)**2*12
  if i<4:loss0+=max(0,line[-1][1]+(1.7 if i!=3 else .25))**2*1.4
  if i==0:loss0+=max(0,min(seg(p,*rods[5]) for p in line)-1.0)**2*6
  if i==4:loss0+=max(0,line[-1][1]+.9)**2*1.5
 return loss0
if __name__=='__main__':
 import random
 random.seed(132)
 k=int(sys.argv[1])
 v=[-2.,1.,-3.,0.,0.,0.]+[0.]*22
 if k==1:v[:6]=[-3.,0.,-4.,-30,0,-12]
 if k==2:v[:6]=[-3.,0.,-3.,-23.,-2.,-27.]
 if k==3:v[:6]=[-2.,0.,-3.,-20.,-2.,17.]
 if k==4:v[:6]=[-3.,0.,-2.,-16.,18.,0.]
 if k==5:v[:6]=[-3.,1.,-3.,-27.,-18.,-10.]

 for step in (1,.55,.3,.2,.125,.08,.04,.02):
  for _ in range(5):
   for j in random.sample(range(len(v)),len(v)):
    only=(j-6)//4 if 6<=j<22 else (4 if j>=22 else None)
    a=v[j]
    opts=[]
    for sign in (-1,0,1):
     v[j]=round(a+step*sign*(1.7 if j<3 else 6 if j<6 else 10),3)
     if abs(v[j])>(4.5 if j<3 else 40 if j<6 else 41 if j>=22 else 24):continue
     opts.append((loss(v,only),v[j]))
    v[j]=min(opts)[1]
 print(v,loss(v,show=True))
 (HERE/('nozzle'+str(k)+'.json')).write_text(json.dumps(v),'utf8')
