"""Offscreen review of room proportions, safe stairs and higher windows."""
import math,os,time,traceback,unreal
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)));OUT=os.environ.get("RAYON_REPLAN_CAPTURE_DIR") or os.path.join(ROOT,".git","replan","review")
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
def turn(p,q):
    x,y,z=(q[i]-p[i] for i in range(3))
    return unreal.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def run():
    os.makedirs(OUT,exist_ok=True);assert unreal.EditorLevelLibrary.load_level(MAP)
    w=unreal.EditorLevelLibrary.get_editor_world()
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    needed={"Galley revised - rounded Formica table","Bath revised - hinged oil-painted wooden leaf","Flat 24 revised - number on swinging leaf",
       "F05 - continuous rounded top guard","Under flight - closed utility panel","Stair aperture - weathered sill 1"}
    assert needed<=a.keys(),"Saved corrections missing"
    assert "Exit direction" not in a and "Exit plaque" not in a
    assert a["Flat 19 - closed leaf"].get_actor_location().x<30 and a["Flat 19 - closed leaf"].get_actor_location().y<120
    assert a["F05 - same-footprint continuous safety collision"].static_mesh_component.get_collision_enabled()==unreal.CollisionEnabled.QUERY_AND_PHYSICS
    views=[
      ("01-wider-kitchen",(-154,68,434),(-172,212,380),109),
      ("02-kitchen-clear-aisle",(-64,149,426),(-262,177,372),96),
      ("03-bathroom-and-leaf",(-98,-103,430),(-115,-214,360),105),
      ("04-tile-stays-inside",(-112,-23,432),(-113,-145,395),84),
      ("05-higher-stair-window",(580,109,311),(690,103,289),77),
      ("06-fifth-floor-guard",(146,182,1235),(253,130,1133),92),
      ("07-floor-one-flat-and-bay",(108,103,158),(38,72,125),105),
      ("08-rounded-stair-detail",(465,-15,315),(423,106,267),65)
    ]
    p=views[0][1];q=views[0][2]
    cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(*p),turn(p,q),True)
    c=cam.get_component_by_class(unreal.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame",False);c.set_editor_property("capture_on_movement",False)
    c.set_editor_property("always_persist_rendering_state",True)
    c.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt=unreal.RenderingLibrary.create_render_target2d(w,1152,720,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
    data={"i":0,"start":time.monotonic()+28}
    def tick(dt):
        try:
            if time.monotonic()<data["start"]:return
            n,p,q,f=views[data["i"]]
            cam.set_actor_location(unreal.Vector(*p),False,True);cam.set_actor_rotation(turn(p,q),True);c.set_editor_property("fov_angle",f)
            c.capture_scene();unreal.RenderingLibrary.export_render_target(w,rt,OUT,n+".png")
            assert os.stat(os.path.join(OUT,n+".png")).st_size>5000
            unreal.log("RAYON_REPLAN_FRAME "+n)
            data["i"]+=1;data["start"]=time.monotonic()+.5
            if data["i"]==len(views):
                unreal.unregister_slate_post_tick_callback(data["cb"]);unreal.EditorLevelLibrary.destroy_actor(cam)
                unreal.log("RAYON_REPLAN_RENDER_PASS")
                unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
        except Exception:unreal.log_error(traceback.format_exc());unreal.unregister_slate_post_tick_callback(data["cb"])
    data["cb"]=unreal.register_slate_post_tick_callback(tick)
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
