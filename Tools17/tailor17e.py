def install_training17E():
    from pathlib import Path
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block'
    store=u.EditorAssetLibrary
    out='/Game/Cast/Wardrobe17'
    reg=u.AssetRegistryHelpers.get_asset_registry()
    reg.scan_paths_synchronous([out],True)
    material_refs={}
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    who=[a for a in editor.get_all_level_actors() if 'MH17.Hero' in map(str,a.tags)]
    assert len(who)==1,who
    pawn=who[0]
    parts={str(k):c for c in pawn.get_components_by_class(u.SkeletalMeshComponent) for k in c.get_editor_property('component_tags')}
    body=parts['Body17']
    outfit=parts['Outfit17']
    current=outfit.get_skinned_asset()
    assert current and current.get_name() in ('SK_Training17D','SK_Training17E'), current
    sk=body.get_skinned_asset().skeleton
    assert sk==current.skeleton
    key=out+'/SK_Training17E'
    if store.does_asset_exist(key):
        mesh=store.load_asset(key)
    else:
        def props(obj,**attrs):
            for k,v in attrs.items(): obj.set_editor_property(k,v)
            return obj
        srcfile=scratch/'fit17e'/'Training17E.fbx'
        assert srcfile.is_file()
        opts=props(u.FbxImportUI(),automated_import_should_detect_type=False,
           mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,
           import_as_skeletal=True, import_mesh=True, skeleton=sk, create_physics_asset=False,
           import_animations=False, import_materials=False, import_textures=False)
        props(opts.skeletal_mesh_import_data,import_morph_targets=False,
              normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
              import_mesh_lo_ds=False,update_skeleton_reference_pose=False)
        task=props(u.AssetImportTask(),filename=str(srcfile),destination_path=out,
           destination_name='SK_Training17E',automated=True,save=False,replace_existing=False,
           factory=u.FbxFactory(),options=opts)
        cv='Interchange.FeatureFlags.Import.FBX'
        try:
            previous=u.SystemLibrary.get_console_variable_bool_value(cv)
        except Exception:
            previous=True
        try:
            u.SystemLibrary.execute_console_command(level,cv+' 0')
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        finally:
            u.SystemLibrary.execute_console_command(level,cv+(' 1' if previous else ' 0'))
        print('Hero suit E',task.imported_object_paths)
        got=[store.load_asset(s) for s in task.imported_object_paths]
        mesh=next(o for o in got if isinstance(o,u.SkeletalMesh))
    assert mesh.skeleton==sk and mesh.get_path_name()==key+'.SK_Training17E'
    slots=list(mesh.materials)
    print('Hero suit E slots',[(str(i.material_slot_name)) for i in slots],mesh.get_bounds())
    assert 79<mesh.get_bounds().box_extent.z<84 and len(slots)==9
    for slot in slots:
        slotname=str(slot.material_slot_name)
        path=out+'/'+material_refs.get(slotname,'MI_Track_'+slotname)
        material=store.load_asset(path)
        assert material,path
        slot.material_interface=material
    assert {'Jacket17','Trouser17','Rubber17','Shoe17','Ivory17'}.issubset({str(s.material_slot_name) for s in slots})
    mesh.set_editor_property('materials',slots)
    mesh.set_editor_property('physics_asset',None)
    assert store.save_loaded_asset(mesh,False)
    transient=editor.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(0,0,-2030),u.Rotator(),True)
    try:
        comp=transient.get_component_by_class(u.SkeletalMeshComponent)
        comp.set_skinned_asset_and_update(mesh,True)
        assert comp.get_num_bones()==342
    finally:
        editor.destroy_actor(transient)
    assert [str(i.material_slot_name) for i in current.materials]==[str(i.material_slot_name) for i in slots]
    pawn.modify()
    outfit.modify()
    outfit.set_skinned_asset_and_update(mesh,True)
    print('Set outfit',outfit.get_skinned_asset())
    for i,slot in enumerate(slots):
        outfit.set_material(i,slot.material_interface)
    assert outfit.get_skinned_asset()==mesh
    assert outfit.get_num_bones()==body.get_num_bones()==342
    assert all(outfit.get_material(i)==m.material_interface for i,m in enumerate(slots))
    print('Hero suit E ready',mesh.get_name(),len(slots),outfit.get_num_bones())
    print('Save Block after installing the Hero suit E.')
install_training17E()
