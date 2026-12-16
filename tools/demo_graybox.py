"""Optional local PIE smoke: move through the real level and report door/traversal."""
import time
import unreal

STATE = {"world": None, "t": None, "gate_min": 0.0, "last_log": -1, "done": False}
HANDLE = None

def stop():
    global HANDLE
    if HANDLE is not None:
        unreal.unregister_slate_post_tick_callback(HANDLE)
        HANDLE = None

def runner(delta_seconds):
    try:
        world = unreal.EditorLevelLibrary.get_game_world()
        if not world or "L_ApartmentCourtyard_Graybox" not in world.get_path_name():
            return
        if STATE["world"] != world:
            STATE.update({"world": world, "t": time.monotonic(), "gate_min": 0.0,
                          "last_log": -1, "done": False})
            unreal.log("RAYON_DEMO_GAME_WORLD " + world.get_path_name())
        pawn = unreal.GameplayStatics.get_player_pawn(world, 0)
        doors = unreal.GameplayStatics.get_all_actors_with_tag(world, "RayonAutoDoor")
        elapsed = time.monotonic() - STATE["t"]
        if not pawn or len(doors) != 1:
            if elapsed > 12:
                unreal.log_warning("RAYON_DEMO_FAIL player pawn or tagged door unavailable")
                stop()
            return
        p = pawn.get_actor_location()
        y = doors[0].get_actor_location().y
        STATE["gate_min"] = min(STATE["gate_min"], y)
        sec = int(elapsed)
        if sec != STATE["last_log"]:
            STATE["last_log"] = sec
            unreal.log("RAYON_DEMO_SAMPLE t=%.1f x=%.1f y=%.1f z=%.1f door_y=%.1f" %
                       (elapsed, p.x, p.y, p.z, y))
        if p.x >= 1210 and abs(p.y) < 70 and p.z < 150 and STATE["gate_min"] < -130:
            unreal.log("RAYON_DEMO_PASS start=apartment end=courtyard x=%.1f z=%.1f door_min_y=%.1f" %
                       (p.x, p.z, STATE["gate_min"]))
            try:
                unreal.SystemLibrary.execute_console_command(world, "HighResShot 1")
            except Exception:
                pass
            stop()
            return
        if elapsed > 24:
            unreal.log_warning("RAYON_DEMO_FAIL timed out x=%.1f y=%.1f z=%.1f door_min_y=%.1f" %
                               (p.x, p.y, p.z, STATE["gate_min"]))
            stop()
            return
        if -120 < p.x < -72 and y > -130:
            return
        correction = max(-0.45, min(0.45, -p.y / 70))
        pawn.add_movement_input(unreal.Vector(1.0, correction, 0), 0.70, True)
    except Exception as exc:
        unreal.log_warning("RAYON_DEMO_FAIL " + repr(exc))
        stop()

HANDLE = unreal.register_slate_post_tick_callback(runner)
unreal.log("RAYON_DEMO_ARMED: start Play In Editor to drive through the graybox")

