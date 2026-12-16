"""Author the apartment/landing art pass from local hinged walk-up 60b28bb.

Run from UE4.27's editor Python (not the bare commandlet). No asset imports.
The map is saved only after geometry and lighting authoring complete.
"""
import math
import traceback
import unreal

LEVEL = "/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
DIR = "/Game/Rayon1992/Materials/WalkupArt"
E = unreal.MaterialEditingLibrary
LIB = unreal.EditorAssetLibrary
MARK = "ART Apartment fitted pendant"
GROUPS = ("Apartment -", "Landing -", "Outside -")

def insist(obj, reason):
    if not obj:
        raise RuntimeError(reason)
    return obj

def setp(obj, key, value):
    obj.set_editor_property(key, value)

def material(name, rgb, rough=0.85, emission=0, opacity=None, code=None):
    path = DIR + "/" + name
    m = LIB.load_asset(path) if LIB.does_asset_exist(path) else insist(
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, DIR, unreal.Material, unreal.MaterialFactoryNew()), name)
    E.delete_all_material_expressions(m)
    tint = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -520, 0)
    setp(tint, "constant", unreal.LinearColor(*rgb, 1))
    output = tint
    if code:
        output = E.create_material_expression(m, unreal.MaterialExpressionCustom, -160, 0)
        setp(output, "code", code)
        setp(output, "output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        args = []
        for n in ("Tint", "Pos"):
            a = unreal.CustomInput()
            setp(a, "input_name", unreal.Name(n))
            args.append(a)
        setp(output, "inputs", args)
        pos = E.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -520, 143)
        insist(E.connect_material_expressions(tint, "", output, "Tint"), "Tint material input")
        insist(E.connect_material_expressions(pos, "", output, "Pos"), "Position material input")
    E.connect_material_property(output, "", unreal.MaterialProperty.MP_BASE_COLOR)
    r = E.create_material_expression(m, unreal.MaterialExpressionConstant, -520, 282)
    setp(r, "r", rough)
    E.connect_material_property(r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    if emission:
        c = E.create_material_expression(m, unreal.MaterialExpressionConstant3Vector, -520, 404)
        setp(c, "constant", unreal.LinearColor(*(v * emission for v in rgb), 1))
        E.connect_material_property(c, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    if opacity is not None:
        setp(m, "blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
        setp(m, "two_sided", True)
        op = E.create_material_expression(m, unreal.MaterialExpressionConstant, -520, 523)
        setp(op, "r", opacity)
        E.connect_material_property(op, "", unreal.MaterialProperty.MP_OPACITY)
    E.recompile_material(m)
    insist(LIB.save_loaded_asset(m, False), "Save " + path)
    return m

def spawn(cls, name, xyz, angles=(0, 0, 0)):
    a = insist(unreal.EditorLevelLibrary.spawn_actor_from_class(
        cls, unreal.Vector(*xyz), unreal.Rotator(*angles)), name)
    a.set_actor_label(name)
    for prefix in GROUPS:
        if name.startswith(prefix):
            a.set_folder_path(unreal.Name(prefix[:-2] + " dressing"))
            break
    return a

def shape(name, xyz, size, style, rotation=(0, 0, 0), solid=False, mesh="cube"):
    a = spawn(unreal.StaticMeshActor, name, xyz, rotation)
    c = a.static_mesh_component
    c.set_static_mesh(MESH[mesh])
    c.set_material(0, M[style] if isinstance(style,str) else style)
    if not solid:
        c.set_collision_profile_name("NoCollision")
        c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    a.set_actor_scale3d(unreal.Vector(*(float(v)/100 for v in size)))
    return a

def box(name, xyz, size, style, yaw=0, solid=False):
    return shape(name, xyz, size, style, (0,0,yaw), solid)

def rod(name, p, q, d, style, solid=False):
    x, y, z = (q[i]-p[i] for i in range(3))
    length = math.sqrt(x*x+y*y+z*z)
    roll = 0
    pitch = math.degrees(math.atan2(math.hypot(x,y),z))
    # Local +Z maps opposite local horizontal X for a positive Unreal pitch.
    yaw = math.degrees(math.atan2(y,x)) + 180
    return shape(name, tuple((p[i]+q[i])*0.5 for i in range(3)),
                 (d,d,length), style, (roll,pitch,yaw), solid, "cylinder")

def changed(actor, material_key):
    actor.static_mesh_component.set_material(0, M[material_key])

def remove(actor):
    insist(unreal.EditorLevelLibrary.destroy_actor(actor), actor.get_actor_label())

def point(name, xyz, kelvin, lumens, radius, shadow=True):
    a = spawn(unreal.PointLight,name,xyz)
    c = a.get_component_by_class(unreal.PointLightComponent)
    c.set_mobility(unreal.ComponentMobility.MOVABLE)
    setp(c, "intensity_units", unreal.LightUnits.LUMENS)
    setp(c, "use_temperature", True)
    setp(c, "temperature", kelvin)
    setp(c, "source_radius", 3.5)
    setp(c, "cast_shadows", shadow)
    c.set_intensity(lumens)
    c.set_attenuation_radius(radius)
    return a

def text(name, value, xyz, yaw, size, rgb):
    a = spawn(unreal.TextRenderActor,name,xyz,(0,0,yaw))
    c = a.get_component_by_class(unreal.TextRenderComponent)
    c.set_text(value)
    c.set_world_size(size)
    c.set_horizontal_alignment(unreal.HorizTextAligment.EHTA_CENTER)
    c.set_text_render_color(unreal.Color(rgb[0],rgb[1],rgb[2],255))
    return a

def stub(name, x, y, z, angle):
    rad = math.radians(angle)
    dx,dy = math.cos(rad),math.sin(rad)
    p = lambda t:(x+dx*t,y+dy*t,z+0.45)
    rod(name+" paper",p(0),p(1.7),.68,"paper")
    rod(name+" ochre filter",p(1.7),p(2.6),.66,"filter")
    rod(name+" ash",p(-.35),p(0),.55,"ash")

# Low-contrast centimeter scale detail, no external images or materials.
PLASTER = """
float field = sin(Pos.x*0.047+Pos.z*0.05)*sin(Pos.y*0.032-Pos.z*0.073);
float grain = sin(Pos.x*0.56+Pos.z*1.21)*sin(Pos.y*0.68+Pos.z*0.36);
return Tint*(0.94 + 0.13*field + 0.045*grain);
"""
WALLPAPER = """
float lane = Pos.x+Pos.y;
float u = frac(lane/10.5);
float stripe = smoothstep(0.04,0.12,u)*(1-smoothstep(0.16,0.26,u));
float petal = pow(saturate(0.5+0.5*cos(lane*0.598)*cos(Pos.z*0.42)),9);
float weave = sin(lane*0.19+Pos.z*0.07)*0.035;
return Tint*(0.91+0.08*stripe-0.18*petal+weave);
"""
PARQUET = """
float2 tile = Pos.xy/24;
float2 cell = floor(tile);
float2 uv = frac(tile);
float rot = fmod(abs(cell.x+cell.y),2.0);
float2 lay = lerp(uv, uv.yx, rot);
float plank = floor(lay.y*4);
float seam = smoothstep(0.019,0.05,min(frac(lay.y*4),1-frac(lay.y*4)));
float edge = smoothstep(0.006,0.023,min(lay.x,1-lay.x));
float variation = frac(sin(dot(cell,float2(17.91,31.72))+plank*6.38)*1351.158);
float grain = sin(lay.y*180+sin(lay.x*11)*2)*0.042;
return Tint*(0.72+0.25*variation+grain)*(0.66+0.34*seam*edge);
"""

def palette():
    LIB.make_directory(DIR)
    colors = {
        "wallpaper": ((.46,.36,.25),.91,0,None,WALLPAPER),
        "parquet": ((.28,.135,.050),.58,0,None,PARQUET),
        "plaster": ((.47,.40,.32),.93,0,None,PLASTER),
        "paint": ((.125,.175,.149),.75,0,None,PLASTER),
        "cement": ((.216,.200,.171),.94,0,None,PLASTER),
        "earth": ((.16,.155,.091),.96,0,None,PLASTER),
        "asphalt": ((.108,.109,.104),.91,0,None,PLASTER),
        "lacquer": ((.241,.129,.054),.54),
        "oldwood": ((.141,.088,.054),.77),
        "darkwood": ((.070,.040,.026),.68),
        "fabric": ((.32,.132,.096),.92,0,None,PLASTER),
        "seam": ((.17,.071,.053),.96),
        "curtain": ((.60,.53,.408),.90),
        "rugred": ((.232,.057,.044),.93,0,None,PLASTER),
        "rugink": ((.066,.062,.054),.96),
        "ruggold": ((.395,.266,.116),.93),
        "porcelain": ((.53,.47,.357),.70),
        "cream": ((.67,.61,.475),.73),
        "bulb": ((.94,.76,.53),.55,1.9),
        "glass": ((.59,.66,.68),.22,0,.085),
        "screen": ((.022,.032,.029),.29),
        "black": ((.036,.031,.026),.71),
        "blue": ((.11,.175,.20),.77),
        "paper": ((.60,.52,.37),.92),
        "filter": ((.48,.232,.078),.91),
        "ash": ((.070,.063,.050),.94),
        "oxide": ((.121,.066,.044),.87),
        "red": ((.39,.075,.047),.57),
        "putty": ((.29,.252,.214),.84),
    }
    for key, params in colors.items():
        M[key] = material("M_Art_" + key, *params)

def apartment(a):
    for n in ("Apartment ceiling light","Apartment back wall","Hall sign board","Apartment number 24",
              "Route stripe 00","Route stripe 01","Route stripe 02"):
        remove(a[n])
    changed(a["Apartment floor"],"parquet")
    for n in ("Apartment north wall","Apartment south wall","Door wall north","Door wall south","Door lintel"):
        changed(a[n],"wallpaper")
    a["Apartment ceiling canopy"].set_actor_location(unreal.Vector(-324,0,530),False,True)
    a["Apartment ceiling canopy"].set_actor_scale3d(unreal.Vector(6.52,5.08,.20))
    changed(a["Apartment ceiling canopy"],"plaster")

    # Cut a real opening in the old opaque wall and retain a blocking glass pane.
    wx, lo, hi, sill, head = -650, -93, 135, 365, 508
    for label,y0,y1,z0,z1 in (("lower",-260,260,270,sill),("header",-260,260,head,544),
                                ("left",-260,lo,sill,head),("right",hi,260,sill,head)):
        box("Apartment - window wall "+label,(wx,(y0+y1)/2,(z0+z1)/2),(20,y1-y0,z1-z0),"wallpaper",solid=True)
    box("Apartment - window sill",(-632,21,366),(50,252,9),"cream",solid=True)
    for y in (lo,18,hi):
        box("Apartment - painted timber mullion",(-638,y,438),(12,6,142),"cream",solid=True)
    for z in (373,504):
        box("Apartment - painted timber sash",(-638,21,z),(12,232,7),"cream")
    box("Apartment - opening sash crosspiece",(-637,77,466),(9,112,4),"cream")
    box("Apartment - safety glass pane",(-646,21,437),(2,222,128),"glass",solid=True)
    rod("Apartment - curtain rail",(-603,-125,518),(-603,164,518),2.6,"darkwood")
    for side in (-1,1):
        for i in range(10):
            y=(20+side*(85+i*5.2))
            x=-615+(i%3)*1.8
            box("Apartment - gathered curtain pleat",(x,y,439),(6.1,5.5,145-(i%3)*1.2),"curtain")
    # The radiator sits beneath the inset sash with pipework exposed.
    for y in range(-65,112,14):
        shape("Apartment - cast iron radiator fin",(-626,y,316),(16,11,74),"porcelain",mesh="chamfer")
    for z in (288,345):
        rod("Apartment - radiator header",(-626,-76,z),(-626,112,z),7,"porcelain")
    rod("Apartment - heating riser",(-624,133,271),(-624,133,536),4.3,"porcelain")
    rod("Apartment - heating branch",(-624,109,343),(-624,132,343),4.4,"porcelain")
    shape("Apartment - radiator valve",(-626,115,345),(11,11,8),"oxide",mesh="sphere")

    # Baseboards are strictly in front of the wall; they are not coplanar overlays.
    for y in (-248,248):
        box("Apartment - timber baseboard",(-325,y,276),(627,4,12),"lacquer")
    box("Apartment - back skirting",(-638,0,276),(4,495,12),"lacquer")
    # Patterned red runner with a clear 100+ cm through-route.
    box("Apartment - runner binding",(-372,0,270.55),(322,108,1.05),"rugink")
    box("Apartment - runner frame",(-372,0,271.11),(311,98,.1),"ruggold")
    box("Apartment - runner red field",(-372,0,271.23),(300,87,.09),"rugred")
    for x in range(-480,-240,42):
        for y in (-29,29):
            box("Apartment - runner woven lozenge",(x,y,271.4),(13,13,.08),"ruggold",45)
        box("Apartment - runner woven centre", (x+10,0,271.42),(15,15,.08),"rugink",45)

    # A rust fabric sofa, legs and cushions. Behind it a small textile and two family frames.
    box("Apartment - sofa plinth",(-453,201,293),(204,89,33),"darkwood",solid=True)
    shape("Apartment - sofa padded back",(-453,234,331),(201,25,73),"fabric",mesh="chamfer")
    for x in (-514,-453,-392):
        shape("Apartment - sofa cushion",(x,190,316),(58,58,18),"fabric",mesh="chamfer")
        box("Apartment - cushion welt",(x,160.4,317),(48,1.1,2.4),"seam")
    for x in (-553,-353):
        shape("Apartment - rolled sofa arm",(x,199,324),(21,85,32),"fabric",mesh="chamfer")
    for i,(x,z) in enumerate(((-475,436),(-423,445))):
        box("Apartment - family frame %d"%i,(x,247,z),(43,5,50),"darkwood")
        box("Apartment - aged photo mat",(x,244,z),(39,1,44),"paper")
        box("Apartment - sepia photo field",(x,243.2,z),(26,0.5,31),"oldwood")
        shape("Apartment - silhouette in photo",(x-3,242.6,z+3),(13,0.4,16),"paper",mesh="sphere")
        shape("Apartment - silhouette in photo",(x-3,242.4,z-8),(23,0.4,14),"paper",mesh="sphere")

    # Period TV cabinet and off-screen curved CRT, opposite the sofa.
    box("Apartment - TV cupboard",(-334,-219,304),(119,55,61),"lacquer",solid=True)
    box("Apartment - TV cupboard inset",(-334,-190.5,305),(111,3,44),"oldwood")
    for x in (-361,-308):
        box("Apartment - TV cabinet drawer pull",(x,-187,315),(14,4,3),"porcelain")
    shape("Apartment - CRT Bakelite cabinet",(-338,-216,360),(76,49,49),"black",mesh="chamfer")
    shape("Apartment - CRT convex glass",(-346,-190,360),(52,8,36),"screen",mesh="sphere")
    for z in (356,365):
        shape("Apartment - CRT tuning dial",(-307,-189,z),(8,4,8),"porcelain",mesh="sphere")
    rod("Apartment - aerial left",(-333,-216,383),(-360,-217,421),1.3,"oxide")
    rod("Apartment - aerial right",(-333,-216,383),(-307,-218,409),1.3,"oxide")
    for i in range(6):
        box("Apartment - CRT grille %02d"%i,(-308,-189.8,369+i*1.35),(10,.65,.65),"oldwood")

    # Compact table with enamel kettle and two cups, out of the doorway travel line.
    box("Apartment - kitchen table top",(-174,194,350),(105,76,6),"lacquer",solid=True)
    for x in (-214,-134):
        for y in (167,221):
            box("Apartment - kitchen table leg",(x,y,310),(5,5,75),"darkwood")
    box("Apartment - folded checked cloth",(-166,197,353.27),(65,47,.52),"curtain")
    for i in range(5):
        box("Apartment - cloth thin stripe",(-189+i*11,197,353.57),(1.6,46,.08),"rugred")
    shape("Apartment - enamel kettle",(-170,197,365),(24,24,23),"cream",mesh="sphere")
    shape("Apartment - kettle lid",(-170,197,376),(14,14,4),"blue",mesh="cylinder")
    shape("Apartment - kettle knob",(-170,197,380),(4,4,4),"black",mesh="sphere")
    rod("Apartment - kettle spout",(-161,197,366),(-149,197,374),4.4,"cream")
    for side in (-1,1):
        rod("Apartment - kettle bail",(-179,197+7*side,370),(-179,197+7*side,382),2.25,"black")
    rod("Apartment - kettle handgrip",(-179,190,382),(-179,204,382),2.9,"black")
    for x,y in ((-147,216),(-196,185)):
        shape("Apartment - cup",(x,y,358),(6,6,8),"cream",mesh="cylinder")
        shape("Apartment - tea surface",(x,y,362.05),(4.5,4.5,.18),"oldwood",mesh="cylinder")

    # Modest entry furniture: narrow shoe stool, peg strip and a hanging coat.
    box("Apartment - entry shoe bench",(-100,-214,305),(100,54,10),"oldwood",solid=True)
    for x in (-142,-58):
        box("Apartment - shoe bench end",(x,-214,289),(8,51,36),"darkwood")
    for x in (-114,-98):
        shape("Apartment - felt house slipper",(x,-188,277),(9,19,10),"blue",mesh="chamfer")
    box("Apartment - wooden coat rack",(-105,-247,460),(116,6,14),"lacquer")
    for x in (-144,-105,-66):
        rod("Apartment - coat hook",(x,-244,459),(x,-236,463),3,"oxide")
    box("Apartment - coat shoulder",(-103,-239,435),(46,9,29),"blue")
    box("Apartment - hanging coat",(-104,-239,400),(36,8,66),"blue")
    for x in (-124,-84):
        shape("Apartment - coat sleeve",(x,-237,411),(13,9,51),"blue",(0,0,0),False,"chamfer")
    shape("Apartment - enameled wall clock",(-146,-244,500),(32,6,32),"cream",mesh="sphere")
    box("Apartment - clock minute hand",(-146,-240.8,503),(1.2,.6,9),"black")
    box("Apartment - clock hour hand",(-142.7,-240.4,500),(6,.6,1.3),"black")

    # Different task pools, not a featureless ceiling point or all-white fill.
    shape(MARK,(-350,17,515),(12,12,8),"porcelain",mesh="cylinder")
    rod("Apartment - braided pendant drop",(-350,17,515),(-350,17,492),1.5,"black")
    shape("Apartment - amber pendant shade",(-350,17,492),(47,47,18),"cream",mesh="sphere")
    shape("Apartment - pendant glowing centre",(-350,17,483),(15,15,8),"bulb",mesh="sphere")
    point("Apartment - warm room pendant",(-350,17,475),3150,380,550)
    shape("Apartment - entry sconce",(-114,-230,489),(21,15,19),"porcelain",mesh="sphere")
    shape("Apartment - entry sconce glass",(-114,-221,487),(10,7,9),"bulb",mesh="sphere")
    point("Apartment - modest entry sconce light",(-114,-210,480),2900,105,300)
    # A bounded, low-output cool window bounce. It is not ambient fill across the map.
    point("Apartment - window daylight bounce",(-584,16,459),6750,145,380)

def landings(a):
    # Pull every green overlay completely out of its old coplanar wall face.
    moved = 0
    for n,actor in a.items():
        if n.startswith(("Stair paint panel ","Landing paint F")):
            v=actor.get_actor_location()
            actor.set_actor_location(unreal.Vector(v.x,v.y+(.65 if v.y<0 else -.65),v.z),False,True)
            changed(actor,"paint")
            moved+=1
        elif n.startswith(("Walkup outside wall ","Stair window wall ","Window wall ","Upper landing west wall ",
                           "West F02 apartment wall filler","Floor five roof cap","Vestibule overhead slab","Outside doorway ")):
            if n!="Outside doorway open leaf": changed(actor,"plaster")
        elif n.startswith(("Tread ","Landing F","Half landing F","First-floor vestibule floor")):
            changed(actor,"cement")
        elif n.startswith("Stair window pane "):
            changed(actor,"glass")
    insist(moved==82,"Expected 82 coplanar paint slabs, got %d"%moved)
    unreal.log("RAYON_ART_PAINT_OFFSET count=%d Separation=0.65cm"%moved)

    for f in range(1,6):
        z=(f-1)*270
        remove(a["Landing %d shaded fixture"%f])
        name="Landing - F%d "%f
        shape(name+"porcelain lamp holder",(174,308,z+219),(24,13,16),"porcelain",mesh="chamfer")
        shape(name+"brass threaded socket",(174,298,z+217),(9,10,9),"oxide",mesh="sphere")
        if f!=4:
            shape(name+"incandescent bulb",(174,290,z+216),(10,15,10),"bulb",mesh="sphere")
            point(name+"warm bulb light",(174,281,z+213),3200,265,390)
        else:
            shape(name+"empty dark socket",(174,292,z+217),(5.5,2,5.5),"black",mesh="sphere")
        # A floor signed directly over the north wall is close enough to read on entering.
        box(name+"number enamel backing",(112,310,z+157),(37,4,29),"black")
        text(name+"porcelain floor numeral",str(f),(112,306.8,z+162),-90,14,(211,201,172))
        for dx,dz,w in ((-83,17,18),(5,27,28),(29,39,11)):
            box(name+"paint chip",(112+dx,312.4,z+40+dz),(w,.4,1.7),"putty",(0),False)
    for f in range(1,5):
        z=(f-1)*270
        point("Landing - half-turn window daylight F%d"%f,(654,111,z+246),6600,118,335)
        box("Landing - iron sill abrasion",(676,93,z+190),(24,32,.4),"putty")
    point("Landing - sleepy vestibule bulb",(-108,202,211),3150,183,340)
    shape("Landing - vestibule bulb mount",(-108,202,240),(22,22,11),"porcelain",mesh="cylinder")
    shape("Landing - vestibule bare bulb",(-108,202,229),(9,9,13),"bulb",mesh="sphere")
    for index, (x,y,z,angle) in enumerate(((166,303,271,12),(211,295,271,-61),
                                          (629,237,136,19),(645,251,136,133),
                                          (-32,304,1,-37),(658,295,676,73))):
        stub("Landing - spent cigarette %d"%index,x,y,z,angle)
    # Pen traces drawn as uneven line segments, so no Western font substitutions.
    def chalk(label,base,rows):
        x,y,z=base
        for idx,poly in enumerate(rows):
            for j in range(len(poly)-1):
                p,q=poly[j:j+2]
                rod("Landing - "+label+" stroke %d.%d"%(idx,j),
                    (x+p[0],y,z+p[1]),(x+q[0],y,z+q[1]),.75,"ash")
    chalk("handwritten 1992",(43,313,415),(
        ((0,8),(4,14),(4,0)), ((10,6),(11,13),(16,14),(18,9),(13,6),(10,8),(18,9),(16,1)),
        ((24,6),(25,12),(30,14),(32,9),(28,6),(24,8),(32,9),(30,0)),
        ((36,11),(41,14),(45,13),(45,9),(37,2),(46,3)),
    ))
    chalk("handwritten VITYA",(427,313,282),(
        ((0,0),(1,12),(7,13),(9,10),(2,7),(9,7),(11,3),(6,1),(0,0)),
        ((16,13),(15,0),(24,13),(24,1)),((29,13),(40,13)),((34,13),(34,1)),
        ((54,1),(54,13),(45,12),(44,8),(51,7),(54,8),(45,0)),
    ))
    box("Landing - service notice wooden back",(1.5,247,438),(3,46,60),"oldwood")
    box("Landing - worn service notice sheet",(3.15,247,438),(.26,37,52),"paper")
    for i,width in enumerate((25,29,21,27,23,16)):
        box("Landing - old typed service notice line",(3.35,246,450-4.4*i),(.11,width,.65),"ash")

def exterior(a):
    for n in ("Courtyard bench replacement left","Courtyard bench replacement right"):
        remove(a[n])
    changed(a["Courtyard ground replacement"],"asphalt")
    box("Outside - rear service lawn",(-1510,37,-19),(1720,1730,36),"earth",solid=True)
    box("Outside - yard walkway",(-1515,198,0),(1720,150,8),"asphalt",solid=True)
    box("Outside - stairwell window lawn",(1380,131,-24),(1375,1640,34),"earth",solid=True)
    box("Outside - distant path from stairwell",(1128,115,-5),(160,1700,10),"asphalt")
    def bench(name,x,y,yaw=0):
        # All simple parts are on top of the yard surface and outside the route.
        for dx in (-78,78):
            box(name+" cast supports",(x+dx,y,22),(15,49,44),"cement",yaw,True)
        for dy in (-16,-5,6,17):
            box(name+" weathered seat slat",(x,y+dy,45),(189,9,6),"oldwood",yaw)
        for z in (71,86):
            box(name+" weathered back slat",(x,y+24,z),(189,7,11),"oldwood",yaw)
        for dx in (-78,78):
            rod(name+" iron post",(x+dx,y+16,42),(x+dx,y+25,92),3.5,"oxide")
    bench("Outside - courtyard old bench",-368,682)
    bench("Outside - courtyard second old bench",344,685)
    bench("Outside - bench under apartment window",-1235,4)
    # Welded iron spider dome; no imported asset, just the era-typical metal silhouette.
    cx,cy=-1435,-215
    for i in range(8):
        u=i*math.pi/4
        v=(i+1)*math.pi/4
        polar=lambda radius,z,angle:(cx+radius*math.cos(angle),cy+radius*math.sin(angle),z)
        foot=polar(139,0,u)
        hoop=polar(102,89,u)
        crown=polar(48,163,u)
        rod("Outside - climbing web lower leg",foot,hoop,4.8,"oxide")
        rod("Outside - climbing web upper leg",hoop,crown,4.4,"oxide")
        rod("Outside - climbing web middle ring",hoop,polar(102,89,v),4.3,"oxide")
        rod("Outside - climbing web crown ring",crown,polar(48,163,v),3.7,"oxide")
        rod("Outside - climbing web braces",hoop,polar(48,163,v),3.4,"blue")
    # Distant panel-block elevation gives the apartment window real depth.
    box("Outside - opposite concrete apartment block",(-2304,0,568),(295,1780,1136),"plaster")
    for f in range(4):
        z=f*270+154
        for y in range(-730,735,170):
            box("Outside - distant dark sash",(-2154,y,z),(3,95,91),"screen")
            box("Outside - distant sash mullion",(-2152,y,z),(1.5,4,91),"cream")
        box("Outside - opposite floor seam",(-2153,0,z+103),(2,1750,3),"cement")
    for i,(x,y,angle) in enumerate(((-356,630,25),(-352,638,-41),(-273,697,81))):
        stub("Outside - bench cigarette %d"%i,x,y,1,angle)

def light_and_exposure(a):
    remove(a["Sky fill"])
    sun=a["Sun key"]
    sun.set_actor_rotation(unreal.Rotator(0,-33,12),True)
    c=sun.get_component_by_class(unreal.DirectionalLightComponent)
    c.set_intensity(5.1)
    setp(c,"cast_shadows",True)
    # Fixed exposure avoids pumping from the ceiling practical to a luminous window.
    p=spawn(unreal.PostProcessVolume,"Art - fixed exposure for walkup and apartment",(0,0,0))
    setp(p,"unbound",True)
    s=p.get_editor_property("settings")
    setp(s,"override_auto_exposure_method",True)
    setp(s,"auto_exposure_method",unreal.AutoExposureMethod.AEM_MANUAL)
    setp(s,"override_auto_exposure_apply_physical_camera_exposure", True)
    setp(s,"auto_exposure_apply_physical_camera_exposure",False)
    setp(s,"override_auto_exposure_bias",True)
    setp(s,"auto_exposure_bias",-0.45)
    setp(s,"override_bloom_intensity",True)
    setp(s,"bloom_intensity",0.11)
    setp(p,"settings",s)

def run():
    global MESH,M
    insist(unreal.EditorLevelLibrary.load_level(LEVEL),"Load original hinge map")
    actors={a.get_actor_label():a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    if MARK in actors:
        raise RuntimeError("Interior dressing is already built; do not generate twice")
    MESH={k:insist(unreal.load_asset(v),v) for k,v in {
        "cube":"/Engine/BasicShapes/Cube.Cube","cylinder":"/Engine/BasicShapes/Cylinder.Cylinder",
        "sphere":"/Engine/BasicShapes/Sphere.Sphere","chamfer":"/Game/Geometry/Meshes/1M_Cube_Chamfer"
    }.items()}
    M={}
    palette()
    unreal.log("RAYON_ART_PALETTE_READY materials=%d"%len(M))
    apartment(actors)
    unreal.log("RAYON_ART_APARTMENT_READY")
    landings(actors)
    exterior(actors)
    light_and_exposure(actors)
    insist(unreal.EditorLevelLibrary.save_current_level(),"Save art pass geometry")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_ART_BUILD_PASS apartment landing lights floor4_empty window yard_preview")

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise
