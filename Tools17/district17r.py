"""Install the hard surfaces, collision and lighting of the active Street map."""
from pathlib import Path
import runpy,json
folder=scratch/'district17r'
buildmesh=runpy.run_path(str(scratch/'plant17q/editor.py'))['assets']
buildmesh.__globals__['here']=folder
result=buildmesh(u,E)
def move(label,x,y,z,w=None):
    a=by[label]
    a.modify()
    c=a.static_mesh_component
    c.modify()
    a.set_actor_location(u.Vector(x,y,z),False,True)
    if w is not None:
        scale=a.get_actor_scale3d()
        a.set_actor_scale3d(u.Vector(w*.01,scale.y,scale.z))
    assert abs(a.get_actor_location().x-x)<.01
shift=34.2089
move('FlatDoor_119',1829.42+shift,171.7,74.6)
move('Collision_77',1570.25+shift/2,156.3,174.,288.5+shift)
move('Collision_78',2105.55+shift/2,156.3,174.,532.9-shift)
move('Collision_204',1776.8+shift,156.3,319.3)
move('PlantBlock133_169',-1424.4,-15454.,103.)
assert abs(by['FlatDoor_119'].get_actor_bounds(False)[0].x-1817.4)<.02
report('Door centre, bench collider OK')
# Register narrow hard parts separately from the facade, not one bounding box over its doors.
report('Flags',dir(u.CollisionResponse),dir(u.CollisionEnabled))
cube=E.load_asset('/Engine/BasicShapes/Cube')
def solid(label,pos,size):
    a=by.get(label)
    if not a:
        a=actors.spawn_actor_from_class(u.StaticMeshActor,u.Vector(*pos),u.Rotator())
        a.set_actor_label(label)
        by[label]=a
    a.modify()
    c=a.static_mesh_component
    c.modify()
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_static_mesh(cube)
    c.set_editor_property('generate_overlap_events',False)
    a.set_actor_location(u.Vector(*pos),False,True)
    a.set_actor_scale3d(u.Vector(*(v/100. for v in size)))
    c.set_collision_profile_name('BlockAll')
    c.set_cast_shadow(False)
    a.set_actor_hidden_in_game(True)
    a.set_actor_enable_collision(True)
    a.set_editor_property('tags',[u.Name('Wall14'),u.Name('Rigid17R')])
    p,e=a.get_actor_bounds(True)
    assert c.get_collision_response_to_channel(u.CollisionChannel.ECC_PAWN).value==2
    assert max(abs(getattr(e,i)*2-v) for i,v in zip('xyz',size))<.2
    result[label]=dict(position=pos,extent=size,profile=str(c.get_collision_profile_name()))
solid('ClubMarquee17R',(-2913.,13200.,366.9),(23.,475.6,118.9))
for i,y in enumerate((13062.9,13337.1)):
    solid('ClubReflector17R_'+str(i),(-2966.,y,451.1),(22.6,36.,13.7))
    solid('ClubStalk17R_'+str(i),(-2932.7,y,441.05),(58.6,4.2,28.8))
# Projecting plinth behind assembly station 1 and wall mounted letterbox.
solid('WorksPlinth17R',(-1343.,-15359.,132.),(39.,166.,264.))
solid('ClubLetter17R',(-2909.,13060.7,136.4),(17.,40.6,48.9))
# Each pair of movable beam lights casts real shadow maps. Glazing remains translucent.
for name in ('NearL14','NearR14','FarL14','FarR14'):
    a=by[name]
    c=a.get_component_by_class(u.SpotLightComponent)
    a.modify();c.modify()
    for key,value in dict(cast_shadows=True,cast_dynamic_shadows=True,shadow_bias=.24,shadow_slope_bias=.34,shadow_resolution_scale=.75).items():
        c.set_editor_property(key,value)
    assert c.get_editor_property('cast_shadows') and c.get_editor_property('cast_dynamic_shadows')
    result[name]=[c.get_editor_property(k) for k in ('cast_shadows','shadow_bias','shadow_resolution_scale')]
# Restrict extra texture residency to the two close-up counters. Keep streamed mips in traffic.
count=0
for label,a in by.items():
    if not isinstance(a,u.StaticMeshActor) or a.get_editor_property('hidden'):continue
    c=a.static_mesh_component
    if not c.static_mesh:continue
    shell=label.startswith(('GymHall','EastGym','PlantShell','WorksGate','Cashier15','Workshop','WestIndustry','Split136_Block','Split136_NoSeven','Stairwell11','StreetDoor','FlatDoor','Market_','CityBlock','WestRoom','WestHome','WestBay','VectorChange','Mill15','Dwell14_','FlatReturn'))
    important=label in ('WorksGate133','Cashier15')
    road=label.startswith(('Ground','EastApron','EastFloor','WestGround','WestRoad','EastBackdrop','Pump','Lot','Garage','Drape17P','Depot','Vector','Fuel','Stop','EnamelRoad','Rail08'))
    if shell or road:
        a.modify();c.modify()
        if shell:
            c.set_cast_shadow(True)
            c.set_editor_property('cast_dynamic_shadow',True)
            c.set_editor_property('cast_shadow_as_two_sided',True)
        c.set_editor_property('streaming_distance_multiplier',3.25 if important else 1.65 if shell else 1.44)
        if important:
            c.set_editor_property('force_mip_streaming',True)
            report('PRIORITY',label,[m.get_name() for m in c.get_materials() if m])
        count+=1
report('Streaming, shadow receivers',count)
# Remove the disabled encounter and the invisible blocking volume from the cook.
removed=[]
for a in by.values():
    if set(map(str,a.get_editor_property('tags')))&{'Viktor','Antonovka','MH17.NPC','Frame17E'} or a.get_actor_label()=='Collision_199':
        removed.append(a.get_actor_label())
        a.modify()
        a.set_actor_enable_collision(False)
        a.set_actor_hidden_in_game(True)
        a.set_actor_tick_enabled(False)
        a.set_editor_property('is_editor_only_actor',True)
assert {'Viktor','Antonovka_stall','MH17_NPC','Collision_199'}.issubset(removed)
report('Removed from gameplay',removed)
a=by['Denis']
a.modify()
a.set_editor_property('tags',[u.Name('Ivan')])
a.set_actor_label('Ivan')
for end in ('Top','Leg'):
    new='/Game/Cast/Wardrobe17/MI_Ivan17R_'+end
    if not E.does_asset_exist(new):
        mat=E.duplicate_asset('/Game/Cast/Wardrobe17/MI_Denis17N_'+end,new)
        assert mat and E.save_loaded_asset(mat,False)
result['retired']=removed
result['streaming']=count
(folder/'installed.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
