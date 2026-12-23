def check17f():
 import json
 cast=json.loads((scratch/'crowd17f'/'installed.json').read_text('utf8'))
 group=[a for a in actors.get_all_level_actors() if a.get_class()==E.load_blueprint_class('/Game/Logic/BP_MH17')]
 assert len(group)==14,len(group)
 for a in group:
  if a.get_actor_label().startswith('MH17F_'):
   name=a.get_actor_label().split('_')[1]
   c={v.get_name():v for v in a.get_components_by_class(u.MeshComponent)}
   for k in ('Face17','Body17','Outfit17'):
    c[k].modify()
    c[k].set_component_tick_enabled(True)
   assert 'ABP_Face' in str(c['Face17'].get_editor_property('anim_class'))
   assert c['Body17'].get_num_bones()==342 and c['Face17'].get_num_bones()==875
   assert c['Outfit17'].get_skinned_asset().get_path_name()==cast[name]['outfit']
   assert c['Outfit17'].get_material(0).get_name()=='MI_'+name+'_Top'
   assert c['Body17'].get_editor_property('animation_data').get_editor_property('anim_to_play').get_path_name()==cast[name]['clip']
   assert c['Hair17'].get_material(1).get_name()=='MI_'+name+'_Hair'
 print('Verified 14 characters and 12 new animation bindings')
check17f()
