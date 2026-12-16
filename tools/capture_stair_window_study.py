
"""Saved UE4 map close-up review, no scene saves."""
import math,os,time,traceback,unreal
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OUT=os.path.join(ROOT,".git","apartment","stair-window-final")
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
def aim(p,q):
    x,y,z=(q[i]-p[i] for i in range(3))
    return unreal.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def run():
    os.makedirs(OUT,exist_ok=True)
    assert unreal.EditorLevelLibrary.load_level(MAP),"Reload the decorated map"
    w=unreal.EditorLevelLibrary.get_editor_world()
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    for f in range(1,5):
        o,e=a["Inner window sill %d"%f].get_actor_bounds(False)
        bo,be=a["Window wall bottom %d"%f].get_actor_bounds(False)
        assert bo.x-be.x-o.x-e.x>.5,"Window sill again intersects wall coverage"
    assert "Landing window - opal shell" in a and "Pressure hinge with damped return" in a
    for key in ("Landing - F1 warm bulb light","Landing - F2 warm bulb light"):
        assert key in a
    assert "Landing - F4 empty dark socket" in a
    views=[
        ("01-half-landing-window",(585,117,280),(690,109,252),72),
        ("02-sill-close-up",(653,111,228),(684,89,194),63),
        ("03-opal-landing-fixture",(160,162,444),(175,289,477),68)
    ]
    camera=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(*views[0][1]),aim(views[0][1],views[0][2]),True)
    c=camera.get_component_by_class(unreal.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame",False);c.set_editor_property("capture_on_movement",False)
    c.set_editor_property("always_persist_rendering_state",True)
    c.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt=unreal.RenderingLibrary.create_render_target2d(w,1120,700,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
    data={"idx":0,"ready":time.monotonic()+24}
    def tick(dt):
        try:
            if time.monotonic()<data["ready"]:return
            n,p,q,f=views[data["idx"]]
            camera.set_actor_location(unreal.Vector(*p),False,True);camera.set_actor_rotation(aim(p,q),True)
            c.set_editor_property("fov_angle",f);c.capture_scene();c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w,rt,OUT,n+".png")
            assert os.stat(os.path.join(OUT,n+".png")).st_size>4000,"Frame "+n
            unreal.log("RAYON_STAIR_WINDOW_FRAME "+n)
            data["idx"]+=1;data["ready"]=time.monotonic()+.5
            if data["idx"]==len(views):
                unreal.unregister_slate_post_tick_callback(data["cb"])
                unreal.EditorLevelLibrary.destroy_actor(camera)
                unreal.log("RAYON_STAIR_WINDOW_RENDER_PASS")
                unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
        except Exception:
            unreal.log_error(traceback.format_exc());unreal.unregister_slate_post_tick_callback(data["cb"])
    data["cb"]=unreal.register_slate_post_tick_callback(tick)
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
