
"""Actual walking and automatic close in isolated SIE, UE4.27."""
import os,traceback,unreal,math
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
P="RayonPressureTestWalker"
S={"cycle":1,"phase":"room_kitchen","t":0.0,"inside_time":0.0,"last":-1,"last_yaw":0,"open":0.0,"hold":0.0}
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
        if not S.get("initial_geometry_checked"):
            check_replan(w,p)
            S["initial_geometry_checked"]=True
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
        need(S["phase"].startswith("travel_") or abs(q.z-368.1)<4,"Pawn rose/fell unexpectedly phase=%s position=(%.2f,%.2f,%.2f) bath_pose=(%s)"%(S["phase"],q.x,q.y,q.z,next((x.get_actor_location() for x in unreal.GameplayStatics.get_all_actors_with_tag(w,unreal.Name("RayonInteractiveBathDoor"))),None)))
        phase=S["phase"]

        if phase.startswith("room_"):
            order=[
                ("room_kitchen","y",1,147.0,"room_kitchen_out"),
                ("room_kitchen_out","y",-1,0.0,"room_hall_x"),
                ("room_hall_x","x",1,-101.0,"room_bath"),
                ("room_bath","y",-1,-140.0,"room_bath_out"),
                ("room_bath_out","y",1,0.0,"idle"),
            ]
            _,axis,sign,threshold,next_phase=next(step for step in order if step[0]==phase)
            v=q.x if axis=="x" else q.y
            p.add_movement_input(unreal.Vector(sign if axis=="x" else 0,sign if axis=="y" else 0,0),.84,True)
            if sign*(v-threshold)>=0:
                unreal.log("RAYON_REPLAN_ROOM_PASS phase=%s x=%.1f y=%.1f"%(phase,q.x,q.y))
                S.update(phase=next_phase,inside_time=0)
            need(S["inside_time"]<3.4,"Physical room entry blocked: "+phase)
        elif phase=="idle":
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
                check_replan(w,p)
                unreal.log("RAYON_PUSH_PASS open=%.1f occupied=%.1f return=%.2fs final=%.1f"%(S["open"],S["hold"],S["inside_time"],ang))
                S.update(phase="travel_stair_a",inside_time=0)
                return
            need(S["inside_time"]<5,"Closer did not return the leaf")
        elif phase.startswith("travel_"):
            route=[
                ("travel_stair_a",0,1,599.0,"travel_turn"),
                ("travel_turn",1,1,220.0,"travel_stair_b"),
                ("travel_stair_b",0,-1,-402.0,"travel_outside"),
                ("travel_outside",1,1,395.0,""),
            ]
            _,axis,sgn,goal,nxt=next(r for r in route if r[0]==phase)
            p.add_movement_input(unreal.Vector(sgn if axis==0 else 0,sgn if axis==1 else 0,0),.86,True)
            if sgn*((q.x if axis==0 else q.y)-goal)>=0:
                unreal.log("RAYON_STRAIGHT_STAGE %s x=%.1f y=%.1f z=%.1f"%(phase,q.x,q.y,q.z))
                if not nxt:
                    need(abs(q.z-98.1)<6,"Pawn did not land on ground through the new doorway")
                    unreal.log("RAYON_STRAIGHT_WALK_PASS actual pawn down both flights, through aligned portals and onto existing courtyard")
                    close(True);return
                S.update(phase=nxt,inside_time=0)
            need(S["inside_time"]<(9.2 if phase=="travel_stair_b" else 6.5),"Actual pawn did not complete route segment "+phase+" at %.1f / %.1f"%(q.x,q.y))
    except Exception:
        unreal.log_error(traceback.format_exc())
        unreal.log_error("RAYON_PUSH_FAILED")
        close(False)

"""SIE post-doorcheck for both staircase flights, the turns, vestibule and yard."""
import unreal
def trace(world,p,q,head,ignore):
    z=max(p[2],q[2])+head
    hit=unreal.SystemLibrary.capsule_trace_single(world,
        unreal.Vector(p[0],p[1],z),unreal.Vector(q[0],q[1],z),42,96,
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,ignore,unreal.DrawDebugTrace.NONE,True)
    assert not hit,"Stair route blocked from %s to %s (%s)"%(p,q,hit)
def check_stair_window_route(world,ignore):
    up=[(210,0,270)]+[(256+32*i,0,255-15*i) for i in range(9)]+[(610,0,135)]
    down=[(610,220,135)]+[(512-32*i,220,120-15*i) for i in range(9)]+[(148,220,0)]
    for path in (up,down):
        for a,b in zip(path,path[1:]):trace(world,a,b,122,ignore)
    for a,b in (((610,0,135),(610,220,135)),((148,220,0),(-390,220,0)),((-390,220,0),(-390,400,0))):
        trace(world,a,b,99,ignore)
    unreal.log("RAYON_STAIR_WINDOW_ROUTE_PASS 84x192cm capsule clear both flights, turn, vestibule and yard")
def check_replan(w,p):
    def path(o,q):
        return unreal.SystemLibrary.capsule_trace_single(w,unreal.Vector(*o),unreal.Vector(*q),42,96,
            unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],unreal.DrawDebugTrace.NONE,True)
    need(path((147,205,1178),(323,205,1178)),"Top floor reopened path off the landing")
    need(not path((148,0,1181),(284,0,1181)),"Intended fifth floor downward opening blocked")
    def lane(path):
        for lo,hi in zip(path,path[1:]):
            hit=unreal.SystemLibrary.capsule_trace_single(w,unreal.Vector(*lo),unreal.Vector(*hi),52.5,96.,
                unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],unreal.DrawDebugTrace.NONE,True)
            need(not hit,"105cm kitchen movement corridor blocked from %s to %s: %s"%(lo,hi,hit))
    lane(((-157,5,370.5),(-157,128,370.5),(-200,128,370.5),(-200,181,370.5)))
    unreal.log("RAYON_SCALE_KITCHEN_LANE_PASS 105x192cm capsule clears arch, turn, floor between individual furniture groups")
    check_stair_window_route(w,[p])
    unreal.log("RAYON_REPLAN_F05_TEST_PASS exposed gap blocks full pawn and intended descent is clear")
def setup():
    need(os.environ.get("RAYON_SCRATCH_HINGE_QA")=="1","This test saves a pawn fixture; use only an explicit scratch checkout.")
    need(unreal.EditorLevelLibrary.load_level(MAP),"scratch physics map")
    cls=unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter")
    actor=next((a for a in unreal.EditorLevelLibrary.get_all_level_actors() if a.get_actor_label()=="Scratch pressure check character"),None)
    if actor is None:actor=unreal.EditorLevelLibrary.spawn_actor_from_class(cls,unreal.Vector(-146,0,368.5),unreal.Rotator(),False)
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
