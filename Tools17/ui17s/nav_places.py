"""Read existing markers in /Game/Street/Block. Do not modify the level."""
import math
import re


def _bounds(actor):
    # Several 17R meshes use a shared pivot at world origin. Use world bounds.
    centre, extent = actor.get_actor_bounds(False)
    return (centre.y, -centre.x), (extent.y, extent.x)


def find_places(actors):
    """Accept an EditorActorSubsystem or iterable of loaded level actors.

    Results are (east, south, display title, icon). Unite the six Coop92F doors
    into a single destination. Do not mistake the retired Antonovka_stall, the
    cashier at the filling station or a decorative stop sign for destinations.
    """
    if hasattr(actors, 'get_all_level_actors'):
        actors = actors.get_all_level_actors()
    by_icon = {5: [], 6: [], 7: []}
    doors = []
    vendor = False
    for actor in actors:
        label = actor.get_actor_label()
        tags = {str(t).casefold() for t in actor.get_editor_property('tags')}
        if actor.get_editor_property('hidden'):
            continue
        if label == 'Galina_136' or 'galina' in tags:
            vendor = True
        elif re.fullmatch(r'Coop92F[0-5]', label):
            # See industrial17f.py, industrial17f/{bays.py,parts.json}. The
            # six gate panels are 3010.7 cm south of their individual pivots.
            p = actor.get_actor_location()
            doors.append((p.y, 3010.7-p.x))
        else:
            if tags & {'busstop','nav.busstop','tramstop','nav.tramstop'} or re.fullmatch(
                    r'(?:BusStop|BusShelter|TramStop|Остановка)(?:[ _-]*\d+)*', label, re.I):
                icon = 7
            elif 'nav.garage' in tags:
                icon = 6
            elif 'nav.shop' in tags or re.fullmatch(r'(?:Shop|Магазин|Продукты)(?:[ _-]*\d+)*', label, re.I):
                icon = 5
            else:
                continue
            point, radii = _bounds(actor)
            # Ignore collections spanning a street and unlocated helper actors.
            if max(radii) <= 1200 and (abs(point[0])+abs(point[1])) > 1:
                by_icon[icon].append(point)
    if vendor:
        # Exact nearVendor interaction centre in Block16.dsl. Galina's rig pivot
        # can be offset, e.g. after a mesh reimport.
        by_icon[5].insert(0,(847.10,-608.37))
    if doors:
        east, south = zip(*doors)
        by_icon[6].insert(0,(sum(east)/len(east), sum(south)/len(south)))
    out = []
    for icon, title in ((5,'Продукты'),(6,'Гаражи'),(7,'Остановка')):
        for x,y in sorted(by_icon[icon]):
            if not (-15833 <= x <= 27400 and -4866 <= y <= 8466):
                continue
            if any(k==icon and math.hypot(x-u,y-v)<500 for u,v,_,k in out):
                continue
            out.append((round(x,2),round(y,2),title,icon))
    return out
