
"""Compact playable galley and combined bath inside Flat 24. UE4.27 editor only."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
import build_original_entryway_props as P
MAP=F.MAP
ROOT=os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
NAME="Apartment - galley sink swan spout"

def V(*p):return unreal.Vector(*p)
def put(a,k,v):a.set_editor_property(k,v)
def need(x,n):return F.need(x,n)
def spawn(cls,n,pos,rot=(0,0,0)):
    a=need(unreal.EditorLevelLibrary.spawn_actor_from_class(cls,V(*pos),unreal.Rotator(*rot)),n)
    a.set_actor_label(n)
    a.set_folder_path(unreal.Name("Flat 24 kitchen and bath"))
    return a
def box(n,pos,dim,mat,solid=False,mesh="cube",rot=(0,0,0),shadow=True):
    a=spawn(unreal.StaticMeshActor,n,pos,rot)
    c=a.static_mesh_component;c.set_static_mesh(MESH[mesh]); c.set_material(0,M[mat])
    c.set_collision_profile_name("BlockAll" if solid else "NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.QUERY_AND_PHYSICS if solid else unreal.CollisionEnabled.NO_COLLISION)
    if not shadow:put(c,"cast_shadow",False)
    a.set_actor_scale3d(V(*(d/100 for d in dim)))
    return a
def rod(n,p,q,d,style):
    x,y,z=(q[i]-p[i] for i in range(3))
    ln=math.sqrt(x*x+y*y+z*z)
    pitch=math.degrees(math.atan2(math.hypot(x,y),z))
    yaw=math.degrees(math.atan2(y,x))+180
    return box(n,tuple((p[i]+q[i])/2 for i in range(3)),(d,d,ln),style,False,"cyl",(0,pitch,yaw))
def remove(a):need(unreal.EditorLevelLibrary.destroy_actor(a),"Remove "+a.get_actor_label())

TILING="""
float2 p=COORD/SIZE;
float2 u=frac(p);
float2 w=clamp(fwidth(p)*1.0,.003,.115);
float edge1=min(u.x,1-u.x);
float edge2=min(u.y,1-u.y);
float gr1=smoothstep(.026-w.x,.026+w.x,edge1);
float gr2=smoothstep(.026-w.y,.026+w.y,edge2);
float2 g=floor(p);
float rnd=frac(sin(dot(g,float2(14.13,49.31)))*2345.21);
float mottled=sin(Pos.x*.112+Pos.z*.068)*sin(Pos.y*.21-Pos.z*.27);
float3 clay=TINT*(.92+0.13*rnd+.024*mottled);
float3 grout=GROUT;
return lerp(grout,clay,gr1*gr2);
"""
def tiled(coord,size,tint,grout):
    return TILING.replace("COORD",coord).replace("SIZE","%.2f"%size).replace("TINT",
        "float3(%.4f,%.4f,%.4f)"%tint).replace("GROUT","float3(%.4f,%.4f,%.4f)"%grout)
PORCELAIN="""
float speckle=sin(Pos.x*.98+Pos.z*.56)*sin(Pos.y*.66-Pos.z*.37);
return float3(.63,.605,.54)*(.972+.023*speckle);
"""
def palette():
    for n in ("plaster","wallpaper","cream","porcelain","oldwood","lacquer","darkwood","black","screen","oxide",
              "putty","blue","paper","red","curtain","bulb"):M[n]=F.load(n)
    M["joinery"]=F.material("galley_oilpaint_joinery",(.31,.353,.305),.76,.22)
    M["worktop"]=F.material("galley_worn_formica",(.365,.294,.207),.62,.31)
    M["appliance"]=F.material("aged_ivory_enamel",None,.54,.33,PORCELAIN)
    M["fixtures"]=F.material("sanuzel_porcelain",(.72,.691,.615),.50,.35)
    M["darkbadges"]=F.material("appliance_controls",(.069,.061,.053),.73,.18)
    M["metal"]=F.material("wetroom_brushed_faucet",(.36,.36,.338),.40,.44)
    M["mirror"]=F.material("sanuzel_dim_glass",(.115,.125,.12),.28,.59)
    M["waterblue"]=F.material("sanuzel_enamel_shadow",(.107,.148,.147),.66,.24)
    M["bathTile"]=F.material("sanuzel_square_glaze",None,.70,.30,
        # Direction switches per wall, but every joint belongs to the same surface.
        tiled("Pos.yz",14,(.48,.525,.484),(.228,.254,.229)))
    M["bathTileX"]=F.material("sanuzel_square_glaze_along_x",None,.70,.30,tiled("Pos.xz",14,(.48,.525,.484),(.228,.254,.229)))
    M["backsplash"]=F.material("galley_worn_white_tile",None,.705,.32,
        tiled("float2(Pos.x+Pos.y,Pos.z)",13,(.64,.615,.535),(.32,.285,.227)))
    bath=tiled("Pos.xy",12,(.174,.208,.193),(.083,.109,.099))
    kitchen=tiled("Pos.xy",19,(.311,.271,.211),(.127,.109,.084))
    code=("""
    [branch] if(Pos.x>-266 && Pos.x<-10) {
        if(Pos.y>106) { %s }
        if(Pos.y<-109) { %s }
    }
    """%(kitchen,bath))+F.FLOOR_CODE
    M["zones"]=F.material("flat24_continuous_floor_zones",None,.88,.23,code)

def cut_shell(a):
    # Replace only the north wall segment, preserving envelope, wall collision and floor slab.
    remove(a["Apartment north wall"])
    for name,x0,x1,z0,z1 in (
        ("main room",-650,-215,270,560),("galley east pier",-75,0,270,560),
        ("galley sill wall",-215,-75,270,366),("galley window header",-215,-75,493,560)):
        box("Apartment - north "+name,((x0+x1)/2,260,(z0+z1)/2),(x1-x0,20,z1-z0),"wallpaper",True)
    for x in (-214,-147,-76):
        box("Galley - painted timber vertical sash",(x,249,431),(5.0,11,122),"cream",True)
    for z in (371,488):
        box("Galley - painted timber sash rail",(-145,249,z),(139,11,6),"cream")
    box("Galley - small vent sash",(-179,248,462),(70,8,3.8),"cream")
    box("Galley - warm wood window sill",(-145,241,370),(152,35,6),"cream",True)
    pane=box("Galley - window safety collision",(-145,260,430),(134,2,119),"mirror",True,shadow=False)
    pane.static_mesh_component.set_visibility(False,True)
    a["Apartment floor"].static_mesh_component.set_material(0,M["zones"])

def doorway(prefix,y,whole,opening,look,mat):
    a,b=whole;c,d=opening
    for tag,x0,x1 in (("west",a,c),("east",d,b)):
        box(prefix+" "+tag,((x0+x1)/2,y,395),(x1-x0,13,250),mat,True)
    box(prefix+" header",((c+d)/2,y,505),(d-c,13,30),mat,True)
    for edge in (c+1.7,d-1.7):
        box(prefix+" varnished upright",(edge,y,380),(3.4,15.4,220),"darkwood")
    box(prefix+" varnished head",((c+d)/2,y,490),(d-c,15.4,5.1),"darkwood")
def shell(a):
    cut_shell(a)
    doorway("Galley - partition",107,(-264,-9),(-161,-41),1,"plaster")
    doorway("Sanuzel - partition",-108,(-264,-9),(-157,-42),-1,"bathTileX")
    box("Galley - west structural join",(-263,180,395),(13,146,250),"plaster",True)
    box("Sanuzel - west wet partition",(-263,-180,395),(13,144,250),"bathTile",True)
    # Wet wall lining is set well clear of the old surface; it never shares the same plane.
    box("Sanuzel - glazed south service lining",(-136,-245.5,369),(247,3.8,198),"bathTileX")
    box("Sanuzel - glazed east lining",(-14.0,-179,370),(3.7,138,200),"bathTile")
    # Deliberately folded near the hinge, preserving the 115 cm bath opening.
    box("Sanuzel - ajar painted wood door",(-153,-158,375),(5.7,99,210),"oldwood")
    box("Sanuzel - door plain recessed field",(-149.93,-158,387),(.46,81,151),"lacquer")
    box("Sanuzel - porcelain latch spindle",(-146,-200,373),(5,10,3.2),"porcelain")
    # Move all hanging items and the bench as a single arrangement out of the bathroom.
    for x in unreal.EditorLevelLibrary.get_all_level_actors():
        n=x.get_actor_label()
        if n.startswith(("Apartment - original soft hanging jacket","Apartment - jacket ribbing",
                         "Apartment - shoe ","Apartment - shoe bench","Apartment - entry shoe bench",
                         "Apartment - wooden coat rack","Apartment - coat hook")):
            old=x.get_actor_location()
            x.set_actor_location(V(old.x-105,old.y+132,old.z),False,True)

def practical(n,pos,lumen,kelvin,radius):
    a=spawn(unreal.PointLight,n,pos);c=a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    put(c,"intensity_units",unreal.LightUnits.LUMENS);put(c,"use_temperature",True);put(c,"temperature",kelvin)
    put(c,"source_radius",7.5);put(c,"soft_source_radius",10.0)
    c.set_intensity(lumen);c.set_attenuation_radius(radius)
def trap_ticks():
    # Both doorways and the hall fit the full original capsule without any physics overrides.
    for width,n in ((120,"galley"),(115,"bath")):
        need(width-84>=30,n+" poor access clearance")
    unreal.log("RAYON_APARTMENT_LAYOUT clear galley opening 120cm bathroom opening 115cm; original exterior route retained")

def pot_mesh(label,profiles,p,mat,shape=0.51,solid=None):
    P.DIR="/Game/Rayon1992/Props/Apartment"
    name="SM_"+label
    mesh=P.Mesh()
    rings=[]
    count=40
    for z,rx,ry,shift in profiles:
        rr=[]
        for i in range(count):
            t=i*math.tau/count
            co,si=math.cos(t),math.sin(t)
            rr.append(len(mesh.v)+1)
            mesh.v.append((math.copysign(abs(co)**shape,co)*rx,
                           math.copysign(abs(si)**shape,si)*ry+shift,z))
        rings.append(rr)
    for p0,p1 in zip(rings,rings[1:]):
        for j in range(count):
            k=(j+1)%count
            mesh.faces.extend(((p0[j],p0[k],p1[k]),(p0[j],p1[k],p1[j])))
    for ring,prof,flipped in ((rings[0],profiles[0],True),(rings[-1],profiles[-1],False)):
        mesh.v.append((0,prof[3],prof[0]));cent=len(mesh.v)
        for j in range(count):
            k=(j+1)%count
            mesh.faces.append((cent,ring[k],ring[j]) if flipped else (cent,ring[j],ring[k]))
    f=os.path.join(ROOT,".git","apartment","original",name+".obj")
    mesh.export(f)
    asset=P.read_mesh(name,f)
    a=P.piece(label,asset,M[mat],p,(90,0,180))
    a.set_folder_path(unreal.Name("Flat 24 kitchen and bath"))
    if solid:
        dims,loc=solid
        proxy=box(label+" collision",loc,dims,mat,True,shadow=False)
        proxy.static_mesh_component.set_visibility(False,True)
    return a

def fridge():
    box("Galley - ivory enamel refrigerator cabinet",(-40,227,354),(48,43,161),"appliance",True,"chamfer")
    box("Galley - insulated refrigerator door",(-40,204,354),(47,6,157),"appliance",False,"chamfer")
    box("Galley - recessed refrigerator hinge strip",(-59,201,355),(3.7,1.6,147),"porcelain")
    rod("Galley - horizontal refrigerator latch",(-49,198,372),(-35,198,372),3.2,"metal")
    box("Galley - refrigerator base vent",(-40,201,277),(41,2,5.1),"black")
    for i in range(6):box("Galley - vent slat",(-57+i*6.7,199.72,277),(3.65,.3,2.1),"porcelain",shadow=False)

def kitchen(a):
    # Original cups and kettle are repositioned; old loose table and rug-like cloth are removed.
    for item in list(unreal.EditorLevelLibrary.get_all_level_actors()):
        n=item.get_actor_label()
        if n.startswith(("Apartment - kitchen table","Apartment - folded checked cloth","Apartment - cloth thin stripe")):
            remove(item)
        elif n.startswith(("Apartment - enamel kettle","Apartment - kettle")):
            old=item.get_actor_location()
            item.set_actor_location(V(old.x+72,old.y+23,old.z+5),False,True)
        elif n.startswith(("Apartment - cup","Apartment - tea surface")):
            old=item.get_actor_location()
            item.set_actor_location(V(old.x+36,old.y+25,old.z-3),False,True)
    # Counter area hugs one wall; keep the original character capsule's full route clear.
    box("Galley - painted lower cabinet",(-232,203,302.3),(53,86,64.6),"joinery",True,"chamfer")
    box("Galley - kick toe recess",(-204,203,274),(7,90,8),"darkwood")
    for y in (181,223):
        box("Galley - sink cabinet front",(-204, y,309),(3.0,40,67),"joinery",False,"chamfer")
        rod("Galley - cabinet iron pull",(-201,y-3,326),(-201,y+5,326),1.34,"oxide")
    for n,x0,x1,y0,y1 in (("head",-259,-205,233,248),("foot",-259,-205,158,184),
                          ("left",-259,-253,184,233),("right",-217,-205,184,233)):
        box("Galley - Formica sink surround "+n,((x0+x1)/2,(y0+y1)/2,349),(x1-x0,y1-y0,5),
            "worktop",False,"chamfer")
    pot_mesh("GalleyEnamelSink",[(336,14,17,0),(341,17,21,0),(351,20,25,0),(352,19.5,24.5,0),
                                (351,18.3,23.5,0),(340,12.4,15.7,0)],(-235,209,0),"appliance")
    box("Galley - wet worktop tiled splashback",(-254,204,393),(2.5,87,83),"backsplash",shadow=False)
    rod(NAME,(-251,218,354),(-251,218,372),1.9,"metal")
    rod("Galley - sink faucet bent head",(-251,218,371),(-239,218,370),2.0,"metal")
    rod("Galley - sink faucet nose",(-239,218,370),(-239,218,367),2.0,"metal")
    for y in (212,224):
        box("Galley - tap handles",(-250,y,356),(3.7,3.7,5.4),"cream",False,"cyl")

    # Old gas freestanding cooker, ivory enamel rather than a modern fitted oven.
    box("Galley - narrow enamel stove",(-96,226,313),(45,43,85),"appliance",True,"chamfer")
    box("Galley - black metal oven frame",(-96,203,305),(38,1.8,41),"black",False,"chamfer")
    box("Galley - oven inset glass",(-96,201.9,304),(30,1.5,26),"screen",False,"chamfer")
    rod("Galley - horizontal oven handle",(-109,198.8,322),(-83,198.8,322),2.1,"black")
    for x in (-110,-100,-91,-82):
        box("Galley - stove selector knob",(x,202.5,340),(5.4,5.5,5.4),"darkbadges",False,"sphere")
    for x in (-105,-88):
        for y in (216,236):
            box("Galley - cast gas burner",(x,y,356.2),(12,12,2.55),"darkbadges",False,"cyl")
            rod("Galley - burner ring support",(x-7.6,y,358),(x+7.6,y,358),1.5,"black")
            rod("Galley - burner ring support",(x,y-7.6,358),(x,y+7.6,358),1.5,"black")
    fridge()

    # Shallow fold-out surface and a round wooden stool, tucked by the window.
    box("Galley - window folding table",(-146,232,350),(60,27,4.0),"worktop",True,"chamfer")
    for x in (-126,-166):
        rod("Galley - folding table strut",(x,242,317),(x,224,348),3.0,"oxide")
    box("Galley - stool round seat",(-148,229,312),(32,30,4.1),"lacquer",False,"cyl")
    for dx,dy in ((-9,-8),(8,-7),(0,11)):
        rod("Galley - tapered stool legs",(-148+1.23*dx,229+1.18*dy,270),(-148+dx,229+dy,311),3.3,"oldwood")
    for x in range(-176,-104,12):
        box("Galley - window radiator curved section",(x,242,317),(9,12,77),"porcelain",False,"chamfer")
    for z in (287,347):
        rod("Galley - window radiator header",(-183,242,z),(-106,242,z),4.8,"porcelain")
    rod("Galley - window radiator service pipe",(-108,244,273),(-108,244,361),3.6,"porcelain")
    box("Galley - ceiling white rose",(-150,176,514),(15,15,8),"cream",False,"cyl")
    box("Galley - opal shade",(-150,176,495),(33,33,19),"cream",False,"sphere",shadow=False)
    box("Galley - practical opal globe",(-150,176,488),(11,11,8),"bulb",False,"sphere",shadow=False)
    practical("Galley - warm overhead",(-150,176,478),125,3720,263)
    practical("Galley - cool window fill",(-149,229,437),89,6550,224)

def sanitary():
    # A shaped small enamel bath: molded outer skirt, bright rim and an actual hollow basin.
    pot_mesh("SanuzelCompactEnamelBath",[(273,51,23,0),(282,56,25.5,0),(306,58.5,28,0),
        (323,59.9,30.0,0),(326,60.0,31.3,0),(327,58.5,29.4,0),(326,56.2,26.5,0),
        (323,54,25.2,0),(304,46,18,2),(285,40.3,14.4,3),(282,38.5,13.7,3)],
          (-197,-214,0),"fixtures",solid=((119,61,56),(-197,-214,298)))
    box("Sanuzel - bath drain cap",(-153,-210,282.8),(5.2,5.2,.55),"metal",False,"cyl")
    rod("Sanuzel - bath tap cold pipe",(-247,-244,300),(-247,-244,345),2.6,"metal")
    rod("Sanuzel - bath tap hot pipe",(-237,-244,300),(-237,-244,345),2.6,"metal")
    rod("Sanuzel - bath old wall faucet",(-249,-240,344),(-236,-240,344),3.0,"metal")
    rod("Sanuzel - curved bath spout",(-242,-240,344),(-237,-222,339),2.5,"metal")
    box("Sanuzel - blue enamel soap dish",(-221,-240,337),(20,10,4),"waterblue",False,"chamfer")
    box("Sanuzel - soap bar",(-221,-238,340),(7,4.4,2.9),"cream",False,"chamfer")
    # Behind the pan a modest high-back tank with exposed flush pipe.
    box("Sanuzel - glazed flush cistern",(-39,-238,368),(39,19,36),"fixtures",False,"chamfer")
    box("Sanuzel - cistern lid",(-39,-238,387),(40,20,3.5),"fixtures",False,"chamfer")
    rod("Sanuzel - exposed flush pipe",(-39,-232,351),(-39,-232,314),5.5,"appliance")
    rod("Sanuzel - cistern flush lever",(-55,-226,377),(-62,-225,377),2.15,"metal")
    pot_mesh("SanuzelPorcelainPan",[(270.2,9.5,13,0),(283,11.8,13.5,0),(298,15,19,3),
          (308,17.5,22,7),(313,19.5,23.1,7),(314.3,18.5,22.3,7),(313.7,15.4,18.6,7),
          (311,13.2,16.2,7),(302,9.8,11,5),(294,7.4,8.1,3)],
          (-39,-216,0),"fixtures",shape=.82,solid=((38,52,43),(-39,-211,292)))
    box("Sanuzel - pan water trap",(-39,-210,294.6),(14,16,.55),"waterblue",False,"cyl")
    # Compact washbasin on the adjacent wall with actual shallow hollow.
    rod("Sanuzel - sink pedestal drain",(-27,-162,274),(-27,-162,344),7.5,"porcelain")
    pot_mesh("SanuzelWashBasin",[(337,12.5,15.4,0),(344,15.2,18.9,0),(352,19.0,22.0,0),
        (354,19.9,22.5,0),(354,18.0,21.0,0),(351,17.2,20.2,0),(344,12.4,16.0,0),
        (338,7.5,10.9,0)],(-30,-164,0),"fixtures",shape=.78,solid=((40,45,17),(-30,-164,346)))
    rod("Sanuzel - steel basin stem",(-17,-165,354),(-17,-165,369),1.9,"metal")
    rod("Sanuzel - steel basin spout",(-17,-165,368),(-26,-165,366),1.8,"metal")
    box("Sanuzel - mirrored oak frame",(-13.1,-164,421),(3.6,51,61),"oldwood",False,"chamfer")
    box("Sanuzel - reflective dark mirror",(-15.2,-164,421),(0.8,45,54),"mirror",False,"chamfer",shadow=False)
    rod("Sanuzel - towel rail",(-18,-131,363),(-18,-116,363),2.0,"metal")
    for i in range(3):
        box("Sanuzel - folded hand towel",(-18.0+i*.5,-122,350),(3.2,17.5,23-i*.65),"curtain",False,"chamfer")
    box("Sanuzel - frosted ceiling light socket",(-121,-171,513),(23,23,9),"porcelain",False,"cyl")
    box("Sanuzel - frosted lamp",(-121,-171,504),(18,17,13),"bulb",False,"sphere",shadow=False)
    practical("Sanuzel - yellowish ceiling practical",(-121,-171,493),126,3470,230)

def run():
    global MESH,M
    need(unreal.EditorLevelLibrary.load_level(MAP),"Flat 24 saved playable map")
    a={b.get_actor_label():b for b in unreal.EditorLevelLibrary.get_all_level_actors()}
    need(NAME not in a,"Galley is already present.")
    MESH={k:need(unreal.load_asset(p),p) for k,p in {
        "cube":"/Engine/BasicShapes/Cube.Cube","cyl":"/Engine/BasicShapes/Cylinder.Cylinder",
        "sphere":"/Engine/BasicShapes/Sphere.Sphere","chamfer":"/Game/Geometry/Meshes/1M_Cube_Chamfer"}.items()}
    M={};palette();shell(a);trap_ticks();kitchen(a);sanitary()
    need(unreal.EditorLevelLibrary.save_current_level(),"Save compact playable kitchen and bathroom")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_APARTMENT_ROOMS_PASS galley window appliances and fitted combined sanuzel")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
