"""Isolated QA: prove the F5 atlas is the map's sole actor/material change."""
import os,sys,unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'tools'))
import apply_f5_paint_atlas as art
E=u.EditorLevelLibrary
folder=os.path.basename(os.path.dirname(os.path.normpath(u.Paths.project_dir()))).lower()
assert folder != 'rayon-1992-apartment' and folder==os.environ.get('RAYON_F5_TEXTURE_ACCEPT_SCRATCH','rayon-stair-texture-day').lower(),folder
assert E.load_level(art.MAP)
def p(v):return (v.x,v.y,v.z)
def sig(a):
    w=a.get_actor_rotation();c=a.get_component_by_class(u.StaticMeshComponent);l=a.get_component_by_class(u.LightComponent)
    mats=tuple((c.get_material(i).get_path_name() if c.get_material(i) else None) for i in range(c.get_num_materials())) if c and a.get_actor_label()!=art.WALL else ()
    mesh=c.static_mesh.get_path_name() if c and c.static_mesh else None
    scale=p(a.get_actor_scale3d())
    return (a.get_actor_label(),p(a.get_actor_location()),(w.roll,w.pitch,w.yaw),scale,mesh,
            str(c.get_collision_enabled()) if c else None,mats,
            l.get_editor_property('intensity') if l else None)
before={a.get_name():sig(a) for a in E.get_all_level_actors()}
art.apply(False)
after={a.get_name():sig(a) for a in E.get_all_level_actors()}
assert before==after,'Actors, lights or unrelated material slots changed'
a=[a for a in E.get_all_level_actors() if a.get_actor_label()==art.WALL][0]
assert a.static_mesh_component.get_material(0).get_name()==art.NAME
assert E.save_current_level()
u.log('RAYON_F5_TEXTURING_ISOLATED_PASS unchanged actor transforms, collision, non-target material slots and lights on '+str(len(before))+' actors')
u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
