"""Invoke from a Rayon1992 UE Python commandlet:
exec(compile((Path(scratch)/'car17i'/'bake.py').read_text('utf8'),'car17i','exec'),{'scratch':scratch})
Only touches existing local rotation tracks, with all durations and untouched bones preserved.
"""
def bake_car17i(work,log):
 import json,math
 from pathlib import Path
 import unreal as ue
 here=Path(work)/'car17i'
 tracks=json.loads((here/'car_tracks.json').read_text('utf8'))
 rig=json.loads((Path(work)/'motion17'/'rig17.json').read_text('utf8'))
 skeleton=rig['skeleton']
 e=ue.EditorAssetLibrary
 body=e.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
 assert body and 'Rayon1992' in ue.Paths.get_project_file_path()
 skel=body.get_editor_property('skeleton')
 expected={'BoardC':(60,60),'BoardRC':(60,60),'DriverC':(60,30),'RadioC':(17,30)}
 assert set(tracks)==set(expected)
 assets={}
 settings=ue.AnimPoseEvaluationOptions()
 settings.optional_skeletal_mesh=body
 settings.should_retarget=True
 for name,(count,hz) in expected.items():
  path='/Game/Motion17/A17_'+name
  seq=e.load_asset(path)
  assert seq and seq.get_editor_property('skeleton')==skel,name
  assert abs(seq.get_play_length()-count/hz)<.001,name
  assert len(tracks[name])==(21 if name=='RadioC' else 6)
  for b,keys in tracks[name].items():
   assert b in skeleton and len(keys)==count+1
   assert b.startswith('thumb_') or (name=='RadioC' and b.endswith('_r') and b.startswith(('hand','lowerarm','upperarm','index','middle','ring','pinky')))
   assert all(len(q)==4 and abs(sum(v*v for v in q)-1)<1e-5 for q in keys)
  assets[name]=seq
 report={}
 for name,(count,hz) in expected.items():
  seq=assets[name]
  ctrl=seq.get_editor_property('controller')
  ctrl.open_bracket('17i steering and FM release '+name,False)
  try:
   for b,keys in tracks[name].items():
    poses=[ue.Vector(*skeleton[b][:3]) for _ in keys]
    rots=[ue.Quat(*q) for q in keys]
    scales=[ue.Vector(1.,1.,1.) for _ in keys]
    assert ctrl.set_bone_track_keys(b,poses,rots,scales,False),(name,b)
  finally:ctrl.close_bracket(False)
  assert abs(seq.get_play_length()-count/hz)<.001
  probes=[]
  for key in sorted({0,1,count//2,count-1,count}):
   pose=seq.get_anim_pose_at_frame(key,settings)
   worst=0.
   for b,keys in tracks[name].items():
    q=pose.get_bone_pose(b).rotation
    val=(q.x,q.y,q.z,q.w)
    assert all(math.isfinite(x) for x in val)
    dot=abs(sum(x*y for x,y in zip(val,keys[key])))
    worst=max(worst,math.degrees(2*math.acos(min(1.,dot))))
   probes.append(round(worst,4))
  assert max(probes)<2.0,(name,probes)
  report[name]=dict(asset=seq.get_path_name(),rate=hz,frames=count,changedTracks=list(tracks[name]),rotationDeltaMaxDeg=probes)
  log('CAR17I CHECK',name,probes)
 for name,seq in assets.items():
  assert e.save_loaded_asset(seq,False),name
  log('CAR17I SAVED',name)
 (here/'BakedI.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
 log('CAR17I COMPLETE',len(assets))
if 'scratch' in globals():bake_car17i(scratch,print)
