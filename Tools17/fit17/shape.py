from pathlib import Path
import bpy, math, sys, json, numpy as np
from mathutils import Vector
w=Path(__file__).parent
bpy.ops.wm.read_factory_settings(use_empty=True)
for nm in ['Body17','Face17','Suit17']:
 if not (w/(nm+'.fbx')).exists():continue
 bpy.ops.import_scene.fbx(filepath=str(w/(nm+'.fbx')),use_anim=False,ignore_leaf_bones=False,automatic_bone_orientation=False)
 body=next(a for a in bpy.context.selected_objects if a.type=='MESH')
 rig=body.find_armature()
 p=np.array([list(body.matrix_world @ v.co) for v in body.data.vertices])*100
 print('M',body.name,rig.name,len(p),len(body.data.polygons),len(rig.data.bones))
 print([m.name for m in body.data.materials])
 print('bounds',p.min(0),p.max(0))
 if nm=='Body17':
  for b in 'pelvis spine_01 spine_02 spine_03 spine_04 spine_05 neck_01 neck_02 clavicle_l upperarm_l lowerarm_l hand_l thigh_l calf_l foot_l ball_l'.split():
    bone=rig.data.bones[b]
    print(b,[round(i*100,3) for i in rig.matrix_world @ bone.head_local])
 for h in np.arange(0,195,5):
    q=p[(p[:,2]>=h)&(p[:,2]<h+5)&(p[:,0]>=0)]
    if not len(q):continue
    print(round(h,2),len(q),q.min(0).round(1),q.max(0).round(1),np.histogram(q[:,0],bins=np.arange(0,65,5))[0])
 np.save(w/(nm+'.npy'),p)

