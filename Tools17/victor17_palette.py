"""Only create new garment material instances in the lab17 staging project."""
def victor17_palette():
    from pathlib import Path
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    base='/Game/MetaHumans/VictorEpic132/Clothing/MI_WI_DefaultGarment_M_DG_bodyShapeA_'
    target='/Game/Cast/Wardrobe17'
    lib=u.MaterialEditingLibrary
    tools=u.AssetToolsHelpers.get_asset_tools()
    if not E.does_directory_exist(target): E.make_directory(target)
    result={'Hero':{},'NPC':{}}
    # Linear colours. Keep the existing knit normal, ambient occlusion, weave,
    # wrinkle, stitching, and neutral material specular response on both pieces.
    for role,kind,rgb in [
        ('Hero','Shirt',(.029,.049,.090)), ('Hero','Short',(.016,.023,.036)),
        ('NPC','Shirt',(.134,.150,.080)), ('NPC','Short',(.064,.074,.072))]:
        parent=E.load_asset(base+kind)
        assert parent,kind
        name='MI_17_'+role+'_'+kind
        path=target+'/'+name
        mi=E.load_asset(path) if E.does_asset_exist(path) else tools.create_asset(name,target,u.MaterialInstanceConstant,u.MaterialInstanceConstantFactoryNew())
        assert mi and mi.get_path_name().startswith(target+'/')
        lib.set_material_instance_parent(mi,parent)
        available=list(map(str,lib.get_vector_parameter_names(parent)))
        params=[n for n in available if n.lower() in ('diffuse_color_1','diffuse_color_2','b_diffuse_color_1','c_color')]
        if not params:
            print('Victor17 color params',available)
            raise RuntimeError('No base knit diffuse_color parameter on '+kind)
        for key in params:
            gain={'diffuse_color_1':1.,'diffuse_color_2':1.26,'b_diffuse_color_1':.67,'c_color':.88}[key.lower()]
            ok=lib.set_material_instance_vector_parameter_value(mi,key,u.LinearColor(*(v*gain for v in rgb),1.0))
            assert ok is not False,(name,key,ok)
        lib.update_material_instance(mi)
        save(mi)
        col=lib.get_material_instance_vector_parameter_value(mi,'diffuse_color_1')
        assert max(abs(getattr(col,axis)-v) for axis,v in zip('rgb',rgb))<.001,(rgb,col)
        result[role][kind]=mi
        print('Victor17 knit',name,col)
    return result
victor17_mats=victor17_palette()
