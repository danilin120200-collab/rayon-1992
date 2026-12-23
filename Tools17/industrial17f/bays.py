"""Each bay shares the old lintel, lock, numbering and roof collision. Front is +Y."""
def wheel(m,x,y,z):
    # Recessed beads, shoulder ridge and discontinuous tread on stacked spare tyres.
    for rad,h,th in [(.236,0,.074),(.237,.053,.031),(.237,-.053,.031)]:
        ring(m,(x,y,z+h),X,Y,rad,rad,th,'2c2924','Sole',28,8)
    for i in range(24):
        a=tau*i/24
        m.box('Sole',x+.31*cos(a),y+.31*sin(a),z,.016,.06,.122,'2b2b26',1.,a)
    for s in (-1,1):
        ring(m,(x,y,z+.08*s),X,Y,.235,.235,.005,'4d463e','Sole',26,5)
def can(m,x,y,z,c):
    soft(m,P,x,y,z+.191,.328,.157,.381,c,.034)
    soft(m,P,x,y,z+.022,.341,.166,.036,'615341',.01)
    soft(m,P,x,y,z+.376,.292,.133,.079,c,.03)
    for u in (-.039,0,.039):
        pipe(m,P,[(x-.051,y+u,z+.41),(x-.03,y+u,z+.461),(x+.103,y+u,z+.461),(x+.131,y+u,z+.396)],.012,c)
    m.rod('Iron',(x-.108,y,z+.406),(x-.113,y,z+.443),.032,'4c4539',10)
    for i in (-1,1):m.rod(P,(x-i*.108,y+.078,z+.103),(x+i*.108,y+.078,z+.293),.009,c)
def plants(m,x,y,z):
    for j in range(38):
        xx=x+r.uniform(-.17,.17); yy=y+r.uniform(-.074,.074)
        a=r.uniform(0,tau); l=r.uniform(.064,.239)
        dx=.004*cos(a);dy=.004*sin(a)
        pts=[(xx-dx,yy-dy,z),(xx+dx,yy+dy,z),(xx+dx+dy*21,yy+dy-dx*21,z+l*.6),(xx+dy*19,yy-dx*19,z+l*.6),(xx+dy*37,yy-dx*37,z+l)]
        c=r.choice(['7c743e','595724','787334','414921','948654'])
        for ff in [(0,1,2),(2,3,0),(3,2,4)]:
            p,q,t=[pts[j] for j in ff]
            n=unit(cross(vec(q,p),vec(t,p)))
            for f in [1,-1]:m.add('Sole',[p,q,t],tuple(f*i for i in n),[(0,1),(1,1),(.5,0)],c,[0,1,2] if f==1 else [0,2,1])
def bays():
    for i,c in enumerate(('506563','825344','526778','49574b','887355','797769')):
        m=Mesh('Coop92F'+str(i));b=m.box;d=m.rod
        # The folded inner door panels sit between the old cross bars, never over the number plate.
        for s in (-1,1):
            for j in range(5):
                x=s*(.466+j*.28)
                for k in (0,1):
                    if k and ((j in (1,2,3) and s<0 and i!=3) or (s>0 and j in (2,3))):continue
                    tint=c if r.uniform(0,1)<.86 else ['735749','465754','674636'][i%3]
                    lo,hi=(.233,1.178) if k==0 else (1.281,2.214)
                    if i==3:hi=min(hi,2.218)
                    outline=[(x-.121,-30.124),(x-.099,-30.107),(x+.099,-30.107),(x+.121,-30.124)]
                    for (a,y),(q,v) in zip(outline,outline[1:]):
                        m.quad(P,(q,v,lo),(a,y,lo),(a,y,hi),(q,v,hi),tint,uv=[(q,1-lo*.73),(a,1-lo*.73),(a,1-hi*.73),(q,1-hi*.73)])
                    for z in (lo,hi):
                        b(P,x,-30.117,z,.242,.021,.022,tint,.58)
            for z in (.394,2.153):
                d('Iron',(s*1.624,-30.104,z+.079),(s*1.624,-30.104,z+.105),.037,'594432',10)
                for j in range(4):
                    x=s*(1.448+j*.043)
                    d('Oxide',(x,-30.095,z-.046),(x+s*.031,-30.095,z-.046),.006,'97846f',6)
            # Oxidised foot kicks with rivets. Staggered replacement plates in bays 1 and 5.
            h=.123 if (i+s)%3 else .159
            b(P,s*.822,-30.095,h*.5+.013,1.548,.067,h,'776558',.71)
            for j in range(5):
                x=s*(.144+j*.347)
                d('Nickel',(x,-30.063,h*.64),(x,-30.057,h*.64),.011,ZINC,6)
            # Masonry between bays. Real staggered joints with two contrasting brick runs.
            if i in (0,1,3,4):
                x=s*1.812
                b('Oxide',x,-30.141,1.367,.112,.156,2.67,'978571',.42)
                for j in range(29):
                    z=.067+j*.092
                    b(P,x,-30.075+r.uniform(-.004,.003),z,.109,.068,.084,r.choice(('a65e42','864533','9d553e','734132','8f543e')),.61)
            else:
                b(P,s*1.815,-30.111,1.362,.116,.127,2.675,c,1.09)
                for z in (.219,1.438,2.525): d('Nickel',(s*1.809,-30.05,z),(s*1.809,-30.037,z),.015,ZINC,6)
        # Forged lock covers, tarnished escutcheon and spring shackle.
        soft(m,P,0,-29.988,.895,.114,.091,.119,'73593b' if i%2 else '625a47',.013)
        d('Nickel',(0,-29.948,.891),(0,-29.936,.891),.027,'b29362',18)
        d('Iron',(0,-29.936,.891),(0,-29.934,.891),.008,'33271f',11)
        b('Iron',0,-29.932,.882,.007,.004,.015,'33271f')
        for s in (-1,1):
            d('Nickel',(.039*s,-29.947,.933),(.039*s,-29.937,.933),.006,'b4a07e',6)
            d('Nickel',(.177*s,-30.013,.959),(.177*s,-30.005,.959),.014,'88765f',6)
            d('Nickel',(.17*s,-30.045,1.087),(.17*s,-30.045,1.187),.025,'977852',14)
            for q in range(4):
                z=1.109+.019*q
                d('Iron',(.17*s,-30.045,z),(.17*s,-30.045,z+.004),.026,'5e4734',12)
        pipe(m,'Nickel',[(.037*cos(n*pi/10),-29.986,.943+.082*sin(n*pi/10)) for n in range(11)],.009,'9b8366',7)
        if i!=3:
            for j in range(2):
                n=14 if not j else 15
                for a in range(n):
                    x=(a-.5*(n-1))*3.343/n
                    b(P,x,-30.164,2.532+j*.114,3.343/n-.009,.09,.102,r.choice(('9e5e45','754333','8e5647','704332')) if i%2 else r.choice(('998570','998b78','b7a481')),.94)
        # Exposed porcelain conductors linked to each junction box, bowed cable spans.
        for x in (-1.71,1.71):
            soft(m,P,x,-30.03,2.42,.111,.11,.155,'56594e')
            d('Nickel',(x,-30.02,2.458),(x,-29.964,2.458),.018,'b7aa8d',10)
        if i!=3:m.curve('Iron',(-1.71,-29.963,2.458),(1.71,-29.963,2.458),.09,.007,'302b25',12)
        if i!=5:m.curve('Iron',(1.71,-29.963,2.458),(2.035,-29.963,2.458),.043,.007,DARK,5)
        if i in [0,2,4]:
            x=1.725
            soft(m,P,x,-30.014,1.652,.192,.117,.274,'5b6b61')
            d(P,(x,-30.003,1.78),(x,-30.003,2.39),.015,'626851')
            soft(m,'Iron',x,-29.951,1.681,.122,.014,.078,DARK,.006)
            for j in range(3):b('Nickel',x,-29.951,1.541+j*.021,.1,.015,.007,ZINC)
        # Folded eaves, lap joints and rain caps. Keep roof tops within step tolerance.
        for j in range(8):
            x=-1.829+j*.458
            b(P,x,-32.74,2.889,.034,5.576,.019,'635c50',1.73)
        if i in (0,2,5):
            for z,rad in [(2.921,.171),(3.119,.122),(3.392,.119)]:
                d(P,(1.23,-33.5,z),(1.23,-33.5,z+.045),rad,'835436',14)
            for s in (-1,1):
                d('Iron',(1.23+s*.14,-33.5,3.47),(1.23+s*.14,-33.5,3.54),.009,ZINC,6)
        # Rear service access, welded diagonal, patched standing-seam corrugated siding.
        for j in range(15):
            x=-1.809+j*.24
            if i%2:
                for a,h in [(0,-35.406),(.208,-35.406),(.218,-35.431),(.231,-35.431)]:
                    a1,v={0:(.208,-35.406),.208:(.218,-35.431),.218:(.231,-35.431),.231:(.24,-35.406)}[a]
                    m.quad(P,(x+a,h,.119),(x+a1,v,.119),(x+a1,v,2.667),(x+a,h,2.667),c,uv=[(x+a,1.8),(x+a1,1.8),(x+a1,0),(x+a,0)])
        if not i%2:
            b(P,.67,-35.416,1.041,.924,.073,2.062,c,1.21)
            for s in (-1,1):b('Iron',.67+.476*s,-35.428,1.041,.044,.081,2.088,'5e4d3e')
            d(P,(.222,-35.456,.242),(1.113,-35.456,1.895),.023,c,6)
            soft(m,'Iron',.331,-35.483,1.08,.099,.063,.17,'54473d')
            d('Nickel',(.327,-35.524,1.104),(.459,-35.524,1.104),.016,ZINC)
        for side in (-1,1):plants(m,1.741,-30.006 if side>0 else -35.574,.008)
        if i in [0,4]:
            y=-29.684 if i==0 else -35.799
            for j in range(2+i//4):wheel(m,1.79+.037*j,y,.102+.173*j)
            can(m,1.23,y,.027,'776749' if not i else '713222')
        finish(m,x=-9.52+i*3.745,limit=4300)
bays()
