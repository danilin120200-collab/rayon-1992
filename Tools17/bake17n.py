"""Calibrate MetaHuman animation tracks and verify decoded key rotations in editor."""
def bake_n(root,log):
    import unreal as ue, json, math
    rig=json.loads((root/'motion17/rig17.json').read_text('utf8'))
    mesh,skeleton=rig['mesh'],rig['skeleton']
    db=ue.EditorAssetLibrary
    body=db.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    settings=ue.AnimPoseEvaluationOptions()
    settings.optional_skeletal_mesh=body
    settings.should_retarget=True
    report={}
    for name in ('LockerN','LeverN','GloveRoundN','GlovePartnerN','GloveRopesN','ServiceLN','ServiceRN'):
        file=(root if name in ('LockerN','LeverN') else root/'fight17n')/('keys_'+name+'.json')
        data=json.loads(file.read_text('utf8'))
        n=len(data)-1
        path='/Game/Motion17/A17_'+name
        seq=ue.find_object(None,path+'.A17_'+name)
        if seq:pass
        elif db.does_asset_exist(path):seq=db.load_asset(path)
        else:
            fac=ue.AnimSequenceFactory()
            fac.target_skeleton=sk
            fac.preview_skeletal_mesh=body
            seq=ue.AssetToolsHelpers.get_asset_tools().create_asset('A17_'+name,'/Game/Motion17',ue.AnimSequence,fac)
        assert seq and seq.get_editor_property('skeleton')==sk,name
        ctrl=seq.get_editor_property('controller')
        ctrl.open_bracket('After rain '+name,False)
        try:
            ctrl.remove_all_bone_tracks(False)
            ctrl.set_frame_rate(ue.FrameRate(30,1),False)
            ctrl.set_number_of_frames(ue.FrameNumber(n),False)
            for bone in data[0]:
                assert ctrl.add_bone_curve(bone,False),bone
                poses=[];rot=[];scales=[]
                size=.78 if name.startswith('Glove') and bone.startswith('thumb_01_') else 1.
                for frame in data:
                    q=frame[bone][3:7]
                    norm=math.sqrt(sum(v*v for v in q))
                    assert abs(norm-1)<1e-4,(bone,norm)
                    if bone=='pelvis':p=[frame[bone][i]+skeleton[bone][i]-mesh[bone][i] for i in range(3)]
                    else:p=skeleton[bone][:3]
                    poses.append(ue.Vector(*p))
                    rot.append(ue.Quat(*(v/norm for v in q)))
                    scales.append(ue.Vector(size,size,size))
                assert ctrl.set_bone_track_keys(bone,poses,rot,scales,False),bone
        finally:ctrl.close_bracket(False)
        seq.set_editor_property('enable_root_motion',False)
        seq.set_editor_property('force_root_lock',True)
        seq.set_preview_skeletal_mesh(body)
        assert abs(seq.get_play_length()-n/30)<.001
        assert db.save_loaded_asset(seq,False)
        samples={}
        for key in sorted({0,n//3,n//2,n-1,n}):
            pose=seq.get_anim_pose_at_frame(key,settings)
            err=0
            for b in ('pelvis','hand_l','hand_r','index_03_r','foot_l','foot_r'):
                q=pose.get_bone_pose(b).rotation
                val=(q.x,q.y,q.z,q.w)
                assert all(math.isfinite(a) for a in val)
                d=abs(sum(a*v for a,v in zip(val,data[key][b][3:7])))
                err=max(err,math.degrees(2*math.acos(min(1.,d))))
            samples[key]=round(err,4)
        log('Clip',name,n,samples)
        assert max(samples.values())<2.1,(name,samples)
        report[name]=dict(asset=path,rate=30,frames=n,seconds=round(seq.get_play_length(),5),rotationDeltaMaxDeg=samples)
    (root/'baked17n.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
bake_n(scratch,print)
