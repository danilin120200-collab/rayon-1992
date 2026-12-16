
"""Scratch physical hinge candidate; save only to an isolated simulation copy."""
import traceback,unreal
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
TAG="RayonPressureHinge"
def must(value,rel):
    if not value:raise RuntimeError(rel)
    return value
def prop(a,n,k):a.set_editor_property(n,k)
def vec(p):return unreal.Vector(*p)
def run():
    must(unreal.EditorLevelLibrary.load_level(MAP),"candidate map")
    actors={a.get_actor_label():a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    leaf=actors["Entry door wooden leaf"]; prev=actors["Apartment door hinge pivot"]
    old=actors.get("Apartment door controller - open and hold")
    if old:must(unreal.EditorLevelLibrary.destroy_actor(old),"remove autoplay in scratch")
    at=unreal.DetachmentRule.KEEP_WORLD
    leaf.detach_from_actor(at,at,at)
    leaf.set_actor_location(vec((17,-2,381)),False,True)
    leaf.set_actor_rotation(unreal.Rotator(),True)
    comp=leaf.static_mesh_component
    comp.set_mobility(unreal.ComponentMobility.MOVABLE)
    comp.set_collision_profile_name("PhysicsActor")
    comp.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    comp.set_enable_gravity(False)
    comp.set_mass_override_in_kg(unreal.Name("None"),16.0,True)
    comp.set_angular_damping(2.0)
    comp.set_linear_damping(2.0)
    for d in list(prev.get_attached_actors()):
        r=unreal.AttachmentRule.KEEP_WORLD
        d.static_mesh_component.set_collision_profile_name("NoCollision")
        d.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        d.attach_to_actor(leaf,unreal.Name("None"),r,r,r,False)
    h=must(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PhysicsConstraintActor,vec((17,-56,381)),
        unreal.Rotator(0,90,0)),"native hinge actor")
    h.set_actor_label("Pressure hinge with damped return")
    prop(h,"tags",[unreal.Name(TAG)])
    c=h.get_component_by_class(unreal.PhysicsConstraintComponent)
    prop(c,"constraint_actor1",leaf)
    # A null second actor gives a fixed world-space hinge.
    prop(c,"constraint_actor2",None)
    for axis in ("x","y","z"):
        getattr(c,"set_linear_%s_limit"%axis)(unreal.LinearConstraintMotion.LCM_LOCKED,0)
    locked=unreal.AngularConstraintMotion.ACM_LOCKED
    c.set_angular_swing1_limit(locked,0)
    c.set_angular_swing2_limit(locked,0)
    c.set_angular_twist_limit(unreal.AngularConstraintMotion.ACM_LIMITED,93)
    for which,pos in ((unreal.ConstraintFrame.FRAME1,(0,-54,0)),(unreal.ConstraintFrame.FRAME2,(17,-56,381))):
        c.set_constraint_reference_position(which,vec(pos))
        c.set_constraint_reference_orientation(which,vec((0,0,1)),vec((0,1,0)))
    c.set_angular_drive_mode(unreal.AngularDriveMode.TWIST_AND_SWING)
    c.set_orientation_drive_twist_and_swing(True,False)
    c.set_angular_velocity_drive_twist_and_swing(True,False)
    c.set_angular_orientation_target(unreal.Rotator())
    c.set_angular_velocity_target(vec((0,0,0)))
    c.set_angular_drive_params(18.0,8.5,0.0)
    stop=must(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,vec((9.5,50.0,382)),
        unreal.Rotator()),"one-way jamb")
    stop.set_actor_label("Apartment - one-way hinge jamb stop")
    sc=stop.static_mesh_component
    sc.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"))
    sc.set_material(0,unreal.load_asset("/Game/Rayon1992/Materials/M_EntryWoodStile"))
    sc.set_collision_profile_name("BlockAll")
    sc.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS)
    stop.set_actor_scale3d(vec((.06,.115,2.11)))
    # Disable hit-dependent spring activation: at rest the spring holds zero yaw.
    comp.set_simulate_physics(True)
    must(unreal.EditorLevelLibrary.save_current_level(),"save scratch hinge")
    unreal.log("RAYON_PRESSURE_CANDIDATE assembled physics-only; requires runtime test")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
