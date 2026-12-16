import unreal
import os
import traceback

LEVEL = "/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
ROOT = "/Game/Rayon1992"
SUMMARY = []

def require(obj, message):
    if not obj:
        raise RuntimeError(message)
    return obj

def setp(obj, key, value):
    obj.set_editor_property(key, value)

def material(name, color):
    ed = unreal.EditorAssetLibrary
    path = ROOT + "/Materials/" + name
    asset = unreal.EditorAssetLibrary.load_asset(path) if ed.does_asset_exist(path) else None
    if not asset:
        asset = require(unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, ROOT + "/Materials", unreal.Material, unreal.MaterialFactoryNew()), name)
        rgb = unreal.MaterialEditingLibrary.create_material_expression(asset, unreal.MaterialExpressionConstant3Vector, -320, 0)
        setp(rgb, "constant", unreal.LinearColor(color[0], color[1], color[2], 1))
        unreal.MaterialEditingLibrary.connect_material_property(rgb, "", unreal.MaterialProperty.MP_BASE_COLOR)
        rough = unreal.MaterialEditingLibrary.create_material_expression(asset, unreal.MaterialExpressionConstant, -320, 110)
        setp(rough, "r", 0.81)
        unreal.MaterialEditingLibrary.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
        unreal.MaterialEditingLibrary.recompile_material(asset)
        ed.save_loaded_asset(asset, False)
    return asset

def spawn(cls, name, xyz, angles=(0, 0, 0)):
    actor = require(unreal.EditorLevelLibrary.spawn_actor_from_class(
        cls, unreal.Vector(*xyz), unreal.Rotator(*angles)), name)
    actor.set_actor_label(name)
    return actor

def make_box(name, xyz, size, mat, angle=0, mobility=None, collision=True):
    actor = spawn(unreal.StaticMeshActor, name, xyz, (0, 0, angle))
    comp = actor.static_mesh_component
    comp.set_static_mesh(CUBE)
    comp.set_material(0, mat)
    if mobility:
        comp.set_mobility(mobility)
    if not collision:
        comp.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    actor.set_actor_scale3d(unreal.Vector(*(v / 100.0 for v in size)))
    return actor

def slab(name, x1, x2, y1, y2, top, depth, mat):
    return make_box(name, ((x1+x2)/2, (y1+y2)/2, top-depth/2), (x2-x1, y2-y1, depth), mat)

def text(name, msg, loc):
    a = spawn(unreal.TextRenderActor, name, loc, (0, 0, 180))
    c = a.get_component_by_class(unreal.TextRenderComponent)
    c.set_text(msg)
    c.set_world_size(28)
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_text_render_color(unreal.Color(244, 241, 220, 255))
    return a

def directional(name, intensity, rotation):
    a = spawn(unreal.DirectionalLight, name, (0, 0, 600), rotation)
    c = a.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity(intensity)
    return c

def local_light(name, loc, intensity):
    a = spawn(unreal.PointLight, name, loc)
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity(intensity)
    c.set_attenuation_radius(550)

def door_sequence(door):
    seqpath = ROOT + "/Sequences"
    name = "LS_EntryAutomaticDoor"
    seq = require(unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name, seqpath, unreal.LevelSequence, unreal.LevelSequenceFactoryNew()), name)
    seq.set_display_rate(unreal.FrameRate(30, 1))
    seq.set_playback_start(0)
    seq.set_playback_end(300)
    bound = seq.add_possessable(door)
    track = bound.add_track(unreal.MovieScene3DTransformTrack)
    section = track.add_section()
    section.set_range(0, 300)
    channels = section.get_channels()
    if len(channels) < 9:
        raise RuntimeError("Door transform does not expose nine channels")
    # UE4 transform section layout: translation, rotation, then scale, one XYZ channel each.
    # A two-second initial pause exposes the closed state. Then hold open for over five seconds.
    for frame, y in ((0, 0), (65, 0), (95, -163), (255, -163), (283, 0), (299, 0)):
        values = (-22, y, 410, 0, 0, 0, 0.16, 1.32, 2.2)
        for channel, value in zip(channels[:9], values):
            channel.add_key(unreal.FrameNumber(frame), float(value))
    actor = spawn(unreal.LevelSequenceActor, "Entry automatic door controller", (-40, -180, 400))
    actor.set_sequence(seq)
    settings = actor.get_editor_property("playback_settings")
    setp(settings, "auto_play", True)
    count = settings.get_editor_property("loop_count")
    if hasattr(count, "set_editor_property"):
        setp(count, "value", -1)
        setp(settings, "loop_count", count)
    else:
        setp(settings, "loop_count", -1)
    setp(actor, "playback_settings", settings)
    require(unreal.EditorAssetLibrary.save_loaded_asset(seq, False), "Save door sequence")
    unreal.log("RAYON_SLICE_SEQUENCE_READY " + seq.get_path_name())

def view_and_arm_demo():
    try:
        unreal.EditorLevelLibrary.set_level_viewport_camera_info(unreal.Vector(-630, -1550, 1870), unreal.Rotator(0, -41, 53))
    except Exception:
        pass
    target = os.path.join(os.path.dirname(os.path.abspath(__file__)), "demo_graybox.py")
    marker = os.path.join(os.path.dirname(target), "..", ".git", "graybox", "armed-demo")
    if os.path.exists(marker):
        globals()["RAYON_DEMO"] = {"__file__": target}
        with open(target, "r") as stream:
            exec(compile(stream.read(), target, "exec"), globals()["RAYON_DEMO"])

def run():
    global CUBE
    CUBE = require(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"), "Engine cube")
    for folder in ("Maps", "Materials", "Sequences"):
        unreal.EditorAssetLibrary.make_directory(ROOT + "/" + folder)
    if unreal.EditorAssetLibrary.does_asset_exist(LEVEL):
        require(unreal.EditorLevelLibrary.load_level(LEVEL), "Load empty level from first generation attempt")
        if unreal.EditorAssetLibrary.does_asset_exist(ROOT + "/Sequences/LS_EntryAutomaticDoor"):
            unreal.log("RAYON_SLICE_OPENED_SAVED " + LEVEL)
            view_and_arm_demo()
            return
        for actor in unreal.EditorLevelLibrary.get_all_level_actors():
            if actor.get_class().get_name() not in ("WorldSettings", "Brush", "LevelScriptActor"):
                raise RuntimeError("Refusing to add duplicate actors to an existing authored level: " + actor.get_name())
    else:
        require(unreal.EditorLevelLibrary.new_level(LEVEL), "Create level")
    wall = material("M_GrayboxInterior", (0.32, 0.38, 0.36))
    deck = material("M_GrayboxConcrete", (0.18, 0.21, 0.23))
    outside = material("M_GrayboxCourtyard", (0.23, 0.29, 0.20))
    brick = material("M_GrayboxCourtyardWall", (0.34, 0.21, 0.16))
    accent = material("M_GrayboxRoute", (0.94, 0.53, 0.12))
    door_mat = material("M_GrayboxDoor", (0.16, 0.32, 0.48))
    unreal.log("RAYON_SLICE_SPAWNING_ROOM")
    # Room, public landing, and the 3m stair run to the courtyard.
    slab("Apartment floor", -650, 0, -260, 260, 300, 24, deck)
    make_box("Apartment back wall", (-650, 0, 445), (20, 520, 290), wall)
    make_box("Apartment north wall", (-325, 260, 445), (650, 20, 290), wall)
    make_box("Apartment south wall", (-325, -260, 445), (650, 20, 290), wall)
    for sign, y in (("north", 167), ("south", -167)):
        make_box("Door wall " + sign, (0, y, 445), (20, 186, 290), wall)
    make_box("Door lintel", (0, 0, 569), (20, 148, 42), wall)
    for sign, y in (("north", 73), ("south", -73)):
        make_box("Door jamb " + sign, (-22, y, 412), (29, 10, 224), accent)
    make_box("Door lintel marker", (-22, 0, 523), (29, 155, 9), accent)
    door = make_box("Entry automatic sliding door", (-22, 0, 410), (16, 132, 220), door_mat,
                    mobility=unreal.ComponentMobility.MOVABLE)
    setp(door, "tags", [unreal.Name("RayonAutoDoor")])
    slab("Landing floor", 0, 330, -160, 160, 300, 30, deck)
    for side in (-1, 1):
        make_box("Landing guard " + str(side), (165, 155*side, 351), (330, 16, 102), wall)
    for i in range(16):
        start = 330 + 35*i
        level = 300 - (i+1)*17.5
        slab("Stair tread %02d" % (i+1), start, start+35, -160, 160, level, level+20, deck)
        for side in (-1, 1):
            make_box("Stair guard %02d %d" % (i+1, side), (start+17.5, 155*side, level+45), (35, 18, 90), wall)
        if i % 2 == 0:
            slab("Stair route marker %02d" % (i+1), start+5, start+13, -35, 35, level+1, 1, accent)
    slab("Courtyard ground", 890, 1780, -490, 490, 0, 45, outside)
    make_box("Courtyard back wall", (1780, 0, 150), (24, 980, 300), brick)
    for side in (-1, 1):
        make_box("Courtyard side wall " + str(side), (1335, side*490, 150), (890, 24, 300), brick)
        make_box("Courtyard entrance wing " + str(side), (890, side*326, 90), (25, 324, 180), brick)
        make_box("Courtyard bench " + str(side), (1330, side*280, 25), (170, 47, 50), wall)
    for i, x in enumerate((-400, -290, -180, 95, 205, 308, 980, 1100, 1220, 1340)):
        top = 300 if x < 330 else 0
        slab("Route stripe %02d" % i, x-20, x+20, -32, 32, top+1, 1, accent)
    # Landmarks stay visible with the third-person camera.
    make_box("Courtyard landmark", (1550, 0, 60), (95, 75, 120), accent)
    make_box("Hall sign board", (-17, 0, 554), (8, 236, 42), deck, collision=False)
    make_box("Courtyard sign board", (1540, 0, 226), (8, 340, 66), deck, collision=False)
    try:
        text("Auto door instruction", "AUTO DOOR - WAIT FOR OPEN", (-24, 0, 554))
        text("Courtyard destination sign", "COURTYARD", (1534, 0, 226))
    except Exception as exc:
        unreal.log_warning("Nonblocking sign styling issue: " + str(exc))
    # Open-roof blockout, directional key and local fill lights.
    key = directional("Sun key", 7.0, (0, -48, -30))
    try:
        setp(key, "atmosphere_sun_light", True)
        spawn(unreal.SkyAtmosphere, "Sky atmosphere", (0, 0, 0))
    except Exception:
        pass
    fill = directional("Sky fill", 1.5, (0, -30, 145))
    try:
        setp(fill, "cast_shadows", False)
    except Exception:
        pass
    local_light("Apartment ceiling light", (-320, 0, 545), 5400.0)
    local_light("Landing light", (168, 0, 554), 3700.0)
    spawn(unreal.PlayerStart, "Apartment Start - face door", (-500, 0, 430))
    try:
        unreal.EditorLevelLibrary.set_level_viewport_camera_info(unreal.Vector(-630, -1550, 1870), unreal.Rotator(0, -41, 53))
    except Exception:
        pass
    require(unreal.EditorLevelLibrary.save_current_level(), "Save graybox geometry")
    unreal.log("RAYON_SLICE_GEOMETRY_SAVED " + LEVEL)
    door_sequence(door)
    require(unreal.EditorLevelLibrary.save_current_level(), "Save level with door")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("RAYON_SLICE_BUILD_COMPLETE " + LEVEL)
    view_and_arm_demo()

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise

