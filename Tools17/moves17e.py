"""Rebake only the contact corrections. Pass scratch as in moves17c.py.
Requires existing 17c animations with matching counts, skeleton and duration.
Offline input: work/act17e/fit.py, depending on original act17c keys.
"""
def bake_interactions17e(work,log):
 import json,math
 import unreal as ue
 from pathlib import Path
 here=Path(work)/'act17e'
 rig=json.loads((Path(work)/'motion17'/'rig17.json').read_text('utf8'))
 mesh,skeleton=rig['mesh'],rig['skeleton']
 report=json.loads((here/'ContactsE.json').read_text('utf8'))
 e=ue.EditorAssetLibrary
 body=e.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
 assert body and 'Rayon1992' in ue.Paths.get_project_file_path()
 skel=body.get_editor_property('skeleton')
 target='/Game/Motion17/'
 settings=ue.AnimPoseEvaluationOptions()
 settings.optional_skeletal_mesh=body
 settings.should_retarget=True
 log('ACT17E BEGIN',len(report),skel.get_path_name())
 required={'ClimbC':30,'RefuelC':192,'SofaC':30,'BrushC':86}
 assert set(report)==set(required)
 files={}
 # Preflight all references before mutating any track.
 for name,count in required.items():
  seq=e.load_asset(target+'A17_'+name)
  assert seq and seq.get_editor_property('skeleton')==skel,name
  assert abs(seq.get_play_length()-count/30)<.001,name
  data=json.loads((here/('keys_'+name+'.json')).read_text('utf8'))
  assert len(data)==count+1==report[name]['n']+1
  assert len(data[0])>50 and 'hand_l' in data[0] and 'hand_r' in data[0]
  for frame in data:
   assert frame.keys()==data[0].keys()
   for b,row in frame.items():
    assert b in skeleton and len(row)>=7 and all(math.isfinite(x) for x in row)
    assert abs(sum(v*v for v in row[3:7])-1)<1e-4
 for name,metrics in report.items():
  assert name.isalnum() and name.endswith('C')
  data=json.loads((here/('keys_'+name+'.json')).read_text('utf8'))
  count=len(data)-1
  assert count==metrics['n'] and count>0
  hz=30
  path=target+"A17_"+name
  seq=e.load_asset(path)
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
  log('ACT17E SAVED',name,count,hz,probes)
 (here/'BakedE.json').write_text(json.dumps(files,indent=2)+'\n',encoding='utf8')
 log('ACT17E COMPLETE',len(files))
bake_interactions17e(scratch,print)
