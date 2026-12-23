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
skin=Skin(source(w.parent/'fit17C'/'Body17.fbx'))
head=Skin(source(w.parent/'fit17C'/'Face17.fbx'))
clothes={label:Skin(source(path/('Training17.fbx' if label=='B' else 'Training17'+label+'.fbx'))) for label,path in [('E',w.parent/'fit17e'),('I',w)]}
for label,m in clothes.items():
    print(label,'vertices',len(m.v),'polys',len(m.faces),'bones',len(m.rig),'materials',len(m.m.data.materials))
    assert len(m.rig)==341 and len(m.m.data.materials)==9
    for b in ['pelvis','neck_01','clavicle_l','upperarm_l','hand_r']:
        assert (base[b].translation-m.rig[b].head_local).length<.003,b
# Classify visible nape and sleeves in source rest pose. Ignore intentional
# exposed skin above the neckband or below the cuff.
def select(h):
    x,y,z=h
    if y>1.3 and z<159.7:return 'nape'
    if y<1.3 and z<156.:return 'collar'
def hand(h):
    x,y,z=h
    side='l' if x>0 else 'r'
    p=base['lowerarm_'+side].translation
    q=base['hand_'+side].translation
    if abs(x)>20. and z>93. and (h-q).dot((p-q).normalized())>3.1:return 'sleeve'
def classified(body,category):
    labels={}
    for i,v in enumerate(body.v):
        k=category(V(v[:3]))
        if k:labels.setdefault(k,[]).append(i)
    return labels
regions=[(head,classified(head,select)),(skin,classified(skin,hand))]
print('sample vertex counts',[(k,len(v)) for _,keys in regions for k,v in keys.items()])
def diameter(m):
    # Perpendicular sections through the folded fabric, without raised piping.
    polys=[f for f,poly in zip(m.faces,m.m.data.polygons) if m.m.data.materials[poly.material_index].name.startswith('Jacket17')]
    bvh=BVHTree.FromPolygons(m.v[:,:3].tolist(),polys)
    out={}
    for side in ['l','r']:
        a=base['upperarm_'+side].translation
        b=base['lowerarm_'+side].translation
        c=base['hand_'+side].translation
        for start,end,t in [(a,b,20),(a,b,24),(b,c,8),(b,c,17)]:
            axis=(end-start).normalized()
            centre=start+axis*t
            x=axis.cross(V((0,0,1))).normalized()
            y=x.cross(axis).normalized()
            d=[]
            for theta in np.arange(0.,math.pi*2,math.pi/60):
                unit=x*math.cos(theta)+y*math.sin(theta)
                hit=bvh.ray_cast(centre+unit*10.,-unit,10.)[0]
                assert hit is not None
                d.append((hit-centre).length)
            diam=np.array(d[:60])+np.array(d[60:])
            out[side+str(t)]=round(float(np.mean(diam)),3)
    return out
report={'diameter_cm':{k:diameter(m) for k,m in clothes.items()},'poses':[]}
print(report['diameter_cm'])
# Count only nonadjacent pairs inside the upper sleeve, excluding raised
# piping, the axilla and the remote parts of the garment.
def patch(m):
    include=set()
    for side in ['l','r']:
        p=base['upperarm_'+side].translation
        q=base['lowerarm_'+side].translation
        u=np.array((q-p).normalized())
        offset=m.v[:,:3]-np.array(p)
        d=offset@u
        rr=np.linalg.norm(offset-d[:,None]*u,axis=1)
        include.update(np.where((d>9.) & (d<21.) & (rr<9.5) & (np.abs(m.v[:,0])>21.))[0])
    return [f for f,poly in zip(m.faces,m.m.data.polygons) if m.m.data.materials[poly.material_index].name.startswith('Jacket17') and all(i in include for i in f)]
patches={k:patch(m) for k,m in clothes.items()}
def count(m,key,trans):
    faces=patches[key]
    tree=BVHTree.FromPolygons(m.pose(trans).tolist(),faces)
    return sum(1 for i,j in tree.overlap(tree) if i<j and not set(faces[i]).intersection(faces[j]))
def visibility(trans,label):
    # Count sampled skin vertices with an unobstructed line to the outside of
    # the garment along at least one of the tested view directions.
    row={'sample':label,'upper_sleeve_intersections':{k:count(m,k,trans) for k,m in clothes.items()}}
    cloth_trees={k:BVHTree.FromPolygons(m.pose(trans).tolist(),m.faces) for k,m in clothes.items()}
    obstructions=[BVHTree.FromPolygons(body.pose(trans).tolist(),body.faces) for body,_ in regions]
    for body,keys in regions:
        verts=body.pose(trans)
        for part,ids in keys.items():
            if part=='nape':dirs=[(0,1,.42),(.7,1,.45),(-.7,1,.45),(0,.57,1)]
            elif part=='collar':dirs=[(0,-1,.29),(.7,-1,.27),(-.7,-1,.27)]
            else:dirs=[(0,-1,0),(0,1,0),(1,0,0),(-1,0,0)]
            row[part]={}
            sights=[]
            for idx in ids:
                for direction in dirs:
                    direction=V(direction).normalized()
                    p=V(verts[idx])+direction*.006
                    if any(tree.ray_cast(p,direction,150.)[0] is not None for tree in obstructions):continue
                    sights.append((idx,p,direction))
            for k,tree in cloth_trees.items():
                points=sorted(set(idx for idx,p,direction in sights if tree.ray_cast(p,direction,150.)[0] is None))
                row[part][k]=len(points)
                if k=='E' and points:
                    print(part,'uncovered E',body.v[points[:9],:3].round(1))
    print(row,flush=True)
    report['poses'].append(row)
visibility(transforms(rig.mesh),'rest')
for name in ['Sergey','Andrey','Grigory','Yura']:
    frames=json.loads((w.parent/'crowd17f'/('keys_'+name+'F.json')).read_text('utf8'))
    for i in sorted(set([0,len(frames)//3,2*len(frames)//3])):
        visibility(transforms(frames[i]),name+'-'+str(i))
for key in ['Gasp_Rest','Gasp_Walk','Gasp_Run','Gasp_TurnL','Crouch','Jump','StairsUp','Box','Driver','Greet','Take','Bench']:
    frames=rig.read('keys_'+key)
    for i in sorted(set([0,len(frames)//3,2*len(frames)//3])):
        visibility(transforms(frames[i]),key+'-'+str(i))
for key in ['ClimbC','BrushC','RefuelC','RadioC','WashC','DriverC','BenchC','GiveC','VaultC','SofaC','JumpC','FallC','LandC','CrouchC','CrouchWalkC','BoardC','BoardRC','BuyC','ReturnC','TakeC']:
    folder='act17e' if key in ['ClimbC','BrushC','RefuelC','SofaC'] else 'act17c'
    frames=json.loads((w.parent/folder/('keys_'+key+'.json')).read_text('utf8'))
    for i in sorted(set([0,len(frames)//3,len(frames)//2,2*len(frames)//3]+([32] if key=='BrushC' else []))):
        visibility(transforms(frames[i]),key+'-'+str(i))
(w/'outerI.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
