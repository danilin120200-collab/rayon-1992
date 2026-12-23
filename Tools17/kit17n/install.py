"""Run once on the current Block world before recompiling BP_YardDriver17.
Only creates two private fabric instances and two permanently hidden glove actors.
The caller owns the level save and graph write. Safe to rerun after loading Block.
"""
from pathlib import Path
import json
import unreal as u

def install_kit17n():
    store=u.EditorAssetLibrary
    lib=u.MaterialEditingLibrary
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
    assert project.parent.name.lower()=='lab17' and world.get_path_name()=='/Game/Street/Block.Block'
    wd=project.parent.parent/'work'/'kit17n'
    base='/Game/Cast/Wardrobe17/'
    actors=edit.get_all_level_actors()
    def tagged(t):
        items=[a for a in actors if t in map(str,a.tags)]
        assert len(items)<=1,t
        return items[0] if items else None
    hero=tagged('MH17.Hero')
    assert hero is not None
    components={c.get_name():c for c in hero.get_components_by_class(u.SkeletalMeshComponent)}
    for c in tuple(components.values()):
        for tag in c.get_editor_property('component_tags'):
            components[str(tag)]=c
    body=components['Body17']
    outfit=components['Outfit17']
    street=outfit.get_skinned_asset()
    gym=store.load_asset(base+'SK_Courtyard17H')
    assert street.get_name()=='SK_Training17I'
    assert gym and gym.skeleton==street.skeleton==body.get_skinned_asset().skeleton
    assert body.get_num_bones()==outfit.get_num_bones()>200
    slots='Jacket Trouser Ivory Rib Panel Metal Shoe Rubber Midsole'.split()
    assert [str(i.material_slot_name) for i in street.materials]==[x+'17' for x in slots]
    assert [str(i.material_slot_name) for i in gym.materials]==[x+'17' for x in slots if x!='Metal']
    assert [outfit.get_material(i).get_name() for i in range(len(slots))]==['MI_Track_'+x+'17' for x in slots]
    report=dict(body=body.get_skinned_asset().get_path_name(),street=street.get_path_name(),
                gym=gym.get_path_name(),bones=body.get_num_bones(),gloves={},cloth=[])
    for side in 'lr':
        for name in ['hand','index_01','middle_01','ring_01','pinky_01','thumb_01']:
            bone=name+'_'+side
            assert body.get_bone_index(bone)>0,bone
    # Muted light cotton + oxblood shorts with the same knit normals, stitches,
    # UV channels and underlying garment PBR response as the Victor set.
    for name,parent,rgb in [('Top','Shirt',(.414,.399,.318)),('Leg','Short',(.141,.019,.016))]:
        target=base+'MI_Denis17N_'+name
        original=store.load_asset(base+'MI_17_Hero_'+parent)
        assert original
        instance=store.load_asset(target) if store.does_asset_exist(target) else store.duplicate_asset(original.get_path_name(),target)
        assert instance and instance.get_path_name().startswith(target+'.')
        instance.modify()
        for key,mult in [('diffuse_color_1',1.),('diffuse_color_2',1.18),('B_diffuse_color_1',.71),('C_color',.91)]:
            v=u.LinearColor(*(x*mult for x in rgb),1.)
            assert lib.set_material_instance_vector_parameter_value(instance,key,v),key
        lib.update_material_instance(instance)
        actual=lib.get_material_instance_vector_parameter_value(instance,'diffuse_color_1')
        assert max(abs(getattr(actual,axis)-v) for axis,v in zip('rgb',rgb))<.001
        assert store.save_loaded_asset(instance,False)
        report['cloth'].append((instance.get_path_name(),rgb))
    # Reuse the fitted 17G leather and cuff meshes in native hand space.
    # Their original combatant retains his own actor, socket and materials.
    for side in 'LR':
        tag='Glove17N_'+side
        src=tagged('Kit17F_Boris'+side.lower())
        assert src
        src=src.static_mesh_component
        mesh=src.static_mesh
        assert mesh.get_name()=='SM_Kit17GBoris'+side.lower()
        actor=tagged(tag)
        if actor is None:
            actor=edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2600),u.Rotator())
            actor.set_actor_label(tag)
            actor.set_editor_property('tags',[u.Name(tag)])
        assert isinstance(actor,u.StaticMeshActor)
        actor.modify()
        actor.set_actor_enable_collision(False)
        actor.set_actor_hidden_in_game(True)
        actor.set_actor_scale3d(u.Vector(1,1,1))
        comp=actor.static_mesh_component
        comp.modify()
        comp.set_mobility(u.ComponentMobility.MOVABLE)
        comp.set_static_mesh(mesh)
        comp.set_collision_profile_name('NoCollision')
        comp.set_visibility(True,False)
        comp.set_hidden_in_game(False,False)
        comp.set_editor_property('cast_shadow',True)
        comp.set_editor_property('ld_max_draw_distance',0.)
        materials=[]
        for i in range(src.get_num_materials()):
            mat=src.get_material(i)
            assert mat
            comp.set_material(i,mat)
            materials.append(mat.get_path_name())
        assert len(materials)>=2 and comp.static_mesh==mesh
        report['gloves'][tag]=dict(mesh=mesh.get_path_name(),materials=materials,bone='hand_'+side.lower())
    actors=edit.get_all_level_actors()
    for side in 'LR':
        assert tagged('Glove17N_'+side)
    (wd/'installed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print('17N Kit: two gloves, two fabrics, linked to',report['body'],report['bones'],'bones.')
install_kit17n()
