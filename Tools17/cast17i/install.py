"""17I continuous sleeve fitting. Run in the open lab17 Block world after the 17F casting unit.
No world save here. BP_MH17 keeps its runtime LeaderPose event and all clocks."""
def install_cast17i():
    from pathlib import Path
    import json
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    assert level.get_path_name()=='/Game/Street/Block.Block'
    store=u.EditorAssetLibrary
    out='/Game/Cast/Wardrobe17'
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    old={a.get_actor_label():a for a in editor.get_all_level_actors()}
    roster=json.loads((scratch/'crowd17f'/'installed.json').read_text('utf8'))
    tags=[v['actor'] for v in roster.values() if v['outfit'].split('/')[-1].split('.')[0] in ('SK_Training17E','SK_Training17I')]
    assert set(tags)=={'MH17F_'+k for k in ('Sergey','Andrey','Grigory','Yura','Nikolay')} and len(tags)==5
    heroes=[a for a in old.values() if 'MH17.Hero' in map(str,a.tags)]
    assert len(heroes)==1
    old['MH17.Hero']=heroes[0]
    tags.append('MH17.Hero')
    def components(a):
        parts={v.get_name():v for v in a.get_components_by_class(u.SkeletalMeshComponent)}
        if a==heroes[0]:
            parts.update({str(t):v for v in parts.values() for t in v.get_editor_property('component_tags')})
        return parts
    def leader(c):
        try:return c.get_editor_property('leader_pose_component')
        except Exception:return None
    u.AssetRegistryHelpers.get_asset_registry().scan_paths_synchronous([out],True)
    original=store.load_asset(out+'/SK_Training17E')
    sk=original.skeleton
    def names(o):return [str(s.material_slot_name) for s in o.materials]
    slots=names(original)
    state={}
    for tag in tags:
        a=old[tag]
        assert tag in map(str,a.tags)
        parts=components(a)
        suit=parts['Outfit17']
        assert suit.get_skinned_asset().get_name() in ('SK_Training17E','SK_Training17I')
        assert names(suit.get_skinned_asset())==slots
        assert sk==parts['Body17'].get_skinned_asset().skeleton
        active=[suit.get_material(j) for j in range(len(slots))]
        assert all(active),tag
        if tag!='MH17.Hero':assert active[0].get_name()=='MI_'+tag[6:]+'_Top' and active[1].get_name()=='MI_'+tag[6:]+'_Leg',tag
        state[tag]=(active,leader(suit),parts['Body17'].get_editor_property('animation_data').get_editor_property('anim_to_play'))
    key=out+'/SK_Training17I'
    if store.does_asset_exist(key):
        mesh=store.load_asset(key)
    else:
        def props(obj,**attrs):
            for k,v in attrs.items():obj.set_editor_property(k,v)
            return obj
        srcfile=scratch/'cast17i'/'Training17I.fbx'
        assert srcfile.is_file()
        opts=props(u.FbxImportUI(),automated_import_should_detect_type=False,
           mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,
           import_as_skeletal=True, import_mesh=True, skeleton=sk, create_physics_asset=False,
           import_animations=False, import_materials=False, import_textures=False)
        props(opts.skeletal_mesh_import_data,import_morph_targets=False,
              normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
              import_mesh_lo_ds=False,update_skeleton_reference_pose=False)
        task=props(u.AssetImportTask(),filename=str(srcfile),destination_path=out,
           destination_name='SK_Training17I',automated=True,save=False,replace_existing=False,
           factory=u.FbxFactory(),options=opts)
        cv='Interchange.FeatureFlags.Import.FBX'
        try:previous=u.SystemLibrary.get_console_variable_bool_value(cv)
        except Exception:previous=True
        try:
            u.SystemLibrary.execute_console_command(level,cv+' 0')
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        finally:
            u.SystemLibrary.execute_console_command(level,cv+(' 1' if previous else ' 0'))
        got=[store.load_asset(s) for s in task.imported_object_paths]
        mesh=next(o for o in got if isinstance(o,u.SkeletalMesh))
    assert mesh.skeleton==sk and mesh.get_path_name()==key+'.SK_Training17I'
    assert names(mesh)==slots,(names(mesh),slots)
    assert abs(mesh.get_bounds().box_extent.z-original.get_bounds().box_extent.z)<.2
    newslots=list(mesh.materials)
    for i,slot in enumerate(newslots):
        slot.material_interface=original.materials[i].material_interface
    mesh.set_editor_property('materials',newslots)
    mesh.set_editor_property('physics_asset',None)
    assert store.save_loaded_asset(mesh,False)
    report={}
    for tag in tags:
        actor=old[tag]
        current=components(actor)
        active,prior,anim=state[tag]
        s=current['Outfit17']
        actor.modify()
        s.modify()
        s.set_skinned_asset_and_update(mesh,True)
        for i,mi in enumerate(active):s.set_material(i,mi)
        current=components(actor)
        s=current['Outfit17']
        body=current['Body17']
        if prior and leader(s)!=prior:s.set_leader_pose_component(prior,True,False)
        assert s.get_skinned_asset()==mesh and s.get_num_bones()==body.get_num_bones()
        assert all(s.get_material(i)==m for i,m in enumerate(active)),tag
        assert body.get_editor_property('animation_data').get_editor_property('anim_to_play')==anim
        assert leader(s)==prior
        report[tag]=dict(mesh=mesh.get_path_name(),materials=[m.get_name() for m in active],bones=s.get_num_bones(),leader=prior.get_name() if prior else 'BP_MH17 at runtime')
    (scratch/'cast17i'/'installedI.json').write_text(json.dumps(report,indent=2),encoding='utf8')
    print('CAST17I',len(report),mesh.get_path_name(),slots)
install_cast17i()
