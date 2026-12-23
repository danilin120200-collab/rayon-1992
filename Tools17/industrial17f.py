"""Install art.py output after resume08. The session owner saves the map."""
def install_industrial17f():
    global assets
    import json
    folder=scratch/'industrial17f'
    desc=json.loads((folder/'parts.json').read_text('utf8'))
    assert len(desc['instances'])==30 and len(desc['meshes'])==17
    for name,layers in desc['meshes'].items():
        assert (folder/(name+'.bin')).stat().st_size==sum(n*44+t*4 for _,n,t in layers),name
    def spinning(surface):
        # UV0 = (local Unreal X, local Unreal Z) in centimetres on this rotor only.
        # Rotate about Y. Subtract the rest offsets to obtain world-position displacement.
        # No game-thread tick, physics component or skeleton changes.
        def expr(typ,x,y,**attrs):
            obj=M.create_material_expression(surface,getattr(u,'MaterialExpression'+typ),x,y)
            assert obj,typ
            return prop(obj,**attrs) if attrs else obj
        def link(v,out,pin):
            assert M.connect_material_expressions(v,'',out,pin),(v.get_name(),out.get_name(),pin)
        def pair(typ,a,b,x,y):
            node=expr(typ,x,y)
            link(a,node,'A');link(b,node,'B')
            return node
        def inp(typ,v,x,y,**attrs):
            node=expr(typ,x,y,**attrs)
            link(v,node,'')
            return node
        def vec(x,y,c):return expr('Constant3Vector',x,y,constant=u.LinearColor(*c,1.))
        def mono(v,x,y):return expr('Constant',x,y,r=float(v))
        uv=expr('TextureCoordinate',-2030,612,coordinate_index=0)
        x=inp('ComponentMask',uv,-1780,622,r=True,g=False,b=False,a=False)
        z=inp('ComponentMask',uv,-1780,813,r=False,g=True,b=False,a=False)
        phase=pair('Multiply',expr('Time',-2020,1032),mono(1.03,-2020,1244),-1780,1032)
        sine=inp('Sine',phase,-1560,1179)
        cosine=pair('Subtract',inp('Cosine',phase,-1555,935),mono(1,-1555,1046),-1310,897)
        dx=pair('Subtract',pair('Multiply',x,cosine,-1090,655),pair('Multiply',z,sine,-1090,795),-855,650)
        dz=pair('Add',pair('Multiply',z,cosine,-1090,1015),pair('Multiply',x,sine,-1090,1185),-855,1070)
        delta=pair('Add',pair('Multiply',dx,vec(-824,814,(1.,0.,0.)),-541,662),
            pair('Multiply',dz,vec(-824,1321,(0.,0.,1.)),-541,1070),-260,899)
        assert M.connect_material_property(delta,'',u.MaterialProperty.MP_WORLD_POSITION_OFFSET)
        prop(surface,two_sided=True)
        # Cook compiles this graph for target SM5.
        save(surface)
    old=assets
    try:
        assets=folder
        for key,mat in desc['materials'].items():
            mats[key]=make_mat(key,mat,refresh=(key=='Fan17F'))
            assert mats[key],key
            if key=='Fan17F':spinning(mats[key])
        for key in {k for layers in desc['meshes'].values() for k,n,t in layers}:
            if not mats.get(key):mats[key]=E.load_asset('/Game/Surface/M_'+key)
            assert mats.get(key),key
        built={name:build_mesh(name,layers) for name,layers in desc['meshes'].items()}
    finally:assets=old
    lookup={a.get_actor_label():a for a in actors.get_all_level_actors()}
    for label,key,x,y,z,limit,yaw in desc['instances']:
        pos=u.Vector(y*100.,x*100.,z*100.)
        rot=u.Rotator(yaw=float(yaw))
        a=lookup.get(label)
        if not a:
            a=actors.spawn_actor_from_class(u.StaticMeshActor,pos,rot)
            a.set_actor_label(label)
            lookup[label]=a
        assert isinstance(a,u.StaticMeshActor),label
        a.modify()
        c=a.static_mesh_component
        c.modify()
        c.set_mobility(u.ComponentMobility.STATIC)
        a.set_actor_location(pos,False,True)
        a.set_actor_rotation(rot,True)
        c.set_static_mesh(built[key])
        for index,(material,n,t) in enumerate(desc['meshes'][key]):
            if c.get_material(index)!=mats[material]:c.set_material(index,mats[material])
        c.set_collision_profile_name('NoCollision')
        prop(c,generate_overlap_events=False,ld_max_draw_distance=float(limit))
        if key=='Blade17F':
            prop(c,bounds_scale=1.21)
            c.set_cast_shadow(False)
        assert c.static_mesh==built[key] and c.get_collision_profile_name()==u.Name('NoCollision'),label
        loc=a.get_actor_location()
        assert abs(loc.x-pos.x)+abs(loc.y-pos.y)+abs(loc.z-pos.z)<.2,label
    # Keep registered projective mirrors and the game's own culling/timing. Clamp the pane
    # borders and use bilinear filtering. Explicit actor exclusions survive level serialization.
    for key,count in [('HallView132',5),('SinkView132',3)]:
        camera=lookup.get(key)
        panes=[a for name,a in lookup.items() if name.startswith(key+'Pane')]
        if not camera or len(panes)!=count:
            print('Mirror17F existing projector not found',key,len(panes))
            continue
        cam=camera.capture_component2d
        rt=cam.get_editor_property('texture_target')
        assert rt and cam.get_editor_property('use_custom_projection_matrix'),key
        cam.modify()
        hidden=cam.get_editor_property('hidden_actors')
        for pane in panes:
            if pane not in hidden:hidden.append(pane)
            cam.hide_actor_components(pane)
        print('Mirror excludes',len(cam.get_editor_property('hidden_actors')))
        rt.modify()
        for key_name,key_value in [('filter',u.TextureFilter.TF_BILINEAR),('address_x',u.TextureAddress.TA_CLAMP),('address_y',u.TextureAddress.TA_CLAMP)]:
            if rt.get_editor_property(key_name)!=key_value:
                try:rt.set_editor_property(key_name,key_value)
                except Exception as exc:print('Mirror17F unavailable',key_name,exc)
        save(rt)
        print('Mirror17F',key,len(panes),rt.get_path_name())
    print('Industrial17F installed',len(built),'meshes',len(desc['instances']),'instances',len(desc['materials']),'materials')
install_industrial17f()
