
"""Four closed or playable apartment entrances per typical landing, UE4.27."""
import math,traceback,unreal
MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
P="/Game/Rayon1992/Materials/WalkupArt/M_Art_"
def need(a,m):
    if not a:raise RuntimeError(m)
    return a
def put(a,k,v):a.set_editor_property(k,v)
def actor(cls,n,p,yaw):
    a=need(unreal.EditorLevelLibrary.spawn_actor_from_class(cls,unreal.Vector(*p),unreal.Rotator(0,0,yaw)),n)
    a.set_actor_label(n)
    return a
def shape(n,p,s,yaw,mat,collision=False):
    a=actor(unreal.StaticMeshActor,n,p,yaw)
    c=a.static_mesh_component
    c.set_static_mesh(CUBE);c.set_material(0,M[mat])
    c.set_collision_profile_name("BlockAll" if collision else "NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if collision else unreal.CollisionEnabled.NO_COLLISION)
    if not collision:put(c,"cast_shadow",False)
    a.set_actor_scale3d(unreal.Vector(*(v*.01 for v in s)))
    return a
def text(n,txt,p,yaw,size):
    a=actor(unreal.TextRenderActor,n,p,yaw)
    c=a.get_component_by_class(unreal.TextRenderComponent)
    c.set_text(str(txt));c.set_world_size(size)
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_text_render_color(unreal.Color(48,41,33,255))
    enum=type(c.get_editor_property("vertical_alignment"))
    center=getattr(enum,"EVRTA_TEXT_CENTER",None)
    if center is not None:c.set_vertical_alignment(center)
    else:
        o,_=a.get_actor_bounds(False)
        a.set_actor_location(unreal.Vector(p[0],p[1],p[2]+p[2]-o.z),False,True)
    return a
def badge(n,flat,xyz,yaw):
    r=math.radians(yaw)
    shape(n+" enamel",xyz,(2.2,21,14),yaw,"porcelain")
    text(n+" number",flat,(xyz[0]+1.6*math.cos(r),xyz[1]+1.6*math.sin(r),xyz[2]),yaw,11.2)
def closed(flat,p,yaw,style,hinge):
    x,y,z=p;r=math.radians(yaw)
    co=math.cos(r);si=math.sin(r)
    at=lambda depth,u,h:(x+depth*co-u*si,y+depth*si+u*co,z+h)
    n="Flat %02d -"%flat
    backing=shape(n+" closed leaf",at(3.4,0,102.75),(6,94,205.5),yaw,style)
    put(backing,"tags",[unreal.Name("RayonNeighborDoor")])
    c=backing.static_mesh_component
    put(c,"cast_shadow",True)
    for side in (-1,1):
        shape(n+" painted jamb",at(5.0,side*47.7,104.5),(8.5,3.5,209),yaw,"darkwood")
    shape(n+" painted lintel",at(5.0,0,208.25),(8.5,99,5.5),yaw,"darkwood")
    if style in ("lacquer","oldwood"):
        for h,hh in ((66,54),(148,73)):
            shape(n+" shallow timber field",at(6.65,0,h),(0.4,78,hh),yaw,"oldwood" if style=="lacquer" else "lacquer")
    else:
        shape(n+" flat pressed kick plate",at(6.75,0,14),(0.75,77,15),yaw,"oldwood")
    for h in (37,166):
        shape(n+" small hinge cover",at(6.8,45*hinge,h),(2.1,3.3,8.0),yaw,"oxide")
    shape(n+" lock escutcheon",at(7,-36*hinge,99),(2.3,5.0,16),yaw,"black")
    shape(n+" lever",at(10,-31.8*hinge,104),(5.0,13.7,3.4),yaw,"oxide")
    shape(n+" looking glass",at(7.0,0,153),(1.7,2.5,2.5),yaw,"oxide")
    badge(n+" apartment badge",flat,at(7.7,0,174),yaw)
def align_badge(a,f):
    z=(f-1)*270
    plaque=a["Landing - F%d number enamel backing"%f]
    number=a["Landing - F%d porcelain floor numeral"%f]
    plaque.set_actor_location(unreal.Vector(197,310,z+157),False,True)
    c=number.get_component_by_class(unreal.TextRenderComponent)
    enum=type(c.get_editor_property("vertical_alignment"))
    center=getattr(enum,"EVRTA_TEXT_CENTER",None)
    if center is not None:c.set_vertical_alignment(center)
    number.set_actor_location(unreal.Vector(197,307.2,z+157),False,True)
    o,e=number.get_actor_bounds(False)
    dz=z+157-o.z
    if abs(dz)>0.15:number.set_actor_location(unreal.Vector(197,307.2,z+157+dz),False,True)
    o,_=number.get_actor_bounds(False)
    need(abs(o.z-(z+157))<.8,"Floor number center outside plaque")
    unreal.log("RAYON_FLOOR_PLAQUE_CENTER floor=%d offset_z=%.2f"%(f,o.z-z-157))
def run():
    global CUBE,M
    need(unreal.EditorLevelLibrary.load_level(MAP),"Open verified apartment")
    CUBE=need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Engine cube")
    M={n:need(unreal.load_asset(P+n),n) for n in
       ("plaster","lacquer","oldwood","darkwood","blue","porcelain","oxide","black","paint")}
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    need("Flat 21 - closed leaf" not in a,"Refusing to duplicate flat doors")
    # Keep ground vestibule exit clear, add only the blind first-floor west section.
    shape("First-floor west structure behind apartments",(0,13,125),(22,216,250),0,"plaster",True)
    for f in range(1,6):
        z=(f-1)*270
        align_badge(a,f)
        first=17+4*(f-1)
        closed(first,(105,-95,z),90,("lacquer","paint","oldwood")[f%3],1)
        closed(first+1,(104,315,z),-90,("oldwood","blue","lacquer")[f%3],-1)
        if f==1:
            closed(first+2,(-210,221,z),0,"oldwood",1)
        else:
            closed(first+2,(11,191,z),0,("blue","oldwood","paint")[f%3],1)
        if f==2:
            # On the landing wall where the opening leaf cannot cover it.
            badge("Flat 24 - entrance badge",24,(12,90,z+174),0)
        else:
            old=a.get("Closed upper flat F%02d"%f)
            if old:need(unreal.EditorLevelLibrary.destroy_actor(old),"Remove single-door placeholder")
            closed(first+3,(11,0,z),0,("blue","oldwood","lacquer")[f%3],-1)
    entries=unreal.GameplayStatics.get_all_actors_with_tag(unreal.EditorLevelLibrary.get_editor_world(),unreal.Name("RayonNeighborDoor"))
    need(len(entries)==19,"Expected 19 closed neighbours, got %d"%len(entries))
    need(unreal.EditorLevelLibrary.save_current_level(),"Save mirrored four-flat landings")
    unreal.log("RAYON_FOUR_FLATS_PASS 20 entries numbered 17-36 including hero flat 24")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
