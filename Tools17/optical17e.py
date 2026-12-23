"""Blender 4.5 / numpy. New optical frames fitted to the Victor rest pose.
Build after survey17e.py. Distances are centimetres in Blender's imported rig.
The UE game uses the 'head' socket. The staging mesh importer swaps X/Y.
"""
from pathlib import Path
import numpy as np, json, sys
w=Path(__file__).parent
sys.path.insert(0,str(w/'motion17'))
import rig
p,q=rig.fk(rig.mesh,"head",{})
def unit(v):
    assert np.linalg.norm(v)>1e-8
    return v/np.linalg.norm(v)
def loc(v):
    v=v*np.array([1.,-1.,1.])
    axis=-np.array(q[:3]); a=2*np.cross(axis,v)
    return (v+q[3]*a+np.cross(axis,a))[[1,0,2]]
pivot=p*np.array([1.,-1.,1.])
def emit(pt,n,t,u,rgb):
    v.append([*(loc(pt-pivot)/100),*loc(n),t,u,*rgb])
def tube(points,r,c,loop=False):
    pos=np.array(points)
    base=len(v)
    sides=10
    for i,origin in enumerate(pos):
        tangent=unit(pos[(i+1)%len(pos) if loop else min(i+1,len(pos)-1)]-pos[i-1 if loop else max(i-1,0)])
        if not i:
            axis=np.array([0.,-1.,0.]) if abs(tangent[1])<.9 else np.array([0.,0.,1.])
        axis=unit(axis-tangent*(axis@tangent))
        b=np.cross(tangent,axis)
        for k in range(sides):
            theta=2*np.pi*k/sides
            n=axis*np.cos(theta)+b*np.sin(theta)
            emit(origin+n*(r if np.isscalar(r) else r[i]),n,k/sides,i/len(pos),c)
        if i or loop:
            for k in range(sides):
                def idx(a,b):return base+(a%len(pos))*sides+b%sides
                a,b1,c1,d=idx(i-1,k),idx(i-1,k+1),idx(i,k+1),idx(i,k)
                f.extend([(a,b1,c1),(a,c1,d)])
def path(a):
    # Centripetal changes along the temples are subtle. Smooth through each turn.
    x=np.array([a[0],*a,a[-1]])
    out=[]
    for i in range(len(x)-3):
        a,b,c,d=x[i:i+4]
        for t in np.arange(0.,1.,.2):
            out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return out+[x[-2]]
v=[];f=[]
bakelite=[.046,.023,.013]
bronze=[.32,.219,.119]
def signed(a):return np.sign(a)*np.abs(a)**.72
rimPos=[]
for side in [-1,1]:
    def ring(t):
        # Optical centres follow the eye line. Swept fronts clear the nasal bridge.
        x=3.63+2.67*signed(np.cos(t))+.08*np.sin(t)
        z=176.44+1.94*signed(np.sin(t))+.065*(x-3.63)
        return [-.054+side*x,-14.18+.032*x*x-.085*(z-176.44),z]
    theta=np.arange(72)*np.pi/36
    rim=[ring(t) for t in theta]
    rimPos.extend(rim)
    tube(rim,.108+.047*np.sin(theta),bakelite,True)
    tube(path([ring(.32),[side*6.7-.054,-12.84,177.12],[side*7.04-.054,-12.56,177.15],[side*7.22-.054,-11.93,177.15]]),.148,bakelite)
    tube(path([[side*x-.054,-y,z] for x,y,z in [(7.20,12.,177.15),(7.7,9.,177.27),(7.99,6.,177.36),(8.11,3.8,177.44),(8.20,2.,177.32),(8.25,.78,177.11),(8.17,-.55,176.1),(8.13,-1.13,175.44)]]),.115,bakelite)
    tube([[side*6.84-.054,-12.92,177.10],[side*6.84-.054,-12.79,177.10]],.081,bronze)
    tube(path([ring(3.41),[side*1.04-.054,-13.58,175.74],[side*.91-.054,-13.2,175.15]]),.14,bakelite)
tube(path([[-1.12,-14.1,176.9],[-.84,-14.16,177.16],[-.055,-14.28,177.26],[.73,-14.16,177.15],[1.04,-14.05,176.9]]),.13,bakelite)
pts=np.load(w/'fit17C/faceSurvey17.npy')
face=pts[(pts[:,2]>173.5)&(pts[:,2]<179.5)&(pts[:,1]<-7.5)]
small=min(float(np.linalg.norm(face-pt,axis=1).min()) for pt in rimPos)
print('closest face vertex to frame',round(small,3))
assert small>.14
assert np.isfinite(v).all() and len(f)>500 and np.max(f)<len(v)
folder=w/'optical17e';folder.mkdir(exist_ok=True)
(folder/'Frame17E.bin').write_bytes(np.array(v,'<f').tobytes()+np.array(f,'<I').tobytes())
(folder/'frame.json').write_text(json.dumps([['Iron',len(v),len(f)*3]]),'utf8')
print('Frames',len(v),len(f))
