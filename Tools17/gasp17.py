def blend_motion17():
    import unreal as ue
    folder='/Game/Motion17'
    registry=ue.AssetRegistryHelpers.get_asset_registry()
    registry.scan_paths_synchronous([folder],force_rescan=True)
    body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    name='BS_Sample17'
    bp=folder+'/'+name
    if E.does_asset_exist(bp):
        bs=E.load_asset(bp)
    else:
        f=ue.BlendSpaceFactoryNew()
        f.set_editor_property('target_skeleton',sk)
        bs=AT.create_asset(name,folder,ue.BlendSpace,f)
    assert bs and bs.get_editor_property('skeleton')==sk
    bs.set_preview_skeletal_mesh(body)
    print('BS17',bs,bs.get_editor_property('blend_parameters'))
    axes=bs.get_editor_property('blend_parameters')
    for j,key in enumerate(['Advance','SideStep']):
        ax=ue.BlendParameter()
        for k,value in [('display_name',key),('min',-2.),('max',2.),('grid_num',4),('snap_to_grid',False)]:
            ax.set_editor_property(k,value)
        axes[j]=ax
    bs.set_editor_property('blend_parameters',axes)
    bs.set_editor_property('target_weight_interpolation_speed_per_sec',7.0)
    bs.set_editor_property('target_weight_interpolation_ease_in_out',True)
    samples=[]
    for label,x,y in [('Gasp_Rest',0,0),('Gasp_Relaxed',1,0),('Gasp_Walk',1.1045,0),('Gasp_Jog',1.626866,0),('Gasp_Run',2,0),('WalkB',-1,0),('RunB',-2,0),('WalkL',0,-1),('WalkR',0,1),('RunL',0,-2),('RunR',0,2)]:
        a=E.load_asset(folder+'/A17_'+label)
        assert a and a.get_editor_property('skeleton')==sk,(label,a)
        sm=ue.BlendSample()
        sm.set_editor_property('sample_value',ue.Vector(x,y,0))
        sm.set_editor_property('animation',a)
        sm.set_editor_property('rate_scale',1.)
        samples.append(sm)
    bs.set_editor_property('sample_data',samples)
    print('grid17',bs.get_num_samples(),bs.is_runtime_data_valid_for_sample_count(),bs.get_sample_weights_at_position(ue.Vector(.5,0,0)))
    assert bs.is_runtime_data_valid_for_sample_count() and len(bs.get_sample_weights_at_position(ue.Vector(.5,0,0)))==2
    for tx in [0.,1.,1.1045,1.626866,2.]:
        print('Verify GASP',tx,bs.get_sample_weights_at_position(ue.Vector(tx,0,0)))
    assert bs.get_num_samples()==11
    save(bs)
    print('BS17 verified and saved')
blend_motion17()
