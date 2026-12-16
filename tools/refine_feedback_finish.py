
"""Targeted art QA correction for the feedback from the 3be5e76 playtest."""
import ast
import math
import os
import traceback
import unreal

MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
DIR="/Game/Rayon1992/Materials/WalkupArt"
LIB=unreal.EditorAssetLibrary
ED=unreal.MaterialEditingLibrary

def need(obj,what):
    if not obj:raise RuntimeError(what)
    return obj

def put(o,n,v):
    o.set_editor_property(n,v)

def load(name):
    return need(unreal.load_asset(DIR+"/M_Art_"+name),name)

def material(name,rgb,rough=.84,spec=.23,code=None):
    path=DIR+"/M_Art_"+name
    m=LIB.load_asset(path) if LIB.does_asset_exist(path) else need(
        unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_Art_"+name,DIR,unreal.Material,unreal.MaterialFactoryNew()),name)
    ED.delete_all_material_expressions(m)
    if code is None:
        out=ED.create_material_expression(m,unreal.MaterialExpressionConstant3Vector,-340,0)
        put(out,"constant",unreal.LinearColor(*rgb,1))
    else:
        out=ED.create_material_expression(m,unreal.MaterialExpressionCustom,-160,0)
        put(out,"code",code)
        put(out,"output_type",unreal.CustomMaterialOutputType.CMOT_FLOAT3)
        param=unreal.CustomInput()
        put(param,"input_name",unreal.Name("Pos"))
        put(out,"inputs",[param])
        wp=ED.create_material_expression(m,unreal.MaterialExpressionWorldPosition,-490,0)
        need(ED.connect_material_expressions(wp,"",out,"Pos"),"Position input")
    need(ED.connect_material_property(out,"",unreal.MaterialProperty.MP_BASE_COLOR),name+" base")
    for i,(k,val) in enumerate(((unreal.MaterialProperty.MP_ROUGHNESS,rough),(unreal.MaterialProperty.MP_SPECULAR,spec))):
        c=ED.create_material_expression(m,unreal.MaterialExpressionConstant,-490,160+110*i)
        put(c,"r",val)
        ED.connect_material_property(c,"",k)
    ED.recompile_material(m)
    need(LIB.save_loaded_asset(m,False),name+" save")
    return m

def shape(name,xyz,size,mat,mesh=None,rotate=(0,0,0),shadow=True):
    a=need(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,
        unreal.Vector(*xyz),unreal.Rotator(*rotate)),name)
    a.set_actor_label(name)
    c=a.static_mesh_component
    c.set_static_mesh(mesh if mesh else CUBE)
    c.set_material(0,mat)
    c.set_collision_profile_name("NoCollision")
    c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    put(c,"cast_shadow",shadow)
    a.set_actor_scale3d(unreal.Vector(*(dim/100 for dim in size)))
    return a

def kill_parts(actors, prefixes):
    removed=0
    for name,a in actors:
        if name.startswith(prefixes):
            need(unreal.EditorLevelLibrary.destroy_actor(a),name+" remove")
            removed+=1
    return removed

FLOOR_CODE="""
float2 t = Pos.xy/24;
float2 w = max(fwidth(t),0.001);
float2 cell=floor(t);
float2 uv=frac(t);
float sw=fmod(abs(cell.x+cell.y),2);
float2 p=lerp(uv,uv.yx,sw);
float2 pw=lerp(w,w.yx,sw);
float rows=p.y*4;
float pl=floor(rows);
float seam=min(frac(rows),1-frac(rows));
float endp=min(p.x,1-p.x);
float fade=1-smoothstep(.045,.21,max(pw.x,pw.y));
float cross=smoothstep(.019-pw.x,.019+pw.x,endp);
float along=smoothstep(.055-pw.y*4,.055+pw.y*4,seam);
float seed=frac(sin(dot(cell,float2(12.913,4.399))+pl*2.17)*534.23);
float3 maple=lerp(float3(.228,.100,.037),float3(.319,.159,.064),seed*.72+.14);
maple=lerp(float3(.267,.128,.048),maple,fade);
float grainPhase=(p.y+.004*sin(p.x*12))*108;
float pore=sin(grainPhase)*(.025*(1-smoothstep(.019,.075,pw.y)));
float wear=.016*sin(Pos.x*.071+Pos.y*.12)*sin(Pos.y*.098);
return maple*(.95+wear+pore)*lerp(1,.81+.19*cross*along,fade);
"""
PAPER_CODE="""
float u=Pos.x+Pos.y;
float weave=sin(u*.08+Pos.z*.12)*sin(Pos.z*.05-u*.073);
float a=cos(u*.55)*cos(Pos.z*.49);
float ornament=pow(saturate(a),6);
float thin=.06*sin(u*.55)+.11*ornament;
float fade=1-smoothstep(.6,3.2,max(fwidth(u),fwidth(Pos.z)));
float3 base=float3(.425,.335,.236);
return base*(.94+.045*weave-thin*fade);
"""

def feedback_floor(actors):
    slab=actors["Vestibule overhead slab"]
    o,e=slab.get_actor_bounds(False)
    top=o.z+e.z
    bottom=o.z-e.z
    fo,fe=actors["Apartment floor"].get_actor_bounds(False)
    need(abs(top-(fo.z+fe.z))<.01 and abs(top-270)<.01 and abs(bottom-250)<.01,
         "Expected the verified overlapping apartment/vestibule top surfaces")
    old=slab.get_actor_scale3d()
    loc=slab.get_actor_location()
    slab.set_actor_location(unreal.Vector(loc.x,loc.y,255.5),False,True)
    slab.set_actor_scale3d(unreal.Vector(old.x,old.y,.11))
    o,e=slab.get_actor_bounds(False)
    need(abs(o.z-e.z-250)<.01 and abs(o.z+e.z-261)<.01,
         "Only the upper face should move, never the supporting ceiling clearance")
    actors["Apartment floor"].static_mesh_component.set_material(0,material("parquet",None,.86,.23,FLOOR_CODE))
    paper=material("wallpaper",None,.92,.19,PAPER_CODE)
    for n in ("Apartment north wall","Apartment south wall","Door wall north","Door wall south","Door lintel",
              "Apartment - window wall lower","Apartment - window wall header","Apartment - window wall left","Apartment - window wall right"):
        actors[n].static_mesh_component.set_material(0,paper)
    unreal.log("RAYON_FEEDBACK_FLOOR_PASS single exposed surface at z270; vestibule top 261 underside 250")

def graffiti(actors_list, lookup, refresh=False):
    source=os.path.join(os.path.dirname(os.path.realpath(__file__)),"integrate_stair_finish.py")
    with open(source,"r",encoding="utf-8-sig") as f:
        parsed=ast.parse(f.read())
    base=next(ast.literal_eval(n.value) for n in parsed.body if isinstance(n,ast.Assign)
              and any(isinstance(t,ast.Name) and t.id=="CODE" for t in n.targets))
    paths=[
        ((43,415),(((0,8),(4,14),(4,0)), ((10,6),(11,13),(16,14),(18,9),(13,6),(10,8),(18,9),(16,1)),
                    ((24,6),(25,12),(30,14),(32,9),(28,6),(24,8),(32,9),(30,0)),
                    ((36,11),(41,14),(45,13),(45,9),(37,2),(46,3)))),
        ((427,282),(((0,0),(1,12),(7,13),(9,10),(2,7),(9,7),(11,3),(6,1),(0,0)),
                    ((16,13),(15,0),(24,13),(24,1)),((29,13),(40,13)),((34,13),(34,1)),
                    ((54,1),(54,13),(45,12),(44,8),(51,7),(54,8),(45,0))))
    ]
    shaders=[]
    for (x,z),lines in paths:
        segments=[(x+55-p[0],z+p[1],x+55-q[0],z+q[1]) for path in lines for p,q in zip(path,path[1:])]
        arr=", ".join("float4(%g,%g,%g,%g)"%s for s in segments)
        shaders.append("""
        [branch] if(abs(Pos.y-315)<.16 && Pos.x>%.1f && Pos.x<%.1f && Pos.z>%.1f && Pos.z<%.1f) {
          float4 segments[%d] = { %s };
          float2 p=Pos.xz;
          float d=1000.0;
          [unroll] for(int i=0;i<%d;++i) {
             float4 s=segments[i];
             float2 a=s.xy;
             float2 v=s.zw-a;
             d=min(d,distance(p,a+v*saturate(dot(p-a,v)/dot(v,v))));
          }
          float ink=(1-smoothstep(.10-aa,.28+aa,d))*.42;
          ink*=.64+.27*sin(Pos.x*2.13+Pos.z*.41)*sin(Pos.z*3.45);
          outColor=lerp(outColor,outColor*float3(.56,.59,.57),ink);
        }
        """%(x-1,x+56,z-1,z+16,len(segments),arr,len(segments)))
    replacement=("\nfloat3 outColor=lerp(putty,paint,layerMask);"
                 "\nfloat aa=clamp(length(fwidth(Pos.xz))*.35,.08,.55);"
                 +"".join(shaders)+"\nreturn outColor;")
    merged=base.replace("return lerp(putty,paint,layerMask);",replacement)
    need(merged!=base,"Merge aged plaster with flattened writing")
    wall=material("stairwall_integrated_paint",None,.89,.23,merged)
    for n in ("Walkup outside wall south","Walkup outside wall north"):
        lookup[n].static_mesh_component.set_material(0,wall)
    killed=0
    for name,a in actors_list:
        if name.startswith("Landing - handwritten") or (name.startswith("Landing - F") and "paint chip" in name):
            need(unreal.EditorLevelLibrary.destroy_actor(a),name+" remove")
            killed+=1
    need(killed==0 if refresh else killed>30,"Unexpected projecting wall decor count")
    unreal.log("RAYON_FEEDBACK_FLAT_WALL_PASS old_decor_actors_removed=%d"%killed)

ELLIPSE="""
struct PrintedShape {
    float E(float2 p,float2 c,float2 r) {
        float d=length((p-c)/r);
        return 1-smoothstep(.91,1.06,d);
    }
};
PrintedShape S;
"""
STILL_A=ELLIPSE+"""
float2 p=float2((Pos.x+475)/30+.5,(Pos.z-436)/36+.5);
float3 a=lerp(float3(.285,.173,.102),float3(.484,.345,.201),p.y);
float haze=.035*sin(p.x*18-p.y*12)*sin(p.x*17+p.y*18);
a+=haze;
float leftShoulder=S.E(p,float2(.35,.32),float2(.28,.27));
float rightShoulder=S.E(p,float2(.66,.32),float2(.27,.29));
a=lerp(a,float3(.168,.103,.068),leftShoulder*.87);
a=lerp(a,float3(.210,.122,.070),rightShoulder*.9);
float left=S.E(p,float2(.36,.61),float2(.132,.175));
float right=S.E(p,float2(.65,.64),float2(.138,.184));
a=lerp(a,float3(.519,.322,.190),left*.91);
a=lerp(a,float3(.456,.271,.145),right*.9);
float crown=S.E(p,float2(.642,.756),float2(.132,.067))+S.E(p,float2(.352,.728),float2(.129,.065));
a=lerp(a,float3(.17,.099,.062),saturate(crown)*.89);
float fade=smoothstep(1.35,.46,length((p-.5)*float2(1.5,1.4)));
return a*(.85+.15*fade);
"""
STILL_B=ELLIPSE+"""
float2 p=float2((Pos.x+423)/30+.5,(Pos.z-445)/37+.5);
float3 c=lerp(float3(.276,.297,.254),float3(.478,.501,.480),smoothstep(.21,.85,p.y));
float horizon=.37+.035*sin(p.x*9)+.024*cos(p.x*17+.9);
c=lerp(c,float3(.208,.228,.169),1-smoothstep(horizon-.035,horizon+.035,p.y));
c=lerp(c,float3(.149,.176,.126),(1-smoothstep(.31,.43,p.y))*.52);
float x1=.29+(p.y-.1)*.075;
float x2=.70+(p.y-.1)*.035;
float body=(1-smoothstep(.013,.024,abs(p.x-x1)))*smoothstep(.15,.22,p.y)*(1-smoothstep(.85,.96,p.y));
body+= (1-smoothstep(.009,.018,abs(p.x-x2)))*smoothstep(.26,.31,p.y)*(1-smoothstep(.80,.94,p.y));
c=lerp(c,float3(.55,.52,.419),saturate(body)*.78);
float scars=body*smoothstep(.06,.42,sin(p.y*112+p.x*8));
c=lerp(c,float3(.227,.204,.158),saturate(scars)*.7);
float foliage=S.E(p,float2(.32,.77),float2(.24,.24))*.55+S.E(p,float2(.72,.77),float2(.22,.25))*.42;
c=lerp(c,float3(.288,.324,.222),saturate(foliage)*(0.83+.12*sin(p.x*92)*sin(p.y*108)));
return c;
"""

def frames(actors):
    killed=kill_parts(actors,("Apartment - family frame","Apartment - aged photo mat",
                              "Apartment - sepia photo field","Apartment - silhouette in photo"))
    need(killed==10,"Expected previous protruding photo assemblies, got %d"%killed)
    wood=load("darkwood")
    paper=material("paper_print_border",(.49,.405,.302),.94,.08)
    pictures=[material("flat_sepia_print",None,.96,.08,STILL_A),material("flat_birch_print",None,.94,.09,STILL_B)]
    for idx,(x,z) in enumerate(((-475,436),(-423,445))):
        shape("Apartment - thin timber picture frame %d"%idx,(x,248.4,z),(43,1.9,50),wood,shadow=False)
        shape("Apartment - flat aged mounting card %d"%idx,(x,247.36,z),(39,.12,46),paper,shadow=False)
        shape("Apartment - matte flat picture print %d"%idx,(x,247.22,z),(30,.12,36 if idx==0 else 37),pictures[idx],shadow=False)
    unreal.log("RAYON_FEEDBACK_FLAT_PICTURES_PASS front relief under 0.25cm")

GRILLE="""
float2 grid=float2(Pos.x+307.0,Pos.z-355.0)/1.45;
float2 p=abs(frac(grid)-.5);
float aa=clamp(length(fwidth(grid))*.54,.04,.29);
float d=max(p.x*.94,p.y);
float hole=1-smoothstep(.17-aa,.19+aa,d);
return lerp(float3(.051,.047,.042),float3(.017,.015,.014),hole*.82);
"""
GLASS="""
float2 p=float2((Pos.x+350.)/52.,(Pos.z-359.0)/39.);
float edge=smoothstep(.28,.73,length(p));
float gradient=exp(-6*dot(p+float2(.21,-.17),p+float2(.21,-.17)));
return lerp(float3(.018,.023,.022),float3(.025,.032,.030),gradient)*(1.0-.23*edge);
"""

def tv(actors):
    killed=kill_parts(actors,("Apartment - CRT Bakelite cabinet","Apartment - CRT convex glass",
                              "Apartment - CRT tuning dial","Apartment - aerial","Apartment - CRT grille"))
    need(killed==12,"Expected early television shell, got %d"%killed)
    graphite=material("crt_graphite_abs",(.051,.048,.044),.71,.28)
    chassis=material("crt_rear_shell",(.035,.034,.031),.78,.24)
    bevel=material("crt_inset_bezel",(.073,.069,.063),.67,.28)
    buttons=material("crt_key_caps",(.104,.099,.089),.69,.24)
    grid=material("crt_flat_speaker",None,.91,.11,GRILLE)
    glass=material("crt_screen_glass",None,.32,.34,GLASS)
    shape("Apartment - 1990s CRT deep rear shell",(-342,-223,359),(79,40,44),chassis,CHAMFER)
    shape("Apartment - 1990s CRT charcoal face shell",(-342,-200,359),(82,15,47),graphite,CHAMFER)
    shape("Apartment - 1990s CRT rectangular 4 by 3 bezel",(-350,-191.5,359),(58,4.5,43),bevel,CHAMFER,shadow=False)
    shape("Apartment - 1990s CRT gently rounded screen",(-350,-188.9,359),(52,3.4,39),glass,CHAMFER,shadow=False)
    shape("Apartment - 1990s CRT inset side speaker",(-307,-192.1,366),(14,1.6,19),grid,shadow=False)
    shape("Apartment - 1990s CRT control strip",(-307,-192.2,352),(15,1.5,7),chassis,shadow=False)
    for x in (-312,-308,-304,-301.5):
        shape("Apartment - 1990s CRT program key",(x,-190.8,352),(2.2,1.55,3.6),buttons,shadow=False)
    shape("Apartment - 1990s CRT power rocker",(-307,-190.7,345),(6.8,1.7,3.8),buttons,shadow=False)
    shape("Apartment - 1990s CRT standby dot",(-300.5,-190.51,345),(1.1,.25,1.05),load("red"),shadow=False)
    for x in (-375,-313):
        shape("Apartment - 1990s CRT rubber foot",(x,-211,335.3),(9,18,1.9),chassis,shadow=False)
    unreal.log("RAYON_FEEDBACK_CRT_PASS rectangular 52x39 face charcoal cabinet speaker and keys")

def run():
    global CUBE,CHAMFER
    need(unreal.EditorLevelLibrary.load_level(MAP),"Load feedback checkout map")
    CUBE=need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Engine cube")
    CHAMFER=need(unreal.load_asset("/Game/Geometry/Meshes/1M_Cube_Chamfer"),"Original imported template chamfer")
    actors=[(a.get_actor_label(),a) for a in unreal.EditorLevelLibrary.get_all_level_actors()]
    a=dict(actors)
    need("Apartment - 1990s CRT deep rear shell" not in a,"Refusing to author over its own completed pass")
    feedback_floor(a)
    graffiti(actors,a)
    frames(actors)
    tv(actors)
    need(unreal.EditorLevelLibrary.save_current_level(),"Save the corrected apartment and landing")
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True,True)
    unreal.log("RAYON_FEEDBACK_FINISH_PASS map saved")

if __name__ == '__main__':
    try:
        run()
    except Exception:
        unreal.log_error(traceback.format_exc())
        raise
