import os,time,math,traceback,unreal
E=unreal.EditorLevelLibrary;V=unreal.Vector;R=unreal.Rotator
OUT=os.environ["RAYON_ENTRY_REVIEW"];os.makedirs(OUT,exist_ok=True)
assert E.load_level("/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox")
w=E.get_editor_world()
A=E.get_all_level_actors()
N={x.get_actor_label():x for x in A}
assert "Ground straight canopy" in N and "Flat 24 fixed hinge timber rabbet" in N
assert not any(x.get_actor_label().startswith("Flat 19 -") for x in A)
assert N["Entry door wooden leaf"].static_mesh_component.is_simulating_physics()
shots=[
 ("01-flat24-interior-rebate",(-79,-25,412),(17,-35,392),78),
 ("02-flat24-from-landing",(99,12,421),(18,-10,397),81),
 ("03-straight-entry-from-apron",(-344,220,159),(310,220,125),73),
 ("04-sightline-inside-entrance",(-185,220,153),(299,220,118),82),
 ("05-flat20-now-on-side",(218,150,158),(108,-90,121),88),
 ("06-recessed-green-cabinet",(119,198,429),(196,299,383),82)
]
def aim(p,q):
 x,y,z=(q[i]-p[i] for i in range(3));return R(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
cam=E.spawn_actor_from_class(unreal.SceneCapture2D,V(*shots[0][1]),aim(*shots[0][1:3]),True)
c=cam.get_component_by_class(unreal.SceneCaptureComponent2D)
for k,n in (("capture_every_frame",False),("capture_on_movement",False),("always_persist_rendering_state",True),("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)):
 c.set_editor_property(k,n)
rt=unreal.RenderingLibrary.create_render_target2d(w,1080,675,unreal.TextureRenderTargetFormat.RTF_RGBA8)
rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
s={"i":0,"go":time.monotonic()+16}
def tick(_):
 try:
  if time.monotonic()<s["go"]:return
  n,p,q,f=shots[s["i"]]
  cam.set_actor_location(V(*p),False,True);cam.set_actor_rotation(aim(p,q),True);c.set_editor_property("fov_angle",f)
  c.capture_scene();unreal.RenderingLibrary.export_render_target(w,rt,OUT,n+".png")
  assert os.path.getsize(os.path.join(OUT,n+".png"))>10000
  unreal.log("RAYON_GROUND_FRAME "+n)
  s["i"]+=1;s["go"]=time.monotonic()+.33
  if s["i"]==len(shots):
   unreal.unregister_slate_post_tick_callback(s["cb"]);E.destroy_actor(cam)
   unreal.log("RAYON_GROUND_RENDER_PASS")
   unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
 except Exception:
  unreal.log_error(traceback.format_exc())
  unreal.unregister_slate_post_tick_callback(s["cb"])
s["cb"]=unreal.register_slate_post_tick_callback(tick)
