
"""Second small landing pass: public wall finish and upright Y-up OBJ props."""
import os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as art
PUBLIC="""
float x=Pos.x+Pos.y;
float w=sin(x*.08+Pos.z*.12)*sin(Pos.z*.05-x*.073);
float a=cos(x*.55)*cos(Pos.z*.49);
float thin=.06*sin(x*.55)+.11*pow(saturate(a),6);
float pull=1-smoothstep(.6,3.2,max(fwidth(x),fwidth(Pos.z)));
float3 house=float3(.425,.335,.236)*(.94+.045*w-thin*pull);
float band=1-smoothstep(365.6,370.2,Pos.z+.91*sin(Pos.y*.07));
float3 publicFace=lerp(float3(.474,.428,.347),float3(.154,.195,.169),band);
publicFace*=.977+.057*w;
return lerp(house,publicFace,step(0,Pos.x));
"""
def run():
    a=art.need(unreal.EditorLevelLibrary.load_level(art.MAP),"Saved layout and models")
    actors=unreal.EditorLevelLibrary.get_all_level_actors()
    by={a.get_actor_label():a for a in actors}
    # The OBJ importer preserves Y as up until the placed actor's orientation compensates.
    dye=art.material("flat24_public_partition_finish",None,.89,.23,PUBLIC)
    for name in ("Door wall north","Door wall south","Door lintel"):
        by[name].static_mesh_component.set_material(0,dye)
    for a in actors:
        label=a.get_actor_label()
        if label in ("Apartment - original soft hanging jacket","Apartment - jacket ribbing cuffs and zipper"):
            a.set_actor_rotation(unreal.Rotator(90,0,180),True)
            a.set_actor_location(unreal.Vector(-105,-236,367),False,True)
        if label.startswith("Apartment - shoe "):
            i=0 if "shoe 1 " in label else 1
            a.set_actor_rotation(unreal.Rotator(90,0,(193 if i==0 else 175)),True)
            a.set_actor_location(unreal.Vector(-117 if i==0 else -101,-181,270.04),False,True)
    o,e=by["Apartment - original soft hanging jacket"].get_actor_bounds(False)
    art.need(o.z-e.z>=365 and o.z+e.z<458,"The jacket must hang from the rack, not sit on the bench")
    for i in (1,2):
        o,e=by["Apartment - shoe %d leather upper"%i].get_actor_bounds(False)
        art.need(270.5<o.z-e.z<272 and 278<o.z+e.z<283,"The shoe must sit above finished flooring")
    art.need(unreal.EditorLevelLibrary.save_current_level(),"Save landing materials and prop transforms")
    unreal.log("RAYON_LANDING_POLISH_PASS muted public finish and lofts tested against floor and hanger")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
