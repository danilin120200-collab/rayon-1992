"""Install the new district tree, understory and turf meshes after resume08.
No actor creation, map save or gameplay changes. Reusing the existing surface
graphs retains wind, Two Sided Foliage and player displacement.
"""
def install_flora17f():
    import json,hashlib,struct,collections
    folder=scratch/'flora17f'
    data17=json.loads((folder/'verified.json').read_text('utf8'))
    sources=data17['models']
    placements=data17['placements']
    target=data17['target']
    plans=data17['plans']
    assert len(sources)==62 and len(plans)==38
    assert placements['Tree137_BirchNear_20_Crown']=='Canopy16BetulaLeaves'
    assert placements['Split136_Gardens_8_3']=='Sward163'
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    garden=lookup['Gardens_8'].get_component_by_class(u.StaticMeshComponent)
    assert str(garden.get_collision_profile_name())=='BlockAll'
    old_meshes={}
    for label,old in placements.items():
        comp=lookup[label].get_component_by_class(u.StaticMeshComponent)
        assert comp and str(comp.get_collision_profile_name())=='NoCollision' and 'NO_COLLISION' in str(comp.get_collision_enabled()),label
        assert comp.static_mesh and comp.static_mesh.get_name() in ('SM_'+old,'SM_'+target[old]),(label,comp.static_mesh)
        old_meshes[label]=comp.static_mesh
    for part,layers in sources.items():
        blob=(folder/(part+'.bin')).read_bytes()
        assert len(blob)==sum(n*44+nt*4 for _,n,nt in layers),part
        assert hashlib.sha256(blob).hexdigest()==data17['files'][part],part
    materials={name:E.load_asset('/Game/Surface/M_'+name) for layers in sources.values() for name,_,_ in layers}
    assert all(materials.values())
    for slot in ('Flora16Spray','Flora16Hedge','Flora16Short','Flora16Under'):
        mat=materials[slot]
        assert mat.get_editor_property('two_sided')
        assert mat.get_editor_property('shading_model')==u.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE
        assert mat.get_editor_property('blend_mode')==u.BlendMode.BLEND_MASKED
        assert M.get_material_property_input_node(mat,u.MaterialProperty.MP_WORLD_POSITION_OFFSET),slot
        assert M.get_material_property_input_node(mat,u.MaterialProperty.MP_SUBSURFACE_COLOR),slot
    print('Flora17F preflight',len(placements),len(sources),'sources')
    def dynamic(parts):
        dm=u.DynamicMesh()
        dm.enable_material_i_ds()
        slots=[]
        for key in parts:
            with (folder/(key+'.bin')).open('rb') as f:
                for name,n,nt in sources[key]:
                    vertices=list(struct.iter_unpack('<11f',f.read(n*44)))
                    indices=list(struct.iter_unpack('<3I',f.read(nt*4)))
                    buf=u.GeometryScriptSimpleMeshBuffers()
                    buf.vertices=[u.Vector(v[1]*100,v[0]*100,v[2]*100) for v in vertices]
                    buf.normals=[u.Vector(v[4],v[3],v[5]) for v in vertices]
                    buf.uv0=[u.Vector2D(v[6],v[7]) for v in vertices]
                    buf.vertex_colors=[u.LinearColor(v[8],v[9],v[10],1) for v in vertices]
                    buf.triangles=[u.IntVector(*v) for v in indices]
                    dm.append_buffers_to_mesh(buf,len(slots))
                    slots.append(name)
                assert f.read(1)==b'',key
        return dm,slots
    ses=u.get_editor_subsystem(u.StaticMeshEditorSubsystem) or u.get_default_object(u.StaticMeshEditorSubsystem)
    built={}
    summary={}
    for key,plan in plans.items():
        high,low,screen=plan['high'],plan['low'],plan['screen']
        path='/Game/Courtyard/SM_'+target[key]
        names=[slot for part in high for slot,n,nt in sources[part]]
        if E.does_asset_exist(path):
            me=E.load_asset(path)
        else:
            options=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            options.enable_recompute_tangents=True
            options.enable_collision=False
            dm,slots=dynamic(high)
            reduced,slots2=dynamic(low)
            assert names==slots and slots2==names[:len(slots2)],(names,slots,slots2)
            me,out=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh_lods([dm,reduced],path,options)
            assert me,(key,out)
        me.set_editor_property('static_materials',[u.StaticMaterial(material_interface=materials[s],material_slot_name=s) for s in names])
        assert me.get_num_lods()==2,(key,me.get_num_lods())
        if ses is None or not ses.set_lod_screen_sizes(me,[1.0,screen]):screen='engine-default'
        save(me)
        built[key]=(me,names)
        summary[key]=dict(path=path,slots=names,lods=me.get_num_lods(),screen=screen,tris=plan['tris'])
        print('Flora17F mesh',path,plan['tris'],screen)
    # No level mutations until all geometry and all mats have passed.
    changes=[]
    try:
        for label,key in placements.items():
            obj=lookup[label]
            comp=obj.get_component_by_class(u.StaticMeshComponent)
            me,names=built[key]
            changes.append((comp,old_meshes[label],list(comp.get_materials())))
            obj.modify()
            comp.modify()
            comp.set_static_mesh(me)
            for slot,name in enumerate(names):
                if comp.get_material(slot)!=materials[name]:comp.set_material(slot,materials[name])
            assert comp.static_mesh==me,label
            assert str(comp.get_collision_profile_name())=='NoCollision' and 'NO_COLLISION' in str(comp.get_collision_enabled()),label
            assert [m.get_name() if m else '' for m in comp.get_materials()]==['M_'+n for n in names],(label,key,names,comp.get_materials())
        assert str(garden.get_collision_profile_name())=='BlockAll'
        (folder/'installed.json').write_text(json.dumps(dict(models=summary,targets={label:target[old] for label,old in placements.items()},counts=data17['counts'],materials={s:m.get_path_name() for s,m in materials.items()}),indent=2),'utf8')
    except Exception:
        for comp,previous,overrides in reversed(changes):
            comp.set_static_mesh(previous)
            for slot,m in enumerate(overrides):
                if comp.get_material(slot)!=m:comp.set_material(slot,m)
        raise
    print('Flora17F OK',len(placements),'actors',len(built),'assets',data17['counts'])
install_flora17f()
