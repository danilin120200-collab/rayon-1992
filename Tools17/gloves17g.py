def fit17g():
 global assets
 import json
 prev=assets
 here=scratch/'crowd17f'
 assets=here
 roster=json.loads((here/'installed.json').read_text('utf8'))
 items=json.loads((here/'kitG.json').read_text('utf8'))
 old={a.get_actor_label():a for a in actors.get_all_level_actors()}
 assert len(items)==12
 try:
  for k,rec in items.items():
   source=old[rec['src']].static_mesh_component
   for slot,(m,_,_) in zip(rec['slots'],rec['layers']):mats[m]=source.get_material(slot)
   mesh=build_mesh('Kit17G'+k,rec['layers'])
   a=old['Kit17F_'+k]
   a.modify()
   c=a.static_mesh_component
   c.modify()
   c.set_static_mesh(mesh)
   for j,slot in enumerate(rec['slots']):c.set_material(j,source.get_material(slot))
   assert c.static_mesh==mesh
   item=next(it for it in roster[k[:-1]]['kit'] if it[0]==a.get_actor_label())
   assert item[1]==rec['bone']
   item[2]=mesh.get_path_name()
  for name,ent in roster.items():
   a=old[ent['actor']]
   c={p.get_name():p for p in a.get_components_by_class(u.MeshComponent)}
   if name in {'Petr','Oleg','Boris','Igor','Gleb','Misha','Sasha'}:
    path=c['Outfit17'].get_skinned_asset().get_path_name()
    assert 'SK_Courtyard17G' in path
    ent['outfit']=path
  (here/'installed.json').write_text(json.dumps(roster,indent=2)+'\n',encoding='utf8')
  print('Gloves 17G fitted')
 finally:assets=prev
fit17g()
