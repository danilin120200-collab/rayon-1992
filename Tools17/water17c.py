def water_drops():
    owners={str(tag):actor for actor in actors.get_all_level_actors() for tag in actor.tags}
    water=owners['TapWater134']
    material=water.static_mesh_component.get_material(0)
    assert material
    bead=E.load_asset('/Engine/BasicShapes/Sphere')
    assert bead
    for i,mm in enumerate([3.2,2.4,2.7,3.8,2.6,2.1]):
        name='DripC'+str(i)
        a=owners.get(name) or actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-3000),u.Rotator())
        a.modify()
        a.set_actor_label(name)
        a.set_editor_property('tags',[u.Name(name)])
        c=a.static_mesh_component
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
        c.set_static_mesh(bead)
        c.set_material(0,material)
        a.set_actor_scale3d(u.Vector(mm*.001,mm*.001,mm*.00165))
        a.set_actor_hidden_in_game(True)
    print('Droplets, 6, using',material)
water_drops()
