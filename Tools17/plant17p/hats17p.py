"""Verify exported headwear winding and replace only the 5 existing Block cap meshes."""
import json,runpy
from pathlib import Path
here=Path(__file__).resolve().parent
readmesh=runpy.run_path(str(here/'editor.py'))['readmesh']

def verify():
    assets=json.loads((here/'assets.json').read_text('utf8'))
    hats={}
    for key,info in assets.items():
        if not key.startswith('Cap'):continue
        layers=list(readmesh(key,info))
        assert len(layers)==2
        count=0
        for verts,tri in layers:
            for a,b,c in tri:
                # In the intermediate axes the face normal must agree with the
                # shading normal. The importer will perform its standard XY swap.
                v=verts[a];w=verts[b];q=verts[c]
                dx,dy,dz=[w[i]-v[i] for i in (0,1,2)]
                ex,ey,ez=[q[i]-v[i] for i in (0,1,2)]
                normal=dy*ez-dz*ey,dz*ex-dx*ez,dx*ey-dy*ex
                dot=sum(normal[i]*(v[i+3]+w[i+3]+q[i+3]) for i in (0,1,2))
                assert dot>0,(key,a,b,c,dot)
                count+=1
        cloth=layers[0][0]
        assert .19<max(v[1] for v in cloth)<.215
        assert .19<max(v[2] for v in cloth)-min(v[2] for v in cloth)<.22
        print('Cap outward faces',key,count)
        hats[key]=info,layers
    assert len(hats)==5
    return hats

def run():
    import unreal as u
    hats=verify()
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()=='Block'
    by={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    E=u.EditorAssetLibrary
    path=here/'installed.json'
    report=json.loads(path.read_text('utf8'))
    for key,(info,layers) in hats.items():
        label=info['label']
        c=by[label].static_mesh_component
        mesh=c.static_mesh
        assert mesh.get_path_name()==report[label]['mesh']=='/Game/Courtyard/SM_'+key+'.SM_'+key
        sha=E.get_metadata_tag(mesh,'Plant17P_Source')
        assert sha in (report[label]['input'],info['digest']),sha
        def state():
            return (str(c.get_collision_profile_name()), str(c.get_collision_enabled()),
                    [c.get_material(i).get_name() for i in range(len(layers))],
                    [m.get_editor_property('material_interface').get_path_name()
                     for m in mesh.get_editor_property('static_materials')])
        start=state()
        assert start[0]=='NoCollision' and len(start[3])==len(layers)
        assert report[label]['slots']==start[2]
        if sha!=info['digest']:
            dm=u.DynamicMesh()
            dm.enable_material_i_ds()
            for i,(verts,tri) in enumerate(layers):
                buf=u.GeometryScriptSimpleMeshBuffers()
                buf.vertices=[u.Vector(v[1]*100,v[0]*100,v[2]*100) for v in verts]
                buf.normals=[u.Vector(v[4],v[3],v[5]) for v in verts]
                buf.uv0=[u.Vector2D(v[6],v[7]) for v in verts]
                buf.vertex_colors=[u.LinearColor(v[8],v[9],v[10],1) for v in verts]
                buf.triangles=[u.IntVector(*v) for v in tri]
                dm.append_buffers_to_mesh(buf,i)
            opt=u.GeometryScriptCopyMeshToAssetOptions()
            opt.enable_recompute_tangents=True
            opt.replace_materials=False
            opt.clean_assigned_materials=False
            mesh.modify()
            _,outcome=u.GeometryScript_AssetUtils.copy_mesh_to_static_mesh(
                dm,mesh,opt,u.GeometryScriptMeshWriteLOD(),False)
            assert 'SUCCESS' in str(outcome).upper(),outcome
            assert state()==start and c.static_mesh==mesh,(start,state())
            E.set_metadata_tag(mesh,'Plant17P_Source',info['digest'])
            assert E.save_loaded_asset(mesh,False)
        assert E.get_metadata_tag(mesh,'Plant17P_Source')==info['digest']
        assert state()==start
        report[label].update(input=info['digest'])
        print('17P cap PASS',mesh.get_path_name(),start[0],info['digest'])
    path.write_text(json.dumps(report,indent=2)+'\n','utf8')

if __name__=='__main__':
    import sys
    if 'unreal' in sys.modules:run()
    else:verify()
