import os,sys,unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.join(u.Paths.project_dir(),'..','tools'))
import apply_sectional_radiator as r
reg=u.AssetRegistryHelpers.get_asset_registry()
def start(_):
 if reg.is_loading_assets():return
 u.unregister_slate_post_tick_callback(cb)
 assert r.E.load_level(r.MAP)
 m=r.A.load_asset(r.D+'/SM_RayonSectionalRadiator');assert m
 r.dress(m)
 assert r.E.save_current_level()
 u.log('RADIATOR_SAVE_PASS exact isolated map')
 u.SystemLibrary.execute_console_command(r.E.get_editor_world(),'QUIT_EDITOR')
cb=u.register_slate_post_tick_callback(start)
