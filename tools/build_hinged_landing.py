"""Convert the saved UE4.27 graybox entry to an outward-opening wooden door."""
import math
import traceback
import unreal

LEVEL = "/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
ROOT = "/Game/Rayon1992"
SEQ_PATH = ROOT + "/Sequences/LS_HingedApartmentDoor"
HINGE_Y = -56.0
HINGE_X = 17.0
FLOOR = 300.0

def check(value, label):
    if not value:
        raise RuntimeError(label)
    return value

def put(obj, key, value):
    obj.set_editor_property(key, value)

def material(name, rgb, roughness=0.82, metallic=0.0):
    path = ROOT + "/Materials/" + name
    asset = unreal.load_asset(path)
    if asset:
        return asset
    asset = check(unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew()), name)
    color = unreal.MaterialEditingLibrary.create_material_expression(asset, unreal.MaterialExpressionConstant3Vector, -320, 0)
    put(color, "constant", unreal.LinearColor(rgb[0], rgb[1], rgb[2], 1))
    unreal.MaterialEditingLibrary.connect_material_property(color, "", unreal.MaterialProperty.MP_BASE_COLOR)
    for index, value, prop in ((1, roughness, unreal.MaterialProperty.MP_ROUGHNESS),
                               (2, metallic, unreal.MaterialProperty.MP_METALLIC)):
        expr = unreal.MaterialEditingLibrary.create_material_expression(asset, unreal.MaterialExpressionConstant, -320, 110*index)
        put(expr, "r", value)
        unreal.MaterialEditingLibrary.connect_material_property(expr, "", prop)
    unreal.MaterialEditingLibrary.recompile_material(asset)
    check(unreal.EditorAssetLibrary.save_loaded_asset(asset, False), "Save " + name)
    return asset

def spawn(cls, name, xyz, angles=(0, 0, 0)):
    actor = check(unreal.EditorLevelLibrary.spawn_actor_from_class(
        cls, unreal.Vector(*xyz), unreal.Rotator(*angles)), name)
    actor.set_actor_label(name)
    return actor

def box(name, xyz, size, mat, angles=(0, 0, 0), collision=True, pivot=None, cylinder=False):
    a = spawn(unreal.StaticMeshActor, name, xyz, angles)
    c = a.static_mesh_component
    c.set_static_mesh(CYLINDER if cylinder else CUBE)
    c.set_material(0, mat)
    if pivot:
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
    if not collision:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(*(v / 100.0 for v in size)))
    if pivot:
        r = unreal.AttachmentRule.KEEP_WORLD
        a.attach_to_actor(pivot, unreal.Name("None"), r, r, r, False)
    return a

def label_text(a, text, xyz, world_size):
    a.set_actor_location(unreal.Vector(*xyz), False, True)
    comp = a.get_component_by_class(unreal.TextRenderComponent)
    comp.set_text(text)
    comp.set_world_size(world_size)

def set_mesh(a, xyz=None, scale=None, mat=None):
    if xyz:
        a.set_actor_location(unreal.Vector(*xyz), False, True)
    if scale:
        a.set_actor_scale3d(unreal.Vector(*scale))
    if mat:
        a.static_mesh_component.set_material(0, mat)

def sequence(pivot, controller):
    seq = check(unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "LS_HingedApartmentDoor", ROOT + "/Sequences", unreal.LevelSequence,
        unreal.LevelSequenceFactoryNew()), "Create hinged door sequence")
    seq.set_display_rate(unreal.FrameRate(30, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(180)
    bound = seq.add_possessable(pivot)
    track = bound.add_track(unreal.MovieScene3DTransformTrack)
    section = track.add_section()
    section.set_range(0, 180)
    channels = section.get_channels()
    if len(channels) != 9:
        raise RuntimeError("Unexpected door transform-channel count")
    for frame, yaw in ((0, 0), (45, 0), (80, -92), (179, -92)):
        values = (HINGE_X, HINGE_Y, 411.0, 0.0, 0.0, yaw, 1.0, 1.0, 1.0)
        interp = unreal.MovieSceneKeyInterpolation.LINEAR
        for chan, value in zip(channels, values):
            chan.add_key(unreal.FrameNumber(frame), float(value), interpolation=interp)
    controller.set_sequence(seq)
    settings = controller.get_editor_property("playback_settings")
    put(settings, "auto_play", True)
    put(settings, "restore_state", False)
    put(settings, "pause_at_end", True)
    count = settings.get_editor_property("loop_count")
    if hasattr(count, "set_editor_property"):
        put(count, "value", 0)
        put(settings, "loop_count", count)
    else:
        put(settings, "loop_count", 0)
    put(controller, "playback_settings", settings)
    check(unreal.EditorAssetLibrary.save_loaded_asset(seq, False), "Save hinged door sequence")
    return seq

def run():
    global CUBE, CYLINDER
    CUBE = check(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"), "Load cube")
    CYLINDER = check(unreal.load_asset("/Engine/BasicShapes/Cylinder.Cylinder"), "Load cylinder")
    if unreal.EditorAssetLibrary.does_asset_exist(SEQ_PATH):
        raise RuntimeError("This change is already present; do not generate twice")
    check(unreal.EditorLevelLibrary.load_level(LEVEL), "Load the published graybox map")
    actors = {a.get_actor_label(): a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    old = actors["Entry automatic sliding door"]
    controller = actors["Entry automatic door controller"]
    wood = material("M_EntryWood", (0.17, 0.076, 0.034), 0.72)
    stile = material("M_EntryWoodStile", (0.102, 0.043, 0.019), 0.70)
    panel = material("M_EntryWoodPanel", (0.23, 0.105, 0.050), 0.78)
    paint = material("M_StairwellPaint", (0.12, 0.22, 0.173), 0.82)
    plaster = material("M_StairwellPlaster", (0.48, 0.43, 0.34), 0.9)
    concrete = material("M_StairwellConcrete", (0.233, 0.224, 0.202), 0.93)
    iron = material("M_StairwellPaintedIron", (0.084, 0.057, 0.044), 0.74, 0.35)
    metal = material("M_EntryWornBrass", (0.23, 0.146, 0.059), 0.43, 0.72)

    # Replace the 136-cm graybox portal with a 112-cm clear gameplay opening.
    for sign, side in ((" north", 1), (" south", -1)):
        set_mesh(actors["Door wall" + sign], (0, side * 155, 445), (0.2, 1.98, 2.90))
        set_mesh(actors["Door jamb" + sign], (0, side * 61, 412), (0.27, 0.10, 2.24), stile)
    set_mesh(actors["Door lintel"], (0, 0, 569), (0.2, 1.32, 0.42), plaster)
    set_mesh(actors["Door lintel marker"], (0, 0, 523), (0.27, 1.32, 0.09), stile)
    # Smaller plaque over the casing replaces the old "AUTO DOOR" sign.
    set_mesh(actors["Hall sign board"], (-15, 0, 554), (0.04, 0.34, 0.30), iron)
    label_text(actors["Auto door instruction"], "24", (-18, 0, 554), 21)
    actors["Auto door instruction"].set_actor_label("Apartment number 24")

    pivot = spawn(unreal.StaticMeshActor, "Apartment door hinge pivot", (HINGE_X, HINGE_Y, 411))
    pivot.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    pivot.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    put(pivot, "tags", [unreal.Name("RayonHingedEntryPivot")])
    leaf = box("Entry door wooden leaf", (HINGE_X, -2, 411), (8, 108, 217), wood, pivot=pivot)
    put(leaf, "tags", [unreal.Name("RayonHingedEntryLeaf")])
    for face in (-1, 1):
        for height, span in ((373, 55), (460, 71)):
            box("Stained wood inset %d %d" % (face, height),
                (HINGE_X + 4.12*face, -3, height), (0.38, 78, span), panel, collision=False, pivot=pivot)
        for side in (-1, 1):
            box("Wood door stile %d %d" % (face, side),
                (HINGE_X + 4.36*face, -2+46*side, 411), (0.6, 5, 210), stile, collision=False, pivot=pivot)
        box("Handle plate " + str(face), (HINGE_X+5*face, 40, 399), (2, 9, 20), metal, collision=False, pivot=pivot)
        box("Lever handle " + str(face), (HINGE_X+9*face, 35, 405), (6, 15, 4), metal, collision=False, pivot=pivot)
    for height in (337, 418, 495):
        box("Visible hinge %d" % height, (HINGE_X, HINGE_Y, height),
            (4.2, 4.2, 12), metal, collision=False, cylinder=True)

    # Concrete landing, green lower paint and warm plaster above. Keep the route axis and controls.
    set_mesh(actors["Landing floor"], mat=concrete)
    for side in (-1, 1):
        unreal.EditorLevelLibrary.destroy_actor(actors["Landing guard " + str(side)])
        box("Landing lower paint " + str(side), (165, 163*side, 352), (330, 16, 104), paint)
        box("Landing upper plaster " + str(side), (165, 163*side, 484), (330, 16, 160), plaster)
    # A small matte landing ceiling and utility fixture; above the full player/camera clearance.
    box("Landing slab ceiling", (156, 0, 570), (312, 332, 14), plaster)
    box("Stairwell wall light", (168, 150, 500), (28, 12, 16), plaster, collision=False)
    light = actors["Landing light"].get_component_by_class(unreal.PointLightComponent)
    light.set_intensity(1900.0)

    # The outer stairwell reads as a two-tone building wall; the inner side is a practical iron rail.
    box("Stairwell outer wall", (610, 163, 257), (560, 16, 514), plaster)
    for index in range(16):
        n = index + 1
        floor = FLOOR - n*17.5
        x = 330 + index*35
        set_mesh(actors["Stair tread %02d" % n], mat=concrete)
        unreal.EditorLevelLibrary.destroy_actor(actors["Stair guard %02d -1" % n])
        band = actors["Stair guard %02d 1" % n]
        set_mesh(band, (x+17.5, 153, floor+44), (0.35, 0.06, 0.88), paint)
        # Keep each old high-visibility marker as a muted narrow safety nosing.
        marker = actors.get("Stair route marker %02d" % n)
        if marker:
            set_mesh(marker, (x+31.0, 0, floor+0.5), (0.06, 2.98, 0.01), iron)
            marker.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        box("Handrail upright %02d" % n, (x+17.5, -154, floor+45), (4.5, 4.5, 90), iron)
    x1, z1, x2, z2 = 330.0, 394.0, 890.0, 114.0
    length = math.hypot(x2-x1, z2-z1)
    pitch = math.degrees(math.atan2(z2-z1, x2-x1))
    box("Iron stair handrail", ((x1+x2)/2, -154, (z1+z2)/2), (length, 8, 8), iron, (0, pitch, 0))
    box("Stairwell entrance newel", (328, -154, 347), (7, 7, 94), iron)
    box("Courtyard end newel", (889, -154, 58), (7, 7, 116), iron)

    moved = sequence(pivot, controller)
    controller.set_actor_label("Apartment door controller - open and hold")
    check(unreal.EditorLevelLibrary.destroy_actor(old), "Remove the old sliding leaf from this map")
    check(unreal.EditorLevelLibrary.save_current_level(), "Save updated apartment landing map")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("RAYON_HINGE_BUILD_COMPLETE map=" + LEVEL + " seq=" + moved.get_path_name())

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise

