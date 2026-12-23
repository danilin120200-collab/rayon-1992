import json
def finish17():
    out='/Game/Cast/Wardrobe17'
    mesh=E.load_asset(out+'/SK_Training17') if E.does_asset_exist(out+'/SK_Training17') else atelier_import('Training17')
    assert mesh.get_path_name()==out+'/SK_Training17.SK_Training17'
    assert mesh.get_bounds().box_extent.z>79
    M=u.MaterialEditingLibrary
    def load(name,typ,factory):
        full=out+'/'+name
        return E.load_asset(full) if E.does_asset_exist(full) else AT.create_asset(name,out,typ,factory())
    base=load('M_Training17',u.Material,u.MaterialFactoryNew)
    M.delete_all_material_expressions(base)
    base.set_editor_property('used_with_skeletal_mesh',True)
    base.set_editor_property('two_sided',True)
    def expression(typ,x,y,**attrs):
        node=M.create_material_expression(base,typ,x,y)
        for k,v in attrs.items():node.set_editor_property(k,v)
        return node
    color=expression(u.MaterialExpressionVectorParameter,-420,-180,parameter_name='Color17',default_value=u.LinearColor(.05,.07,.11,1.))
    rough=expression(u.MaterialExpressionScalarParameter,-410,70,parameter_name='Rough17',default_value=.79)
    metal=expression(u.MaterialExpressionScalarParameter,-410,230,parameter_name='Metal17',default_value=0.)
    spec=expression(u.MaterialExpressionConstant,-410,355,r=.254)
    for n,key in [(color,'BASE_COLOR'),(rough,'ROUGHNESS'),(metal,'METALLIC'),(spec,'SPECULAR')]:
        assert M.connect_material_property(n,'',getattr(u.MaterialProperty,'MP_'+key))
    # A reusable fine knit normal, with centimetre-scale mapping on new panels.
    tex=E.load_asset('/Game/MetaHumans/Common/Optional/Clothing/Common/Materials/Textures/Clothing/Micros/micro_knit_front_N')
    if tex:
        tc=expression(u.MaterialExpressionTextureCoordinate,-1000,380,u_tiling=7.,v_tiling=7.)
        sample=expression(u.MaterialExpressionTextureSample,-755,390,texture=tex,sampler_type=u.MaterialSamplerType.SAMPLERTYPE_NORMAL)
        assert M.connect_material_expressions(tc,'',sample,'UVs')
        scale=expression(u.MaterialExpressionConstant3Vector,-747,710,constant=u.LinearColor(.24,.24,1,1))
        detail=expression(u.MaterialExpressionMultiply,-260,560)
        assert M.connect_material_expressions(sample,'RGB',detail,'A')
        assert M.connect_material_expressions(scale,'',detail,'B')
        assert M.connect_material_property(detail,'',u.MaterialProperty.MP_NORMAL)
    # Actual shader compilation happens on production SM5 cook, not NullRHI.
    assert E.save_loaded_asset(base,False)
    palette=json.loads((w/'palette.json').read_text('utf8'))
    slots=list(mesh.materials)
    assert len(slots)==len(palette)
    for item in slots:
        key=str(item.material_slot_name)
        assert key in palette,key
        inst=load('MI_Track_'+key,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew)
        M.set_material_instance_parent(inst,base)
        assert M.set_material_instance_vector_parameter_value(inst,'Color17',u.LinearColor(*palette[key]))
        roughness={'Metal17':.37,'Shoe17':.49,'Rubber17':.72,'Midsole17':.62,'Ivory17':.65}.get(key,.80)
        assert M.set_material_instance_scalar_parameter_value(inst,'Rough17',roughness)
        assert M.set_material_instance_scalar_parameter_value(inst,'Metal17',.67 if key=='Metal17' else 0.)
        M.update_material_instance(inst)
        assert E.save_loaded_asset(inst,False)
        item.material_interface=inst
    mesh.set_editor_property('materials',slots)
    mesh.set_editor_property('physics_asset',None)
    assert E.save_loaded_asset(mesh,False)
    print('Fitted asset ready',mesh.get_path_name(),len(slots))
finish17()
