"""Bind only the visible MetaHuman layer. Keep legacy tagged actors, collisions and encounter data."""
def street_cast17f():
 global assets
 import json,re
 root=scratch/'crowd17f'
 roster=json.loads((root/'roster.json').read_text('utf8'))
 kit=json.loads((root/'kit.json').read_text('utf8'))
 old={a.get_actor_label():a for a in actors.get_all_level_actors()}
 cls=E.load_blueprint_class('/Game/Logic/BP_MH17')
 wardrobe='/Game/Cast/Wardrobe17/'
 base='/Game/Cast/People17F/'
 lib=u.MaterialEditingLibrary
 palette={
 'Sergey':((.041,.090,.145),(.023,.037,.051),.72,.23),
 'Andrey':((.093,.100,.062),(.038,.044,.032),.55,.095),
 'Yura':((.067,.135,.173),(.028,.058,.079),.86,.02),
 'Grigory':((.063,.073,.079),(.016,.023,.032),.42,.51),
 'Nikolay':((.027,.049,.056),(.026,.034,.033),.51,.64),
 'Boris':((.36,.035,.025),(.132,.019,.018),.65,.018),
 'Oleg':((.039,.091,.235),(.014,.023,.081),.54,.06),
 'Sasha':((.32,.292,.225),(.114,.028,.024),.34,.04),
 'Gleb':((.022,.119,.060),(.025,.069,.055),.73,.009),
 'Igor':((.259,.141,.063),(.077,.037,.021),.90,.03),
 'Petr':((.073,.099,.125),(.032,.030,.037),.56,.171),
 'Misha':((.192,.042,.030),(.017,.036,.048),.52,.083)}
 def instance(key,original):
  path=base+'MI_'+key
  if E.does_asset_exist(path):return E.load_asset(path)
  obj=E.duplicate_asset(original.get_path_name(),path)
  assert obj,key
  return obj
 def cloth(key,original,rgb,long):
  mi=instance(key,original)
  for n,mul in ({'Color17':1.} if long else {'diffuse_color_1':1.,'diffuse_color_2':1.19,'B_diffuse_color_1':.71,'C_color':.93}).items():
   assert lib.set_material_instance_vector_parameter_value(mi,n,u.LinearColor(*(mul*x for x in rgb),1.0))
  lib.update_material_instance(mi)
  save(mi)
  return mi
 ready={}
 for name,(_,_,_,_,_,_,levers) in roster.items():
  long=bool(levers) or name=='Nikolay'
  style=E.load_asset(wardrobe+('SK_Training17E' if long else 'SK_Courtyard17'))
  rgb,trouser,melanin,white=palette[name]
  top=cloth(name+'_Top',E.load_asset(wardrobe+('MI_Track_Jacket17' if long else 'MI_17_Hero_Shirt')),rgb,long)
  leg=cloth(name+'_Leg',E.load_asset(wardrobe+('MI_Track_Trouser17' if long else 'MI_17_Hero_Short')),trouser,long)
  hair=instance(name+'_Hair',E.load_asset(wardrobe+'MI_GroomHero17C'))
  for k,v in [('hairMelanin',melanin),('WhiteAmount',white),('hairRedness',.28 if name in ('Sasha','Andrey') else .095)]:
   assert lib.set_material_instance_scalar_parameter_value(hair,k,v)
  lib.update_material_instance(hair)
  save(hair)
  ready[name]=long,style,top,leg,hair
 for name,(xyz,yaw,*_) in roster.items():
  tag='MH17F_'+name
  if tag not in old:
   a=actors.spawn_actor_from_class(cls,u.Vector(*xyz),u.Rotator(yaw=yaw))
   a.set_actor_label(tag)
   a.set_editor_property('tags',[u.Name(tag)])
   old[tag]=a
 report={}
 for name,(xyz,yaw,sx,sy,sz,n,levers) in roster.items():
  long,style,top,leg,hair=ready[name]
  tag='MH17F_'+name
  loc=u.Vector(*xyz)
  rot=u.Rotator(yaw=yaw)
  actor=old.get(tag)
  actor=actor or actors.spawn_actor_from_class(cls,loc,rot)
  assert actor and actor.get_class()==cls
  actor.modify()
  actor.set_actor_label(tag)
  actor.set_actor_location_and_rotation(loc,rot,False,True)
  actor.set_actor_scale3d(u.Vector(sx,sy,sz))
  actor.set_actor_enable_collision(False)
  actor.set_actor_hidden_in_game(True)
  assert list(map(str,actor.tags))==[tag]
  # Blueprint component overrides may reconstruct on first property change.
  for attempt in range(3):
   c={v.get_name():v for v in actor.get_components_by_class(u.MeshComponent)}
   for part in c.values():
    part.modify()
    part.set_editor_property('ld_max_draw_distance',2550.,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
    if isinstance(part,u.SkeletalMeshComponent):
     part.set_editor_property('visibility_based_anim_tick_option',u.VisibilityBasedAnimTickOption.ONLY_TICK_POSE_WHEN_RENDERED,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
     part.set_editor_property('forced_lod_model',0,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
   c['Body17'].set_component_tick_enabled(True)
   print('RIG',name,c['Body17'].get_num_bones(),c['Face17'].get_num_bones(),c['Body17'].get_skinned_asset())
   assert c['Body17'].get_num_bones()>200 and c['Body17'].get_bone_index('index_03_r')>0
   anim=E.load_asset('/Game/Motion17/A17_'+(name+'F' if n else 'Gasp_Rest'))
   assert anim and anim.get_editor_property('skeleton')==c['Body17'].get_skinned_asset().skeleton,name
   data=c['Body17'].get_editor_property('animation_data')
   data.set_editor_property('anim_to_play',anim)
   data.set_editor_property('saved_playing',True)
   data.set_editor_property('saved_looping',True)
   c['Body17'].set_editor_property('animation_data',data,notify_mode=u.PropertyAccessChangeNotifyMode.NEVER)
   suit=c['Outfit17']
   suit.set_skinned_asset_and_update(style,True)
   for j,slot in enumerate(style.materials):suit.set_material(j,slot.material_interface)
   suit.set_material(0,top)
   suit.set_material(1,leg)
   if long:
    for j,slot in enumerate(style.materials):
     if str(slot.material_slot_name) in ('Ivory17','Rib17','Panel17'):suit.set_material(j,leg if str(slot.material_slot_name)=='Rib17' else top)
   c['Hair17'].set_material(1,hair)
   c['Hair17'].set_visibility(name not in ('Grigory','Igor'),False)
   c['Stache17'].set_visibility(name in ('Nikolay','Andrey','Grigory','Petr','Oleg'),False)
   c['Goatee17'].set_visibility(name in ('Yura','Grigory','Petr','Misha'),False)
   prefix=dict(Boris='Boris09',Oleg='Oleg09',Sasha='Sasha09',Misha='Misha11').get(name,'Floor'+name)
   idx=list(roster).index(name)
   if levers:proxies=['OperatorBody14_'+str(idx),'Gaze14_'+str(idx),'Hand14_'+str(idx),'Elbow15%dL'%idx,'Sleeve15%dL'%idx,'Sleeve15%dR'%idx]
   elif long:proxies=['Gatekeeper133','GateHead133']
   else:
    forms=[prefix+x for x in ['Body','Head']+[a+b for a in ('Upper','Guard','Thigh','Shin','Shoe') for b in 'LR']]
    proxies=[k for k in old if k.split('_')[0] in forms]
    assert len(proxies)==12,(name,proxies)
   for key in proxies:
    p=old[key]
    assert isinstance(p,u.StaticMeshActor)
    p.modify()
    p.set_actor_hidden_in_game(True)
    p.static_mesh_component.modify()
    p.static_mesh_component.set_visibility(False,False)
   c={v.get_name():v for v in actor.get_components_by_class(u.MeshComponent)}
   print('RECHECK',name,c['Outfit17'].get_skinned_asset().get_name(),c['Outfit17'].get_material(0).get_name(),c['Body17'].get_num_bones(),c['Face17'].get_num_bones(),c['Hair17'].get_material(1).get_name())
   if c['Outfit17'].get_material(0)==top and c['Outfit17'].get_skinned_asset()==style and c['Hair17'].get_material(1)==hair:break
  assert c['Outfit17'].get_material(0)==top and c['Outfit17'].get_skinned_asset()==style
  report[name]=dict(actor=tag,body=c['Body17'].get_skinned_asset().get_path_name(),face=c['Face17'].get_skinned_asset().get_path_name(),outfit=style.get_path_name(),legacy=proxies,clip=anim.get_path_name(),kit=[],look=palette[name])
  print('MF17 bound',name,len(proxies),anim.get_name())
 prev=assets
 try:
  assets=root
  for k,rec in kit.items():
   source=old[rec['src']].static_mesh_component
   for slot,(m,_,_) in zip(rec['slots'],rec['layers']):
    mats[m]=source.get_material(slot)
    assert mats[m],(k,slot)
   mesh=build_mesh('Kit17F'+k,rec['layers'])
   key='Kit17F_'+k
   a=old.get(key) or actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2600),u.Rotator())
   a.modify()
   a.set_actor_label(key)
   a.set_editor_property('tags',[u.Name(key)])
   c=a.static_mesh_component
   c.modify()
   c.set_mobility(u.ComponentMobility.MOVABLE)
   c.set_static_mesh(mesh)
   c.set_collision_profile_name('NoCollision')
   for j,slot in enumerate(rec['slots']):c.set_material(j,source.get_material(slot))
   a.set_actor_hidden_in_game(True)
   c.set_editor_property('ld_max_draw_distance',2550.)
   name=next(t for t in roster if k.startswith(t))
   report[name]['kit'].append([key,rec['bone'],mesh.get_path_name()])
 finally:assets=prev
 assert len(report)==12 and sum(len(r['legacy']) for r in report.values())==110
 (root/'installed.json').write_text(json.dumps(report,indent=2),'utf8')
 print('Cast17F READY',len(report),len(kit),'rigs and attachments')
street_cast17f()
