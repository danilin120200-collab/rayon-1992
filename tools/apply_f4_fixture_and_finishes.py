"""Floor-four only fixture/finish application. No native collision, light or active map changes."""
import os,unreal as u
E=u.EditorLevelLibrary
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
PBR='/Game/Rayon1992/Materials/StairwellPBR/'
PANEL='/Game/Rayon1992/Props/Stairwell/LandingFinish/'
PROP='/Game/Rayon1992/Props/Stairwell/F4Fixture/'
LABEL='RAYON F4 ART - '
OLD=('Landing - F4 porcelain lamp holder','Landing - F4 hollow ceramic rim',
     'Landing - F4 recessed brass ridges','Landing - F4 dark recessed contact')
FIXED=('Landing - F4 porcelain floor numeral','Landing - F4 number enamel backing',
       'Landing - F4 soft reflected daylight','Stair aperture - weathered sill 4',
       'Stair aperture - north cheek','Walkup outside wall north')
MESHES=('SM_F4_PorcelainRosette','SM_F4_BulbCollarAndScrews','SM_F4_FrostedPearGlobe')
floors=('Landing F04','Half landing F04')+tuple('Tread F04-B-%02d'%i for i in range(1,10))

def v(p):return u.Vector(*p)
def point(q):return (q.x,q.y,q.z)
def sig(a):
    p,b=a.get_actor_bounds(False);r=a.get_actor_rotation()
    c=a.get_component_by_class(u.StaticMeshComponent)
    l=a.get_component_by_class(u.PointLightComponent)
    return (point(p),point(b),point(a.get_actor_scale3d()),(r.roll,r.pitch,r.yaw),
        c.get_collision_enabled() if c else None,c.get_editor_property('static_mesh') if c else None,
        l.get_editor_property('intensity') if l else None,
        l.get_editor_property('attenuation_radius') if l else None)
def trace(world,p,q):
    # Same capsule radius and half-height used by the architecture verifier.
    hit=u.SystemLibrary.capsule_trace_single(world,v(p),v(q),42,96,
        u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[],u.DrawDebugTrace.NONE,True)
    return bool(hit)
def routes(world):
    def follow(path):
        result=[]
        for a,b in zip(path,path[1:]):
            z=max(a[2],b[2])+122.
            result.append(trace(world,(a[0],a[1],z),(b[0],b[1],z)))
        return tuple(result)
    flight=[(215,220,810)]+[(256.+32*i,220.,810.+15*i) for i in range(9)]+[(610,220,945)]
    turn=[(605,220,945),(605,104,945),(605,0,945)]
    # Threshold below window and fair-width lane along the main landing.
    walk=[(190,205,810),(110,178,810),(80,65,810)]
    return follow(flight),follow(turn),follow(walk)
def mount(mesh,name,p,mat,transient):
    a=E.spawn_actor_from_class(u.StaticMeshActor,v(p),u.Rotator(),transient)
    assert a
    a.set_actor_label(LABEL+name);a.set_folder_path(u.Name('Floor four visual candidate'))
    c=a.static_mesh_component;c.set_static_mesh(mesh);c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if mat:c.set_material(0,mat)
    assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and not c.is_simulating_physics()
    assert max(abs(x-y) for x,y in zip(point(a.get_actor_location()),p))<.1
    return a
def apply(transient=True):
    aa=E.get_all_level_actors()
    by={a.get_actor_label():a for a in aa}
    for n in OLD+FIXED+floors:assert sum(a.get_actor_label()==n for a in aa)==1,'Unknown or ambiguous geometry: '+n
    before={n:sig(by[n]) for n in OLD+FIXED+floors}
    world=E.get_editor_world()
    probes=routes(world)
    assert not any(probes[0]+probes[1]+probes[2]),'Unverified initial capsule clearance '+str(probes)
    old=by[OLD[0]].get_actor_location()
    assert max(abs(x-y) for x,y in zip(point(old),(174.,308.,1029.)))<.5
    newnames=MESHES+('green wall sample','upper plaster sample')
    for n in newnames:
        a=by.get(LABEL+n)
        if a:
            assert a.static_mesh_component.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
            assert E.destroy_actor(a)
    for n in OLD:
        c=by[n].static_mesh_component
        assert c.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
        c.set_visibility(False,False)
        c.set_cast_shadow(False)
    for m in MESHES:
        mesh=u.load_asset(PROP+m);assert mesh
        mount(mesh,m,(174.0,314.12,1029.0),None,transient)
    painted=u.load_asset(PBR+'M_LandingOilPaint')
    plaster=u.load_asset(PBR+'M_UpperWallPlaster')
    concrete=u.load_asset(PBR+'M_WornStairConcrete')
    assert painted and plaster and concrete
    for name,p,ms,mat in (('green wall sample',(415,314.45,810),'Lower',painted),
                       ('upper plaster sample',(415,314.45,934),'Upper',plaster)):
        mesh=u.load_asset(PANEL+'SM_WallSample'+ms);assert mesh
        mount(mesh,name,p,mat,transient)
    for n in floors:by[n].static_mesh_component.set_material(0,concrete)
    assert all(sig(by[n])==t for n,t in before.items()),'Old fixture geometry, lights, windows or route moved'
    assert probes==routes(world),'Art changed native capsule clearance'
    u.log('RAYON_F4_ART_APPLY_OK 3 original fixture meshes, 11 stair finishes, no collision, light, window or threshold changes; 14 capsule segments matched clear')
def run():
    assert E.load_level(MAP)
    save=os.environ.get('RAYON_F4_SAVE_SCRATCH')=='1'
    if save:assert os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).lower()=='rayon-1992-f4-lamp-lookdev'
    apply(not save)
    if save:assert E.save_current_level()
    u.log('RAYON_F4_ART_SAVE_OK scratch_only='+str(save))
    u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
if __name__=='__main__':run()
