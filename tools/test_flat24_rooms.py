
"""Template capsule actually walks each new doorway. Saves a pawn in scratch only."""
import os,traceback,unreal
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
TAG=unreal.Name("RayonCompactRoomTest")
S={"phase":0,"t":0,"last":-1}
def done():
    if "cb" in S:unreal.unregister_slate_post_tick_callback(S["cb"])
    if unreal.EditorLevelLibrary.get_game_world():unreal.EditorLevelLibrary.editor_end_play()
    # Let SIE release its physics scenes before exiting the offscreen editor.
    unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(),"QUIT_EDITOR")
def tick(dt):
    try:
        w=unreal.EditorLevelLibrary.get_game_world()
        if not w or "UEDPIE" not in w.get_path_name():return
        p=unreal.GameplayStatics.get_all_actors_with_tag(w,TAG)
        assert len(p)==1,"Scratch playable pawn not found"
        p=p[0];pos=p.get_actor_location()
        d=((0,158,1),(1,0,-1),(2,-156,-1),(3,0,1))[S["phase"]]
        S["t"]+=unreal.GameplayStatics.get_world_delta_seconds(w)
        assert abs(pos.z-368.1)<2.1,"Floor level drift"
        # Only use the walk axis; no teleporting between rooms.
        p.add_movement_input(unreal.Vector(0,d[2],0),0.85,True)
        i=int(S["t"]*3)
        if S["last"]!=i:
            unreal.log("RAYON_ROOM_STEP phase=%d x=%.1f y=%.1f z=%.1f"%(d[0],pos.x,pos.y,pos.z));S["last"]=i
        assert S["t"]<3.6,"Room doorway/fixture obstructed phase %d"%d[0]
        if d[2]*(pos.y-d[1])>=0:
            unreal.log("RAYON_ROOM_LEG_PASS phase=%d x=%.1f y=%.1f original_capsule=clear"%(d[0],pos.x,pos.y))
            S["phase"]+=1;S["t"]=0;S["last"]=-1
            if S["phase"]==4:
                unreal.log("RAYON_APARTMENT_CAPSULE_PASS galley in/out and sanuzel in/out with native template movement")
                done()
    except Exception:
        unreal.log_error(traceback.format_exc());done()
def run():
    assert os.environ.get("RAYON_SCRATCH_ROOM_QA")=="1","Refuse to save fixtures in the real project"
    assert unreal.EditorLevelLibrary.load_level(MAP),"Open scratch apartment"
    cls=unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter")
    a=unreal.EditorLevelLibrary.spawn_actor_from_class(cls,unreal.Vector(-103,0,368.5),unreal.Rotator(),False)
    a.set_actor_label("Scratch only compact room walk QA");a.set_editor_property("tags",[TAG])
    c=a.get_component_by_class(unreal.CharacterMovementComponent)
    c.set_editor_property("run_physics_with_no_controller",True);c.set_editor_property("max_walk_speed",150.0)
    assert unreal.EditorLevelLibrary.save_current_level(),"Save scratch fixture"
    S["cb"]=unreal.register_slate_post_tick_callback(tick)
    unreal.EditorLevelLibrary.editor_play_simulate()
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
