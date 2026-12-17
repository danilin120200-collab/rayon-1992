"""Actual template-controller movement in bigger rooms; scratch only."""
import math,os,traceback,unreal
E=unreal.EditorLevelLibrary;G=unreal.GameplayStatics;V=unreal.Vector;R=unreal.Rotator
A=unreal.AssetRegistryHelpers.get_asset_registry()
M="/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox";P="RayonAdultRoomProbe"
S={"i":0,"wait":0,"part":0,"t":0,"last":-1}
assert os.environ.get("RAYON_ADULT_ROOM_QA")=="scratch"
steps=[
 ("kitchen_approach","y",1,148.,"Go in through actual framed arch"),
 ("kitchen_turn","x",-1,-216.,"Adult kitchen aisle alongside furniture"),
 ("kitchen_interior","y",1,185.,"Go toward work area at window"),
 ("kitchen_retreat","y",-1,110.,"Back along same keep-clear strip"),
 ("kitchen_align","x",1,-148.,"Align to arch"),
 ("kitchen_back","y",-1,2.,"Return to corridor"),
 ("hall_bath_align","x",1,-109.,"Bathroom door approach"),
 ("bath_doorway","y",-1,-136.,"Through the true inward-opening door"),
 ("pan_front","y",-1,-145.9,"Standing in front of seat/knee zone"),
 ("pan_back","y",1,-131.3,"Retreat to clearance strip without stepping onto seat"),
 ("tub_along","x",-1,-264.,"Cross enlarged bathroom without clipping fixtures"),
 ("tub_approach","y",-1,-135.3,"Approach broad side of full-size bathtub"),
 ("tub_back","y",1,-131.3,"Retreat from bath tub body"),
 ("sink_approach","x",-1,-292.3,"Approach and turn at separate west-wall access to sink"),
 ("sink_retreat_east","x",1,-109.,"Walk back to door clear of fixtures"),
 ("bath_retreat","y",1,-6.,"Return to hall without taking collision shortcuts"),
]
def log(x):unreal.log("RAYON_FIXTURE_WALK "+str(x))
def need(x,m):
 if not x:raise RuntimeError(m)
def close():
 unreal.unregister_slate_post_tick_callback(S["cb"])
 E.editor_end_play();unreal.SystemLibrary.execute_console_command(E.get_editor_world(),"QUIT_EDITOR")
def tick(_):
 try:
  w=E.get_game_world()
  if not w or "UEDPIE" not in w.get_path_name():return
  p=G.get_all_actors_with_tag(w,unreal.Name(P))[0];q=p.get_actor_location();dt=G.get_world_delta_seconds(w)
  n,axis,sgn,end,expected=steps[S["i"]]
  S["t"]+=dt;S["part"]+=dt
  k=int(S["t"]*3)
  if k!=S["last"]:
   S["last"]=k;log("tick %s t=%.2f x=%.1f y=%.1f z=%.1f"%(n,S["part"],q.x,q.y,q.z))
  if abs(q.z-368.1)>=5:
   for a in unreal.GameplayStatics.get_all_actors_of_class(w,unreal.StaticMeshActor):
    c,e=a.get_actor_bounds(True)
    if not (e.x>0 and e.y>0 and e.z>0):continue
    if c.z-e.z>320 or c.z+e.z<271:continue
    if abs(q.x-c.x)<=44+e.x and abs(q.y-c.y)<=44+e.y:
     log("FLOOR_CLIMB_DUMP %s %s c=(%.1f %.1f %.1f) scale=(%.1f %.1f %.1f) collision=%s"%(a.get_name(),a.get_actor_label(),c.x,c.y,c.z,e.x,e.y,e.z,a.static_mesh_component.get_collision_profile_name()))
   pc=p.get_component_by_class(unreal.CharacterMovementComponent)
   try:log("FLOOR_CLIMB_NATIVE "+str(pc.get_editor_property("current_floor")))
   except Exception as er:log("FLOOR_CLIMB_NATIVE "+str(er))
   need(False,"Actor climbs a prop/drops: %s %.2f %.2f %.2f"%(n,q.x,q.y,q.z))
  if S["wait"]>0:
   S["wait"]-=dt;return
  v=q.x if axis=="x" else q.y
  if sgn*(v-end)>=0:
   log("PASS_STEP %s x=%.1f y=%.1f %s"%(n,q.x,q.y,expected))
   heading={"pan_front":-90,"tub_approach":-90,"sink_approach":180}
   if n in heading:p.set_actor_rotation(R(0,0,heading[n]),True)
   S.update(i=S["i"]+1,part=0.0,wait=.18 if n in heading else .11)
   if S["i"]==len(steps):
    log("ALL_PASS native 84cm pawn entered both rooms, reached the fixtures and retreated through the hall")
    close()
   return
  p.add_movement_input(V(sgn if axis=="x" else 0,sgn if axis=="y" else 0,0),min(.83,max(.22,abs(v-end)/25.)),True)
  need(S["part"]<3.2,"Fixture route blocked, not enough clearance: %s x=%.2f y=%.2f"%(n,q.x,q.y))
 except Exception:
  unreal.log_error(traceback.format_exc());log("FAILED");close()
def setup(_):
 if A.is_loading_assets():return
 unreal.unregister_slate_post_tick_callback(S["pre"])
 need(E.load_level(M),"Real size room map")
 actors=E.get_all_level_actors(); names={a.get_actor_label():a for a in actors}
 body=names["Galley - narrow enamel stove"]; c=body.static_mesh_component; b,e=body.get_actor_bounds(True)
 need((b.x,b.y,b.z)==(-96.,226.,313.) and (e.x,e.y,e.z)==(22.5,21.5,42.5),"Original chassis bounds moved")
 need(not c.get_editor_property("visible") and str(c.get_collision_profile_name())=="BlockAll","Original chassis visible or collision changed")
 props=[a for a in actors if a.get_actor_label().startswith("Galley - original enamel cooker / ")]
 need(len(props)==5 and all(str(a.static_mesh_component.get_collision_profile_name())=="NoCollision" for a in props),"Replacement visuals missing or colliding")
 kettle=names["Apartment - enamel kettle"].get_actor_location()
 need((kettle.x,kettle.y,kettle.z)==(-98.,220.,370.),"Original kettle moved")
 need(names["Galley - painted lower cabinet"].get_actor_location().x==-385 and names["Galley revised - round tucked stool"].get_actor_location().x==-290,"Sink or stool moved")
 unreal.log("RAYON_COOKER_QA unchanged exact transform, original 45x43x85cm solid chassis, kettle/sink/stool, 5 noncolliding visuals")
 body=names["Galley - painted lower cabinet"]; c=body.static_mesh_component; b,e=body.get_actor_bounds(True)
 need((b.x,b.y,b.z)==(-385.,203.,312.25) and (e.x,e.y,e.z)==(26.5,43.,42.25),"Sink collision hull moved")
 need(not c.get_editor_property("visible") and str(c.get_collision_profile_name())=="BlockAll","Original filled sink shell is visible or collision changed")
 prefix="Galley - original fitted enamel sink / "
 vis=[a for a in actors if a.get_actor_label().startswith(prefix)]
 need(len(vis)==6 and all(str(a.static_mesh_component.get_collision_profile_name())=="NoCollision" for a in vis),"Fitted sink visuals missing or colliding")
 need("GalleyEnamelSink" not in names and not any(n.startswith("Galley - Formica sink surround ") for n in names),"Old filled sink or disconnected worktop still present")
 top,e=names[prefix+"ContinuousWorktop"].get_actor_bounds(False); bowl,j=names[prefix+"RecessedEnamelBowl"].get_actor_bounds(False); drain,k=names[prefix+"DrainDepth"].get_actor_bounds(False)
 need(abs(top.x+385)<.01 and abs(top.y-203)<.01 and abs(e.x*2-54)<.01 and abs(e.y*2-90)<.01 and abs(top.z+e.z-359)<.01,"Original 54x90cm worktop surface moved")
 need(abs(drain.x+388)<.02 and abs(drain.y-209)<.02 and abs(bowl.y-209)<.02 and (bowl.z+j.z)-(drain.z-k.z)>14.9,"Original drain center or true 15cm geometry depth lost")
 splash,se=names["Galley - wet worktop tiled splashback"].get_actor_bounds(False)
 need(bowl.x-j.x-(splash.x+se.x)>.95,"Rear sink lip still touches backsplash")
 unreal.log("RAYON_SINK_RELOAD_QA replacement meshes persist; original sink collider, kettle/stove/stool and worktop footprint unchanged")
 rad=[o for o in actors if o.get_actor_label()=='Galley - original sectional cast iron radiator']; need(len(rad)==1,'Persisted 6-section iron radiator')
 s=rad[0].static_mesh_component;need(str(s.get_collision_profile_name())=='NoCollision' and s.get_editor_property('visible'),'Visual-only radiator profile')
 need(s.static_mesh.get_name()=='SM_RayonSectionalRadiator' and s.get_num_materials()==1,'Original sectional mesh/material')
 q=rad[0].get_actor_location(); need((q.x,q.y,q.z)==(-141.,242.,317.),'Radiator moved')
 old=[o.static_mesh_component for o in actors if o.get_actor_label().startswith(('Galley - window radiator curved section','Galley - window radiator header','Galley - window radiator service pipe'))]
 need(len(old)==9 and all(not c.get_editor_property('visible') and not c.get_editor_property('cast_shadow') and str(c.get_collision_profile_name())=='NoCollision' for c in old),'Original no collision state or visibility changed')
 b,e=rad[0].get_actor_bounds(False)
 need(b.x-e.x>=-183.05 and b.x+e.x<=-105.95 and b.y-e.y>=235.95 and b.y+e.y<=248.05 and b.z-e.z>=272.95 and b.z+e.z<=361.05,'Visual bounds beyond old radiator')
 unreal.log('RAYON_RADIATOR_RELOAD_PASS six-section mesh, nine original NoCollision preserved, old bound envelope')
 p=E.spawn_actor_from_class(unreal.EditorAssetLibrary.load_blueprint_class("/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter"),V(-146,0,368.8),R(),False)
 p.set_actor_label("Scratch adult-room occupant");p.set_editor_property("tags",[unreal.Name(P)])
 pc=p.get_component_by_class(unreal.CharacterMovementComponent);pc.set_editor_property("run_physics_with_no_controller",True);pc.set_editor_property("max_walk_speed",165.)
 # No test pawn or map is saved; SIE duplicates the current editor world.
 S["cb"]=unreal.register_slate_post_tick_callback(tick)
 E.editor_play_simulate()
S["pre"]=unreal.register_slate_post_tick_callback(setup)
