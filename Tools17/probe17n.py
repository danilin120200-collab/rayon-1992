import unreal as u
from pathlib import Path
w=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.parent/'work'
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
with (w/'probe17n.txt').open('w',encoding='utf8') as fp:
 for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors():
  if any(str(t).startswith(('Locker01','Locker19','MH17.Hero','Locker10','Locker29','Kit17F_Misha','MH17F_Misha')) for t in a.tags):
   print(a.get_actor_label(),a.tags,a.get_actor_location(),a.get_actor_rotation(),a.get_actor_scale3d(),file=fp)
   for c in a.get_components_by_class(u.SkeletalMeshComponent):
    print(c.get_name(),c.get_editor_property('component_tags'),c.get_editor_property('relative_location'),c.get_editor_property('relative_rotation'),c.get_skinned_asset().get_name() if c.get_skinned_asset() else '-',file=fp)
 print('OK',file=fp)
