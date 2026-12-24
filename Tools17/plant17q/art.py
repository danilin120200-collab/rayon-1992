"""Meshes in right-handed art axes, metres. Existing materials and index order are retained.
Run with Blender 4.5 Python and NumPy from work/plant17q. No changes to the earlier files."""
from pathlib import Path
import numpy as np
import random,json,hashlib
from math import *
here=Path(__file__).resolve().parent
wk=here.parent
code=(wk.parent/'Rayon1992'/'SourceArt'/'mesh.py').read_text('utf-8-sig')
exec(compile(code[:code.index("root=Path")]+code[code.index("world={"):],"mesh.py","exec"),globals())
out=here
meta={}
data=json.loads((wk/'plant17p/assets.json').read_text('utf-8-sig'))
benches=[-154.54,-149.67,-144.08]
def begin(label,source,new):
    folder='plant15' if source=='WorkshopDressing15' else 'plant17p'
    layers=json.loads((wk/'plant15/plant15.json').read_text('utf-8-sig'))['meshes'][source] if folder=='plant15' else data[source]['layers']
    m=Mesh(new)
    spec=meta[new]=dict(label=label,base='SM_'+source,removed={})
    path=wk/folder/(source+'.bin')
    spec['input_sha256']=hashlib.sha256(path.read_bytes()).hexdigest()
    if folder=='plant17p':assert data[source]['digest']==spec['input_sha256']
    with path.open('rb') as f:
        for key,n,t in layers:
            world['materials'][key]={}
            v=np.fromfile(f,'<f4',n*11).reshape(-1,11)
            idx=np.fromfile(f,'<u4',t).reshape(-1,3)
            x,y,z=v[:,:3].T
            kill=np.zeros(len(idx),bool)
            def remove(mask):
                kill[:]|=mask[idx].all(1)
            if source=='WorkshopDressing15':
                for cx in benches:
                    near=(np.abs(x-cx)<1.50)
                    dy=y+13.924
                    remove(near&(dy>=.291)&(dy<.4699)&(z>1.0)&(z<2.0))
                    remove(near&(dy>-.46)&(dy<.031)&(z>.94)&(z<1.46))
            elif source=='VektorOffice17P':
                # The narrow horizontal lower rail ends exactly on the worktop plane.
                if key=='Wood':
                    remove((x>-125.84)&(x<-123.62)&(y>-39.27)&(y<-39.03)&(z>.963)&(z<1.05))
                if key in ['Wood','Porcelain','Nickel','Iron']:
                    # Replace mug, handset, cord and logbook down to the actual wood.
                    remove((x>-125.75)&(x<-124.23)&(y>-39.73)&(y<-38.94)&(z>1.0494)&(z<1.346))
                    # Old spine tags, memo board, pigeonhole placeholders.
                    remove((x>-126.23)&(x<-123.378)&(y>-41.58)&(y<-41.02)&(z>1.19)&(z<2.25))
            elif source=='Nina17P':
                # Remove the old rectangular labels and the dashes on each spine.
                if key=='Iron':
                    remove((x>240.03)&(x<240.65)&(y>-55.528)&(y<-55.498)&(z>.798)&(z<2.439))
                    remove((x>241.971)&(x<242.23)&(y>-53.701)&(y<-53.665)&(z>1.47)&(z<1.58))
            q=idx[~kill]
            spec['removed'][key]=int(kill.sum())
            m.layers[key]
            if not len(q):continue
            ids,ix=np.unique(q.ravel(),return_inverse=True)
            z=v[ids]
            m.add(key,z[:,:3],z[:,3:6],z[:,6:8],z[:,8:],ix.reshape(-1,3))
    assert sum(spec['removed'].values())>10
    return m
def done(m):
    for k,(vs,t) in m.layers.items():
        assert len(t)>0 and len(vs)>0,k
        q=np.array(t,np.int32).reshape(-1,3)
        v=np.asarray(vs,dtype='<f4')
        z=v[q,:3]
        n=np.cross(z[:,1]-z[:,0],z[:,2]-z[:,0])
        ok=np.linalg.norm(n,axis=1)>1.e-10
        t[:]=q[ok].ravel().tolist()
        assert np.isfinite(v).all()
    m.save()
    meta[m.name].update(layers=world['meshes'][m.name],digest=hashlib.sha256((here/(m.name+'.bin')).read_bytes()).hexdigest())
# A narrow hand-lettered vector alphabet. The ink is geometry, not repeated placeholder dashes.
glyph={
'А':['0048','4880','2363'],'Б':['88080080728284762506','0666'],'В':['000868876555057482726000'],'Г':['000888'],'Д':['0012152828708082','1272','1210'],'Е':['88080080','0464'],'Ж':['080044','4080','4840','084480','004488'],'З':['0768877564537482611001','4464'],'И':['08008880'],'Й':['08008880','29396989'],'К':['0800','880380'],'Л':['00288880'],'М':['0008448880'],'Н':['0800','0484','8880'],'О':['200206286886826020'],'П':['00088880'],'Р':['000868867404'],'С':['871807010080'],'Т':['0888','4840'],'У':['084388','4300'],'Ф':['034683626206180383','4840'],'Х':['0880','0088'],'Ц':['08008088','8190'],'Ч':['0805558588','8880'],'Ш':['08008088','4840'],'Щ':['08008088','4840','8190'],'Ы':['080040524404','8880'],'Ь':['080060827404'],'Э':['0728688682602001','4484'],'Ю':['0800','0434','403236486886826040'],'Я':['0044','808828060484'],
'0':['200206286886826020'],'1':['164840','1070'],'2':['06286886730080'],'3':['086886547482602001','4464'],'4':['280484','6860'],'5':['8808056582602001'],'6':['881807012060827404'],'7':['088822'],'8':['2002130464758668280615246483726020'],'9':['107081876828061474'],'-':['2474'],'.':['2030'],',':['2120'],'/':['0088'],' ':[],':':['2122','2627']}
glyph.update({'Б':['88080060827404'],'В':['000868867404','0474826000'],'Д':['011128686181','1181','0100','8180'],'Ж':['084480','004488','4840'],'З':['07286886547482602001','4454'],'Й':['08008880','29296989'],'Ф':['21022767826121','4840'],'8':['20021474866828061474826020'],'2':['06286886730080'],'Ч':['0804648488','8480']})
def stamp(m,origin,u,w,text,width,height,c='352b21',weight=.115):
    # u and w are physical right and up, cross(u,w) points at observer.
    unitw=width/max(1,len(text)*1.23-.23)
    def pt(i,j):return tuple(origin[k]+u[k]*i+w[k]*j for k in range(3))
    ink=weight*min(height,unitw)
    for n,ch in enumerate(text):
        for path in glyph[ch]:
            pairs=[(int(path[i])*.125*unitw+n*unitw*1.23-width*.5,(int(path[i+1])*.125-.5)*height) for i in range(0,len(path),2)]
            for (x,y),(a,b) in zip(pairs,pairs[1:]):
                L=hypot(a-x,b-y)
                if L<1e-6:continue
                dx=(a-x)*ink*.5/L;dy=(b-y)*ink*.5/L
                m.quad('Iron',pt(x-dx+dy,y-dy-dx),pt(a+dx+dy,b+dy-dx),pt(a+dx-dy,b+dy+dx),pt(x-dx-dy,y-dy+dx),c,.11)
def front(m,x,y,z,txt,width,height,c='322921',weight=.125):
    stamp(m,(x,y,z),(-1,0,0),(0,0,1),txt,width,height,c,weight)
# Closed bevelled stock and inclined control housings.
def rimbox(m,k,x,y,z,w,d,h,r,c,slope=0,n=4):
    def ring(v,inset):
        a=[]
        for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for j in range(n+1):
                t=pi*.5*(i+j/n)
                xx=(w*.5-r)*sx+(r-inset)*cos(t)
                yy=(d*.5-r)*sy+(r-inset)*sin(t)
                a.append((x+xx,y+yy,z+v+yy*slope))
        return a
    b=min(r*.41,h*.21)
    rings=[ring(0,b),ring(b,0),ring(h-b,0),ring(h,b)]
    for l,t in zip(rings,rings[1:]):
        for i in range(len(l)):m.quad(k,l[i-1],l[i],t[i],t[i-1],c,.47)
    for sig,pts in [(-1,rings[0]),(1,rings[-1])]:
        m.add(k,pts,unit((0.,-sig*slope,sig)),[((a-x)/.42,(b-y)/.42) for a,b,_ in pts],c,[i for j in range(1,len(pts)-1) for i in ((0,j,j+1) if sig==1 else (0,j+1,j))])
def tube(m,k,pts,r,c,steps=9):
    for a,b in zip(pts,pts[1:]):m.rod(k,a,b,r,c,steps,cap=False)
def revolve(m,k,x,y,profile,col,n=32):
    for i,((r,z),(r2,z2)) in enumerate(zip(profile,profile[1:])):
        def p(j,rad,h):return x+rad*cos(tau*j/n),y+rad*sin(tau*j/n),h
        def normal(j):return unit((cos(tau*j/n)*(z2-z),sin(tau*j/n)*(z2-z),r-r2))
        points=[];ns=[];uv=[];ix=[]
        for j in range(n+1):
            points.extend([p(j,r,z),p(j,r2,z2)]);ns.extend([normal(j),normal(j)]);uv.extend([(j/n,z),(j/n,z2)])
            if j<n:
                a=2*j;ix.extend([a,a+2,a+3,a,a+3,a+1])
        m.add(k,points,ns,uv,col,ix)
def mug(m,x,y,z):
    # Physical rolled rim, interior wall and concave coffee surface below the rim.
    revolve(m,'Porcelain',x,y,[(.001,z),(.041,z),(.047,z+.006),(.050,z+.106),(.051,z+.11),(.048,z+.113),(.045,z+.111),(.044,z+.092),(.043,z+.012),(.001,z+.012)],'e5dfc7',40)
    revolve(m,'Iron',x,y,[(.0508,z+.105),(.052,z+.108),(.052,z+.111),(.050,z+.1135),(.047,z+.114),(.045,z+.113)],'293e4b',40)
    revolve(m,'Iron',x,y,[(.04455,z+.095),(.043,z+.093),(.039,z+.0925),(0.,z+.0925)],'402215',40)
    for j in range(9):
        a=j*.29
        m.rod('Iron',(x+.036*cos(a),y+.036*sin(a),z+.0925),(x+.036*cos(a),y+.036*sin(a),z+.09287),.0009+j%3*.00048,'976440',7)
    tube(m,'Porcelain',[(x-.044-.043*sin(pi*i/18),y,z+.060+.036*cos(pi*i/18)) for i in range(19)],.0072,'dfdac0',10)
    revolve(m,'Iron',x,y,[(.0482,z+.029),(.0484,z+.033)],'29565e')
    revolve(m,'Iron',x,y,[(.04865,z+.039),(.0487,z+.041)],'688268')

def telephone(m,x,y,z):
    # Late Soviet pulse-dial instrument. The chassis, receiver cradle, dial and stop
    # are modelled separately and move as one static prop. All positions are in metres.
    b=m.box;d=m.rod
    bak='344a47';rim='53665c';dark='242f2e';edge='879280';brass='a58d61';dial='e4d7ae'
    rimbox(m,'Iron',x,y,z,.218,.221,.018,.024,dark)
    rimbox(m,'Iron',x,y,z+.016,.228,.221,.037,.026,bak)
    # Inclined dial face. Trim follows its actual normal rather than horizontal steps.
    # A tapered body with rounded corners fills the wedge between skirt and deck.
    def ring(w,dep,h,s,r):
        a=[]
        for i,(sx,sy) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]):
            for j in range(7):
                t=pi*.5*(i+j/6)
                xx=(w*.5-r)*sx+r*cos(t)
                yy=(dep*.5-r)*sy+r*sin(t)
                a.append((x+xx,y+yy,z+h+s*yy))
        return a
    contours=[ring(.228,.221,.051,0,.026),ring(.226,.22,.055,-.032,.025),ring(.201,.194,.082,-.253,.021),ring(.194,.19,.085,-.253,.019)]
    for j,(u,v) in enumerate(zip(contours,contours[1:])):
        for i in range(len(u)):m.quad('Iron',u[i-1],u[i],v[i],v[i-1],[dark,bak,rim][j],.4)
    top=contours[-1]
    m.add('Iron',top,unit((0.,.253,1.)),[((a-x)/.26,(b-y)/.26) for a,b,_ in top],bak,[i for j in range(1,len(top)-1) for i in (0,j,j+1)])
    for i in range(16):
        b('Iron',x-.084+.011*i,y+.1107,z+.035,.005,.0015,.013,dark)
    uy=1/sqrt(1+.253**2);uz=.253*uy
    def p(i,j,h):return x-i,y+.027-j*uy+h*uz,z+.085-.027*.253+j*uz+h*uy
    for r,a,b1,col in [(.071,-.001,.0035,dark),(.068,.0035,.0067,brass),(.065,.0067,.009,dial),(.052,.009,.011,'b3b09b'),(.026,.011,.014,bak),(.023,.014,.016,'dcc999')]:
        d('Iron',p(0,0,a),p(0,0,b1),r,col,48)
    for i in range(10):
        theta=.32+tau*i/12
        u=cos(theta);v=sin(theta)
        d('Iron',p(.041*u,.041*v,.0107),p(.041*u,.041*v,.0119),.009,dark,18)
        d('Iron',p(.041*u,.041*v,.0119),p(.041*u,.041*v,.01225),.0076,'333630',18)
        stamp(m,p(.058*u,.058*v,.00955),(-1.,0.,0.),(0.,-uy,uz),str((i+1)%10),.0042,.0061)
    stamp(m,p(0,0,.0165),(-1.,0.,0.),(0.,-uy,uz),'2-17',.026,.009)
    d('Nickel',p(.012,-.066,.007),p(.027,-.039,.02),.004,'948968',7)
    for sign in (-1,1):
        cx=x+sign*.076
        rimbox(m,'Iron',cx,y-.067,z+.095,.034,.065,.028,.009,rim)
        for sign2 in (-1,1):
            rimbox(m,'Iron',cx,y-.067+.029*sign2,z+.112,.019,.01,.028,.004,rim)
        d('Iron',(cx,y-.067,z+.117),(cx,y-.067,z+.126),.008,dark)
    # Curved grip, broad earpieces, ear vents and moulded seam.
    for sign in (-1,1):
        for j in range(8):
            def handle(t):return x+sign*(t*.126),y-.065,z+.155-.017*t*t
            d('Iron',handle(j/8),handle((j+1)/8),.016+.009*(j/8)**2,bak,18,.016+.009*((j+1)/8)**2,cap=False)
        xx=x+sign*.127
        revolve(m,'Iron',xx,y-.065,[(0.,z+.09),(.037,z+.09),(.041,z+.096),(.041,z+.104),(.034,z+.111),(.035,z+.119),(.031,z+.15),(.022,z+.16),(.013,z+.164),(0.,z+.165)],bak,28)
        revolve(m,'Iron',xx,y-.065,[(.041,z+.095),(.042,z+.096),(.042,z+.10),(.041,z+.101)],dark,28)
        for i in range(7):
            a=2*pi*i/7
            xx1,yy1=xx+.013*cos(a),y-.065+.013*sin(a)
            d('Iron',(xx1,yy1,z+.163),(xx1,yy1,z+.1645),.0025,dark,7)
        for i in range(3):d('Iron',(xx-.019,y-.083,z+.119+i*.004),(xx+.019,y-.083,z+.119+i*.004),.0014,rim,6)
    pts=[(x-.154,y-.067,z+.135),(x-.184,y-.072,z+.122)]
    for i in range(151):
        a=i/150;theta=a*tau*18
        pts.append((x-.184-.063*sin(pi*a)+.008*cos(theta),y-.072+.143*a,z+.011+.108*(1-a)**3+.007*sin(theta)))
    pts.extend([(x-.148,y+.068,z+.012),(x-.111,y+.055,z+.029)])
    tube(m,'Iron',pts,.0028,'28241d',5)
def register(m,x,y,z):
    b=m.box;d=m.rod
    rimbox(m,'Wood',x,y,z,.476,.311,.018,.011,'5c382c')
    ink='2e465c';rules='89764f';paper='e9deba'
    def printline(u,v,text,width,height=.008):
        stamp(m,(u,v,z+.0374),(-1,0,0),(0,-1,0),text,width,height,ink,.126)
    for s in (-1,1):
        xx=x+s*.113
        b('Porcelain',xx,y,z+.027,.218,.295,.018,paper)
        for n in range(4):b('Iron',xx,y+.1479,z+.02+.0035*n,.213,.0009,.0006,'bca67a')
        for n in range(11):b('Iron',xx,y+.102-n*.022,z+.0367,.197,.0007,.00045,rules)
        for dx in [-.098,-.057,.032,.098]:b('Iron',xx+dx,y-.008,z+.0367,.0007,.22,.00045,rules)
        printline(xx,y+.126,'ЖУРНАЛ ПРОПУСКОВ' if s>0 else 'ДЕЖУРНЫЙ КПП',.154,.010)
        for dx,txt,w in [(.064,'ВРЕМЯ',.042),(-.012,'ФАМИЛИЯ',.062),(-.077,'ЦЕХ',.024)]:printline(xx+dx,y+.091,txt,w)
        for i,name in enumerate((['ИЛЬИН','КРОТОВ','СЕДОВ','ШУБИН','НИКИТИН','БЫКОВ','ШИЛОВ'] if s==1 else ['БЕЛОВ','НОВИКОВ','ФИЛИН'])):
            v=y+.069-.022*i
            printline(xx+.065,v,'%02d:%02d'%((8 if s==1 else 9),5+7*i),.041)
            printline(xx-.012,v,name,.009*len(name))
            printline(xx-.077,v,str(11+i),.018)
    d('Wood',(x,y-.149,z+.034),(x,y+.149,z+.034),.005,'85603a',10)
    d('Iron',(x-.198,y-.071,z+.041),(x-.066,y-.107,z+.041),.0045,'1c3351',12)
    d('Nickel',(x-.066,y-.107,z+.041),(x-.052,y-.111,z+.041),.0046,'a89172',12,.001)
    d('Nickel',(x-.194,y-.077,z+.043),(x-.164,y-.085,z+.043),.0016,'a89172',9)
def binders(m,x,y,z,w,h,col,year,index,kind):
    # Book spines are curved at their edges with linen strips and a riveted paper insert.
    b=m.box;d=m.rod
    rimbox(m,'Iron',x,y-.127,z,w,.254,h,.008,col)
    for s in (-1,1):
        b('Iron',x+s*(w*.5-.004),y-.002,z+h*.5,.002,.006,h-.002,'463934')
    for u in (.029,.035,h-.023):
        b('Iron',x,y+.001,z+u,w-.009,.003,.002,'b18e5c')
    b('Iron',x,y+.002,z+h*.614,w-.012,.004,.094,'aa8f61')
    b('Iron',x,y+.004,z+h*.614,w-.016,.003,.088,'e6d9ba')
    for row,text in enumerate((kind,year,'%02d'%index)):
        front(m,x,y+.0062,z+h*.614+.026-.026*row,text,min(w-.026,.014*len(text)),.016,'392d29',.15)
    for r,a,v in [(.011,.002,'9a8159'),(.008,.003,'211f1a')]:
        d('Iron',(x,y,z+.079),(x,y+a,z+.079),r,v,14)
def office():
    m=begin('WorksGate133','VektorOffice17P','VektorOffice17Q')
    b=m.box;d=m.rod
    z=1.049
    # The insert uses one material, one face against the existing sill, no coincident grain.
    register(m,-124.594,-39.206,z)
    mug(m,-125.013,-39.208,z)
    telephone(m,-125.407,-39.207,z)
    # Retain exactly one original wooden dado rail just above the green wall band.
    b('Wood',-123.965,-41.49,1.746,.86,.143,.792,'573524')
    for j in range(6):
        for row in range(5):
            x=-124.283+.126*j;h=1.458+row*.126
            b('Iron',x,-41.409,h,.114,.021,.111,'282422')
            if (j*5+row)%7:
                b('Iron',x,-41.385,h-.016,.098,.036,.073,'d6bc8b')
                front(m,x,-41.365,h-.016,str(100+j+row*6),.061,.026)
                b('Iron',x,-41.365,h+.008,.075,.002,.002,'8b7954')
    front(m,-123.964,-41.416,2.061,'ПРОПУСКА',.432,.057,'dcc798')
    b('Wood',-124.74,-41.498,1.784,.538,.115,.744,'613622')
    b('Iron',-124.74,-41.432,1.784,.496,.021,.699,'977348')
    front(m,-124.74,-41.416,2.075,'ПРИКАЗЫ',.323,.052,'ede0bb')
    for j in range(2):
        x=-124.851+j*.223
        b('Porcelain',x,-41.412,1.848,.198,.013,.302,'e0d1a2')
        d('Iron',(x,-41.407,1.982),(x,-41.403,1.982),.007,'8c422d',8)
        front(m,x,-41.403,1.947,'СМЕНА' if j else 'ПРИКАЗ',.134,.023)
        front(m,x,-41.403,1.905,'7:00' if j else '02.10',.093,.017)
        for n in range(6):b('Iron',x,-41.402,1.87-.025*n,.159-.017*((j+n)%3),.002,.004,'72654b')
    # Czech-style wall clock with individual hour numerals.
    x,y,v=-125.268,-41.544,1.815
    for dep,rad,c in [(.058,.189,'543728'),(.062,.177,'b69f70'),(.066,.168,'eddfbe')]:
        d('Iron',(x,y,v),(x,y+dep,v),rad,c,48)
    for i in range(12):
        t=i*tau/12
        front(m,x-.132*sin(t),y+.067,v+.132*cos(t),str(i or 12),.018 if 0<i<10 else .034,.025)
    for t,r in [(1.74,.083),(4.31,.118)]:
        d('Iron',(x,y+.073,v),(x-r*sin(t),y+.073,v+r*cos(t)),.005,'302721',8)
    d('Iron',(x,y+.07,v),(x,y+.082,v),.011,'7f432d',10)
    for j in range(2):
        base=1.292+j*.41
        b('Wood',-125.86,-41.382,base-.017,.715,.391,.034,'7a5536')
        for i in range(7):
            binders(m,-125.86+.093*(3-i),-41.222-(i%3)*.008,base,.086,.298+.027*cos(i*2+j),['3d5551','733e33','514339','65513a'][i%4],str(1991+j),i+1,['КПП','АКТЫ','ЦЕХ','ОТК'][i%4])
    done(m)

def service():
    m=begin('Cashier15','Nina17P','Nina17Q')
    b=m.box;d=m.rod;rng=random.Random(9203)
    for i in range(4):
        z=.726+i*.447
        for j in range(6-i%2):
            x=240.077+.095*j
            rng.random()
            h=rng.uniform(.25,.36)
            b('Iron',x,-55.516,z+h*.60,.074,.009,.118,'aa905f')
            b('Iron',x,-55.510,z+h*.60,.066,.005,.111,'e7d8b7')
            for n,line in enumerate([['СМЕНА','ЧЕКИ','ТТН','УЧЕТ','ГСМ','АКТЫ'][i+j-3],str(1992-i),str(10+i*6+j)]):
                front(m,x,-55.506,z+h*.60+.034-.032*n,line,min(.056,.013*len(line)),.018,'332b28',.16)
            d('Iron',(x,-55.519,z+.073),(x,-55.516,z+.073),.008,'221f18',11)
        if i<2:
            for j in range(5):
                x=240.673+.178*j
                for off in (.015,.224,.233):revolve(m,'Iron',x,-55.641,[(.079,z+off),(.082,z+off+.003),(.079,z+off+.007)],'afa78f',16)
                b('Iron',x,-55.558,z+.147,.115,.014,.103,'e2d5a5')
                b('Iron',x,-55.55,z+.172,.116,.004,.046,'85291d' if j%2 else '2b4a57')
                front(m,x,-55.546,z+.171,'ГСМ' if j%2 else 'АВТО',.084,.022,'f0d9af')
                front(m,x,-55.546,z+.121,['М-8','М-10','М-6','М-8','М-10'][j],.082,.021)
        elif i==3:
            front(m,240.665,-55.505,z+.079,'ИНСТРУКЦИЯ',.183,.025,'f4dfa1')
        else:
            front(m,241.125,-55.475,z+.185,'ВЭФ',.098,.023,'dbbc74')
    # Retro adding register with display, keys, drawer, register tape and function pad.
    b('Iron',242.085,-53.685,1.52,.234,.014,.068,'333429')
    front(m,242.085,-53.676,1.519,'62,40',.161,.036,'c7c594')
    for z in [1.223,1.253]:b('Iron',242.084,-53.578,z,.37,.012,.007,'514535')
    for i in range(4):
        for j in range(6):
            if (i,j) in [(0,0),(0,1)]:continue
            u=241.955+.051*j
            b('Iron',u,-53.58,1.283+.040*i,.036,.027,.028,['666550','654133','989579'][j%3])
    b('Iron',242.082,-53.555,1.247,.10,.043,.009,'332820')
    # Framed shift notice and worker timetable offset from the old calendar.
    b('Wood',242.049,-56.14,1.84,.556,.036,.723,'663d28')
    b('Iron',242.049,-56.119,1.84,.519,.010,.684,'ddd0a6')
    b('Iron',242.049,-56.112,2.104,.519,.005,.118,'752d28')
    front(m,242.049,-56.108,2.103,'ГРАФИК',.368,.061,'efdeb0')
    for j,line in enumerate(['ПН - СБ','7:00 - 22:00','ВС','8:00 - 20:00']):
        front(m,242.049,-56.108,1.962-.124*j,line,.431 if j%2 else .209,.047)
    # Dated shift paperwork in the rigid space left of the cashier, inside grille.
    for i in range(3):
        x=240.572+i*.017;y=-53.939-i*.013
        b('Iron',x,y,1.219+.006*i,.226,.261,.006,['ae8653','c7b784','e3d3a9'][i])
    stamp(m,(240.606,-53.891,1.235),(-1,0,0),(0,-1,0),'ВЕДОМОСТЬ',.165,.013)
    for j in range(7):b('Iron',240.606,-53.928-.021*j,1.235,.187,.001,.001,'674f36')
    done(m)
def over(m,x,y,z,text,width,height,c='eadbb7'):
    stamp(m,(x,y,z),(1,0,0),(0,0,1),text,width,height,c,.14)
def ring(m,k,x,y,z,r,ri,depth,c,start=0,end=tau,n=18):
    # Bored forged lobes and steel tube ends. Front, inside and rear surfaces.
    def p(i,v,s):return (x+v*cos(start+(end-start)*i/n),y+s*depth*.5,z+v*sin(start+(end-start)*i/n))
    for j in range(n):
        for a,b,lo,hi in [(r,r,1,-1),(ri,ri,-1,1),(r,ri,-1,-1),(ri,r,1,1)]:
            m.quad(k,p(j,a,lo),p(j+1,a,lo),p(j+1,b,hi),p(j,b,hi),c,.28)
    if end-start<tau-.001:
        for i,s in [(0,-1),(n,1)]:m.quad(k,p(i,r,s),p(i,ri,s),p(i,ri,-s),p(i,r,-s),c,.28)
def vice(m,x,y,col,offset):
    b=m.box;d=m.rod
    # Cast circular shoe, anchor pads, lock screws and brushed jaw inserts.
    z=.946
    revolve(m,'Oxide',x,y,[(.143,z),(.15,z+.008),(.15,z+.029),(.139,z+.036),(.107,z+.036),(.092,z+.072),(.091,z+.102),(.026,z+.102)],col,26)
    for i in range(4):
        a=(i+.5)*pi*.5
        u=x+.123*cos(a);v=y+.123*sin(a)
        d('Nickel',(u,v,z+.026),(u,v,z+.041),.016,'777268',12)
        d('Iron',(u,v,z+.041),(u,v,z+.056),.012,'a4a295',6)
    d('Nickel',(x,y,z+.055),(x,y,z+.069),.10,'968f7b',24)
    rimbox(m,'Oxide',x-.025,y,z+.073,.326,.143,.122,.022,col)
    rimbox(m,'Nickel',x+.087,y,z+.098,.34,.094,.069,.009,'a79c8e')
    rimbox(m,'Iron',x-.151,y,z+.19,.117,.148,.019,.008,'8a857a')
    # Fixed and moving jaws grip an individual short bar cut to fit each opening.
    for s,xx in [(-1,x-.059),(1,x+.059+offset)]:
        rimbox(m,'Oxide',xx,y,z+.129,.107,.136,.123,.014,col)
        rimbox(m,'Oxide',xx,y,z+.211,.096,.194,.069,.011,col)
        rimbox(m,'Nickel',xx-.046*s,y,z+.246,.022,.192,.041,.002,'b5aea2')
        for side in (-1,1):
            d('Nickel',(xx,y+side*.096,z+.232),(xx,y+side*.102,z+.232),.009,'938d7b',6)
        for j in range(8):
            b('Iron',xx-.046*s,y-.086+.024*j,z+.2871,.018,.00135,.0004,'574f47')
    if offset<.035:
        b('Iron',x+.5*offset,y+.018,z+.270,offset+.004,.241,.104,'726354')
        b('Nickel',x+.5*offset,y+.018,z+.3225,offset+.004,.241,.002,'a39887')
    xx=x+.22+offset
    d('Nickel',(x+.135,y,z+.133),(xx,y,z+.133),.021,'999184',14)
    d('Oxide',(xx-.052,y,z+.133),(xx-.018,y,z+.133),.047,col,18,.035)
    d('Nickel',(xx-.016,y,z+.133),(xx+.026,y,z+.133),.031,'b4a786',14)
    d('Nickel',(xx+.006,y-.063,z+.028),(xx+.006,y+.12,z+.314),.009,'b2aba2',12)
    for u,h in [(-.063,.028),(.12,.314)]:
        d('Iron',(xx+.006,y+u,z+h-.012),(xx+.006,y+u,z+h+.012),.016,'817664',10)
    # Cast maker plate, not a featureless cube.
    b('Iron',x-.03,y-.074,z+.118,.139,.009,.058,'493f31')
    over(m,x-.03,y-.08,z+.119,'ТМ-125',.119,.024)
def spanner(m,x,y,z,L,sz):
    d=m.rod;b=m.box
    shade='b7b2a1';r=.023+.023*sz
    d('Nickel',(x,y,z-L+.015),(x,y,z-r*.63),.011+.005*sz,shade,8,.014+.005*sz)
    b('Iron',x,y-.012-.006*sz,z-.5*L,.013,.002,L*.51,'69665b')
    ring(m,'Nickel',x,y,z,r,r*.584,.017,shade,pi*.81,pi*2.19,16)
    ring(m,'Nickel',x,y,z-L,r*.84,r*.455,.016,shade)
    d('Iron',(x,y+.03,z-r*.26),(x,y-.013,z-r*.26),.005,'635237',7)
def hammer(m,x,y,z,c,variant):
    d=m.rod;b=m.box
    L=.292+.026*variant
    d('Wood',(x,y,z-L),(x,y,z+.035),.018,c,12,.013)
    d('Iron',(x,y,z-L-.004),(x,y,z-L+.008),.018,'46382e',12)
    rimbox(m,'Iron',x,y,z-.033,.072,.054,.064,.007,'555044')
    d('Nickel',(x-.026,y,z),(x-.077,y,z),.023,'827d73',12,.027)
    d('Iron',(x-.077,y,z),(x-.082,y,z),.027,'b8b2a2',12)
    if variant==1:
        d('Iron',(x+.03,y,z),(x+.089,y,z),.025,'777065',8,.012)
    else:
        d('Iron',(x+.03,y,z),(x+.08,y,z),.023,'6d6960',10,.02)
        d('Nickel',(x+.08,y,z),(x+.096,y,z),.02,'aba694',12,.009)
def pliers(m,x,y,z,c):
    d=m.rod
    for s in (-1,1):
        p=[(x+s*u,y+s*.006,z+v) for u,v in [(0,.074),(.012,.036),(.013,.015),(-.012,-.018),(-.021,-.074),(-.036,-.129),(-.033,-.156)]]
        for j in range(6):
            d('Oxide' if j>2 else 'Nickel',p[j],p[j+1],.012 if j>2 else .009,c if j>2 else '9b9787',8)
    d('Nickel',(x,y+.016,z),(x,y-.017,z),.019,'776f65',12)
    d('Iron',(x,y-.017,z),(x,y-.021,z),.009,'b5a990',10)
def saw(m,x,y,z):
    d=m.rod;b=m.box
    tube(m,'Oxide',[(x+dx,y,z+dy) for dx,dy in [(-.19,-.104),(-.19,-.016),(-.171,0),(.106,0),(.124,-.023),(.124,-.107)]],.008,'5d7269',8)
    b('Iron',x-.034,y,z-.102,.332,.004,.018,'bab7a3')
    for i in range(16):
        b('Iron',x-.168+i*.019,y,z-.112,.008,.003,.003,'988f75')
    d('Nickel',(x+.124,y,z-.103),(x+.16,y,z-.103),.006,'b0a38b')
    d('Wood',(x+.151,y,z-.104),(x+.236,y,z-.172),.016,'8c4429',12,.025)
    d('Iron',(x-.208,y,z-.102),(x-.182,y,z-.102),.009,'a89d84',6)
def screwdriver(m,x,y,z,L,col,file=False):
    d=m.rod;b=m.box
    d('Wood',(x,y,z-L),(x,y,z-L+.086),.016,col,10,.014)
    d('Nickel',(x,y,z-L+.081),(x,y,z-L+.097),.014,'bfaa73',12,.009)
    if file:
        b('Iron',x,y,z-L*.5+.047,.028,.011,L-.087,'817866')
        for j in range(15):b('Iron',x,y-.006,z-.015-(L-.112)*j/15,.026,.001,.0019,'b7aa8a')
    else:
        d('Nickel',(x,y,z-L+.095),(x,y,z),.005,'b2b1aa',8)
        b('Iron',x,y,z-.004,.013,.003,.018,'716a58')
def caliper(m,x,y,z):
    b=m.box;d=m.rod
    b('Nickel',x,y,z-.125,.023,.009,.334,'c3bcaf')
    for j in range(22):
        b('Iron',x-.005,y-.005,z-.054-.010*j,.012 if j%5==0 else .007,.002,.001,'4c4842')
    for j in range(2):
        v=z+.021-j*.063
        b('Nickel',x+.015,y,v,.11,.013,.016,'c0bdb4')
        b('Nickel',x+.048,y,v+(.006 if not j else -.006),.033,.013,.017,'afa578')
    b('Iron',x,y,z-.041,.051,.015,.037,'7d796e')
    d('Nickel',(x-.025,y,z-.042),(x-.025,y-.013,z-.042),.012,'c3bca4',10)

def oilcan(m,x,y,h,c):
    z=.946;d=m.rod
    revolve(m,'Oxide',x,y,[(.006,z),(.054,z),(.062,z+.008),(.057,z+.08),(.038,z+.102),(.021,z+.105)],c,16)
    d('Iron',(x,y,z+.105),(x,y,z+.123),.021,'392e23',12)
    d('Nickel',(x,y,z+.123),(x+.13,y,z+h),.009,'c2ac7a',10,.003)
    tube(m,'Oxide',[(x-.029,y,z+.10),(x-.092,y,z+.13),(x-.096,y,z+.047),(x-.054,y,z+.041)],.006,c,7)
    d('Iron',(x,y,z+.12),(x-.097,y,z+.151),.005,'8f8170',6)
def bench(m,cx,j):
    b=m.box;d=m.rod;y=-13.924;frontY=y+.465
    green=['365c51','374d54','564938'][j]
    # Sheet backboards retain their old painted frames. Rivet heads and mounting rails sit in front.
    b('Iron',cx,frontY,1.451,2.911,.011,.833,['4f574b','494942','605442'][j])
    for s in (-1,1):
        for h in (1.076,1.828):
            d('Nickel',(cx+1.419*s,frontY,h),(cx+1.419*s,frontY-.012,h),.009,'a79c8c',8)
    for h in (1.193,1.7):
        b('Iron',cx,y+.45,h,2.792,.014,.026,'918474')
        for q in range(32):
            d('Iron',(cx-1.355+q*.0875,y+.443,h),(cx-1.355+q*.0875,y+.441,h),.005,'2c3029',6)
    b('Iron',cx,frontY-.029,1.958,.897,.011,.126,'343731')
    over(m,cx,frontY-.036,1.957,['СБОРКА   1','СЛЕСАРЬ   2','РЕМОНТ   3'][j],.688,.061)
    # Different tools, lengths, number and distribution by operation.
    racks=[
      [(-1.27,'hammer'),(-1.00,'pliers'),(-.80,'pliers'),(-.57,'file'),(-.39,'driver'),(-.23,'driver'),(.19,'saw'),(.59,'wrench'),(.77,'wrench'),(.929,'wrench'),(1.079,'wrench'),(1.237,'wrench')],
      [(-1.23,'wrench'),(-1.055,'wrench'),(-.84,'caliper'),(-.59,'hammer'),(-.31,'hammer'),(-.04,'file'),(.149,'file'),(.328,'file'),(.52,'driver'),(.693,'driver'),(.871,'driver'),(1.064,'pliers'),(1.25,'pliers')],
      [(-1.12,'saw'),(-.742,'pliers'),(-.541,'driver'),(-.38,'driver'),(-.19,'wrench'),(.021,'wrench'),(.213,'wrench'),(.382,'pliers'),(.57,'file'),(.789,'hammer'),(1.047,'caliper'),(1.269,'wrench')]]
    for i,(dx,kind) in enumerate(racks[j]):
        x=cx+dx;v=y+.402;z=1.727+.021*cos(i*1.52+j)
        color=['783025','aa7244','87532b','703221','4b553e','87512e'][int(i+2*j)%6]
        L=.254+.024*((i+3*j)%5)
        if kind=='wrench':spanner(m,x,v,z,L,(i%6)/6)
        elif kind=='pliers':pliers(m,x,v,z-.039,color)
        elif kind=='saw':saw(m,x,v,z+.011)
        elif kind=='caliper':caliper(m,x,v,z)
        elif kind=='hammer':hammer(m,x,v,z,color,i%2)
        else:screwdriver(m,x,v,z,L,color,kind=='file')
        span={'wrench':.018,'pliers':.019,'saw':.112,'caliper':.016,'hammer':.027,'driver':.009,'file':.016}[kind]
        for s in (-1,1):
            u=x+s*span
            q=z-{'hammer':.036,'pliers':.065,'saw':.0}.get(kind,.057)
            d('Iron',(u,y+.47,q),(u,y+.371,q),.004,'856c44',7)
            d('Nickel',(u,y+.371,q),(u,y+.371,q+.019),.004,'a08b6e',7)
    xl=cx+[-.92,.887,-.847][j]
    vice(m,xl,y-.231,green,[.023,.047,.015][j])
    # Each bench has a unique job and tool grouping, plus small removable drawers and a dimensioned part.
    sign=-1 if j==1 else 1
    x=cx+.807*sign
    if j<2:
        # Socket set in an open, hinged steel case. Each hole is open and each socket stepped.
        rimbox(m,'Oxide',x,y+.074,.947,.491,.254,.067,.017,green)
        rimbox(m,'Iron',x,y+.074,1.013,.456,.222,.006,.008,'292a22')
        rimbox(m,'Oxide',x,y+.204,.991,.496,.022,.224,.006,green)
        b('Iron',x,y+.192,1.11,.463,.005,.178,'4a473b')
        over(m,x,y+.188,1.144,'НАБОР   1' if j==0 else 'НАБОР   2',.291,.038)
        over(m,x,y+.188,1.071,'8 - 24',.17,.029,'c0b49a')
        for a in range(6):
            for r in range(2):
                u=x-.176+a*.071;v=y+.021+.101*r
                rad=.018+.0022*a
                z=1.054+r*.026
                revolve(m,'Nickel',u,v,[(rad,1.016),(rad,z-.016),(rad*.89,z-.011),(rad,z-.009),(rad,z),(rad*.69,z),(rad*.69,z-.017)],'ada89a',12)
                d('Iron',(u,v,z-.019),(u,v,z-.016),rad*.7,'38352f',10)
        oilcan(m,cx+sign*1.17,y-.17,.246,'a4452c')
    else:
        # Individually turned and drilled stock.
        for a in range(4):
            u=cx+.463+a*.201
            z=1.12+.043*cos(1.7*a);r=.068+.008*(a%3)
            revolve(m,'Nickel',u,y+.047,[(r,.947),(r,.977),(r*.64,.981),(r*.64,z-.034),(r*.98,z-.03),(r*.98,z-.005),(r*.86,z),(r*.49,z),(r*.49,z-.05)],'a09480',20)
            d('Iron',(u,y+.047,z-.053),(u,y+.047,z-.046),r*.5,'36322a',14)
        oilcan(m,cx+.144,y+.104,.296,'4d7162')
    # Shop sketch on the top and the pencil on top of it. Measurements are in millimetres.
    u=cx+.115*sign
    b('Iron',u,y-.277,.9472,.311,.207,.0016,'c8ba91')
    for s in [-1,1]:
        b('Iron',u+s*.141,y-.277,.9485,.0017,.18,.0005,'433d34')
        b('Iron',u,y-.277+s*.089,.9485,.282,.0017,.0005,'433d34')
        for t in [-1,1]:
            b('Iron',u-.039+s*.051,y-.277+t*.038,.949,.056,.0018,.0006,'433d34')
            b('Iron',u-.039+s*.079,y-.277,.949,.0018,.076,.0006,'433d34')
        b('Iron',u-.039+s*.024,y-.277,.949,.0018,.113,.0006,'433d34')
        b('Iron',u-.039,y-.277+s*.056,.949,.05,.0018,.0006,'433d34')
    stamp(m,(u+.086,y-.298,.9492),(1,0,0),(0,1,0),str(125+5*j),.057,.022)
    d('Wood',(u+.016,y-.315,.954),(u+.143,y-.188,.954),.004,'934927',6)
    d('Wood',(u+.143,y-.188,.954),(u+.151,y-.18,.954),.004,'ceb378',6,.0005)
    for i in range(4):
        u=cx+sign*(.552+i*.094);v=y-.331+.029*sin(i+j)
        r=.028+.004*sin(i)
        revolve(m,'Nickel',u,v,[(r,.947),(r,.968),(r*.88,.972),(r*.49,.972),(r*.49,.947)],'aea187',6)
    # Folded metal drawer labels.
    for s in (-1,1):
        x=cx+1.005*s
        for n in range(3):
            h=.314+n*.187
            b('Iron',x+.19,y-.523,h,.147,.014,.061,'342e25')
            over(m,x+.19,y-.531,h,str(10*(j+1)+n+(3 if s>0 else 0)),.068,.033)
def workshop():
    m=begin('WorkshopDressing15','WorkshopDressing15','WorkshopDressing17Q')
    for i,cx in enumerate(benches):bench(m,cx,i)
    done(m)
def main():
    workshop();office();service()
    (here/'assets.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False)+'\n','utf8')
if __name__=='__main__':main()
