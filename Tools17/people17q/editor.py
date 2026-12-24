"""Loaded-level transaction for 17Q. Parent compiles both BP graphs and saves Block."""
from pathlib import Path
import math,json,hashlib,struct,runpy
here=Path(__file__).resolve().parent
ward='/Game/Cast/Wardrobe17/'
shell='/Game/MetaHumans/VictorEpic132/Grooms/MI_WI_Hair_S_BrushCut_Hair_Helmet'
def install_hair(u,by,report):
 E=u.EditorAssetLibrary
 M=u.MaterialEditingLibrary
 # Every actor uses the same optimized geometry and its own pigment. Retain
 # the authored variation without inheriting the stock bright helmet LOD.
 orig_shell=E.load_asset(shell)
 assert orig_shell
 castBP=E.load_blueprint_class('/Game/Logic/BP_MH17')
 assert castBP
 for label,actor in by.items():
  if actor.get_class()!=castBP:continue
  tags=set(map(str,actor.tags))
  if label.startswith('MH17F_'):name=label.split('_')[1]
  elif 'MH17.Hero' in tags:name='Hero'
  elif 'MH17.NPC' in tags:name='Neighbor'
  else:continue
  hair,=[co for co in actor.get_components_by_class(u.GroomComponent) if co.get_name()=='Hair17']
  assert hair.get_editor_property('use_cards')
  source=E.load_asset(ward+'MI_Groom'+name+'17P' if name in ['Hero','Neighbor'] else '/Game/Cast/People17F/MI_'+name+'_Hair')
  assert source,name
  def old(key):return M.get_material_instance_scalar_parameter_value(source,key)
  melanin=old('hairMelanin');red=old('hairRedness')
  white=old('WhiteAmount')
  assert 0<melanin<=1,(name,melanin)
  actor.modify()
  hair.modify()
  report[name]={}
  for slot,base,tag in [(1,source,'Cards'),(2,orig_shell,'Shell')]:
   path=ward+'MI_'+name+tag+'17Q'
   mi=E.load_asset(path) if E.does_asset_exist(path) else E.duplicate_asset(base.get_path_name(),path)
   assert mi and mi!=base
   mi.modify()
   lod=slot==2
   values=dict(hairMelanin=melanin,hairRedness=red,WhiteAmount=white*.75,HairRoughness=.77 if lod else .69,
               RoughnessOverall=.86 if lod else .75,Spec0=.058 if lod else .114,Spec1=.105 if lod else .171,
               MelaninVariationFine=.09 if lod else .218)
   if not lod:
    values.update(OpacityNear=1.48 if name=='Hero' else 1.65,OpacityPowNear=.69,
                  OpacityFar=2.75,OpacityPowFar=.431,PixelDepthOffset=0.)
   for key,val in values.items():
    M.set_material_instance_scalar_parameter_value(mi,key,float(val))
    assert abs(M.get_material_instance_scalar_parameter_value(mi,key)-val)<.001,(key,name)
   M.update_material_instance(mi)
   assert E.save_loaded_asset(mi,False)
   hair.set_material(slot,mi)
   assert hair.get_material(slot)==mi
   report[name][tag]=dict(path=path,values=values)
  print('Hair17Q',name,round(melanin,4))
 assert len(report)==14,sorted(report)
def make(u,definition,key,mat):
 E=u.EditorAssetLibrary
 nv,nf,sha=definition
 path='/Game/Courtyard/SM_'+key
 contents=(here/(key+'.bin')).read_bytes()
 assert hashlib.sha256(contents).hexdigest()==sha and len(contents)==44*nv+12*nf
 if E.does_asset_exist(path):
  mesh=E.load_asset(path)
  assert E.get_metadata_tag(mesh,'Gear17Q_Source')==sha,(path,sha)
  return mesh
 rows=list(struct.iter_unpack('<11f',contents[:44*nv]))
 tris=list(struct.iter_unpack('<3I',contents[44*nv:]))
 buf=u.GeometryScriptSimpleMeshBuffers()
 buf.vertices=[u.Vector(*v[:3]) for v in rows]
 buf.normals=[u.Vector(*v[3:6]) for v in rows]
 buf.uv0=[u.Vector2D(*v[6:8]) for v in rows]
 buf.vertex_colors=[u.LinearColor(*v[8:],1.) for v in rows]
 buf.triangles=[u.IntVector(*t) for t in tris]
 dm=u.DynamicMesh()
 dm.enable_material_i_ds()
 dm.append_buffers_to_mesh(buf,0)
 opt=u.GeometryScriptCreateNewStaticMeshAssetOptions()
 opt.enable_recompute_tangents=True
 opt.enable_collision=False
 mesh,ok=u.GeometryScript_NewAssetUtils.create_new_static_mesh_asset_from_mesh(dm,path,opt)
 assert mesh,(path,ok)
 mesh.set_editor_property('static_materials',[u.StaticMaterial(material_interface=mat,material_slot_name=u.Name('Surface'))])
 E.set_metadata_tag(mesh,'Gear17Q_Source',sha)
 assert E.save_loaded_asset(mesh,False)
 return mesh
def install_equipment(u,edit,by,report):
 E=u.EditorAssetLibrary
 hide=E.load_asset('/Game/Surface/M_FighterLeather09')
 assert hide
 defs=json.loads((here/'gear.json').read_text('utf8'))
 driver=E.load_asset('/Game/Logic/BP_YardDriver17')
 B=u.BlueprintEditorLibrary
 if 'Bundle17Q' not in set(map(str,B.list_member_variable_names(driver))):
  assert B.add_member_variable(driver,'Bundle17Q',B.get_object_reference_type(u.Actor))
 # Retire the entire narrow opaque patch, retaining the 17P mesh in Git for reverts.
 if 'DenisRoots17P' in by:
  assert edit.destroy_actor(by['DenisRoots17P'])
  by.pop('DenisRoots17P')
 for key,definition in defs.items():
  helm=key.startswith('Headgear')
  if helm:
   label='Kit17F_'+key[8:-3]+'hat'
   assert label in by,label
  else:label=key
  item=by.get(label)
  if not item:
   item=edit.spawn_actor_from_class(u.StaticMeshActor,u.Vector(0,0,-2700),u.Rotator())
   item.set_actor_label(label)
   item.set_editor_property('tags',[u.Name(label)])
  item.modify()
  c=item.static_mesh_component
  c.modify()
  c.set_mobility(u.ComponentMobility.MOVABLE)
  mesh=make(u,definition,key,hide)
  c.set_static_mesh(mesh)
  c.set_material(0,hide)
  c.set_collision_profile_name('NoCollision')
  item.set_actor_enable_collision(False)
  if key=='Bundle17Q':item.set_actor_hidden_in_game(True)
  if key=='Plate17Q':
   door=by['Locker28_250']
   item.set_actor_hidden_in_game(False)
   item.set_actor_location_and_rotation(door.get_actor_location(),door.get_actor_rotation(),False,True)
   if item.get_attach_parent_actor()!=door:
    k=u.AttachmentRule.KEEP_WORLD
    assert item.attach_to_actor(door,u.Name('None'),k,k,k,False)
   assert item.get_attach_parent_actor()==door
  assert c.static_mesh==mesh
  report[label]=dict(asset=mesh.get_path_name(),vertices=definition[0],faces=definition[1])
  print('Gear17Q',label,mesh.get_name())
def run():
 import unreal as u
 assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Street/Block.Block'
 edit=u.get_editor_subsystem(u.EditorActorSubsystem)
 by={actor.get_actor_label():actor for actor in edit.get_all_level_actors()}
 report=dict(clips={},hair={},equipment={})
 # Reuse the same solved Victor skeleton uploader as 17P without loading its
 # actor edits or modifying prior output files.
 upload=runpy.run_path(str(here.parent/'denis17p'/'editor.py'))['clips']
 upload.__globals__.update(dict(HERE=here,CLIPS=('LockerTakeQ','LockerStoreQ')))
 upload(u,report)
 install_equipment(u,edit,by,report['equipment'])
 install_hair(u,by,report['hair'])
 (here/'installed.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
 print('17Q people applied',len(report['hair']),len(report['clips']),len(report['equipment']))
