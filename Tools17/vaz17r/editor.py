"""Invoke run() after Block is loaded. Caller saves the map and compiles YardDriver17."""
from pathlib import Path
import math,json
here=Path(__file__).resolve().parent

def clips(u,E):
    body=E.load_asset('/Game/MetaHumans/VictorEpic132/Body/SKM_VictorEpic132_BodyMesh')
    sk=body.get_editor_property('skeleton')
    rig=json.loads((here.parent/'motion17'/'rig17.json').read_text('utf8'))
    mesh,skeleton=rig['mesh'],rig['skeleton']
    settings=u.AnimPoseEvaluationOptions()
    settings.optional_skeletal_mesh=body
    settings.should_retarget=True
    report={}
    for name in ('DriverR','RadioR','ShiftR','HornR','BoardLeftR','BoardRightR'):
        shift=json.loads((here/(name+'.json')).read_text('utf8'))
        path='/Game/Motion17/A17_'+name
        if E.does_asset_exist(path):
            seq=E.load_asset(path)
        else:
            factory=u.AnimSequenceFactory()
            factory.target_skeleton=sk
            factory.preview_skeletal_mesh=body
            seq=u.AssetToolsHelpers.get_asset_tools().create_asset('A17_'+name,'/Game/Motion17',u.AnimSequence,factory)
        assert seq and seq.get_editor_property('skeleton')==sk,name
        n=len(shift)-1
        hz=60 if name.startswith('Board') else 30
        keys={b:[f[b][3:7] for f in shift] for b in shift[0]}
        ctl=seq.get_editor_property('controller')
        ctl.open_bracket('17R driver '+name,False)
        try:
            ctl.remove_all_bone_tracks(False)
            ctl.set_frame_rate(u.FrameRate(hz,1),False)
            ctl.set_number_of_frames(u.FrameNumber(n),False)
            for b,rot in keys.items():
                assert ctl.add_bone_curve(b,False),b
                pos=[u.Vector(*skeleton[b][:3]) for _ in rot]
                if b=='pelvis':
                    pos=[u.Vector(*[f[b][k]+skeleton[b][k]-mesh[b][k]for k in range(3)])for f in shift]
                assert ctl.set_bone_track_keys(b,pos,[u.Quat(*q)for q in rot],[u.Vector(1,1,1)for q in rot],False),(name,b)
        finally:ctl.close_bracket(False)
        seq.set_editor_property('enable_root_motion',False)
        seq.set_editor_property('force_root_lock',True)
        seq.set_preview_skeletal_mesh(body)
        assert abs(seq.get_play_length()-n/hz)<.001
        assert E.save_loaded_asset(seq,False),name
        delta=0.
        for i in sorted({0,n//3,n//2,n-1,n}):
            pose=seq.get_anim_pose_at_frame(i,settings)
            for b,rot in keys.items():
                if b not in ('hand_l','hand_r','index_03_r','foot_l','foot_r','pelvis'):continue
                q=pose.get_bone_pose(b).rotation
                val=abs(sum(x*y for x,y in zip((q.x,q.y,q.z,q.w),rot[i])))
                assert math.isfinite(val)
                delta=max(delta,math.degrees(2*math.acos(min(1.,val))))
        print('17R clip',name,n,len(keys),delta)
        assert delta<2.1,(name,delta)
        report[name]=[n,hz,len(keys),round(delta,4)]
    return report


def nail_material(u,E):
    key='/Game/Surface/M_Nail17R'
    if E.does_asset_exist(key):return E.load_asset(key)
    mat=u.AssetToolsHelpers.get_asset_tools().create_asset('M_Nail17R','/Game/Surface',u.Material,u.MaterialFactoryNew())
    assert mat
    mat.set_editor_property("two_sided",True)
    lib=u.MaterialEditingLibrary
    col=lib.create_material_expression(mat,u.MaterialExpressionVertexColor,-350,0)
    gloss=lib.create_material_expression(mat,u.MaterialExpressionConstant,-350,145)
    gloss.set_editor_property('r',.465)
    assert lib.connect_material_property(col,'',u.MaterialProperty.MP_BASE_COLOR)
    assert lib.connect_material_property(gloss,'',u.MaterialProperty.MP_ROUGHNESS)
    # Shader compilation is performed by the Windows cook.
    assert E.save_loaded_asset(mat,False)
    return mat

def nail_mesh(u,E,material,label,vertices,triangles):
    key='/Game/Courtyard/SM_'+label
    if E.does_asset_exist(key):return E.load_asset(key)
    dm=u.DynamicMesh()
    dm.enable_material_i_ds()
    buf=u.GeometryScriptSimpleMeshBuffers()
    buf.vertices=[u.Vector(*v[:3]) for v in vertices]
    buf.normals=[u.Vector(*v[3:6]) for v in vertices]
    buf.uv0=[u.Vector2D(*v[6:8])for v in vertices]
    buf.vertex_colors=[u.LinearColor(*v[8:11],1.)for v in vertices]
    buf.triangles=[u.IntVector(*v)for v in triangles]
    dm.append_buffers_to_mesh(buf,0)
    opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opt.enable_recompute_tangents=True
    opt.enable_collision=False
    me,result=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,key,opt)
    assert me,(key,result)
    sm=u.StaticMaterial()
    sm.set_editor_property('material_interface',material)
    sm.set_editor_property('material_slot_name',u.Name('Keratin'))
    me.set_editor_property('static_materials',[sm])
    assert E.save_loaded_asset(me,False)
    return me

def run():
    import unreal as u
    E=u.EditorAssetLibrary
    edit=u.get_editor_subsystem(u.EditorActorSubsystem)
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Street/Block.Block'
    report=clips(u,E)
    actors={a.get_actor_label():a for a in edit.get_all_level_actors()}
    material=nail_material(u,E)
    assert material and E.save_loaded_asset(material,False)
    data=json.loads((here/'nails.json').read_text('utf8'))
    assert len(data)==10
    for socket,(verts,tris) in data.items():
        name='Nail17R_'+socket
        me=nail_mesh(u,E,material,name,verts,tris)
        actor=actors.get(name)
        if not actor:
            actor=edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2600),u.Rotator())
            actor.set_actor_label(name)
        actor.modify()
        c=actor.static_mesh_component
        c.modify()
        c.set_mobility(u.ComponentMobility.MOVABLE)
        c.set_static_mesh(me)
        c.set_material(0,material)
        c.set_cast_shadow(False)
        c.set_collision_profile_name('NoCollision')
        c.set_editor_property('generate_overlap_events',False)
        c.set_editor_property('ld_max_draw_distance',420.)
        actor.set_editor_property('tags',[u.Name(name)])
        assert c.static_mesh==me and c.get_material(0)==material,name
    report['nails']=len(data)
    (here/'installed.json').write_text(json.dumps(report,indent=2),'utf8')
    return report
