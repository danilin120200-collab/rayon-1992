"""Run after resume08 has loaded Block. Caller saves the level.
For mesh-only validation outside Unreal, pass this module to Python as __main__.
"""
from pathlib import Path
import struct
import json

def recut_lathe17i(folder):
    source=folder.parent/'fans17g'
    spec=json.loads((source/'parts.json').read_text('utf8'))
    layers=spec['meshes']['Lathe17G']
    assert [r[0] for r in layers]==['Oxide','Iron','Nickel','VectorWorks133','Lamp','VectorPrint15']
    assert layers[3][1:]==[16,24] and layers[-1][1:]==[4,6]
    labels=sorted(k for k,v in spec['assignments'].items() if v[1]=='Lathe17G')
    assert labels==['Lathe133_'+str(i) for i in range(6)]
    raw=(source/'Lathe17G.bin').read_bytes()
    assert len(raw)==sum(n*44+t*4 for _,n,t in layers)
    # Retain G's corrected louvres, scale, raised backing and bolt clearance.
    # Keep the 16K20F3 ID and CNC serial in VectorWorks133. Move just the
    # second tag's four U coordinates from the erroneous 1K62 reference
    # to the factory badge «Вектор · Инструментальный · Цех 2».
    start=len(raw)-4*44-6*4
    out=bytearray(raw)
    changed=set()
    for i,(y,z) in enumerate([(-1.4745,.9225),(-1.1175,.9225),(-1.1175,1.0355),(-1.4745,1.0355)]):
        p=start+i*44
        x0,y0,z0=struct.unpack_from('<3f',raw,p)
        assert abs(x0-.553)<.00001 and abs(y0-y)<.00001 and abs(z0-z)<.00001
        u0,v0=struct.unpack_from('<2f',raw,p+24)
        assert abs(u0-((506 if i in (1,2) else 6)/2048))<.00001
        assert .5<v0<.75
        struct.pack_into('<f',out,p+24,u0+.75)
        changed.update(range(p+24,p+28))
    assert {i for i,(a,b) in enumerate(zip(raw,out)) if a!=b}<=changed
    dst=folder/'Lathe17I.bin'
    if not dst.exists() or dst.read_bytes()!=out:dst.write_bytes(out)
    print('Lathe17I',len(labels),'instances',sum(t//3 for _,n,t in layers),'triangles')
    return labels,layers

def fit_lathe17i():
    global assets
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block'
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    folder=scratch/'cast17i'
    labels,layers=recut_lathe17i(folder)
    by={a.get_actor_label():a for a in actors.get_all_level_actors()}
    components={}
    for label in labels:
        a=by[label]
        c=a.static_mesh_component
        assert c.static_mesh.get_name() in ('SM_Lathe17G','SM_Lathe17I'),label
        active=[c.get_material(i) for i in range(len(layers))]
        assert all(active),label
        components[label]=(c,active,c.get_collision_profile_name())
    saved=assets
    try:
        assets=folder
        for key,n,t in layers:
            if not mats.get(key):mats[key]=E.load_asset('/Game/Surface/M_'+key)
            assert mats.get(key),key
        mesh=build_mesh('Lathe17I',layers)
    finally:
        assets=saved
    assert mesh and mesh.get_name()=='SM_Lathe17I'
    for label,(c,active,profile) in components.items():
        by[label].modify()
        c.modify()
        c.set_static_mesh(mesh)
        for i,m in enumerate(active):c.set_material(i,m)
        assert c.static_mesh==mesh and c.get_num_materials()==6
        assert all(c.get_material(i)==m for i,m in enumerate(active))
        assert c.get_collision_profile_name()==profile
    print('Fitted 16K20F3',mesh.get_path_name(),labels)

if 'u' in globals():fit_lathe17i()
elif __name__=='__main__':recut_lathe17i(Path(__file__).resolve().parent)
