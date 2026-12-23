"""On Block after resume08. Retain shadows, material slots and original LOD thresholds."""
def fit_bark17i():
    import json,hashlib,struct
    folder=scratch/'interior17i'
    plans=json.loads((folder/'bark.json').read_text('utf8'))
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    ses=u.get_editor_subsystem(u.StaticMeshEditorSubsystem) or u.get_default_object(u.StaticMeshEditorSubsystem)
    assert ses
    prepared=[]
    def lod(part):
        key,digest,layers=part
        blob=folder/(key+'.bin')
        assert hashlib.sha256(blob.read_bytes()).hexdigest()==digest
        dm=u.DynamicMesh()
        dm.enable_material_i_ds()
        with blob.open('rb') as f:
            for i,(name,n,nt) in enumerate(layers):
                vertices=list(struct.iter_unpack('<11f',f.read(n*44)))
                indices=list(struct.iter_unpack('<3I',f.read(nt*4)))
                buf=u.GeometryScriptSimpleMeshBuffers()
                buf.vertices=[u.Vector(v[1]*100,v[0]*100,v[2]*100) for v in vertices]
                buf.normals=[u.Vector(v[4],v[3],v[5]) for v in vertices]
                buf.uv0=[u.Vector2D(v[6],v[7]) for v in vertices]
                buf.vertex_colors=[u.LinearColor(v[8],v[9],v[10],1) for v in vertices]
                buf.triangles=[u.IntVector(*v) for v in indices]
                dm.append_buffers_to_mesh(buf,i)
            assert not f.read(1)
        return dm
    for plan in plans.values():
        label=plan['labels'][0]
        obj=lookup[label]
        c=obj.get_component_by_class(u.StaticMeshComponent)
        assert c.static_mesh.get_name() in ('SM_'+plan['previous'],'SM_'+plan['key']),label
        assert str(c.get_collision_profile_name())=='NoCollision'
        names=[row[0] for row in plan['parts'][0][2]]
        materials=[c.get_material(i) for i in range(len(names))]
        assert all(materials) and [m.get_name() for m in materials]==['M_'+n for n in names]
        path='/Game/Courtyard/SM_'+plan['key']
        if E.does_asset_exist(path):
            me=E.load_asset(path)
        else:
            options=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            options.enable_recompute_tangents=True
            options.enable_collision=False
            me,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh_lods(
                [lod(part) for part in plan['parts']],path,options)
            assert me,(path,result)
            me.set_editor_property('static_materials',[u.StaticMaterial(material_interface=m,material_slot_name=n) for n,m in zip(names,materials)])
            assert ses.set_lod_screen_sizes(me,[1.0,plan['screen']]),path
            save(me)
        assert me.get_num_lods()==2
        for instance in plan['labels']:
            item=lookup[instance]
            comp=item.get_component_by_class(u.StaticMeshComponent)
            assert comp.static_mesh.get_name() in ('SM_'+plan['previous'],'SM_'+plan['key']),instance
            assert str(comp.get_collision_profile_name())=='NoCollision'
            assert list(comp.get_materials())==materials
            prepared.append((item,comp,me,materials))
    for obj,c,me,materials in prepared:
        if c.static_mesh!=me:
            obj.modify()
            c.modify()
            c.set_static_mesh(me)
        assert c.static_mesh==me and str(c.get_collision_profile_name())=='NoCollision'
        for i,m in enumerate(materials):
            if c.get_material(i)!=m:c.set_material(i,m)
            assert c.get_material(i)==m
        print('RootUV17I installed',obj.get_actor_label(),me.get_name())
    print('RootUV17I PASS',len(prepared))
fit_bark17i()
