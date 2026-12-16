
"""Render eye-level views of the saved UE map off-screen, without saving changes."""
import math
import os
import traceback
import time
import unreal

ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
FINISH=os.environ.get("RAYON_CAPTURE_STAIR_FINISH") == "1"
OUT=os.path.join(ROOT,".git","interior","finish-review" if FINISH else "final-review")
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"

def point(eye,target):
    dx,dy,dz=(target[i]-eye[i] for i in range(3))
    return unreal.Rotator(0,math.degrees(math.atan2(dz,math.hypot(dx,dy))), math.degrees(math.atan2(dy,dx)))

def run():
    if not unreal.EditorLevelLibrary.load_level(MAP):
        raise RuntimeError("Saved map did not load")
    os.makedirs(OUT,exist_ok=True)
    world=unreal.EditorLevelLibrary.get_editor_world()
    art={a.get_actor_label():a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    required=("ART Apartment fitted pendant","Apartment - window daylight bounce","Landing - F4 empty dark socket",
              "Landing - F2 warm bulb light","Outside - opposite concrete apartment block")
    if any(n not in art for n in required) or any("Landing - F4 warm bulb" in n for n in art):
        raise RuntimeError("Saved apartment/stairwell art was not loaded")
    views=[
        ("01-spawn",(-582,-40,426),(-105,19,383)),
        ("02-apartment",(-198,-142,447),(-530,98,389)),
        ("03-window",(-587,75,446),(-1460,-96,95)),
        ("04-through-door",(-157,28,425),(126,110,401)),
        ("05-landing",(107,35,423),(304,287,406)),
        ("06-landing-offset",(110,36,424),(306,286,407)),
        ("07-floor4",(90,89,964),(165,302,987)), ("08-shadow-A",(-590,-50,447),(-194,37,388)), ("09-shadow-B",(-590,-50,447),(-194,37,388))
    ]
    if FINISH:
        walls=[art["Walkup outside wall "+side].static_mesh_component for side in ("north","south")]
        if any("integrated_paint" not in w.get_material(0).get_name() for w in walls): raise RuntimeError("Integrated paint missing")
        if any(n.startswith(("Landing paint F","Stair paint panel ")) for n in art): raise RuntimeError("Overlaid paint actors remain")
        views=[("01-stair-finish",(107,35,423),(304,287,406)), ("02-stair-finish-step",(135,51,425),(323,283,409)), ("03-stair-finish-step",(157,66,427),(342,280,411)), ("04-floor4-finish",(90,89,964),(165,302,987))]
        unreal.log("RAYON_ART_FINISH_RELOAD_PASS two structural wall materials and zero separated green panels")
    actor=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.SceneCapture2D,unreal.Vector(*views[0][1]),point(views[0][1],views[0][2]))
    comp=actor.get_component_by_class(unreal.SceneCaptureComponent2D)
    comp.set_editor_property("capture_every_frame",False)
    comp.set_editor_property("capture_on_movement",False)
    comp.set_editor_property("always_persist_rendering_state",True)
    comp.set_editor_property("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    comp.set_editor_property("fov_angle",83)
    rt=unreal.RenderingLibrary.create_render_target2d(world,1440,900,unreal.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property("target_gamma",2.2)
    comp.set_editor_property("texture_target",rt)
    state={"count":0,"i":0,"ready_after":time.monotonic()+(26 if FINISH else 42)}
    def tick(dt):
        try:
            state["count"]+=1
            if state["count"] < 90 or time.monotonic() < state["ready_after"]:
                return
            idx=state["i"]
            name,eye,target=views[idx]
            if idx >= 7:
                cls=unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter")
                where=unreal.Vector(-418 if idx==7 else -262,30,367)
                if idx==7:
                    state["pawn"]=unreal.EditorLevelLibrary.spawn_actor_from_class(cls,where,unreal.Rotator(),True)
                state["pawn"].set_actor_location(where,False,True)
            if idx == 3 and not FINISH:
                art["Apartment door hinge pivot"].set_actor_rotation(unreal.Rotator(0,0,-92),True)
            actor.set_actor_location(unreal.Vector(*eye),False,True)
            actor.set_actor_rotation(point(eye,target),True)
            comp.capture_scene()
            comp.capture_scene()
            unreal.RenderingLibrary.export_render_target(world,rt,OUT,name+".png")
            exists=next((p for p in (os.path.join(OUT,name+".png"),os.path.join(OUT,name+".png.png")) if os.path.isfile(p)),None)
            if not exists or os.stat(exists).st_size<3000:
                raise RuntimeError("Native frame missing or blank: " + name)
            unreal.log("RAYON_ART_FRAME %s %s"%(name,os.stat(exists).st_size))
            state["i"]+=1
            state["count"]=83 if FINISH else 60
            if state["i"]==len(views):
                unreal.unregister_slate_post_tick_callback(state["handle"])
                unreal.EditorLevelLibrary.destroy_actor(actor)
                if state.get("pawn"): unreal.EditorLevelLibrary.destroy_actor(state["pawn"])
                unreal.log("RAYON_ART_CAPTURE_PASS")
                unreal.SystemLibrary.execute_console_command(world,"QUIT_EDITOR")
        except Exception:
            unreal.unregister_slate_post_tick_callback(state["handle"])
            unreal.log_error(traceback.format_exc())
    state["handle"]=unreal.register_slate_post_tick_callback(tick)

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise
