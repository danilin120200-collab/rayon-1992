"""Author only the axis-correct fifth-floor mint/plaster wall surface."""
import unreal as u
E=u.MaterialEditingLibrary
L=u.EditorAssetLibrary
NAME='M_F5_AgedMintAndPlaster'
FOLDER='/Game/Rayon1992/Materials/StairwellPBR'
CODE=r"""
// Axis-correct shallow chips and paint ripple; positions in UE cm.
float2 p = float2(Pos.y,Pos.z-1080.0);
float wide = sin(p.x*.083+p.y*.041)*sin(-p.x*.047+p.y*.092);
float ripple = sin(p.x*.29+p.y*.18)*sin(-p.x*.32+p.y*.6);
float grain = sin(p.x*7.9+p.y*4.8)*sin(p.x*3.4-p.y*5.1);
float edge = 109.0 + 1.4*wide + 0.6*ripple;
float painted = 1.0-smoothstep(edge-.45,edge+.55,p.y);
float lower = 1.0-smoothstep(3.0,45.0,p.y);
float chips = smoothstep(.56,.91,ripple*.72+wide*.28)*(lower*.88 + .10);
float rim = 1.0-smoothstep(.35,2.4,abs(edge-p.y));
float3 plaster = float3(.44,.386,.31)*(1.0+.07*wide+.019*grain);
float3 mint = float3(.105,.205,.157)*(1.0+.125*wide+.036*ripple+.016*grain);
mint = lerp(mint,float3(.245,.211,.157),min(.68,chips*.8+rim*.075));
return lerp(plaster,mint,painted);
"""
def build():
    path=FOLDER+'/'+NAME
    m=L.load_asset(path) if L.does_asset_exist(path) else u.AssetToolsHelpers.get_asset_tools().create_asset(NAME,FOLDER,u.Material,u.MaterialFactoryNew())
    assert m
    E.delete_all_material_expressions(m)
    pos=E.create_material_expression(m,u.MaterialExpressionWorldPosition,-440,0)
    c=E.create_material_expression(m,u.MaterialExpressionCustom,-180,0)
    q=u.CustomInput();q.set_editor_property('input_name',u.Name('Pos'))
    for k,val in [('inputs',[q]),('code',CODE),('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)]:c.set_editor_property(k,val)
    assert E.connect_material_expressions(pos,'',c,'Pos')
    assert E.connect_material_property(c,'',u.MaterialProperty.MP_BASE_COLOR)
    r=E.create_material_expression(m,u.MaterialExpressionConstant,-180,180);r.set_editor_property('r',.81)
    assert E.connect_material_property(r,'',u.MaterialProperty.MP_ROUGHNESS)
    E.recompile_material(m);assert L.save_loaded_asset(m,False)
    u.log('RAYON_F5_SURFACE_PASS '+path)
if __name__=='__main__':build()
