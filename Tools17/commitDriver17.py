def save17():
    d=E.load_asset('/Game/Logic/BP_YardDriver17')
    assert d
    content=(scratch/'actor17.dsl').read_text('utf8')
    canon=(scratch/'canonicalActor17.dsl').read_text('utf8')
    assert 'BS_Sample17' in canon and 'GetAnimInstance' in canon and 'SetBlendSpacePosition' in canon
    cls=B.generated_class(d)
    current=[a for a in actors.get_all_level_actors() if a.get_class()==cls]
    assert len(current)<=1
    actor=current[0] if current else actors.spawn_actor_from_class(cls,u.Vector(0,0,-2030.),u.Rotator())
    assert actor
    actor.modify()
    actor.set_actor_label('Yard_Motion17')
    actor.set_editor_property('tags',['Driver17'])
    tick=actor.get_editor_property('primary_actor_tick')
    actor.set_tick_group(u.TickingGroup.TG_POST_UPDATE_WORK)
    actor.set_actor_tick_enabled(True)
    print('Tick enabled',actor.is_actor_tick_enabled(),tick)
    save(d)
    assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/Street/Block')
    (src/'YardDriver17.dsl').write_text(content,'utf8')
    print('Map, Blueprint and authoring source saved',actor.get_name())
save17()
