"""Blender 4.5 source for the second-growth street trees and courtyard lawn.
Set --factory-startup --background --python-exit-code 1 --python grow.py.
The project's 4k HerbariumFine atlas and the bark maps are retained. The
meshes, bark exposure, branch topology and ground distribution are new.
"""
from pathlib import Path
import sys,hashlib
sys.dont_write_bytecode=True
target=Path(__file__).resolve().parent
sys.path.insert(0,str(target))
import spriglib as g
from spriglib import *
if '--replay' in sys.argv:
    target=target.parent/'tmp'/'growth_repro17f'
    target.mkdir(exist_ok=True,parents=True)
g.base=target
base=target
state['generator']='flora17f'
state['files']={}
def output(k,parts,pos=(0,0,0)):
    write(k,parts,pos)
    state['files'][k]=hashlib.sha256((target/(k+'.bin')).read_bytes()).hexdigest()

def shaft(mesh,curve,tr,col,sp,ht,seed,thin):
    # The taper and root buttresses share a continuous triangulated surface.
    # No separate root tubes or intersections through white bark.
    R.seed(seed)
    count=R.randrange(6,9)
    roots=[((i+U(-.24,.24))*T/count,U(2.26,4.14),U(-.45,.45)) for i in range(count)]
    n=48 if not thin else 12
    v0=U(.12,.95)
    def sector(a,z):
        w=max(0.,1.-z/.77)
        ring=0.
        for theta,r,twist in roots:
            q=a-theta-twist*(w*w)
            ring+=r*exp(-(1.-cos(q))*(22.+105.*w*w))
        return ring
    def shell(a,z):
        f=1.-sat(z/ht)
        wave=.031*cos(a*8.+z*.84)+.035*sin(a*3.-z*.39)+.013*sin(17*a+z*.87)
        wr=sat(1.-(z+.03)/.73)
        fl=sector(a,z)
        ratio=(max(.018,f**.70)*(1+wave)+wr**1.45*.30+(wr**2.5+.048*wr)*fl)
        return ratio
    heights=[-.105,.018,.062,.093,.149,.209,.31,.48,.65,.82,1.,1.16,1.35,1.54,1.76,1.97,2.2] if not thin else [-.10,.08,.23,.51,1.11,2.2]
    heights+=[lin(2.29,ht,i/(8 if thin else 19)) for i in range(9 if thin else 20)]
    last=None
    for z in heights:
        r=[]
        for i in range(n+1):
            a=T*i/n
            ratio=shell(a,z)
            around=(shell(a+.04,z)-shell(a-.04,z))/.08
            rise=(shell(a,z+.016)-shell(a,z-.016))/.032
            norm=vunit(D(a)-D(a+pi/2)*around/ratio-Z*rise*tr)
            # Mottled lichen, damp soil line and alternating strips of exposed bark.
            moss=step(.49+.52*sin(a*4+z*.47)+.25*sin(a*12-z*2.7))*step(1.-z*.69)
            shadow=.39+.61*step((z+.03)*1.31)
            tone=rgb((col[0]*(1.-.44*moss),col[1]*(1.-.26*moss),col[2]*(1.-.58*moss)),shadow*(.91+.07*cos(a*15.+.22*z)))
            loc=curve(z)+D(a)*(ratio*tr)
            # Entire circumference occupies one texture repeat, seam at U=0/1.
            uv=(i/n,v0-z/(.99 if sp==0 else 1.24)+.013*sin(5*a+z)-.29*tr*ratio)
            r.append(mesh.v(loc,norm,uv,tone))
        if last:
            for i in range(n):mesh.quad(last[i],last[i+1],r[i+1],r[i])
        last=r
    if thin:return
    # Raised lenticels and exfoliating strips with a small curled edge.
    for j in range(43 if sp==0 else 27):
        a=U(0,T);z=U(.46,2.78)
        width=U(.035,.124) if sp==0 else U(.016,.047)
        height=U(.004,.023) if sp==0 else U(.071,.25)
        tilt=U(-.12,.12)
        tone=rgb(col,U(.49,.85) if j%4 else .99)
        last=None
        for s in (0.,.26,.68,1.):
            a1=a+(s-.5)*width/tr
            r=[]
            for h in (0,1):
                z1=z+(h-.5)*height*(.46+.76*sin(s*pi))+(s-.5)*width*tilt
                bias=sin(pi*s)*(.003+.004*h)-.0018
                pt=curve(z1)+D(a1)*(tr*shell(a1,z1)+bias)
                r.append(mesh.v(pt,vunit(D(a1,-.38*h)),(a1/T,v0-z1/(.99 if sp==0 else 1.24)+.013*sin(5*a1+z1)-.29*tr*shell(a1,z1)),rgb(tone,.69+.26*h)))
            if last:mesh.quad(last[0],r[0],r[1],last[1])
            last=r

def crown(idx,sp,ht,rad,stump,tr,autumn,slender,thin):
    bark,leaves=Part(),Part()
    col=(.93,.89,.83) if sp==0 else (.86,.82,.77)
    seed=3289127+idx*9376
    R.seed(seed)
    az=U(0,T)
    lean=D(az)*U(.15,.43)
    def curve(z):
        f=max(0.,z/ht)
        return Z*z+lean*(f**1.14)+D(az+z*.9)*(.018*min(z,2.))+D(az-z*.85)*.078*f
    shaft(bark,curve,tr,col,sp,ht,seed,thin)
    birch=sp==0
    upright=sp==1
    rowan=sp==4
    warm=(.95,.58,.24) if autumn else ((.86,.86,.63) if birch else (.76,.80,.61))
    count=[18,21,17,17,13][sp]-int(slender)
    for i in range(count):
        R.seed(seed+i*123)
        phi=az+2.399963*i+U(-.27,.23)
        out=D(phi);side=D(phi+pi/2)
        f=(i+U(.22,.91))/count
        z=lin(stump,ht*.963,f)
        origin0=curve(z)
        base=tr*(1.-z/ht)**.7
        # Older, low branches rise in forks. Poplar has ascending spires,
        # birch has cascading terminal shoots, maples spread outward.
        gap=.93+.19*cos(2*phi+az*3)+.09*sin(3*phi+.42)
        canopy=(sin(pi*(f*.78+.20)))**(.42 if upright else .58)
        span=rad*gap*canopy*U(.72,1.08)
        rise=min(ht-z,span*(U(1.7,2.64) if upright else U(.44,1.19)))
        wind=U(-.24,.24)*span
        arch=span*(.31 if birch else .18)
        joint=[]
        for j in range(7):
            p=j/6.
            joint.append(origin0+out*span*(p**1.29)+side*(wind*p+U(-.044,.044)*span*sin(p*pi))+Z*(rise*p+arch*sin(p*pi)))
        r=base*U(.35,.52)
        tube(bark,joint[::2] if thin else joint,[r*q for q in ((1.14,.72,.4,.067) if thin else (1.14,.91,.72,.56,.4,.21,.067))],3 if thin else 7,col,lum=.81)
        for j in range(6):
            R.seed(seed+50027+i*534+j*31)
            q=(j+U(.51,1.02))/6.04
            anchor=origin(joint,q)
            lateral=side*((-1.)**(j+i))
            d=vunit(lateral*U(.65,1.2)+out*U(.31,1.15)+Z*U(.48,1.5))
            l=rad*U(.32,.54)*(1-.48*q)*(1.12-.33*f)
            if upright:l*=1.24
            descent=l*(.51 if birch else .14)
            fork=[anchor,anchor+d*l*.36+Z*.046,anchor+d*l*.74-Z*descent*.24,anchor+d*l-Z*descent]
            r2=max(.009,r*.42*(1-q))
            if not thin or j in (1,4):
                tube(bark,fork,[r2,r2*.77,r2*.42,.0027],3 if thin else 4,col,lum=.72)
            for k in range(3):
                R.seed(seed+542760+i*117+j*7+k)
                p=origin(fork,.29+k*.34)
                dir=vunit(d*.66+out*U(.07,.67)+side*U(-.93,.93)+Z*(U(-1.59,-.76) if birch else U(-.91,.73)))
                extent=U(.23,.49)*(.86 if rowan else 1.)
                shoot=[p,p+dir*extent*.48,p+dir*extent-Z*(.108 if birch else .045)]
                if not thin:tube(bark,shoot,[.0053,.0036,.0012],3,col,lum=.55)
                cone=vunit(out*.91+Z*(.36+f*.48)+lateral*.23)
                tint=rgb(warm,U(.69,1.14)*(.86+.26*f))
                for m in range(4):
                    R.seed(seed+i*614+j*81+k*15+m+123450)
                    if thin and m not in (0,3):continue
                    start=origin(shoot,.14+.277*m)
                    direct=vunit(dir+side*U(-1.24,1.21)+out*U(-.43,.44)+Z*U(-.71,.89))
                    if birch:direct=vunit(direct-Z*.64)
                    size=U(.56,.92)*(1.14 if thin else 1.)*(.92 if rowan else 1.02)
                    zone=7 if rowan and rng()<.19 else (6 if sp==2 and rng()<.32 else sp)
                    card(leaves,zone,start,direct*size,size*U(.69,1.04),U(-1.48,1.48),cone,rgb(tint,U(.71,1.21)),0. if thin or m%2 else U(-.12,.14),.65,1.)
                if not thin:
                    for m in range(2):
                        pt=origin(shoot,.54+.41*m)
                        direct=vunit(dir*.53+D(U(0,T),U(-.85,.56)))
                        size=U(.069,.123)*(1.33 if sp==3 else .91)
                        card(leaves,sp+12,pt,direct*size,size*.86,U(-1.4,1.4),cone,tint,.111)
    return bark,leaves


def coppice(idx,sp,size,thin):
    wood,bush=Part(),Part()
    # Bent mature stems and slender suckers share one stool. Foliage is
    # rooted on actual twigs up close; same seed keeps branches across LODs.
    main=11+idx
    seed=127703+idx*1211
    R.seed(seed)
    dominant=U(0,T)
    for k in range(main):
        R.seed(seed+k*273)
        theta=2.39996*k+U(-.17,.23)
        out=D(theta);side=D(theta+pi/2)
        scale=.86+.16*cos(theta-dominant)
        h=size*U(1.02,1.56)*scale
        spread=size*U(.49,1.03)*scale
        if k%4==0:spread*=.33;h*=1.24
        x=out*U(.04,.21)
        chain=[x-Z*.047,x+out*spread*.21+Z*h*.36,x+out*spread*.58+side*.083+Z*h*.83,x+out*spread+Z*h]
        tube(wood,chain,[.023,.017,.009,.0023],3 if thin else 5,(.63,.57,.45))
        for j in range(6):
            R.seed(seed+k*984+j*501)
            q=.29+j*.135
            root=origin(chain,q)
            d=vunit(out*.66+side*((-1.)**j)*U(.42,1.21)+Z*U(.08,.99))
            length=size*U(.36,.69)
            shoot=[root,root+d*length*.53+Z*.047,root+d*length]
            if not thin:tube(wood,shoot,[.007,.004,.0013],3,(.62,.55,.49))
            tone=rgb((.84,.85,.67) if sp==5 else (.84,.91,.61),U(.73,1.13)*(.67+.38*q))
            for l in range(4):
                R.seed(seed+k*100+j*7+l)
                if thin and l not in (0,3):continue
                origin1=origin(shoot,.17+l*.27)
                axis=vunit(d*.72+Z*U(-.86,.52)+side*U(-.74,.81))
                width=U(.348,.61)*size*(1.17 if thin else 1.)
                normal=vunit(out*.91+Z*.92)
                card(bush,sp,origin1,axis*width,width*U(.78,.97),U(-1.27,1.27),normal,rgb(tone,U(.74,1.09)),0. if thin else .117)
                if not thin:
                    for m in (-1,1):
                        vein=vunit(axis*.36+side*m+Z*U(-.38,.29))
                        L=U(.069,.129)*size
                        card(bush,12+sp,origin1,vein*L,L*.92,U(-.42,.42),normal,rgb(tone,1.12),.132)
    return wood,bush

def make_all():
    for idx,(name,sp,*args) in enumerate(specs):
        tag='Canopy17F'+name
        state['species'][tag]=[sp,*args]
        for thin in [False,True]:
            bark,leaves=crown(idx,sp,*args,thin)
            key=tag+('Far' if thin else '')
            pos=(idx%3*13,idx//3*12+(48 if thin else 0),0)
            output(key+'Timber',[('Flora16Silver' if sp==0 else 'Flora16Bole',bark)],pos)
            output(key+'Leaves',[('Flora16Spray',leaves)],pos)
    for i,(sp,z) in enumerate(((5,.76),(6,.72),(5,1.06),(1,1.07))):
        for thin in [False,True]:
            a,b=coppice(i,sp,z,thin)
            output('Hedge17F'+str(i)+('Far' if thin else ''),[('Flora16Stick',a),('Flora16Hedge',b)],(5*i,35+thin*48,0))

def sod(part,p,dir,width,zone,c):
    # A shallow V with two independent, non-coplanar wings. Both bottom edges
    # are anchored below the turf, so slanted cards no longer expose their bases.
    az=U(0,T)
    aa=D(az);bb=D(az+pi/2)
    bend=bb*U(-.24,.24)*width
    prev=None
    for j in range(3):
        t=j*.5
        s=(t-.5)*width
        origin1=p+aa*s+bend*(1.-abs(2*t-1.))
        norm=vunit(Z*1.38-bb+aa*(t-.5)*1.23)
        i=part.v(origin1,norm,((zone%4+.019+t*.962)/4,.744),rgb(c,.32))
        tip=origin1+dir*U(.81,1.15)+aa*s*.22+bb*U(-.033,.033)
        part.v(tip,vunit(norm+Z*.67),((zone%4+.019+t*.962)/4,.504),rgb(c,1.15))
        if prev is not None:part.quad(prev,i,i+1,prev+1)
        prev=i

def seedhead(p,blades,h,wind):
    # Tapered grass panicles with pale, alternating seed spikelets.
    a=U(0,T);side=D(a);normal=vunit(D(a+pi/2,.87))
    tint=rgb((.365,.29,.12),U(.67,1.02))
    points=[p,p+Z*(h*.56)+wind*.17,p+Z*h+wind]
    for j,m in enumerate(points):
        dx=side*(.0028-.00071*j)
        i=blades.v(m-dx,normal,(0,.5*j),rgb(tint,.44+.29*j))
        blades.v(m+dx,normal,(1,.5*j),rgb(tint,.44+.29*j))
        if j:blades.quad(i-2,i-1,i+1,i)
    for j in range(6):
        d=(side if j%2 else -side)*U(.003,.011)
        pos=origin(points,.91+j*.017)
        i=blades.v(pos,normal,(0,1),tint)
        blades.v(pos+d,normal,(1,.7),rgb(tint,1.12))
        blades.v(pos+d*1.62+Z*U(.012,.024),normal,(.62,0),rgb(tint,1.36))
        blades.tri(i,i+1,i+2)

def carpet(pr):
    R.seed(718250+pr)
    idx=[0,0,0,1,2,3,3,4,4,5][pr]
    l,r,b,t=corners(pr,idx)
    tuft,blades,forbs,pebbles,low=Part(),Part(),Part(),Part(),Part()
    count=collections.Counter()
    scale=1.36 if pr==3 else (1. if pr in (1,2,4,9) else .75)
    for j in range(int(36*(r-l)*(t-b)*scale)):
        x=U(l+.018,r-.018);y=U(b+.018,t-.018)
        life,edge,packed,tree,n=field(x,y,idx)
        if edge<.019 or tree<.239:continue
        if rng()<.009+(.063 if edge<.27 or packed>.63 else 0.):
            gravel(V((x,y,.076)),pebbles);count['stones']+=1
        if rng()<.014+.039*(tree<2.1):
            a=U(0,T);sz=U(.067,.16)
            card(forbs,R.randrange(24,28),V((x,y,.079)),D(a,.057)*sz,sz*U(.55,.93),U(-.066,.071),Z,(.72,.59,.48),.098)
            count['litter']+=1
        if rng()>(.45+.53*life)*(1-packed*.88):continue
        p=V((x,y,.071))
        breeze=V((.31+.29*sin(.92*x+.66*y)+U(-.38,.26),.19*sin(y*1.43)+U(-.38,.33),0.))
        zone=11 if rng()<(.06+.16*max(0.,-n)) else C((8,9,10))
        c=rgb((.86,.89,.75) if zone!=11 else (.76,.74,.62),U(.72,1.11)*(.85+.15*n))
        h=U(.74,1.15)*(.058+.144*life+.067*sat(n))*(1-packed*.61)
        if rng()<.063 and life>.58:h*=1.58
        width=U(.137,.258)*(1.+.26*life)
        sod(tuft,p,(Z+breeze)*h,width,zone,c);count['sprays']+=1
        if j%2==0:
            card(low,zone,p,(Z+breeze)*h,width*1.51,U(-.14,.14),vunit(Z*1.43+D(U(0,T))),c,0.,.39,1.07,.19)
        if rng()<.49*scale:
            # Fine, scattered, lower cover bridges spaces between taller stems.
            p1=p+D(U(0,T))*U(.038,.174)
            if plot(p1.x,p1.y)==idx:
                sod(tuft,p1,(Z+breeze)*U(.046,.089),U(.081,.171),C((8,10)),rgb(c,.84))
                count['short']+=1
        if rng()<.052*life:
            sp=C((8,9,9,10,9)) if life>.77 else C((9,9,10))
            rosette(p+Z*.005,forbs,blades,sp)
            count[{8:'nettle',9:'plantain',10:'dandelion'}[sp]]+=1
        if rng()<.31*scale:
            for _ in range(R.randint(2,4)):
                d0=D(U(0,T))*U(.012,.12)
                stem(p+d0,U(.51,1.38)*h,breeze+D(U(0,T))*U(.16,.54),blades,rng()<.13)
                count['blade']+=1
        if life>.63 and rng()<.061:
            seedhead(p,blades,U(.19,.42),breeze*.23)
            count['panicle']+=1
    if pr==3:
        for xx,yy,sp in [(3.27,3.98,9),(3.58,4.52,10),(3.24,4.39,9),(3.25,4.03,10),(3.41,4.87,8),(3.13,5.33,9),(3.16,4.62,8),(3.69,5.76,8),(3.49,6.42,10),(3.53,7.36,9)]:
            rosette(V((xx,yy,.077)),forbs,blades,sp)
            count[{8:'nettle',9:'plantain',10:'dandelion'}[sp]]+=1
    state['verge'][pr]=dict(count)
    output('Sward17F'+str(pr),[('Flora16Short',tuft),('Flora16Whisk',blades),('Flora16Under',forbs),('Flora16Stone',pebbles)],(53,0,0))
    output('Sward17F'+str(pr)+'Far',[('Flora16Short',low)],(53,46,0))

make_all()
for n in range(1,10):carpet(n)
assert len(state['models'])==62
(target/'geometry.json').write_text(json.dumps(state,indent=2),'utf8')
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(target/'Pankovsky17F.blend'),compress=True)
emit('SOURCE COMPLETE')
