from builtins import print
with (scratch/'real17r.txt').open('w',encoding='utf8') as fp:
    for label,a in by.items():
        tags=[str(t) for t in a.get_editor_property('tags')]
        if set(tags)&{'Viktor','Antonovka','MH17.NPC','Denis','MH17.Hero'} or label in ('Collision_199','FlatDoor_119','Collision_204','Collision_77','Collision_78','DoorStops134','Stairwell11_117','FlatReturn133','WorksGate133','Cashier15','WorkshopDressing15','PlantBlock133_169'):
            ctr,ext=a.get_actor_bounds(False)
            print(label,tags,a.get_actor_location(),a.get_actor_scale3d(),ctr,ext,file=fp)
        if isinstance(a,u.StaticMeshActor):
            c=a.static_mesh_component
            if c.static_mesh and not a.get_editor_property('hidden') and c.visible:
                print('SM',label,c.static_mesh.get_name(),int(c.cast_shadow),int(c.cast_dynamic_shadow),round(c.streaming_distance_multiplier,1),int(c.force_mip_streaming),file=fp)
    print('VARS',list(map(str,B.list_member_variable_names(hud)))[:8],file=fp)
    print([x for x in dir(u.SubobjectDataSubsystem) if 'variable' in x],file=fp)
    print([x for x in dir(u.Blueprint) if 'variable' in x],file=fp)
    print([x for x in dir(u) if 'Variable' in x and 'Blueprint' in x],file=fp)
waitstage('district')
