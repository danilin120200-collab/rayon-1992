
"""Small reference-led landing dressing; no physics or interaction changes."""
import os,sys,traceback,unreal
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.realpath(__file__)))
import refine_feedback_finish as F
MAP=F.MAP
STEEL="""
float2 p=float2(Pos.x,Pos.z);
float edge=abs(p.x-196.0)/19.0;
float age=.026*sin(p.x*.157+p.y*.105)*sin(p.x*.109-p.y*.136);
float3 steel=float3(.242,.267,.260)*(1.0+age-.10*pow(saturate(edge),8));
float rim=1-smoothstep(.35,.85,abs(p.y-383.0));
float2 tooth=float2(Pos.x-196.,p.y-359.5);
float vent=(1-smoothstep(0.22,0.69,abs(tooth.y)))*smoothstep(-12,-11,tooth.x)*(1-smoothstep(11,12,tooth.x));
vent*=smoothstep(.29,.40,frac((tooth.x+19)/3.3));
float rusty=exp(-.14*dot(p-float2(211.,357.),p-float2(211.,357.)));
return lerp(steel,float3(.105,.121,.117),vent*.70)+float3(.03,.003,-.006)*rusty;
"""
WEAR="""
float smudgeX=Pos.x-197.0;
float smudgeZ=height-58.0;
float smudge=exp(-dot(float2(smudgeX/27,smudgeZ/7),float2(smudgeX/27,smudgeZ/7)));
float graphite=saturate(.55+.45*sin(Pos.x*.34+Pos.z*2.38))*smudge;
float floorBrush=smoothstep(2.2,3.2,height)*(1-smoothstep(7.2,8.8,height));
float wallSide=step(305,Pos.y);
outColor*=1.0-.12*graphite*wallSide;
outColor=lerp(outColor,float3(.156,.071,.059)*(1.0+.07*broad),.45*floorBrush);
return outColor;
"""
def run():
    F.need(unreal.EditorLevelLibrary.load_level(MAP),"Open current live-project map without editing other copies")
    a={x.get_actor_label():x for x in unreal.EditorLevelLibrary.get_all_level_actors()}
    F.need("Landing - closed gray breaker cabinet" not in a,"Landing dress already present")
    entrance=a["Entry door wooden leaf"]
    F.need(entrance.static_mesh_component.is_simulating_physics(),"The current push door must remain intact")
    F.CUBE=F.need(unreal.load_asset("/Engine/BasicShapes/Cube.Cube"),"Engineer cube")
    chamfer=F.need(unreal.load_asset("/Game/Geometry/Meshes/1M_Cube_Chamfer"),"Imported studio template chamfer")
    steel=F.material("landing_breaker_enamel",None,.83,.23,STEEL)
    case=F.material("landing_rolled_steel_edge",(.176,.196,.184),.89,.22)
    inset=F.material("landing_inked_maker_plate",(.379,.388,.319),.87,.20)
    dark=F.load("black")
    def add(n,p,d,m,shadow=False):
        x=F.shape(n,p,d,m,mesh=chamfer if shadow else None,shadow=shadow)
        x.set_folder_path(unreal.Name("Original landing dressing"))
        return x
    add("Landing - closed gray breaker cabinet",(196,306.4,380),(47,14,56),case,True)
    add("Landing - worn breaker panel lid",(196,298.5,380),(42.8,2.5,50.2),steel,True)
    add("Landing - recessed cabinet catch",(210,296.6,381),(3.7,2,7.4),dark)
    add("Landing - cabinet dated plate blank",(188,296.7,397),(11.7,1.4,5.2),inset)
    for z in (363,397):
        add("Landing - cabinet inset hinge",(174.2,298.1,z),(2.4,2.3,5.8),case)
    wt=F.load("stairwall_integrated_paint")
    getter=getattr(F.ED,"get_material_property_input_node",None)
    changed=False
    if getter:
        node=getter(wt,unreal.MaterialProperty.MP_BASE_COLOR)
        if node and isinstance(node,unreal.MaterialExpressionCustom):
            old=node.get_editor_property("code")
            if "return outColor;" in old and "float smudgeX" not in old:
                F.put(node,"code",old.replace("return outColor;",WEAR))
                F.ED.recompile_material(wt)
                F.need(F.LIB.save_loaded_asset(wt,False),"save existing wall's integrated wear")
                changed=True
    F.need(unreal.EditorLevelLibrary.save_current_level(),"Save scoped landing pass")
    unreal.log("RAYON_LANDING_CABINET_PASS concealed panel and route unchanged; integrated_wear="+str(changed))
try:run()
except Exception:unreal.log_error(traceback.format_exc());raise
