
"""A short camera-reviewed balancing pass on the saved interior layout."""
import traceback
import unreal

LEVEL="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"

def P(obj,key,value):
    obj.set_editor_property(key,value)

def run():
    if not unreal.EditorLevelLibrary.load_level(LEVEL):
        raise RuntimeError("Interior map did not load")
    actors={a.get_actor_label():a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    def point(name,xyz,lumens,radius,temp,shadow=True):
        light=actors.get(name)
        if not light:
            light=unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PointLight,unreal.Vector(*xyz),unreal.Rotator())
            light.set_actor_label(name)
        light.set_actor_location(unreal.Vector(*xyz),False,True)
        c=light.get_component_by_class(unreal.PointLightComponent)
        c.set_mobility(unreal.ComponentMobility.MOVABLE)
        P(c,"intensity_units",unreal.LightUnits.LUMENS)
        P(c,"use_temperature",True)
        P(c,"temperature",temp)
        P(c,"source_radius",11.5)
        P(c,"soft_source_radius",16.0)
        P(c,"cast_shadows",shadow)
        c.set_intensity(lumens)
        c.set_attenuation_radius(radius)
    for n,a in actors.items():
        if n.startswith(("Apartment - pendant glowing","Apartment - amber pendant","Apartment - entry sconce",
                         "Apartment - curtain rail","Landing - handwritten","Landing - spent","Landing - paint chip")) or (
                         n.startswith("Landing - F") and any(key in n for key in ("porcelain lamp","brass threaded","incandescent","dark socket"))):
            mesh=a.get_component_by_class(unreal.StaticMeshComponent)
            if mesh: P(mesh,"cast_shadow",False)
        if n=="Apartment - window daylight bounce":
            continue
        if n=="Apartment - safety glass pane" or n.startswith("Stair window pane "):
            # Keep the actual blocking pane; do not darken a rendered sash with a tinted cube.
            a.static_mesh_component.set_visibility(False,True)
            if a.static_mesh_component.get_collision_enabled()!=unreal.CollisionEnabled.QUERY_AND_PHYSICS:
                raise RuntimeError("Window must still block pawn movement")
    point("Apartment - warm room pendant",(-350,17,463),235,552,3850)
    point("Apartment - modest entry sconce light",(-114,-208,474),60,300,3650)
    point("Apartment - window daylight bounce",(-584,16,437),156,370,6300)
    point("Apartment - room diffuse reflected daylight",(-436,22,416),36,370,5450,False)
    for floor in range(1,6):
        z=(floor-1)*270
        if floor!=4:
            point("Landing - F%d warm bulb light"%floor,(174,275,z+203),120,385,3700)
        point("Landing - F%d soft reflected daylight"%floor,(183,155,z+145),48 if floor==4 else 34,260,5770,False)
    for floor in range(1,5):
        z=(floor-1)*270
        point("Landing - half-turn window daylight F%d"%floor,(658,110,z+241),137,350,6400)
    # Bounded daylight bounced off the open yard; no world-wide shadowless fill.
    point("Outside - rear exterior overcast bounce",(-1270,-63,585),8500,1390,6800,False)
    point("Outside - distant facade overcast bounce",(-1880,50,898),6600,1050,6550,False)
    point("Outside - stair window exterior bounce",(1011,110,433),5500,940,6550,False)
    point("Outside - front court overcast bounce",(-142,674,438),4300,1030,6650,False)
    if not unreal.EditorLevelLibrary.save_current_level():
        raise RuntimeError("Save refined interior")
    unreal.log("RAYON_ART_BALANCE_PASS softer localized lights and visible unlit-socket floor")

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise
