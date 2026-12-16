
"""Offscreen review angles for the four-flat walk-up and entrance props."""
import os,math,time,traceback,unreal
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OUT=os.path.join(ROOT,".git","landing","review-final")
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
def look(eye,at):
    x,y,z=(at[i]-eye[i] for i in range(3))
    return unreal.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def run():
    os.makedirs(OUT,exist_ok=True)
    if not unreal.EditorLevelLibrary.load_level(MAP):raise RuntimeError("Open saved walk-up")
    w=unreal.EditorLevelLibrary.get_editor_world()
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    if len([n for n in a if n.startswith("Flat ") and n.endswith("closed leaf")])!=19:raise RuntimeError("Missing neighbours")
    if "Apartment - original soft hanging jacket" not in a:raise RuntimeError("Original coat did not persist")
    for f in range(1,6):
        z=(f-1)*270
        b=a["Landing - F%d porcelain floor numeral"%f].get_actor_bounds(False)[0]
        if abs(b.z-(z+157))>.8:raise RuntimeError("Floor number off center")
    v=[
        ("01-floor2-pair",(216,93,421),(1,99,397),100),
        ("02-floor2-south",(191,109,422),(57,-80,411),91),
        ("03-floor2-plaque",(204,208,431),(175,310,431),62),
        ("04-soft-jacket",(-182,-102,443),(-105,-238,410),52),
        ("05-shoe-detail",(-179,-84,329),(-110,-183,283),51),
        ("06-floor3-full",(216,122,704),(5,104,668),111)
    ]
    camera=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(*v[0][1]),look(v[0][1],v[0][2]),True)
    c=camera.get_component_by_class(unreal.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame",False);c.set_editor_property("capture_on_movement",False)
    c.set_editor_property("always_persist_rendering_state",True)
    c.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt=unreal.RenderingLibrary.create_render_target2d(w,1152,720,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
    s={"idx":0,"at":time.monotonic()+23}
    def tick(dt):
        try:
            if time.monotonic()<s["at"]:return
            name,eye,at,fov=v[s["idx"]]
            camera.set_actor_location(unreal.Vector(*eye),False,True)
            camera.set_actor_rotation(look(eye,at),True);c.set_editor_property("fov_angle",fov)
            c.capture_scene();c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w,rt,OUT,name+".png")
            if os.stat(os.path.join(OUT,name+".png")).st_size<3500:raise RuntimeError("Bad frame")
            unreal.log("RAYON_LANDING_FRAME "+name)
            s["idx"]+=1;s["at"]=time.monotonic()+.6
            if s["idx"]==len(v):
                unreal.unregister_slate_post_tick_callback(s["key"])
                unreal.EditorLevelLibrary.destroy_actor(camera)
                unreal.log("RAYON_LANDING_RENDER_PASS")
                unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
        except Exception:
            unreal.log_error(traceback.format_exc());unreal.unregister_slate_post_tick_callback(s["key"])
    s["key"]=unreal.register_slate_post_tick_callback(tick)
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
