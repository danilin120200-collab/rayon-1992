"""Apply verified 17E garment and elbow geometry to the existing 17C/D cast.
Run after resume08 with the current Block loaded. No new actors or references.
"""
def install_cast17e():
    import json,hashlib
    global assets
    folder=scratch/'cast17e'
    records=json.loads((folder/'parts.json').read_text('utf-8'))
    assert len(records)==62
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors() if isinstance(a,u.StaticMeshActor)}
    before={}
    for key,r in records.items():
        name=r['label']
        path=folder/(key+'.bin')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r['sha256'],name
        assert path.stat().st_size==sum(n*44+t*4 for k,n,t in r['layers']),name
        obj=lookup[name]
        comp=obj.static_mesh_component
        current=comp.static_mesh.get_name()
        assert current==r['original'] or current.startswith('SM_'+key+'_'),(name,current,r['original'])
        before[name]=[comp.get_material(index) for index in range(len(r['layers']))]
        for index,(mat,n,t) in enumerate(r['layers']):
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
            print('CAST17E.COOK',label,made[label].get_name())
    finally:
        assets=old
    for key,r in records.items():
        label=r['label']
        obj=lookup[label]
        obj.modify()
        comp=obj.static_mesh_component
        comp.modify()
        comp.set_static_mesh(made[label])
        for index,(k,n,t) in enumerate(r['layers']):
            desired=before[label][index] or mats[k]
            if comp.get_material(index)!=desired:
                comp.set_material(index,desired)
            assert comp.get_material(index)==desired,(label,k)
        assert comp.static_mesh==made[label],label
    assert u.EditorLoadingAndSavingUtils.save_map(w,'/Game/Street/Block')
    print('CAST17E.SAVED',len(made),'parts')
install_cast17e()
