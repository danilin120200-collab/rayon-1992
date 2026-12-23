"""After flora17f, before map save. Keep all foliage graphs and culling distances."""
def bounds_and_shadows17f():
    import json,math
    folder=scratch/'flora17f'
    installed=json.loads((folder/'installed.json').read_text('utf8'))
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    sun=lookup['LowSun'].get_component_by_class(u.DirectionalLightComponent)
    reach=sun.get_editor_property('dynamic_shadow_distance_movable_light')
    changes={}
    for label,mesh in installed['targets'].items():
        if not mesh.startswith('Canopy17F'):continue
        obj=lookup[label]
        c=obj.get_component_by_class(u.StaticMeshComponent)
        assert c.static_mesh.get_name()=='SM_'+mesh and str(c.get_collision_profile_name())=='NoCollision',label
        assert c.get_editor_property('visible') and not c.get_editor_property('hidden_in_game'),label
        old=float(c.get_editor_property('bounds_scale'))
        shadow=c.get_editor_property('cast_shadow')
        # Four in-phase displacements have component maxima 5.28 / 3.10 / 0.96
        # cm on the leaves. Timber does not use flutter. UE actor bounds include
        # the previous scale, so divide it out to keep repeat runs stable.
        extent=obj.get_actor_bounds(False)[1]
        allowance=(5.18,3.21,1.08) if 'Timber_' in mesh else (5.70,3.54,1.26)
        ratios=[r*old/max(1.,a) for r,a in zip(allowance,(extent.x,extent.y,extent.z))]
        target=max(old,min(1.09,1.+math.ceil(max(ratios)*1000.-.0001)/1000.))
        if shadow and target<=old+.00001:continue
        changes[label]=[old,target,shadow,float(c.get_editor_property('ld_max_draw_distance'))]
    shadow_count=0
    for label,(old,target,shadow,distance) in changes.items():
        obj=lookup[label]
        c=obj.get_component_by_class(u.StaticMeshComponent)
        obj.modify()
        c.modify()
        if target>old+.00001:c.set_editor_property('bounds_scale',target)
        if not shadow:
            c.set_cast_shadow(True)
            shadow_count+=1
        assert abs(float(c.get_editor_property('bounds_scale'))-target)<.0001,label
        assert c.get_editor_property('cast_shadow') and c.get_editor_property('cast_dynamic_shadow'),label
        assert float(c.get_editor_property('ld_max_draw_distance'))==distance,label
    if changes:
        (folder/'bounds_changes.json').write_text(json.dumps(dict(sun_reach_cm=reach,shadows=shadow_count,changes=changes),indent=2),'utf8')
    print('Flora17F bounds OK',len(changes),'shadows enabled',shadow_count,'CSM range',reach)
bounds_and_shadows17f()
