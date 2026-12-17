"""Replay the fifth-floor finish only. Native railing collision and fixtures are preserved. No decor spawned."""
import os, math
import unreal as u
E=u.EditorLevelLibrary
M='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
A='/Game/Rayon1992/Materials/WalkupArt/M_Art_'
P='/Game/Rayon1992/Materials/StairwellPBR/'
PREFIX='RAYON F5 ART - '
def v(x):return u.Vector(*x)
def vec(x):return (x.x,x.y,x.z)
def sig(a):
    x,z=a.get_actor_bounds(False);r=a.get_actor_rotation();c=a.static_mesh_component
    return (vec(a.get_actor_location()),vec(a.get_actor_scale3d()),(r.roll,r.pitch,r.yaw),vec(x),vec(z),c.get_collision_enabled(),c.get_editor_property('static_mesh').get_path_name())
def probe(w,p,q):
    h=u.SystemLibrary.capsule_trace_single(w,v(p),v(q),42,96,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
    return bool(h)
def route(w):
    return (probe(w,(147,205,1178),(323,205,1178)),probe(w,(148,0,1181),(284,0,1181)),probe(w,(151,194,1179),(142,3,1179)))
def apply(transient=False):
    aa=E.get_all_level_actors()
    by={}
    for a in aa:by.setdefault(a.get_actor_label(),[]).append(a)
    def one(name):
        assert len(by.get(name,[]))==1,name
        return by[name][0]
    w=E.get_editor_world()
    probes=route(w)
    assert probes==(True,False,False),'Baseline guard/descent/safe turn mismatch '+str(probes)
    guard=one('F05 - same-footprint continuous safety collision')
    wall=one('Upper landing west wall F05')
    floor=one('Landing F05')
    rails=[a for a in aa if a.get_actor_label().startswith(('F05 - grounded protective baluster','F05 - fixed guard newel','F05 - continuous rounded top guard','F05 - rounded lower guard runner','F05 - flush post shoe'))]
    assert len(rails)==19,str(len(rails))
    old={a:sig(a) for a in [guard,wall,floor]+rails}
    lamp=one('Landing - F5 porcelain lamp holder'); old[lamp]=sig(lamp)
    green=u.load_asset(A+'landing_cabinet_aged_green_enamel')
    steel=u.load_asset(A+'landing_rolled_steel_edge')
    assert green and steel
    finish=((wall,P+'M_F5_AgedMintAndPlaster'),(floor,P+'M_WornStairConcrete'))
    for a,path in finish:
        mat=u.load_asset(path);assert mat,path
        a.static_mesh_component.set_material(0,mat)
    for a in rails:
        n=a.get_actor_label()
        a.static_mesh_component.set_material(0,steel if 'top guard' in n else green)
    assert all(sig(a)==s for a,s in old.items()),'Native actors moved, reshaped or changed collision'
    assert route(w)==probes,'Guard or descent clearance changed'
    u.log('RAYON_F5_APPLIED_PASS values='+str(probes)+' 19 rail finish surfaces, plaster and concrete')
def run():
    assert E.load_level(M)
    save=os.environ.get('RAYON_F5_SAVE_SCRATCH')=='1'
    if save:
        folder=os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).lower()
        assert folder==os.environ.get('RAYON_F5_PROJECT_FOLDER','rayon-f5-landing-day').lower(),folder
    apply(not save)
    if save:assert E.save_current_level()
    u.log('RAYON_F5_SAVE_PASS scratch='+str(save))
    u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
if __name__=='__main__':run()
