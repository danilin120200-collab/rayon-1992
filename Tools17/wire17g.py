"""Re-route low hanging service wires clear of every address plaque, retaining all overrides."""
def install_wire17g():
    import json
    global assets
    folder=scratch/'wire17g'
    base=scratch/'homes17f'
    def read(f):return json.loads(f.read_text('utf8'))
    old=read(base/'manifest.json')['elements']
    new=read(folder/'manifest.json')['elements']
    rows=read(base/'installed.json')['actors']
    assert len(rows)==20 and len(old)==len(new)==11
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    units={n['source']:n for n in new}
    mapping={}
    for entry in old:
        item=units[entry['source']]
        assert entry['slots']==item['slots']
        mapping['SM_'+entry['key']]=item
    todo=[]
    for row in rows:
        a=by[row['name']]
        c=a.static_mesh_component
        item=mapping[row['mesh'].split('.')[-1]]
        assert c.static_mesh.get_name() in (row['mesh'].split('.')[-1],'SM_'+item['key'])
        todo.append((a,c,item))
    prev=assets
    built={}
    try:
        assets=folder
        for item in new:
            for name,_,_ in item['slots']:
                if not mats.get(name):mats[name]=E.load_asset('/Game/Surface/M_'+name)
                assert mats.get(name),name
            built[item['key']]=build_mesh(item['key'],item['slots'])
    finally:
        assets=prev
    report={}
    for actor,comp,entry in todo:
        mesh=built[entry['key']]
        actor.modify();comp.modify()
        current=[comp.get_material(j) for j in range(comp.get_num_materials())]
        comp.set_static_mesh(mesh)
        for j,mat in enumerate(current):
            if mat and mat!=comp.get_material(j):comp.set_material(j,mat)
        assert comp.static_mesh==mesh
        report[actor.get_actor_label()]=mesh.get_path_name()
    print('WIRE17G relocated',len(report),'building fronts')
    (folder/'installed.json').write_text(json.dumps(report,indent=2),encoding='utf8')
install_wire17g()
