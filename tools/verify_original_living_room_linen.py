"""Native UE4 Game/PhysX clearance check for the original sideboard, disposable map only."""
import os,sys,traceback,unreal as u
E=u.EditorLevelLibrary; G=u.GameplayStatics; A=u.EditorAssetLibrary
V=u.Vector; N=u.Name
M='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
S={'i':0,'t':0.0,'seen':False}
P='SideboardNativeOccupant'
# Approach the window along the stock living-room corridor, walk by the cabinet,
# intentionally walk into the box, then reverse to the hall.
route=[('to_window','x',-1,-552),('return_to_aisle','x',1,-487),('toward_sideboard','y',-1,-130),
 ('block_sideboard','x',-1,-601),('back_to_crossing','x',1,-493),('return_to_runner','y',1,-1),('back_to_hall','x',1,-365)]
def log(s):u.log('SIDEBOARD_QA '+str(s))
def need(v,m):
 if not v:raise RuntimeError(m)
def side(w):
 return [a for a in G.get_all_actors_of_class(w,u.StaticMeshActor) if a.get_actor_label().startswith('Apartment - glazed sideboard /')]
def close():
 try:u.unregister_slate_post_tick_callback(S['cb'])
 except:pass
 try:E.editor_end_play()
 except:pass
 u.SystemLibrary.execute_console_command(E.get_editor_world(),'QUIT_EDITOR')
def sweep(w,p,b,e):
 return u.SystemLibrary.capsule_trace_single(w,V(*b),V(*e),42,96,u.TraceTypeQuery.TRACE_TYPE_QUERY1,False,[p],u.DrawDebugTrace.NONE,True)
def validate(w,p):
 c=p.get_component_by_class(u.CapsuleComponent)
 need(abs(c.get_scaled_capsule_radius()-42)<.01 and abs(c.get_scaled_capsule_half_height()-96)<.01,'Stock collision not 84 x 192')
 a=side(w);need(len(a)==3,'Missing persisted assembly')
 body=next(x for x in a if x.get_actor_label().endswith('WoodAndBrass'))
 for mesh in a:
  comp=mesh.static_mesh_component
  need(str(comp.get_collision_profile_name())==('BlockAll' if mesh==body else 'NoCollision'),'Wrong collision channel '+mesh.get_actor_label())
  for i in range(comp.get_num_materials()):need('/GlazedSideboard/Materials/' in comp.get_material(i).get_path_name(),'Imported material missing')
 solid=body.static_mesh_component.static_mesh
 b,e=body.get_actor_bounds(False);need(abs(b.z-e.z-270.15)<.1,'Bottom lost floor')
 log('GEOMETRY bounds (%.2f %.2f %.2f) / (%.2f %.2f %.2f)'%(b.x,b.y,b.z,e.x,e.y,e.z))
 z=370.5
 for lo,hi in [((-395,0,z),(-552,0,z)),((-487,0,z),(-487,-130,z)),((-487,-130,z),(-536,-130,z)),((-493,-129,z),(-493,0,z)),((-493,0,z),(-365,0,z))]:
  h=sweep(w,p,lo,hi)
  if h:
   t=h.to_tuple()
   log('SWEEP_ACTOR '+str((t[9].get_actor_label(),t[0],t[1],t[2],t[3],lo,hi)))
   need(t[9]!=body,'New cabinet blocks route '+str((lo,hi)))
 touch=sweep(w,p,(-499,-129,z),(-613,-129,z))
 need(touch is not None,'No solid body encountered')
 fields=u.GameplayStatics.break_hit_result(touch) if hasattr(u.GameplayStatics,'break_hit_result') else touch.to_tuple()
 need(fields[9]==body,'Trace did not hit intended body: '+str(fields))
 # Stereo glass is just a superficial pane; it and its books must not own native collision.
 need(not any(str(a0.static_mesh_component.get_collision_profile_name())!='NoCollision' for a0 in a if a0!=body),'Decor collision')
 log('CAPSULE PASS clear window/hall route, own case hit, glass/contents do not block')
def tick(_):
 try:
  w=E.get_game_world()
  if not w or 'UEDPIE' not in w.get_path_name():return
  p=G.get_all_actors_with_tag(w,N(P))[0]
  q=p.get_actor_location()
  if not S['seen']:validate(w,p);S['seen']=True
  n,ax,d,target=route[S['i']]
  S['t']+=G.get_world_delta_seconds(w)
  value=q.x if ax=='x' else q.y
  need(abs(q.z-368.1)<5,'Floor climbing/drop '+str(q))
  if n=='block_sideboard':
   if S['t']>1.8:
    need(-568<q.x<-548 and -136<q.y<-124,'Case failed blocking or wrong obstacle %s'%str(q))
    reached=True
   else:reached=False
  else:reached=d*(value-target)>=0
  if reached:
   log('NATIVE_STEP %s %0.2f %0.2f %0.2f'%(n,q.x,q.y,q.z))
   S.update(i=S['i']+1,t=0.)
   if S['i']==len(route):log('ALL_PASS stock live capsule traverses hall/living/window and blocks against case');close()
  else:
   need(S['t']<6.0,'Native phase blocked '+n+' '+str(q))
   strength=min(.78,max(.24,abs(value-target)/36))
   p.add_movement_input(V(d if ax=='x' else 0,d if ax=='y' else 0,0),strength,True)
 except Exception:log('FAIL '+traceback.format_exc());close()
assert os.environ.get('RAYON_LINEN_SCRATCH')=='rayon-curtains-day'
assert 'rayon-curtains-day' in u.Paths.project_dir().lower()
need(E.load_level(M),'Test map')
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.join(u.Paths.project_dir(),'..','tools'))
import apply_original_living_room_linen as art
assert any(x.get_actor_label().startswith(art.TAG) for x in E.get_all_level_actors()), 'Persisted curtains missing on reload'
actors=[x for x in E.get_all_level_actors() if x.get_actor_label().startswith(art.TAG)]
assert len(actors)==2 and not any(x.get_actor_label().startswith('Apartment - gathered curtain pleat') for x in E.get_all_level_actors())
for a in actors:
 b,e=a.get_actor_bounds(False); c=a.static_mesh_component
 assert str(c.get_collision_profile_name())=='NoCollision' and abs(e.y*2-49)<.02
 assert b.z-e.z>370.8 and b.z+e.z<518.1
 assert c.get_material(0).get_name()=='M_OriginalLinenBotanical'
 if a.get_actor_label().endswith('Left'):assert b.y-e.y>-118
 else:assert b.y+e.y<156
u.log('RAYON_LINEN_QA two noncolliding panels above the sill, cabinet/sofa separation verified')
solid=next(x.static_mesh_component.static_mesh for x in side(E.get_editor_world()) if x.get_actor_label().endswith('WoodAndBrass'))
need(u.EditorStaticMeshLibrary.get_simple_collision_count(solid)==1,'Persisted body collision should be one primitive')
p=E.spawn_actor_from_class(A.load_blueprint_class('/Game/ThirdPersonBP/Blueprints/ThirdPersonCharacter'),V(-394,0,368.2),u.Rotator(),False)
p.set_actor_label('Scratch sideboard route test only');p.set_editor_property('tags',[N(P)])
comp=p.get_component_by_class(u.CharacterMovementComponent)
comp.set_editor_property('run_physics_with_no_controller',True);comp.set_editor_property('max_walk_speed',155.)
# SIE duplicates the loaded world. Test pawn must not be persisted in the candidate.
S['cb']=u.register_slate_post_tick_callback(tick);E.editor_play_simulate()



