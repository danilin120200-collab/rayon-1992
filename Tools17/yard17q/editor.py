"""Install the balcony textile meshes without replacing the existing collision actors."""
import json,runpy,unreal as u
from pathlib import Path
here=Path(__file__).resolve().parent
def run():
    actors={a.get_actor_label():a for a in u.get_editor_subsystem(u.EditorActorSubsystem).get_all_level_actors()}
    build=runpy.run_path(str(here.parent/'curtains17p/editor.py'),run_name='art17q')['create']
    build.__globals__['here']=here
    specs=json.loads((here/'linen.json').read_text('utf8'))
    for name,s in specs.items():
        for label in s['actors']:
            a=actors[label]
            c=a.static_mesh_component
            orig=c.static_mesh
            assert orig.get_name() in (s['base'],'SM_'+name),(label,orig.get_name(),s['base'])
            slots=orig.get_editor_property('static_materials')
            mats=[c.get_material(i) for i in range(len(slots))]
            me=build(u,u.EditorAssetLibrary,name,s,slots)
            a.modify()
            c.modify()
            c.set_static_mesh(me)
            for i,mat in enumerate(mats):
                c.set_material(i,mat)
    clips=runpy.run_path(str(here.parent/'denis17p/editor.py'),run_name='art17q')['clips']
    clips.__globals__.update(HERE=here,CLIPS=('ClimbQ','DismountQ'))
    audit={'clips':{}}
    clips(u,audit)
    (here/'installed17Q.json').write_text(json.dumps(audit,indent=2)+'\n','utf8')
