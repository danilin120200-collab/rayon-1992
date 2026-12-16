import unreal,traceback
E=unreal.EditorLevelLibrary
A=unreal.EditorAssetLibrary
AR=unreal.AssetRegistryHelpers.get_asset_registry()
asset="/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter"
S={}
def log(x):unreal.log("RAYON_CAM_TEMPLATE "+str(x))
def run():
 bp=unreal.load_asset(asset);cls=A.load_blueprint_class(asset);assert bp and cls
 for a in unreal.ObjectIterator(unreal.SpringArmComponent):
  log(a.get_path_name()+" "+str(a.get_archetype() if hasattr(a,"get_archetype") else a.get_outer()))
 templates=[a for a in unreal.ObjectIterator(unreal.SpringArmComponent) if a.get_path_name().startswith(asset) and ".ThirdPersonCharacter_C:" in a.get_path_name()]
 assert len(templates)==1, "Found %s"%[a.get_path_name() for a in templates]
 a=templates[0];log("FOUND "+a.get_path_name())
 p=a.get_editor_property("target_offset");log("BEFORE "+str(p));assert abs(p.z)<.01
 a.set_editor_property("target_offset",unreal.Vector(0,0,42))
 assert A.save_loaded_asset(bp,False),"Save only this Blueprint"
 pawn=E.spawn_actor_from_class(cls,unreal.Vector(-460,25,370),unreal.Rotator(),True)
 ca=pawn.get_component_by_class(unreal.SpringArmComponent)
 log("SPAWNED "+str(ca.get_editor_property("target_offset")))
 assert abs(ca.get_editor_property("target_offset").z-42)<.1,"Template did not propagate to actual spawned pawn"
 E.destroy_actor(pawn)
 g=unreal.find_object(bp,"EventGraph")
 if g:
  log("GRAPH "+g.get_path_name()+" "+g.get_class().get_name())
  for attr in ("nodes","schema","graph_guid"):
   try:log(attr+" "+str(g.get_editor_property(attr)))
   except Exception as ex:log(attr+" "+str(ex))
 log("PASS")
 unreal.SystemLibrary.execute_console_command(E.get_editor_world(),"QUIT_EDITOR")
def boot(_):
 if AR.is_loading_assets():return
 unreal.unregister_slate_post_tick_callback(S["i"])
 try:run()
 except Exception:unreal.log_error(traceback.format_exc())
S["i"]=unreal.register_slate_post_tick_callback(boot)
