
"""Actual walking and automatic close in isolated SIE, UE4.27."""
import os,traceback,unreal,math
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
P="RayonPressureTestWalker"
S={"cycle":1,"phase":"idle","t":0.0,"inside_time":0.0,"last":-1,"last_yaw":0,"open":0.0,"hold":0.0}
def close(ok):
    if "cb" in S:unreal.unregister_slate_post_tick_callback(S["cb"])
    if unreal.EditorLevelLibrary.get_game_world():unreal.EditorLevelLibrary.editor_end_play()
    unreal.SystemLibrary.execute_console_command(unreal.EditorLevelLibrary.get_editor_world(),"QUIT_EDITOR")
def need(a,m):
    if not a:raise RuntimeError(m)
def test(dt):
    try:
        w=unreal.EditorLevelLibrary.get_game_world()
        if not w or "UEDPIE" not in w.get_path_name():return
        get=lambda name:unreal.GameplayStatics.get_all_actors_with_tag(w,unreal.Name(name))
        p=get(P)
        door=get("RayonHingedEntryLeaf")
        h=get("RayonPressureHinge")
        need(len(p)==len(door)==len(h)==1,"scratch actors not duplicated")
        p=p[0];door=door[0];h=h[0]
        step=unreal.GameplayStatics.get_world_delta_seconds(w)
        S["t"]+=step
        S["inside_time"]+=step
        q=p.get_actor_location()
        loc=door.get_actor_location()
        yaw=door.get_actor_rotation().yaw
        vel=door.static_mesh_component.get_physics_angular_velocity_in_degrees()
        ang=-yaw
        i=int(S["t"]*4)
        if i!=S["last"]:
            unreal.log("RAYON_PUSH_TICK t=%.2f phase=%s pawn=(%.1f,%.1f,%.1f) door=(%.1f,%.1f,%.1f) yaw=%.1f velZ=%.1f"%
                       (S["t"],S["phase"],q.x,q.y,q.z,loc.x,loc.y,loc.z,yaw,vel.z))
            S["last"]=i
        need(ang>-5,"Physical door swung in the wrong direction")
        need(abs(loc.z-381)<2.1,"Door leaf vertical displacement")
        need(abs(q.z-368.1)<4,"Pawn rose/fell unexpectedly")
        phase=S["phase"]
        if phase=="idle":
            need(abs(yaw)<1.5,"Door moved without contact")
            if S["inside_time"]>2.8:
                unreal.log("RAYON_PUSH_IDLE_MEASURE yaw=%.2f"%(yaw))
                S.update(phase="push",inside_time=0)
        elif phase=="push":
            p.add_movement_input(unreal.Vector(1,0,0),1.0,True)
            if q.x < -33:need(abs(yaw)<1.5,"Door began before threshold pressure")
            if ang>S["open"]:S["open"]=ang
            if q.x>57 and ang>44:
                unreal.log("RAYON_PUSH_CONTACT_PASS yaw=%.1f x=%.1f"%(yaw,q.x))
                S.update(phase="occupied",inside_time=0)
            need(S["inside_time"]<3.5,"Walker could not push through physical door")
        elif phase=="occupied":
            need(ang>20,"Door closed on occupying capsule")
            S["hold"]=ang
            if S["inside_time"]>=.80:
                S.update(phase="back" if S["cycle"]==1 else "clear",inside_time=0)
        elif phase=="back":
            p.add_movement_input(unreal.Vector(-1,0,0),1.0,True)
            if q.x<-108:
                unreal.log("RAYON_PUSH_REVERSE_PASS returned through still-open door x=%.1f"%q.x)
                S.update(phase="reset",inside_time=0,cycle=2)
            need(S["inside_time"]<2.5,"Walker could not return while the door was open")
        elif phase=="reset":
            if S["inside_time"]>1.25 and abs(yaw)<1.5:
                S.update(phase="push",inside_time=0)
            need(S["inside_time"]<4.5,"Door did not settle before second opening")
        elif phase=="clear":
            p.add_movement_input(unreal.Vector(1,0,0),1.0,True)
            if q.x>=169:
                S.update(phase="return",inside_time=0,last_yaw=ang)
                unreal.log("RAYON_PUSH_CAPSULE_CLEAR pawn_x=%.1f yaw=%.1f"%(q.x,yaw))
            need(S["inside_time"]<2,"Walker could not exit clear")
        elif phase=="return":
            if S["inside_time"]>0.35:
                need(ang-S["last_yaw"]<8,"Door bounced or reopened while unoccupied")
            S["last_yaw"]=ang
            if abs(yaw)<1.5 and S["inside_time"]>.6:
                unreal.log("RAYON_PUSH_PASS open=%.1f occupied=%.1f return=%.2fs final=%.1f"%(S["open"],S["hold"],S["inside_time"],ang))
                close(True)
                return
            need(S["inside_time"]<5,"Closer did not return the leaf")
    except Exception:
        unreal.log_error(traceback.format_exc())
        unreal.log_error("RAYON_PUSH_FAILED")
        close(False)

def setup():
    need(os.environ.get("RAYON_SCRATCH_HINGE_QA")=="1","This test saves a pawn fixture; use only an explicit scratch checkout.")
    need(unreal.EditorLevelLibrary.load_level(MAP),"scratch physics map")
    cls=unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter")
    actor=next((a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label()=="Scratch pressure check character"),None)
    if actor is None:actor=unreal.EditorLevelLibrary.spawn_actor_from_class(cls,unreal.Vector(-124,0,368.5),unreal.Rotator(),False)
    actor.set_editor_property("tags",[unreal.Name(P)])
    actor.set_actor_label("Scratch pressure check character")
    comp=actor.get_component_by_class(unreal.CharacterMovementComponent)
    comp.set_editor_property("run_physics_with_no_controller",True)
    comp.set_editor_property("max_walk_speed",165.0)
    unreal.log("RAYON_PUSH_TEMPLATE interaction=%s impulse=%s push=%s"%
               (comp.get_editor_property("enable_physics_interaction"),comp.get_editor_property("initial_push_force_factor"),
                comp.get_editor_property("push_force_factor")))
    need(unreal.EditorLevelLibrary.save_current_level(),"save only scratch fixture")
    S["cb"]=unreal.register_slate_post_tick_callback(test)
    unreal.EditorLevelLibrary.editor_play_simulate()
try:setup()
except Exception:unreal.log_error(traceback.format_exc());raise
