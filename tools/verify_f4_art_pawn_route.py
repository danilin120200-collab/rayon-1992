"""Native mannequin route from F4 threshold up both flights; run on disposable art checkout only."""
import os,time,traceback,unreal as u
E=u.EditorLevelLibrary
M='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
TAG='RayonF4ArtRouteQA'
S={'i':0,'seconds':0.,'last':-1}
targets=(
 ('leave_F4_landing','x',1,235,908.,944.),
 ('up_lower_flight','x',1,603,1032.,1059.),
 ('past_window_half_landing','y',-1,4,1035.,1053.),
 ('up_upper_flight','x',-1,229,1168.,1194.),
)
def v(p):return u.Vector(*p)
def close():
    if 'tick' in S:u.unregister_slate_post_tick_callback(S['tick'])
    if E.get_game_world():E.editor_end_play()
    u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
def run(_):
    try:
        w=E.get_game_world()
        if not w or 'UEDPIE' not in w.get_path_name():return
        pawns=u.GameplayStatics.get_all_actors_with_tag(w,u.Name(TAG))
        assert len(pawns)==1
        p=pawns[0];q=p.get_actor_location()
        phase,axis,direction,threshold,z0,z1=targets[S['i']]
        dt=u.GameplayStatics.get_world_delta_seconds(w)
        S['seconds']+=dt
        x=q.x if axis=='x' else q.y
        if direction*(x-threshold)>=0:
            assert z0<q.z<z1, phase+' unexpected physical elevation '+str(q)
            u.log('RAYON_F4_ROUTE_STEP '+phase+' '+str(q))
            S['i']+=1;S['seconds']=0
            if S['i']==len(targets):
                u.log('RAYON_F4_ROUTE_PASS native pawn left F4 threshold, used both flights and passed window half-landing')
                close()
            return
        assert S['seconds']<5.5 and q.z>875,'Blocked or fallen in '+phase+' '+str(q)
        d=direction*min(.87,max(.27,abs(threshold-x)/32))
        p.add_movement_input(v((d,0,0) if axis=='x' else (0,d,0)),1.0,True)
    except Exception:
        u.log_error(traceback.format_exc());u.log_error('RAYON_F4_ROUTE_FAIL');close()
def setup():
    assert os.environ.get('RAYON_F4_ROUTE_SCRATCH')=='1'
    assert E.load_level(M)
    assert any(a.get_actor_label()=='RAYON F4 ART - SM_F4_PorcelainRosette' for a in E.get_all_level_actors()),'Applied candidate absent'
    cls=u.EditorAssetLibrary.load_blueprint_class('/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter')
    pawn=E.spawn_actor_from_class(cls,v((115,220,908.5)),u.Rotator(),False)
    pawn.set_actor_label('Scratch F4 art route occupant')
    pawn.set_editor_property('tags',[u.Name(TAG)])
    comp=pawn.get_component_by_class(u.CharacterMovementComponent)
    comp.set_editor_property('run_physics_with_no_controller',True)
    comp.set_editor_property('max_walk_speed',145.)
    assert E.save_current_level(),'Save test pawn only to disposable map'
    S['tick']=u.register_slate_post_tick_callback(run)
    E.editor_play_simulate()
setup()
