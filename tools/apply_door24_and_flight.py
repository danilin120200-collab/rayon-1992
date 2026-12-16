"""Apply visual-only Flat 24 leaf art and one flight finish to a verified map copy, UE4.27."""
import os
import unreal as u

E=u.EditorLevelLibrary
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
ART='/Game/Rayon1992/Props/LandingDoor24/'
PBR='/Game/Rayon1992/Materials/StairwellPBR/'
PANEL='/Game/Rayon1992/Props/Stairwell/LandingFinish/'
LABEL='RAYON LOOKDEV - '
LEGACY=('Stained wood inset ','Wood door stile ','Handle plate ','Lever handle ',
        'Flat 24 revised - distinct exterior pull plate','Flat 24 revised - worn exterior grip')
KEEP=('Flat 24 moving hinge sealing lip','Flat 24 moving latch sealing lip',
      'Flat 24 revised - enamel number on door leaf','Flat 24 revised - number on swinging leaf')
FIXED=('Flat 24 assembled fixed hinge reveal','Flat 24 assembled fixed latch reveal',
       'Flat 24 fixed transom backing','Flat 24 fixed hinge timber rabbet',
       'Flat 24 fixed latch timber rabbet','Flat 24 fixed upper closing stop',
       'Flat 24 hinge weather felt','Flat 24 latch weather felt')

def V(t): return u.Vector(*t)
def xyz(v):return (v.x,v.y,v.z)
def comp(a):return a.get_component_by_class(u.StaticMeshComponent)
def near(a,b,t=.22):return all(abs(x-y)<=t for x,y in zip(xyz(a),xyz(b)))
def exact_assets():
    labels=['SM_Door24_Leaf_HingePivot','SM_Door24_LeverPlateAndPeephole',
            'SM_Door24_LockAndLens','SM_Door24_Hinges_LeafSide']
    door={n:u.load_asset(ART+n) for n in labels}
    mats={n:u.load_asset(PBR+n) for n in ('M_LandingOilPaint','M_UpperWallPlaster','M_WornStairConcrete')}
    panels={n:u.load_asset(PANEL+'SM_WallSample'+n) for n in ('Lower','Upper')}
    assert all(door.values()) and all(mats.values()) and all(panels.values()), (
        'Install original door/PBR art and run tools/build_stairwell_lookdev_panels.py first')
    return door,mats,panels
def spawn(name,mesh,p,scale,body=None,material=None,transient=False):
    a=E.spawn_actor_from_class(u.StaticMeshActor,V(p),u.Rotator(),transient)
    assert a
    a.set_actor_label(LABEL+name);a.set_folder_path(u.Name('Flat 24 art candidate'))
    s=comp(a)
    s.set_static_mesh(mesh)
    s.set_collision_profile_name('NoCollision')
    s.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    if body:s.set_mobility(u.ComponentMobility.MOVABLE)
    if material:s.set_material(0,material)
    a.set_actor_scale3d(V(scale))
    if body:
        keep=u.AttachmentRule.KEEP_WORLD
        a.attach_to_actor(body,u.Name('None'),keep,keep,keep,False)
        assert a.get_attach_parent_actor()==body
    assert near(a.get_actor_location(),V(p)) and near(a.get_actor_scale3d(),V(scale)), name
    assert s.get_collision_enabled()==u.CollisionEnabled.NO_COLLISION and not s.is_simulating_physics()
    return a
def signature(actor):
    c=comp(actor)
    return (actor.get_actor_location(),actor.get_actor_scale3d(),actor.get_actor_rotation(),
            c.get_editor_property("static_mesh"),c.get_collision_enabled(),c.is_simulating_physics())

def apply(transient=True):
    actors=E.get_all_level_actors()
    by={actor.get_actor_label():actor for actor in actors}
    by_all={n:[x for x in actors if x.get_actor_label()==n] for n in KEEP+FIXED}
    assert all(len(s)==1 for s in by_all.values()), 'Required verified trim missing or ambiguous'
    body=by['Entry door wooden leaf']
    hinge=by['Apartment door hinge pivot']
    phys=comp(body)
    assert phys.is_simulating_physics() and phys.get_collision_enabled()==u.CollisionEnabled.QUERY_AND_PHYSICS
    assert all(by[n].get_attach_parent_actor()==body for n in KEEP)
    p,e=body.get_actor_bounds(False)
    h=hinge.get_actor_location()
    rot=body.get_actor_rotation()
    assert abs(rot.pitch)<.5 and abs(rot.roll)<.5 and abs(rot.yaw)<.5,'Map must be loaded at closed neutral transform'
    assert abs(p.x-h.x)<.35 and 2.0<p.y-e.y-h.y<4.2
    assert 95<e.y*2<108 and 205<e.z*2<223 and 7<e.x*2<10, 'Unknown opening dimensions; refit manually'
    tread_labels={'Tread F02-B-%02d'%i for i in range(1,10)}
    floor_labels={'Landing F02','Half landing F02'}
    assert all(n in by for n in (tread_labels|floor_labels)), 'Flight topology changed; select new exact labels'
    legacy=[a for a in actors if a.get_attach_parent_actor()==body and a.get_actor_label().startswith(LEGACY)]
    assert len(legacy)==14 and all(comp(a) and comp(a).get_collision_enabled()==u.CollisionEnabled.NO_COLLISION for a in legacy), 'Former render pieces not a recognized noncolliding set'
    door,mats,panels=exact_assets()
    before=signature(body)
    proof_protected={n:xyz(by[n].get_actor_location()) for n in KEEP+FIXED}
    # Rerunnable in a known scratch map: remove only our generated designees.
    names={'leaf24','lever24','lens24','hinge24','flight lower paint','flight upper plaster'}
    for actor in actors:
        if actor.get_actor_label() in {LABEL+n for n in names}:
            assert comp(actor).get_collision_enabled()==u.CollisionEnabled.NO_COLLISION
            assert E.destroy_actor(actor)
    y0=p.y-e.y
    z0=p.z-e.z
    sY=2*e.y/91
    sZ=2*e.z/204
    # Match the original solid render envelope (not the door's gameplay body).
    leaf_scale=(2*e.x/4.30+0.009,sY,sZ)
    # A separate X fit keeps escutcheons visible at the thicker old slab face.
    # No extra geometric widening across the gaskets, jambs or floor.
    fitting=(1.61,sY,sZ)
    created=[]
    created.append(spawn('leaf24',door['SM_Door24_Leaf_HingePivot'],(p.x,y0,z0),leaf_scale,body,transient=transient))
    created.append(spawn('lever24',door['SM_Door24_LeverPlateAndPeephole'],(p.x,y0,z0),fitting,body,transient=transient))
    created.append(spawn('lens24',door['SM_Door24_LockAndLens'],(p.x,y0,z0),fitting,body,transient=transient))
    created.append(spawn('hinge24',door['SM_Door24_Hinges_LeafSide'],(h.x,h.y,z0),(1.0,1.0,sZ),body,transient=transient))
    phys.set_visibility(False,False)  # intentionally does not change hidden state or collision of owning actor
    for a in legacy: comp(a).set_visibility(False,False)
    for n in tread_labels|floor_labels: comp(by[n]).set_material(0,mats['M_WornStairConcrete'])
    lower=spawn('flight lower paint',panels['Lower'],(425,314.45,270),(1,1,1),material=mats['M_LandingOilPaint'],transient=transient)
    upper=spawn('flight upper plaster',panels['Upper'],(425,314.45,394),(1,1,1),material=mats['M_UpperWallPlaster'],transient=transient)
    # Optional candidate-only localized diffuse bounce for the actual dark landing.
    old_bounce=by.get(LABEL+'Flat 24 diffuse bounce')
    if old_bounce:
        assert old_bounce.get_component_by_class(u.PointLightComponent)
        assert E.destroy_actor(old_bounce)
    if os.environ.get('RAYON_DOOR24_NIGHTLY_BOUNCE')=='1':
        light=E.spawn_actor_from_class(u.PointLight,V((164,55,428)),u.Rotator(),transient)
        light.set_actor_label(LABEL+'Flat 24 diffuse bounce')
        c=light.get_component_by_class(u.PointLightComponent)
        c.set_editor_property('intensity_units',u.LightUnits.LUMENS)
        c.set_editor_property('attenuation_radius',245.0)
        c.set_editor_property('cast_shadows',False)
        c.set_intensity(102.0)
        u.log('RAYON_DOOR24_BOUNCE_OK 102 lumen shadowless local practical approximation')
    assert signature(body)==before,'Original body state changed'
    assert all(xyz(by[n].get_actor_location())==q for n,q in proof_protected.items()), 'Approved seal/rebate/number moved'
    assert all(comp(a).get_collision_enabled()==u.CollisionEnabled.NO_COLLISION for a in created+[lower,upper])
    u.log('RAYON_DOOR24_APPLY_OK origin=(%.2f,%.2f,%.2f) hinge=(%.2f,%.2f,%.2f) 4 art children/11 floor components; original physical actor/seals/trim untouched'%(p.x,y0,z0,h.x,h.y,h.z))
    return by,created

def run():
    assert E.load_level(MAP)
    save=os.environ.get('RAYON_DOOR24_APPLY_SAVE')=='1'
    if save:
        assert os.path.basename(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).lower() in ('rayon-1992-door24-integration','rayon-1992-house-nightly'), 'Save restricted to named disposable checkout'
    apply(transient=not save)
    if save:
        assert E.save_current_level()
        u.log('RAYON_DOOR24_APPLY_SCRATCH_MAP_SAVED')
    u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')

if __name__=='__main__':run()
