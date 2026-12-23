def verify_wire_map():
 import json
 info=json.loads((scratch/'homes17f'/'installed.json').read_text('utf8'))['actors']
 final=json.loads((scratch/'wire17g'/'installed.json').read_text('utf8'))
 old={a.get_actor_label():a for a in actors.get_all_level_actors()}
 assert len(info)==len(final)==20
 count=0
 for a in info:
  m=old[a['name']].static_mesh_component
  assert m.static_mesh.get_path_name()==final[a['name']]
  if a['room_slots']:
   m=old[a['parent']].static_mesh_component
   count+=1
   for i in a['room_slots']:
    assert 'M_Room17F' in m.get_material(i).get_name(),(a['name'],i,m.get_material(i))
 assert count==13,count
 print('Building bindings',len(info),'with room material',count)
verify_wire_map()
