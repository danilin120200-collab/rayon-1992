"""Run once inside the editor with Block loaded. Caller saves the level."""
def install_cabin17n():
    from pathlib import Path
    import json
    here=Path(scratch)/'cab17n'
    scope={'__file__':str(here/'geometry.py'),'__name__':'cab17n'}
    for part in ('geometry.py','author.py'):
        code=(here/part).read_text('utf-8-sig').replace('from geometry import *','')
        exec(compile(code,part,'exec'),scope)
    specs=scope['make']()
    actors17n={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    task=[]
    for label,key in [('SprungShell131','Shell17N'),('UnderDash14','Column17N')]:
        src17,digest,layers=specs[key]
        actor=actors17n[label]
        c=actor.static_mesh_component
        orig=c.static_mesh
        assert orig.get_name() in ('SM_'+src17,'SM_'+key),(label,orig.get_name())
        mats17=[c.get_material(i) for i in range(len(layers))]
        assert all(mats17) and len(layers)==len(orig.get_editor_property('static_materials')),label
        path='/Game/Courtyard/SM_'+key
        if E.does_asset_exist(path):
            me=E.load_asset(path)
            assert E.get_metadata_tag(me,'Cabin17N_Source')==digest,path
        else:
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
            me.set_editor_property('static_materials',orig.get_editor_property('static_materials'))
            E.set_metadata_tag(me,'Cabin17N_Source',digest)
            assert E.save_loaded_asset(me,False),path
        task.append((actor,c,me,mats17,str(c.get_collision_profile_name()),digest))
    report={}
    for actor,c,me,material_list,profile,digest in task:
        if c.static_mesh!=me:
            actor.modify()
            c.modify()
            c.set_static_mesh(me)
        assert c.static_mesh==me and str(c.get_collision_profile_name())==profile
        for index,mat in enumerate(material_list):
            if c.get_material(index)!=mat:c.set_material(index,mat)
            assert c.get_material(index)==mat
        report[actor.get_actor_label()]={'mesh':me.get_path_name(),'input':digest,'collision':profile,'slots':[m.get_name() for m in material_list]}
    (here/'installed.json').write_text(json.dumps(report,indent=2),'utf8')
    print('CAB17N PASS',report)
install_cabin17n()
