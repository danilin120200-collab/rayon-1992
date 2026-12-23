"""Bake the calibrated interaction tracks from work/act17c/actions.py.
Studio script for the game, intentionally independent of Live Link.
No modification of existing Preview tracks. Output names all end in C.
"""
def bake_interactions17c(work,log):
 import json,math
 import unreal as ue
 from pathlib import Path
 here=Path(work)/'act17c'
 rig=json.loads((Path(work)/'motion17'/'rig17.json').read_text('utf8'))
 mesh,skeleton=rig['mesh'],rig['skeleton']
 report=json.loads((here/'ContactsC.json').read_text('utf8'))
 e=ue.EditorAssetLibrary
 body=e.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
 assert body and 'Rayon1992' in ue.Paths.get_project_file_path()
 skel=body.get_editor_property('skeleton')
 target='/Game/Motion17/'
 settings=ue.AnimPoseEvaluationOptions()
 settings.optional_skeletal_mesh=body
 settings.should_retarget=True
 log('ACT17C BEGIN',len(report),skel.get_path_name())
 files={}
 for name,metrics in report.items():
  assert name.isalnum() and name.endswith('C')
  data=json.loads((here/('keys_'+name+'.json')).read_text('utf8'))
  count=len(data)-1
  assert count==metrics['n'] and count>0
  hz=60 if name in ('BoardC','BoardRC') and count==60 else 30
  stem='A17_'+name
  path=target+stem
  if e.does_asset_exist(path):
   seq=e.load_asset(path)
  else:
   factory=ue.AnimSequenceFactory()
   factory.target_skeleton=skel
   factory.preview_skeletal_mesh=body
   seq=ue.AssetToolsHelpers.get_asset_tools().create_asset(stem,target.rstrip('/'),ue.AnimSequence,factory)
  assert seq and seq.get_editor_property('skeleton')==skel,name
  ctrl=seq.get_editor_property('controller')
  ctrl.open_bracket('Author hand contact '+name,False)
  try:
   ctrl.remove_all_bone_tracks(False)
   ctrl.set_frame_rate(ue.FrameRate(hz,1),False)
   ctrl.set_number_of_frames(ue.FrameNumber(count),False)
   for bone in data[0]:
    assert ctrl.add_bone_curve(bone,False),bone
    poses=[];rot=[];scales=[]
    for frame in data:
     q=frame[bone][3:7]
     norm=math.sqrt(sum(v*v for v in q))
     assert abs(norm-1)<1e-4,(bone,norm)
     if bone=='pelvis':
      p=[frame[bone][i]+skeleton[bone][i]-mesh[bone][i] for i in range(3)]
     else:p=skeleton[bone][:3]
     poses.append(ue.Vector(*p))
     rot.append(ue.Quat(*(v/norm for v in q)))
     scales.append(ue.Vector(1.,1.,1.))
    assert ctrl.set_bone_track_keys(bone,poses,rot,scales,False),bone
  finally:ctrl.close_bracket(False)
  seq.set_editor_property('enable_root_motion',False)
  seq.set_editor_property('force_root_lock',True)
  seq.set_preview_skeletal_mesh(body)
  assert abs(seq.get_play_length()-count/hz)<.001,(name,seq.get_play_length(),count/hz)
  assert e.save_loaded_asset(seq,False),path
  # Read decoded poses to detect transforms silently lost in the engine.
  probes=[]
  for key in (0,count//2,count):
   pose=seq.get_anim_pose_at_frame(key,settings)
   err=0
   for bone in ('pelvis','hand_l','hand_r','index_03_r','foot_l','foot_r'):
    q=pose.get_bone_pose(bone).rotation
    val=(q.x,q.y,q.z,q.w)
    assert all(math.isfinite(a) for a in val)
    dot=abs(sum(a*b for a,b in zip(val,data[key][bone][3:7])))
    err=max(err,math.degrees(2*math.acos(min(1.,dot))))
   probes.append(round(err,4))
  files[name]=dict(asset=path,rate=hz,frames=count,seconds=round(seq.get_play_length(),5),rotationDeltaMaxDeg=probes)
  log('ACT17C SAVED',name,count,hz,probes)
 (here/'BakedC.json').write_text(json.dumps(files,indent=2)+'\n',encoding='utf8')
 log('ACT17C COMPLETE',len(files))
bake_interactions17c(scratch,print)
