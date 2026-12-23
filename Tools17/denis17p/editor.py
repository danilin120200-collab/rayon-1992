"""Install the Victor clips and local hair-card material overrides in the loaded Block level.
Calling code owns driver compilation and the final world save. Run author.py offline first.
"""
from pathlib import Path
import math,json
HERE=Path(__file__).resolve().parent
CLIPS=('CrouchP','CrouchWalkP','LowerP','LowerWalkP','WashCP','BrushCP','ThanksP','Gasp_Rest','Gasp_Relaxed','Gasp_Walk')
def clips(ue,report):
    E=ue.EditorAssetLibrary
    rig=json.loads((HERE.parent/'motion17/rig17.json').read_text('utf8'))
    mesh,skel=rig['mesh'],rig['skeleton']
    body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    opts=ue.AnimPoseEvaluationOptions()
    opts.optional_skeletal_mesh=body
    opts.should_retarget=True
    for name in CLIPS:
        frames=json.loads((HERE/('keys_'+name+'.json')).read_text('utf8'))
        n=len(frames)-1
        path='/Game/Motion17/A17_'+name
        seq=ue.find_object(None,path+'.A17_'+name)
        limited=name.startswith('Gasp_')
        if not seq:
            if E.does_asset_exist(path):seq=E.load_asset(path)
            else:
                assert not limited,name
                factory=ue.AnimSequenceFactory()
                factory.target_skeleton=sk
                factory.preview_skeletal_mesh=body
                seq=ue.AssetToolsHelpers.get_asset_tools().create_asset('A17_'+name,'/Game/Motion17',ue.AnimSequence,factory)
        assert seq and seq.get_editor_property('skeleton')==sk,name
        bones=list(frames[0])
        if limited:
            assert abs(seq.get_play_length()-n/30)<.001,(name,seq.get_play_length(),n)
            bones=[b for b in bones if b.startswith(('upperarm_','lowerarm_','hand_'))]
            assert len(bones)==6
        ctrl=seq.get_editor_property('controller')
        ctrl.open_bracket('17P '+name,False)
        try:
            if not limited:
                ctrl.remove_all_bone_tracks(False)
                ctrl.set_frame_rate(ue.FrameRate(30,1),False)
                ctrl.set_number_of_frames(ue.FrameNumber(n),False)
            for b in bones:
                if not limited:assert ctrl.add_bone_curve(b,False),b
                pos=[];rot=[];scales=[]
                for f in frames:
                    p=[f[b][i]+skel[b][i]-mesh[b][i] for i in range(3)] if b=='pelvis' else skel[b][:3]
                    q=f[b][3:7]
                    norm=math.sqrt(sum(v*v for v in q))
                    assert abs(norm-1)<.0001,(b,norm)
                    pos.append(ue.Vector(*p))
                    rot.append(ue.Quat(*(v/norm for v in q)))
                    scales.append(ue.Vector(1.,1.,1.))
                assert ctrl.set_bone_track_keys(b,pos,rot,scales,False),(name,b)
        finally:ctrl.close_bracket(False)
        if not limited:
            seq.set_editor_property('enable_root_motion',False)
            seq.set_editor_property('force_root_lock',True)
            seq.set_preview_skeletal_mesh(body)
        assert abs(seq.get_play_length()-n/30)<.001
        assert E.save_loaded_asset(seq,False)
        errors=[]
        for i in sorted({0,n//3,n//2,n-1,n}):
            pose=seq.get_anim_pose_at_frame(i,opts)
            for b in (bones if limited else ('pelvis','hand_l','hand_r','index_03_r','foot_l','foot_r')):
                q=pose.get_bone_pose(b).rotation
                values=(q.x,q.y,q.z,q.w)
                assert all(math.isfinite(v) for v in values)
                dot=abs(sum(a*v for a,v in zip(values,frames[i][b][3:7])))
                errors.append(math.degrees(2*math.acos(min(1.,dot))))
        print('17P Victor',name,n,len(bones),max(errors))
        assert max(errors)<2.1,(name,max(errors))
        report['clips'][name]=dict(path=path,keys=len(frames),changedTracks=len(bones),maxSampledErrorDeg=round(max(errors),5))

def groom(ue,world,report):
    E=ue.EditorAssetLibrary
    M=ue.MaterialEditingLibrary
    actors=ue.get_editor_subsystem(ue.EditorActorSubsystem).get_all_level_actors()
    byTag={str(t):a for a in actors for t in a.tags if str(t).startswith(('MH17.','DripC','TapWater134'))}
    for hero in (True,False):
        role='Hero' if hero else 'Neighbor'
        a=byTag['MH17.Hero' if hero else 'MH17.NPC']
        hair=next(co for co in a.get_components_by_class(ue.GroomComponent) if co.get_name()=='Hair17')
        a.modify()
        hair.modify()
        original=E.load_asset('/Game/Cast/Wardrobe17/MI_Groom'+role+'17C')
        path='/Game/Cast/Wardrobe17/MI_Groom'+role+'17P'
        mi=E.load_asset(path) if E.does_asset_exist(path) else E.duplicate_asset(original.get_path_name(),path)
        assert mi and mi!=original
        mi.modify()
        # Tighten subpixel coverage only in the distance and attenuate isolated
        # white glints. Keep the two actors' different melanin values.
        prop={'OpacityNear':1.47 if hero else 1.53,'OpacityPowNear':.71,'OpacityFar':2.18 if hero else 2.45,
              'OpacityPowFar':.54 if hero else .49,'PixelDepthOffset':.15,'HairRoughness':.59,
              'RoughnessOverall':.68,'Spec0':.235,'Spec1':.405,'hairRedness':.091 if hero else .17,
              'hairMelanin':.775 if hero else .53,'MelaninVariationFine':.32 if hero else .29,
              'WhiteAmount':.016 if hero else .106}
        values={}
        for k,v in prop.items():
            before=M.get_material_instance_scalar_parameter_value(original,k)
            if k=='OpacityFar':v=max(v,min(3.0,before))
            if k=='OpacityPowFar' and before>.1:v=min(v,before)
            M.set_material_instance_scalar_parameter_value(mi,k,v)
            actual=M.get_material_instance_scalar_parameter_value(mi,k)
            assert abs(actual-v)<.001,(role,k,actual,v)
            values[k]=[round(before,4),round(actual,4)]
        M.update_material_instance(mi)
        assert E.save_loaded_asset(mi,False)
        hair.set_material(1,mi)
        assert hair.get_material(1)==mi
        report['hair'][role]=dict(path=path,scalars=values)
        print('17P cards',role,mi.get_path_name(),values)
    for i in range(6):
        a=byTag['DripC'+str(i)]
        a.modify()
        c=a.static_mesh_component
        c.modify()
        c.set_cast_shadow(False)
        c.set_collision_profile_name('NoCollision')
        a.set_actor_hidden_in_game(True)
        a.set_actor_scale3d(ue.Vector(.0065-i*.0005,.0065-i*.0005,.011-i*.00062))
    report['spray']=dict(count=6,bursts=3,location='FACIAL_C_LipLower')
def run():
    import unreal as ue
    project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    assert project.parent.name=='lab17'
    world=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert world and world.get_path_name()=='/Game/Street/Block.Block'
    report={'clips':{},'hair':{}}
    clips(ue,report)
    groom(ue,world,report)
    (HERE/'installed17P.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print('17P Denis ready')
