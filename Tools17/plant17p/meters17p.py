"""Rebuild only SM_Meters17P in the already-open Block level.

Run art.py --meters-only first under Blender's Python. This pass never modifies
the Block map, its separate collision proxies or any other asset.
"""
import json, runpy
from pathlib import Path

here=Path(__file__).resolve().parent
old_digest='d44d01cc40667d7b2714fae51e0f4521464a9abb9c8e721b305bdc6c0d5cfa48'
key='Meters17P'
def verify():
    info=json.loads((here/'assets.json').read_text('utf8'))[key]
    layers=list(runpy.run_path(str(here/'editor.py'))['readmesh'](key,info))
    assert len(layers)==6 and info['label']=='Forecourt15'
    assert len(info['sales'])==4 and len({s['kopecks_per_litre'] for s in info['sales']})==2
    for s in info['sales']:
        assert s['kopecks_per_litre']*s['centilitres']==s['kopecks']*100
    # Six complete pairs of printed price/grade signs would be a regression.
    # Exactly two canopy plaques and eight cropped legends remain in the atlas.
    slots={name:layers[i][0] for i,(name,_,_) in enumerate(info['layers'])}
    signs=slots['PorcelainSigns15']
    assert len(signs)==40 and not any(.8<v[2]<.95 for v in signs)
    for s in info['sales']:
        x=s['x']; sig=s['face']
        def face(v):
            return abs(v[0]-x)<.27 and (v[1]+46)*sig>.24
        legends=[v for v in signs if face(v)]
        assert len(legends)==8 and all(abs(v[2]-round(v[2],4))<.00005 for v in legends)
        assert all(any(abs(v[2]-z)<.00001 for z in (1.397,1.4395,1.606,1.6485)) for v in legends)
        tags=[v for v in slots['Iron'] if face(v) and .8<v[2]<.95 and .2454<(v[1]+46)*sig<.2491]
        assert len(tags)>150 and all(v[4]*sig>.99 for v in tags)
        assert all(abs(v[0]-x)<.225 for v in tags)
    return info,layers

def run():
    import unreal as u
    info,layers=verify()
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_name()=='Block'
    actors=[a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()
            if a.get_actor_label()==info['label']]
    assert len(actors)==1
    c=actors[0].static_mesh_component
    mesh=c.static_mesh
    assert mesh.get_path_name()=='/Game/Courtyard/SM_Meters17P.SM_Meters17P'
    E=u.EditorAssetLibrary
    sha=E.get_metadata_tag(mesh,'Plant17P_Source')
    assert sha in (old_digest,info['digest']),sha
    def state():
        return (str(c.get_collision_profile_name()), str(c.get_collision_enabled()),
                [c.get_material(i).get_name() for i in range(len(layers))],
                [m.get_editor_property('material_interface').get_path_name()
                 for m in mesh.get_editor_property('static_materials')])
    start=state()
    assert start[0]=='NoCollision' and len(start[3])==len(layers)
    report_path=here/'installed.json'
    installed=json.loads(report_path.read_text('utf8'))
    assert installed[info['label']]['slots']==start[2]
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
    installed[info['label']].update(input=info['digest'],sales=info['sales'])
    report_path.write_text(json.dumps(installed,indent=2)+'\n','utf8')
    print('17P prices PASS',mesh.get_path_name(),start[0],info['digest'])

if __name__=='__main__':
    import sys
    if 'unreal' in sys.modules:run()
    else:print(verify()[0]['sales'])
