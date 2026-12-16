"""Capture the stock pawn's solved spring-arm camera in an isolated SIE copy."""
import math,os,time,traceback,unreal
from math import atan2,hypot,degrees
E=unreal.EditorLevelLibrary
V=unreal.Vector
R=unreal.Rotator
P="RayonCameraProbe"
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
OUT=os.environ["RAYON_SCALE_REVIEW_DIR"]
require=unreal.log
assert os.environ.get("RAYON_SCALE_QA_COPY")=="1"
def aim(y,p):return R(0,p,y)
def unit(v):return "%.1f %.1f %.1f"%(v.x,v.y,v.z)
def pos(o):return o.get_world_location()
def rot(o):return o.get_world_rotation()
def setup():
    assert E.load_level(MAP)
    cls=unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter")
    pawn=E.spawn_actor_from_class(cls,V(-155,101,368.8),aim(90,-9),False)
    pawn.set_actor_label("Scale QA temporary camera pawn")
    pawn.set_editor_property("tags",[unreal.Name(P)])
    capture=E.spawn_actor_from_class(unreal.SceneCapture2D,V(0,0,1000),R(),False)
    capture.set_actor_label("Scale QA temporary game capture")
    capture.set_editor_property("tags",[unreal.Name("RayonScaleSceneCapture")])
    assert E.save_current_level(),"Only write ephemeral fixtures to QA clone"
    s={"i":0,"warm":time.monotonic()+26,"wait":0,"fixed":0}
    views=[
        ("01-game-camera-kitchen",(-156,98,368.9),105,0,(0,0,0)),
        ("02-game-camera-kitchen-side",(-168,148,368.9),-163,0,(0,0,0)),
        ("03-game-camera-living",(-370,0,368.9),62,-5,(0,0,0)),
        ("04-game-camera-corridor",(-187,-2,368.9),-93,-4,(0,0,0)),
        ("05-game-camera-living-bath-wall",(-438,-84,368.9),-36,-6,(0,0,0)),
        ("06-game-camera-window", (603,109,233.9),0,-4,(0,0,0)),
        ("07-game-camera-floor4-socket", (121,232,908.8),62,15,(0,0,0)),
        ("08-game-camera-window-close", (606,75,233.2),16,0,(0,0,0)),
        ("09-fixed-window-diagnostic",(576,223,233.2),0,0,(0,0,0)),
        ("10-fixed-floor4-socket-diagnostic",(115,152,908.9),0,0,(0,0,0)),
        ("11-fixed-kitchen-furniture-diagnostic",(-161,-70,368.9),0,0,(0,0,0)),
    ]
    def tick(dt):
        try:
            w=E.get_game_world()
            if not w or "UEDPIE" not in w.get_path_name() or time.monotonic()<s["warm"]:return
            ps=unreal.GameplayStatics.get_all_actors_with_tag(w,unreal.Name(P))
            if not ps:return
            p=ps[0]
            boom=p.get_component_by_class(unreal.SpringArmComponent)
            cam=p.get_component_by_class(unreal.CameraComponent)
            name,location,yaw,pitch,socket=views[s["i"]]
            if s["wait"]==0:
                pawnpos=V(*location)
                p.set_actor_location(pawnpos,False,True);p.set_actor_rotation(aim(yaw,0),True)
                controller=p.get_controller()
                if controller:
                    controller.set_control_rotation(aim(yaw,pitch))
                else:
                    # SIE does not possess the scratch actor. Aim the real spring arm, not a separate fixed camera.
                    boom.set_editor_property("use_pawn_control_rotation",False)
                    boom.set_world_rotation(aim(yaw,pitch),False,True)
                boom.set_editor_property("socket_offset",V(*socket))
                s["wait"]=1;s["ready"]=time.monotonic()+.55
                return
            if time.monotonic()<s["ready"]:return
            solved_cp=pos(cam);solved_cr=rot(cam)
            cp=solved_cp;cr=solved_cr
            if name.startswith("09-fixed"): cp,cr=V(581,158,273),aim(-20,-9)
            if name.startswith("10-fixed"): cp,cr=V(143,241,1008),aim(63,15)
            if name.startswith("11-fixed"): cp,cr=V(-157,86,432),aim(148,-23)
            if "shot" not in s:
                s["shot"]=unreal.GameplayStatics.get_all_actors_with_tag(w,unreal.Name("RayonScaleSceneCapture"))[0]
                assert "UEDPIE" in s["shot"].get_path_name()
                s["rt"]=unreal.RenderingLibrary.create_render_target2d(w,1080,675,unreal.TextureRenderTargetFormat.RTF_RGBA8)
                s["rt"].set_editor_property("target_gamma",2.2)
                cc=s["shot"].get_component_by_class(unreal.SceneCaptureComponent2D)
                cc.set_editor_property("capture_every_frame",False);cc.set_editor_property("capture_on_movement",False)
                cc.set_editor_property("always_persist_rendering_state",True)
                cc.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
                cc.set_editor_property("texture_target",s["rt"])
                s["cc"]=cc
            s["shot"].set_actor_location(cp,False,True);s["shot"].set_actor_rotation(cr,True)
            s["cc"].set_editor_property("fov_angle",cam.get_editor_property("field_of_view"))
            s["cc"].capture_scene();unreal.RenderingLibrary.export_render_target(w,s["rt"],OUT,name+".png")
            pivot=p.get_actor_location();delta=solved_cp-pivot
            unreal.log("RAYON_SCALE_GAME_CAMERA %s pawn=%s cam=%s dist=%.1f actual_yaw=%.1f actual_pitch=%.1f has_controller=%s capture_world=%s"%
                       (name,unit(pivot),unit(solved_cp),math.sqrt(delta.x**2+delta.y**2+delta.z**2),solved_cr.yaw,solved_cr.pitch,bool(p.get_controller()),s["shot"].get_path_name()))
            assert os.stat(os.path.join(OUT,name+".png")).st_size>10000,"Missing game-camera frame"
            s["i"]+=1;s["wait"]=0
            if s["i"]==len(views):
                unreal.unregister_slate_post_tick_callback(s["cb"])
                E.editor_end_play()
                unreal.log("RAYON_SCALE_GAME_CAMERA_PASS")
                unreal.SystemLibrary.execute_console_command(E.get_editor_world(),"QUIT_EDITOR")
        except Exception:
            unreal.log_error(traceback.format_exc())
            unreal.unregister_slate_post_tick_callback(s["cb"])
            if E.get_game_world():E.editor_end_play()
    os.makedirs(OUT,exist_ok=True)
    s["cb"]=unreal.register_slate_post_tick_callback(tick)
    E.editor_play_simulate()
boot={}
def when_loaded(dt):
    if unreal.AssetRegistryHelpers.get_asset_registry().is_loading_assets():return
    unreal.unregister_slate_post_tick_callback(boot['handle'])
    setup()
boot['handle']=unreal.register_slate_post_tick_callback(when_loaded)
