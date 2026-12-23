"""FBX geometry diagnostic. This is not a render from Unreal."""
from pathlib import Path
w=Path(__file__).parent
exec((w/'qualityD.py').read_text('utf8').split('def select(h)')[0])
palette=json.loads((w/'paletteD.json').read_text('utf8'))
D=V((-.54,-.68,.74)).normalized()
width=360
height=300
image=np.zeros((height*2,width*4,4),dtype='float32')
image[:,:]=[.27,.28,.32,1.]
# A small ROI on the posterior neck in bind space. Unlike a connected-
# component count this test also detects tabs of skin touching the neckline.
from mathutils.geometry import barycentric_transform
islands={}
for vi,(clip,idx,angle) in enumerate([('Gasp_Rest',0,3.98),('Gasp_Run',0,3.14),('Gasp_Walk',40,4.0),('Gasp_TurnL',20,0.)]):
    frame=rig.read("keys_"+clip)[idx]
    trans=transforms(frame)
    cent=matrix(frame,'neck_01',{}).translation
    right=V((math.cos(angle),math.sin(angle),0))
    eye=V((math.sin(angle),-math.cos(angle),.47)).normalized()
    up=eye.cross(right)
    pos=eye*180+cent
    for ci,(label,cloth) in enumerate(clothes.items()):
        verts=[];polys=[];colors=[]
        for body in (head,cloth):
            offset=len(verts)
            verts.extend(body.pose(trans).tolist())
            for f,poly in zip(body.faces,body.m.data.polygons):
                polys.append(tuple(i+offset for i in f))
                c=[.78,.30,.13] if body==head else palette[body.m.data.materials[poly.material_index].name.split('.')[0]][:3]
                colors.append(c)
        bvh=BVHTree.FromPolygons(verts,polys)
        visible=np.zeros((height,width),dtype=bool)
        for j in range(height):
            row=pos+up*((j-height/2)*.098)-right*(width/2*.098)
            for i in range(width):
                p,n,idx,d=bvh.ray_cast(row+right*(i*.098),-eye)
                if p is None:continue
                if idx<len(head.faces):
                    a,b,c=head.faces[idx]
                    skin=barycentric_transform(p,V(verts[a]),V(verts[b]),V(verts[c]),
                        V(head.v[a,:3]),V(head.v[b,:3]),V(head.v[c,:3]))
                    visible[j,i]=skin.y>1.3 and skin.z<159.7
                k=.46+.64*abs(D.dot(n))+.26*abs(eye.dot(n))
                image[j+(1-ci)*height,i+vi*width,:3]=[v*k for v in colors[idx]]
        islands.setdefault(clip,{})[label]=int(visible.sum())
        ys,xs=np.where(visible)
        if len(ys):print(clip,label,'hits',len(ys),xs.min(),xs.max(),ys.min(),ys.max())
        image[ys+(1-ci)*height,xs+vi*width,:3]=[1.,0.,1.]
print('Visible nape under collar in pixels',islands)
(w/'NapeCheckD.json').write_text(json.dumps(islands,indent=2)+'\n','utf8')
out=bpy.data.images.new('Neck',width=width*4,height=height*2,float_buffer=True)
out.pixels.foreach_set(image.ravel())
out.filepath_raw=str(w/'inspectD.png');out.file_format='PNG';out.save()
