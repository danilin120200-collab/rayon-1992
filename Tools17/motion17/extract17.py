"""Pull uncompressed local transformations from installed MetaHuman 5.9 animation examples.
Run only in the throwaway Motion17 editor project. No changes to imported assets.
"""
import unreal as u
from pathlib import Path
import json
here=Path(__file__).resolve().parent
E=u.EditorAssetLibrary
body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
dest=body.get_editor_property('skeleton')
ref=dest.get_reference_pose()
def decode(x):
    a,b,c=x.translation,x.rotation,x.scale3d
    return [float(k) for k in (a.x,a.y,a.z,b.x,b.y,b.z,b.w,c.x,c.y,c.z)]
def write(name,obj):
    (here/(name+'.json')).write_text(json.dumps(obj,separators=(',',':'),allow_nan=False),encoding='utf8')
mod=u.SkeletonModifier()
assert mod.set_skeletal_mesh(body)
bones=list(map(str,mod.get_all_bone_names()))
parents={b:str(mod.get_parent_name(b)) for b in bones}
rig={b:decode(mod.get_bone_transform(b)) for b in bones}
write('rig17',dict(parents=parents,bones=bones,mesh=rig,skeleton={b:decode(ref.get_bone_pose(b)) for b in bones}))
print('BONES17',len(bones),bones[:8])
settings=u.AnimPoseEvaluationOptions()
settings.extract_root_motion=False
settings.incorporate_root_motion_into_pose=True
print('SETTINGS',settings)
for p in sorted(E.list_assets('/Game/Import17'),key=lambda p:('Loop' not in p,p)):
    a=E.load_asset(p)
    name=a.get_name().replace('AS_MH_Neutral_','')
    if 'Loop' not in name and '_F_' not in name: continue
    clipref=a.get_editor_property('skeleton').get_reference_pose()
    common=[b for b in bones if b in set(map(str,clipref.get_bone_names()))]
    n=round(a.get_play_length()*30)
    frames=[]
    for i in range(n+1):
        pose=a.get_anim_pose_at_frame(i,settings)
        frames.append({b:decode(pose.get_bone_pose(b)) for b in common})
    write(name,dict(clip=a.get_name(),fps=30,ref={b:decode(clipref.get_bone_pose(b)) for b in common},keys=frames))
    print('EXTRACT17',a.get_name(),n,len(common),frames[0]['root'][:3],frames[-1]['root'][:3])
