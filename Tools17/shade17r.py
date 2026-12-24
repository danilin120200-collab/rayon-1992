"""Close light leaks below the outer walls. Openings and glazing stay unobstructed."""
import unreal as u,json,runpy
from pathlib import Path
w=Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.parent/'work'
world=u.EditorLoadingAndSavingUtils.load_map('/Game/Street/Block')
assert world and world.get_path_name()=='/Game/Street/Block.Block'
api=u.get_editor_subsystem(u.EditorActorSubsystem)
by={a.get_actor_label():a for a in api.get_all_level_actors()}
cube=u.EditorAssetLibrary.load_asset('/Engine/BasicShapes/Cube')
report={}
# Read each solid wall segment in the loaded map. No caps over door or window openings.
for label in ['Collision_'+str(i) for i in [378,379,381,382,385,386,391,392,393]]+['PlantBlock133_'+str(i) for i in [21,22,23,27,28,37,38,39,40]]:
    src=by[label]
    center,extent=src.get_actor_bounds(True)
    assert min(extent.x,extent.y)<20 and abs(center.z-extent.z)<3,label
    name='SillShadow17R_'+label
    pos=u.Vector(center.x,center.y,21.)
    a=by.get(name)
    if not a:
        a=api.spawn_actor_from_class(u.StaticMeshActor,pos,u.Rotator())
        a.set_actor_label(name)
    a.modify()
    c=a.static_mesh_component
    c.modify()
    c.set_mobility(u.ComponentMobility.STATIC)
    c.set_static_mesh(cube)
    c.set_collision_profile_name('NoCollision')
    c.set_editor_property('generate_overlap_events',False)
    a.set_actor_enable_collision(False)
    a.set_actor_location(pos,False,True)
    a.set_actor_scale3d(u.Vector((extent.x-.6)/50.,(extent.y-.6)/50.,.99))
    a.set_actor_hidden_in_game(True)
    c.set_cast_shadow(True)
    c.set_editor_property('cast_hidden_shadow',True)
    c.set_editor_property('cast_dynamic_shadow',True)
    c.set_editor_property('cast_shadow_as_two_sided',True)
    assert c.cast_hidden_shadow and c.cast_shadow and c.cast_dynamic_shadow
    report[name]=[round(center.x,2),round(center.y,2),round(extent.x,2),round(extent.y,2)]
for n in ('NearL14','NearR14','FarL14','FarR14'):
    a=by[n]
    c=a.get_component_by_class(u.SpotLightComponent)
    a.modify();c.modify()
    for key,value in dict(shadow_bias=.045,shadow_slope_bias=.055,shadow_resolution_scale=1.,shadow_sharpen=.56).items():
        c.set_editor_property(key,value)
    report[n]=[c.get_editor_property(k) for k in ('intensity','shadow_bias','shadow_resolution_scale')]
audit=runpy.run_path(str(w/'rigid17r.py'),run_name='audit17r')['audit']
report['collision']=audit(u,api.get_all_level_actors())
assert u.EditorLoadingAndSavingUtils.save_map(world,'/Game/Street/Block')
(w/'shade17r.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
print('SHADE17R verified',len(report))
