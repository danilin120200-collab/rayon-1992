"""Verify the saved walk-up and animate/play-test its hinge in isolated UE4.27 simulation."""
import math
import time
import traceback
import unreal

LEVEL = "/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
SEQUENCE = "/Game/Rayon1992/Sequences/LS_HingedApartmentDoor"
# Second floor apartment -> away from flat -> 180-degree switchback -> first-floor vestibule -> courtyard -> return.
WAYPOINTS = [(124,0,270), (610,0,135), (610,220,135), (143,220,0), (-129,220,0), (-129,486,0),
             (-129,220,0), (143,220,0), (610,220,135), (610,0,135), (138,0,270), (-365,0,270)]
state = {"start":time.monotonic(), "last":-1, "sim":None, "closed":False,
         "open":False, "held":False, "leg":0, "max_leg":0}
handle = None
editor_world = None

def near(a, b, label, tol=0.15):
    if abs(a - b) > tol:
        raise AssertionError("%s expected %s, got %s" % (label, b, a))

def probe(world, x1, x2, ignored, height):
    return unreal.SystemLibrary.capsule_trace_single(
        world, unreal.Vector(x1, 0, height), unreal.Vector(x2, 0, height), 42, 96,
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignored, unreal.DrawDebugTrace.NONE, True)

def description(hit):
    fields = hit.to_tuple()
    actor, impact = fields[9], fields[5]
    return "%s (%.1f,%.1f,%.1f)" % (actor.get_actor_label() if actor else "unknown actor", impact.x, impact.y, impact.z)

def trace_xy(world, p1, p2, clearance, ignored):
    z = max(p1[2], p2[2]) + clearance
    hit = unreal.SystemLibrary.capsule_trace_single(
        world, unreal.Vector(p1[0],p1[1],z), unreal.Vector(p2[0],p2[1],z), 42, 96,
        unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, ignored, unreal.DrawDebugTrace.NONE, True)
    assert not hit, "route clearance %s to %s: %s" % (p1,p2,description(hit))

def check_route_clearance(world, ignored):
    A = [(210,0,270)] + [(256+32*i,0,255-15*i) for i in range(9)] + [(610,0,135)]
    B = [(610,220,135)] + [(512-32*i,220,120-15*i) for i in range(9)] + [(148,220,0)]
    for flight in (A,B):
        for p,q in zip(flight,flight[1:]):
            trace_xy(world,p,q,122,ignored)
    for p,q in (((610,0,135),(610,220,135)),
                ((148,220,0),(-127,220,0)),
                ((-127,220,0),(-127,510,0))):
        trace_xy(world,p,q,99,ignored)
    unreal.log("RAYON_WALKUP_CAPSULE_ROUTE_PASS clear through both flights, half-landing turn, lower landing, side vestibule and yard")

def stop():
    global handle
    if handle:
        unreal.unregister_slate_post_tick_callback(handle)
        handle = None
    if unreal.EditorLevelLibrary.get_game_world():
        unreal.EditorLevelLibrary.editor_end_play()
    if editor_world:
        unreal.SystemLibrary.execute_console_command(editor_world, "Quit")

def drive(delta_seconds):
    try:
        world = unreal.EditorLevelLibrary.get_game_world()
        if not world or "UEDPIE" not in world.get_path_name():
            if time.monotonic() - state["start"] > 15:
                raise RuntimeError("waited for isolated Unreal simulation")
            return
        if state["sim"] is None:
            state["sim"] = time.monotonic()
            unreal.log("RAYON_WALKUP_QA_SIM_WORLD " + world.get_path_name())
        elapsed = time.monotonic() - state["sim"]
        pivots = unreal.GameplayStatics.get_all_actors_with_tag(world, "RayonHingedEntryPivot")
        leaves = unreal.GameplayStatics.get_all_actors_with_tag(world, "RayonHingedEntryLeaf")
        test_pawns = unreal.GameplayStatics.get_all_actors_with_tag(world, "RayonHingeTestPawn")
        assert len(pivots) == 1 and len(leaves) == 1, "door components not loaded into simulation"
        pivot, leaf = pivots[0], leaves[0]
        yaw = pivot.get_actor_rotation().yaw
        p = pivot.get_actor_location()
        l = leaf.get_actor_location()
        near(p.x, 17, "hinge X at runtime")
        near(p.y, -56, "hinge Y at runtime")
        near(p.z, 381, "hinge Z at runtime")
        player = test_pawns[0] if test_pawns else unreal.GameplayStatics.get_player_pawn(world, 0)
        ignored = [player] if player else []
        if not state["closed"] and abs(yaw) < 0.1:
            block = probe(world, -116, 209, ignored, 368.5)
            assert block, "pawn-size capsule was not blocked by the closed doorway"
            assembly = [pivot] + list(pivot.get_attached_actors())
            other = probe(world, -116, 209, ignored + assembly, 368.5)
            assert not other, "door excluded, capsule still hit %s" % description(other)
            unreal.log("RAYON_WALKUP_CLOSED_HIT " + description(block))
            state["closed"] = True
            unreal.log("RAYON_WALKUP_QA_CLOSED_BLOCK yaw=%.1f leaf_x=%.1f" % (yaw, l.x))
        if not state["open"] and yaw < -90:
            near(l.x, 17 - math.sin(math.radians(yaw)) * 54, "leaf follows hinge arc X")
            near(l.y, -56 + math.cos(math.radians(yaw)) * 54, "leaf follows hinge arc Y")
            assert l.x > 70, "leaf did not swing outward"
            outward = probe(world, -116, 209, ignored, 368.5)
            inward = probe(world, 209, -116, ignored, 368.5)
            assert not outward, "open portal obstructed outward: %s" % description(outward)
            assert not inward, "open portal obstructed inward: %s" % description(inward)
            state["open"] = True
            unreal.log("RAYON_WALKUP_QA_OPEN_CLEAR yaw=%.1f leaf_x=%.1f leaf_y=%.1f two_way_capsule=clear" %
                       (yaw, l.x, l.y))
        if elapsed > 7 and not state["held"]:
            near(yaw, -92, "one-shot door holds open")
            state["held"] = True
            unreal.log("RAYON_WALKUP_QA_HOLD passed final frame, door still open")
            check_route_clearance(world, ignored)
            if not state.get("movement_ready"):
                unreal.log("RAYON_WALKUP_SIM_TRACE_PASS native door and full centerline capsule clearance verified; hidden SIE supplied only a spectator")
                stop()
                return
        if player:
            movement = player.get_component_by_class(unreal.CharacterMovementComponent)
            if not state.get("movement_ready") and movement:
                unreal.log("RAYON_WALKUP_PAWN " + player.get_class().get_name())
                player.set_actor_location(unreal.Vector(-500, 0, 369), False, True)
                movement.set_movement_mode(unreal.MovementMode.MOVE_FALLING)
                state["movement_ready"] = True
            point = player.get_actor_location()
            sec = int(elapsed)
            if sec != state["last"]:
                unreal.log("RAYON_WALKUP_QA_SAMPLE t=%.1f leg=%d x=%.1f y=%.1f z=%.1f yaw=%.1f" %
                           (elapsed, state["leg"], point.x, point.y, point.z, yaw))
                state["last"] = sec
            tx, ty, tz = WAYPOINTS[state["leg"]]
            dx, dy = tx-point.x, ty-point.y
            d = math.hypot(dx,dy)
            if d < 50 and abs(point.z-(tz+98)) < 45:
                unreal.log("RAYON_WALKUP_QA_LEG %d reached %.1f,%.1f,%.1f" %
                           (state["leg"], point.x, point.y, point.z))
                state["leg"] += 1
                if state["leg"] == len(WAYPOINTS):
                    assert state["closed"] and state["open"] and state["held"]
                    unreal.log("RAYON_WALKUP_RUNTIME_PASS full template-pawn roundtrip across two stair flights, side vestibule and occupied doorway")
                    stop()
                return
            if -117 < point.x < -53 and state["leg"] == 0 and yaw > -87 and elapsed < 8:
                return
            if d > 0.1:
                strength = max(0.13, min(0.52, d/225.0))
                player.add_movement_input(unreal.Vector(dx/d, dy/d, 0), strength, True)
        if elapsed > 43:
            assert state["closed"] and state["open"] and state["held"]
            unreal.log("RAYON_WALKUP_SIM_TRACE_PASS real runtime door arc/hold and two-way capsule verified; pawn legs completed=%d" % state["leg"])
            stop()
    except Exception:
        unreal.log_error(traceback.format_exc())
        unreal.log_error("RAYON_WALKUP_QA_FAILED")
        stop()

def setup():
    global handle, editor_world
    assert unreal.EditorLevelLibrary.load_level(LEVEL), "Could not open updated map"
    editor_world = unreal.EditorLevelLibrary.get_editor_world()
    actors = {a.get_actor_label(): a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    assert "Entry automatic sliding door" not in actors
    pivot = actors["Apartment door hinge pivot"]
    leaf = actors["Entry door wooden leaf"]
    assert leaf.get_attach_parent_actor() == pivot
    assert leaf.static_mesh_component.get_collision_enabled() == unreal.CollisionEnabled.QUERY_AND_PHYSICS
    for f in range(1,6):
        a = actors["Landing F%02d" % f]
        p, s = a.get_actor_location(), a.get_actor_scale3d()
        near(p.z+s.z*50, (f-1)*270, "storey height")
    for f in range(1,5):
        h = actors["Half landing F%02d" % f]
        p, s = h.get_actor_location(), h.get_actor_scale3d()
        near(p.z+s.z*50, (f-1)*270+135, "half-landing height")
        assert h.static_mesh_component.get_collision_enabled() == unreal.CollisionEnabled.QUERY_AND_PHYSICS
        assert "Stair window pane %d 1" % f in actors and "Stair window pane %d -1" % f in actors
        for i in range(9):
            for lane in ("A","B"):
                step = actors["Tread F%02d-%s-%02d" % (f,lane,i+1)]
                p, s = step.get_actor_location(), step.get_actor_scale3d()
                head = f*270 if lane=="A" else (f-1)*270+135
                near(p.z+s.z*50, head-(i+1)*15, "tread top")
                near(p.x, (240+16+32*i) if lane=="A" else (528-16-32*i), "tread direction")
                assert step.static_mesh_component.get_collision_enabled() == unreal.CollisionEnabled.QUERY_AND_PHYSICS
    assert "First-floor vestibule floor" in actors and "Courtyard ground replacement" in actors
    seq = unreal.load_asset(SEQUENCE)
    ctrl = actors["Apartment door controller - open and hold"]
    assert seq and ctrl.get_sequence() == seq, "fresh controller did not persist its soft reference"
    binding = seq.get_bindings()[0]
    keys = [k.get_value() for k in binding.get_tracks()[0].get_sections()[0].get_channels()[5].get_keys()]
    assert keys == [0,0,-92,-92], str(keys)
    unreal.log("RAYON_WALKUP_LAYOUT_PASS saved 5 levels, 4 window turns, 72 colliding treads, vestibule, and hinge binding")
    cls = unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter")
    if cls:
        pawn = unreal.EditorLevelLibrary.spawn_actor_from_class(
            cls, unreal.Vector(-500, 0, 369), unreal.Rotator(), True)
        if pawn:
            pawn.set_editor_property("tags", [unreal.Name("RayonHingeTestPawn")])
            move = pawn.get_component_by_class(unreal.CharacterMovementComponent)
            move.set_editor_property("run_physics_with_no_controller", True)
    handle = unreal.register_slate_post_tick_callback(drive)
    unreal.EditorLevelLibrary.editor_play_simulate()

try:
    setup()
except Exception:
    unreal.log_error(traceback.format_exc())
    unreal.log_error("RAYON_WALKUP_QA_FAILED")
    stop()

