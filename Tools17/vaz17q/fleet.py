"""Cabins for all 14 parked cars. Body kits already carry the seats and glass.
Retain two period steering-wheel designs and use one draw section per material.
Model basis is left, rear, up in metres.
"""
from pathlib import Path
import math,struct,json,runpy
folder=Path(__file__).resolve().parent.parent/'car15'
def source(name):
    with (folder/(name+'.bin')).open('rb') as f:
        for slot,n,t in json.loads((folder/'car15.json').read_text('utf8'))[name]:
            yield slot,list(struct.iter_unpack('<11f',f.read(n*44))),list(struct.iter_unpack('<3I',f.read(t*4)))
        assert not f.read(1)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,b):return tuple(x*b for x in a)
def unit(a):return mul(a,1/math.hypot(*a))
def cross(a,b):
    x,y,z=a; X,Y,Z=b
    return (y*Z-z*Y,z*X-x*Z,x*Y-y*X)

def cabin(old):
    layers=list(source('FactoryDash15'))
    if old:
        # Compact chrome instrument binnacle, dials, odometers and warning lamps.
        classic={key:(v,t)for key,v,t in source('FactoryClassic15')}
        parts=runpy.run_path(str(folder.parent/'cab17n'/'geometry.py'))
        for key,v,t in layers:
            V,T=classic.get(key,([],[]))
            mapped={}
            for g in parts['islands'](v,t):
                (x,y,z),(X,Y,Z)=parts['box'](v,g)
                if x<.088 or X>.62 or y<-.85 or Y>-.54 or z<.88 or Z>1.07:continue
                for i in sorted(g):
                    mapped[i]=len(V)
                    a,b,c,*attr=v[i]
                    V.append((.307+(a-.345)*.76,-.702+(b+.567)*.76,.858+(c-.957)*.76,*attr))
            T.extend((mapped[a],mapped[b],mapped[c])for a,b,c in t if a in mapped)
            if not T:assert key=="DrivingHide",key
            v[:]=V;t[:]=T
    _,v,t=layers[0]
    def vertex(p,n,col,s,u):
        v.append((*p,*n,s,u,*[(int(col[o:o+2],16)/255.)**2.2 for o in (0,2,4)]))
        return len(v)-1
    def box(p,d,col):
        for i in range(3):
            for side in (-1,1):
                n=tuple(int(i==j)*side for j in range(3))
                k=len(v)
                for a,b in ((-1,-1),(1,-1),(1,1),(-1,1)):
                    r=tuple(x+u*.5*([side,a,b*side][(j-i)%3]) for j,(x,u) in enumerate(zip(p,d)))
                    vertex(r,n,col,(1+a)*.5,(1+b)*.5)
                t.extend(((k,k+1,k+2),(k,k+2,k+3)))
    def rod(p,q,r,col,R=None,N=10):
        R=r if R is None else R
        w=unit(sub(q,p));u=unit(cross(w,(1,0,0)if abs(w[0])<.9 else (0,0,1)));y=cross(w,u)
        slope=(r-R)/math.dist(p,q)
        start=len(v)
        for i in range(N):
            a=2*math.pi*i/N
            n=add(mul(u,math.cos(a)),mul(y,math.sin(a)))
            norm=unit(add(n,mul(w,slope)))
            for j,(pt,rr,f) in enumerate(((p,r,-1),(q,R,1))):
                b=add(pt,mul(n,rr))
                vertex(b,norm,col,i/N,j)
                vertex(b,mul(w,f),col,.5+.48*math.sin(a),.5+.48*math.cos(a))
            a=start+4*i;b=start+4*((i+1)%N)
            t.extend(((a,b,a+2),(a+2,b,b+2)))
            if i>=2:t.extend(((start+1,a+1,a-3),(start+3,a-1,a+3)))
    iron='a59988'; charcoal='211d1a'; brown='42332b'; wood='875735'
    mid=-.017 if old else 0
    if old:
        box((.305,-.750,.858),(.389,.081,.151),charcoal)
        box((.305,-.732,.937),(.405,.124,.014),brown)
        box((-.32,-.728,.819),(.400,.052,.128),wood)
        box((-.32,-.695,.842),(.091,.018,.014),iron)
    # Centre tunnel, stepped gaiter with stitched sleeve and polished knob.
    box((mid,-.273,.431),(.135,.7,.082),charcoal)
    for i in range(5):
        h=.472+i*.013
        rod((mid,-.382,h),(mid,-.382,h+.013),.061-i*.008,'373330',.05-i*.008,14)
    rod((mid,-.382,.531),(mid,-.315,.717),.007,iron)
    rod((mid,-.318,.685),(mid,-.31,.718),.013,charcoal,.026,14)
    rod((mid,-.31,.718),(mid,-.31,.731),.026,wood if old else brown,.021,14)
    rod((mid,-.31,.731),(mid,-.31,.733),.018,iron,.017,14)
    for a in (-.009,0,.009):box((mid+a,-.31,.734),(.0018,.018,.0014),charcoal)
    box((mid,-.31,.735),(.02,.0015,.0014),charcoal)
    for i,(p,q,r,c) in enumerate(((.048,-.085,.009,iron),(-.085,-.232,.013,charcoal),(-.232,-.24,.006,iron))):
        rod((mid,p,.513-p*.18),(mid,q,.513-q*.18),r,c)
    # Pedals stay clear of both subframes.
    for i,x in enumerate((.466,.342,.236)):
        x+=mid
        rod((x,-.857,.629),(x,-.77,.483),.008,iron,N=6)
        box((x,-.761,.472),(.069 if i<2 else .044,.018,.065 if i<2 else .107),charcoal)
        for j in (-1,0,1):box((x,-.751,.472+j*.016),(.038,.005,.0035),'534c45')
    for s in (-1,1):
        a=mid+s*.094
        rod((a,.024,.434),(a,-.04,.59),.012,charcoal)
        box((a,-.04,.586),(.032,.045,.045),brown)
        box((a,-.04,.61),(.025,.038,.007),'bd422f')
        # Window winders, lock pins, rear arm rests.
        for j in range(2):
            x=mid+(.678 if old else .689)*s
            y=-.56+j*.78
            if old and j:
                box((x,y+.209,.665),(.03,.61,.29),brown)
                box((x-.033*s,y+.18,.662),(.043,.229,.038),charcoal)
            rod((x,y,.664),(x-s*.037,y,.664),.022,iron)
            rod((x-s*.034,y,.664),(x-s*.034,y+.059,.62),.009,brown,N=7)
            rod((x-s*.033,y+.059,.62),(x-s*.069,y+.059,.62),.013,charcoal)
        # Belt webbing along the B-pillar and front sun visors.
        a=mid+s*.641
        box((a,.057,.857),(.013,.041,.577),charcoal)
        box((a,.057,1.128),(.031,.057,.065),brown)
        box((mid+s*.315,-.455,1.263 if old else 1.30),(.37,.154,.018),'6f6556')
    if not old:
        rod((0,-.469,1.31),(0,-.49,1.194),.011,charcoal)
        box((0,-.486,1.199),(.214,.035,.073),charcoal)
        box((0,-.467,1.199),(.202,.004,.061),'858e8b')
    return [row for row in layers if row[2]]
def build():return {'Cabin17QSeven':cabin(False),'Cabin17QPenny':cabin(True)}
if __name__=='__main__':
    for name,layers in build().items():
        print(name, [(k,len(v),len(t)) for k,v,t in layers])
        for k,v,t in layers:
            assert max(max(row)for row in t)<len(v)
            assert all(len(row)==11 and all(map(math.isfinite,row))for row in v)
