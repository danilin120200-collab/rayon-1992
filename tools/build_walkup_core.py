"""Build the five-level switchback stair core from the saved hinged-door pass."""
import math
import traceback
import unreal

LEVEL = "/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
ROOT = "/Game/Rayon1992"
FLOOR_H = 270
HALF = 135
X_START = 240
X_TURN = 528
X_END = 700
Y_A = (-95, 95)
Y_B = (125, 315)

def check(value, label):
    if not value:
        raise RuntimeError(label)
    return value

def put(obj, key, value):
    obj.set_editor_property(key, value)

def load(name):
    return check(unreal.load_asset(ROOT + "/Materials/" + name), name)

def spawn(cls, name, xyz, angles=(0, 0, 0)):
    a = check(unreal.EditorLevelLibrary.spawn_actor_from_class(
        cls, unreal.Vector(*xyz), unreal.Rotator(*angles)), name)
    a.set_actor_label(name)
    return a

def box(name, xyz, dims, mat, angles=(0, 0, 0), collision=True):
    a = spawn(unreal.StaticMeshActor, name, xyz, angles)
    c = a.static_mesh_component
    c.set_static_mesh(CUBE)
    c.set_material(0, mat)
    if not collision:
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(*(v / 100.0 for v in dims)))
    return a

def slab(name, xlo, xhi, ylo, yhi, top, depth, mat):
    return box(name, ((xlo+xhi)/2, (ylo+yhi)/2, top-depth/2),
               (xhi-xlo, yhi-ylo, depth), mat)

def label(name, value, xyz, angle=180, size=34):
    label = spawn(unreal.TextRenderActor, name, xyz, (0, 0, angle))
    c = label.get_component_by_class(unreal.TextRenderComponent)
    c.set_text(value)
    c.set_world_size(size)
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_text_render_color(unreal.Color(248, 239, 213, 255))

def floor_light(floor, height):
    a = spawn(unreal.PointLight, "Landing %d shaded fixture" % floor, (174, 245, height+207))
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    c.set_intensity(1200)
    c.set_attenuation_radius(510)

def rail(name, x1, z1, x2, z2, y):
    length = math.hypot(x2-x1, z2-z1)
    pitch = math.degrees(math.atan2(z2-z1, x2-x1))
    box(name, ((x1+x2)/2, y, (z1+z2)/2), (length, 7, 7), IRON, (0, pitch, 0))

def window(floor, lower):
    # The two leaves face the intermediate landing, with a solid central mullion.
    sill = lower + HALF + 58
    head = sill + 116
    center_y = 109
    for side in (-1, 1):
        box("Stair window pane %d %d" % (floor, side), (700, center_y+42*side, (sill+head)/2),
            (5, 76, 110), GLASS)
    for y in (22, 109, 196):
        box("Stair window mullion %d %d" % (floor, y), (696, y, (sill+head)/2),
            (10, 7, 116), PLASTER)
    for z in (sill, (sill+head)/2, head):
        box("Stair window crossbar %d %d" % (floor, z), (696, center_y, z),
            (10, 178, 7), PLASTER)
    box("Inner window sill %d" % floor, (687, center_y, sill-4), (30, 190, 8), CONCRETE)
    low = lower
    high = lower + FLOOR_H
    box("Window wall bottom %d" % floor, (703, center_y, (low+sill)/2), (22, 176, sill-low), PLASTER)
    box("Window wall lintel %d" % floor, (703, center_y, (head+high)/2), (22, 176, high-head), PLASTER)

def move_to_lower(a, dz):
    vec = a.get_actor_location()
    a.set_actor_location(unreal.Vector(vec.x, vec.y, vec.z+dz), False, True)

def replace_controller(pivot, old):
    seq = check(unreal.load_asset(ROOT + "/Sequences/LS_HingedApartmentDoor"), "Load hinge sequence before binding")
    bound = seq.get_bindings()[0]
    channels = bound.get_tracks()[0].get_sections()[0].get_channels()
    for key in channels[2].get_keys():
        key.set_value(381.0)
    remove(old)
    a = spawn(unreal.LevelSequenceActor, "Apartment door controller - open and hold", (-40, -180, 370))
    a.set_sequence(seq)
    settings = a.get_editor_property("playback_settings")
    put(settings, "auto_play", True)
    put(settings, "restore_state", False)
    put(settings, "pause_at_end", True)
    put(a, "playback_settings", settings)
    check(a.get_sequence() == seq, "fresh controller sequence assignment failed")
    check(unreal.EditorAssetLibrary.save_loaded_asset(seq, False), "Save lower hinge keyframes")
    near = pivot.get_actor_location()
    if abs(near.z-381) > 0.2:
        raise RuntimeError("Door pivot was not moved with floor 2")

def remove(actor):
    check(unreal.EditorLevelLibrary.destroy_actor(actor), "Could not remove a replaced blockout actor")

def passage_box(name, x, bounds, hole, z=0.0, style=None):
    y1, y2 = bounds
    lo, hi = hole
    for tag, a, b in (("near", y1, lo), ("far", hi, y2)):
        if b>a:
            box(name+" "+tag, (x, (a+b)/2, z+125), (18, b-a, 250), style or PLASTER)
    box(name+" header", (x, (lo+hi)/2, z+232), (18, hi-lo, 36), style or PLASTER)

def run():
    global CUBE, IRON, PAINT, PLASTER, CONCRETE, GLASS
    CUBE = check(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"), "Load graybox cube")
    IRON = load("M_StairwellPaintedIron")
    PAINT = load("M_StairwellPaint")
    PLASTER = load("M_StairwellPlaster")
    CONCRETE = load("M_StairwellConcrete")
    WOOD = load("M_EntryWood")
    GLASS = load("M_GrayboxDoor")
    YARD = load("M_GrayboxCourtyard")
    check(unreal.EditorLevelLibrary.load_level(LEVEL), "Load the edited graybox")
    a = {x.get_actor_label(): x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    if "Landing F05" in a:
        raise RuntimeError("Five-storey layout already built")
    shifted = {
        "Apartment floor", "Apartment back wall", "Apartment north wall", "Apartment south wall",
        "Apartment ceiling light", "Apartment Start - face door", "Hall sign board", "Apartment number 24",
        "Door wall north", "Door wall south", "Door jamb north", "Door jamb south",
        "Door lintel", "Door lintel marker", "Apartment door hinge pivot",
        "Route stripe 00", "Route stripe 01", "Route stripe 02"
    }
    for name in sorted(shifted):
        move_to_lower(a[name], -30)
    for name, actor in list(a.items()):
        if name.startswith("Visible hinge "):
            move_to_lower(actor, -30)
        elif (name.startswith(("Stair tread ", "Stair guard ", "Stair route marker ", "Handrail upright ",
                               "Courtyard ", "Landing upper plaster ", "Landing lower paint ", "Route stripe "))
              and name not in shifted) or name in {
                  "Landing floor", "Landing slab ceiling", "Landing light", "Stairwell outer wall",
                  "Stairwell wall light", "Iron stair handrail", "Stairwell entrance newel", "Courtyard end newel"
              }:
            remove(actor)
    replace_controller(a["Apartment door hinge pivot"], a["Apartment door controller - open and hold"])

    # Five floor landings at 270 cm spacing, each with a separate circulation floor.
    for f in range(1, 6):
        z = (f-1)*FLOOR_H
        slab("Landing F%02d" % f, 0, X_START, -95, 315, z, 20, CONCRETE)
        floor_light(f, z)
        box("Number plate F%02d" % f, (229, -69, z+150), (6, 40, 40), IRON, collision=False)
        label("Floor number F%02d" % f, str(f), (225, -69, z+150), 180, 27)
        if f == 2:
            box("West F02 apartment wall filler", (0, 286, z+125), (22, 58, 250), PLASTER)
        elif f > 2:
            box("Upper landing west wall F%02d" % f, (0, 109, z+125), (22, 410, 250), PLASTER)
            box("Closed upper flat F%02d" % f, (13, 0, z+106), (8, 102, 210), WOOD)
        # Painted lower bands on the real floor landing.
        for side, y in (("south", -94), ("north", 314)):
            box("Landing paint F%02d %s" % (f, side), (120, y, z+50), (240, 2, 100), PAINT, collision=False)
    slab("Floor five roof cap", 0, X_END, -106, 326, 1350, 24, PLASTER)
    slab("Apartment ceiling canopy", -643, -13, -253, 253, 540, 20, PLASTER)
    # Continuous exterior stairwell walls; central rail keeps the two lanes separate.
    for label_, y in (("south", -105), ("north", 325)):
        box("Walkup outside wall "+label_, (350, y, 675), (700, 20, 1350), PLASTER)
    for side, lo, hi in (("south", -95, 21), ("north", 197, 315)):
        box("Stair window wall "+side, (703, (lo+hi)/2, 675), (22, hi-lo, 1350), PLASTER)
    box("Stair window wall roof strip", (703, 109, 1214), (22, 178, 268), PLASTER)

    # Per storey: A descends away from the floor landing, B reverses back to it.
    for f in range(1, 5):
        bottom = (f-1)*FLOOR_H
        top = bottom + FLOOR_H
        slab("Half landing F%02d" % f, X_TURN, X_END, -95, 315, bottom+HALF, 20, CONCRETE)
        window(f, bottom)
        for i in range(9):
            xa1, xa2 = X_START+32*i, X_START+32*(i+1)
            xb1, xb2 = X_TURN-32*(i+1), X_TURN-32*i
            za = top-(i+1)*15
            zb = bottom+HALF-(i+1)*15
            for lane, lo, hi, zt, bounds, yrail in (
                    ("A", xa1, xa2, za, Y_A, 105),
                    ("B", xb1, xb2, zb, Y_B, 115)):
                tag = "F%02d-%s-%02d" % (f, lane, i+1)
                slab("Tread "+tag, lo, hi, bounds[0], bounds[1], zt, 17, CONCRETE)
                edge = hi-3 if lane=="A" else lo+3
                box("Concrete nosing "+tag, (edge, (bounds[0]+bounds[1])/2, zt+0.25),
                    (5, 182, 0.5), IRON, collision=False)
                if i%2 == 0:
                    box("Iron guard post "+tag, ((lo+hi)/2, yrail, zt+44),
                        (5, 6, 88), IRON)
                ywall = -94 if lane=="A" else 314
                box("Stair paint panel "+tag, ((lo+hi)/2,ywall,zt+48),
                    (32, 2, 96), PAINT, collision=False)
        rail("Handrail F%02d-A" % f, X_START, top+88, X_TURN, bottom+HALF+88, 105)
        rail("Handrail F%02d-B" % f, X_TURN, bottom+HALF+88, X_START, bottom+88, 115)
    box("Closed under-stair service panel", (239, 0, 105), (12, 176, 210), PAINT)
    # Ground floor hall opens into a separate vestibule; an exterior door turns into the yard.
    slab("First-floor vestibule floor", -222, 0, 125, 315, 0, 20, CONCRETE)
    slab("Vestibule overhead slab", -222, 0, 122, 318, 270, 20, PLASTER)
    passage_box("Vestibule inner partition", 0, (125,315), (158,282), 0, PAINT)
    box("Vestibule open inner door", (-31, 281, 103), (64, 6, 206), WOOD)
    box("Vestibule end wall", (-221, 220, 125), (20, 190, 250), PLASTER)
    box("Vestibule inner side wall", (-111, 121, 125), (222, 18, 250), PAINT)
    for tag, lo, hi in (("left",-222,-188),("right",-67,0)):
        box("Outside doorway "+tag, ((lo+hi)/2, 318, 125), (hi-lo, 16, 250), PLASTER)
    box("Outside doorway lintel", (-127.5, 318, 234), (121, 16, 32), PLASTER)
    box("Outside doorway open leaf", (-68, 347, 104), (6, 62, 208), IRON)
    slab("Outside canopy", -225, -30, 313, 382, 253, 15, CONCRETE)
    slab("Courtyard ground replacement", -560, 470, 315, 940, 0, 36, YARD)
    box("Courtyard return wall", (-45, 942, 100), (1030, 17, 200), PLASTER)
    for side, x in (("left",-556),("right",465)):
        box("Courtyard edge "+side, (x, 650, 54), (17, 565, 108), PLASTER)
        box("Courtyard bench replacement "+side, (x*0.68, 679, 24), (135, 49, 48), CONCRETE)
    box("Exit plaque", (-128, 308, 225), (70, 5, 26), IRON, collision=False)
    label("Exit direction", "EXIT", (-128, 304, 225), -90, 20)

    check(unreal.EditorLevelLibrary.save_current_level(), "Save switchback walk-up map")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    unreal.log("RAYON_WALKUP_BUILD_COMPLETE five_landings four_half_landings 72_treads two_turns_to_courtyard")

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise

