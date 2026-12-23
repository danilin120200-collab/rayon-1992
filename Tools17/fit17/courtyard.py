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
        p=v.co.copy()
        add(p,sw[v.index])
    for f in m.polygons:
        orig=suit.data.materials[f.material_index].name
        kind=trouser if 'Short' in orig else jacket
        
        face(list(f.vertices),kind,False,[tuple(m.uv_layers.active.data[i].uv) for i in f.loop_indices])
    print('Base garment',len(P),len(F))
baseline()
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

for side in (-1,1):shoe(side)
def finalize():
    mesh=bpy.data.meshes.new('Courtyard17')
    obj=bpy.data.objects.new('Courtyard17',mesh)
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
    bpy.ops.export_scene.fbx(filepath=str(w/'Courtyard17.fbx'),use_selection=True,object_types={'ARMATURE','MESH'},add_leaf_bones=False,bake_anim=False,path_mode='STRIP',axis_forward='-Z',axis_up='Y',use_custom_props=False,mesh_smooth_type='FACE')
    (w/'palette_npc.json').write_text(json.dumps(RGB),'utf8')
    return obj
assembled=finalize()

