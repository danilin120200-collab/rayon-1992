"""Run in the existing resume08 namespace once Block is loaded. Owner saves map."""
def install_garage_17i():
    import json,hashlib,types
    folder=scratch/'interior17i'
    desc=json.loads((folder/'garage.json').read_text('utf8'))
    key=desc['key']
    previous=desc['previous']
    layers=desc['layers']
    blob=folder/(key+'.bin')
    assert blob.stat().st_size==sum(n*44+t*4 for name,n,t in layers)
    assert hashlib.sha256(blob.read_bytes()).hexdigest()==desc['hash']
    candidates=[]
    for a in actors.get_all_level_actors():
        if not isinstance(a,u.StaticMeshActor): continue
        c=a.static_mesh_component
        sm=c.static_mesh
        if not sm or sm.get_name() not in ('SM_'+previous,'SM_'+key): continue
        candidates.append((a,c,sm))
    assert len(candidates)==1,('Expected one workshop row',len(candidates))
    owner,c,old=candidates[0]
    assert c.get_editor_property('visible'),owner.get_actor_label()
    assert c.get_num_materials()==len(layers)
    materials={name:c.get_material(i) for i,(name,n,t) in enumerate(layers)}
    assert all(materials.values()) and len(materials)==len(layers)
    collision=c.get_collision_profile_name()
    assert owner.get_actor_label()=='Workshops_116',owner.get_actor_label()
    # Isolate tables from all other changes in this session. Keep the existing
    # actor, component, visibility flags, material overrides and collision profile.
    context=dict(build_mesh.__globals__,assets=folder,mats=materials)
    build=types.FunctionType(build_mesh.__code__,context)
    revised=build(key,layers)
    assert revised and revised.get_name()=='SM_'+key
    if old!=revised:
        owner.modify()
        c.modify()
        c.set_static_mesh(revised)
    assert c.static_mesh==revised
    assert c.get_collision_profile_name()==collision
    for i,(name,n,t) in enumerate(layers):
        if c.get_material(i)!=materials[name]:c.set_material(i,materials[name])
        assert c.get_material(i)==materials[name]
    print('Workshops17I PASS',owner.get_actor_label(),old.get_name(),revised.get_name(),len(layers))
install_garage_17i()
