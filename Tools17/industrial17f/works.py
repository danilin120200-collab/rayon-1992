"""Vektor, staged service upgrades to the existing lathe, drill and milling stations."""
def dial(m,x,y,z,rad=.08,hand=.2):
    # Glycerine pressure gauge with inset enamel dial and red-line marks.
    d=m.rod
    def at(x,a,v):return (x,y+rad*v*sin(a),z+rad*v*cos(a))
    d(P,(x-.058,y,z),(x,y,z),rad,'283131',24)
    d('Nickel',(x,y,z),(x+.006,y,z),rad*.97,'989280',24)
    d('Iron',(x+.006,y,z),(x+.008,y,z),rad*.85,'e3dbb9',24)
    for i in range(21):
        a=(i-10)*.228
        d('Iron',at(x+.009,a,.54 if i%5==0 else .645),at(x+.009,a,.795),rad*.018,DARK if i<17 else 'a23223',4,cap=False)
    d('Iron',at(x+.011,hand,-.22),at(x+.011,hand,.74),rad*.032,'7d211a',6)
    d('Nickel',(x+.008,y,z),(x+.016,y,z),rad*.084,'655a49',9)
def lathe(m):
    # Indexed speed selectors registered to the six existing controls. The levers still move freely.
    b=m.box;d=m.rod
    for j in range(3):
        for k in range(2):
            y=-1.626+j*.322;z=1.141+k*.224
            ring(m,(.548,y,z),Y,Z,.086,.086,.005,'4d534b','Iron',24,5)
            for i in range(7):
                a=(i-3)*.65
                d('Iron',(.544,y+.078*sin(a),z+.078*cos(a)),(.544,y+.097*sin(a),z+.097*cos(a)),.004,'312b23' if i!=6 else 'a33224',4)
    # Free-standing coolant filter on the rear casting, hard line with flared unions.
    y=-.371
    pipe(m,'Nickel',[(-.53,y,.651),(-.643,y,.651),(-.643,y,1.69),(-.535,y,1.77),(-.197,y,1.77)],.019,'9e8558')
    for z in [1.01,1.341]:
        b('Iron',-.59,y,z,.174,.059,.038,'675942')
    d('Iron',(-.393,y,1.667),(-.393,y,1.872),.061,'525f4a',14)
    d('Nickel',(-.393,y,1.815),(-.393,y,1.837),.071,BRASS,8)
    d('Nickel',(-.391,y,1.862),(-.391,y,1.972),.024,BRASS,10)
    dial(m,-.334,y,2.035,.112,.73)
    pts=[(-.223,y,1.772),(-.158,y+.056,1.723),(-.126,y+.127,1.604),(-.064,y+.19,1.497)]
    pipe(m,'Iron',pts,.017,'354547')
    for p,q in zip(pts,pts[1:]):
        for n in range(4):
            def pos(i):return tuple(p[a]+(q[a]-p[a])*i*.25 for a in range(3))
            d(P,pos(n),pos(n+.73),.023,'465466',8,.016)
    d('Nickel',pts[-1],(-.024,y+.215,1.443),.02,'af6c31',9,.009)
    # Oiler can and graduated sight glass on the service side.
    x=.568;y=1.58
    soft(m,P,x,y,.59,.056,.104,.321,'39483b')
    b('Iron',x+.051,y,.59,.026,.067,.256,'a3773d')
    for i in range(6):b('Nickel',x+.07,y-.018,.497+.038*i,.012,.032,.006,'bdb287')
def mill(m,is_mill):
    d=m.rod;b=m.box
    shade='446254' if is_mill else '496767'
    y=-.588
    # Electrical cut-out, corrugated loom, local inspection manometer.
    soft(m,P,-.438,y,.963,.287,.293,.407,shade,.023)
    soft(m,P,-.283,y,.963,.036,.275,.397,'768174')
    for s in (-1,1):
        for t in (-1,1):
            d('Nickel',(-.273,y+t*.103,.963+s*.162),(-.25,y+t*.103,.963+s*.162),.012,BRASS,6)
    dial(m,-.218,y,1.018,.097,-.76 if is_mill else .47)
    for s in (-1,1):
        d('Iron',(-.27,y+.047*s,.846),(-.234,y+.047*s,.846),.031,'353a2d',12)
        d('Iron',(-.234,y+.047*s,.846),(-.222,y+.047*s,.846),.023,'7caa6d' if s>0 else RED,12)
        pipe(m,'Iron',[(-.451+.073*s,y,.792),(-.451+.073*s,y-.083,.654),(-.451+.073*s,y-.083,.214)],.015,DARK)
        d('Nickel',(-.451+.073*s,y,.738),(-.451+.073*s,y,.788),.025,BRASS,6)
    if not is_mill:
        soft(m,P,.169,-.239,1.916,.691,.033,.315,'668374')
        for x in [-.129,.455]:
            for z in (1.806,2.024): d('Nickel',(x,-.252,z),(x,-.267,z),.014,ZINC,6)
        for i in range(10):b('Iron',-.071+.049*i,-.263,1.921,.022,.024,.141,'3d443b')
        for z in (1.799,2.043):
            for y in (-.148,.148):d('Nickel',(.575,y,z),(.595,y,z),.016,ZINC,6)
        # Ribbed pulley-cover plate.
        d('Iron',(.571,0,1.919),(.596,0,1.919),.129,'405453',24)
        dial(m,.607,0,1.919,.105,.27)
    # Heavy insulating lead to overhead bus distribution.
    m.curve('Iron',(-.482,.343,1.855),(-1.026,.682,2.893),.454,.021,'30322d')
def motors():
    m=Mesh('Selector17F')
    lathe(m)
    pts=[(-147.18,-34.96,0),(-147.18,-29.65,0),(-147.18,-24.39,0),(-147.18,-18.96,0),(-141.78,-23.68,180),(-141.78,-18.62,180)]
    for i,(x,y,yaw) in enumerate(pts):
        (finish if not i else point)(m,'Tools17FL'+str(i),x,y,.026,1700,yaw)
    for i in range(2):
        m=Mesh('Control17F'+str(i));mill(m,i)
        for j in (i,i+2):
            (finish if j==i else point)(m,'Tools17FM'+str(j),-155.35,[-34.96,-29.65,-24.39,-18.96][j],.026,2150)
def air():
    # Axial extractors coupled to the machine row. Stationary safety cage separate from the rotor.
    m=Mesh('Extract17F');b=m.box;d=m.rod
    soft(m,P,-.184,0,0,.224,.881,.881,'536659',.039)
    d('Iron',(-.085,0,0),(-.064,0,0),.391,'1f241e',32)
    for s in (-1,1):
        for q in (-1,1):d('Nickel',(-.093,.372*s,q*.372),(-.046,.372*s,q*.372),.032,'ada185',6)
        d('Iron',(-.249,s*.347,.393),(-.249,s*.347,2.926),.019,'615849',8)
        d('Iron',(-.155,s*.441,0),(-.155,s*.522,0),.021,ZINC)
        d('Iron',(-.155,s*.517,-.201),(-.155,s*.517,.216),.024,'626254')
    for rad in (.093,.178,.252,.324,.389):
        ring(m,(.068,0,0),Y,Z,rad,rad,.005 if rad<.35 else .017,'887b67','Nickel',24,5)
    for i in range(9):
        a=tau*i/9
        d('Iron',(.068,0,0),(.068,.389*sin(a),.389*cos(a)),.005,'aba590',6,cap=False)
    d('Iron',(.065,0,0),(.089,0,0),.09,'655a43',18)
    rotor=Mesh('Blade17F')
    rotor.rod(A,(-.041,0,0),(.041,0,0),.083,BRASS,16)
    for i in range(5):
        a=tau*i/5
        def at(v,t):
            angle=a+.22*v+(t-.5)*(.57-.12*v)
            rad=.061+.286*v-.033*abs(t-.5)**2
            return (.036*(t-.5)*(.9+v),rad*sin(angle),rad*cos(angle))
        for j in range(4):
            for n in range(4):
                p,q,t,z=[at(jj/4,nn/4) for jj,nn in [(j,n),(j+1,n),(j+1,n+1),(j,n+1)]]
                rotor.quad(A,p,z,t,q,'aec4af' if i>0 else 'bea260')
    # UV0 carries offsets in centimetres for the WPO rotor. Source Y maps to Unreal X.
    v=rotor.layers[A][0]
    v[:]=[(*q[:6],q[1]*100,q[2]*100,*q[8:]) for q in v]
    for i,y in enumerate((-34.96,-29.65,-24.39,-18.96)):
        for part,label in [(m,'Extractor'),(rotor,'Rotor')]:
            (finish if not i else point)(part,label+'17F'+str(i),-156.386,y+.682,2.919,2850)
    rail=Mesh('MachinePower17F');b=rail.box;d=rail.rod
    b(P,-156.577,-26.48,3.546,.197,20.954,.134,'656c5f',1.913)
    for y in [-34.96,-29.65,-24.39,-18.96]:
        soft(rail,P,-156.504,y+.682,3.538,.224,.393,.21,'34463e')
        for s in (-1,1):
            d('Nickel',(-156.454,y+.682+s*.088,3.542),(-156.37,y+.682+s*.088,3.542),.019,BRASS,6)
    finish(rail,limit=3900)
def lodge():
    m=Mesh('Checkpoint17F');d=m.rod;b=m.box
    # Weatherproof fuse box and sealed lamp, steel offset mounts on the existing checkpoint post.
    for y in (-33.37,-39.02):
        x=-122.42
        soft(m,P,x+.255,y,1.363,.144,.306,.508,'4f5c52',.019)
        soft(m,P,x+.333,y,1.36,.031,.298,.492,'6b7468')
        for i in range(5):b('Iron',x+.349,y,1.204+.027*i,.012,.204,.014,'353731')
        d('Iron',(x+.347,y,1.481),(x+.363,y,1.481),.087,'262724',18)
        for i in range(5):
            for j in range(6):
                if (i-2)**2+(j-2.5)**2<7.9:d('Nickel',(x+.363,y+.024*(i-2),1.481+.023*(j-2.5)),(x+.367,y+.024*(i-2),1.481+.023*(j-2.5)),.006,ZINC,6)
        d(P,(x+.266,y,1.562),(x+.266,y,3.431),.019,'6f6552',8)
        for z in (1.722,2.226,2.93,3.434):
            d('Nickel',(x+.266,y,z),(x+.266,y,z+.031),.032,ZINC)
            b('Iron',x+.236,y,z+.016,.048,.155,.029,'514a3d')
        d(P,(x+.216,y,2.76),(x+.434,y,2.76),.081,'414b3f',14)
        d('Lamp',(x+.434,y,2.76),(x+.493,y,2.76),.075,'bf7838',14,.053)
        ring(m,(x+.452,y,2.76),Y,Z,.087,.087,.009,'484235','Iron',14,5)
        for s in (-1,1):
            pipe(m,'Iron',[(x+.431,y+s*.077,2.76),(x+.504,y+s*.069,2.76),(x+.504,y,2.76)],.008,'544634',6)
    finish(m,limit=2400)
    m=Mesh('ShiftKit17F');b=m.box;d=m.rod
    # Individually locked steel lockers and rolled work aprons on top.
    for i in [0,2,3,4,6,7]:
        x=-138.927+.602*i+.177
        ring(m,(x,-32.073,1.015),Y,Z,.041,.046,.006,'a69986','Nickel',16,6)
        soft(m,P,x,-32.108,.96,.08,.046,.079,r.choice(['a78c4d','616157','73716b']))
        d('Nickel',(x,-32.126,.965),(x,-32.139,.965),.012,'654932')
    for i in [0,4,6]:
        x=-138.927+.602*i
        for j in range(3):
            soft(m,R,x+.007*j,-31.677,2.074+j*.059,.395,.372,.062,['3f514f','717064','6b6154'][j],.02)
            b('Cloth',x+.15,-31.863,2.077+j*.059,.037,.005,.046,'b6aa89')
    finish(m,limit=1600)
motors()
air()
lodge()
