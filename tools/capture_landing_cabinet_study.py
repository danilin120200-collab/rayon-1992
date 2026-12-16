"""Saved landing cabinet render checks and an independent camera diagnostic."""
import os,math,time,traceback,unreal
E=unreal.EditorLevelLibrary;V=unreal.Vector;R=unreal.Rotator
P=os.environ["RAYON_CABINET_CAPTURE"]
M="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox"
os.makedirs(P,exist_ok=True)
assert E.load_level(M)
w=E.get_editor_world()
a=list(E.get_all_level_actors())
added=[x for x in a if x.get_actor_label().startswith("Landing cabinet -")]
assert len(added)==16 and all(x.static_mesh_component.get_collision_enabled()==unreal.CollisionEnabled.NO_COLLISION for x in added)
assert any(x.get_actor_label()=="Landing - pressed green breaker cabinet" for x in a)
assert any(x.get_actor_label()=="Entry door wooden leaf" and x.static_mesh_component.is_simulating_physics() for x in a)
def aimed(p,q):
 x,y,z=(q[i]-p[i] for i in range(3))
 return R(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
cam=E.spawn_actor_from_class(unreal.SceneCapture2D,V(119,221,430),R(),True)
c=cam.get_component_by_class(unreal.SceneCaptureComponent2D)
for f,v in (("capture_every_frame",False),("capture_on_movement",False),("always_persist_rendering_state",True),
            ("capture_source",unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)):
 c.set_editor_property(f,v)
rt=unreal.RenderingLibrary.create_render_target2d(w,1040,660,unreal.TextureRenderTargetFormat.RTF_RGBA8)
rt.set_editor_property("target_gamma",2.2);c.set_editor_property("texture_target",rt)
shots=(
 ("01-original-green-cabinet",(118,198,430),(196,299,384),82),
 ("02-wear-around-contact-points",(161,241,410),(196,299,382),58),
 ("03-window-camera-central-cut",(434,109,283.6),(701,109,283.6),90),
 ("04-window-camera-side-check",(581,158,273),(699,109,285),83))
s={"i":0,"go":time.monotonic()+15}
def camera_trace(pa,pb):
 try:
  for typ in (unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,unreal.TraceTypeQuery.TRACE_TYPE_QUERY2):
   h=unreal.SystemLibrary.line_trace_single(w,V(*pa),V(*pb),typ,True,[],unreal.DrawDebugTrace.NONE,True)
   if h:
    hit=getattr(h,"hit_actor",None)
    if hit==None:hit=h.get_editor_property("hit_actor")
    unreal.log("RAYON_CABINET_CAMERA_TRACE type=%s start=%s hit=%s result=%s"%(typ,pa,hit.get_actor_label() if hit else "none",h))
 except Exception as e:unreal.log(str(e))
def tick(_):
 try:
  if time.monotonic()<s["go"]:return
  n,p,q,f=shots[s["i"]]
  cam.set_actor_location(V(*p),False,True);cam.set_actor_rotation(aimed(p,q),True)
  c.set_editor_property("fov_angle",f);c.capture_scene();unreal.RenderingLibrary.export_render_target(w,rt,P,n+".png")
  assert os.path.getsize(os.path.join(P,n+".png"))>8000
  if n.startswith("03-"):camera_trace(p,(721,109,283.6))
  unreal.log("RAYON_CABINET_FRAME "+n)
  s["i"]+=1;s["go"]=time.monotonic()+.42
  if s["i"]==len(shots):
   unreal.unregister_slate_post_tick_callback(s["cb"])
   E.destroy_actor(cam)
   unreal.log("RAYON_CABINET_RENDER_PASS no blockers, unchanged entry")
   unreal.SystemLibrary.execute_console_command(w,"QUIT_EDITOR")
 except Exception:
  unreal.log_error(traceback.format_exc());unreal.unregister_slate_post_tick_callback(s["cb"])
s["cb"]=unreal.register_slate_post_tick_callback(tick)
