"""Condensed workshop capitals. Coordinates in an 8 by 12 design cell.
Even-odd boundaries give both the ink and the paper without a depth overlay.
The letters run up the long spines, across the tickets and clock face.
"""
from functools import lru_cache

# Each point is x,y (y is hexadecimal to fit the 12-unit cap height).
# More than one closed path describes a counter or a detached part.
paths={
    'А':'003c5c8060533320 354855',
    'Б':'000c8c8a2a2767858260 222555646352',
    'В':'000c6c8a8866868260 222555646352 272a5a696857',
    'Г':'000c8c8a2a20',
    'Е':'000c8c8a2a27777525228280',
    'З':'090a2c6c8a886686826020020323325263645535375768695a3a29',
    'И':'000c2c246c8c80606820',
    'К':'000c2c27376c8c568060352520',
    'М':'000c2c466c8c806067432720',
    'Н':'000c2c27676c8c8060652520',
    'О':'020a2c6c8a826020 23325263695a3a29',
    'П':'000c8c80606a2a20',
    'Р':'000c6c8a86642420 262a5a696756',
    'С':'020a2c6c8a89695a3a292332526383826020',
    'Т':'0c8c8a5a50303a0a',
    'У':'0c2c476c8c4010123234',
    'Ф':'30321204081a3a3c5c5a7a8884725250 24343828 54586864',
    'Х':'0c2c486c8c56806044200036',
    'Ц':'020c2c24646c8c80806062',
    'Ч':'0c2c2827676c8c8060652507',
    'Ы':'000c2c2848565240 22263632 606c8c80',
    'Э':'090a2c6c8a82602002032332526365353767695a3a29',
    'Я':'003515060a2c8c8060655520 27293a6a67',
    '0':'020a2c6c8a826020 23325263695a3a29',
    '1':'093c5c5282800002323907',
    '2':'090a2c6c8a8765328280000368695a3a29',
    '3':'090a2c6c8a886686826020020323325263645535375768695a3a29',
    '4':'043c5c24646c8c80606303',
    '5':'0c8c8a2a28688682602002032332526365562606',
    '6':'020a2c6c8a89695a3a29276785826020 233252636525',
    '7':'0c8c8a40205a0a',
    '8':'020426080a2c6c8a886686826020 2332526364553524 28293a5a69685737',
    '9':'0203233252636525070a2c6c8a826020 27293a5a6967',
    ':':'31335351 37395957',
    '.':'30325250',
    '-':'15757717',
    ' ':''
}
# Non-intersecting edge lists make a single front face that can be split into
# trapezoids. A scanline cuts straight through both ink and holes in letters.
@lru_cache(None)
def borders(letter):
    layers=[]
    for contour in paths[letter].split():
        assert len(contour)%2==0
        points=[(int(contour[j]),int(contour[j+1],16)) for j in range(0,len(contour),2)]
        for a,b in zip(points,points[1:]+points[:1]):
            if a[1]!=b[1]:
                if a[1]>b[1]:a,b=b,a
                layers.append((a,b))
    rows=sorted({0,12,*[k[1] for l in layers for k in l]})
    slices=[]
    for lo,hi in zip(rows,rows[1:]):
        edges=[]
        for (x,y),(u,v) in layers:
            if y<=lo and hi<=v:
                edges.append((x+(u-x)*(lo-y)/(v-y),x+(u-x)*(hi-y)/(v-y)))
        edges.sort(key=sum)
        assert not len(edges)%2
        for a,b in zip(edges,edges[1:]):
            assert a[0]<=b[0]+1e-8 and a[1]<=b[1]+1e-8,(letter,lo,hi,a,b)
        slices.append((lo,hi,edges))
    return slices

def layout(title,width,height,paper,ink,panel=None):
    """Emit strips (left-bottom, right-bottom, right-top, left-top, colour)."""
    def rect(l,r,a,b,c):return ((l,a),(r,a),(r,b),(l,b),c)
    aspect={':':.48,'.':.48,' ':.56,'-':.81,'М':1.12,'Ы':1.09,'1':.82}
    units=[aspect.get(ch,1.) for ch in title]
    spacing=.235
    em=width/(sum(units)+spacing*(len(units)-1))
    top=height*.5
    if panel:
        sw,sh=panel
        assert width<sw and height<sh
        yield rect(-sw*.5,sw*.5,top,sh*.5,paper)
        yield rect(-sw*.5,sw*.5,-sh*.5,-top,paper)
    left=-width*.5
    for i,(ch,weight) in enumerate(zip(title,units)):
        step=em*weight
        margin=.5*em*spacing
        l=left-margin if i else (-panel[0]*.5 if panel else left)
        r=left+step+margin if i<len(title)-1 else (panel[0]*.5 if panel else left+step)
        for low,high,runs in borders(ch):
            y1=low*height/12.-top
            y2=high*height/12.-top
            x1=x2=l
            for n,(p,q) in enumerate(runs+[(None,None)]):
                right1=r if p is None else left+step*p/8
                right2=r if q is None else left+step*q/8
                colour=ink if n%2 else paper
                if colour and max(right1-x1,right2-x2)>1e-8:
                    yield ((x1,y1),(right1,y1),(right2,y2),(x2,y2),colour)
                x1,x2=right1,right2
        left+=step+em*spacing
