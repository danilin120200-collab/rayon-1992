"""Build AnimSequences without retaining editor-only plugin dependencies.
Input keys use calibrated component geometry, converted to shared skeleton conventions.
"""
from pathlib import Path
import sys
import unreal as u
import json
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from rig import *
E=u.EditorAssetLibrary
body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
dest=body.get_editor_property('skeleton')
assert 'Motion17' in u.Paths.get_project_file_path()
target='/Game/Motion17/'
settings=u.AnimPoseEvaluationOptions()
settings.optional_skeletal_mesh=body
settings.should_retarget=True
def decode(x):
    a,b=x.translation,x.rotation
    return [float(k) for k in (a.x,a.y,a.z,b.x,b.y,b.z,b.w)]
def bake(name,fs):
    n=len(fs)-1
    print('BAKE17',name,n)
    path=target+'A17_'+name
    if E.does_asset_exist(path):
        a=E.load_asset(path)
    else:
        fac=u.AnimSequenceFactory()
        fac.target_skeleton=dest
        fac.preview_skeletal_mesh=body
        a=u.AssetToolsHelpers.get_asset_tools().create_asset('A17_'+name,target.rstrip('/'),u.AnimSequence,fac)
    assert a and a.get_editor_property('skeleton')==dest,name
    c=a.get_editor_property('controller')
    c.open_bracket('Motion 0.17',False)
    try:
        c.remove_all_bone_tracks(False)
        c.set_frame_rate(u.FrameRate(30,1),False)
        c.set_number_of_frames(u.FrameNumber(n),False)
        for b in bones:
            assert c.add_bone_curve(b,False),b
            pos=[];rot=[];scl=[]
            for frame in fs:
                p=frame[b][:3];q=frame[b][3:7]
                # This skeleton uses AnimationRelative on the pelvis. UE adds
                # Victor's mesh ref pose minus the shared base ref pose at runtime.
                if b=='pelvis':p=add(p,sub(skeleton[b][:3],mesh[b][:3]))
                else:p=skeleton[b][:3]
                pos.append(u.Vector(*p))
                rot.append(u.Quat(*unit(q)))
                scl.append(u.Vector(1.,1.,1.))
            assert c.set_bone_track_keys(b,pos,rot,scl,False),b
    finally:
        c.close_bracket(False)
    a.set_editor_property('enable_root_motion',False)
    a.set_editor_property('force_root_lock',True)
    a.set_preview_skeletal_mesh(body)
    assert abs(a.get_play_length()-n/30)<.001,(a.get_play_length(),n/30)
    assert E.save_loaded_asset(a,False)
    pose=a.get_anim_pose_at_frame(0,settings)
    actual={b:decode(pose.get_bone_pose(b)) for b in bones}
    print('CHECK17',name,look(actual))
    print('PEL17',actual['pelvis'][:3],fs[0]['pelvis'][:3])
    return a
if (here/'jobs17.json').exists():
    for name in read('jobs17'):
        bake(name,read('keys_'+name))
else:
    for name,src in [('Idle','Stand_Idle_Loop'),('Walk','Walk_Loop_F'),('Run','Run_Loop_F')]:
        fs=[convert(f) for f in read(src)['keys']]
        bake(name,fs)
print('COMPLETE17')
if (here/'staged17.json').exists():
    print('GASP17 extracting locally staged samples')
    try:
        import source17
        source17.export(dest,body,bake)
    except Exception:
        import traceback
        print('GASP17',traceback.format_exc())
