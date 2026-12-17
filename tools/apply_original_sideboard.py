"""Import original sideboard assets into the exact disposable ce8 UE4.27 copy."""
import os
from pathlib import Path
import unreal as u
E=u.EditorLevelLibrary; A=u.EditorAssetLibrary; M=u.MaterialEditingLibrary
T=u.AssetToolsHelpers.get_asset_tools()
D='/Game/Rayon1992/Props/GlazedSideboard'
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
P=Path(os.environ['RAYON_SIDEBOARD_SOURCE'])
assert os.environ['RAYON_SIDEBOARD_SCRATCH']=='rayon-sideboard-day'
assert 'rayon-sideboard-day' in u.Paths.project_dir().lower()
def log(x):u.log('SIDEBOARD '+str(x))
def xyz(v):return (v.x,v.y,v.z)
def props(o,**kw):
 for k,v in kw.items():o.set_editor_property(k,v)
 return o
def imp(path,where,options=None,name=None):
 t=props(u.AssetImportTask(),filename=str(path),destination_path=where,automated=True,replace_existing=True,save=False)
 if options:props(t,options=options)
 if name:props(t,destination_name=name)
 T.import_asset_tasks([t])
 assert t.imported_object_paths, str(path)
 return [A.load_asset(n) for n in t.imported_object_paths]
o=props(u.FbxImportUI(),import_mesh=True,import_as_skeletal=False,import_materials=False,import_textures=False,automated_import_should_detect_type=False,mesh_type_to_import=u.FBXImportType.FBXIT_STATIC_MESH)
props(o.static_mesh_import_data,combine_meshes=False,auto_generate_collision=False,generate_lightmap_u_vs=True,import_uniform_scale=100.0,normal_import_method=u.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS,vertex_color_import_option=u.VertexColorImportOption.REPLACE)
meshes=imp(P/'Rayon1992_GlazedSideboard.fbx',D,o)
assert len(meshes)==3
body=next(a for a in meshes if a.get_name().endswith('WoodAndBrass'))
bb=body.get_bounding_box()
for a,e in zip(xyz(bb.min),(-61,-19.2,0)): assert abs(a-e)<.1,(a,e)
for a,e in zip(xyz(bb.max),(61,21.7,146)): assert abs(a-e)<.1,(a,e)
log('MESH BOUNDS '+str((xyz(bb.min),xyz(bb.max))))
def tex(file,kind):
 t=imp(P/('Veneer_'+file+'_1K.png'),D+'/Textures',name='T_Sideboard_'+file)[0]
 assert t.blueprint_get_size_x()==1024 and t.blueprint_get_size_y()==1024
 props(t,srgb=kind=='COLOR',compression_settings=getattr(u.TextureCompressionSettings,{'COLOR':'TC_DEFAULT','GRAY':'TC_GRAYSCALE','NORMAL':'TC_NORMALMAP'}[kind]),flip_green_channel=kind=='NORMAL')
 assert A.save_loaded_asset(t,False)
 return t
def mat(name):
 p=D+'/Materials'
 a=A.load_asset(p+'/'+name) if A.does_asset_exist(p+'/'+name) else T.create_asset(name,p,u.Material,u.MaterialFactoryNew())
 if name!='M_Glass_Pane_Alpha':M.delete_all_material_expressions(a)
 else:
  M.delete_all_material_expressions(a)
  props(a,blend_mode=u.BlendMode.BLEND_TRANSLUCENT,two_sided=True,translucency_lighting_mode=u.TranslucencyLightingMode.TLM_SURFACE)
 return a
def node(a,kind,x,y,**kw):return props(M.create_material_expression(a,getattr(u,'MaterialExpression'+kind),x,y),**kw)
def out(a,n,k,pin=''):
 assert M.connect_material_property(n,pin,getattr(u.MaterialProperty,'MP_'+k)), k
def c(a,k,v,y):
 n=node(a,'Constant' if isinstance(v,(int,float)) else 'Constant3Vector',-230,y,**({'r':v} if isinstance(v,(int,float)) else {'constant':u.LinearColor(*v,1.0)}));out(a,n,k)
def save(a):M.recompile_material(a);assert A.save_loaded_asset(a,False)
names={}
wood=mat('M_Veneer_Lacquer_1K')
uv=node(wood,'TextureCoordinate',-900,0,coordinate_index=0)
for i,(file,kind,k) in enumerate([('BaseColor','COLOR','BASE_COLOR'),('Roughness','GRAY','ROUGHNESS'),('Normal_OpenGL','NORMAL','NORMAL')]):
 t=tex(file,kind);n=node(wood,'TextureSample',-610,300*i,texture=t,sampler_type=getattr(u.MaterialSamplerType,'SAMPLERTYPE_'+{'COLOR':'COLOR','GRAY':'LINEAR_GRAYSCALE','NORMAL':'NORMAL'}[kind]))
 assert M.connect_material_expressions(uv,'',n,'UVs')
 out(wood,n,k,'R' if kind=='GRAY' else 'RGB')
save(wood);names[wood.get_name()]=wood
for name,color,rough,m,opacity in [
 ('M_Brown_Dark_Edge',(.062,.025,.009),.51,0,None),
 ('M_Aged_Brass',(.21,.124,.044),.47,.72,None),
 ('M_Display_Contents_VertexTint',None,.48,0,None),
 ('M_Glass_Pane_Alpha',(.38,.47,.42),.24,0,.092)]:
 a=mat(name)
 if color:c(a,'BASE_COLOR',color,-100)
 else:out(a,node(a,'VertexColor',-220,-100),'BASE_COLOR','')
 c(a,'ROUGHNESS',rough,0);c(a,'METALLIC',m,100)
 if opacity:c(a,'OPACITY',opacity,200)
 save(a);names[name]=a
S=u.EditorStaticMeshLibrary
for m in meshes:
 for i,s in enumerate(m.static_materials):m.set_material(i,names[str(s.material_slot_name)])
 S.remove_collisions(m)
 if m==body:
  assert S.add_simple_collisions(m,u.ScriptingCollisionShapeType.BOX)>=0
  assert S.get_simple_collision_count(m)==1
 else: assert S.get_simple_collision_count(m)==0
 assert A.save_loaded_asset(m,False)
 log('SLOTS '+m.get_name()+' '+str([str(s.material_slot_name) for s in m.static_materials]))
assert E.load_level(MAP)
for a in E.get_all_level_actors():
 if a.get_actor_label().startswith('Apartment - glazed sideboard / '):E.destroy_actor(a)
for m in meshes:
 label=m.get_name().rsplit('_',1)[-1]
 a=E.spawn_actor_from_class(u.StaticMeshActor,u.Vector(-618,-179,270.15),u.Rotator(yaw=-90),False)
 a.set_actor_label('Apartment - glazed sideboard / '+label)
 comp=a.static_mesh_component;comp.set_static_mesh(m)
 comp.set_collision_profile_name('BlockAll' if m==body else 'NoCollision')
 if label=='Glass': props(comp,cast_shadow=False)
 log('PLACED '+str((label,xyz(a.get_actor_location()),comp.get_collision_profile_name(),[xyz(x) for x in a.get_actor_bounds(False)])))
assert E.save_current_level()
log('BUILD_PASS')




