"""Capture the disposable mounted Flat 24 candidate. No save and no light edits."""
import math,os,time,traceback
import unreal as u
E=u.EditorLevelLibrary
OUT=os.environ['RAYON_DOOR24_APPLY_PREVIEW']
MAP='/Game/Rayon1992/Maps/L_ApartmentCourtyard_Graybox'
VIEWS=[
    ('01-flat24-from-landing',(253,118,425),(15,-4,380),82),
    ('02-flat24-and-finished-flight',(540,236,529),(151,257,365),77),
    ('03-hinge-seal-close',(122,-43,415),(15,-55,385),58),
]
def aim(a,b):
    x,y,z=(b[i]-a[i] for i in range(3))
    return u.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def run():
    assert E.load_level(MAP)
    world=E.get_editor_world()
    actors={x.get_actor_label():x for x in E.get_all_level_actors()}
    assert 'RAYON LOOKDEV - leaf24' in actors and 'RAYON LOOKDEV - flight lower paint' in actors
    fixture=actors.get('Scratch pressure check character')
    if fixture:fixture.set_actor_hidden_in_game(True)
    if os.environ.get('RAYON_DOOR24_APPLY_FILL')=='1':
        light=E.spawn_actor_from_class(u.PointLight,u.Vector(164,55,428),u.Rotator(),True)
        component=light.get_component_by_class(u.PointLightComponent)
        component.set_editor_property('intensity_units',u.LightUnits.LUMENS)
        component.set_editor_property('attenuation_radius',265.0)
        component.set_intensity(175.0)
        u.log('RAYON_DOOR24_MOUNT_OPTIONAL_FILL preview-only; map lights not changed')
    cam=E.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*VIEWS[0][1]),aim(VIEWS[0][1],VIEWS[0][2]),True)
    c=cam.get_component_by_class(u.SceneCaptureComponent2D)
    for k,val in dict(capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR).items():c.set_editor_property(k,val)
    rt=u.RenderingLibrary.create_render_target2d(world,1344,756,u.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property('target_gamma',2.2);c.set_editor_property('texture_target',rt)
    os.makedirs(OUT,exist_ok=True)
    data={'i':0,'when':time.monotonic()+14.0}
    def tick(_):
        if time.monotonic()<data['when']:return
        try:
            name,p,q,fov=VIEWS[data['i']]
            cam.set_actor_location(u.Vector(*p),False,True);cam.set_actor_rotation(aim(p,q),True)
            c.set_editor_property('fov_angle',fov)
            c.capture_scene();c.capture_scene()
            u.RenderingLibrary.export_render_target(world,rt,OUT,name+'.png')
            assert os.stat(os.path.join(OUT,name+'.png')).st_size>10000,name
            u.log('RAYON_DOOR24_MOUNT_CAPTURE '+name)
            data['i']+=1; data['when']=time.monotonic()+1
            if data['i']==len(VIEWS):
                u.log('RAYON_DOOR24_MOUNT_RENDER_PASS')
                u.unregister_slate_post_tick_callback(data['cb'])
                u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
        except Exception:
            u.log_error(traceback.format_exc());u.unregister_slate_post_tick_callback(data['cb'])
            u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
    data['cb']=u.register_slate_post_tick_callback(tick)
run()
