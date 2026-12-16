
import unreal,traceback
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
def P(a,n,v):a.set_editor_property(n,v)
def V(*p):return unreal.Vector(*p)
def run():
    assert unreal.EditorLevelLibrary.load_level(MAP)
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    leaf=a["Entry door wooden leaf"];comp=leaf.static_mesh_component
    dynamics=comp.get_editor_property("body_instance")
    for k,v in (("sleep_family",unreal.SleepFamily.CUSTOM),("custom_sleep_threshold_multiplier",0.002),
                ("override_max_angular_velocity",True),("max_angular_velocity",184.0),
                ("position_solver_iteration_count",12),("velocity_solver_iteration_count",6)):
        P(dynamics,k,v)
    P(comp,"body_instance",dynamics)
    comp.set_enable_gravity(False)
    comp.set_mass_override_in_kg(unreal.Name("None"),34.0,True)
    comp.set_angular_damping(1.05)
    ds=leaf.get_actor_scale3d()
    # Make just the physics blocker narrower. Keep the complete leaf appearance as a fixed child.
    parts=[(x,x.get_actor_transform()) for x in leaf.get_attached_actors()]
    leaf.set_actor_scale3d(V(ds.x,1.025,ds.z))
    for act,transform in parts:act.set_actor_transform(transform,False,True)
    s=a["Apartment - one-way hinge jamb stop"]
    s.set_actor_location(V(4.7,50,382),False,True)
    for n,x in a.items():
        if n.startswith("Visible hinge "):
            x.static_mesh_component.set_collision_profile_name("NoCollision")
            x.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    c=a["Pressure hinge with damped return"].get_component_by_class(unreal.PhysicsConstraintComponent)
    c.set_angular_twist_limit(unreal.AngularConstraintMotion.ACM_LIMITED,92.0)
    c.set_angular_drive_params(65.0,23.0,0.0)
    c.set_angular_orientation_target(unreal.Rotator(-4.0,0,0))
    assert unreal.EditorLevelLibrary.save_current_level()
    unreal.log("RAYON_PRESSURE_TUNED_PASS PhysX thresholds and narrower leaf")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
