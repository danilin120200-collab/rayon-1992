"""One editor pass with Street/Block already loaded. No map save here."""
import hashlib,struct,json
from pathlib import Path
here=Path(__file__).resolve().parent
def readmesh(name,info):
    path=here/(name+'.bin')
    assert hashlib.sha256(path.read_bytes()).hexdigest()==info['digest']
    with path.open('rb') as f:
        for slot,n,nt in info['layers']:
            verts=list(struct.iter_unpack('<11f',f.read(44*n)))
            tri=list(struct.iter_unpack('<3I',f.read(4*nt)))
            assert len(verts)==n and len(tri)*3==nt and max(max(t) for t in tri)<n
            yield verts,tri
        assert not f.read(1)
def assets(u,E):
    by={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    report={}
    for key,info in json.loads((here/'assets.json').read_text('utf8')).items():
        label,sha=info['label'],info['digest']
        actor=by[label]
        c=actor.static_mesh_component
        orig=c.static_mesh
        assert orig.get_name() in (info['base'],'SM_'+key),(label,orig.get_name())
        mats=[c.get_material(i) for i in range(len(info['layers']))]
        assert all(mats) and len(mats)==len(orig.get_editor_property('static_materials')),(label,len(mats))
        profile=str(c.get_collision_profile_name())
        path='/Game/Courtyard/SM_'+key
        if E.does_asset_exist(path):
            me=E.load_asset(path)
            assert E.get_metadata_tag(me,'Plant17P_Source')==sha,(key,sha)
        else:
            dm=u.DynamicMesh()
            dm.enable_material_i_ds()
            for index,(verts,tri) in enumerate(readmesh(key,info)):
                buf=u.GeometryScriptSimpleMeshBuffers()
                buf.vertices=[u.Vector(v[1]*100,v[0]*100,v[2]*100) for v in verts]
                buf.normals=[u.Vector(v[4],v[3],v[5]) for v in verts]
                buf.uv0=[u.Vector2D(v[6],v[7]) for v in verts]
                buf.vertex_colors=[u.LinearColor(v[8],v[9],v[10],1) for v in verts]
                buf.triangles=[u.IntVector(*v) for v in tri]
                dm.append_buffers_to_mesh(buf,index)
            opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
            opt.enable_recompute_tangents=True
            opt.enable_collision=False
            me,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opt)
            assert me,(path,result)
            me.set_editor_property('static_materials',orig.get_editor_property('static_materials'))
            E.set_metadata_tag(me,'Plant17P_Source',sha)
            assert E.save_loaded_asset(me,False),path
        if c.static_mesh!=me:
            actor.modify()
            c.modify()
            c.set_static_mesh(me)
        assert c.static_mesh==me and str(c.get_collision_profile_name())==profile
        for index,mat in enumerate(mats):
            if c.get_material(index)!=mat:c.set_material(index,mat)
            assert c.get_material(index)==mat
        report[label]={'mesh':me.get_path_name(),'input':sha,'collision':profile,'slots':[m.get_name() for m in mats]}
        print('PLANT17P mesh',label,me.get_path_name())
    (here/'installed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
def sound(u,E):
    name='VectorMill17P'
    path='/Game/Sound/'+name
    if not E.does_asset_exist(path):
        wav=here/(name+'.wav')
        assert wav.is_file()
        task=u.AssetImportTask()
        for k,v in dict(filename=str(wav),destination_path='/Game/Sound',destination_name=name,
                        automated=True,save=False,replace_existing=False,factory=u.SoundFactory()).items():
            task.set_editor_property(k,v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.imported_object_paths
    sound=E.load_asset(path)
    assert sound and isinstance(sound,u.SoundWave)
    sound.modify()
    if hasattr(u,'SoundAssetCompressionType') and hasattr(u.SoundAssetCompressionType,'PCM') and hasattr(sound,'set_sound_asset_compression_type'):
        sound.set_sound_asset_compression_type(u.SoundAssetCompressionType.PCM)
    sound.set_editor_property('looping',True)
    assert sound.get_editor_property('looping') and E.save_loaded_asset(sound,False)
    print('PLANT17P sound',sound.get_path_name())
def run():
    import unreal as ue
    project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    assert project.parent.name=='lab17'
    level=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert level and level.get_path_name()=='/Game/Street/Block.Block'
    assets(ue,ue.EditorAssetLibrary)
    sound(ue,ue.EditorAssetLibrary)
    bake_p(here,print)
    print('PLANT17P PASS',here)
def bake_p(root,log):
    import unreal as ue, json, math
    rig=json.loads((root.parent/'motion17/rig17.json').read_text('utf8'))
    mesh,skeleton=rig['mesh'],rig['skeleton']
    db=ue.EditorAssetLibrary
    body=db.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    settings=ue.AnimPoseEvaluationOptions()
    settings.optional_skeletal_mesh=body
    settings.should_retarget=True
    report={}
    for name in ('SergeyP','AndreyP','YuraP','GrigoryP'):
        file=root/('keys_'+name+'.json')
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
                size=1.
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
    (root/'baked.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
