
"""GPU review for original compact landing details, no persistent scene changes."""
import os,math,time,traceback,unreal
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
OUT=os.path.join(ROOT,".git","apartment","landing-detail")
def run():
    os.makedirs(OUT,exist_ok=True)
    assert unreal.EditorLevelLibrary.load_level(MAP),"Load saved cabinet"
    w=unreal.EditorLevelLibrary.get_editor_world()
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    cab=a["Landing - closed gray breaker cabinet"].static_mesh_component
    assert cab.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION,"Decorative panel must not obstruct sight or capsule"
    assert "Pressure hinge with damped return" in a
    assert "Galley - ivory enamel refrigerator cabinet" in a
    assert "SanuzelCompactEnamelBath" in a
    view=[
        ("01-landing-detail",(210,175,430),(176,307,418),68),
        ("02-four-flat-landing",(218,104,428),(0,105,395),106),
        ("03-stair-wear",(176,104,421),(322,314,387),80)]
    def look(eye,aim):
        x,y,z=(aim[i]-eye[i] for i in range(3))
        return unreal.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
    eye=view[0][1];aim=view[0][2]
    cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(*eye),look(eye,aim),True)
    c=cam.get_component_by_class(unreal.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame",False)
    c.set_editor_property("capture_on_movement",False)
    c.set_editor_property("always_persist_rendering_state",True)
    c.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt=unreal.RenderingLibrary.create_render_target2d(w,1080,675,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
    s={"i":0,"after":time.monotonic()+22}
    def tick(dt):
        try:
            if time.monotonic()<s["after"]:return
            n,eye,aim,fov=view[s["i"]]
            cam.set_actor_location(unreal.Vector(*eye),False,True)
            cam.set_actor_rotation(look(eye,aim),True)
            c.set_editor_property("fov_angle",fov)
            c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w,rt,OUT,n+".png")
            assert os.stat(os.path.join(OUT,n+".png")).st_size>3000
            unreal.log("RAYON_LANDING_DETAIL_FRAME "+n)
            s["i"]+=1;s["after"]=time.monotonic()+.45
            if s["i"]==len(view):
                unreal.unregister_slate_post_tick_callback(s["cb"])
                unreal.EditorLevelLibrary.destroy_actor(cam)
                unreal.log("RAYON_LANDING_DETAIL_RENDER_PASS")
                unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
        except Exception:
            unreal.log_error(traceback.format_exc());unreal.unregister_slate_post_tick_callback(s["cb"])
    s["cb"]=unreal.register_slate_post_tick_callback(tick)
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
