"""Compare exact 0998495 cooker enamel material against isolated proof only. No saves."""
import math,os,sys,time,traceback,unreal as u
E=u.EditorLevelLibrary; A=u.EditorAssetLibrary
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.join(u.Paths.project_dir(),'..','tools'))
import apply_sectional_radiator as r
assert 'rayon-radiator-day' in u.Paths.project_dir().lower()
O=r'C:/CityRunnerStudio/rayon-radiator-day/Preview';os.makedirs(O,exist_ok=True)
assert E.load_level(r.MAP);w=E.get_editor_world()
mesh=A.load_asset(r.D+'/SM_RayonSectionalRadiator');assert mesh
original=[o.static_mesh_component.get_material(0) for o in E.get_all_level_actors() if o.get_actor_label().startswith(r.OLD)][0]
proof=mesh.get_material(0)
def xyz(v):return (v.x,v.y,v.z)
def fingerprint():
 a=[]
 for n in E.get_all_level_actors():
  c=n.get_component_by_class(u.LightComponent)
  if c:
   r=n.get_actor_rotation();a.append((n.get_actor_label(),xyz(n.get_actor_location()),(r.roll,r.pitch,r.yaw),c.get_editor_property('intensity')))
 return sorted(a,key=lambda x:x[0])
lights=fingerprint()
def aim(a,b):
 x,y,z=(b[i]-a[i] for i in range(3));return u.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
views=[('ordinary',(-235,106,409),(-97,212,329),75),('detail',(-207,148,362),(-141,241,316),60)]
cam=E.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*views[0][1]),aim(views[0][1],views[0][2]),True)
cp=cam.get_component_by_class(u.SceneCaptureComponent2D)
for k,v in dict(capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR).items():cp.set_editor_property(k,v)
rt=u.RenderingLibrary.create_render_target2d(w,960,540,u.TextureRenderTargetFormat.RTF_RGBA8)
rt.set_editor_property('target_gamma',2.2);cp.set_editor_property('texture_target',rt)
frames=[(s+'-'+n,p,q,fov) for s in ('before','after') for n,p,q,fov in views]
S={'i':0,'next':time.monotonic()+12}
def tick(_):
 if time.monotonic()<S['next']:return
 try:
  i=S['i']
  if i==len(views) and not S.get('fitted'):
   r.dress(mesh);assert fingerprint()==lights
   S.update(fitted=True,next=time.monotonic()+4);return
  name,p,q,fov=frames[i];cam.set_actor_location(u.Vector(*p),False,True);cam.set_actor_rotation(aim(p,q),True)
  cp.set_editor_property('fov_angle',fov);cp.capture_scene();cp.capture_scene()
  path=os.path.join(O,name+'.png');u.RenderingLibrary.export_render_target(w,rt,O,name+'.png');assert os.path.isfile(path) and os.stat(path).st_size>10000,path
  u.log('RAYON_RADIATOR_RENDER_FRAME '+path);S.update(i=i+1,next=time.monotonic()+1)
  if S['i']==len(frames):
   for m in (original,proof): u.log('RAYON_RADIATOR_COMPILED {} {}'.format(m.get_name(),u.MaterialEditingLibrary.get_statistics(m)))
   u.log('RAYON_RADIATOR_RENDER_PASS same exact map, camera, lighting and exposure; no save')
   u.unregister_slate_post_tick_callback(S['cb']);u.SystemLibrary.execute_console_command(w,'QUIT_EDITOR')
 except Exception:
  u.log_error(traceback.format_exc());u.unregister_slate_post_tick_callback(S['cb']);u.SystemLibrary.execute_console_command(w,'QUIT_EDITOR')
S['cb']=u.register_slate_post_tick_callback(tick)
