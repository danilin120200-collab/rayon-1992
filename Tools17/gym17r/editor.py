"""Loaded-world install. Parent compiles the HUD/driver and saves Block."""
from pathlib import Path
import runpy,json
HERE=Path(__file__).resolve().parent
CLIPS=('LockerTakeR','LockerStoreR','GloveRopesR','GlovePartnerR')

def run():
 import unreal as u
 assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Street/Block.Block'
 edit=u.get_editor_subsystem(u.EditorActorSubsystem)
 by={actor.get_actor_label():actor for actor in edit.get_all_level_actors()}
 E=u.EditorAssetLibrary
 report=dict(clips={},props={})
 upload=runpy.run_path(str(HERE.parent/'denis17p'/'editor.py'))['clips']
 upload.__globals__.update(dict(HERE=HERE,CLIPS=CLIPS))
 upload(u,report)
 make=runpy.run_path(str(HERE.parent/'people17q'/'editor.py'))['make']
 make.__globals__['here']=HERE
 hide=E.load_asset('/Game/Surface/M_FighterLeather09')
 assert hide
 def actor(key,location):
  found=by.get(key)
  if not found:
   found=edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*location),u.Rotator())
   found.set_actor_label(key)
   found.set_editor_property('tags',[u.Name(key)])
  found.modify()
  c=found.static_mesh_component
  c.modify()
  c.set_mobility(u.ComponentMobility.MOVABLE)
  return found,c
 for name,definition in json.loads((HERE/'gear.json').read_text('utf8')).items():
  label={'Bundle17R':'Bundle17Q','Plate17R':'Plate17Q'}.get(name,name)
  item,c=actor(label,(0.,0.,-2700.))
  mesh=make(u,definition,name,hide)
  c.set_static_mesh(mesh)
  c.set_material(0,hide)
  c.set_collision_profile_name('NoCollision')
  item.set_actor_enable_collision(False)
  item.set_actor_hidden_in_game(name!='Plate17R')
  if name=='Plate17R':
   door=by['Locker28_250']
   item.set_actor_location_and_rotation(door.get_actor_location(),door.get_actor_rotation(),False,True)
   if item.get_attach_parent_actor()!=door:
    k=u.AttachmentRule.KEEP_WORLD
    assert item.attach_to_actor(door,u.Name('None'),k,k,k,False)
   assert item.get_attach_parent_actor()==door
  assert c.static_mesh==mesh
  report['props'][label]=mesh.get_path_name()

 # Use a simple query shape following the same track as the skeletal mesh.
 # It must never affect mirrors, shots, lighting or the camera boom.
 pos=(-1720.,12670.,158.39)
 item,c=actor('PartnerCollider17R',pos)
 cylinder=E.load_asset('/Engine/BasicShapes/Cylinder')
 assert cylinder
 c.set_static_mesh(cylinder)
 item.set_actor_location(u.Vector(*pos),False,True)
 item.set_actor_scale3d(u.Vector(.62,.62,1.75))
 item.set_actor_hidden_in_game(True)
 item.set_actor_enable_collision(True)
 c.set_cast_shadow(False)
 c.set_editor_property('generate_overlap_events',False)
 c.set_collision_profile_name('BlockAllDynamic')
 c.set_collision_enabled(u.CollisionEnabled.QUERY_ONLY)
 response=type(c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN))
 print('17R Response flags',response,dir(response))
 c.set_collision_response_to_all_channels(response.ECR_IGNORE)
 c.set_collision_response_to_channel(u.CollisionChannel.ECC_PAWN,response.ECR_BLOCK)
 assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN)==response.ECR_BLOCK
 assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_CAMERA)==response.ECR_IGNORE
 assert c.get_collision_enabled()==u.CollisionEnabled.QUERY_ONLY
 report['collider']=item.get_path_name()
 (HERE/'installed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print('17R Gym installed',len(report['clips']),len(report['props']),report['collider'])
