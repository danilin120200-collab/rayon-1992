"""Stage the two actors in the open lab17 Block map. The coordinating builder saves it."""
def victor17_place():
    from pathlib import Path
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block',level.get_path_name()
    editor=u.get_editor_subsystem(u.EditorActorSubsystem)
    cls=E.load_blueprint_class('/Game/Logic/BP_MH17')
    assert cls
    roster=list(editor.get_all_level_actors())
    def match(tag):
        return [a for a in roster if any(str(i)==tag for i in a.tags)]
    added=[]
    result={}
    try:
        # Keep the original tagged pose rigs in place as gameplay interaction proxies.
        for role,coords,yaw in [('Hero',(0,0,-1033),-90.),('NPC',(368.2,626.,4.),39.)]:
            tag='MH17.'+role
            found=match(tag)
            assert len(found)<=1,(tag,found)
            if found:
                actor=found[0]
                assert actor.get_class()==cls,(tag,actor.get_class(),cls)
                actor.modify()
                actor.set_actor_location_and_rotation(u.Vector(*coords),u.Rotator(yaw=yaw),False,True)
            else:
                actor=editor.spawn_actor_from_class(cls,u.Vector(*coords),u.Rotator(yaw=yaw))
                assert actor,role
                added.append(actor)
                actor.modify()
            actor.set_actor_label('MH17_'+role)
            actor.set_editor_property('tags',[u.Name(tag)])
            actor.set_actor_enable_collision(False)
            actor.set_actor_hidden_in_game(False)
            actor.set_actor_scale3d(u.Vector(1,1,1))
            parts=victor17_check(actor)
            outfit=parts['Outfit17']
            outfit.modify()
            slots=victor17_draw_clothes(outfit,role)
            print('Victor17 placed',role,actor.get_actor_location(),actor.get_actor_rotation(),slots)
            result[role]=actor
        old=match('Viktor')
        assert len(old)==1,old
        old[0].modify()
        old[0].set_actor_hidden_in_game(True)
        print('Victor17 kept original Viktor interaction rig hidden',old[0].get_name())
    except:
        for actor in added:
            editor.destroy_actor(actor)
        raise
    print('Victor17 pending Block map save',len(result))
    return result
victor17_placed=victor17_place()
