"""Card grooming adjustments for close and medium distances, retaining the original bindings."""
def tune17c():
    root='/Game/MetaHumans/VictorEpic132/Grooms/'
    # Two 2K atlases are shared. Do not sharpen tangent/attribute data as RGB.
    for attr in ['Attribute','Tangent']:
        t=E.load_asset(root+'Textures/Hair_S_BrushCut_CardsAtlas_'+attr)
        assert t and t.blueprint_get_size_x()==2048
        print('Atlas before',attr,t.get_editor_property('never_stream'),t.get_editor_property('filter'),t.get_editor_property('mip_gen_settings'))
        t.modify()
        t.set_editor_property('never_stream',True)
        t.set_editor_property('filter',u.TextureFilter.TF_TRILINEAR)
        save(t)
    for a in actors.get_all_level_actors():
        if 'MH17.Hero' in map(str,a.tags): role='Hero'
        elif 'MH17.NPC' in map(str,a.tags): role='Neighbor'
        else:continue
        hair=next(co for co in a.get_components_by_class(u.GroomComponent) if co.get_name()=='Hair17')
        a.modify()
        hair.modify()
        original=E.load_asset(root+'MI_WI_Hair_S_BrushCut_Hair_Cards')
        out='/Game/Cast/Wardrobe17/MI_Groom'+role+'17C'
        mi=E.load_asset(out) if E.does_asset_exist(out) else E.duplicate_asset(original.get_path_name(),out)
        assert mi
        rgb=role=='Hero'
        # Reduce excessive near opacity and tint separation without thinning the silhouette in the distance.
        for k,v in {'OpacityNear':1.32 if rgb else 1.48,'OpacityPowNear':0.76,'PixelDepthOffset':0.74,'HairRoughness':0.45,'RoughnessOverall':0.555,'Spec0':0.386,'Spec1':0.615,'hairRedness':0.115 if rgb else 0.21,'hairMelanin':0.76 if rgb else 0.56,'MelaninVariationFine':0.46,'WhiteAmount':0.041 if rgb else 0.27}.items():
            M.set_material_instance_scalar_parameter_value(mi,k,v)
            assert abs(M.get_material_instance_scalar_parameter_value(mi,k)-v)<0.001,k
        M.update_material_instance(mi)
        save(mi)
        hair.set_material(1,mi)
        print('Groom17C',role,hair.get_material(1))
tune17c()
