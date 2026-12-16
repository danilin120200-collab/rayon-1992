"""Read the saved UE4.27 graybox and assert the traversable blockout geometry."""
import unreal
import traceback

LEVEL = "/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
SEQUENCE = "/Game/Rayon1992/Sequences/LS_EntryAutomaticDoor"

def nearly(actual, wanted, label, tolerance=0.11):
    if abs(actual - wanted) > tolerance:
        raise AssertionError("%s expected %s, got %s" % (label, wanted, actual))

def run():
    assert unreal.EditorLevelLibrary.load_level(LEVEL), "Could not open graybox map"
    actors = {a.get_actor_label(): a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    start = actors["Apartment Start - face door"]
    p = start.get_actor_location()
    nearly(p.x, -500, "Spawn X")
    nearly(p.y, 0, "Spawn Y")
    nearly(p.z, 430, "Spawn Z")
    for i in range(16):
        step = actors["Stair tread %02d" % (i + 1)]
        p = step.get_actor_location()
        s = step.get_actor_scale3d()
        nearly(p.x, 347.5 + 35 * i, "Step X")
        nearly(s.x * 100, 35, "Step depth")
        nearly(s.y * 100, 320, "Step width")
        nearly(p.z + s.z * 50, 300 - (i + 1) * 17.5, "Tread top")
        assert step.static_mesh_component.get_collision_enabled() == unreal.CollisionEnabled.QUERY_AND_PHYSICS
    for name in ("Apartment floor", "Landing floor", "Courtyard ground", "Entry automatic sliding door"):
        assert actors[name].static_mesh_component.get_collision_enabled() == unreal.CollisionEnabled.QUERY_AND_PHYSICS, name
    gate = actors["Entry automatic sliding door"]
    assert unreal.Name("RayonAutoDoor") in gate.tags
    assert gate.static_mesh_component.mobility == unreal.ComponentMobility.MOVABLE
    ctrl = actors["Entry automatic door controller"]
    seq = unreal.load_asset(SEQUENCE)
    assert seq and ctrl.get_sequence().get_path_name() == seq.get_path_name()
    settings = ctrl.get_editor_property("playback_settings")
    assert settings.get_editor_property("auto_play")
    loops = settings.get_editor_property("loop_count")
    assert (loops.get_editor_property("value") if hasattr(loops, "get_editor_property") else loops) == -1
    bindings = seq.get_bindings()
    assert len(bindings) == 1
    section = bindings[0].get_tracks()[0].get_sections()[0]
    keys = [k.get_value() for k in section.get_channels()[1].get_keys()]
    assert keys == [0, 0, -163, -163, 0, 0], str(keys)
    unreal.log("RAYON_LAYOUT_CHECK_PASS actors=%d collision=ok stairs=16 step_cm=17.5 auto_door=looping" % len(actors))

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise

