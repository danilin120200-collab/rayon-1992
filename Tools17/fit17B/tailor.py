"""Fitted training kit. Work in the actor's rest space in centimetres.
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
skinpoint,_=projection(skin)
clothpoint,trace=projection(suit)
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
def inset(a,b,wgt):return a.lerp(b,wgt)
def band(samples,k):
    old=None
    for p0,p1,wt in samples:
        row=[add(p0,wt),add(p1,wt)]
        if old:bridge(old,row,k,False,True)
        old=row
def baseline():
    m=suit.data
    sw=weights(suit)
    for v in m.vertices:
        p=v.co.copy()
        q=abs(p.x)
        # Ease bulk into the body of the jacket without exposing a neckline gap.
        t=smooth((p.z-91)/6)*smooth((159-p.z)/12)
        ease=.13+.63*t+.25*t*sin(.35*p.z+.19*q)*smooth((124-p.z)/20)
        p+=v.normal*ease
        add(p,sw[v.index])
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
        L=(B-A).length; L2=(C-B).length
        D=unit(B-A); E=unit(C-B)
        def centre(t):
            t=t*1.
            h=V((0.,0.,0.))
            if t<15:return A+D*t
            if t>=L+8: return B+E*(t-L)
            return (A+D*t).lerp(B+E*(t-L),smooth((t-L+8)/16))
        knots=[(10,6.1),(14,7.15),(18,7.85),(22,7.9),(26,7.65),(30,7.65),(35,7.7),
               (41,7.3),(48,6.15),(52,5.78),(54,6.05),(55.5,5.35),(56,4.98),(59,4.75),(60,4.5)]
        distance=[10,12,14,16,18,20,22,24,26,27,28,29,30,31,32,33,34,35,37,39,41,43,45,47,49,50,51,52,53,54,55,55.6,56,57,58,59,59.45,59.55]
        axis=V((side,0,0))
    else:
        def centre(t):
            z=81-t
            return V((side*interp([(8,14.4),(30,14.1),(40,13.7),(51,12.4),(67,11.4),(81,10.6)],z),
                     interp([(9,0.),(19,.62),(35,.8),(45,-.03),(51,-2.14),(63,-3.),(74,-3.63),(81,-3.85)],z),z))
        knots=[(0,8.5),(5,9.3),(10,9.86),(17,9.68),(24,8.93),(29,8.70),(33,8.54),(42,8.72),(50,8.38),(58,7.6),(63,7.33),(66,7.65),(68,6.84),(69,6.42),(72,6.30),(73,5.99)]
        distance=[0,3,5,7,9,10,11,12,14,16,18,20,22,24,26,27.5,29,30,31,32,33,34,35,36,37.5,39,41,43,45,47,49,51,53,55,57,59,61,62,63,64,65,66,67,68,69,70,71,72,72.3,72.4]
        axis=V((side,0,0))
    old=None; tape=[]
    for t in distance:
        p=centre(t)
        tangent=unit(centre(t+.08)-centre(t-.08))
        # The sleeve tapes follow the outer deltoid and turn around the bent elbow.
        q=unit(tangent.cross(axis)); out=unit(q.cross(tangent))
        rx=interp(knots,t)
        ry=rx*(1.015 if arm else 1.075)
        cuff=(t>55.6 if arm else t>=68)
        def spot(a):
            creases=0.
            if not cuff:
                wobble=(.23*sin(4*a+t*.17)+.17*sin(3*a-t*.084)+.105*cos(9*a))
                bend=exp(-((t-31)/6.7)**2)*(.40*sin(t*1.72+3.1*cos(a)+.21*side)+.17*sin(t*.71-a))
                ankle=exp(-((t-(53 if arm else 64))/4.7)**2)*.49*sin(t*2.35+cos(2*a+.44))
                creases=wobble+bend+ankle
            if t==distance[-1]:creases-=1.5
            return p+(rx+creases)*cos(a)*out+(ry+creases)*sin(a)*q
        def weight(pt):
            if (arm and t<16.) or (not arm and t<8.):return clothpoint(pt)
            if (arm and t<22.) or (not arm and t<14.):
                coef=smooth((t-(16 if arm else 8))/6)
                return mix([(clothpoint(pt),1-coef),(skinpoint(pt),coef)])
            if not arm and t>=64:
                f=smooth((t-64)/9)*.54
                return mix([(skinpoint(pt),1-f),({'foot'+suffix:1.},f)])
            return skinpoint(pt)
        N=32
        row=[]
        for i in range(N):
            j=spot(i*2*pi/N)
            row.append(add(j,weight(j)))
        if old:bridge(old,row,rib if cuff else (jacket if arm else trouser))
        old=row
        tape.append((p,row,rx))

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
    # Project actual seam runs onto the skinned jacket. Follow the main surface
    # rather than drawing a rigid line across the spine during a stride.
    def front(x,z,gap=1.02):
        hit=trace(V((x,-50,z)),V((0,1,0)))
        if hit is None:return None
        p,n,wt=hit
        return p+V((0,-gap,0)),wt
    for x,r,k in [(0,.44,rib),(0,.121,zipper),(-.56,.102,panel),(.56,.102,panel)]:
        path=[front(x,float(z),1.53 if k==zipper else 1.08) for z in np.arange(96.,154.8,1.)]
        tube([p for p in path if p],r,k)
    path=[front(0,z,1.82) for z in [150,151,152,153]]
    tube([p for p in path if p],.33,zipper)
    for side in (-1,1):
        path=[front(side*(10.+.39*i),102+i,1.13) for i in range(13)]
        tube([p for p in path if p],.27,rib)
        path=[front(side*(1.3+.91*i),136.+.16*i,1.23) for i in range(19)]
        tube([p for p in path if p],.43,panel)
        # twin shoulder tapes from neck to outer upper arm
        for offset in ():
            path=[]
            for x in np.linspace(9.,32.9,37):
                h=trace(V((x*side,2.1+offset,174.)),V((0,0,-1)))
                if h is None:continue
                p,n,wt=h
                path.append((p+V((0,0,.60)),wt))
            tube(path,.56,stripe,10)
    # folded bomber collar, centered on the measured neck
    old=None
    for radius,z,k in [(9.9,154.,jacket),(9.88,156.,jacket),(9.15,158.,jacket),(8.57,160.,rib),
                       (8.43,160.7,rib),(8.23,160.87,stripe),(8.02,161.18,rib),(7.13,160.93,rib),(7.07,158.7,rib)]:
        row=[]
        for i in range(42):
            a=2*pi*i/42
            c=cos(a);s=sin(a)
            p=V((radius*c,1.24+radius*.932*s,z-2.6*max(-s,0.)**3))
            row.append(add(p,{'neck_01':.41,'spine_05':.59}))
        if old:bridge(old,row,k)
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
    bpy.ops.export_scene.fbx(filepath=str(w/'Training17.fbx'),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,path_mode='STRIP',axis_forward='-Z',axis_up='Y',use_custom_props=False,mesh_smooth_type='FACE')
    (w/'palette.json').write_text(json.dumps(RGB),'utf8')
    return obj
assembled=finalize()
