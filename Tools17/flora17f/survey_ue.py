"""Read the actual loaded UE materials, light and plant shadow switches. No writes to map."""
def survey_flora17f():
    import json,collections
    folder=scratch/'flora17f'
    v=json.loads((folder/'verified.json').read_text('utf8'))
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    def field(obj,k):
        try:a=obj.get_editor_property(k)
        except Exception:return None
        return a if type(a) in (str,int,float,bool) else str(a)
    sun=lookup['LowSun'].get_component_by_class(u.DirectionalLightComponent)
    light={k:field(sun,k) for k in ('intensity','cast_shadows','cast_dynamic_shadows','dynamic_shadow_distance_movable_light','dynamic_shadow_cascades','contact_shadow_length','shadow_bias')}
    def graph(mat,channel):
        root=M.get_material_property_input_node(mat,getattr(u.MaterialProperty,'MP_'+channel))
        if not root:return {}
        nodes=[root];seen=set()
        constants=[];textures=[];kinds=collections.Counter()
        while nodes:
            node=nodes.pop()
            if node.get_name() in seen:continue
            seen.add(node.get_name())
            kind=node.get_class().get_name().replace('MaterialExpression','')
            kinds[kind]+=1
            if kind=='Constant':constants.append(field(node,'r'))
            if kind=='Constant3Vector':constants.append(field(node,'constant'))
            if kind=='Multiply' and len(M.get_inputs_for_material_expression(mat,node))<2:constants.append(field(node,'const_b'))
            if kind=='TextureSample':
                t=node.get_editor_property('texture')
                if t:textures.append((t.get_name(),field(t,'max_texture_size'),field(t,'do_scale_mips_for_alpha_coverage')))
            nodes.extend(x for x in M.get_inputs_for_material_expression(mat,node) if x)
        return dict(nodes=dict(kinds),constants=constants,textures=textures)
    materials={}
    for name in sorted({s for layers in v['models'].values() for s,n,t in layers}):
        mat=E.load_asset('/Game/Surface/M_'+name)
        props={k:field(mat,k) for k in ('two_sided','shading_model','blend_mode','opacity_mask_clip_value','max_world_position_offset_displacement')}
        for channel in ('WORLD_POSITION_OFFSET','SUBSURFACE_COLOR','NORMAL','BASE_COLOR','EMISSIVE_COLOR','SPECULAR','ROUGHNESS','OPACITY_MASK'):
            props[channel]=graph(mat,channel)
        materials[name]=props
    flags=collections.Counter()
    details={}
    for label,old in v['placements'].items():
        c=lookup[label].get_component_by_class(u.StaticMeshComponent)
        info={key:field(c,key) for key in ('cast_shadow','cast_dynamic_shadow','cast_contact_shadow','cast_shadow_as_two_sided','bounds_scale','ld_max_draw_distance','visible','hidden_in_game','evaluate_world_position_offset','world_position_offset_disable_distance')}
        info.update(mesh=c.static_mesh.get_name(),materials=[m.get_name() if m else '' for m in c.get_materials()])
        category='grass' if old.startswith('Sward') else 'shrub' if old.startswith('Hedge') else 'leaves' if old.endswith('Leaves') else 'timber' if old.endswith('Timber') else 'whole'
        flags[(category,info['cast_shadow'],info['cast_dynamic_shadow'],info['cast_contact_shadow'],info['bounds_scale'])]+=1
        details[label]=info
    report=dict(light=light,materials=materials,flags=[[*k,num] for k,num in flags.items()],actors=details)
    (folder/'survey.json').write_text(json.dumps(report,indent=2),'utf8')
    print('Flora17F survey',light,flags)
survey_flora17f()
