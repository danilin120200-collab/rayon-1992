"""Invoke run() after Block is loaded. Caller saves the map and compiles YardDriver17."""
from pathlib import Path
import math,json,runpy
here=Path(__file__).resolve().parent

def clips(u,E):
    body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    rig=json.loads((here.parent/'motion17'/'rig17.json').read_text('utf8'))
    mesh,skeleton=rig['mesh'],rig['skeleton']
    legs={}
    shift=json.loads((here/'hornpose.json').read_text('utf8'))
    settings=u.AnimPoseEvaluationOptions()
    settings.optional_skeletal_mesh=body
    settings.should_retarget=True
    report={}
    for name in ['HornQ']:
        path='/Game/Motion17/A17_'+name
        new=name=='HornQ'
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
        ctl.open_bracket('17Q hub contact '+name,False)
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
        print('17Q clip',name,n,len(keys),delta)
        assert delta<2.1,(name,delta)
        report[name]=[n,hz,len(keys),round(delta,4)]
    return report

def make_mesh(u,E,layers,name,h,mats):
    path='/Game/Courtyard/SM_'+name
    if E.does_asset_exist(path):
        me=E.load_asset(path)
        assert E.get_metadata_tag(me,'Vaz17Q')==h,name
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
    opt.enable_collision=False
    opt.collision_mode=u.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE
    me,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opt)
    assert me,(path,result)
    me.set_editor_property('static_materials',mats)
    E.set_metadata_tag(me,'Vaz17Q',h)
    assert E.save_loaded_asset(me,False)
    return me

def run():
    import unreal as u
    import hashlib,re
    E=u.EditorAssetLibrary
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Street/Block.Block'
    actors={a.get_actor_label():a for a in edit.get_all_level_actors()}
    geo={}
    for filename in ['caps.py','fleet.py']:
        geo.update(runpy.run_path(str(here/filename))['build']())
    built={}
    mats=actors['Dash15_502'].static_mesh_component.static_mesh.get_editor_property('static_materials')
    metal=actors['SprungShell131'].static_mesh_component.static_mesh.get_editor_property('static_materials')[2]
    print('17Q cabin materials',[str(k.get_editor_property('material_slot_name'))for k in mats])
    assert len(mats)==5
    for name,layers in geo.items():
        mm=[metal] if name.startswith('Hatch') else list(mats)[:len(layers)]
        assert len(layers)==len(mm)
        h=hashlib.sha256(repr(layers).encode('ascii')).hexdigest()
        built[name]=make_mesh(u,E,layers,name,h,mm)
    def mount(a,me):
        c=a.static_mesh_component
        a.modify();c.modify()
        c.set_static_mesh(me)
        for i,m in enumerate(me.get_editor_property('static_materials')):
            c.set_material(i,m.get_editor_property('material_interface'))
            assert c.get_material(i)
        assert c.static_mesh==me
        return c
    cap=[a for a in actors.values() if 'Cap17C' in map(str,a.tags)]
    assert len(cap)==1
    mount(cap[0],built['Hatch17Q0'])
    keep=u.AttachmentRule.KEEP_RELATIVE
    def child(label,root,me,tags,distance,loc):
        a=actors.get(label)
        if not a:
            a=edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2600),u.Rotator())
            a.set_actor_label(label)
        a.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
        c=mount(a,me)
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('generate_overlap_events',False)
        a.set_editor_property('tags',[u.Name(t)for t in tags])
        if a.get_attach_parent_actor()!=root:
            assert a.attach_to_actor(root,u.Name('None'),keep,keep,keep,False)
        a.set_actor_relative_location(u.Vector(*loc),False,True)
        a.set_actor_relative_rotation(u.Rotator(),False,True)
        c.set_cast_shadow(False)
        c.set_editor_property('ld_max_draw_distance',float(distance))
        assert a.get_attach_parent_actor()==root
        return c
    report={}
    for name,root in actors.items():
        if not re.fullmatch(r'(Penny|Seven)_\d+',name):continue
        model,ix=name.split('_')
        if 'Vehicle133' not in map(str,root.tags):continue
        cockpit=built['Cabin17Q'+model]
        child('Dash15_'+ix,root,cockpit,['CarPart133','Dashboard15'],2810,(0,0,0))
        if 'Motor15_'+ix not in actors:
            org=actors['ServiceMotor133'].static_mesh_component
            c=child('Motor15_'+ix,root,org.static_mesh,['CarPart133','EngineBay15'],1050,(0,-1.7,-20.) if model=='Penny' else (0,0,-13.6))
            for i,m in enumerate(org.get_materials()):c.set_material(i,m)
        report[name]=[cockpit.get_name(),str(root.get_actor_location()),str(root.get_actor_rotation())]
    print('17Q mounted',report)
    assert len(report)==14
    output=dict(parked=report,meshes=list(built),clips=clips(u,E))
    (here/'installed.json').write_text(json.dumps(output,indent=2)+'\n','utf8')
    return output
