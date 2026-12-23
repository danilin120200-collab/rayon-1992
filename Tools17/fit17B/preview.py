"""Software orthographic depth check. Render actual exported triangles from three angles."""
import bpy,numpy as np,math,json
from pathlib import Path
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
w=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
palette=json.loads((w/'palette.json').read_text('utf8'))
verts=[];polys=[];colors=[]
for name in ('Training17','Body17','Face17'):
    bpy.ops.import_scene.fbx(filepath=str(w/(name+'.fbx')),use_anim=False,ignore_leaf_bones=False,automatic_bone_orientation=False)
    m=next(a for a in bpy.context.selected_objects if a.type=='MESH')
    n=len(verts)
    verts.extend([m.matrix_world@v.co*100 for v in m.data.vertices])
    for f in m.data.polygons:
        polys.append(tuple(i+n for i in f.vertices))
        if name=='Training17':
            c=palette[m.data.materials[f.material_index].name]
        elif name=='Face17':c=[.54,.32,.23,1]
        else:c=[.96,.28,.13,1]
        colors.append(c[:3])
tree=BVHTree.FromPolygons(verts,polys)
D=V((-.54,-.68,.74)).normalized()
width=480
height=748
image=np.zeros((height,width*3,4),dtype='float32')
image[:,:]=[.27,.28,.32,1.]
for vi,angle in enumerate([0.,1.26,3.54]):
    right=V((math.cos(angle),math.sin(angle),0))
    eye=V((math.sin(angle),-math.cos(angle),.056)).normalized()
    up=eye.cross(right)
    pos=eye*180+V((0,0,94))
    for j in range(height):
        row=pos+up*((j-height/2)*.264)-right*(width/2*.264)
        for i in range(width):
            p,n,idx,d=tree.ray_cast(row+right*(i*.264),-eye)
            if p is None:continue
            k=.46+.64*abs(D.dot(n))+.26*abs(eye.dot(n))
            image[j,i+vi*width,:3]=[v*k for v in colors[idx]]
out=bpy.data.images.new('Rest pose',width=width*3,height=height,float_buffer=True)
out.pixels.foreach_set(image.ravel())
out.filepath_raw=str(w/'preview.png');out.file_format='PNG';out.save()
print('Rendered',len(verts),len(polys))
