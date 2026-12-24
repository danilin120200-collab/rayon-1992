"""Author ten custom nail plates directly on the exported Victor hand in Blender.
Run in Blender background mode. Values are centimetres in UE socket space.
"""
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

m=source(w.parent/'fit17C'/'Body17.fbx')
print('Source',len(m.data.vertices),m.dimensions,[i.name for i in m.data.materials])
out={}
def nail(name,d,thumb,small):
    b=base[name].inverted()
    idx=m.vertex_groups[name].index
    local=[b@v.co for v in m.data.vertices]
    mask=set(v.index for v in m.data.vertices if any(g.group==idx and g.weight>.3 for g in v.groups))
    faces=[tuple(f.vertices)for f in m.data.polygons if all(i in mask for i in f.vertices)]
    pts=np.array([[d*v.x,-d*v.y,d*v.z]for v in local])
    tree=BVHTree.FromPolygons(pts.tolist(),faces)
    # Mirror the skin, not the offset. Victor has subtly different left/right hands.
    cloud=pts[list(mask)]
    length=cloud[:,0].max()
    strip=cloud[(cloud[:,0]>.46*length)&(cloud[:,0]<.78*length)]
    centre=(strip[:,2].max()+strip[:,2].min())*.5
    half=(strip[:,2].max()-strip[:,2].min())*(.263 if small else .29)
    width_steps=12
    verts=[]; tris=[]
    # Cuticle, translucent crescent, nail bed and narrow keratin edge in linear values.
    skin=(.365,.143,.087)
    cuticle=(.274,.096,.061)
    base_col=(.424,.174,.125)
    pale=(.548,.294,.206)
    bed=(.467,.203,.151)
    tip=(.598,.355,.239)
    bands=[(.0,skin),(.034,cuticle),(.076,base_col),(.108,pale),(.176,bed),(.29,bed),(.44,bed),
           (.6,bed),(.75,bed),(.856,bed),(.9,base_col),(.936,tip),(.98,tip),(1.,skin)]
    normals=[]
    for i,(u,c) in enumerate(bands):
        for j in range(width_steps+1):
            t=2*j/width_steps-1
            r=abs(t)
            width=.83+.17*math.sin(math.pi*u)**.5
            z=centre+half*t*width
            x=length*((.296 if thumb else .334)+(.592 if thumb else .528)*u+.085*(1-2*u)*t*t-.024*(u>.87)*r**6)
            a,n,k,dist=tree.ray_cast(V((x,2.4,z)),V((0.,-1.,0.)),4.8)
            assert a is not None,(name,x,z,length,centre,half)
            # Fit the perimeter below the epidermis. Avoid floating quads when fingers flex.
            alpha=min(1.,u*18.,(1.-u)*25.,(1.-r)*7.)
            relief=-.021+.06*alpha+.023*(1-t*t)*math.sin(math.pi*u)+.0018*math.cos(19*t)
            v=np.array([a.x,a.y+relief,a.z])*d
            tint=.88+.12*(1.-r*r)
            color=[max(.0,min(1.,x*tint)) for x in c]
            if j in (0,width_steps):color=list(cuticle)
            verts.append([*v,0.,0.,0.,u,.5+.5*t,*color])
            if j and i:
                e=len(verts)-1
                w=width_steps+1
                tris.extend([[e-w-1,e-w,e],[e-w-1,e,e-1]])
    normals=np.zeros((len(verts),3))
    xyz=np.array(verts)[:,:3]
    for tri in tris:
        a,b,c=xyz[tri]
        n=np.cross(b-a,c-a)
        if n[1]*d<0:tri.reverse();n=-n
        normals[tri]+=n
        # The static mesh builder expects UE clockwise winding.
        tri.reverse()
    for v,n in zip(verts,normals):
        v[3:6]=n/max(1e-8,np.linalg.norm(n))
        assert np.isfinite(v).all()
    out[name]=([list(map(float,v)) for v in verts],tris)
    print(name,len(verts),len(tris),'width mm',round(2*half*10,1),'socket extent',np.ptp(xyz,axis=0).round(2))
for s,d in [('l',1),('r',-1)]:
    for finger in ['index','middle','ring','pinky','thumb']:
        nail(finger+'_03_'+s,d,finger=='thumb',finger=='pinky')
(w/'nails.json').write_text(json.dumps(out,allow_nan=False,separators=(',',':')),'utf8')
