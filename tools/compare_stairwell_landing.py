"""Generate fixed, matched before/after landing views. Never saves the loaded Unreal map."""
import math,os,time,traceback
import unreal as u
E=u.EditorLevelLibrary
OUT=os.environ['RAYON_STAIR_COMPARE_OUT']
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
PBR='/Game/Rayon1992/Materials/StairwellPBR/'
PROP='/Game/Rayon1992/Props/Stairwell/'
VIEWS=[
    ('01-flight',(540,236,529),(151,257,365),77),
    ('02-threshold',(232,153,405),(113,285,359),74),
]
def v(p): return u.Vector(*p)
def position_ok(a,p):
    q=a.get_actor_location()
    return max(abs(q.x-p[0]),abs(q.y-p[1]),abs(q.z-p[2])) < .1
def aim(a,b):
    x,y,z=(b[i]-a[i] for i in range(3))
    return u.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def box(mesh,label,p,size,mat):
    a=E.spawn_actor_from_class(u.StaticMeshActor,v(p),u.Rotator(),True)
    a.set_actor_label(label)
    assert position_ok(a,p), 'Placement differs: '+label
    a.set_actor_scale3d(v(tuple(s/100.0 for s in size)))
    c=a.static_mesh_component;c.set_static_mesh(mesh);c.set_material(0,mat)
    c.set_collision_profile_name('NoCollision')
    c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    return a
def dressing():
    mats={n:u.load_asset(PBR+n) for n in ('M_LandingOilPaint','M_UpperWallPlaster','M_WornStairConcrete')}
    assert all(mats.values())
    cube=u.load_asset('/Engine/BasicShapes/Cube.Cube')
    cfg={
        'Lower':((425,314.45,270),'M_LandingOilPaint'),
        'Upper':((425,314.45,394),'M_UpperWallPlaster'),
    }
    for k,(p,m) in cfg.items():
        panel=u.load_asset('/Game/Rayon1992/Props/Stairwell/LandingFinish/SM_WallSample'+k)
        assert panel, 'Generate temporary 2m UV proof panel with tools/build_stairwell_lookdev_panels.py'
        box(panel,'LOOKDEV ONLY physical UV '+k,p,(100,100,100),mats[m])
    count=0
    for a in E.get_all_level_actors():
        name=a.get_actor_label()
        if name in ('Landing F02','Half landing F02') or name.startswith('Tread F02-B-'):
            for c in a.get_components_by_class(u.StaticMeshComponent):
                if c.get_num_materials():
                    c.set_material(0,mats['M_WornStairConcrete'])
                    count+=1
    assert count==11,'Expected 9 treads and 2 landings, found '+str(count)
    # Beside the jamb to avoid the circulation path; no collision or clipping.
    mat=u.load_asset(PROP+'M_WovenThresholdMat');assert mat
    mat_mesh=u.load_asset(PROP+'SM_WovenThresholdMat');assert mat_mesh
    box(mat_mesh,'LOOKDEV ONLY woven threshold mat',(104,277,270.10),(100,100,100),mat)
    shoe_dir='/Game/Rayon1992/Props/Entryway/'
    art='/Game/Rayon1992/Materials/WalkupArt/M_Art_'
    for i,(x,y,yaw) in enumerate(((163,293,-16),(176,296,8))):
        for mesh, material in (('SM_ShoeUpper_Original','entry_worn_oxblood_leather'),('SM_ShoeSole_Original','entry_dark_rubber'),('SM_ShoeLaces_Original','entry_waxed_laces')):
            a=E.spawn_actor_from_class(u.StaticMeshActor,v((x,y,270.1)),u.Rotator(90,0,yaw),True)
            a.set_actor_label('LOOKDEV ONLY composed shoe '+str(i))
            c=a.static_mesh_component;c.set_static_mesh(u.load_asset(shoe_dir+mesh))
            c.set_material(0,u.load_asset(art+material))
            c.set_collision_profile_name('NoCollision')
            c.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    u.log('RAYON_LANDING_LOOKDEV_DRESSING_OK')
def run():
    assert E.load_level(MAP)
    world=E.get_editor_world()
    # Same unchanged map lighting, camera and mannequin pose in both conditions.
    actor=E.spawn_actor_from_class(u.SkeletalMeshActor,v((172,172,270)),u.Rotator(0,0,131),True)
    actor.set_actor_label('LOOKDEV ONLY true-scale stock mannequin')
    assert position_ok(actor,(172,172,270))
    sk=actor.get_component_by_class(u.SkeletalMeshComponent)
    sk.set_skeletal_mesh(u.load_asset('/Game/Mannequin/Character/Mesh/SK_Mannequin.SK_Mannequin'))
    sk.set_collision_profile_name('NoCollision');sk.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    sk.play_animation(u.load_asset('/Game/Mannequin/Animations/ThirdPersonIdle.ThirdPersonIdle'),True)
    sk.set_position(.32,False)
    sk.set_play_rate(0.0)
    if os.environ.get('RAYON_STAIR_COMPARE_QA') == '1':
        dressing();u.log('RAYON_LANDING_LOOKDEV_DRY_RUN_PASS');return
    cam=E.spawn_actor_from_class(u.SceneCapture2D,v(VIEWS[0][1]),aim(VIEWS[0][1],VIEWS[0][2]),True)
    c=cam.get_component_by_class(u.SceneCaptureComponent2D)
    for k,val in dict(capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR).items():c.set_editor_property(k,val)
    rt=u.RenderingLibrary.create_render_target2d(world,1344,756,u.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property('target_gamma',2.2);c.set_editor_property('texture_target',rt)
    os.makedirs(OUT,exist_ok=True)
    views=[(f'{state}-{name}',p,q,fov) for state in ('before','after') for name,p,q,fov in VIEWS]
    data={'i':0,'when':time.monotonic()+float(os.environ.get('RAYON_STAIR_COMPARE_WARMUP','26'))}
    def tick(_):
        if time.monotonic()<data['when']:return
        try:
            i=data['i']
            if i==len(VIEWS) and not data.get('dressed'):
                dressing();data['dressed']=True;data['when']=time.monotonic()+8;return
            name,p,q,fov=views[i]
            cam.set_actor_location(v(p),False,True);cam.set_actor_rotation(aim(p,q),True)
            c.set_editor_property('fov_angle',fov)
            c.capture_scene();c.capture_scene()
            u.RenderingLibrary.export_render_target(world,rt,OUT,name+'.png')
            assert os.stat(os.path.join(OUT,name+'.png')).st_size>10000,'Unexpected blank result: '+name
            u.log('RAYON_LANDING_LOOKDEV_FRAME '+name)
            data['i']+=1; data['when']=time.monotonic()+1
            if data['i']==len(views):
                u.log('RAYON_LANDING_LOOKDEV_PASS')
                u.unregister_slate_post_tick_callback(data['cb'])
                u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
        except Exception:
            u.log_error(traceback.format_exc());u.unregister_slate_post_tick_callback(data['cb'])
            u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
    data['cb']=u.register_slate_post_tick_callback(tick)
run()
