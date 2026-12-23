"""Apply a locally imported, tested suit to the hero instance only. Map saved by coordinator."""
def victor17_track():
    from pathlib import Path
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block'
    store=u.EditorAssetLibrary
    reg=u.AssetRegistryHelpers.get_asset_registry()
    reg.scan_paths_synchronous(['/Game/Cast/Wardrobe17'],True)
    garment=store.load_asset('/Game/Cast/Wardrobe17/SK_Training17')
    assert garment and len(garment.materials)==9,garment
    assert all(m.material_interface for m in garment.materials)
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    who=[a for a in editor.get_all_level_actors() if 'MH17.Hero' in map(str,a.tags)]
    assert len(who)==1,who
    pawn=who[0]
    parts={str(k):c for c in pawn.get_components_by_class(u.SkeletalMeshComponent) for k in c.get_editor_property('component_tags')}
    body=parts['Body17']
    outfit=parts['Outfit17']
    assert body.get_skinned_asset().skeleton==garment.skeleton
    pawn.modify()
    outfit.modify()
    outfit.set_skinned_asset_and_update(garment,True)
    print('Set outfit',outfit.get_skinned_asset())
    for i,slot in enumerate(garment.materials):
        outfit.set_material(i,slot.material_interface)
    assert outfit.get_skinned_asset()==garment
    assert outfit.get_num_bones()==body.get_num_bones()==342
    assert all(outfit.get_material(i)==m.material_interface for i,m in enumerate(garment.materials))
    print('Hero tracksuit ready',outfit.get_num_bones(),garment.get_bounds(),[str(k.material_slot_name) for k in garment.materials])
    print('Save Block after installing the hero tracksuit.')
victor17_track()

