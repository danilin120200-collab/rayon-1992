from geometry import *

def compact(v,t,dead):
    tris=[f for f in t if not dead.intersection(f)]
    assert len(tris)<len(t)
    keys=sorted({n for f in tris for n in f})
    order={n:i for i,n in enumerate(keys)}
    return [v[i] for i in keys],[tuple(order[i] for i in f) for f in tris]

def shell(k,v,t):
    if k!='Iron':return v,t
    dead=set()
    stalk=set()
    for inds in islands(v,t):
        (x,y,z),(X,Y,Z)=box(v,inds)
        if .301<=x<.303 and .387<X<.389 and -.81<y and Y<-.42 and .79<z and Z<.975:
            dead.update(inds)
        if x>.34 and X<.58 and y>-.525 and Y<-.49 and z>.904 and Z<.94:
            stalk.update(inds)
    assert len(dead)==245 and len(stalk)==93,(len(dead),len(stalk))
    for j in stalk:
        # Relocate the indicator stalk to the *single* new shroud.
        x,y,z,*rest=v[j]
        v[j]=(x+.033*max(0,(.574-x)/.229),y,z-.041,*rest)
    return compact(v,t,dead)

def trim(k,v,t):
    dead=set()
    for inds in islands(v,t):
        (x,y,z),(X,Y,Z)=box(v,inds)
        if .285<x and X<.434 and y>-.68 and Y<-.36 and z>.805:
            dead.update(inds)
    assert len(dead)=={'Vinyl92':220,'Iron':98}[k],(k,len(dead))
    v,t=compact(v,t,dead)
    if k=='Iron':return v,t
    # Bellows and shroud: terminate under the binnacle then rise independently
    # to the actual wheel hub. Keep the stalk hole below the central instrument.
    profile=[
        (-.636,.819,.047,.034,0),(-.600,.832,.047,.034,0),(-.594,.835,.046,.034,1),
        (-.591,.836,.046,.034,0),(-.590,.836,.043,.031,0),(-.586,.838,.043,.031,0),
        (-.585,.838,.046,.034,1),(-.579,.841,.046,.034,0),(-.553,.851,.046,.034,0),
        (-.502,.876,.045,.036,0),(-.465,.896,.044,.036,0),(-.458,.900,.043,.036,1),
        (-.455,.901,.043,.036,0),(-.454,.902,.038,.033,2),(-.449,.904,.038,.033,2),
        (-.448,.905,.041,.035,0),(-.442,.908,.041,.035,1),(-.432,.913,.041,.035,0),
        (-.423,.917,.039,.034,0),(-.420,.918,.035,.030,2),(-.372,.938,.032,.029,2)]
    colors=[tuple((int(s[i:i+2],16)/255)**2.2 for i in (0,2,4)) for s in ('312e2b','4a4540','25221f')]
    n=36
    for i,(y,z,w,h,shade) in enumerate(profile):
        center=.394-.016*max(0,min(1,(-y-.372)/.128))
        for j in range(n+1):
            a=2*math.pi*j/n
            c,s=math.cos(a),math.sin(a)
            normal=(c,-.47*s,s*w/h)
            norm=math.hypot(*normal)
            v.append((center+w*c,y,z+h*s,*(q/norm for q in normal),j/n,(y+.6)*3,*colors[shade]))
            if i and j:
                r=len(v)-1
                t.extend([(r-n-2,r,r-n-1),(r-n-2,r-1,r)])
    return v,t

def make():
    records={}
    for src,dst,f in [('Press134Cabin132','Shell17N',shell),('Carpet15','Column17N',trim)]:
        digest=hashlib.sha256()
        out=[]
        for k,v,t in load(src):
            v,t=f(k,v,t)
            assert all(0<=j<len(v) for row in t for j in row)
            out.append((k,v,t))
            digest.update(b''.join(struct.pack('<11f',*row) for row in v))
            digest.update(b''.join(struct.pack('<3I',*row) for row in t))
        records[dst]=(src,digest.hexdigest(),out)
    return records

if __name__=='__main__':
    for dst,(src,h,out) in make().items():
        print(dst,h,sum(len(t) for k,v,t in out))
