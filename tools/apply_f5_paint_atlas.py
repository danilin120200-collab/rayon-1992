"""Apply original nonrepeating F5 wall material in a named, isolated 4.27 test project."""
import os,sys,unreal as u
E=u.EditorLevelLibrary
L=u.EditorAssetLibrary
ME=u.MaterialEditingLibrary
DIR='/Game/Rayon1992/Materials/StairwellPBR/F5PaintAtlas'
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
NAME='M_F5_PeelingMintAtlas'
WALL='Upper landing west wall F05'
BASE='M_F5_AgedMintAndPlaster'
SPEC=(
    ('T_F5PaintAtlas_BaseColor',u.TextureCompressionSettings.TC_DEFAULT,True,u.MaterialSamplerType.SAMPLERTYPE_COLOR),
    ('T_F5PaintAtlas_DirectXNormal',u.TextureCompressionSettings.TC_NORMALMAP,False,u.MaterialSamplerType.SAMPLERTYPE_NORMAL),
    ('T_F5PaintAtlas_ORM',u.TextureCompressionSettings.TC_MASKS,False,u.MaterialSamplerType.SAMPLERTYPE_MASKS),
)
def report_texture(tex):
    return tuple(str(tex.get_editor_property(k)) for k in ('srgb','compression_settings','address_x','address_y','mip_gen_settings','never_stream','lod_group'))
def build():
    source=os.environ['RAYON_F5_TEXTURE_ATLAS_SRC']
    ts=[]
    for name,compression,srgb,samp in SPEC:
        job=u.AssetImportTask();job.set_editor_property('filename',os.path.join(source,name+'.png'))
        for k,val in [('destination_name',name),('destination_path',DIR),('automated',True),('replace_existing',True),('save',False)]:
            job.set_editor_property(k,val)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([job])
        tex=L.load_asset(DIR+'/'+name)
        assert tex and tex.blueprint_get_size_x()==1024 and tex.blueprint_get_size_y()==512,name
        for k,val in [('compression_settings',compression),('srgb',srgb),
                      ('address_x',u.TextureAddress.TA_CLAMP),('address_y',u.TextureAddress.TA_CLAMP),
                      ('mip_gen_settings',u.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP),
                      ('lod_group',u.TextureGroup.TEXTUREGROUP_WORLD),('never_stream',True)]:
            tex.set_editor_property(k,val)
        assert L.save_loaded_asset(tex,False)
        ts.append((tex,samp));u.log('RAYON_F5_TEXTURE_SETTINGS '+name+' '+str(report_texture(tex)))
    p=DIR+'/'+NAME
    m=L.load_asset(p) if L.does_asset_exist(p) else u.AssetToolsHelpers.get_asset_tools().create_asset(NAME,DIR,u.Material,u.MaterialFactoryNew())
    assert m
    m.set_editor_property('tangent_space_normal',False)
    ME.delete_all_material_expressions(m)
    wp=ME.create_material_expression(m,u.MaterialExpressionWorldPosition,-710,0)
    uv=ME.create_material_expression(m,u.MaterialExpressionCustom,-510,0)
    qi=u.CustomInput();qi.set_editor_property('input_name',u.Name('Pos'))
    uv.set_editor_property('inputs',[qi]);uv.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT2)
    uv.set_editor_property('code','return saturate(float2((Pos.y + 96.0)/410.0,(1330.0-Pos.z)/250.0));')
    assert ME.connect_material_expressions(wp,'',uv,'Pos')
    nodes=[]
    for i,(tex,samp) in enumerate(ts):
        sample=ME.create_material_expression(m,u.MaterialExpressionTextureSample,-245,i*240)
        sample.set_editor_property('texture',tex)
        sample.set_editor_property('sampler_type',samp)
        assert ME.connect_material_expressions(uv,'',sample,'UVs')
        nodes.append(sample)
    assert ME.connect_material_property(nodes[0],'RGB',u.MaterialProperty.MP_BASE_COLOR)
    # Atlas U = world +Y, V = world -Z; decoded UE normal uses signed [-1,+1].
    # Material is used only on the +X interior face exploited by this wall.
    transform=ME.create_material_expression(m,u.MaterialExpressionCustom,115,235)
    ni=u.CustomInput();ni.set_editor_property('input_name',u.Name('N'))
    transform.set_editor_property('inputs',[ni]);transform.set_editor_property('output_type',u.CustomMaterialOutputType.CMOT_FLOAT3)
    transform.set_editor_property('code','return normalize(float3(N.z,N.x,-N.y));')
    assert ME.connect_material_expressions(nodes[1],'RGB',transform,'N')
    assert ME.connect_material_property(transform,'',u.MaterialProperty.MP_NORMAL)
    assert ME.connect_material_property(nodes[2],'R',u.MaterialProperty.MP_AMBIENT_OCCLUSION)
    assert ME.connect_material_property(nodes[2],'G',u.MaterialProperty.MP_ROUGHNESS)
    ME.recompile_material(m);assert L.save_loaded_asset(m,False)
    u.log('RAYON_F5_TEXTURE_BUILD_PASS 3 image samples, clamped unique world projection, AO+roughness packed, correct sRGB/mips; only these three atlas textures resident')
def signature(a):
    p,b=a.get_actor_bounds(False);r=a.get_actor_rotation();c=a.static_mesh_component
    return (p.x,p.y,p.z,b.x,b.y,b.z,r.pitch,r.yaw,r.roll,str(c.get_collision_enabled()),c.static_mesh.get_path_name())
def apply(save=False):
    a=tuple(a for a in E.get_all_level_actors() if a.get_actor_label()==WALL)
    assert len(a)==1,WALL
    x=a[0];old=signature(x)
    assert max(abs(p-q) for p,q in zip(old[:6],(0,109,1205,11,205,125)))<.5,(WALL,old)
    assert x.static_mesh_component.get_material(0).get_name() in (BASE,NAME)
    m=L.load_asset(DIR+'/'+NAME)
    assert m and not m.get_editor_property('tangent_space_normal')
    x.static_mesh_component.set_material(0,m)
    assert signature(x)==old,'Changed wall geometry/collision'
    if save:assert E.save_current_level()
    u.log('RAYON_F5_TEXTURE_APPLY_PASS changed named single west wall material only')
def run():
    assert 'rayon-stair-texture-day' in u.Paths.project_dir().lower()
    build();assert E.load_level(MAP)
    if os.environ.get('RAYON_F5_TEXTURE_SAVE')=='1':apply(True)
    u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
if __name__=='__main__':run()
