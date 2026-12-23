"""Mount the new spectacles via BP_YardDriver17 once both actors are bound."""
def frames17e():
    global assets
    import json
    prev=assets
    try:
        assets=scratch/'optical17e'
        layers=json.loads((assets/'frame.json').read_text('utf8'))
        assert layers[0][0]=='Iron'
        mats['Iron']=E.load_asset('/Game/Surface/M_Iron')
        assert mats['Iron']
        model=build_mesh('Frame17E',layers)
        assert model
    finally:
        assets=prev
    frames=[a for a in actors.get_all_level_actors() if a.get_actor_label()=='Frame17E']
    assert len(frames)<2
    a=frames[0] if frames else actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2800),u.Rotator())
    a.modify()
    a.set_actor_label('Frame17E')
    a.set_editor_property('tags',[u.Name('Frame17E')])
    c=a.static_mesh_component
    c.modify()
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_static_mesh(model)
    c.set_collision_profile_name('NoCollision')
    c.set_cast_shadow(False)
    c.set_editor_property('ld_max_draw_distance',2300.0)
    a.set_actor_hidden_in_game(True)
    print('OPTICS17E mounted for driver',model.get_path_name(),model.get_bounds())
frames17e()
