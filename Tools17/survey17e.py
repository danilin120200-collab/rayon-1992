from pathlib import Path
w=Path(__file__).parent
import bpy,json,sys,numpy as np
from mathutils import Vector
sys.path.insert(0,str(w/'motion17'))
import rig
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=str(w/'fit17C/Face17.fbx'),use_anim=False,ignore_leaf_bones=False,automatic_bone_orientation=False)
m=max((a for a in bpy.context.selected_objects if a.type=='MESH'),key=lambda a:len(a.data.vertices))
pts=np.array([v.co[:] for v in m.data.vertices])
p,q=rig.fk(rig.mesh,"head",{})
print("HEAD",p,q,pts.min(0),pts.max(0))
for i in m.find_armature().data.bones:
 if i.name in ('head','FACIAL_L_Eye','FACIAL_R_Eye','FACIAL_L_Ear','FACIAL_C_NoseTip'):
    print(i.name,i.head_local)
np.save(w/'fit17C/faceSurvey17.npy',pts)
