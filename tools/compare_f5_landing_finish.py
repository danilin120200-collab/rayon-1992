"""Identical-camera and native-light before/after for F5. Never saves the scene."""
import math,os,sys,time,traceback
import unreal as u
sys.dont_write_bytecode=True
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import apply_f5_landing_finish as art
E=u.EditorLevelLibrary
OUT=os.environ['RAYON_F5_ART_PREVIEW']
VIEWS=[
    ('01-landing',(224,126,1240),(96,211,1190),75),
    ('03-guard',(95,165,1238),(237,226,1137),72),
]
def aim(a,b):
    x,y,z=(b[i]-a[i] for i in range(3))
    return u.Rotator(0,math.degrees(math.atan2(z,math.hypot(x,y))),math.degrees(math.atan2(y,x)))
def world_lights():
    out=[]
    for a in E.get_all_level_actors():
        c=a.get_component_by_class(u.LightComponent)
        if c:out.append((a.get_actor_label(),a.get_actor_location(),c.get_editor_property('intensity')))
    return sorted(out,key=lambda a:a[0])
def run():
    assert E.load_level(art.M)
    assert not any(a.get_actor_label().startswith(art.PREFIX) for a in E.get_all_level_actors()),'Need unchanged ce8 map for matched before'
    world=E.get_editor_world()
    captured_lights=world_lights()
    camera=E.spawn_actor_from_class(u.SceneCapture2D,u.Vector(*VIEWS[0][1]),aim(VIEWS[0][1],VIEWS[0][2]),True)
    c=camera.get_component_by_class(u.SceneCaptureComponent2D)
    for k,val in dict(capture_every_frame=False,capture_on_movement=False,always_persist_rendering_state=True,capture_source=u.SceneCaptureSource.SCS_FINAL_COLOR_LDR).items():c.set_editor_property(k,val)
    rt=u.RenderingLibrary.create_render_target2d(world,1344,756,u.TextureRenderTargetFormat.RTF_RGBA8)
    rt.set_editor_property('target_gamma',2.2);c.set_editor_property('texture_target',rt)
    os.makedirs(OUT,exist_ok=True)
    views=[(f'{s}-{n}',p,q,fov) for s in ('before','after') for n,p,q,fov in VIEWS]
    data={'i':0,'when':time.monotonic()+14.0}
    def tick(_):
        if time.monotonic()<data['when']:return
        try:
            i=data['i']
            if i==len(VIEWS) and not data.get('dressed'):
                art.apply(True);assert captured_lights==world_lights(),'Original light settings mutated'
                data['dressed']=True;data['when']=time.monotonic()+5;return
            name,p,q,fov=views[i]
            camera.set_actor_location(u.Vector(*p),False,True);camera.set_actor_rotation(aim(p,q),True)
            c.set_editor_property('fov_angle',fov)
            c.capture_scene();c.capture_scene()
            u.RenderingLibrary.export_render_target(world,rt,OUT,name+'.png')
            assert os.stat(os.path.join(OUT,name+'.png')).st_size>10000,name
            u.log('RAYON_F5_ART_FRAME '+name)
            data['i']+=1;data['when']=time.monotonic()+1
            if data['i']==len(views):
                u.log('RAYON_F5_ART_RENDER_PASS same camera, native lighting, no saved map')
                u.unregister_slate_post_tick_callback(data['cb'])
                u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
        except Exception:
            u.log_error(traceback.format_exc());u.unregister_slate_post_tick_callback(data['cb'])
            u.SystemLibrary.execute_console_command(world,'QUIT_EDITOR')
    data['cb']=u.register_slate_post_tick_callback(tick)
run()
