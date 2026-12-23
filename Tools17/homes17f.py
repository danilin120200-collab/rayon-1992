"""Preview 3. Run this unit in the existing resume08 namespace.
No level save, no modification of shared materials. Only split residential
panes are targeted. Projected rooms never cover an existing open interior.
"""
def install_homes17f():
    import json,hashlib
    global assets
    folder=scratch/'homes17f'
    spec=json.loads((folder/'manifest.json').read_text(encoding='utf8'))
    shader=(folder/'Room17F.ush').read_text(encoding='utf8')
    lib=u.MaterialEditingLibrary
    def room_material():
        name='M_Room17F_'+hashlib.sha256(shader.encode('utf8')).hexdigest()[:9]
        dest='/Game/Surface'
        path=dest+'/'+name
        output=u.MaterialProperty.MP_EMISSIVE_COLOR
        mat=E.load_asset(path) if E.does_asset_exist(path) else AT.create_asset(name,dest,u.Material,u.MaterialFactoryNew())
        assert mat,path
        if lib.get_material_property_input_node(mat,output):
            save(mat)
            return mat
        mat.modify()
        lib.delete_all_material_expressions(mat)
        def node(kind,x,y,**kw):
            cls=getattr(u,'MaterialExpression'+kind,None) or u.load_class(None,'/Script/Engine.MaterialExpression'+kind)
            a=lib.create_material_expression(mat,cls,x,y)
            assert a,kind
            return prop(a,**kw) if kw else a
        names={'WindowUV17':'TextureCoordinate','Face17':'PixelNormalWS','View17':'CameraVectorWS','Tone17':'VertexColor'}
        custom=node('Custom',-386,-315,inputs=[prop(u.CustomInput(),input_name=u.Name(a)) for a in names],
                    output_type=u.CustomMaterialOutputType.CMOT_FLOAT3,code=shader)
        for i,(tag,kind) in enumerate(names.items()):
            v=node(kind,-804,-474+164*i)
            assert lib.connect_material_expressions(v,'',custom,tag),tag
        assert lib.connect_material_property(custom,'',output)
        # Keep native lighting/reflections on the exterior glass surface.
        for i,(target,value) in enumerate([('BASE_COLOR',.013),('SPECULAR',.435),('ROUGHNESS',.296)]):
            a=node('Constant',-420,60+i*124,r=value)
            assert lib.connect_material_property(a,'',getattr(u.MaterialProperty,'MP_'+target))
        # Compile under target RHI in Win64 cook.
        save(mat)
        return mat

    specs={item['source']:item for item in spec['elements']}
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    targets=[]
    for label,a in by.items():
        if not isinstance(a,u.StaticMeshActor):continue
        comp=a.static_mesh_component
        if not comp.static_mesh:continue
        key=comp.static_mesh.get_name().removeprefix('SM_')
        for src in specs:
            if key.startswith('City15_Split136_'+src+'_0_') or (key==src and src.startswith('Zavodskaya15_')):
                targets.append((src,label,a))
                break
    print('HOMES17F matched',len(targets),[q[1] for q in targets])
    assert len(targets)==20 and set(t[0] for t in targets)==set(specs),'Wrong Street/Block revision. No map changes applied.'
    previous=assets
    built={}
    try:
        assets=folder
        for item in specs.values():
            for mat,_,_ in item['slots']:
                if not mats.get(mat):mats[mat]=E.load_asset('/Game/Surface/M_'+mat)
                assert mats.get(mat),mat
            mesh=build_mesh(item['key'],item['slots'])
            assert mesh,item['key']
            built[item['source']]=mesh
    finally:
        assets=previous
    room=room_material()
    active=[]
    for name,parent_label,a in targets:
        comp=a.static_mesh_component
        override=[]
        if not name.startswith('Zavodskaya15_'):
            for j in range(comp.get_num_materials()):
                mat=comp.get_material(j)
                if mat and (mat.get_name() in ('M_Glass','M_Warm') or mat.get_name().startswith('M_Room17F_')):
                    override.append(j)
            assert len(override)==2,(parent_label,override)
            a.modify();comp.modify()
            for j in override:
                comp.set_material(j,room)
                assert comp.get_material(j)==room
        label='Joinery17F_'+parent_label
        obj=by.get(label)
        if obj is None:
            obj=actors.spawn_actor_from_class(u.StaticMeshActor,a.get_actor_location(),a.get_actor_rotation())
            obj.set_actor_label(label)
        obj.modify()
        c=obj.static_mesh_component
        c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        obj.set_actor_location(a.get_actor_location(),False,True)
        obj.set_actor_rotation(a.get_actor_rotation(),True)
        obj.set_actor_scale3d(a.get_actor_scale3d())
        c.set_static_mesh(built[name])
        c.set_collision_profile_name('NoCollision')
        c.set_mobility(u.ComponentMobility.STATIC)
        obj.set_actor_enable_collision(False)
        limit=comp.get_editor_property('ld_max_draw_distance')
        prop(c,generate_overlap_events=False,ld_max_draw_distance=min(10500.,float(limit or 10500.)))
        obj.set_actor_hidden_in_game(False)
        c.set_visibility(True,False)
        assert c.static_mesh==built[name]
        active.append(dict(parent=parent_label,name=label,mesh=built[name].get_path_name(),room_slots=override,
                           location=str(a.get_actor_location()),rotation=str(a.get_actor_rotation()),scale=str(a.get_actor_scale3d())))
    print('HOMES17F active',len(active),'rooms',sum(bool(x['room_slots']) for x in active),room.get_path_name())
    (folder/'installed.json').write_text(json.dumps({'actors':active,'room':room.get_path_name()},indent=2),encoding='utf8')
install_homes17f()
