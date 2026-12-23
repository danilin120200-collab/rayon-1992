"""Compare column occlusion of dial faces in calibrated cabin coordinates.
Tests fixed trim alone. Does not simulate the steering rim, hands or materials.
"""
from author import *
from math import *
def shroud(key):
    for k,v,t in load(key):
        if k not in ('Iron','Vinyl92'):continue
        changed=trim if key=='Carpet15' else shell
        vv,tt=changed(k,v[:],t)
        for group,vertices,triangles in [('old',v,t),('new',vv,tt)]:
            for tri in triangles:
                p=[vertices[i][:3] for i in tri]
                if not all(.275 < x < .60 and -.815 < y < -.355 and .783 < z < .982 for x,y,z in p):continue
                if max(q[1] for q in p)<=-.559:continue
                yield group,p

def clipping(poly):
    # Clip any triangles crossing the dial-face plane. The selected surfaces
    # are entirely in front of both eyes and measured in metres.
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        d=a[1]+.5717
        f=b[1]+.5717
        if d>=0:out.append(a)
        if (d>=0)!=(f>=0):
            w=d/(d-f)
            out.append(tuple(x+w*(y-x) for x,y in zip(a,b)))
    return out

def projected(poly,eye):
    x,y,z=eye
    return [(1000*(x+(a-x)*(y+.5717)/(y-b)),1000*(z+(c-z)*(y+.5717)/(y-b))) for a,b,c in poly]
def area(tri):
    x1,y1=tri[0]
    x2,y2=tri[1]
    x3,y3=tri[2]
    return (x2-x1)*(y3-y1)-(x3-x1)*(y2-y1)
def mask(x,tri):
    ax,ay=zip(*tri)
    for i in range(max(ceil(min(ax)),x-61),min(floor(max(ax)),x+61)+1):
        for j in range(max(ceil(min(ay)),896),min(floor(max(ay)),1018)+1):
            if (i-x)**2+(j-957)**2>61**2:continue
            ds=[area([a,b,(i,j)]) for a,b in zip(tri,tri[1:]+tri[:1])]
            if min(ds)>=0 or max(ds)<=0:yield i,j
covered={m:{x:set() for x in [338,481]} for m in ['old','new']}
for mesh in ['Press134Cabin132','Carpet15']:
    for m,tri in shroud(mesh):
        poly=projected(clipping(tri),(.352,-.084,1.242) if m=='old' else (.383,-.098,1.2355))
        for i in range(1,len(poly)-1):
            for x in covered[m]:covered[m][x].update(mask(x,[poly[0],poly[i],poly[i+1]]))
for m,totals in covered.items():
    for x,pixels in totals.items():
        print('Column overlap',m,'RPM' if x==338 else 'speed',len(pixels),round(len(pixels)*100/(pi*61**2),3),'%')
        if m=='new':assert not pixels
