
"""Unreal offscreen closeups and consecutive under-table views of the saved feedback map."""
import math,os,time,traceback,unreal
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
OUT=os.path.join(ROOT,".git","finish","review-release")
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
def target(eye,dest):
    x,y,z=(dest[i]-eye[i] for i in range(3))
    return unreal.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def run():
    os.makedirs(OUT,exist_ok=True)
    if not unreal.EditorLevelLibrary.load_level(MAP):raise RuntimeError("Open corrected scene")
    w=unreal.EditorLevelLibrary.get_editor_world()
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    floor,ext=a["Apartment floor"].get_actor_bounds(False)
    slab,se=a["Vestibule overhead slab"].get_actor_bounds(False)
    if abs(floor.z+ext.z-270)>.01 or abs(slab.z+se.z-261)>.01 or abs(slab.z-se.z-250)>.01:
        raise RuntimeError("Single exposed floor not preserved after reload")
    if any("handwritten" in x or "silhouette in photo" in x for x in a):
        raise RuntimeError("Protruding old portrait or wall mesh remains")
    g=[x for x in a if "CRT rectangular 4 by 3 bezel" in x]
    if len(g)!=1:raise RuntimeError("New TV missing")
    light=[x.get_actor_label() for x in unreal.EditorLevelLibrary.get_all_level_actors() if x.get_component_by_class(unreal.LightComponent)]
    unreal.log("RAYON_FEEDBACK_RELOAD_PASS floor_gap=9cm slab_underside=250cm shadow_fixture_count=%d"%len(light))
    sc_actor=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(-349,42,362),unreal.Rotator(0,-24,42),True)
    c=sc_actor.get_component_by_class(unreal.SceneCaptureComponent2D)
    c.set_editor_property("capture_every_frame",False)
    c.set_editor_property("capture_on_movement",False)
    c.set_editor_property("always_persist_rendering_state",True)
    c.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    rt=unreal.RenderingLibrary.create_render_target2d(w,1080,675,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    sm=unreal.RenderingLibrary.create_render_target2d(w,720,450,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2);sm.set_editor_property("target_gamma",2.2)
    views=[
        ("01-floor-fixed",(-349,42,362),unreal.Rotator(0,-24,42),59),
        ("02-floor-fixed-offset",(-345,42,362),unreal.Rotator(0,-24,42),59),
        ("03-period-tv",(-295,-54,383),target((-295,-54,383),(-345,-194,357)),47),
        ("04-flat-pictures",(-401,102,453),target((-401,102,453),(-447,247,436)),44),
        ("05-faint-graffiti",(96,236,433),target((96,236,433),(67,315,423)),61),
        ("06-apartment",(-206,-141,444),target((-206,-141,444),(-521,121,393)),79),
    ]
    q={"i":0,"tk":None,"after":time.monotonic()+32.0}
    def tick(dt):
        try:
            if time.monotonic()<q["after"]:return
            i=q["i"]
            if i<len(views):
                name,eye,rot,fov=views[i];render=rt
            else:
                j=i-len(views)
                # Sample all frames of a 4 cm crossing at the same angle as the before/after.
                name="motion-%03d"%j;eye=(-349+4*j/23,42,362)
                rot=unreal.Rotator(0,-24,42);fov=59;render=sm
            sc_actor.set_actor_location(unreal.Vector(*eye),False,True)
            sc_actor.set_actor_rotation(rot,True)
            c.set_editor_property("fov_angle",fov)
            c.set_editor_property("texture_target",render)
            c.capture_scene()
            unreal.RenderingLibrary.export_render_target(w,render,OUT,name+".png")
            file=os.path.join(OUT,name+".png")
            if not os.path.exists(file) or os.stat(file).st_size<3500:raise RuntimeError("Missing frame "+name)
            unreal.log("RAYON_FEEDBACK_FRAME "+name)
            q["i"]+=1
            q["after"]=time.monotonic()+(.6 if q["i"]<len(views) else .0)
            if q["i"]==len(views)+24:
                unreal.unregister_slate_post_tick_callback(q["tk"])
                unreal.EditorLevelLibrary.destroy_actor(sc_actor)
                unreal.log("RAYON_FEEDBACK_RENDER_PASS 24 consecutive moving views plus six inspection views")
                unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
        except Exception:
            unreal.log_error(traceback.format_exc())
            unreal.unregister_slate_post_tick_callback(q["tk"])
    q["tk"]=unreal.register_slate_post_tick_callback(tick)
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
