"""Refit the existing west return to the crouched Victor skeleton.
Move only horizontal pipework and its upper supports; the risers span
the gap to the same anchors. Complex collision follows the asset.
"""
import json,struct
from pathlib import Path

def steam17i_geometry(folder):
    source=folder.parent/'move134'
    layers=json.loads((source/'spec.json').read_text('utf8'))['SteamReturn134']
    assert layers==[['Oxide',1984,5424],['Iron',6104,16104],['Panel',48,72]]
    data=bytearray((source/'SteamReturn134.bin').read_bytes())
    pos=moved=0
    lift=.28
    gap=[]
    for key,n,t in layers:
        vertices=[]
        for i in range(n):
            x,y,z=struct.unpack_from('<3f',data,pos)
            assert -94<x<-89 and -29<y<-22 and 0<=z<4.5
            new=z
            # This mesh has no intermediate points on its four vertical posts.
            # Only the uprights and high inlet have endpoints on both sides.
            if .32<z<2.:
                assert key!='Panel' and 1.21<z<1.73
                new+=lift
                struct.pack_into('<f',data,pos+8,new)
                moved+=1
                if -92.36<x<-90.85 and -25.86<y<-25.14:gap.append(new)
            vertices.append((x,y,z,new))
            pos+=44
        for a,b,c in struct.iter_unpack('<3I',data[pos:pos+t*4]):
            for i,j in [(a,b),(b,c),(c,a)]:
                x,y,z,w=vertices[i];xx,yy,zz,ww=vertices[j]
                assert (w-ww)*(z-zz)>=0.
                if abs((w-ww)-(z-zz))>.01:
                    assert abs(z-zz)>.9
        pos+=t*4
    assert pos==len(data) and 1.544<min(gap)<1.55
    # The 87.6-cm standing probe is blocked even midway between both pipes.
    standing=62.+26.+87.6-33.9+(33.9**2-15.9**2)**.5
    assert 148.7+4.<100.*min(gap)<159.2<standing
    dst=folder/'SteamReturn17I.bin'
    if not dst.exists() or dst.read_bytes()!=data:dst.write_bytes(data)
    print('SteamReturn17I',moved,'vertices lifted. Valve free height cm',round(100.*min(gap),2),'standing probe cm',round(standing,2))
    return layers

def bind_steam17i():
    global assets
    level=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    assert level.get_path_name()=='/Game/Street/Block.Block'
    assert Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).parent.name.lower()=='lab17'
    a=next(a for a in actors.get_all_level_actors() if a.get_actor_label()=='SteamReturn134')
    c=a.static_mesh_component
    assert c.static_mesh.get_name() in ('SM_SteamReturn134','SM_SteamReturn17I')
    assert c.get_collision_profile_name()==u.Name('BlockAll')
    active=[c.get_material(i) for i in range(3)]
    assert all(active)
    saved=assets
    try:
        assets=scratch/'cast17i'
        layers=steam17i_geometry(assets)
        for k,n,t in layers:
            if not mats.get(k):mats[k]=E.load_asset('/Game/Surface/M_'+k)
            assert mats[k]
        m=build_mesh('SteamReturn17I',layers)
    finally:assets=saved
    assert m and m.get_name()=='SM_SteamReturn17I'
    a.modify()
    c.modify()
    c.set_static_mesh(m)
    for i,material in enumerate(active):
        if c.get_material(i)!=material:c.set_material(i,material)
    assert c.static_mesh==m and c.get_collision_profile_name()==u.Name('BlockAll')
    assert all(c.get_material(i)==material for i,material in enumerate(active))
    print('STEAM17I',m.get_path_name())

if 'u' in globals() and 'scratch' in globals():bind_steam17i()
elif __name__=='__main__':steam17i_geometry(Path(__file__).resolve().parent)
