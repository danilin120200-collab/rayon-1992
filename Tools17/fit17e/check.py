"""Compare old and new sleeve/neck coverage in Blender using baked Unreal tracks.
Simulates linear blend skinning. Pose correctives and facial solve need separate UE validation.
"""
from pathlib import Path
import bpy, json, math, sys
import numpy as np
from mathutils import Vector as V, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
w=Path(__file__).parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(w.parent/'motion17'))
import rig
bpy.ops.wm.read_factory_settings(use_empty=True)
def source(path):
    bpy.ops.import_scene.fbx(filepath=str(path),use_anim=False,ignore_leaf_bones=False,automatic_bone_orientation=False)
    m=next(a for a in bpy.context.selected_objects if a.type=='MESH')
    return m
def matrix(frame,key,cache):
    p,q=rig.fk(frame,key,cache)
    m=Quaternion([q[3],*q[:3]]).normalized().to_matrix().to_4x4()
    m.translation=V(p)
    mirror=Matrix.Diagonal(V((1.,-1.,1.,1.)))
    return mirror@m@mirror
cache={}
base={k:matrix(rig.mesh,k,cache) for k in rig.bones}
def transforms(frame):
    cache={}
    return {k:matrix(frame,k,cache)@base[k].inverted() for k in rig.bones}
class Skin:
    def __init__(self,m):
        self.m=m
        self.v=np.array([list(v.co)+[1.] for v in m.data.vertices],float)
        self.faces=[tuple(f.vertices) for f in m.data.polygons]
        self.rig=m.find_armature().data.bones
        self.weights={}
        def body(k):
            b=self.rig.get(k)
            while b and b.name not in base:b=b.parent
            return b.name if b else 'root'
        name=[body(g.name) for g in m.vertex_groups]
        for v in m.data.vertices:
            total=sum(g.weight for g in v.groups)
            assert .98<total<1.02,total
            for g in v.groups:
                self.weights.setdefault(name[g.group],{}).setdefault(v.index,0.)
                self.weights[name[g.group]][v.index]+=g.weight/total
        self.batches=[]
        for k,sub in self.weights.items():
            idx=np.array(list(sub))
            self.batches.append((k,idx,self.v[idx]*np.array(list(sub.values()))[:,None]))
    def pose(self,trans):
        v=np.zeros((len(self.v),3),float)
        for k,idx,p in self.batches:
            v[idx]+=p@np.array(trans[k])[:3,:].T
        return v
d=w.parent/'fit17C'
def readclip(name,idx):return json.loads((w.parent/'act17c'/('keys_'+name+'C.json')).read_text('utf8'))[idx]
def analyse(path):
 m=Skin(source(path))
 regions={}
 A=base['upperarm_l'].translation
 B=base['lowerarm_l'].translation
 slope=(B-A).normalized()
 print('humerus',A,B,(B-A).length)
 uv=m.m.data.uv_layers.active.data
 sleeve={}
 for f in m.m.data.polygons:
    if f.material_index!=0:continue
    pt=f.center
    s='l' if pt.x>0 else 'r'
    t=(V((abs(pt.x),pt.y,pt.z))-A).dot(slope)
    if f.index<25608:
        n='body' if abs(pt.x)<17 else ('armbase' if t<7 else 'joint')
    else:
        n='extension'+str(int(t//10))
        if 21<t<44:sleeve.setdefault(s,[]).append(list(f.vertices))
    u,v,l=[uv[i].uv for i in list(f.loop_indices)[:3]]
    i,j,k=list(f.vertices)[:3]
    x,y,z=m.v[[i,j,k],:3]
    ar=np.linalg.norm(np.cross(y-x,z-x))
    if ar<.001:continue
    regions.setdefault(n,[]).append([np.sqrt(abs((v-u).cross(l-u))/ar), (v-u).length/max(.001,np.linalg.norm(y-x)), (l-v).length/max(.001,np.linalg.norm(z-y))])
 for k,data in regions.items():print(k,len(data), np.round(np.percentile(data,[10,50,90],axis=0)*1000,2).tolist())
 print('Sleeve spans',[(k,len(b),b[0],b[-1]) for k,b in sleeve.items()])
 for name,idx in [('Brush',32),('Refuel',97),('Driver',4),('Climb',15),('Bench',12)]:
    frame=readclip(name,idx)
    trans=transforms(frame)
    v=m.pose(trans)
    for s,b in sleeve.items():
        i,j,k,l=np.array(b).T
        a=np.cross(v[j]-v[i],v[k]-v[i]);c=np.cross(v[k]-v[i],v[l]-v[i])
        cross=np.sum(a*c,axis=1)/(np.linalg.norm(a,axis=1)*np.linalg.norm(c,axis=1))
        dim=np.where(cross<0.)[0]
        print(name,s,'inverted quads',len(dim),'worst',round(float(np.min(cross)),2),'vert',i[dim][:10],'shortest interval',np.min(np.linalg.norm(v[i]-v[l],axis=1)))
        if name=='Brush':
            centre=np.asarray((trans['lowerarm_'+s]@base['lowerarm_'+s]).translation)
            from mathutils.bvhtree import BVHTree
            tree=BVHTree.FromPolygons(v.tolist(),b)
            pairs=tree.overlap(tree)
            print('nonadjacent self-contact',len([1 for n,t in pairs if n<t and not set(b[n]).intersection(b[t])]))
 print('done')
analyse(d/'Training17D.fbx')
if (w/'Training17E.fbx').is_file():analyse(w/'Training17E.fbx')
