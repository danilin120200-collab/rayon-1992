"""Invoke run() after Block is loaded. Caller saves the map and compiles YardDriver17."""
from pathlib import Path
import math,json,runpy
here=Path(__file__).resolve().parent

def clips(u,E):
    body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    rig=json.loads((here.parent/'motion17'/'rig17.json').read_text('utf8'))
    mesh,skeleton=rig['mesh'],rig['skeleton']
    legs=json.loads((here/'legs.json').read_text('utf8'))
    shift=json.loads((here/'shift.json').read_text('utf8'))
    settings=u.AnimPoseEvaluationOptions()
    settings.optional_skeletal_mesh=body
    settings.should_retarget=True
    report={}
    for name in ['DriverC','RadioC','BoardC','BoardRC','ShiftP']:
        path='/Game/Motion17/A17_'+name
        new=name=='ShiftP'
        if E.does_asset_exist(path):
            seq=E.load_asset(path)
        else:
            assert new,name
            factory=u.AnimSequenceFactory()
            factory.target_skeleton=sk
            factory.preview_skeletal_mesh=body
            seq=u.AssetToolsHelpers.get_asset_tools().create_asset('A17_'+name,'/Game/Motion17',u.AnimSequence,factory)
        assert seq and seq.get_editor_property('skeleton')==sk,name
        n=len(shift)-1 if new else len(legs[name]['foot_l'])-1
        hz=60 if name.startswith('Board') else 30
        if not new:assert abs(seq.get_play_length()-n/hz)<.001
        keys={b:[f[b][3:7] for f in shift] for b in shift[0]} if new else legs[name]
        ctl=seq.get_editor_property('controller')
        ctl.open_bracket('17P pedal and gear fit '+name,False)
        try:
            if new:
                ctl.remove_all_bone_tracks(False)
                ctl.set_frame_rate(u.FrameRate(hz,1),False)
                ctl.set_number_of_frames(u.FrameNumber(n),False)
            for b,rot in keys.items():
                if new:assert ctl.add_bone_curve(b,False),b
                pos=[u.Vector(*skeleton[b][:3]) for _ in rot]
                if b=='pelvis':
                    pos=[u.Vector(*[f[b][k]+skeleton[b][k]-mesh[b][k]for k in range(3)])for f in shift]
                assert ctl.set_bone_track_keys(b,pos,[u.Quat(*q)for q in rot],[u.Vector(1,1,1)for q in rot],False),(name,b)
        finally:ctl.close_bracket(False)
        if new:
            seq.set_editor_property('enable_root_motion',False)
            seq.set_editor_property('force_root_lock',True)
            seq.set_preview_skeletal_mesh(body)
        assert abs(seq.get_play_length()-n/hz)<.001
        assert E.save_loaded_asset(seq,False),name
        delta=0.
        for i in sorted({0,n//3,n//2,n-1,n}):
            pose=seq.get_anim_pose_at_frame(i,settings)
            for b,rot in keys.items():
                if new and b not in ('hand_l','hand_r','index_03_r','foot_l','foot_r','pelvis'):continue
                q=pose.get_bone_pose(b).rotation
                val=abs(sum(x*y for x,y in zip((q.x,q.y,q.z,q.w),rot[i])))
                assert math.isfinite(val)
                delta=max(delta,math.degrees(2*math.acos(min(1.,val))))
        print('17P clip',name,n,len(keys),delta)
        assert delta<2.1,(name,delta)
        report[name]=[n,hz,len(keys),round(delta,4)]
    return report

def make_mesh(u,E,layers,name,h,mats):
    path='/Game/Courtyard/SM_'+name
    if E.does_asset_exist(path):
        me=E.load_asset(path)
        assert E.get_metadata_tag(me,'Vaz17P')==h,name
        return me
    dm=u.DynamicMesh()
    dm.enable_material_i_ds()
    for index,(slot,verts,tri) in enumerate(layers):
        buf=u.GeometryScriptSimpleMeshBuffers()
        buf.vertices=[u.Vector(v[1]*100,v[0]*100,v[2]*100) for v in verts]
        buf.normals=[u.Vector(v[4],v[3],v[5]) for v in verts]
        buf.uv0=[u.Vector2D(v[6],v[7]) for v in verts]
        buf.vertex_colors=[u.LinearColor(v[8],v[9],v[10],1) for v in verts]
        buf.triangles=[u.IntVector(*v) for v in tri]
        dm.append_buffers_to_mesh(buf,index)
    opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opt.enable_recompute_tangents=True
    opt.enable_collision=True
    opt.collision_mode=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    me,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opt)
    assert me,(path,result)
    me.set_editor_property('static_materials',mats)
    E.set_metadata_tag(me,'Vaz17P',h)
    assert E.save_loaded_asset(me,False)
    return me

def car(u,E,edit,actors):
    geo=runpy.run_path(str(here/'geometry17p.py'))['generate']()
    shell=actors['SprungShell131']
    for label,mesh,original in [('SprungShell131','Shell17P','SM_Shell17N'),('FlankL_11','FlankL17P','SM_Press134FlankL11')]:
        h,layers=geo[mesh]
        a=actors[label]
        c=a.static_mesh_component
        orig=c.static_mesh
        assert orig.get_name() in (original,'SM_'+mesh),orig.get_name()
        mats=orig.get_editor_property('static_materials')
        assert len(layers)==len(mats)
        overrides=list(c.get_materials())
        me=make_mesh(u,E,layers,mesh,h,mats)
        if c.static_mesh!=me:
            a.modify();c.modify();c.set_static_mesh(me)
        assert c.static_mesh==me
        for i,m in enumerate(overrides):
            if c.get_material(i)!=m:c.set_material(i,m)
    key='Gear17P'
    h,layers=geo[key]
    sc=shell.static_mesh_component
    knob=make_mesh(u,E,layers,key,h,[sc.static_mesh.get_editor_property('static_materials')[2]])
    a=actors.get(key)
    if a is None:
        a=edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2600),u.Rotator())
        a.set_actor_label(key)
    a.modify()
    a.set_editor_property('tags',[u.Name(key)])
    a.set_actor_enable_collision(False)
    c=a.static_mesh_component
    c.modify()
    c.set_mobility(u.ComponentMobility.MOVABLE)
    c.set_static_mesh(knob)
    c.set_material(0,sc.get_material(2))
    c.set_collision_profile_name('NoCollision')
    k=u.AttachmentRule.KEEP_RELATIVE
    if a.get_attach_parent_actor()!=shell:
        assert a.attach_to_actor(shell,u.Name('None'),k,k,k,False)
    a.set_actor_relative_location(u.Vector(-34.75,0,60.5),False,True)
    a.set_actor_relative_rotation(u.Rotator(),False,True)
    a.set_actor_hidden_in_game(False)
    assert a.get_attach_parent_actor()==shell and c.static_mesh==knob
    return {k:v[0]for k,v in geo.items()}

def decks(u,actors):
    # Explicit reviewed list of entrance foundations and fuel island.
    # No broad cut to buildings, steps indoors, pump columns, benches or ramps.
    names=['CityBlock14_37']
    names += ['Collision_'+str(i) for i in (6,7,8,10,11,12,14,15,16,18,19,20,223,224,225,227,228,229,231,232,233)]
    names += ['PlantBlock133_'+str(i) for i in (51,52,53,55,56,57,59,60,61)]
    names += ['CityHull15_'+str(i) for i in (6,98,101,104,107,110,113,116)]
    cc=u.CollisionChannel
    # CollisionResponse struct and enum share their reflected short name in 5.9.
    sample=actors[names[0]].static_mesh_component.get_collision_response_to_channel(cc.ECC_PAWN)
    resp=type(sample)
    def response(key):
        for name in (key,'ECR_'+key):
            if hasattr(resp,name):return getattr(resp,name)
        for a in ('SprungShell131','UnderDash14','Saloon_121',names[0]):
            c=actors[a].static_mesh_component
            for channel in (cc.ECC_PAWN,cc.ECC_CAMERA,cc.ECC_VISIBILITY,cc.ECC_VEHICLE):
                val=c.get_collision_response_to_channel(channel)
                if key in str(val).upper():return val
        raise ValueError((key,repr(sample),dir(resp)))
    ignore=response('IGNORE')
    block=response('BLOCK')
    vehicle=actors['Saloon_121'].static_mesh_component.get_collision_object_type()
    print('17P vehicle collision',vehicle)
    if vehicle==cc.ECC_PAWN:
        comp=actors['Saloon_121'].static_mesh_component
        comp.modify()
        comp.set_collision_object_type(cc.ECC_VEHICLE)
        vehicle=comp.get_collision_object_type()
    assert vehicle!=cc.ECC_PAWN
    for name in names:
        a=actors[name]
        c=a.static_mesh_component
        p,b,_=u.SystemLibrary.get_component_bounds(c)
        assert 12.5<=p.z+b.z<=19.6 and c.static_mesh.get_name()=='Cube',name
        a.modify();c.modify()
        tags=list(a.tags)
        if 'TyreDeck17P' not in map(str,tags):a.set_editor_property('tags',tags+[u.Name('TyreDeck17P')])
        walking=c.get_collision_response_to_channel(cc.ECC_PAWN)
        c.set_collision_response_to_channel(vehicle,ignore)
        c.set_collision_response_to_channel(cc.ECC_VISIBILITY,ignore)
        c.set_collision_response_to_channel(cc.ECC_CAMERA,block)
        assert c.get_collision_response_to_channel(cc.ECC_PAWN)==walking
        assert c.get_collision_response_to_channel(vehicle)==ignore
    return dict(count=len(names),channel=str(vehicle),actors=names)

def run():
    import unreal as u
    E=u.EditorAssetLibrary
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block'
    actors={a.get_actor_label():a for a in edit.get_all_level_actors()}
    report=dict(colliders=decks(u,actors),meshes=car(u,E,edit,actors),clips=clips(u,E))
    (here/'installed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print('17P car installed',report)
