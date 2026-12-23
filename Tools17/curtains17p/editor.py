"""Run once in the already-loaded game world. Does not save the world or edit collision proxies."""
from pathlib import Path
import hashlib,struct,json
here=Path(__file__).resolve().parent

def unpack(name,spec):
    buf=(here/(name+'.bin')).read_bytes()
    assert hashlib.sha256(buf).hexdigest()==spec['digest'],name
    pos=0
    for slot,n,t in spec['layers']:
        vs=list(struct.iter_unpack('<11f',buf[pos:pos+n*44]))
        pos+=n*44
        tris=list(struct.iter_unpack('<3I',buf[pos:pos+t*4]))
        pos+=t*4
        assert len(vs)==n and len(tris)*3==t and max(map(max,tris))<n
        yield vs,tris
    assert len(buf)==pos

def create(u,E,name,spec,slots):
    path='/Game/Courtyard/SM_'+name
    if E.does_asset_exist(path):
        result=E.load_asset(path)
        assert E.get_metadata_tag(result,'Curtains17P_Source')==spec['digest'],name
        return result
    assert len(slots)==len(spec['layers']),name
    dm=u.DynamicMesh()
    dm.enable_material_i_ds()
    for i,(vs,tris) in enumerate(unpack(name,spec)):
        b=u.GeometryScriptSimpleMeshBuffers()
        b.vertices=[u.Vector(v[1]*100.,v[0]*100.,v[2]*100.) for v in vs]
        b.normals=[u.Vector(v[4],v[3],v[5]) for v in vs]
        b.uv0=[u.Vector2D(v[6],v[7]) for v in vs]
        b.vertex_colors=[u.LinearColor(v[8],v[9],v[10],1.) for v in vs]
        b.triangles=[u.IntVector(*t) for t in tris]
        dm.append_buffers_to_mesh(b,i)
    opts=u.GeometryScriptCreateNewStaticMeshAssetOptions()
    opts.enable_recompute_tangents=True
    opts.enable_collision=False
    me,status=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opts)
    assert me,(path,status)
    me.set_editor_property('static_materials',slots)
    E.set_metadata_tag(me,'Curtains17P_Source',spec['digest'])
    assert E.save_loaded_asset(me,False),name
    return me

def run():
    import unreal as u
    E=u.EditorAssetLibrary
    actors=u.get_editor_subsystem(u.EditorActorSubsystem)
    world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert world.get_path_name()=='/Game/Street/Block.Block'
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    specs=json.loads((here/'assets.json').read_text('utf8'))
    status={}
    fabric=by['Split136_BlockSouth_3_0'].static_mesh_component
    assert fabric.get_material(3).get_name()=='M_RoomFold11'
    slot=fabric.static_mesh.get_editor_property('static_materials')[3]
    for name,spec in specs.items():
        if 'parents' not in spec:
            a=by[spec['label']]
            c=a.static_mesh_component
            base=c.static_mesh
            assert base.get_name() in (spec['base'],'SM_'+name)
            profile=str(c.get_collision_profile_name())
            mats=[c.get_material(i) for i in range(len(spec['layers']))]
            me=create(u,E,name,spec,base.get_editor_property('static_materials'))
            a.modify();c.modify()
            if c.static_mesh!=me:c.set_static_mesh(me)
            for i,mat in enumerate(mats):
                if c.get_material(i)!=mat:c.set_material(i,mat)
                assert c.get_material(i)==mat
            assert c.static_mesh==me and str(c.get_collision_profile_name())==profile
            status[spec['label']]=dict(mesh=me.get_path_name(),removed=spec['trimmed'],profile=profile)
            continue
        me=create(u,E,name,spec,[slot])
        for parent in spec['parents']:
            a=by[parent]
            assert a.static_mesh_component.static_mesh.get_name()==spec['source'],parent
            label='Drape17P_'+parent
            obj=by.get(label)
            if obj is None:
                obj=actors.spawn_actor_from_class(u.StaticMeshActor,a.get_actor_location(),a.get_actor_rotation())
                obj.set_actor_label(label)
            obj.modify()
            c=obj.static_mesh_component
            c.modify()
            c.set_mobility(u.ComponentMobility.MOVABLE)
            obj.set_actor_location(a.get_actor_location(),False,True)
            obj.set_actor_rotation(a.get_actor_rotation(),True)
            obj.set_actor_scale3d(a.get_actor_scale3d())
            c.set_static_mesh(me)
            c.set_material(0,fabric.get_material(3))
            c.set_collision_profile_name('NoCollision')
            c.set_editor_property('generate_overlap_events',False)
            c.set_editor_property('cast_shadow',False)
            c.set_editor_property('ld_max_draw_distance',10500.)
            c.set_mobility(u.ComponentMobility.STATIC)
            obj.set_actor_enable_collision(False)
            obj.set_actor_hidden_in_game(False)
            c.set_visibility(True,False)
            assert c.static_mesh==me and c.get_material(0)==fabric.get_material(3)
            status[label]=dict(mesh=me.get_path_name(),windows=len(spec['positions'][parent]))
    assert len(status)==21
    (here/'installed.json').write_text(json.dumps(status,indent=2),'utf8')
    print('CURTAINS17P installed',len(status)-1,'buildings',sum(q.get('windows',0) for q in status.values()),'windows')
