
"""One final visual/fit pass on the separate galley and bath checkpoint."""
import os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
MAP=F.MAP
BRICK="""
float2 p=Pos.xz/float2(23.8,7.1);
float row=floor(p.y);
p.x+=fmod(abs(row),2)*.5;
float2 u=frac(p);
float2 w=clamp(fwidth(p)*.78,.004,.2);
float brick=smoothstep(.035-w.x,.035+w.x,min(u.x,1-u.x))
           *smoothstep(.065-w.y,.065+w.y,min(u.y,1-u.y));
float seed=frac(sin(dot(floor(p),float2(23.92,11.03)))*1733.21);
float3 buff=lerp(float3(.47,.363,.253),float3(.56,.445,.31),seed);
float age=.034*sin(Pos.x*.096+Pos.z*.053)*sin(Pos.z*.064);
return lerp(float3(.331,.298,.253),buff+age,brick);
"""
SASH="""
float2 u=abs(frac(float2((Pos.x+795)/90,Pos.z/78))-.5);
float split=1-smoothstep(.025,.039,min(u.x,u.y));
float dust=.025*sin(Pos.x*.14)*sin(Pos.z*.12);
return lerp(float3(.097,.127,.12),float3(.45,.403,.317),split)*(.94+dust);
"""
def move(a,p,yaw=None):
    a.set_actor_location(unreal.Vector(*p),False,True)
    if yaw is not None:a.set_actor_rotation(unreal.Rotator(0,0,yaw),True)
def run():
    F.need(unreal.EditorLevelLibrary.load_level(MAP),"Open saved rooms")
    actors=unreal.EditorLevelLibrary.get_all_level_actors()
    a={x.get_actor_label():x for x in actors}
    for x in actors:
        if x.get_actor_label().startswith(("Apartment - cup","Apartment - tea surface")):
            p=x.get_actor_location()
            xy=(-129,236) if p.x>-145 else (-157,226)
            move(x,(xy[0],xy[1],p.z))
    if "Galley view - buff brick backdrop" in a:
        F.need(unreal.EditorLevelLibrary.save_current_level(),"Save cup placement on folding table")
        unreal.log("RAYON_APARTMENT_FINAL_PLACEMENT_PASS cups rest on tabletop")
        return
    for x in actors:
        n=x.get_actor_label()
        if n.startswith(("Apartment - original soft hanging jacket","Apartment - jacket ribbing",
                         "Apartment - shoe ","Apartment - shoe bench","Apartment - entry shoe bench",
                         "Apartment - wooden coat rack","Apartment - coat hook")):
            p=x.get_actor_location()
            if p.y < -120:
                move(x,(p.x-105,p.y+132,p.z))
    move(a["Sanuzel - ajar painted wood door"],(-205.5,-117.0,375),90)
    move(a["Sanuzel - door plain recessed field"],(-205.5,-120.1,387),90)
    move(a["Sanuzel - porcelain latch spindle"],(-165,-121.5,373),90)
    move(a["SanuzelWashBasin"],(-36,-164,0))
    move(a["SanuzelWashBasin collision"],(-36,-164,346))
    drain=a["Sanuzel - sink pedestal drain"]
    move(drain,(-34,-162,304.7))
    drain.set_actor_scale3d(unreal.Vector(.07,.07,.613))
    cube=unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    def box(name,xyz,size,mat):
        t=F.need(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,unreal.Vector(*xyz),unreal.Rotator()),name)
        t.set_actor_label(name);t.set_folder_path(unreal.Name("Galley window backdrop"))
        c=t.static_mesh_component;c.set_static_mesh(cube);c.set_material(0,mat)
        c.set_collision_profile_name("NoCollision")
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
        t.set_actor_scale3d(unreal.Vector(*(d/100 for d in size)))
        return t
    brick=F.material("galley_view_buff_brick",None,.96,.18,BRICK)
    glass=F.material("galley_view_old_sash",None,.71,.24,SASH)
    concrete=F.load("cement")
    box("Galley view - buff brick backdrop",(-105,1140,635),(1640,215,1270),brick)
    for f in range(4):
        for x in range(-795,694,180):
            box("Galley view - repeated sash", (x,1031,156+270*f),(89,4,91),glass)
    for x in (-435,-76,285):
        for f in (1,2):
            z=270*f
            box("Galley view - mismatched shallow balcony slab",(x,988,z+5),(127,86,10),concrete)
            box("Galley view - balcony infill",(x,945,z+46),(124,5,71),F.load("oldwood" if f==1 else "putty"))
    box("Galley view - distant asphalt strip",(-50,1052,-15),(1820,223,29),F.load("asphalt"))
    light=F.need(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.PointLight,
        unreal.Vector(-248,738,540),unreal.Rotator()),"white sky bounce outside")
    light.set_actor_label("Galley view - bounded daylight bounce")
    c=light.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    F.put(c,"intensity_units",unreal.LightUnits.LUMENS)
    F.put(c,"use_temperature",True);F.put(c,"temperature",6420)
    F.put(c,"source_radius",22.0);F.put(c,"cast_shadows",False)
    c.set_attenuation_radius(966);c.set_intensity(5800)
    F.need(unreal.EditorLevelLibrary.save_current_level(),"Save room photo corrections")
    unreal.log("RAYON_APARTMENT_POLISH_PASS terraced backdrop, no leftover prop in wet room")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
