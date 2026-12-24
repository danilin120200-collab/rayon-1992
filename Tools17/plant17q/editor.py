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
            assert E.get_metadata_tag(me,'Plant17Q_Source')==sha,(key,sha)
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
            E.set_metadata_tag(me,'Plant17Q_Source',sha)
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
        print('PLANT17Q mesh',label,me.get_path_name())
    return report
def run():
    import unreal as ue
    project=Path(ue.Paths.convert_relative_path_to_full(ue.Paths.project_dir()))
    assert project.parent.name=='lab17'
    level=ue.get_editor_subsystem(ue.UnrealEditorSubsystem).get_editor_world()
    assert level and level.get_path_name()=='/Game/Street/Block.Block'
    E=ue.EditorAssetLibrary
    report=assets(ue,E)
    edit=ue.get_editor_subsystem(ue.EditorActorSubsystem)
    cube=E.load_asset('/Engine/BasicShapes/Cube')
    actors={a.get_actor_label():a for a in edit.get_all_level_actors()}
    assert 'CityBlock14_40' in actors and 'PlantBlock133_9' in actors
    # Continue solid collision from the masonry to the edge of the projecting sill.
    # Narrow second hull follows the projecting money tray. No full-width invisible wall.
    def add(label,x,y,w,d,h):
        pos=ue.Vector(x,y,h*.5)
        a=actors.get(label)
        if not a:
            a=edit.spawn_actor_from_class(ue.StaticMeshActor,pos,ue.Rotator(yaw=0))
            a.set_actor_label(label)
        c=a.static_mesh_component
        a.modify();c.modify()
        c.set_mobility(ue.ComponentMobility.STATIC)
        c.set_static_mesh(cube)
        c.set_editor_property('generate_overlap_events',False)
        a.set_actor_location(pos,False,True)
        a.set_actor_scale3d(ue.Vector(w/100.,d/100.,h/100.))
        c.set_collision_profile_name('BlockAll')
        c.set_cast_shadow(False)
        a.set_actor_hidden_in_game(True)
        a.set_actor_enable_collision(True)
        center,ext=a.get_actor_bounds(True)
        assert abs(center.x-x)<.25 and abs(ext.x*2-w)<.25 and str(c.get_collision_profile_name())=='BlockAll',(label,center,ext)
        report[label]=dict(position=[x,y,h*.5],size=[w,d,h],profile=str(c.get_collision_profile_name()))
        print('PLANT17Q proxy',label,center,ext)
    # The counter front in the original Cashier15 art is X=-5293.6 cm and
    # the grille is at -5319 cm. Reaching through is stopped at the projecting lip.
    add('NinaSill17Q',-5309.5,24142.,41.,244.,126.)
    add('NinaTray17Q',-5290.,24142.,21.,75.,126.)
    add('VektorLedge17Q',-3892.,-12473.,33.,235.,116.)
    (here/'installed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
    print('PLANT17Q PASS',here)
    return report
