"""Paired face and body animations. Bake the common spine in local coordinates and drive the shipped RigLogic postprocessor with expression curves."""
def facial17C():
    import math
    face=E.load_asset('/Game/MetaHumans/VictorEpic132/Face/SKM_VictorEpic132_FaceMesh')
    body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    prefix='/Game/Motion17/'
    lib=u.AnimationLibrary
    supported=set(map(str,face.skeleton.get_curve_meta_data_names()))
    def ease(t,a,b):
        x=min(1.,max(0.,(t-a)/(b-a)))
        return x*x*(3-2*x)
    def expression(t):
        # Cupped hands approach cheeks. Blink ahead of water contact.
        blink=max(ease(t,.59,.79)-ease(t,1.39,1.63), ease(t,2.95,3.04)-ease(t,3.08,3.21))
        active=ease(t,1.93,2.21)-ease(t,3.76,4.03)
        lip=active*(.84+.07*math.sin(11.9*t)+.06*math.sin(26.72*t))
        focus=(ease(t,.1,.33)-ease(t,1.94,2.29)) + (ease(t,3.80,4.02)-ease(t,4.30,4.62))
        vals={'jawOpen':lip*.219}
        for side,asym in [('L',1),('R',.958)]:
            vals.update({'eyeBlink'+side:blink,'eyeLidPress'+side:blink*.22,
                'eyeLookDown'+side:focus*.31*asym,
                'mouthUpperLipRaise'+side:lip*.198*asym,
                'mouthLowerLipDepress'+side:lip*.24*asym,
                'eyeCheekRaise'+side:blink*.12*asym})
        return vals
    for base,duration,t0 in [('WashC',54,0),('BrushC',86,1.8)]:
        srcanim=E.load_asset(prefix+'A17_'+base)
        assert srcanim and abs(srcanim.get_play_length()-duration/30)<.001,base
        opts=u.AnimPoseEvaluationOptions()
        opts.optional_skeletal_mesh=body
        opts.should_retarget=False
        frames=[srcanim.get_anim_pose_at_frame(i,opts) for i in range(duration+1)]
        key='A17_Face'+base
        fac=u.AnimSequenceFactory()
        fac.target_skeleton=face.skeleton
        fac.preview_skeletal_mesh=face
        a=E.load_asset(prefix+key) if E.does_asset_exist(prefix+key) else AT.create_asset(key,prefix[:-1],u.AnimSequence,fac)
        assert a and a.get_editor_property('skeleton')==face.skeleton
        lib.remove_all_curve_data(a)
        c=a.get_editor_property('controller')
        c.open_bracket('Face and body contact pass',False)
        try:
            c.remove_all_bone_tracks(False)
            c.set_frame_rate(u.FrameRate(30,1),False)
            c.set_number_of_frames(u.FrameNumber(duration),False)
            for k in ('root','pelvis','spine_01','spine_02','spine_03','spine_04','spine_05','neck_01','neck_02','head','clavicle_l','clavicle_r','upperarm_l','upperarm_r'):
                keys=[p.get_bone_pose(k) for p in frames]
                assert c.add_bone_curve(k,False)
                assert c.set_bone_track_keys(k,[q.translation for q in keys],[q.rotation for q in keys],[u.Vector(1,1,1)]*len(keys),False)
        finally:c.close_bracket(False)
        times=[i/30 for i in range(len(frames))]
        vals=[expression(t+t0) for t in times]
        for k in vals[0]:
            path='CTRL_expressions_'+k
            assert path in supported,path
            lib.add_curve(a,path)
            lib.add_float_curve_keys(a,path,times,[v[k] for v in vals])
        a.set_editor_property('enable_root_motion',False)
        a.set_editor_property('force_root_lock',True)
        a.set_preview_skeletal_mesh(face)
        save(a)
        print('Face17C',key,len(times),len(vals[0]),max(v['jawOpen'] for v in vals),frames[0].get_bone_pose('pelvis').translation)
facial17C()
