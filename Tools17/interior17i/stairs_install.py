"""Run after resume08; map saved by owner."""
def stairs_17i():
    import json,hashlib,types
    folder=scratch/'interior17i'
    desc=json.loads((folder/'stairs.json').read_text('utf8'))
    key=desc['key']
    assert hashlib.sha256((folder/(key+'.bin')).read_bytes()).hexdigest()==desc['hash']
    old={a.get_actor_label():a for a in actors.get_all_level_actors()}
    stair=old['Stairwell11_117']
    assert stair.static_mesh_component.static_mesh.get_name()=='SM_Stairwell134'
    assert stair.get_actor_location().length()<.01
    iron=E.load_asset('/Game/Surface/M_Iron')
    assert iron
    context=dict(build_mesh.__globals__,assets=folder,mats={'Iron':iron})
    built=types.FunctionType(build_mesh.__code__,context)(key,desc['layers'])
    assert built
    for i,z in enumerate(desc['heights']):
        label=key+'_'+str(i)
        pos=u.Vector(2356.05,0.,z*100.)
        a=old.get(label) or actors.spawn_actor_from_class(u.StaticMeshActor,pos,u.Rotator())
        a.modify()
        a.set_actor_label(label)
        c=a.static_mesh_component
        c.modify()
        c.set_static_mesh(built)
        c.set_collision_profile_name('NoCollision')
        c.set_cast_shadow(False)
        prop(c,generate_overlap_events=False,ld_max_draw_distance=1650.)
        assert (a.get_actor_location()-pos).length()<.01 and c.static_mesh==built
    print('LandingGuard17I PASS',len(desc['heights']))
stairs_17i()
