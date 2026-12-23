"""Training hall. Never weld to the two animated rope spans or affect steps/collision."""
def mitt(m,x,y,z,c):
    # Focus pad on its side. Layered leather, contrast piping, hand loop and sewn impact target.
    soft(m,R,x,y,z+.046,.181,.254,.092,c,.04)
    ring(m,(x,y,z+.089),X,Y,.052,.059,.004,'dfce98',R,18,5)
    ring(m,(x,y,z+.047),X,Y,.093,.132,.004,'dfce98',R,20,5)
    for s in (-1,1):
        m.rod(R,(x+s*.083,y-.084,z+.036),(x+s*.083,y+.081,z+.036),.013,'5f3b2b',8)
def rolls(m,x,y,z):
    for i,c in enumerate(('dbc6ac','aba79a','984b37')):
        xx=x+.083*i
        m.rod('Linen',(xx,y-.04,z+.039),(xx,y+.04,z+.039),.038,c,16)
        m.rod('Sole',(xx,y-.041,z+.039),(xx,y-.043,z+.039),.011,'382b26',10)
        ring(m,(xx,y-.041,z+.039),X,Z,.024,.024,.002,'9e8d77','Linen',17,4)
def ringfinish():
    m=Mesh('Corner17F');b=m.box;d=m.rod
    # Quilted knee protectors on all corners with laced ties. Keep adjusters visible.
    for sx in (-1,1):
        for sy in (-1,1):
            x=sx*3.363;y=sy*3.363
            c=('933632' if sx>0 else '375075') if sx!=sy else 'bbb198'
            d(R,(x,y,.747),(x,y,1.053),.114,c,20,.102)
            for z in (.758,.811,1.046):
                ring(m,(x,y,z),X,Y,.112 if z<.9 else .102,.112 if z<.9 else .102,.006,'cfbea0','Linen',18,5)
            for h in (1.102,1.406,1.71,2.014):
                # thread bushings where the eye meets the existing steel link
                d('Nickel',(x-sx*.241,y-sy*.241,h),(x-sx*.268,y-sy*.268,h),.037,'a7a48a',6)
                d('Nickel',(x-sx*.075,y-sy*.075,h),(x-sx*.091,y-sy*.091,h),.041,'ad9b7a',6)
            for j in range(6):
                a=tau*j/6
                d('Nickel',(x+.05*sin(a),y+.05*cos(a),2.101),(x+.05*sin(a),y+.05*cos(a),2.108),.007,'927753',6)
    # Canvas hook cord under the skirt and folded replacements at each split.
    for side in range(4):
        a=side*pi*.5;e=(cos(a),sin(a));n=(sin(a),-cos(a))
        def at(u,v,z):return e[0]*u+n[0]*v,e[1]*u+n[1]*v,z
        for sign in (-1,1):
            u=3.485*sign
            b(R,*at(u,3.669,.352),.114,.016,.571,'803931' if sign>0 else '394960',.53,a)
            for j in range(7):
                z=.097+j*.083
                d('Nickel',at(u,3.669,z),at(u,3.684,z),.013,'aa8d63',9)
                if j<6:
                    p=at(u+.035*sign*(-1)**j,3.686,z+.04)
                    pipe(m,'Cloth',[at(u,3.683,z),p,at(u,3.683,z+.083)],.006,'e2d4b8',5)
        for j in range(12):
            u=(j-5.5)*.536
            if abs(u)<.66 and side%2==0:continue
            for sign in (-1,1):
                d('Cloth',at(u+.21*sign,3.681,.098),at(u,3.636,.017),.006,'b0a182',5)
            d('Nickel',at(u,3.62,.029),at(u,3.663,.029),.014,'74664d',7)
        if side%2==0:
            for j in range(4):
                z=(j+1)*.175
                dist=4.48-j*.24
                for k in range(4):
                    b('Sole',*at(0,dist-.057+.025*k,z+.003),.856,.021,.005,'4d4b42',.86,a)
        else:
            # Grip tape follows only the stationary transverse spans.
            for level in range(4):
                for sign in (-1,1):
                    for j in range(4):
                        s=sign*(.762+j*.034)
                        def rope(u):return at(u,3.,1.08+level*.30+(.022+.004*level)*(u/3.035)**2)
                        d(R,rope(s),rope(s+.0345*sign),.025+.0006*j,'854a3d' if level in [0,3] else 'd8cbb1',12)
    finish(m,x=124.,y=-16.,limit=3200)
def wall():
    m=Mesh('Trainer17F');b=m.box;d=m.rod
    # Independent boards beside the mirror, plus a low continuous oak rail and actual pane retainers.
    for x in (121.,123.,125.,127.,129.):
        b('Wood',x,-7.415,1.024,1.995,.115,.063,'865234',1.31)
        b('Iron',x,-7.467,1.043,1.99,.018,.009,'998064')
        for s in (-1,1):
            u=x+s*.937
            for z in (1.121,2.529):
                d('Nickel',(u,-7.431,z),(u,-7.444,z),.013,'988567',7)
        for z in (1.071,2.601):
            b('Iron',x,-7.423,z,1.952,.032,.016,'94836a')
    # Stitched wall pads behind the low benches to keep gear off the flaking plaster.
    for cx in (122.144,126.722):
        for j in range(6):
            x=cx+(j-2.5)*.589
            soft(m,R,x,-7.355,.677,.58,.161,.604,'314942' if j%2==0 else '324b45',.029)
            for z in (.428,.928):
                b('Linen',x,-7.438,z,.524,.008,.005,'958974')
                for s in (-1,1):
                    d('Iron',(x+s*.199,-7.429,z),(x+s*.199,-7.448,z),.011,'a18258',8)
    for i,c in enumerate(('592f27','86322d')):mitt(m,125.358+.202*i,-8.384,.471,c)
    rolls(m,123.469,-8.39,.471)
    # Rolled wraps and a chalk basin on the table portion clear of the fighters.
    x=121.55;y=-8.392;z=.471
    d(P,(x,y,z),(x,y,z+.119),.095,'6f746a',24,.134)
    d('Linen',(x,y,z+.113),(x,y,z+.126),.121,'ddd7bc',22)
    ring(m,(x,y,z+.124),X,Y,.131,.131,.006,'b8b2a1','Nickel',21,5)
    for j in range(4):b('Linen',x+r.uniform(-.041,.051),y+r.uniform(-.066,.062),z+.135,.039,.037,.021,'ede7d4',.4,j*.42)
    # Readable coloured training bands on a dedicated wooden rack left of the mirrors.
    for x in (119.528,130.44):
        soft(m,'Wood',x,-7.345,1.983,.733,.119,.162,'a87846',.013)
        for j in range(3):
            u=x+(j-1)*.218
            d('Nickel',(u,-7.41,1.974),(u,-7.628,1.974),.014,'a88a5b',8)
            d('Wood',(u,-7.603,1.974),(u,-7.631,1.974),.029,'835531',10)
            col=['853622','bd9453','35494e'][j]
            for i in range(2):
                ring(m,(u,-7.471-.048*i,1.489-.039*j),X,Z,.079,.501+.038*j,.011,col,R,23,5)
            for s in (-1,1):
                d('Wood',(u+.079*s,-7.507,1.348),(u+.079*s,-7.507,1.506),.022,'99784f',11)
    finish(m,limit=2600)
def baths():
    m=Mesh('Hydro17F');b=m.box;d=m.rod
    # Slatted raised duckboards, foot contact kept below step tolerance.
    for j in range(4):
        y=-18.955+j*1.614
        for i in range(7):b('Wood',144.252+i*.114,y,.039,.1,1.177,.027,'95734f' if i%2 else 'b28b60',.912)
        for s in (-1,1):
            b('Wood',144.594,y+.42*s,.019,.78,.067,.022,'504233')
        for u in (144.272,144.934):
            for v in (y-.426,y+.426):d('Nickel',(u,v,.05),(u,v,.056),.007,'968371',6)
        # Exposed copper mixing elbows with drain unions.
        for s in (-1,1):
            for z in (1.278,1.907,2.312):
                d('Nickel',(146.607,y+.187*s,z),(146.607,y+.187*s,z+.036),.032,'857f64',8)
                b('Iron',146.64,y+.187*s,z+.018,.062,.105,.021,'8f7561')
    for j in [0,2]:
        y=-18.712+j*1.214
        soft(m,P,137.368,y+.227,1.321,.089,.161,.034,'ab886b')
        # Small glass with a comb in one cubicle. Tooth powder tins in another.
        if j==0:
            d('Iron',(137.361,y-.176,1.301),(137.361,y-.176,1.397),.044,'96abb1',14,.049)
            d('Sole',(137.361,y-.176,1.397),(137.361,y-.176,1.399),.042,'4f6467',13)
            for n in range(2):d(P,(137.361,y-.179,1.391),(137.382,y-.217+.086*n,1.509),.009,['42402f','46606a'][n],7)
        else:
            for n in range(2):
                z=1.301+.041*n
                d(P,(137.376,y-.233,z),(137.376,y-.233,z+.036),.054,'baad8b',16)
                d(P,(137.376,y-.233,z+.033),(137.376,y-.233,z+.041),.056,'664d4b',16)
    # Hummock of folded towels and a drawstring laundry sack, above locker tops.
    for i in (0,3,7,12,16):
        for n in range(2+i%2):
            soft(m,'Linen',144.889-i*.422,-28.342,2.017+n*.071,.327,.357,.073,['887562','aca485','666859'][n],.02)
    # Vented glass thermometer wired over the linden lining. Steam-room lamp guards extended.
    x=141.695;y=-7.415
    soft(m,'Wood',x,y,2.061,.274,.087,.556,'b08258',.023)
    b('Linen',x,y-.048,2.061,.136,.013,.454,'d2c49b')
    d('Iron',(x,y-.059,1.889),(x,y-.059,2.113),.009,'97361e',7)
    for i in range(21):b('Iron',x+.033,y-.059,1.903+.017*i,.051 if i%5==0 else .024,.009,.005,'494332')
    for x in (138.503,142.962,145.769):
        for z in [2.171,2.361]:
            b('Wood',x,-7.817,z,.529,.022,.029,'985d38',.717)
            for s in (-1,1):
                d('Nickel',(x+.205*s,-7.819,z),(x+.205*s,-7.835,z),.009,'9b784b',6)
    finish(m,limit=2200)
ringfinish()
wall()
baths()
