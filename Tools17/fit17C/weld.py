"""Fitted training kit C. Work in the actor's rest space in centimetres.
The source garment, body and armature are FBX exports of the actual optimized actor.
"""
from pathlib import Path
import bpy, math, sys, json, numpy as np
from math import sin,cos,pi,sqrt,exp
from mathutils import Vector as V, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
w=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
def source(n):
    bpy.ops.import_scene.fbx(filepath=str(w/(n+'.fbx')),use_anim=False,ignore_leaf_bones=False,automatic_bone_orientation=False)
    return next(a for a in bpy.context.selected_objects if a.type=='MESH')
skin=source('Body17')
skin.find_armature().name='BodyTemplate'
suit=source('Suit17')
rig=suit.find_armature()
rig.name='root'
rig.data.name='root'
rig.data.pose_position='REST'
assert len(rig.data.bones)==341
def unit(p): return V(p).normalized()
def smooth(x):
    x=min(1.,max(0.,x))
    return x*x*(3-2*x)
def blend(a,b,t):return a+(b-a)*t
def bone(n):return rig.data.bones[n].head_local.copy()
def mix(weights):
    d={}
    for wgt,f in weights:
        for key,x in wgt.items(): d[key]=d.get(key,0.)+x*f
    return dict(sorted(((k,v) for k,v in d.items() if v>0.0008),key=lambda q:-q[1])[:8])
def weights(o):
    names=[g.name for g in o.vertex_groups]
    return [{names[r.group]:r.weight for r in v.groups if r.weight>.0001} for v in o.data.vertices]
def projection(o):
    m=o.data
    verts=[v.co.copy() for v in m.vertices]
    faces=[tuple(f.vertices) for f in m.polygons]
    tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    wt=weights(o)
    def grab(p,face_id):
        i,j,k=faces[face_id]
        bary=barycentric_transform(p,verts[i],verts[j],verts[k],V((1,0,0)),V((0,1,0)),V((0,0,1)))
        return mix([(wt[i],bary.x),(wt[j],bary.y),(wt[k],bary.z)])
    def near(p):
        hit,normal,i,d=tree.find_nearest(p)
        return grab(hit,i)
    def ray(p,dir):
        hit,n,i,d=tree.ray_cast(p,dir,85.)
        if hit is None:return None
        return hit,n,grab(hit,i)
    return near,ray
skinpoint,skin_ray=projection(skin)
# The face FBX also contains the visible shoulders and nape. Resolve face-only
# controls to the first ancestor driven by the body pose, then transfer weights.
head=source('Face17')
head.find_armature().name='HeadTemplate'
headpoint,_=projection(head)
def common_name(b):
    while b and b.name not in rig.data.bones:b=b.parent
    return b.name if b else 'neck_01'
mapping={b.name:common_name(b) for b in head.find_armature().data.bones}
def neck_weights(p):
    return mix([({mapping[name]:1.},weight) for name,weight in headpoint(p).items()])

clothpoint,_=projection(suit)
P=[]; W=[]; F=[]; M=[]; UV=[]; RGB={}
def mat(k,r,g,b):RGB[k]=(r,g,b,1.);return k
jacket=mat('Jacket17',.033,.065,.114)
trouser=mat('Trouser17',.017,.030,.055)
stripe=mat('Ivory17',.76,.75,.66)
rib=mat('Rib17',.013,.024,.044)
panel=mat('Panel17',.061,.107,.166)
zipper=mat('Metal17',.26,.235,.19)
upper=mat('Shoe17',.038,.047,.061)
sole=mat('Rubber17',.015,.017,.021)
midsole=mat('Midsole17',.44,.43,.38)
def add(p,wgt):
    assert wgt,tuple(p)
    P.append(V(p));W.append(wgt);return len(P)-1
def face(indices,k,reverse=False,uv=None):
    if uv is None:
        uv=[(P[i].x*.016+P[i].y*.006,P[i].z*.016+P[i].y*.005) for i in indices]
    F.append(tuple(indices[::-1] if reverse else indices))
    UV.append(uv[::-1] if reverse else uv)
    M.append(k)
def bridge(old,new,k,reverse=False,open_strip=False):
    for i in range(len(old)-(1 if open_strip else 0)):
        j=(i+1)%len(old)
        face([old[i],old[j],new[j],new[i]],k,reverse)
def tube(samples,r,k,sides=8):
    old=None; last_axis=None
    for i,(p,wgt) in enumerate(samples):
        tangent=unit(samples[min(i+1,len(samples)-1)][0]-samples[max(i-1,0)][0])
        axis=(last_axis or V((1,0,0)))
        if abs(axis.dot(tangent))>.97:axis=V((0,1,0))
        v=unit(tangent.cross(axis)); axis=unit(v.cross(tangent)); last_axis=axis
        ring=[add(p+(axis*cos(t*2*pi/sides)+v*sin(t*2*pi/sides))*r,wgt) for t in range(sides)]
        if old:bridge(old,ring,k)
        else:face(ring,k,True)
        old=ring
    face(old,k)
def baseline():
    m=suit.data
    sw=weights(suit)
    for v in m.vertices:
        p=v.co.copy()
        q=abs(p.x)
        # Ease bulk into the body of the jacket without exposing a neckline gap.
        t=smooth((p.z-91)/6)*smooth((159-p.z)/12)
        ease=.13+.63*t+.25*t*sin(.35*p.z+.19*q)*smooth((124-p.z)/20)
        if p.z>146 and q<20:
            ease+=0.49*smooth((p.z-146)/10)*smooth((21-q)/11)
        p+=v.normal*ease
        if p.z>148 and q<12:
            # Ease the old binding down under the rib before gluing the new band.
            r=math.hypot(p.x,(p.y-.76)*1.13)
            p.z-=1.51*smooth((11.65-r)/2.48)*smooth((p.z-148.)/4.7)
        add(p,sw[v.index])
    # Keep split UV vertices for texture islands but use one offset position
    # and one set of bone weights on either side of each shoulder seam.
    groups={}
    for v in m.vertices:
        if v.co.z<110:continue
        groups.setdefault(tuple(round(a,4) for a in v.co),[]).append(v.index)
    count=0
    for ids in groups.values():
        if len(ids)<2:continue
        centre=sum((P[i] for i in ids),V((0.,0.,0.)))/len(ids)
        if max((P[i]-centre).length for i in ids)>1.:continue
        wt=mix([(W[i],1./len(ids)) for i in ids])
        for i in ids:P[i],W[i]=centre.copy(),wt
        count+=1
    print('Aligned shoulder seams',count)
    crossing={}
    def hem(a,b):
        key=tuple(sorted((a,b)))
        if key not in crossing:
            t=(99.-P[a].z)/(P[b].z-P[a].z)
            crossing[key]=add(P[a].lerp(P[b],t),mix([(W[a],1.-t),(W[b],t)]))
        return crossing[key]
    for f in m.polygons:
        orig=suit.data.materials[f.material_index].name
        kind=trouser if 'Short' in orig else jacket
        ids=list(f.vertices)
        uv=[m.uv_layers.active.data[i].uv.copy() for i in f.loop_indices]
        if kind==jacket and min(P[i].z for i in ids)<99<max(P[i].z for i in ids):
            for upper,k in ((True,jacket),(False,rib)):
                row=[];tex=[]
                for j,i in enumerate(ids):
                    prev=ids[j-1]
                    if (P[i].z>99)!=(P[prev].z>99):
                        row.append(hem(prev,i)); tex.append(tuple(uv[j-1].lerp(uv[j],(99.-P[prev].z)/(P[i].z-P[prev].z))))
                    if (P[i].z>99)==upper:row.append(i);tex.append(tuple(uv[j]))
                if len(row)>=3:face(row,k,False,tex)
        else:
            if kind==jacket and f.center.z<99:kind=rib
            face(ids,kind,False,[tuple(q) for q in uv])
    print('Base garment',len(P),len(F))
baseline()

base_count=len(F)

def interp(knots,t):
    return float(np.interp(t,[v[0] for v in knots],[v[1] for v in knots]))
def limb(side,arm):
    firstFace=len(F)
    suffix='_l' if side>0 else '_r'
    if arm:
        A=bone('upperarm'+suffix); B=bone('lowerarm'+suffix); C=bone('hand'+suffix)
        L=(B-A).length
        D=unit(B-A); E=unit(C-B)
        def centre(t):
            if t<15:return A+D*t
            if t>=L+8: return B+E*(t-L)
            return (A+D*t).lerp(B+E*(t-L),smooth((t-L+8)/16))
        # Fit to individual anatomical sections rather than centring a cylinder
        # on the bones. The centre of the humerus is offset in the biceps.
        distance=[7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47,48,49,50,51,52,53,54,54.8,55.25,55.7,56,57,58,59,59.45,59.55]
        axis=V((side,0,0))
        N=40
        radii=[]
        controls=[]
        for t in distance:
            sample=max(t,16.)
            axis_dir=unit(centre(sample+.08)-centre(sample-.08))
            span=unit(axis_dir.cross(axis)); radial=unit(span.cross(axis_dir))
            p=centre(sample)
            ring=[]
            group=[]
            for a in range(N):
                direction=radial*cos(a*2*pi/N)+span*sin(a*2*pi/N)
                hit=skin_ray(p,direction)
                assert hit is not None and (hit[0]-p).length<10.,(side,t,a,hit)
                ring.append((hit[0]-p).length)
                group.append(hit[2])
            radii.append(ring)
            controls.append(group)
        raw=np.array(radii)
        # Light smoothing keeps the loose knit away from isolated bone ridges.
        r=raw.copy()
        for _ in range(4):r=(np.roll(r,-1,1)+2*r+np.roll(r,1,1))*.25
        for _ in range(3):
            r[1:-1]=(r[:-2]+2*r[1:-1]+r[2:])*.25
        ring_r=np.maximum(raw-.31,r)
        # The old t-shirt hem must lie inside the full sleeve once it is covered.
        for i in range(len(suit.data.vertices)):
            pt=P[i]
            if pt.x*side<18.6 or pt.z<126.:continue
            t=(pt-A).dot(D)
            if t<7.5 or t>22.:continue
            d=pt-centre(t)
            if d.length<.05 or d.length>10.:continue
            axis_dir=unit(centre(16.08)-centre(15.92))
            span=unit(axis_dir.cross(axis)); radial=unit(span.cross(axis_dir))
            a=math.atan2(d.dot(span),d.dot(radial))
            idx=int(round(N*a/(2*pi)))%N
            limit=ring_r[int(min(len(distance)-1,max(0,round(t-7)))),idx]+interp([(7.5,2.2),(10,1.52),(13,.7),(16,.24)],t)
            if cos(a)<-.3 and pt.x*side<20.:continue
            if d.length>limit:
                pt=pt.lerp(centre(t)+d.normalized()*limit,smooth((t-7.5)/4.5))
                P[i]=pt

    else:
        def centre(t):
            z=81-t
            return V((side*interp([(8,14.4),(30,14.1),(40,13.7),(51,12.4),(67,11.4),(81,10.6)],z),
                     interp([(9,0.),(19,.62),(35,.8),(45,-.03),(51,-2.14),(63,-3.),(74,-3.63),(81,-3.85)],z),z))
        knots=[(0,8.5),(5,9.3),(10,9.86),(17,9.68),(24,8.93),(29,8.70),(33,8.54),(42,8.72),(50,8.38),(58,7.6),(63,7.33),(66,7.65),(68,6.84),(69,6.42),(72,6.30),(73,5.99)]
        distance=[0,3,5,7,9,10,11,12,14,16,18,20,22,24,26,27.5,29,30,31,32,33,34,35,36,37.5,39,41,43,45,47,49,51,53,55,57,59,61,62,63,64,65,66,67,68,69,70,71,72,72.3,72.4]
        axis=V((side,0,0))
    old=None
    for j,t in enumerate(distance):
        p=centre(t)
        tangent=unit(centre(t+.08)-centre(t-.08))
        # The sleeve tapes follow the outer deltoid and turn around the bent elbow.
        q=unit(tangent.cross(axis)); out=unit(q.cross(tangent))
        if arm:
            row=[]
            for i in range(N):
                a=i*2*pi/N
                v=out*cos(a)+q*sin(a)
                excess=interp([(7,-1.0),(8,.18),(9,1.23),(10,1.77),(12,1.61),(14,1.46),(17,1.26),(20,1.13),(24,1.12),(29,1.27),
                    (31,1.34),(35,1.22),(39,1.11),(44,1.19),(49,1.42),(52,1.54),(54,1.68),
                    (55.25,1.36),(55.7,.98),(56.,.87),(58.9,.86),(59.45,.75),(59.55,-.67)],t)
                dr=.098*sin(3*a+.142*t)+.122*sin(5*a-.10*t)+.054*cos(8*a)
                dr+=exp(-((t-30)/5.5)**2)*(.31*sin(1.63*t+2.55*cos(a)+.21*side)+.13*sin(t*.71-a))
                dr+=exp(-((t-52)/3.7)**2)*.34*sin(t*2.35+cos(2*a+.44))
                radius=ring_r[j,i]+excess+dr*(1-smooth((t-54.)/1.53))
                # Ease the skin's asymmetric cross section back towards the shoulder seam.
                if t<19.:
                    shoulder=interp([(7.,4.47),(8.,5.46),(9.,5.97),(10.,6.08),(12.,5.92),(14.,5.78),(19.,5.41)],t)
                    radius=blend(radius,shoulder+dr*.45,1-smooth((t-9.)/10.))
                spot=p+v*radius
                f=smooth((t-13.5)/4.8)
                wt=mix([(controls[j][i],f),(clothpoint(spot),1-f)])
                row.append(add(spot,wt))
            if old:
                for i in range(N):
                    nxt=(i+1)%N
                    a,b=i/N*.61,(i+1)/N*.61
                    x,y=distance[j-1]*.016,t*.016
                    face([old[i],old[nxt],row[nxt],row[i]],rib if t>=55.7 else jacket,
                        uv=[(a,x),(b,x),(b,y),(a,y)])
            old=row
            continue
        rx=interp(knots,t)
        ry=rx*1.075
        cuff=t>=68
        def spot(a):
            creases=0.
            if not cuff:
                wobble=(.23*sin(4*a+t*.17)+.17*sin(3*a-t*.084)+.105*cos(9*a))
                bend=exp(-((t-31)/6.7)**2)*(.40*sin(t*1.72+3.1*cos(a)+.21*side)+.17*sin(t*.71-a))
                ankle=exp(-((t-64)/4.7)**2)*.49*sin(t*2.35+cos(2*a+.44))
                creases=wobble+bend+ankle
            if t==distance[-1]:creases-=1.5
            return p+(rx+creases)*cos(a)*out+(ry+creases)*sin(a)*q
        def weight(pt):
            if t<8.:return clothpoint(pt)
            if t<14.:
                coef=smooth((t-8.)/6)
                return mix([(clothpoint(pt),1-coef),(skinpoint(pt),coef)])
            if t>=64:
                f=smooth((t-64)/9)*.54
                return mix([(skinpoint(pt),1-f),({'foot'+suffix:1.},f)])
            return skinpoint(pt)
        N=32
        row=[]
        for i in range(N):
            j=spot(i*2*pi/N)
            row.append(add(j,weight(j)))
        if old:bridge(old,row,rib if cuff else trouser)
        old=row


    # A single tape runs over the entire union, including the old sleeve/short hems.
    guide=[]
    if arm:
        for i in range(13):
            f=i/12
            p=V((side*(8.7+9.242*f),2.26,148.57))
            direction=unit(V((side*.79*f*f,0.,1.0-.39*f*f)))
            guide.append((p,direction,V((0,-side,0))))
        start=.5
    else:start=-13.
    for t in np.arange(start,55.55 if arm else 68.15,.50):
        tangent=unit(centre(t+.08)-centre(t-.08))
        q=unit(tangent.cross(axis)); out=unit(q.cross(tangent))
        guide.append((centre(t),out,q))
    subfaces=F[:base_count]+F[firstFace:]
    tris=[]
    for f in subfaces:
        for j in range(1,len(f)-1):tris.append([f[0],f[j],f[j+1]])
    skin_tree=BVHTree.FromPolygons(P,tris,all_triangles=True)
    for offset in (-1.10,1.10):
        old=None
        for p,out,q in guide:
            line=[]
            for woff in (-.58,0.,.58):
                hit,n,j,d=skin_tree.ray_cast(p+out*20+q*(offset+woff),-out,20.)
                if hit is None:break
                u,v,h=tris[j]
                bary=barycentric_transform(hit,P[u],P[v],P[h],V((1,0,0)),V((0,1,0)),V((0,0,1)))
                wt=mix([(W[u],bary.x),(W[v],bary.y),(W[h],bary.z)])
                line.append(add(hit+out*.245,wt))
            if len(line)!=3:continue
            if old:bridge(old,line,stripe,False,True)
            old=line
    return
def shoe(side):
    suffix='_l' if side==1 else '_r'
    foot='foot'+suffix; ball='ball'+suffix
    xdir=V((.987,.162*side,0))
    front=V((.162*side,-.987,0))
    origin=V((14.36*side,-.42,0))
    def spot(cross,t,z):
        pt=origin+front*t+xdir*cross+V((0,0,z))
        f=smooth((t-9.4)/10.4)
        return pt,{foot:1.-f,ball:f}
    # Profiled toe box, foxing, tread lip, shaped instep and padded rim.
    old=None
    for z,lo,hi,rad,k in [
      (-.94,-6.8,23.5,6.02,sole),(-.54,-7.2,24.1,6.49,sole),(.1,-7.26,24.2,6.59,sole),
      (.22,-7.29,24.26,6.62,midsole),(1.6,-7.32,24.30,6.63,midsole),
      (1.84,-7.25,24.25,6.54,sole),(2.12,-7.16,24.10,6.49,midsole),
      (2.43,-7.04,23.99,6.33,midsole),(3.1,-6.93,23.95,6.28,upper),
      (4.92,-6.73,23.21,6.17,upper),(5.5,-6.59,21.82,6.00,panel),
      (6.1,-6.61,18.3,5.84,upper),(6.64,-6.57,14.8,5.68,upper),
      (7.94,-6.29,11.6,5.48,upper),(9.05,-6.00,9.4,5.21,upper),
      (10.02,-5.75,7.32,5.05,upper),(10.7,-5.49,6.57,4.99,rib),
      (11.4,-5.40,6.24,4.88,rib),(11.54,-4.58,5.51,4.11,rib)]:
        row=[]
        for i in range(44):
            a=2*pi*i/44
            c=math.copysign(abs(cos(a))**.62,cos(a))
            s=math.copysign(abs(sin(a))**.62,sin(a))
            t=(lo+hi)*.5-s*(hi-lo)*.5
            scale=.847+.151*smooth((t-2)/11.)
            lateral=(c*rad*scale)+side*.54*smooth((t-6)/12.)
            height=z+smooth((t-15)/9.3)*(.98 if z<2.8 else .76)
            row.append(add(*spot(lateral,t,height)))
        if old:bridge(old,row,k)
        else:face(row,k,True)
        old=row
    for i,(t,z) in enumerate([(7.2,10.5),(8.83,9.9),(10.52,8.75),(12.47,7.97),(14.26,7.13)]):
        tube([spot(x,t+x*.11*(-1 if i%2 else 1),z+.23-.094*x*x) for x in [-2.7,-1.34,0,1.34,2.7]],.185,stripe)
    for sign in (-1,1):
        for d in (0.,2.05):
            tube([spot(sign*5.67,4.+d,4.0),spot(sign*5.45,5.4+d,5.4),spot(sign*5.15,6.6+d,6.65)],.33,midsole)
for side in (1,-1):
    limb(side,True)
    limb(side,False)
    shoe(side)

def piping():
    # Project actual seam runs onto the skinned jacket to track flexion.
    jacket_tree=BVHTree.FromPolygons(P,F[:base_count])
    def front(x,z,gap=1.02):
        p,n,i,dist=jacket_tree.ray_cast(V((x,-50,z)),V((0,1,0)),49.)
        if p is None:return None
        wt=clothpoint(p)
        shift={1.53:.70,1.08:.29,1.82:.97,1.23:.44}.get(gap,.30)
        return p+V((0,-shift,0)),wt
    for x,r,k in [(0,.44,rib),(0,.121,zipper),(-.56,.102,panel),(.56,.102,panel)]:
        path=[front(x,float(z),1.53 if k==zipper else 1.08) for z in np.arange(96.,154.5,.98)]
        tube([p for p in path if p],r,k)
    path=[front(0,z,1.82) for z in [150,151,152,153]]
    tube([p for p in path if p],.33,zipper)
    for side in (-1,1):
        path=[front(side*(10.+.39*i),102+i,1.13) for i in range(13)]
        tube([p for p in path if p],.27,rib)
        path=[front(side*(1.3+.91*i),136.+.16*i,1.23) for i in range(19)]
        tube([p for p in path if p],.43,panel)
    # Loft the turnback over the actual yoke. In a lowered-head pose the front
    # edge must sit below the jaw, the rear must meet the back of the neck.
    shirt=BVHTree.FromPolygons(P,F[:base_count])
    N=80
    profile=[]
    for i in range(N):
        a=2*pi*i/N
        c,s=cos(a),sin(a)
        front=max(-s,0.)**2
        back=max(s,0.)**2
        x=11.36*c
        y=.76+10.06*s
        surface=shirt.ray_cast(V((x,y,175)),V((0,0,-1)),30.)[0]
        if not surface or surface.z<149.0:
            print("Fitting yoke",i,surface)
            surface=shirt.find_nearest(V((x,y,157-4*front)))[0]
        assert surface and 146<surface.z<164,(i,surface)
        top=162.62-4.28*front+.32*back
        profile.append((surface,top))
    old=None
    for ring,(rx,ry,h,blend_fraction,k) in enumerate((
        (10.90,9.83,-1.30,0.,jacket),(11.36,10.06,-.42,0.,jacket),
        (11.30,10.02,.16,.015,jacket),(10.68,9.67,.66,.056,rib),
        (10.23,9.41,.63,.118,rib),(9.71,8.97,.37,.263,rib),
        (9.07,8.40,.18,.51,rib),(8.70,8.01,-.12,.811,rib),
        (8.63,7.99,-.19,.882,rib),(8.60,7.94,-.09,.912,stripe),
        (8.55,7.89,-.06,.955,rib),(8.40,7.76,-.07,1.,rib),
        (8.07,7.47,.0,1.,rib),(7.63,7.04,-.12,1.,rib),
        (7.30,6.70,-.34,1.,rib),(6.45,5.92,-.27,.727,rib),
        (5.89,5.38,-.22,.526,rib))):
        row=[]
        for i in range(N):
            a=2*pi*i/N
            c,s=cos(a),sin(a)
            surface,top=profile[i]
            base=(profile[i-1][0].z+2*surface.z+profile[(i+1)%N][0].z)/4
            z=blend(base,top,blend_fraction)+h
            y0=blend(.76,.035,blend_fraction)
            p=V((rx*c,y0+ry*s,z))
            wbase=clothpoint(surface)
            wneck=neck_weights(p)
            wt=mix([(wbase,1-smooth(blend_fraction*1.52)),(wneck,smooth(blend_fraction*1.52))])
            row.append(add(p,wt))
        if old:
            for i in range(N):
                j=(i+1)%N
                u,v=i/N,(i+1)/N
                face([old[i],old[j],row[j],row[i]],k,uv=[(u,(ring-1)/128),(v,(ring-1)/128),(v,ring/128),(u,ring/128)])
        old=row

piping()
def finalize():
    mesh=bpy.data.meshes.new('Training17')
    obj=bpy.data.objects.new('Training17',mesh)
    bpy.context.collection.objects.link(obj)
    mesh.from_pydata([tuple(p) for p in P],[],F)
    mesh.update()
    print('Tailored',len(P),len(F))
    for k,color in RGB.items():
        m=bpy.data.materials.new(k);m.diffuse_color=color
        mesh.materials.append(m)
    uv=mesh.uv_layers.new(name='Cloth')
    keys=list(RGB)
    for poly,k,uvs in zip(mesh.polygons,M,UV):
        poly.material_index=keys.index(k);poly.use_smooth=True
        for i,r in zip(poly.loop_indices,uvs):uv.data[i].uv=r
    names=set(k for row in W for k in row)
    groups={k:obj.vertex_groups.new(name=k) for k in sorted(names)}
    for i,weights_ in enumerate(W):
        values=sorted([(v,k) for k,v in weights_.items() if v>0.0005],reverse=True)[:8]
        s=sum(v for v,k in values)
        for v,k in values:groups[k].add([i],v/s,'REPLACE')
    obj.parent=rig
    obj.matrix_parent_inverse=Matrix.Identity(4)
    obj.matrix_basis=Matrix.Identity(4)
    mod=obj.modifiers.new('Body','ARMATURE')
    mod.object=rig
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=obj
    obj.select_set(True);rig.select_set(True)
    bpy.context.view_layer.update()
    print('export',obj.matrix_world,rig.matrix_world)
    assert abs(obj.matrix_world[0][0]-.01)<.00001
    bpy.ops.export_scene.fbx(filepath=str(w/'Training17D.fbx'),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,path_mode='STRIP',axis_forward='-Z',axis_up='Y',use_custom_props=False,mesh_smooth_type='FACE')
    (w/'paletteD.json').write_text(json.dumps(RGB),'utf8')
    return obj
assembled=finalize()
