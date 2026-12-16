
"""Noninteractive cooked-map-style GPU inspection of Flat 24's two new rooms."""
import math,os,time,traceback,unreal
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OUT=os.path.join(ROOT,".git","apartment","review-final")
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
def R(eye,at):
    x,y,z=(at[i]-eye[i] for i in range(3))
    return unreal.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def run():
    os.makedirs(OUT,exist_ok=True)
    assert unreal.EditorLevelLibrary.load_level(MAP), "Open galley and bath"
    w=unreal.EditorLevelLibrary.get_editor_world()
    names={a.get_actor_label() for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    required={"Galley - ivory enamel refrigerator cabinet","GalleyEnamelSink","SanuzelCompactEnamelBath","SanuzelPorcelainPan","Pressure hinge with damped return"}
    assert required<=names, "Saved room model or working entry door missing"
    v=[
        ("01-hall",(-350,8,431),(-86,-3,398),104),
        ("02-galley",(-138,124,430),(-137,233,388),107),
        ("03-enamel-sink",(-174,163,413),(-237,207,355),75),
        ("04-sanuzel",(-100,-116,425),(-110,-216,354),110),
        ("05-sanuzel-wash",(-119,-148,421),(-37,-195,359),102)]
    cam=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(*v[0][1]),R(v[0][1],v[0][2]),True)
    c=cam.get_component_by_class(unreal.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame",False);c.set_editor_property("capture_on_movement",False)
    c.set_editor_property("always_persist_rendering_state",True)
    c.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt=unreal.RenderingLibrary.create_render_target2d(w,1152,720,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
    st={"idx":0,"at":time.monotonic()+30}
    def draw(dt):
        try:
            if time.monotonic()<st["at"]:return
            n,eye,at,fov=v[st["idx"]]
            cam.set_actor_location(unreal.Vector(*eye),False,True)
            cam.set_actor_rotation(R(eye,at),True)
            c.set_editor_property("fov_angle",fov)
            c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w,rt,OUT,n+".png")
            assert os.stat(os.path.join(OUT,n+".png")).st_size>3500, n+" not ready"
            unreal.log("RAYON_APARTMENT_FRAME "+n)
            st["idx"]+=1;st["at"]=time.monotonic()+.6
            if st["idx"]==len(v):
                unreal.unregister_slate_post_tick_callback(st["cb"])
                unreal.EditorLevelLibrary.destroy_actor(cam)
                unreal.log("RAYON_APARTMENT_RENDER_PASS")
                unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
        except Exception:
            unreal.log_error(traceback.format_exc());unreal.unregister_slate_post_tick_callback(st["cb"])
    st["cb"]=unreal.register_slate_post_tick_callback(draw)
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
