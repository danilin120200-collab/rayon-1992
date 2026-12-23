"""Run in the existing editor after resume08. Uses only newly generated, immutable static mesh assets.
Retain existing actor labels, animation references, contact rules and per-instance overrides."""
def install_cast17c():
    import json,hashlib
    global assets
    folder=scratch/'cast17c'
    records=json.loads((folder/'parts.json').read_text('utf-8'))
    assert len(records)==72
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors() if isinstance(a,u.StaticMeshActor)}
    before={}
    # Preflight the complete transfer before touching the level. Hash-qualified names avoid
    # stale imports in build_mesh when a shape is revised.
    for key,r in records.items():
        name=r['label']
        path=folder/(key+'.bin')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'],name
        assert path.stat().st_size==sum(n*44+t*4 for k,n,t in r['layers']),name
        if r['original']:
            obj=lookup[name]
            comp=obj.static_mesh_component
            current=comp.static_mesh.get_name()
            assert current==r['original'] or current.startswith('SM_'+key+'_'),(name,current,r['original'])
            before[name]={str(slot.material_slot_name):comp.get_material(index)
                          for index,slot in enumerate(comp.static_mesh.get_editor_property('static_materials'))}
        else:
            assert name=='CashierNina17C',name
        for mat,n,t in r['layers']:
            if not mats.get(mat):
                mats[mat]=E.load_asset('/Game/Surface/M_'+mat)
            assert mats[mat],mat
    made={}
    old=assets
    try:
        assets=folder
        for key,r in records.items():
            label=r['label']
            suffix=key+'_'+r['sha256'][:9]
            path=folder/(suffix+'.bin')
            if not E.does_asset_exist('/Game/Courtyard/SM_'+suffix):
                path.write_bytes((folder/(key+'.bin')).read_bytes())
            made[label]=build_mesh(suffix,r['layers'])
            assert made[label],label
            print('CAST17C.COOK',label,made[label].get_name())
    finally:
        assets=old
    for key,r in records.items():
        label=r['label']
        if r['original']:
            obj=lookup[label]
        else:
            p=u.Vector(-5420.7,24134.9,159.8)
            rot=u.Rotator(yaw=7.62,pitch=-4.3)
            obj=lookup.get(label)
            if not obj:
                obj=actors.spawn_actor_from_class(u.StaticMeshActor,p,rot)
                obj.set_actor_label(label)
                lookup[label]=obj
            obj.modify()
            comp=obj.static_mesh_component
            comp.modify()
            comp.set_mobility(u.ComponentMobility.MOVABLE)
            comp.set_collision_profile_name('NoCollision')
            prop(comp,generate_overlap_events=False,ld_max_draw_distance=2800.)
            prop(obj,tags=[u.Name('CashierNina17C')])
            obj.set_actor_location(p,False,True)
            obj.set_actor_rotation(rot,True)
        obj.modify()
        comp=obj.static_mesh_component
        comp.modify()
        comp.set_static_mesh(made[label])
        # Removed three material sections from the cashier hut. Clear only its obsolete
        # component indices, then restore the walkway and pane by their original slot names.
        if label=='Cashier15':
            prop(comp,override_materials=[])
        for index,(k,n,t) in enumerate(r['layers']):
            desired=before.get(label,{}).get(k) or mats[k]
            if comp.get_material(index)!=desired:
                comp.set_material(index,desired)
            assert comp.get_material(index)==desired,(label,k)
        assert comp.static_mesh==made[label],label
    assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/Street/Block')
    print('CAST17C.SAVED',len(made),'parts',len(set(r['who'] for r in records.values())),'distinct NPC')
install_cast17c()
