"""Disposable F5 finish verification: real ThirdPersonCharacter, fixed 60 Hz."""
import os,traceback,unreal as u
E=u.EditorLevelLibrary
M='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
TAG='RayonF5ArtRouteQAPawn'
d={'phase':0,'t':0}
def v(p):return u.Vector(*p)
def stop():
    u.unregister_slate_post_tick_callback(d['tick'])
    E.editor_end_play()
    u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
def tick(_):
    try:
        w=E.get_game_world()
        if not w or 'UEDPIE' not in w.get_path_name():return
        pawns=u.GameplayStatics.get_all_actors_with_tag(w,u.Name(TAG))
        assert len(pawns)==1
        p=pawns[0];q=p.get_actor_location()
        phase=d['phase'];d['t']+=u.GameplayStatics.get_world_delta_seconds(w)
        move=[(1,0,0),(-1,0,0),(0,-1,0),(1,0,0)][phase]
        done=(d['t']>1.3, q.x<142, q.y<4, q.x>315)[phase]
        if done:
            if phase==0:assert 174<q.x<207 and 1173<q.z<1186,'guard contact '+str(q)
            if phase==1:assert 1173<q.z<1186,'guard retreat height '+str(q)
            if phase==2:assert 115<q.x<155 and 1173<q.z<1186,'turn '+str(q)
            if phase==3:assert 1110<q.z<1181,'downward route floor '+str(q)
            u.log('RAYON_F5_REAL_STEP '+str((phase,q.x,q.y,q.z)))
            d['phase']+=1;d['t']=0
            if phase==3:
                u.log('RAYON_F5_REAL_PASS guard actually stopped pawn, retreat and descent remained clear')
                stop()
            return
        assert d['t']<4 and q.z>1110,str((phase,d['t'],q))
        p.add_movement_input(v(move),.85,True)
    except Exception:
        u.log_error(traceback.format_exc());u.log_error('RAYON_F5_REAL_FAIL');stop()

def setup():
    assert os.environ.get('RAYON_F5_ROUTE_SCRATCH')=='1'
    assert E.load_level(M)
    assert any(a.get_actor_label()=='Upper landing west wall F05' and a.static_mesh_component.get_material(0).get_name()=='M_F5_AgedMintAndPlaster' for a in E.get_all_level_actors())
    cls=u.EditorAssetLibrary.load_blueprint_class('/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter')
    pawn=E.spawn_actor_from_class(cls,v((112,205,1178.5)),u.Rotator(),False)
    pawn.set_actor_label('Disposable native F5 route occupant')
    pawn.set_editor_property('tags',[u.Name(TAG)])
    c=pawn.get_component_by_class(u.CharacterMovementComponent)
    c.set_editor_property('run_physics_with_no_controller',True)
    c.set_editor_property('max_walk_speed',140.)
    assert E.save_current_level()
    d['tick']=u.register_slate_post_tick_callback(tick)
    E.editor_play_simulate()
setup()
