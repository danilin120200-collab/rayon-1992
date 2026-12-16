
"""Original stair-window closeup in the same Flat 24 playable map."""
import math,os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
MAP=F.MAP
SILL="""
float drain=smoothstep(681.0,692.0,Pos.x);
float2 q=float2(Pos.x-687.,Pos.y-91.);
float stain=exp(-dot(q/float2(7.4,17.1),q/float2(7.4,17.1)));
float broad=sin(Pos.y*.141+Pos.x*.19)*sin(Pos.y*.23-Pos.x*.31);
float stepno=floor((Pos.z-182)/270);
float dust=0.019*sin(Pos.y*1.12+Pos.x*.38)*sin(Pos.x*.87-Pos.y*.41);
float soil=(.045+.094*drain+.112*stain)*(1.0+.33*broad);
float3 cement=float3(.178,.158,.133);
return cement*(1.0-soil*2.5)+dust;
"""
SASH="""
float band=abs(sin(Pos.z*.32+Pos.y*.125));
float grain=(sin(Pos.y*.271+Pos.z*.071)*sin(Pos.z*.117-Pos.y*.247));
float chip=smoothstep(.82,.995,grain)*smoothstep(.43,.91,band);
float3 old=float3(.273,.237,.183)*(.943+.054*grain);
return lerp(old,float3(.159,.131,.107),chip*.73);
"""
BRICK="""
float2 p=Pos.yz/float2(25.7,7.12);
p.x+=.5*fmod(abs(floor(p.y)),2);
float2 uv=abs(frac(p)-.5);
float2 aa=clamp(fwidth(p),.003,.20);
float courses=(1-smoothstep(.454-aa.x,.463+aa.x,uv.x))*(1-smoothstep(.428-aa.y,.457+aa.y,uv.y));
float c=frac(sin(dot(floor(p),float2(37.17,16.57)))*3449.19);
return lerp(float3(.275,.261,.219),lerp(float3(.327,.252,.178),float3(.405,.315,.222),c),courses);
"""
def V(*p):return unreal.Vector(*p)
def P(o,k,v):o.set_editor_property(k,v)
def get(m):return F.need(unreal.load_asset(m),m)
def label(c,n):c.set_actor_label(n);c.set_folder_path(unreal.Name("Stair window study"));return c
def shape(n,p,d,mat,k="Cube",a=(0,0,0),shade=False):
    t=F.need(unreal.EditorLevelLibrary.spawn_actor_from_class(unreal.StaticMeshActor,V(*p),unreal.Rotator(*a)),n)
    label(t,n)
    c=t.static_mesh_component;c.set_static_mesh(MESH[k]);c.set_material(0,mat)
    c.set_collision_profile_name("NoCollision");c.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    P(c,"cast_shadow",shade)
    t.set_actor_scale3d(V(*(q/100 for q in d)))
    return t
def rod(n,a,b,d,mat):
    x,y,z=(b[i]-a[i] for i in range(3))
    pitch=math.degrees(math.atan2(math.hypot(x,y),z))
    yaw=180+math.degrees(math.atan2(y,x))
    return shape(n,tuple((a[i]+b[i])/2 for i in range(3)),(d,d,math.sqrt(x*x+y*y+z*z)),
                 mat,"Cylinder",(0,pitch,yaw))
def stub(n,p,theta,cull):
    u=math.radians(theta)
    a,b=math.cos(u),math.sin(u)
    getpoint=lambda d:(p[0]+d*a,p[1]+d*b,p[2])
    rod(n+" folded paper",getpoint(0),getpoint(2.16*cull),.79,D["paper"])
    rod(n+" rust filter",getpoint(2.16*cull),getpoint(3.30*cull),.75,D["filter"])
    rod(n+" singed tip",getpoint(-.32*cull),getpoint(0),.70,D["ash"])
def lens():
    path=F.DIR+"/M_Art_stair_window_opal_cover"
    m=F.LIB.load_asset(path) if F.LIB.does_asset_exist(path) else F.need(
        unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            "M_Art_stair_window_opal_cover",F.DIR,unreal.Material,unreal.MaterialFactoryNew()),path)
    F.ED.delete_all_material_expressions(m)
    P(m,"shading_model",unreal.MaterialShadingModel.MSM_UNLIT)
    pos=F.ED.create_material_expression(m,unreal.MaterialExpressionWorldPosition,-490,0)
    e=F.ED.create_material_expression(m,unreal.MaterialExpressionCustom,-190,0)
    q=unreal.CustomInput()
    P(q,"input_name",unreal.Name("Pos"));P(e,"inputs",[q])
    P(e,"output_type",unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    P(e,"code","float2 q=(Pos.xz-float2(174.,486.))/float2(10.75,7.1); float core=1-smoothstep(.14,1.12,length(q)); return lerp(float3(.21,.176,.120),float3(.72,.58,.40),core);")
    F.need(F.ED.connect_material_expressions(pos,"",e,"Pos"),"Lens world position")
    F.need(F.ED.connect_material_property(e,"",unreal.MaterialProperty.MP_EMISSIVE_COLOR),"Lens frosted luminance")
    F.ED.recompile_material(m)
    F.need(F.LIB.save_loaded_asset(m,False),"Save frosted lamp lens")
    return m
def run():
    global MESH,D
    F.need(unreal.EditorLevelLibrary.load_level(MAP),"Playtest map")
    actors={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    refresh="Landing window - opal shell" in actors
    F.need(not refresh or os.environ.get("RAYON_STAIR_WINDOW_REBALANCE")=="1","Window dressing already applied")
    MESH={k:get("/Engine/BasicShapes/%s.%s"%(k,k)) for k in ("Cube","Cylinder","Sphere")}
    D={n:F.load(n) for n in ("paper","ash","filter","oxide","porcelain","bulb","cream","cement","curtain","oldwood")}
    D["sill"]=F.material("stair_window_damp_concrete",None,.94,.16,SILL)
    D["sash"]=F.material("stair_window_aged_sash",None,.79,.25,SASH)
    D["opal"]=lens()
    D["brick"]=F.material("stair_window_far_buff_brick",None,.95,.17,BRICK)
    D["distantGlass"]=F.material("stair_window_distant_sash",(.116,.137,.13),.62,.20)
    for n,a in actors.items():
        if n.startswith(("Stair window mullion ","Stair window crossbar ")):
            a.static_mesh_component.set_material(0,D["sash"])
    if refresh:
        for n,a in actors.items():
            if n.startswith("Inner window sill "):a.static_mesh_component.set_material(0,D["sill"])
            if n=="Landing window - opal shell":a.static_mesh_component.set_material(0,D["opal"])
        F.need(unreal.EditorLevelLibrary.save_current_level(),"Save close-up material balance")
        unreal.log("RAYON_STAIR_WINDOW_REBALANCE_PASS material-only, lights unchanged")
        return
    for floor in range(1,5):
        a=actors["Inner window sill %d"%floor]
        b=actors["Window wall bottom %d"%floor]
        o,e=a.get_actor_bounds(False);bo,be=b.get_actor_bounds(False)
        z=a.get_actor_location()
        # Remove shared coverage with the upper face of the outside wall, not just change its material.
        a.set_actor_location(V(681.7,z.y,z.z),False,True)
        a.set_actor_scale3d(V(.192,1.90,.08))
        a.static_mesh_component.set_material(0,D["sill"])
        o,e=a.get_actor_bounds(False)
        F.need((bo.x-be.x)-(o.x+e.x)>.5,"The sill and wall still share their top surface")
        unreal.log("RAYON_STAIR_SILL_CLEAR floor=%d gap=%.2f top=%.2f"%(floor,(bo.x-be.x)-(o.x+e.x),o.z+e.z))
    s0,s1=actors["Inner window sill 1"].get_actor_bounds(False)
    surface=s0.z+s1.z
    stub("Landing window - off-white spent cigarette",(681.0,78.0,surface+.405),62,1.0)
    stub("Landing window - split-filter cigarette",(684.9,83.7,surface+.392),135,.85)
    # A small matte ash fleck under the already present warm/cool lighting pools.
    for i,(x,y,z,d) in enumerate(((680.4,78.1,.11,.62),(683.1,83.1,.11,.47),(686.2,84.7,.1,.42),(688.1,80.1,.09,.35))):
        shape("Landing window - ash fleck %d"%i,(x,y,surface+z),(d,d*.65,z*2),D["ash"],"Sphere")
    # Cast sash hardware, very small and fixed, only where it can be seen close up.
    for y in (105.8,113.2):
        shape("Landing window - old sash escutcheon",(690.3,y,242),(1.2,3.6,7.1),D["oxide"])
        rod("Landing window - old curved release",(689.9,y,242),(687.6,y,246),1.65,D["oxide"])
        rod("Landing window - old curved release end",(687.6,y,246),(686.4,y+1.5,246),1.65,D["oxide"])
    # Dress the existing warm fixture; preserve the light component, intensity and masks.
    old=actors["Landing - F2 incandescent bulb"]
    loc=old.get_actor_location()
    old.static_mesh_component.set_visibility(False,True)
    shape("Landing window - opal shell",(loc.x,loc.y-.15,loc.z),(21.5,12.0,14.2),D["opal"],"Sphere")
    shape("Landing window - porcelain fixture backing",(loc.x,loc.y+6.2,loc.z),(26.,4.3,18.7),D["porcelain"],"Sphere")
    for side in (-1,1):
        shape("Landing window - small opal retaining tab",(loc.x+side*10.05,loc.y-4.2,loc.z),
              (2.4,2.23,8.8),D["oxide"],"Sphere")
    # Only distant scenery outside the frame; none of these props obstructs the player's route.
    shape("Landing window view - distant original buff brick face",(1410,125,598),(137,1160,1196),D["brick"])
    for floor in range(3):
        for uy in (-225,-70,89,248,404):
            z=228+270*floor
            shape("Landing window view - glazed opening",(1339,uy,z),(3.9,74,93),D["distantGlass"])
            shape("Landing window view - light sash",(1336.2,uy,z),(2.3,3.8,91),D["sash"])
        for uy in (-114,194):
            z=194+270*floor
            shape("Landing window view - projecting balcony plate",(1319,uy,z),(42,110,7.2),D["sill"])
            shape("Landing window view - mismatched closed railing",(1297,uy,z+33),(4.8,108,59),D["cream"] if floor%2==0 else D["oldwood"])
    F.need(unreal.EditorLevelLibrary.save_current_level(),"Save native landing window closeup")
    unreal.log("RAYON_STAIR_WINDOW_DRESS_PASS worn sill, two scaled butts, opal fixture and no light editing")
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
