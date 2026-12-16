"""Finish the actual rebate as a deep reveal and stop the new vestibule ceiling inheriting floor tile."""
import os,sys,unreal,traceback
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
E=unreal.EditorLevelLibrary;V=unreal.Vector;R=unreal.Rotator
def shape(name,pos,d,mt,movable=False,shade=True):
    a=E.spawn_actor_from_class(unreal.StaticMeshActor,V(*pos),R(),False)
    F.need(a,name);a.set_actor_label(name);a.set_folder_path(unreal.Name("Fitted Flat 24 frame"))
    c=a.static_mesh_component;c.set_static_mesh(F.CUBE);c.set_material(0,mt)
    c.set_collision_profile_name("NoCollision");c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    if movable:c.set_mobility(unreal.ComponentMobility.MOVABLE)
    F.put(c,"cast_shadow",shade)
    a.set_actor_scale3d(V(*(x/100. for x in d)))
    return a
def run():
    F.need(E.load_level(F.MAP),"Map with straight entry")
    a={x.get_actor_label():x for x in E.get_all_level_actors()}
    F.need("Ground straight canopy" in a and "Flat 24 fixed hinge timber rabbet" in a,"Base reframe not ready")
    F.need("Flat 24 assembled fixed hinge reveal" not in a,"Don't duplicate door joinery")
    F.CUBE=F.need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Use stock cube as simple planar trim")
    body=a["Entry door wooden leaf"]
    F.need(body.static_mesh_component.is_simulating_physics(),"Physical leaf required")
    o,e=body.get_actor_bounds(False)
    wood=F.load("flat24_rabbet_stained_wood")
    rubber=F.load("flat24_rabbet_dark_felt")
    for n,lo,hi in (("hinge",-70,-55.),("latch",51.7,70.)):
        shape("Flat 24 assembled fixed "+n+" reveal",(-.2,(lo+hi)*.5,379.8),(28.1,hi-lo,219.3),wood)
    shape("Flat 24 fixed transom backing",(0,0,505.25),(23,112,24.5),wood)
    # Rubber strip is physically decorative and follows the correct leaf; the native collision body is untouched.
    for tag,edge,side in (("hinge",o.y-e.y,-1),("latch",o.y+e.y,1)):
        c=shape("Flat 24 moving "+tag+" sealing lip",(12.5,edge+side*2.45,o.z),(3.2,6.30,216),rubber,True,True)
        r=unreal.AttachmentRule.KEEP_WORLD
        c.attach_to_actor(body,unreal.Name("None"),r,r,r,False)
        F.need(c.get_attach_parent_actor()==body,"Attach genuine moving edge to existing native hinge leaf")
    floor=F.load("flat24_continuous_floor_zones")
    expression=F.ED.get_material_property_input_node(floor,unreal.MaterialProperty.MP_BASE_COLOR)
    old=expression.get_editor_property("code")
    F.need("RAYON_SOFT_UNDERSIDE" not in old,"Source already polished")
    under="""
    // RAYON_SOFT_UNDERSIDE: keep the floor zoning on the flat's only horizontal top face.
    if(Pos.z<269.8) {
        float age=.020*sin(Pos.x*.061+Pos.y*.044)*sin(Pos.y*.082-Pos.z*.059);
        return float3(.365,.344,.300)*(1.0+age);
    }
    """
    F.put(expression,"code",under+old)
    F.ED.recompile_material(floor);F.need(F.LIB.save_loaded_asset(floor,False),"Saved neutral plaster below floor")
    F.need(E.save_current_level(),"save thicker fitted apron and rebate")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_JOINERY_PASS closed sightline, moving lips non-colliding, matte plaster on lower slab face")
if __name__=="__main__":
    try:run()
    except Exception:unreal.log_error(traceback.format_exc());raise
