"""Run in Studio after resume08. Save Block after driver wiring and checks."""
def cap17c_install():
    global assets
    import json
    from pathlib import Path
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block'
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    shell=by['SprungShell131']
    filler=by['Filler15']
    lid=by['Lid15']
    assert filler.get_attach_parent_actor()==shell and lid.get_attach_parent_actor()==filler
    saved=assets
    try:
        assets=scratch/'fuel17c'
        spec=json.loads((assets/'parts.json').read_text('utf8'))
        assert spec['Cap17C'][0][0]=='Iron'
        if not mats.get('Iron'):mats['Iron']=E.load_asset('/Game/Surface/M_Iron')
        assert mats['Iron']
        model=build_mesh('Cap17C',spec['Cap17C'])
        assert model
    finally:
        assets=saved
    actor=by.get('Cap17C')
    if actor is None:
        actor=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-3000),u.Rotator())
        actor.set_actor_label('Cap17C')
    actor.modify()
    comp=actor.root_component
    comp.modify()
    comp.set_mobility(u.ComponentMobility.MOVABLE)
    prop(actor,tags=[u.Name('Cap17C')])
    comp.set_static_mesh(model)
    comp.set_collision_profile_name('NoCollision')
    comp.set_cast_shadow(False)
    k=u.AttachmentRule.KEEP_RELATIVE
    if actor.get_attach_parent_actor()!=shell:
        assert actor.attach_to_actor(shell,u.Name('None'),k,k,k,False)
    # This mesh is already in the unscaled local coordinate frame of the shell.
    actor.set_actor_relative_location(u.Vector(0,0,0),False,True)
    actor.set_actor_relative_rotation(u.Rotator(),False,True)
    actor.set_actor_hidden_in_game(False)
    # The driver reveals the original two parts for the refuelling sequence.
    # Preserve their exact sockets, offsets, relative rotations and hinge.
    for original in (filler,lid):
        original.modify()
        original.set_actor_hidden_in_game(True)
    assert actor.get_attach_parent_actor()==shell
    assert actor.root_component.static_mesh==model
    print('Cap17C fitted, static mesh',model.get_path_name(),'parent',shell.get_actor_label(),'socket unchanged',filler.get_actor_location())
cap17c_install()
