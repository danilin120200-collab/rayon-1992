"""Final Street art and saved-world checks on the reloaded map, after graph verification."""
from pathlib import Path
import runpy,unreal as u,json,traceback
project=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
assert project.parent.name=='lab17'
scratch=project.parent.parent/'work'
E=u.EditorAssetLibrary
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
assert world and world.get_path_name()=='/Game/Street/Block.Block'
actors=u.get_editor_subsystem(u.EditorActorSubsystem)
by={a.get_actor_label():a for a in actors.get_all_level_actors()}
report={}
cube=E.load_asset('/Engine/BasicShapes/Cube')
result={}
source=(scratch/'district17r.py').read_text('utf8')
exec(source[source.index('def solid('):source.index("solid('ClubMarquee")])
# Projecting newspaper frame, inset bathroom and changing-room mirrors.
# Use the visible bounds instead of extending a whole wall across its doorway.
for name in ('PressBoard10_219','BathGlass11','SinkView132Pane2','SinkView132Pane3','SinkView132Pane4'):
    p,e=by[name].get_actor_bounds(False)
    proxy='Frame17R_'+name
    solid(proxy,(p.x,p.y,p.z),tuple(max(1.6,x*2.) for x in (e.x,e.y,e.z)))
    obj=by[name]
    obj.modify()
    obj.set_editor_property('tags',list(obj.get_editor_property('tags'))+[u.Name('PawnProxy='+proxy)])
def labels(a):
    return set(map(str,a.get_editor_property('tags')))
def dims(v):return [round(float(x),3) for x in (v.x,v.y,v.z)]
def blocks(c,channel=u.CollisionChannel.ECC_PAWN):
    return c.get_collision_response_to_channel(channel).value==2 and c.get_collision_enabled()!=u.CollisionEnabled.NO_COLLISION
def assert_solid(a):
    c=a.static_mesh_component
    assert a.get_actor_enable_collision() and blocks(c),a.get_actor_label()
    assert not a.get_editor_property('is_editor_only_actor')
    p,e=a.get_actor_bounds(True)
    return [dims(p),dims(e)]
# Every generated rigid volume must actually stop pawns, irrespective of material.
solids={n:assert_solid(a) for n,a in by.items() if 'Rigid17R' in labels(a)}
for key in ('ClubMarquee17R','ClubReflector17R_0','ClubReflector17R_1','ParkSign17R','CoatRack17R','MirrorFrames17R','WorksPlinth17R'):assert key in solids
for key in ('NinaTray17Q','NinaSill17Q','VektorLedge17Q','PlantBlock133_169','PartnerCollider17R','Collision_77','Collision_78','Collision_204'):
    solids[key]=assert_solid(by[key])
report['solids']=solids
c=by['PartnerCollider17R'].static_mesh_component
assert not blocks(c,u.CollisionChannel.ECC_CAMERA)
# The earlier stationary dummy stood at the eventual fight position. Keep the
# animated proxy only, or an empty spot in the ring would still stop the player.
old=by.get('Collision_438')
if old:
    loc=old.get_actor_location()
    report['former_proxy']=[list(labels(old)),dims(loc)]
    if abs(loc.x+1720.)<.1 and abs(loc.y-12466.)<.1 and abs(loc.z-153.5)<.1:
        old.modify()
        old.set_actor_enable_collision(False)
        old.set_actor_hidden_in_game(True)
        old.set_editor_property('is_editor_only_actor',True)
        report['retired_proxy']=old.get_actor_label()
for label in ['MH17_NPC','Collision_199','Viktor','Frame17E','Antonovka_stall']:
    if label in by:
        a=by[label]
        assert a.get_editor_property('is_editor_only_actor') and not a.get_actor_enable_collision(),label
assert 'Ivan' in labels(by['Ivan'])
assert sum('Ivan' in labels(a) for a in by.values())==1
assert 'Market_10' in by and 'MH17_Hero' in by
report['door']=dims(by['FlatDoor_119'].get_actor_bounds(False)[0])
assert abs(report['door'][0]-1817.4)<.03
for name in ('NearL14','NearR14','FarL14','FarR14'):
    c=by[name].get_component_by_class(u.SpotLightComponent)
    assert c.get_editor_property('cast_shadows') and c.get_editor_property('cast_dynamic_shadows')
    report[name]=[c.get_editor_property(k) for k in ('intensity','shadow_bias','shadow_resolution_scale')]
for name in ('PlantShell133','GymHall_178','EastGym09_168','WorksGate133','Cashier15','WorkshopDressing15','Stairwell11_117'):
    c=by[name].static_mesh_component
    assert c.cast_shadow and c.cast_dynamic_shadow and c.cast_shadow_as_two_sided,name
    assert c.streaming_distance_multiplier>1.3
report['type']=runpy.run_path(str(scratch/'print17r/editor.py'),run_name='art17r')['assets'](u,E)
for n in ('WorksGate133','Cashier15'):
    c=by[n].static_mesh_component
    assert c.force_mip_streaming and c.static_mesh.get_name().endswith('17R')
report['balcony']={}
for n,a in by.items():
    if labels(a)&{'BalconyDeck133','BalconyGuard133'}:
        report['balcony'][n]=[dims(a.get_actor_location()),dims(a.get_actor_scale3d()),round(a.get_actor_rotation().yaw,3)]
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
report['collision_audit']=runpy.run_path(str(scratch/'rigid17r.py'),run_name='audit17r')['audit'](u,actors.get_all_level_actors(),True)
(scratch/'detail17r.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print('DETAIL17R verified',len(solids),len(report['balcony']),report.get('former_proxy'))
