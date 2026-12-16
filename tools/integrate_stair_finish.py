
"""Repaint actual side walls instead of layering geometry over them (UE4.27)."""
import traceback
import unreal

MAP="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
ROOT="/Game/Rayon1992/Materials/WalkupArt"
ED=unreal.MaterialEditingLibrary
LIB=unreal.EditorAssetLibrary
CODE="""
float walk = saturate((Pos.x-240.0)/288.0);
float rise = lerp(270.0-135.0*walk, 135.0*walk, step(100.0, Pos.y));
float base0 = Pos.x<240.0 ? 0.0 : rise;
float layer = Pos.z-base0;
float height = layer-270.0*floor((layer+2.0)/270.0);
float trace = sin(Pos.x*0.069)*sin(Pos.z*0.17+Pos.x*0.23);
float lip = 99.0+2.0*trace;
float layerMask = (1.0-smoothstep(lip-0.65,lip+0.85,height))*smoothstep(-2.0,1.0,height);
float broad = sin(Pos.x*0.041+Pos.z*0.035)*sin(Pos.x*0.073-Pos.z*0.058);
float noise = sin(Pos.x*0.774+Pos.z*1.427)*sin(Pos.x*0.666-Pos.z*0.437);
float wear = (smoothstep(0.42,0.91,broad)*0.72+smoothstep(0.49,0.88,noise)*0.28)
             * (0.23+0.77*(1-smoothstep(10.0,39.0,height)));
float3 putty = float3(0.46,0.397,0.319)*(0.93+0.06*broad+0.041*noise);
float3 paint = float3(0.135,0.165,0.144)*(0.93+0.10*broad+0.027*noise);
paint = lerp(paint,float3(0.198,0.181,0.146),0.48*wear);
return lerp(putty,paint,layerMask);
"""

def put(a,k,v):
    a.set_editor_property(k,v)

def verify(condition,details):
    if not condition:
        raise RuntimeError(details)

def surface():
    name="M_Art_stairwall_integrated_paint"
    path=ROOT+"/"+name
    mat=LIB.load_asset(path) if LIB.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        name,ROOT,unreal.Material,unreal.MaterialFactoryNew())
    verify(mat,"Create the stairwell material")
    ED.delete_all_material_expressions(mat)
    v=ED.create_material_expression(mat,unreal.MaterialExpressionWorldPosition,-400,0)
    code=ED.create_material_expression(mat,unreal.MaterialExpressionCustom,-145,0)
    param=unreal.CustomInput()
    put(param,"input_name",unreal.Name("Pos"))
    put(code,"inputs",[param])
    put(code,"output_type",unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    put(code,"code",CODE)
    verify(ED.connect_material_expressions(v,"",code,"Pos"),"Connect stairwall coordinates")
    verify(ED.connect_material_property(code,"",unreal.MaterialProperty.MP_BASE_COLOR),"Connect stairwall finish")
    rough=ED.create_material_expression(mat,unreal.MaterialExpressionConstant,-120,138)
    put(rough,"r",0.86)
    ED.connect_material_property(rough,"",unreal.MaterialProperty.MP_ROUGHNESS)
    ED.recompile_material(mat)
    verify(LIB.save_loaded_asset(mat,False),"Save stairwell finish")
    return mat

def run():
    verify(unreal.EditorLevelLibrary.load_level(MAP),"Load first art version")
    actors={a.get_actor_label():a for a in unreal.EditorLevelLibrary.get_all_level_actors()}
    layers=[a for n,a in actors.items() if n.startswith(("Landing paint F","Stair paint panel "))]
    verify(len(layers)==82,"Expected 82 old paint meshes. Double run or wrong base?")
    finish=surface()
    for side in ("south","north"):
        w=actors["Walkup outside wall "+side].static_mesh_component
        verify(w.get_collision_enabled()==unreal.CollisionEnabled.QUERY_AND_PHYSICS,"Keep the structural wall solid")
        w.set_material(0,finish)
    for a in layers:
        verify(unreal.EditorLevelLibrary.destroy_actor(a),"Remove old separate overlay")
    cube=unreal.load_asset("/Engine/BasicShapes/Cube.Cube")
    fill=unreal.EditorLevelLibrary.spawn_actor_from_class(
        unreal.StaticMeshActor,unreal.Vector(0,0,507.45),unreal.Rotator())
    fill.set_actor_label("Apartment - door header timber backing")
    fill.static_mesh_component.set_static_mesh(cube)
    fill.static_mesh_component.set_material(0,unreal.load_asset(ROOT+"/M_Art_darkwood"))
    fill.set_actor_scale3d(unreal.Vector(.198,1.117,.210))
    cream=unreal.load_asset(ROOT+"/M_Art_porcelain")
    for f in range(1,6):
        plaque=actors["Landing - F%d number enamel backing"%f]
        plaque.static_mesh_component.set_material(0,cream)
        put(plaque.static_mesh_component,"cast_shadow",False)
        numeral=actors["Landing - F%d porcelain floor numeral"%f]
        c=numeral.get_component_by_class(unreal.TextRenderComponent)
        c.set_text_render_color(unreal.Color(42,36,30,255))
        for old in ("Number plate F%02d","Floor number F%02d"):
            verify(unreal.EditorLevelLibrary.destroy_actor(actors[old%f]),"Remove duplicate floor sign")
    verify(unreal.EditorLevelLibrary.save_current_level(),"Save integrated stair finish")
    unreal.log("RAYON_ART_INTEGRATED_PASS obsolete_meshes_removed=92 structural_walls_preserved")

try:
    run()
except Exception:
    unreal.log_error(traceback.format_exc())
    raise
