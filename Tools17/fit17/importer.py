import unreal as u
from pathlib import Path
w=Path(__file__).parent
assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()==w.resolve()
assert w.name.lower()=='fit17'
def atelier_import(name):
    store=u.EditorAssetLibrary
    def props(obj,**attrs):
        for k,v in attrs.items(): obj.set_editor_property(k,v)
        return obj
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    u.SystemLibrary.execute_console_command(world,'Interchange.FeatureFlags.Import.FBX 0')
    source=store.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=source.skeleton
    opts=props(u.FbxImportUI(),automated_import_should_detect_type=False,
       mesh_type_to_import=u.FBXImportType.FBXIT_SKELETAL_MESH,
       import_as_skeletal=True, import_mesh=True, skeleton=sk, create_physics_asset=False,
       import_animations=False, import_materials=False, import_textures=False)
    props(opts.skeletal_mesh_import_data,import_morph_targets=False,
          normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,
          import_mesh_lo_ds=False,update_skeleton_reference_pose=False)
    task=props(u.AssetImportTask(),filename=str(w/(name+'.fbx')),destination_path='/Game/Cast/Wardrobe17',
       destination_name='SK_'+name,automated=True,save=False,replace_existing=True,replace_existing_settings=True,
       factory=u.FbxFactory(),options=opts)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    print('IMPORTED',task.imported_object_paths)
    got=[store.load_asset(s) for s in task.imported_object_paths]
    mesh=next(o for o in got if isinstance(o,u.SkeletalMesh))
    print('mesh',mesh.get_name(),mesh.skeleton.get_path_name(),mesh.get_bounds())
    print('slots',[str(i.material_slot_name) for i in mesh.materials])
    assert mesh.skeleton==sk
    actor=editor.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(),u.Rotator(),True)
    try:
       c=actor.get_component_by_class(u.SkeletalMeshComponent)
       def ref(asset):
          c.set_skinned_asset_and_update(asset,True)
          print('skeleton',asset.get_name(),c.get_num_bones())
          bones=['root','pelvis','spine_05','head','upperarm_l','hand_l','foot_l','ball_l']
          for name_ in bones:
              if c.get_bone_index(name_)>=0:
                 print(name_,str(c.get_socket_location(name_)).split('{')[-1],str(c.get_socket_rotation(name_)).split('{')[-1])
       ref(source)
       ref(mesh)
    finally:
       editor.destroy_actor(actor)
    return mesh

